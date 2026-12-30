// Pure functions shared by the service worker and fixture tests.
export const WEB = 'https://cv-creator-frontend.vercel.app';
export const API = 'https://cv-creator-eta-puce.vercel.app';
export const FIELD_LABELS = {firstName:'First name',lastName:'Last name',fullName:'Full name',email:'Email',phone:'Phone',website:'Website',linkedin:'LinkedIn',github:'GitHub',city:'City',country:'Country'};
export function allowedPage(url) {
  try {
    const u=new URL(url),host=u.hostname.toLowerCase();
    if (u.protocol==='http:' && ['localhost','127.0.0.1'].includes(host)) return true;
    if(u.protocol!=='https:' || u.origin===WEB || u.origin===API || /(^|\.)(linkedin|indeed)\./i.test(host)) return false;
    return true; // Not a policy certification: explicit per-page permission confirmation required.
  } catch {return false;}
}
const aliases={'first name':'firstName','given name':'firstName','firstname':'firstName','last name':'lastName','family name':'lastName','surname':'lastName','lastname':'lastName','name':'fullName','full name':'fullName','email':'email','email address':'email','e mail':'email','phone':'phone','phone number':'phone','telephone':'phone','mobile':'phone','mobile number':'phone','website':'website','portfolio':'website','portfolio url':'website','linkedin':'linkedin','linkedin url':'linkedin','linkedin profile':'linkedin','linked in':'linkedin','linked in url':'linkedin','linked in profile':'linkedin','github':'github','github url':'github','git hub':'github','git hub url':'github','git hub profile':'github','city':'city','country':'country'};
function normalize(x){return x.replace(/([a-z])([A-Z])/g,'$1 $2').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();}
function safeValue(key,v){
  if(typeof v!=='string'||!v.trim()||v.length>400||/[\r\n]/.test(v))return null;
  if(['website','linkedin','github'].includes(key)){try{const u=new URL(v);if(!['https:','http:'].includes(u.protocol)||u.username||u.password)return null;}catch{return null;}}
  return v.trim();
}
export function capsuleData(blocks,capsules,profile,links,choice){
  const c=capsules.find(x=>String(x.id)===choice);
  const selected=choice==='all'?blocks:c?c.block_ids.map(id=>c.overrides?.find(x=>x.id===id)||blocks.find(x=>x.id===id)).filter(Boolean):[];
  const candidates=new Map();
  const add=(key,value)=>{const v=safeValue(key,value);if(!v)return;if(!candidates.has(key))candidates.set(key,new Set());candidates.get(key).add(v);};
  // Prefer the typed profile for the unrestricted workspace. For a capsule, never leak excluded fields.
  if(choice==='all'&&profile){
    for(const [k,v] of Object.entries({firstName:profile.first_name,lastName:profile.last_name,fullName:[profile.first_name,profile.middle_name,profile.last_name].filter(Boolean).join(' '),email:profile.email,phone:profile.phone,website:profile.website,city:profile.city,country:profile.country}))add(k,v);
    for(const l of links||[]){const normalized=normalize(l.label||'');const key=Object.hasOwn(aliases,normalized)?aliases[normalized]:null;if(['linkedin','github','website'].includes(key))add(key,l.url);}
  }else for(const b of selected.filter(x=>x.category==='Personal'))for(const line of b.content.split('\n')){
    const i=line.indexOf(':');if(i<1)continue;const normalized=normalize(line.slice(0,i));const key=Object.hasOwn(aliases,normalized)?aliases[normalized]:null;if(key)add(key,line.slice(i+1).trim());
  }
  const fields={};for(const [key,values] of candidates)if(values.size===1)fields[key]=[...values][0];
  return {fields,answers:selected.filter(b=>b.category==='Answers').map(b=>({id:b.id,title:b.title,content:b.content})),ambiguous:[...candidates].filter(([,v])=>v.size>1).map(([k])=>k)};
}
