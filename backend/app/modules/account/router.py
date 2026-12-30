"""Owner-scoped workspace portability and private beta support, no schema changes."""
from datetime import datetime, timezone
from typing import Literal
import json
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from ...auth import current_user
from ...models import Session, User, Item
from ...diagnostics import log_event, request_id
from ..career.models import CareerProfile, ProfileLink, Entry, DETAILS, SkillGroup, SkillRecord, EntrySkill, LegacyLink
from ..career.service import row_dict, entries_data

router = APIRouter(prefix='/api/v1/account', tags=['Account & support'])

class Feedback(BaseModel):
    category: Literal['bug','feature','extension','accessibility','account_deletion_request','other']
    message: str = Field(default='', max_length=2000)
    # Optional counts for explicit compatibility reports; no page URLs or field values.
    platform: Literal['greenhouse','lever','ashby','workable','workday','smartrecruiters','icims','bamboohr','recruitee','oracle','successfactors','custom','fixture','unknown'] = 'unknown'
    matched: int | None = Field(default=None, ge=0, le=500)
    filled: int | None = Field(default=None, ge=0, le=500)

class Erase(BaseModel):
    confirmation: Literal['DELETE WORKSPACE DATA']

@router.get('/export')
def export_workspace(response: Response, uid: int = Depends(current_user)):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Content-Disposition'] = 'attachment; filename="capsule-workspace.json"'
    with Session() as db:
        profile = db.get(CareerProfile, uid)
        account = db.get(User, uid)
        groups = [row_dict(g) for g in db.scalars(select(SkillGroup).where(SkillGroup.user_id == uid).order_by(SkillGroup.id))]
        skills = [row_dict(s) for s in db.scalars(select(SkillRecord).where(SkillRecord.group_id.in_(select(SkillGroup.id).where(SkillGroup.user_id == uid))).order_by(SkillRecord.id))]
        return {'format_version': 1, 'exported_at': datetime.now(timezone.utc),
                'account': {'id': uid, 'email': account.email, 'managed_identity': bool(account.external_subject)},
                'profile': row_dict(profile) if profile else None,
                'profile_links': [row_dict(l) for l in db.scalars(select(ProfileLink).where(ProfileLink.user_id == uid).order_by(ProfileLink.id))],
                'career_entries': entries_data(db, db.scalars(select(Entry).where(Entry.user_id == uid).order_by(Entry.id))),
                'skill_groups': groups, 'skills': skills,
                'items': [{'id': item.id, 'kind': item.kind, 'payload': json.loads(item.payload)} for item in db.scalars(select(Item).where(Item.user_id == uid).order_by(Item.id))],
                'legacy_links': [row_dict(l) for l in db.scalars(select(LegacyLink).where(LegacyLink.user_id == uid).order_by(LegacyLink.block_id))]}

@router.post('/feedback', status_code=201)
def feedback(data: Feedback, request: Request, uid: int = Depends(current_user)):
    if data.category != 'account_deletion_request' and not data.message.strip() and data.matched is None:
        raise HTTPException(422, 'Add a short description or compatibility count.')
    if data.filled is not None and (data.matched is None or data.filled > data.matched):
        raise HTTPException(422, 'Filled count cannot exceed matched count.')
    with Session() as db:
        # Serialize per-account requests to keep the bounded inbox small.
        db.scalar(select(User.id).where(User.id == uid).with_for_update())
        previous = list(db.scalars(select(Item).where(Item.user_id == uid, Item.kind == 'support').order_by(Item.id)))
        if data.category == 'account_deletion_request':
            for item in previous:
                if json.loads(item.payload).get('category') == data.category:
                    return {'reference': item.id, 'status': 'received'}
        elif len(previous) >= 50:
            raise HTTPException(429, 'Feedback limit reached. Contact your beta coordinator.')
        item = Item(user_id=uid, kind='support', payload=json.dumps({**data.model_dump(mode='json'), 'created_at': datetime.now(timezone.utc).isoformat(), 'status': 'received'}, ensure_ascii=False))
        db.add(item); db.flush(); ref = item.id; db.commit()
    # No applicant values, job URLs, free text, tokens or email addresses in logs.
    log_event('support_received', request_id=request_id(request), reference=ref, category=data.category, platform=data.platform)
    return {'reference': ref, 'status': 'received'}

@router.post('/erase-workspace')
def erase_workspace(data: Erase, uid: int = Depends(current_user)):
    """Delete application data only; managed sign-in identity and account mapping remain."""
    with Session() as db:
        db.scalar(select(User.id).where(User.id == uid).with_for_update())
        entry_ids = select(Entry.id).where(Entry.user_id == uid)
        group_ids = select(SkillGroup.id).where(SkillGroup.user_id == uid)
        skill_ids = select(SkillRecord.id).where(SkillRecord.group_id.in_(group_ids))
        db.execute(delete(EntrySkill).where(EntrySkill.entry_id.in_(entry_ids)))
        db.execute(delete(EntrySkill).where(EntrySkill.skill_id.in_(skill_ids)))
        for model in DETAILS.values():
            db.execute(delete(model).where(model.entry_id.in_(entry_ids)))
        for model in (LegacyLink, ProfileLink, Entry, CareerProfile, Item):
            db.execute(delete(model).where(model.user_id == uid))
        db.execute(delete(SkillRecord).where(SkillRecord.group_id.in_(group_ids)))
        db.execute(delete(SkillGroup).where(SkillGroup.user_id == uid))
        db.commit()
    return {'status': 'workspace_erased', 'sign_in_identity_retained': True}
