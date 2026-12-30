import {Button} from '@/components/ui/button';
import { useEffect, useState } from 'react';
import { Archive, ArrowRight, Check, FileText, Layers, Pause, Play } from 'lucide-react';

const steps = [
  { label:'Collect', title:'Career vault', description:'Keep your experience, skills and projects together.', items:['Product engineering','React & TypeScript','Design system project'], icon:Archive },
  { label:'Curate', title:'Role capsule', description:'Choose the records relevant to a particular role.', items:['Product engineering','React & TypeScript'], icon:Layers },
  { label:'Create', title:'Résumé studio', description:'Arrange your selected blocks into a document.', items:['Product engineering','React & TypeScript'], icon:FileText },
] as const;

export function ProductDemo(){
  const [stage,setStage] = useState(0);
  const [playing,setPlaying] = useState(false);
  useEffect(()=>{if(!playing)return;const media=window.matchMedia('(prefers-reduced-motion: reduce)');if(media.matches){setPlaying(false);return}const timer=window.setInterval(()=>setStage(s=>(s+1)%steps.length),3800);const stop=()=>{if(media.matches)setPlaying(false)};media.addEventListener('change',stop);return ()=>{window.clearInterval(timer);media.removeEventListener('change',stop)}},[playing]);
  const current=steps[stage];
  return <section className="product-demo" aria-label="Interactive product demonstration">
    <div className="demo-glow" aria-hidden="true"/><div className="demo-top"><div className="demo-browser-dots" aria-hidden="true"><i/><i/><i/></div><span>capsule / workspace</span><span className="demo-tag">Illustrative demo</span></div>
    <div className="demo-shell"><aside className="demo-sidebar"><div className="demo-sidebar-logo"><Layers size={17}/> capsule.</div>{steps.map((s,i)=><Button variant="ghost" type="button" key={s.label} onClick={()=>{setPlaying(false);setStage(i)}} aria-pressed={stage===i} className={`h-auto justify-start demo-nav ${stage===i?'selected':''}`}><s.icon size={16}/><span>{s.title}</span></Button>)}<div className="demo-sidebar-footer"><span className="demo-avatar">A</span><span>Example workspace</span></div></aside>
      <div className="demo-content" key={stage}><div className="demo-breadcrumb">WORKSPACE <span>/</span> {current.label.toUpperCase()}</div><h3>{current.title}</h3><p>{current.description}</p>{stage===2?<div className="demo-paper"><div className="demo-paper-title">Alex Morgan</div><div className="demo-paper-subtitle">Software Developer</div><div className="demo-paper-rule"/>{current.items.map(item=><div key={item} className="demo-paper-section"><strong>{item}</strong><div className="demo-line"/><div className="demo-line short"/></div>)}</div>:<div className="demo-records">{current.items.map((item,i)=><div key={item} className="demo-record" style={{animationDelay:`${i*40}ms`}}><span className="demo-record-icon">{stage===1?<Check size={16}/>:<current.icon size={16}/>}</span><div><strong>{item}</strong><small>{stage===0?'Reusable career record':'Included in this capsule'}</small></div><ArrowRight size={15} className="ml-auto opacity-40"/></div>)}</div>}<div className="demo-status"><span/> {stage===0?'3 example records':stage===1?'2 records selected':'Example document preview'}</div></div>
    </div><div className="demo-controls"><div className="demo-steps" aria-label="Demonstration steps">{steps.map((s,i)=><Button variant="ghost" key={s.label} type="button" aria-pressed={stage===i} className="h-auto" onClick={()=>{setPlaying(false);setStage(i)}}><span>0{i+1}</span> {s.label}</Button>)}</div><Button variant="ghost" type="button" className="h-auto demo-play" onClick={()=>setPlaying(v=>!v)} aria-label={playing?'Pause demo':'Play demo'}>{playing?<Pause size={17}/>:<Play size={17}/>}<span>{playing?'Pause':'Play'}</span></Button></div>
  </section>;
}
