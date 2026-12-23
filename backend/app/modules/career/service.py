import json
from datetime import datetime, timezone
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from ...models import Item
from .models import Entry, DETAILS, SkillGroup, SkillRecord, EntrySkill, LegacyLink
from .schemas import TYPES

CATEGORIES={'experiences':'Experience','educations':'Education','projects':'Projects','certifications':'Certifications','languages':'Languages','profile':'Personal','skill-groups':'Skills'}
def parse(schema,data):
    try: return schema.model_validate(data).model_dump(mode='json')
    except ValidationError as e: raise HTTPException(422,e.errors(include_context=False,include_input=False,include_url=False))
def row_dict(row):
    return {c.key:getattr(row,c.key) for c in row.__table__.columns}
def owned(db,model,id,uid):
    row=db.get(model,id)
    if not row or row.user_id!=uid: raise HTTPException(404,'Record not found')
    return row

def sync(db,uid,resource,rid,title,content,legacy_id=None):
    link=db.scalar(select(LegacyLink).where(LegacyLink.user_id==uid,LegacyLink.resource==resource,LegacyLink.resource_id==rid))
    if legacy_id is not None:
        if link and link.block_id!=legacy_id: raise HTTPException(409,'Record already linked')
        block=owned(db,Item,legacy_id,uid)
        if block.kind!='blocks' or json.loads(block.payload)['category']!=CATEGORIES[resource] or (db.get(LegacyLink,legacy_id) and not link): raise HTTPException(409,'Invalid legacy conversion')
    elif link: block=db.get(Item,link.block_id)
    else:
        block=Item(user_id=uid,kind='blocks',payload='{}');db.add(block);db.flush()
    original=block.payload if legacy_id is not None and not link else None
    block.payload=json.dumps({'title':title,'category':CATEGORIES[resource],'content':content},ensure_ascii=False)
    if not link: db.add(LegacyLink(block_id=block.id,user_id=uid,resource=resource,resource_id=rid,original_payload=original))
    return block.id

def commit(db):
    try: db.commit()
    except IntegrityError: raise HTTPException(409,'Record conflicts with existing data')
def text(*values): return '\n'.join(str(v) for v in values if v)
def lines(values): return '\n'.join('• '+v for v in values or [])
def render(resource,d):
    dates=' – '.join(filter(None,[d.get('start_date'),'Present' if d.get('is_current') or d.get('status')=='ongoing' else d.get('end_date')]))
    if resource=='experiences': title=d['job_title']; content=text(d['company_name'],dates,', '.join(filter(None,[d['city'],d['country']])),d['description'],lines(d['responsibilities']),lines(d['achievements']))
    elif resource=='educations': title=d['degree']; content=text(d['institution_name'],d['field_of_study'],dates,d['grade'],d['description'],lines(d['achievements']))
    elif resource=='projects': title=d['name'];content=text(d['role'],dates,d['short_description'],d['description'],lines(d['responsibilities']),lines(d['achievements']),d['repository_url'],d['live_url'])
    elif resource=='certifications': title=d['name'];content=text(d['issuer'],d['issue_date'],d['credential_id'],d['credential_url'],d['description'])
    else: title=d['name'];content=text(d['proficiency'],d['description'])
    return title,content

def entry_data(db,e):
    d=row_dict(db.get(DETAILS[e.type],e.id)); d.pop('entry_id');d['skill_ids']=list(db.scalars(select(EntrySkill.skill_id).where(EntrySkill.entry_id==e.id)))
    return {'id':e.id,'type':e.type,'created_at':e.created_at,'updated_at':e.updated_at,'archived_at':e.archived_at,**d}

def entries_data(db, entries):
    """Batch detail and skill lookup; query count depends on types, not row count."""
    entries = list(entries)
    if not entries:
        return []
    ids_by_type = {}
    for entry in entries:
        ids_by_type.setdefault(entry.type, []).append(entry.id)
    details = {}
    for resource, ids in ids_by_type.items():
        model = DETAILS[resource]
        for detail in db.scalars(select(model).where(model.entry_id.in_(ids))):
            details[detail.entry_id] = row_dict(detail)
    skill_ids = {}
    for link in db.scalars(select(EntrySkill).where(EntrySkill.entry_id.in_([e.id for e in entries])).order_by(EntrySkill.skill_id)):
        skill_ids.setdefault(link.entry_id, []).append(link.skill_id)
    result = []
    for entry in entries:
        data = details[entry.id].copy()
        data.pop('entry_id')
        result.append({'id': entry.id, 'type': entry.type, 'created_at': entry.created_at,
                       'updated_at': entry.updated_at, 'archived_at': entry.archived_at,
                       **data, 'skill_ids': skill_ids.get(entry.id, [])})
    return result


def save_entry(db,uid,resource,data,e=None):
    d=parse(TYPES[resource],data); legacy=d.pop('legacy_id'); skills=d.pop('skill_ids')
    for sid in skills:
        skill=db.get(SkillRecord,sid)
        if not skill: raise HTTPException(404,'Skill not found')
        owned(db,SkillGroup,skill.group_id,uid)
    if e is None:
        e=Entry(user_id=uid,type=resource);db.add(e);db.flush();db.add(DETAILS[resource](entry_id=e.id,**d))
    else:
        detail=db.get(DETAILS[resource],e.id)
        for k,v in d.items():setattr(detail,k,v)
        e.updated_at=datetime.now(timezone.utc).replace(tzinfo=None)
    db.execute(delete(EntrySkill).where(EntrySkill.entry_id==e.id))
    for sid in skills: db.add(EntrySkill(entry_id=e.id,skill_id=sid))
    title,content=render(resource,d); sync(db,uid,resource,e.id,title,text(content,', '.join(db.get(SkillRecord,s).name for s in skills)),legacy)
    commit(db);return entry_data(db,e)

