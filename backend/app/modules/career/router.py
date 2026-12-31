import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from ...models import Session, Item
from ...auth import current_user
from .models import Entry, DETAILS, CareerProfile, ProfileLink, SkillGroup, SkillRecord, EntrySkill, LegacyLink
from .schemas import TYPES, Profile, Link, Group, Skill
from .contact import normalize_phone, phone_regions
from pydantic import BaseModel, Field

router=APIRouter(prefix='/api/v1',tags=['Career Vault'])
from .service import parse, row_dict, owned, sync, commit, text, render, entry_data, entries_data, save_entry

@router.get('/career/entries')
def overview(uid=Depends(current_user)):
    with Session() as db:return entries_data(db, db.scalars(select(Entry).where(Entry.user_id==uid,Entry.archived_at.is_(None)).order_by(Entry.id)))
@router.get('/career/legacy')
def legacy(uid=Depends(current_user)):
    with Session() as db:return [{'id':b.id,**json.loads(b.payload)} for b in db.scalars(select(Item).where(Item.user_id==uid,Item.kind=='blocks',~Item.id.in_(select(LegacyLink.block_id))))]
# Each create route exposes its actual request schema in OpenAPI.
def register_create_routes():
    def make(resource, schema):
        def endpoint(data, uid=Depends(current_user)):
            with Session() as db:return save_entry(db,uid,resource,data.model_dump(mode='json'))
        endpoint.__annotations__['data']=schema
        endpoint.__name__='create_'+resource
        router.add_api_route('/career/'+resource,endpoint,methods=['POST'],status_code=201)
    for resource,schema in TYPES.items():make(resource,schema)
register_create_routes()

@router.get('/career/converted-originals')
def originals(uid=Depends(current_user)):
    with Session() as db:
        return [{'id':l.block_id,**json.loads(l.original_payload)} for l in db.scalars(select(LegacyLink).where(LegacyLink.user_id==uid,LegacyLink.original_payload.is_not(None)))]

@router.get('/career/archived')
def archived(uid=Depends(current_user)):
    with Session() as db:return entries_data(db, db.scalars(select(Entry).where(Entry.user_id==uid,Entry.archived_at.is_not(None)).order_by(Entry.id)))

@router.get('/career/library')
def library(uid=Depends(current_user)):
    """One owner-scoped Vault read; existing mutation routes remain authoritative."""
    with Session() as db:
        entries = entries_data(db, db.scalars(select(Entry).where(Entry.user_id==uid).order_by(Entry.id)))
        records = {resource: [] for resource in TYPES}
        records['archived'] = []
        for entry in entries:
            records['archived' if entry['archived_at'] is not None else entry['type']].append(entry)
        profile = db.get(CareerProfile, uid)
        records['links'] = [row_dict(row) for row in db.scalars(select(ProfileLink).where(ProfileLink.user_id==uid).order_by(ProfileLink.id))]
        records['skill-groups'] = [row_dict(row) for row in db.scalars(select(SkillGroup).where(SkillGroup.user_id==uid).order_by(SkillGroup.id))]
        records['skills'] = [row_dict(row) for row in db.scalars(select(SkillRecord).join(SkillGroup).where(SkillGroup.user_id==uid).order_by(SkillRecord.id))]
        freeform = [{'id': row.id, **json.loads(row.payload)} for row in db.scalars(select(Item).where(Item.user_id==uid,Item.kind=='blocks',~Item.id.in_(select(LegacyLink.block_id))).order_by(Item.id))]
        records['legacy'] = [row for row in freeform if row.get('category') != 'Answers']
        records['answers'] = [row for row in freeform if row.get('category') == 'Answers']
        links = list(db.scalars(select(LegacyLink).where(LegacyLink.user_id==uid).order_by(LegacyLink.block_id)))
        records['converted-originals'] = [{'id': row.block_id, **json.loads(row.original_payload)} for row in links if row.original_payload is not None]
        block_ids = {(row.resource,row.resource_id):row.block_id for row in links}
        for resource in [*TYPES,'skill-groups']:
            for row in records[resource]:
                row['block_id'] = block_ids.get((resource,row['id']))
        profile_data = row_dict(profile) if profile else None
        if profile_data is not None:
            profile_data['block_id'] = block_ids.get(('profile',uid))
        return {'profile': profile_data, 'records': records}

@router.get('/career/{resource}')
def list_entries(resource:str,uid=Depends(current_user)):
    if resource not in TYPES:raise HTTPException(404)
    with Session() as db:return entries_data(db, db.scalars(select(Entry).where(Entry.user_id==uid,Entry.type==resource,Entry.archived_at.is_(None)).order_by(Entry.id)))
def get_entry(db,resource,id,uid):
    e=owned(db,Entry,id,uid)
    if e.type!=resource or e.archived_at:raise HTTPException(404)
    return e
@router.get('/career/{resource}/{id}')
def detail(resource:str,id:int,uid=Depends(current_user)):
    with Session() as db:return entry_data(db,get_entry(db,resource,id,uid))
@router.patch('/career/{resource}/{id}')
def update_entry(resource:str,id:int,data:dict,uid=Depends(current_user)):
    with Session() as db:
        e=get_entry(db,resource,id,uid);old=entry_data(db,e)
        return save_entry(db,uid,resource,{**{k:v for k,v in old.items() if k in TYPES[resource].model_fields},**data},e)
@router.post('/career/{resource}/{id}/restore')
def restore(resource:str,id:int,uid=Depends(current_user)):
    with Session() as db:
        e=owned(db,Entry,id,uid)
        if e.type!=resource:raise HTTPException(404,'Record not found')
        e.archived_at=None;commit(db);return entry_data(db,e)

@router.delete('/career/{resource}/{id}')
def archive(resource:str,id:int,uid=Depends(current_user)):
    with Session() as db:
        e=get_entry(db,resource,id,uid);e.archived_at=datetime.now(timezone.utc).replace(tzinfo=None);commit(db);return {'ok':True}

def profile_sync(db,p,legacy_id=None):
    d=row_dict(p);name=' '.join(filter(None,[p.first_name,p.middle_name,p.last_name]));links=list(db.scalars(select(ProfileLink).where(ProfileLink.user_id==p.user_id)))
    sync(db,p.user_id,'profile',p.user_id,name,text('Name: '+name,'First name: '+p.first_name,'Last name: '+p.last_name,p.headline,('Email: '+p.email) if p.email else '',('Phone: '+p.phone) if p.phone else '',('Location: '+', '.join(filter(None,[p.city,p.region,p.country]))) if p.city or p.country else '',('Website: '+p.website) if p.website else '',*[l.label+': '+l.url for l in links],p.summary),legacy_id)
class PhoneInput(BaseModel):
    phone: str = Field(max_length=64)

@router.get('/contact/phone-regions')
def get_phone_regions(uid=Depends(current_user)):
    return phone_regions()

@router.post('/contact/validate-phone')
def validate_phone(data:PhoneInput,uid=Depends(current_user)):
    try:
        return {'phone': normalize_phone(data.phone)}
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None

@router.get('/profile')
def get_profile(uid=Depends(current_user)):
    with Session() as db:
        p=db.get(CareerProfile,uid);return row_dict(p) if p else None
@router.patch('/profile')
def set_profile(data:dict,uid=Depends(current_user)):
    with Session() as db:
        p=db.get(CareerProfile,uid);old=row_dict(p) if p else {};d=parse(Profile,{**{k:v for k,v in old.items() if k in Profile.model_fields},**data});legacy=d.pop('legacy_id')
        if not p:p=CareerProfile(user_id=uid,**d);db.add(p)
        else:
            for k,v in d.items():setattr(p,k,v)
        db.flush();profile_sync(db,p,legacy);commit(db);return row_dict(p)
@router.get('/profile/links')
def get_links(uid=Depends(current_user)):
    with Session() as db:return [row_dict(l) for l in db.scalars(select(ProfileLink).where(ProfileLink.user_id==uid))]
@router.post('/profile/links',status_code=201)
def add_link(data:Link,uid=Depends(current_user)):
    with Session() as db:
        p=owned(db,CareerProfile,uid,uid);l=ProfileLink(user_id=uid,**data.model_dump(mode='json'));db.add(l);db.flush();profile_sync(db,p);commit(db);return row_dict(l)
@router.delete('/profile/links/{id}')
def remove_link(id:int,uid=Depends(current_user)):
    with Session() as db:
        l=owned(db,ProfileLink,id,uid);db.delete(l);db.flush();profile_sync(db,db.get(CareerProfile,uid));commit(db);return {'ok':True}

def group_sync(db,g,legacy_id=None):
    names=list(db.scalars(select(SkillRecord.name).where(SkillRecord.group_id==g.id).order_by(SkillRecord.id)));sync(db,g.user_id,'skill-groups',g.id,g.name,', '.join(names),legacy_id)
@router.get('/skill-groups')
def groups(uid=Depends(current_user)):
    with Session() as db:return [row_dict(g) for g in db.scalars(select(SkillGroup).where(SkillGroup.user_id==uid))]
@router.post('/skill-groups',status_code=201)
def add_group(data:Group,uid=Depends(current_user)):
    with Session() as db:
        g=SkillGroup(user_id=uid,name=data.name.strip());db.add(g)
        try:db.flush()
        except IntegrityError:raise HTTPException(409,'Group already exists')
        names=list(dict.fromkeys(n.strip() for n in data.initial_skills if n.strip()))
        for name in names:
            d=parse(Skill,{'name':name,'group_id':g.id});db.add(SkillRecord(**d))
        db.flush();group_sync(db,g,data.legacy_id);commit(db);return row_dict(g)
@router.patch('/skill-groups/{id}')
def edit_group(id:int,data:Group,uid=Depends(current_user)):
    with Session() as db:
        g=owned(db,SkillGroup,id,uid);g.name=data.name.strip()
        try:db.flush()
        except IntegrityError:raise HTTPException(409,'Group already exists')
        group_sync(db,g,data.legacy_id);commit(db);return row_dict(g)
@router.get('/skills')
def skills(uid=Depends(current_user)):
    with Session() as db:return [row_dict(s) for s in db.scalars(select(SkillRecord).join(SkillGroup).where(SkillGroup.user_id==uid))]
def save_skill(db,uid,data,s=None):
    d=parse(Skill,data);g=owned(db,SkillGroup,d['group_id'],uid);old_group=None
    if s:
        old_group=owned(db,SkillGroup,s.group_id,uid)
        for k,v in d.items():setattr(s,k,v)
    else:s=SkillRecord(**d);db.add(s)
    try:db.flush()
    except IntegrityError:raise HTTPException(409,'Skill already exists in group')
    group_sync(db,g)
    if old_group and old_group.id!=g.id:group_sync(db,old_group)
    for eid in db.scalars(select(EntrySkill.entry_id).where(EntrySkill.skill_id==s.id)):
        e=db.get(Entry,eid);d=entry_data(db,e);t,c=render(e.type,d);sync(db,uid,e.type,e.id,t,text(c,', '.join(db.get(SkillRecord,i).name for i in d['skill_ids'])))
    commit(db);return row_dict(s)
@router.post('/skills',status_code=201)
def add_skill(data:dict,uid=Depends(current_user)):
    with Session() as db:return save_skill(db,uid,data)
@router.patch('/skills/{id}')
def edit_skill(id:int,data:dict,uid=Depends(current_user)):
    with Session() as db:
        s=db.get(SkillRecord,id)
        if not s:raise HTTPException(404)
        owned(db,SkillGroup,s.group_id,uid);return save_skill(db,uid,{**{k:v for k,v in row_dict(s).items() if k in Skill.model_fields},**data},s)
@router.delete('/skills/{id}')
def remove_skill(id:int,uid=Depends(current_user)):
    with Session() as db:
        s=db.get(SkillRecord,id)
        if not s:raise HTTPException(404)
        g=owned(db,SkillGroup,s.group_id,uid)
        if db.scalar(select(EntrySkill).where(EntrySkill.skill_id==id)):raise HTTPException(409,'Remove skill from linked career records first')
        db.delete(s);db.flush();group_sync(db,g);commit(db);return {'ok':True}

@router.patch('/profile/links/{id}')
def edit_link(id:int,data:Link,uid=Depends(current_user)):
    with Session() as db:
        l=owned(db,ProfileLink,id,uid)
        for k,v in data.model_dump(mode='json').items():setattr(l,k,v)
        db.flush();profile_sync(db,db.get(CareerProfile,uid));commit(db);return row_dict(l)

