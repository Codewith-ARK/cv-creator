from io import BytesIO
import json, re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from ...auth import current_user
from ...models import Item, Session
from .presentation import profile_presentation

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
        style=doc.styles['Normal'];style.font.name='Arial' if kind=='letters' or data.get('template') in ('modern','compact') else 'Georgia';style.font.size=Pt(10 if data.get('template')=='compact' else 11)
        from docx.shared import RGBColor
        for name in ('Title','Heading 1','Heading 2'):
            heading_style=doc.styles[name];heading_style.font.name=style.font.name;heading_style.font.color.rgb=RGBColor.from_string('222222')
        style.paragraph_format.space_after=Pt(4 if data.get('template')=='compact' else 6)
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
            for i,block in enumerate(snapshot):
                if block['category']=='Personal':
                    heading(block['title'],0)
                    contacts,body=profile_presentation(block)
                    if contacts: paragraphs(' · '.join(contacts))
                    if body: paragraphs(body)
                else:
                    if i==0 or snapshot[i-1]['category']!=block['category']: heading(block['category'],1)
                    if block['title']!=block['category']: heading(block['title'],2)
                    paragraphs(block['content'])
        buffer=BytesIO();doc.save(buffer)
        return Response(buffer.getvalue(),media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',headers={'Content-Disposition':f'attachment; filename="{kind}-{id}.docx"','Cache-Control':'no-store'})
