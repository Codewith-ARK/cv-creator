import { useState, type ReactNode } from 'react';
import { Check, AlertCircle, Cloud, Loader2, Download, FileText, Copy, MoreHorizontal, Trash2, Files, Eye, Pencil } from 'lucide-react';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { DropdownMenu, DropdownMenuTrigger, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator } from '@/components/ui/dropdown-menu';

export function EditorCard({title,description,children,action}:{title:string;description?:string;children:ReactNode;action?:ReactNode}) {
  return <Card className="min-w-0 shadow-none"><CardHeader className="flex flex-row items-start justify-between gap-3 space-y-0 p-4"><div className="min-w-0 space-y-1"><CardTitle className="text-base">{title}</CardTitle>{description&&<CardDescription>{description}</CardDescription>}</div>{action}</CardHeader><CardContent className="grid gap-4 p-4 pt-0">{children}</CardContent></Card>;
}
export function StudioFrame({kind,busy,dirty,error,legacy=false,canSave,save,download,content,onDelete,onDuplicate,children,paper}:{kind:'resume'|'letter';busy:boolean;dirty:boolean;error:string;legacy?:boolean;canSave:boolean;save:()=>void;download:()=>Promise<void>;content:string;onDelete:()=>void;onDuplicate?:()=>void;children:ReactNode;paper:ReactNode}) {
  const [exporting,setExporting]=useState(false),[mobileView,setMobileView]=useState<'edit'|'preview'>('edit');
  const locked=busy||dirty||legacy||exporting;
  async function run(action:()=>Promise<void>,message:string){setExporting(true);try{await action();toast.success(message)}catch{toast.error('Could not complete this action. Please retry.')}finally{setExporting(false)}}
  return <div className="studio-root"><div className="studio-frame rounded-lg border bg-card">
    <div className="no-print studio-toolbar flex flex-wrap items-center justify-between gap-3 border-b p-3">
      <div className="flex min-w-0 flex-1 items-center gap-2 text-sm"><span role="status" className="flex min-w-0 items-center gap-2 text-muted-foreground">{busy?<Loader2 className="size-4 animate-spin"/>:error?<AlertCircle className="size-4 text-destructive"/>:dirty||legacy?<Cloud className="size-4"/>:<Check className="size-4 text-emerald-600 dark:text-emerald-400"/>}{busy?'Saving…':error?'Not saved':dirty?'Unsaved changes':legacy?'Live-linked document':'All changes saved'}</span></div>
      <div className="flex flex-wrap items-center gap-2">{(dirty||legacy||error)&&<Button size="sm" disabled={!canSave||busy} onClick={save}>{legacy?'Save frozen copy':'Save now'}</Button>}
        <DropdownMenu><DropdownMenuTrigger asChild><Button variant="outline" size="sm" disabled={locked}><Download className="size-4"/>Export</Button></DropdownMenuTrigger><DropdownMenuContent align="end"><DropdownMenuItem onSelect={()=>window.print()}><FileText/>Print / Save PDF</DropdownMenuItem><DropdownMenuItem onSelect={()=>void run(download,'Word document downloaded')}><Download/>Download DOCX</DropdownMenuItem><DropdownMenuItem onSelect={()=>void run(()=>navigator.clipboard.writeText(content),'Document text copied')}><Copy/>Copy text</DropdownMenuItem></DropdownMenuContent></DropdownMenu>
        <DropdownMenu><DropdownMenuTrigger asChild><Button variant="ghost" size="icon" aria-label="Document actions" disabled={busy||dirty||exporting}><MoreHorizontal className="size-4"/></Button></DropdownMenuTrigger><DropdownMenuContent align="end">{onDuplicate&&<><DropdownMenuItem disabled={legacy} onSelect={onDuplicate}><Files/>Duplicate version</DropdownMenuItem><DropdownMenuSeparator/></>}<DropdownMenuItem className="text-destructive" onSelect={onDelete}><Trash2/>Delete {kind==='resume'?'résumé':'letter'}</DropdownMenuItem></DropdownMenuContent></DropdownMenu>
      </div>
      {error&&<Alert variant="destructive" className="w-full"><AlertDescription>{error}</AlertDescription></Alert>}
    </div>
    <div className="no-print studio-mobile-nav border-b p-2" aria-label="Document view"><Button size="sm" variant={mobileView==='edit'?'secondary':'ghost'} aria-pressed={mobileView==='edit'} onClick={()=>setMobileView('edit')}><Pencil className="size-4"/>Edit</Button><Button size="sm" variant={mobileView==='preview'?'secondary':'ghost'} aria-pressed={mobileView==='preview'} onClick={()=>setMobileView('preview')}><Eye className="size-4"/>Preview</Button></div>
    <div className="studio-split" data-mobile-view={mobileView}>
      <div className="no-print studio-editor grid content-start gap-4 p-4">{children}</div>
      <div className="studio-preview"><div className="no-print studio-preview-label flex items-center justify-between gap-2 border-b px-4 py-3 text-xs text-muted-foreground"><span className="flex items-center gap-2"><Eye className="size-4"/>Live preview</span><span>A4 · print layout</span></div><div className="studio-canvas">{paper}</div></div>
    </div>
  </div></div>;
}
