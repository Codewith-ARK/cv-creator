import { useEffect, useRef, useState } from 'react';
import {useConfirmation} from '@/components/shared/confirmation';
import {Accordion,AccordionItem,AccordionTrigger,AccordionContent} from '@/components/ui/accordion';
import { ArrowDown, ArrowUp, ArrowLeft, FileText, GripVertical, Plus, RefreshCw, Trash2, MoreHorizontal, Settings2 } from 'lucide-react';
import { toast } from 'sonner';
import { EditorCard, StudioFrame } from './studio-frame';
import {DocumentLibrary} from './document-library';
import {DropdownMenu,DropdownMenuTrigger,DropdownMenuContent,DropdownMenuItem,DropdownMenuSeparator} from '@/components/ui/dropdown-menu';
import { profilePresentation, resumeText } from './presentation';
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
  async function save(manual=false){
    if(inFlight.current||!draft.title.trim())return;
    inFlight.current=true;setBusy(true);setError('');
    try {const next=await persistRef.current(draft,rev);setRev(next);setSaved(draft);if(manual)toast.success('Document saved');}
    catch(e){setError(e instanceof Error?e.message:'Save failed. Your edits are still here.');toast.error('Document could not be saved',{description:'Your edits are still in the editor.'});}
    finally{inFlight.current=false;setBusy(false);}
  }
  useEffect(()=>{onDirty(dirty||busy);return()=>onDirty(false)},[dirty,busy,onDirty]);
  useEffect(()=>{if(!dirty&&!busy)return;const before=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=''};window.addEventListener('beforeunload',before);return()=>window.removeEventListener('beforeunload',before)},[dirty,busy]);
  useEffect(()=>{if(!autosave||!dirty||busy||error||!draft.title.trim())return;const timer=window.setTimeout(()=>void save(),1200);return()=>window.clearTimeout(timer)},[autosave,draft,dirty,busy,error,rev]);
  return {draft,setDraft,dirty,busy,error,save,rev};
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
  return <StudioFrame kind="resume" busy={busy} dirty={dirty} error={error} legacy={legacy} canSave={!missing&&!!draft.title.trim()&&(dirty||legacy)} save={()=>void state.save(true)} download={()=>download('resumes',resume.id)} content={resumeText(draft.snapshot)} onDelete={onDelete} onDuplicate={()=>onDuplicate(resume)} paper={<ResumePaper blocks={draft.snapshot} template={draft.template}/>}>
      {legacy&&<Alert><AlertDescription>This older résumé still links to live Vault records. Save a frozen copy to make it independent.{missing?' Some source records are unavailable; restore them before saving.':''}</AlertDescription></Alert>}
      <div className="rounded-lg border bg-card"><div className="flex items-center justify-between gap-2 border-b p-3"><div><strong className="text-sm">Document sections</strong><p className="text-xs text-muted-foreground">{draft.snapshot.length} selected · edit or reorder</p></div><DropdownMenu><DropdownMenuTrigger asChild><Button variant="ghost" size="icon" aria-label="Section actions"><MoreHorizontal className="size-4"/></Button></DropdownMenuTrigger><DropdownMenuContent align="end"><DropdownMenuItem disabled={busy||!draft.snapshot.length} onSelect={()=>void refresh()}><RefreshCw className="size-4"/>Refresh from Vault</DropdownMenuItem></DropdownMenuContent></DropdownMenu></div>
      {draft.snapshot.map((b,i)=><div key={b.id} className="border-b p-3 last:border-b-0" draggable={!busy} onDragStart={()=>setDrag(i)} onDragOver={e=>e.preventDefault()} onDrop={()=>{if(drag!==null)move(drag,i);setDrag(null)}} onDragEnd={()=>setDrag(null)}><div className="flex items-center gap-1"><GripVertical size={15} className="shrink-0 text-muted-foreground"/><Button variant="ghost" type="button" className="h-auto min-w-0 flex-1 flex-col items-start justify-center gap-1 whitespace-normal px-1 py-2 text-left text-sm font-medium" disabled={busy} onClick={()=>setExpanded(expanded===b.id?null:b.id)}><span className="break-words text-left">{b.title}</span><span className="text-xs font-normal text-muted-foreground">{b.category} · {expanded===b.id?'Collapse':'Edit section'}</span></Button><DropdownMenu><DropdownMenuTrigger asChild><Button size="icon" variant="ghost" aria-label={'Actions for '+b.title} disabled={busy}><MoreHorizontal className="size-4"/></Button></DropdownMenuTrigger><DropdownMenuContent align="end"><DropdownMenuItem disabled={i===0} onSelect={()=>move(i,i-1)}><ArrowUp className="size-4"/>Move up</DropdownMenuItem><DropdownMenuItem disabled={i===draft.snapshot.length-1} onSelect={()=>move(i,i+1)}><ArrowDown className="size-4"/>Move down</DropdownMenuItem><DropdownMenuSeparator/><DropdownMenuItem className="text-destructive" onSelect={()=>replace(draft.snapshot.filter(x=>x.id!==b.id))}><Trash2 className="size-4"/>Remove section</DropdownMenuItem></DropdownMenuContent></DropdownMenu></div>{expanded===b.id&&<div className="mt-3 grid gap-2"><Label htmlFor={'section-title-'+b.id}>Section title</Label><Input id={'section-title-'+b.id} value={b.title} disabled={busy} maxLength={400} onChange={e=>replace(draft.snapshot.map(s=>s.id===b.id?{...s,title:e.target.value}:s))}/><Label htmlFor={'section-content-'+b.id}>Document-specific content</Label><Textarea id={'section-content-'+b.id} disabled={busy} value={b.content} rows={7} maxLength={150000} onChange={e=>replace(draft.snapshot.map(s=>s.id===b.id?{...s,content:e.target.value}:s))}/><p className="text-xs text-muted-foreground">Edits here do not change your Vault.</p></div>}</div>)}
      <Accordion type="single" collapsible className="px-3"><AccordionItem value="source" className="border-0"><AccordionTrigger>Add from Career Vault</AccordionTrigger><AccordionContent><Input className="mt-3" aria-label="Search source blocks" placeholder="Search records…" value={query} onChange={e=>setQuery(e.target.value)}/><div className="mt-2 grid max-h-60 gap-1 overflow-auto">{available.map(b=><Button key={b.id} variant="ghost" className="h-auto justify-start whitespace-normal text-left" disabled={busy||draft.snapshot.length>=200} onClick={()=>replace([...draft.snapshot,b])}><Plus size={14}/><span className="flex-1">{b.title}</span><Badge variant="secondary">{b.category}</Badge></Button>)}{!available.length&&<p className="p-2 text-xs text-muted-foreground">No matching available records.</p>}</div></AccordionContent></AccordionItem></Accordion></div>
      <Accordion type="single" collapsible className="rounded-lg border bg-card px-3"><AccordionItem value="settings" className="border-0"><AccordionTrigger className="py-3"><span className="flex items-center gap-2"><Settings2 className="size-4 text-muted-foreground"/>Document settings</span></AccordionTrigger><AccordionContent className="grid gap-4"><div className="grid gap-2"><Label htmlFor="document-title">Document title</Label><Input id="document-title" disabled={busy} value={draft.title} maxLength={200} onChange={e=>setDraft(d=>({...d,title:e.target.value}))}/></div>
      <div className="grid gap-2"><Label htmlFor="document-template">Template</Label><Select value={draft.template} disabled={busy} onValueChange={v=>setDraft(d=>({...d,template:v as Template}))}><SelectTrigger id="document-template"><SelectValue/></SelectTrigger><SelectContent><SelectItem value="classic">Classic · serif</SelectItem><SelectItem value="modern">Modern · sans serif</SelectItem><SelectItem value="compact">Compact · dense</SelectItem></SelectContent></Select></div>
      <div className="flex items-center gap-2"><Checkbox id="document-auto" checked={auto} disabled={legacy||busy} onCheckedChange={v=>setAuto(v===true)}/><Label htmlFor="document-auto">Autosave edits</Label></div>
      </AccordionContent></AccordionItem></Accordion>
  </StudioFrame>;
}
function ResumePaper({blocks,template}:{blocks:Block[];template:Template}){
  // Group adjacent records by category without changing the chosen document order.
  return <article className={'paper paper-'+template} aria-label="Résumé preview">{blocks.map((b,i)=>{
    const p=profilePresentation(b);
    if(b.category==='Personal')return <section key={b.id} className="paper-profile"><h2>{b.title}</h2>{p.contacts.length>0&&<p className="paper-contacts">{p.contacts.join(' · ')}</p>}<div className="whitespace-pre-wrap">{p.body}</div></section>;
    return <section key={b.id} className="paper-entry">{(i===0||blocks[i-1].category!==b.category)&&<h3 className="paper-section-heading">{b.category}</h3>}{b.title!==b.category&&<div className="paper-entry-title">{b.title}</div>}<div>{b.content}</div></section>;
  })}{!blocks.length&&<p>Add sections from your Career Vault.</p>}</article>;
}
function LetterEditor({letter,api,onSaved,onDirty,download,onDelete}:{letter:Letter;api:Api;onSaved:(r:Letter)=>void;onDirty:(v:boolean)=>void;download:DownloadFn;onDelete:()=>void}){
  const state=useDraft({title:letter.title,content:letter.content},letter.revision,async(d,revision)=>{const r:Letter=await api('/letters/'+letter.id,'PUT',{...d,revision});onSaved(r);return r.revision},onDirty);
  const {draft,setDraft,busy,dirty,error}=state;
  return <StudioFrame kind="letter" busy={busy} dirty={dirty} error={error} canSave={dirty&&!!draft.title.trim()} save={()=>void state.save(true)} download={()=>download('letters',letter.id)} content={draft.content} onDelete={onDelete} paper={<article className="paper paper-modern" aria-label="Letter preview"><div className="paper-letter">{draft.content}</div></article>}>
    <div className="grid gap-2"><Label htmlFor="letter-title">Document title</Label><Input id="letter-title" value={draft.title} maxLength={200} disabled={busy} onChange={e=>setDraft(d=>({...d,title:e.target.value}))}/></div>
    <EditorCard title="Letter content" description="Your changes are saved automatically."><Label htmlFor="letter-body">Message</Label><Textarea id="letter-body" className="min-h-[24rem] resize-y leading-relaxed" rows={16} value={draft.content} maxLength={30000} disabled={busy} onChange={e=>setDraft(d=>({...d,content:e.target.value}))}/><p className="text-right text-xs text-muted-foreground tabular-nums">{draft.content.length.toLocaleString()} / 30,000</p></EditorCard>
  </StudioFrame>;
}
export function LetterStudio({letters,api,onChange,onDirty,download}:{letters:Letter[];api:Api;onChange:(letters:Letter[])=>void;onDirty:(v:boolean)=>void;download:DownloadFn}){
  const confirmAction=useConfirmation();
  const [active,setActive]=useState<number|null>(null),[dirty,setDirty]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('');
  const selected=letters.find(l=>l.id===active);
  const notify=useRef(onDirty);notify.current=onDirty;
  const updateDirty=useRef((value:boolean)=>{setDirty(value);notify.current(value)}).current;
  async function create(){setBusy(true);setError('');try{const l:Letter=await api('/letters','POST',{title:'Untitled cover letter',content:'Dear Hiring Team,\n\n[Introduce yourself and explain why you are interested in the role.]\n\n[Describe relevant experience and achievements.]\n\nThank you for your consideration.\n\nKind regards,\n[Your name]'});onChange([...letters,l]);setActive(l.id);toast.success('Cover letter created')}catch(e){setError(e instanceof Error?e.message:'Could not create letter.');toast.error('Could not create cover letter')}finally{setBusy(false)}}
  async function remove(){if(!selected||!await confirmAction('Delete this cover letter permanently?'))return;setBusy(true);setError('');try{await api('/letters/'+selected.id,'DELETE');onChange(letters.filter(l=>l.id!==selected.id));setActive(null);toast.success('Cover letter deleted')}catch(e){setError(e instanceof Error?e.message:'Could not delete letter.');toast.error('Could not delete cover letter')}finally{setBusy(false)}}
  return <div className="grid gap-4">{error&&<Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}{selected?<><div className="no-print flex flex-wrap items-center gap-3"><Button variant="ghost" size="sm" disabled={busy} onClick={async()=>{if(!dirty||await confirmAction('Leave this letter? Unsaved edits may be lost.'))setActive(null)}}><ArrowLeft className="size-4"/>All cover letters</Button><span className="min-w-0 truncate text-sm font-medium">{selected.title}</span></div><LetterEditor key={selected.id} letter={selected} api={api} onSaved={r=>onChange(letters.map(l=>l.id===r.id?r:l))} onDirty={updateDirty} download={download} onDelete={()=>void remove()}/></>:<><div className="no-print flex justify-end"><Button disabled={busy} onClick={()=>void create()}><Plus className="size-4"/>New cover letter</Button></div><DocumentLibrary kind="cover letter" records={letters.map(l=>({id:l.id,title:l.title,detail:'Independent letter',label:'Draft'}))} onOpen={setActive} disabled={busy}/></>}</div>;
}
