"""Document payloads on the existing items table; no physical schema changes."""
import json
from typing import Literal
from pydantic import BaseModel, Field, ValidationError
from fastapi import HTTPException
from sqlalchemy import select, update
from ...models import Item

Template = Literal['classic', 'modern', 'compact']
class SnapshotBlock(BaseModel):
    id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=400)
    category: Literal['Personal','Experience','Education','Skills','Projects','Certifications','Answers','Languages']
    content: str = Field(max_length=150000)

class ResumeOptions(BaseModel):
    revision: int | None = Field(default=None, ge=0)
    template: Template | None = None
    snapshot: list[SnapshotBlock] | None = Field(default=None, max_length=200)
    refresh_sources: bool = False

class CapsuleOptions(BaseModel):
    overrides: list[SnapshotBlock] | None = Field(default=None,max_length=200)

class Letter(BaseModel):
    title: str = Field(min_length=1,max_length=200)
    content: str = Field(max_length=30000)
    revision: int | None = Field(default=None,ge=0)


def parse(model, data):
    try: return model.model_validate(data)
    except ValidationError: raise HTTPException(422, 'Invalid document data')


def source_blocks(db, uid, ids):
    if not ids: return {}
    rows=db.scalars(select(Item).where(Item.user_id==uid,Item.kind=='blocks',Item.id.in_(ids)))
    result={r.id: {'id':r.id, **json.loads(r.payload)} for r in rows}
    if set(result)!=set(ids): raise HTTPException(404,'Item not found')
    return result


def resume_payload(db, uid, base, data, old=None):
    options=parse(ResumeOptions,data)
    previous=old or {}
    revision=previous.get('revision',0)
    if options.revision is not None and options.revision!=revision:
        raise HTTPException(409,'Document has changed. Reload before saving.')
    ids=base['block_ids']
    sources=source_blocks(db,uid,ids)
    if options.refresh_sources and options.snapshot is not None:
        raise HTTPException(422,'Choose source refresh or edited content, not both')
    if options.snapshot is not None:
        if [b.id for b in options.snapshot]!=ids: raise HTTPException(422,'Document blocks must match selected sources and order')
        snapshot=[b.model_dump() for b in options.snapshot]
    else:
        # Old linked documents remain unchanged until explicitly saved. On save,
        # capture current source content; later saves preserve edited copies.
        retained={} if options.refresh_sources else {b['id']:b for b in previous.get('snapshot',[])}
        snapshot=[retained.get(i,sources[i]) for i in ids]
    if len(json.dumps(snapshot,ensure_ascii=False).encode('utf-8'))>2_000_000:
        raise HTTPException(422,'Document content exceeds the 2 MB limit')
    return {**base,'snapshot':snapshot,'template':options.template or previous.get('template','classic'),'revision':revision+1}


def capsule_payload(base,data,old=None):
    options=parse(CapsuleOptions,data)
    ids=set(base['block_ids'])
    overrides=([b.model_dump() for b in options.overrides] if options.overrides is not None else [b for b in (old or {}).get('overrides',[]) if b['id'] in ids])
    keys=[b['id'] for b in overrides]
    if len(keys)!=len(set(keys)) or not set(keys).issubset(ids): raise HTTPException(422,'Overrides must match selected sources')
    if len(json.dumps(overrides,ensure_ascii=False).encode('utf-8'))>2_000_000: raise HTTPException(422,'Capsule overrides exceed the 2 MB limit')
    return {**base,'overrides':overrides} if overrides else base

def letter_payload(data,old=None):
    value=parse(Letter,data)
    revision=(old or {}).get('revision',0)
    if value.revision is not None and value.revision!=revision:
        raise HTTPException(409,'Document has changed. Reload before saving.')
    return {'title':value.title,'content':value.content,'revision':revision+1}


def write_if_current(db,row,payload):
    # Compare the original JSON payload atomically, including on PostgreSQL JSONB.
    # This prevents simultaneous writes from both reporting success.
    result=db.execute(update(Item).where(Item.id==row.id,Item.user_id==row.user_id,Item.kind==row.kind,Item.payload==row.payload).values(payload=json.dumps(payload,ensure_ascii=False)).execution_options(synchronize_session=False))
    if result.rowcount!=1:
        db.rollback()
        raise HTTPException(409,'Document has changed. Reload before saving.')
    db.commit()
    db.refresh(row)
