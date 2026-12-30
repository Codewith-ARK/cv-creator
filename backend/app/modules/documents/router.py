from io import BytesIO
import json, re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from ...auth import current_user
from ...models import Item, Session

router=APIRouter(prefix='/api/v1/documents',tags=['documents'])

@router.get('/{kind}/{id}/docx')
def export_docx(kind:Literal['resumes','letters'],id:int,uid=Depends(current_user)):
    from docx import Document
    from docx.shared import Pt, Mm
    with Session() as db:
        row=db.scalar(select(Item).where(Item.id==id,Item.kind==kind,Item.user_id==uid))
        if row is None: raise HTTPException(404,'Document not found')
        data=json.loads(row.payload)
        doc=Document()
        section=doc.sections[0];section.page_width=Mm(210);section.page_height=Mm(297)
        section.top_margin=section.bottom_margin=section.left_margin=section.right_margin=Mm(16)
        style=doc.styles['Normal'];style.font.name='Arial' if data.get('template') in ('modern','compact') else 'Georgia';style.font.size=Pt(10 if data.get('template')=='compact' else 11)
        def paragraphs(content):
            # Strip control characters illegal in XML, preserving line breaks and tabs.
            for line in content.split('\n'):
                doc.add_paragraph(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',line))
        def heading(value,level):
            doc.add_heading(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',value),level)
        if kind=='letters': paragraphs(data['content'])
        else:
            snapshot=data.get('snapshot')
            if snapshot is None:
                raise HTTPException(409,'Save this legacy document before exporting it.')
            for block in snapshot:
                heading(block['title'],0 if block['category']=='Personal' else 2)
                paragraphs(block['content'])
        buffer=BytesIO();doc.save(buffer)
        return Response(buffer.getvalue(),media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename="{kind}-{id}.docx"','Cache-Control':'no-store'})
