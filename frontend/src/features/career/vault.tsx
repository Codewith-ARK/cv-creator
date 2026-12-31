import { toast } from 'sonner';
'use client';
import {useState} from 'react';
import {useConfirmation} from '@/components/shared/confirmation';
import {type QueryClient,QueryClientProvider,useQuery,useQueryClient} from '@tanstack/react-query';
import {useForm} from 'react-hook-form';
import {z} from 'zod';
import {Button} from '@/components/ui/button';
import {Input} from '@/components/ui/input';
import {Textarea} from '@/components/ui/textarea';
import {Label} from '@/components/ui/label';
import {Sheet,SheetContent,SheetHeader,SheetTitle,SheetDescription,SheetFooter} from '@/components/ui/sheet';
import {Select,SelectContent,SelectItem,SelectTrigger,SelectValue} from '@/components/ui/select';
import {Checkbox} from '@/components/ui/checkbox';
import {Alert,AlertDescription} from '@/components/ui/alert';
import {AlertDialog,AlertDialogContent,AlertDialogHeader,AlertDialogTitle,AlertDialogDescription,AlertDialogFooter,AlertDialogCancel,AlertDialogAction} from '@/components/ui/alert-dialog';
import {Trash2} from 'lucide-react';
import {HeadlineField,ContactEmailField,PhoneField,CountryField,CityField,HEADLINE_LIMIT} from './contact-fields';
import {Accordion,AccordionItem,AccordionTrigger,AccordionContent} from '@/components/ui/accordion';
import {definitions,labels,path,type Value,type Data,type Row,type Api} from './fields';
import {VaultLibrary} from './vault-library';
import type {LibraryData,LegacyBlock} from './library-model';
type Props={api:Api;onChange:()=>Promise<void>;onLegacyEdit:(r:LegacyBlock)=>void;onCustomCreate:(category?:string)=>void;client:QueryClient;accountId:number|null;workspaceBusy?:boolean;onAssemble:(kind:'capsules'|'resumes',ids:number[])=>void};
export function CareerVault(props:Props){
 return <QueryClientProvider client={props.client}><Vault {...props}/></QueryClientProvider>;
}
function Vault({api,onChange,onLegacyEdit,onCustomCreate,accountId,onAssemble,workspaceBusy}:Props){
 const confirmAction=useConfirmation();
 const [error,setError]=useState(''),[busy,setBusy]=useState(false),[draftMeta,setDraftMeta]=useState<{kind:string;id?:number;legacy?:Row}|null>(null),[confirm,setConfirm]=useState<{kind:string;id:number}|null>(null);
 const form=useForm<Data>({defaultValues:{}});
 const values=form.watch();
 const draft=draftMeta?{...draftMeta,data:values}:null;
 function setDraft(next:{kind:string;id?:number;legacy?:Row;data:Data}|null){setDraftMeta(next?{kind:next.kind,id:next.id,legacy:next.legacy}:null);form.reset(next?.data||{});}
 const client=useQueryClient();
 const remote=useQuery<LibraryData>({queryKey:['career-vault',accountId],enabled:accountId!==null,queryFn:()=>api('/api/v1/career/library')});
 const records=remote.data?.records||{};
 async function refresh(){await client.invalidateQueries({queryKey:['career-vault',accountId]});}
 function open(kind:string,row?:Data,legacy?:Row){setError('');const data:Data={};for(const x of definitions[kind]){data[x.key]=row?.[x.key]??(x.type==='boolean'?false:x.type==='list'?[]:x.key==='status'?'ongoing':'')}if(['experiences','educations','projects','certifications','languages'].includes(kind))data.skill_ids=row?.skill_ids??[];if(legacy){data.legacy_id=legacy.id; if('description'in data)data.description=String(legacy.content||'');if(kind==='experiences')data.job_title=String(legacy.title);if(kind==='educations')data.degree=String(legacy.title);if(kind==='projects'||kind==='certifications'||kind==='skill-groups')data.name=String(legacy.title);if(kind==='skill-groups')data.initial_skills=String(legacy.content||'').split(/[,\n]/).map(v=>v.trim()).filter(Boolean);if(kind==='profile')data.summary=String(legacy.content||'')}setDraft({kind,id:row?.id as number|undefined,data,legacy})}
 function change(key:string,value:Value){if(key==='country'&&value!==form.getValues('country'))form.setValue('city','',{shouldDirty:true});form.setValue(key,value,{shouldDirty:true});if(key==='is_current'&&value||key==='status'&&value==='ongoing')form.setValue('end_date','');if(key==='does_not_expire'&&value)form.setValue('expiration_date','');}
 const save=form.handleSubmit(async(data)=>{if(!draftMeta)return;setBusy(true);setError('');try{
  const {kind,id}=draftMeta;const payload={...data};
  const shape:Record<string,z.ZodTypeAny>={};
  for(const x of definitions[kind]){
   if(['month','url','email','select'].includes(x.type||'')&&payload[x.key]==='')payload[x.key]=null;
   if(x.required)shape[x.key]=x.type==='group'?z.number().int().positive():z.string().trim().min(1,`${x.label} is required`);
   if(x.type==='month')shape[x.key]=z.string().regex(/^\d{4}-(0[1-9]|1[0-2])$/,'Use a valid month').nullable().optional().refine(v=>!x.required||!!v,{message:`${x.label} is required`});
   if(x.type==='email')shape[x.key]=z.string().trim().email('Enter a valid email address.').max(254).nullable().optional();
   if(x.key==='headline')shape[x.key]=z.string().max(HEADLINE_LIMIT,`Professional title must be ${HEADLINE_LIMIT} characters or fewer.`);
   if(x.type==='url')shape[x.key]=z.string().url().nullable().optional().refine(v=>!x.required||!!v,{message:`${x.label} is required`});
   if(x.type==='select'&&x.required)shape[x.key]=z.string().refine(v=>(x.options||[]).includes(v),`${x.label} is required`);
  }
  const checked=z.object(shape).passthrough().safeParse(payload);
  if(!checked.success)throw new Error(checked.error.issues.map(i=>i.message).join('; '));
  if(kind==='skill-groups'&&id)delete payload.initial_skills;
  await api(path(kind)+(id&&kind!=='profile'?'/'+id:''),kind==='profile'||id?'PATCH':'POST',payload);
  setDraft(null);toast.success('Career record saved');await refresh();await onChange();
 }catch(e){setError(String(e));toast.error('Could not save record')}finally{setBusy(false)}});
 async function remove(){if(!confirm)return;setBusy(true);try{await api(path(confirm.kind)+'/'+confirm.id,'DELETE');toast.success('Record removed or archived');await refresh();await onChange()}catch(e){setError(String(e))}finally{setConfirm(null);setBusy(false)}}
 async function restore(row:Row){setBusy(true);setError('');try{await api(path(String(row.type))+'/'+row.id+'/restore','POST');toast.success('Record restored');await refresh();await onChange()}catch(e){setError(String(e));toast.error('Could not restore record')}finally{setBusy(false)}}
 return <div className="min-h-[32rem] space-y-5"><VaultLibrary data={remote.data} loading={remote.isPending} fetching={remote.isFetching} error={!draft?(error||String(remote.error||'')):''} busy={busy||!!workspaceBusy} onRetry={()=>{setError('');void refresh()}} onOpen={open} onCustomCreate={onCustomCreate} onLegacyEdit={onLegacyEdit} onRemove={(kind,id)=>setConfirm({kind,id})} onRestore={row=>void restore(row)} onAssemble={onAssemble}/>
 <Sheet open={!!draft} onOpenChange={async v=>{if(!v&&!busy&&(!form.formState.isDirty||await confirmAction('Discard unsaved changes?')))setDraft(null)}}><SheetContent className="w-full overflow-y-auto sm:max-w-lg">{draft&&<><SheetHeader><SheetTitle>{draft.legacy?'Convert':draft.id?'Edit':'Manage'} {labels[draft.kind]}</SheetTitle><SheetDescription>Save structured career information. Live capsules reuse these details; saved résumé snapshots are independent.</SheetDescription></SheetHeader><form onSubmit={save} className="grid gap-4 py-5">{draft.legacy&&<Alert><AlertDescription>Original text: {String(draft.legacy.content)}. Complete the fields before conversion.</AlertDescription></Alert>}{definitions[draft.kind].filter(x=>!(draft.kind==='skill-groups'&&draft.id&&x.key==='initial_skills')).map(x=>{const val=draft.data[x.key];const disabled=x.key==='end_date'&&(!!draft.data.is_current||draft.data.status==='ongoing')||x.key==='expiration_date'&&!!draft.data.does_not_expire;return <div className="grid gap-2" key={x.key}><Label htmlFor={'career-'+x.key}>{x.label}{x.required?' *':''}</Label>{x.key==='headline'?<HeadlineField id={'career-'+x.key} value={String(val||'')} onChange={v=>change(x.key,v)} disabled={busy}/>:x.key==='email'?<ContactEmailField id={'career-'+x.key} value={String(val||'')} onChange={v=>change(x.key,v)} disabled={busy}/>:x.key==='phone'?<PhoneField id={'career-'+x.key} api={api} value={String(val||'')} onChange={v=>change(x.key,v)} disabled={busy}/>:x.key==='country'?<CountryField id={'career-'+x.key} value={String(val||'')} onChange={v=>change(x.key,v)} disabled={busy}/>:x.key==='city'?<CityField id={'career-'+x.key} country={String(draft.data.country||'')} value={String(val||'')} onChange={v=>change(x.key,v)} disabled={busy}/>:x.type==='boolean'?<Checkbox id={'career-'+x.key} checked={!!val} onCheckedChange={v=>change(x.key,v===true)}/>:x.type==='select'||x.type==='group'?<Select value={String(val||'none')} onValueChange={v=>change(x.key,v==='none'?'':x.type==='group'?Number(v):v)}><SelectTrigger id={'career-'+x.key}><SelectValue placeholder="Select"/></SelectTrigger><SelectContent>{!x.required&&<SelectItem value="none">Not specified</SelectItem>}{(x.type==='group'?(records['skill-groups']||[]).map(g=>({value:String(g.id),label:String(g.name)})):(x.options||[]).map(v=>({value:v,label:v}))).map(v=><SelectItem key={v.value} value={v.value}>{v.label}</SelectItem>)}</SelectContent></Select>:x.type==='list'?<div className="space-y-2">{(Array.isArray(val)?val as string[]:[]).map((v,i)=><div key={i} className="flex gap-2"><Input aria-label={`${x.label} ${i+1}`} value={v} onChange={e=>change(x.key,(val as string[]).map((a,j)=>j===i?e.target.value:a))}/><Button type="button" variant="ghost" size="icon" aria-label="Remove line" onClick={()=>change(x.key,(val as string[]).filter((_,j)=>j!==i))}><Trash2 size={14}/></Button></div>)}<Button type="button" variant="outline" onClick={()=>change(x.key,[...(val as string[]||[]),''])}>Add line</Button></div>:x.type==='area'?<Textarea id={'career-'+x.key} rows={4} value={String(val||'')} onChange={e=>change(x.key,e.target.value)}/>:<Input id={'career-'+x.key} required={x.required&&!disabled} disabled={disabled} type={x.type||'text'} value={String(val||'')} onChange={e=>change(x.key,e.target.value)}/>}</div>})}{Array.isArray(draft.data.skill_ids)&&<Accordion type="single" collapsible className="rounded-md border px-3"><AccordionItem value="skills" className="border-0"><AccordionTrigger>Associated skills ({(draft.data.skill_ids as number[]).length} selected)</AccordionTrigger><AccordionContent><div className="grid gap-2">{(records.skills||[]).map(s=><div className="flex items-center gap-2" key={s.id}><Checkbox id={'skill-'+s.id} checked={(draft.data.skill_ids as number[]).includes(s.id)} onCheckedChange={v=>change('skill_ids',v===true?[...(draft.data.skill_ids as number[]),s.id]:(draft.data.skill_ids as number[]).filter(id=>id!==s.id))}/><Label htmlFor={'skill-'+s.id}>{String(s.name)}</Label></div>)}</div></AccordionContent></AccordionItem></Accordion>}{error&&<Alert variant="destructive"><AlertDescription>{error}</AlertDescription></Alert>}<SheetFooter><Button type="button" variant="outline" disabled={busy} onClick={async()=>{if(!form.formState.isDirty||await confirmAction('Discard unsaved changes?'))setDraft(null)}}>Cancel</Button><Button disabled={busy}>{busy?'Saving…':'Save'}</Button></SheetFooter></form></>}</SheetContent></Sheet><AlertDialog open={!!confirm} onOpenChange={v=>{if(!v)setConfirm(null)}}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>Remove from career vault?</AlertDialogTitle><AlertDialogDescription>Archived career records remain available to existing documents. Linked skills cannot be deleted until unlinked.</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>Cancel</AlertDialogCancel><AlertDialogAction onClick={()=>void remove()}>Confirm</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog></div>
}
