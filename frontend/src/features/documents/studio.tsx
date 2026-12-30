import { useEffect, useRef, useState } from 'react';
import {useConfirmation} from '@/components/shared/confirmation';
import {Accordion,AccordionItem,AccordionTrigger,AccordionContent} from '@/components/ui/accordion';
import { ArrowDown, ArrowUp, Download, FileText, GripVertical, Plus, RefreshCw, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Checkbox } from '@/components/ui/checkbox';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

export type Block = {id:number; title:string;category:string;content:string};
export type Collection = {id:number;title:string;block_ids:number[]};
export type Template = 'classic'|'modern'|'compact';
export type Resume = Collection & {snapshot?:Block[];revision?:number;template?:Template};
export type Letter = {id:number;title:string;content:string;revision:number};
type Api = (path:string,method?:string,data?:unknown)=>Promise<any>;
type DownloadFn = (kind:'resumes'|'letters',id:number)=>Promise<void>;

// A single in-flight save; changes are debounced and never silently retried after errors.
function useDraft<T extends {title:string}>(initial:T, revision:number, persist:(draft:T,revision:number)=>Promise<number>, onDirty:(dirty:boolean)=>void, autosave=true) {
  const [draft,setDraft]=useState(initial),[saved,setSaved]=useState(initial),[rev,setRev]=useState(revision),[busy,setBusy]=useState(false),[error,setError]=useState('');
  const inFlight=useRef(false);
  const dirty=JSON.stringify(draft)!==JSON.stringify(saved);
  const persistRef=useRef(persist);persistRef.current=persist;
  async function save(){
    if(inFlight.current||!draft.title.trim())return;
    inFlight.current=true;setBusy(true);setError('');
    try {const next=await persistRef.current(draft,rev);setRev(next);setSaved(draft);}
    catch(e){setError(e instanceof Error?e.message:'Save failed. Your edits are still here.');}
    finally{inFlight.current=false;setBusy(false);}
  }
  useEffect(()=>{onDirty(dirty||busy);return()=>onDirty(false)},[dirty,busy,onDirty]);
  useEffect(()=>{if(!dirty&&!busy)return;const before=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=''};window.addEventListener('beforeunload',before);return()=>window.removeEventListener('beforeunload',before)},[dirty,busy]);
  useEffect(()=>{if(!autosave||!dirty||busy||error||!draft.title.trim())return;const timer=window.setTimeout(()=>void save(),1200);return()=>window.clearTimeout(timer)},[autosave,draft,dirty,busy,error,rev]);
  return {draft,setDraft,dirty,busy,error,save,rev};
}
function Status({busy,dirty,error,legacy=false}:{busy:boolean;dirty:boolean;error:string;legacy?:boolean}){
  return <div className="space-y-2"><p role="status" className="text-xs text-muted-foreground">{busy?'Saving…':error?'Not saved':dirty?'Unsaved changes':legacy?'Live-linked legacy document':'Saved'}</p>{error&&<Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}</div>;
}
function ExportActions({disabled,download,content}:{disabled:boolean;download:()=>Promise<void>;content:string}){
  const [error,setError]=useState(''),[busy,setBusy]=useState(false);
  async function run(fn:()=>Promise<void>){setBusy(true);setError('');try{await fn()}catch(e){setError(e instanceof Error?e.message:'Export failed.')}finally{setBusy(false)}}
  return <div className="grid gap-2"><div className="flex flex-wrap gap-2"><Button disabled={disabled||busy} onClick={()=>window.print()}><Download size={15}/>Print / PDF</Button><Button variant="outline" disabled={disabled||busy} onClick={()=>void run(download)}>DOCX</Button><Button variant="outline" disabled={disabled||busy} onClick={()=>void run(()=>navigator.clipboard.writeText(content))}>Copy text</Button></div>{error&&<p role="alert" className="text-sm text-destructive">{error}</p>}</div>;
}
export function ResumeStudio({resume,blocks,api,onSaved,onDirty,download,onDelete,onDuplicate}:{resume:Resume;blocks:Block[];api:Api;onSaved:(r:Resume)=>void;onDirty:(v:boolean)=>void;download:DownloadFn;onDelete:()=>void;onDuplicate:(r:Resume)=>void}){
  const confirmAction=useConfirmation();
  const live=resume.block_ids.map(id=>blocks.find(b=>b.id===id)).filter((b):b is Block=>!!b);
  const [legacy,setLegacy]=useState(resume.snapshot===undefined),[auto,setAuto]=useState(true),[query,setQuery]=useState(''),[drag,setDrag]=useState<number|null>(null),[expanded,setExpanded]=useState<number|null>(null);
  const state=useDraft({title:resume.title,template:resume.template||'classic' as Template,snapshot:resume.snapshot??live},resume.revision??0,async(d,revision)=>{const updated:Resume=await api('/resumes/'+resume.id,'PUT',{...d,block_ids:d.snapshot.map(b=>b.id),revision});onSaved(updated);setLegacy(false);return updated.revision!},onDirty,auto&&!legacy);
  const {draft,setDraft,busy,dirty,error}=state;
  const missing=legacy&&live.length!==resume.block_ids.length;
  const available=blocks.filter(b=>!draft.snapshot.some(s=>s.id===b.id)&&`${b.title} ${b.category} ${b.content}`.toLowerCase().includes(query.toLowerCase()));
  function replace(snapshot:Block[]){setDraft(d=>({...d,snapshot}))}
  function move(from:number,to:number){if(busy||from===to||to<0||to>=draft.snapshot.length)return;const next=[...draft.snapshot];next.splice(to,0,next.splice(from,1)[0]);replace(next)}
  async function refresh(){if(await confirmAction('Replace all document-specific edits with current Vault content?'))replace(draft.snapshot.map(b=>blocks.find(s=>s.id===b.id)||b))}
  return <div className="grid items-start gap-6 xl:grid-cols-[minmax(260px,340px)_minmax(0,1fr)]">
    <div className="no-print grid gap-4">
      {legacy&&<Alert><AlertDescription>This older résumé still links to live Vault records. Save a frozen copy to make it independent.{missing?' Some source records are unavailable; restore them before saving.':''}</AlertDescription></Alert>}
      <div className="grid gap-2"><Label htmlFor="document-title">Document title</Label><Input id="document-title" disabled={busy} value={draft.title} maxLength={200} onChange={e=>setDraft(d=>({...d,title:e.target.value}))}/></div>
      <div className="grid gap-2"><Label htmlFor="document-template">Template</Label><Select value={draft.template} disabled={busy} onValueChange={v=>setDraft(d=>({...d,template:v as Template}))}><SelectTrigger id="document-template"><SelectValue/></SelectTrigger><SelectContent><SelectItem value="classic">Classic · serif</SelectItem><SelectItem value="modern">Modern · sans serif</SelectItem><SelectItem value="compact">Compact · dense</SelectItem></SelectContent></Select></div>
      <div className="flex items-center gap-2"><Checkbox id="document-auto" checked={auto} disabled={legacy||busy} onCheckedChange={v=>setAuto(v===true)}/><Label htmlFor="document-auto">Autosave edits</Label></div>
      <Status busy={busy} dirty={dirty} error={error} legacy={legacy}/>
      <Button disabled={busy||missing||!draft.title.trim()||(!dirty&&!legacy)} onClick={()=>void state.save()}>{legacy?'Save frozen copy':'Save changes'}</Button>
      <div className="rounded-lg border bg-card"><div className="flex items-center justify-between gap-2 border-b p-3"><strong className="text-sm">Document sections</strong><Button variant="ghost" size="sm" disabled={busy||!draft.snapshot.length} onClick={refresh}><RefreshCw size={14}/>Refresh</Button></div>
      {draft.snapshot.map((b,i)=><div key={b.id} className="border-b p-3 last:border-b-0" draggable={!busy} onDragStart={()=>setDrag(i)} onDragOver={e=>e.preventDefault()} onDrop={()=>{if(drag!==null)move(drag,i);setDrag(null)}} onDragEnd={()=>setDrag(null)}><div className="flex items-center gap-1"><GripVertical size={15} className="shrink-0 text-muted-foreground"/><Button variant="ghost" type="button" className="min-w-0 flex-1 justify-start truncate px-1 text-left text-sm font-medium hover:underline" disabled={busy} onClick={()=>setExpanded(expanded===b.id?null:b.id)}>{b.title}</Button><Button size="icon" variant="ghost" aria-label={'Move '+b.title+' up'} disabled={busy||i===0} onClick={()=>move(i,i-1)}><ArrowUp size={14}/></Button><Button size="icon" variant="ghost" aria-label={'Move '+b.title+' down'} disabled={busy||i===draft.snapshot.length-1} onClick={()=>move(i,i+1)}><ArrowDown size={14}/></Button><Button size="icon" variant="ghost" aria-label={'Remove '+b.title} disabled={busy} onClick={()=>replace(draft.snapshot.filter(s=>s.id!==b.id))}><Trash2 size={14}/></Button></div>{expanded===b.id&&<div className="mt-3 grid gap-2"><Label htmlFor={'section-title-'+b.id}>Section title</Label><Input id={'section-title-'+b.id} value={b.title} disabled={busy} maxLength={400} onChange={e=>replace(draft.snapshot.map(s=>s.id===b.id?{...s,title:e.target.value}:s))}/><Label htmlFor={'section-content-'+b.id}>Document-specific content</Label><Textarea id={'section-content-'+b.id} disabled={busy} value={b.content} rows={7} maxLength={150000} onChange={e=>replace(draft.snapshot.map(s=>s.id===b.id?{...s,content:e.target.value}:s))}/><p className="text-xs text-muted-foreground">Edits here do not change your Vault.</p></div>}</div>)}
      <Accordion type="single" collapsible className="px-3"><AccordionItem value="source" className="border-0"><AccordionTrigger>Add from Career Vault</AccordionTrigger><AccordionContent><Input className="mt-3" aria-label="Search source blocks" placeholder="Search records…" value={query} onChange={e=>setQuery(e.target.value)}/><div className="mt-2 grid max-h-60 gap-1 overflow-auto">{available.map(b=><Button key={b.id} variant="ghost" className="h-auto justify-start whitespace-normal text-left" disabled={busy||draft.snapshot.length>=200} onClick={()=>replace([...draft.snapshot,b])}><Plus size={14}/><span className="flex-1">{b.title}</span><Badge variant="secondary">{b.category}</Badge></Button>)}{!available.length&&<p className="p-2 text-xs text-muted-foreground">No matching available records.</p>}</div></AccordionContent></AccordionItem></Accordion></div>
      <ExportActions disabled={dirty||busy||legacy} download={()=>download('resumes',resume.id)} content={draft.snapshot.map(b=>b.title+'\n'+b.content).join('\n\n')}/>
      <div className="flex flex-wrap gap-2"><Button variant="outline" disabled={busy||dirty||legacy} onClick={()=>onDuplicate(resume)}>Duplicate version</Button><Button variant="outline" disabled={busy||dirty} onClick={onDelete}>Delete</Button></div>
    </div>
    <article className={'paper paper-'+draft.template} aria-label="Résumé preview">{draft.snapshot.map(b=><section key={b.id}>{b.category==='Personal'?<h2>{b.title}</h2>:<h3>{b.title}</h3>}{b.content}</section>)}{!draft.snapshot.length&&<p className="text-muted-foreground">Add sections from your Career Vault.</p>}</article>
  </div>;
}
function LetterEditor({letter,api,onSaved,onDirty,download,onDelete}:{letter:Letter;api:Api;onSaved:(r:Letter)=>void;onDirty:(v:boolean)=>void;download:DownloadFn;onDelete:()=>void}){
  const state=useDraft({title:letter.title,content:letter.content},letter.revision,async(d,revision)=>{const r:Letter=await api('/letters/'+letter.id,'PUT',{...d,revision});onSaved(r);return r.revision},onDirty);
  const {draft,setDraft,busy,dirty,error}=state;
  return <div className="grid items-start gap-6 lg:grid-cols-2"><div className="no-print grid gap-3"><Label htmlFor="letter-title">Title</Label><Input id="letter-title" value={draft.title} maxLength={200} disabled={busy} onChange={e=>setDraft(d=>({...d,title:e.target.value}))}/><Label htmlFor="letter-body">Letter content</Label><Textarea id="letter-body" rows={16} value={draft.content} maxLength={30000} disabled={busy} onChange={e=>setDraft(d=>({...d,content:e.target.value}))}/><Status busy={busy} dirty={dirty} error={error}/><Button disabled={!dirty||busy||!draft.title.trim()} onClick={()=>void state.save()}>Save now</Button><ExportActions disabled={busy||dirty} download={()=>download('letters',letter.id)} content={draft.content}/><Button variant="outline" disabled={busy||dirty} onClick={onDelete}>Delete letter</Button></div><article className="paper paper-modern" aria-label="Letter preview"><section>{draft.content}</section></article></div>;
}
export function LetterStudio({letters,api,onChange,onDirty,download}:{letters:Letter[];api:Api;onChange:(letters:Letter[])=>void;onDirty:(v:boolean)=>void;download:DownloadFn}){
  const confirmAction=useConfirmation();
  const [active,setActive]=useState<number|null>(null),[dirty,setDirty]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
  const selected=letters.find(l=>l.id===active)||letters[0];
  const notify=useRef(onDirty);notify.current=onDirty;
  const updateDirty=useRef((value:boolean)=>{setDirty(value);notify.current(value)}).current;
  async function create(){setBusy(true);setError('');try{const l:Letter=await api('/letters','POST',{title:'Untitled cover letter',content:'Dear Hiring Team,\n\n[Introduce yourself and explain why you are interested in the role.]\n\n[Describe relevant experience and achievements.]\n\nThank you for your consideration.\n\nKind regards,\n[Your name]'});onChange([...letters,l]);setActive(l.id)}catch(e){setError(e instanceof Error?e.message:'Could not create letter.')}finally{setBusy(false)}}
  async function remove(){if(!selected||!await confirmAction('Delete this cover letter permanently?'))return;setBusy(true);setError('');try{await api('/letters/'+selected.id,'DELETE');onChange(letters.filter(l=>l.id!==selected.id));setActive(null)}catch(e){setError(e instanceof Error?e.message:'Could not delete letter.')}finally{setBusy(false)}}
  return <div className="grid gap-4"><div className="no-print flex flex-wrap gap-2 items-center">{selected&&<Select value={String(selected.id)} disabled={dirty||busy} onValueChange={v=>setActive(Number(v))}><SelectTrigger className="max-w-sm" aria-label="Choose letter"><SelectValue/></SelectTrigger><SelectContent>{letters.map(l=><SelectItem key={l.id} value={String(l.id)}>{l.title}</SelectItem>)}</SelectContent></Select>}<Button disabled={busy||dirty} onClick={()=>void create()}><FileText size={15}/>New cover letter</Button></div>{error&&<Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}{selected?<LetterEditor key={selected.id} letter={selected} api={api} onSaved={r=>onChange(letters.map(l=>l.id===r.id?r:l))} onDirty={updateDirty} download={download} onDelete={()=>void remove()}/>:<div className="rounded-lg border border-dashed p-10 text-center text-sm text-muted-foreground">Create a letter and tailor it to the role.</div>}</div>;
}
