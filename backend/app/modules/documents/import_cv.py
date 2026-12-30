"""Small, review-first CV import. No AI, OCR, file storage or automatic profile updates."""
from io import BytesIO
import json
from typing import Literal
from zipfile import ZipFile, BadZipFile
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool
from ...auth import current_user
from ...models import Item, Session
from .service import resume_payload

router = APIRouter(prefix='/api/v1/documents/import', tags=['documents'])
MAX_BYTES = 2 * 1024 * 1024
MAX_TEXT = 15000
MAX_PAGES = 12
Category = Literal['Personal','Experience','Education','Skills','Projects','Certifications','Answers','Languages']
HEADINGS = {
    'profile':'Personal','summary':'Personal','professional summary':'Personal','about me':'Personal',
    'experience':'Experience','work experience':'Experience','professional experience':'Experience','employment history':'Experience',
    'education':'Education','academic background':'Education','qualifications':'Education',
    'skills':'Skills','technical skills':'Skills','core competencies':'Skills',
    'projects':'Projects','selected projects':'Projects','certifications':'Certifications','certificates':'Certifications',
    'languages':'Languages',
}

class ReviewedSection(BaseModel):
    model_config = {'str_strip_whitespace':True, 'extra':'forbid'}
    title: str = Field(min_length=1, max_length=200)
    category: Category
    content: str = Field(min_length=1, max_length=MAX_TEXT)

class ReviewedImport(BaseModel):
    model_config = {'str_strip_whitespace':True, 'extra':'forbid'}
    title: str = Field(min_length=1,max_length=200)
    sections: list[ReviewedSection] = Field(min_length=1,max_length=20)


def suggest_sections(text: str):
    text = text.strip()
    if not text:
        raise HTTPException(422,'No extractable text. Scanned documents require OCR; paste the text instead.')
    if len(text)>MAX_TEXT:
        raise HTTPException(422,'CV text exceeds 15,000 characters. Import a shorter selection.')
    sections=[]; title='Imported introduction'; category='Personal'; lines=[]
    def flush():
        body='\n'.join(lines).strip()
        if body: sections.append({'title':title,'category':category,'content':body})
    for line in text.splitlines():
        key=line.strip().rstrip(':').casefold()
        if key in HEADINGS and len(sections)<19:
            # Keep consecutive headings as content rather than discard them.
            if not '\n'.join(lines).strip() and title!='Imported introduction':
                lines.append(title)
            flush(); title=line.strip().rstrip(':');category=HEADINGS[key];lines=[]
        else: lines.append(line)
    if not '\n'.join(lines).strip() and title!='Imported introduction': lines.append(title)
    flush()
    # Preserve an otherwise heading-only document for manual review.
    return sections or [{'title':'Imported CV','category':'Personal','content':text}]


def extract_text(raw: bytes, kind: str):
    if not raw or len(raw)>MAX_BYTES:
        raise HTTPException(413,'Choose a non-empty file under 2 MB.')
    try:
        if kind=='txt':
            text=raw.decode('utf-8-sig')
        elif kind=='docx':
            from docx import Document
            # Check the container before passing it to python-docx; never extract to disk.
            with ZipFile(BytesIO(raw)) as archive:
                members=archive.infolist()
                if len(members)>500 or sum(m.file_size for m in members)>16*1024*1024 or 'word/document.xml' not in archive.namelist():
                    raise HTTPException(422,'Unsupported or oversized Word document.')
                if any(m.flag_bits & 1 for m in members):
                    raise HTTPException(422,'Encrypted Word documents are not supported.')
            doc=Document(BytesIO(raw))
            parts=[]
            # Preserve top-level paragraph/table order. Images and embedded files are not parsed.
            from docx.table import Table
            from docx.text.paragraph import Paragraph
            for element in doc.element.body:
                if element.tag.endswith('}p'):
                    parts.append(Paragraph(element, doc).text)
                elif element.tag.endswith('}tbl'):
                    for row in Table(element, doc).rows:
                        parts.append(' | '.join(cell.text for cell in row.cells))
            text='\n'.join(parts)
        elif kind=='pdf':
            from pypdf import PdfReader
            if not raw.startswith(b'%PDF-'):
                raise HTTPException(422,'This file is not a PDF.')
            reader=PdfReader(BytesIO(raw),strict=True)
            if reader.is_encrypted:
                raise HTTPException(422,'Encrypted PDFs are not supported.')
            if len(reader.pages)>MAX_PAGES:
                raise HTTPException(422,'PDFs must contain at most 12 pages.')
            parts=[]; total=0
            for page in reader.pages:
                value=page.extract_text() or ''
                total+=len(value)
                if total>MAX_TEXT: raise HTTPException(422,'CV text exceeds 15,000 characters.')
                parts.append(value)
            text='\n'.join(parts)
        else:
            raise HTTPException(415,'Choose PDF, DOCX or UTF-8 text.')
    except HTTPException: raise
    except (UnicodeError,BadZipFile): raise HTTPException(422,'The selected file cannot be read.') from None
    except Exception: raise HTTPException(422,'Could not extract text from this file. Try pasting it instead.') from None
    if '\x00' in text: raise HTTPException(422,'The file contains unsupported binary content.')
    return suggest_sections(text)


@router.post('/preview')
async def preview(request:Request, format:Literal['pdf','docx','txt'], uid=Depends(current_user)):
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>MAX_BYTES: raise HTTPException(413,'File exceeds 2 MB.')
        raw.extend(chunk)
    sections=await run_in_threadpool(extract_text,bytes(raw),format)
    return {'sections':sections}


@router.post('/commit',status_code=201)
def commit(data:ReviewedImport, uid=Depends(current_user)):
    if sum(len(s.content) for s in data.sections)>MAX_TEXT:
        raise HTTPException(422,'Total imported text exceeds 15,000 characters.')
    # New freeform blocks only; do not overwrite or guess structured profile fields.
    # All blocks and the independent resume snapshot are created in one transaction.
    with Session() as db:
        ids=[]
        for section in data.sections:
            row=Item(kind='blocks',user_id=uid,payload=json.dumps(section.model_dump(),ensure_ascii=False))
            db.add(row);db.flush();ids.append(row.id)
        base={'title':data.title,'block_ids':ids}
        payload=resume_payload(db,uid,base,{'template':'modern'})
        row=Item(kind='resumes',user_id=uid,payload=json.dumps(payload,ensure_ascii=False));db.add(row);db.flush()
        result={'id':row.id,**payload};db.commit()
        return result
