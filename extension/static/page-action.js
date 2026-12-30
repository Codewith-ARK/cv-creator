// Executed only after an explicit action using activeTab. No credentials reach this function.
// Self-contained because chrome.scripting serializes the function.
export function pageAction(operation, payload){
  const labels={firstName:['first name','given name','firstname'],lastName:['last name','family name','surname','lastname'],fullName:['full name','your name','name'],email:['email','email address','e mail'],phone:['phone','phone number','telephone','mobile','mobile number'],website:['website','portfolio','portfolio url','personal website'],linkedin:['linkedin','linkedin url','linkedin profile','linked in','linked in url','linked in profile'],github:['github','github url','github profile','git hub','git hub url','git hub profile'],city:['city','current city'],country:['country','country of residence']};
  const ac={'given-name':'firstName','family-name':'lastName','name':'fullName','email':'email','tel':'phone','url':'website','address-level2':'city','country-name':'country'};
  const norm=x=>String(x||'').replace(/([a-z])([A-Z])/g,'$1 $2').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  const sensitive=/\b(password|secret|otp|captcha|ssn|passport|national id|birth|gender|race|ethnicity|disability|veteran|salary|compensation|reference|referrer|recruiter|employer|company|supervisor|manager|alternate|secondary|billing|coworker|contact person|emergency|sponsor|citizenship|work authorization|confirm|verify)\b/;
  function describe(el){
    if(!(el instanceof HTMLInputElement)||!['text','email','tel','url'].includes(el.type)||el.disabled||el.readOnly||el.closest('[inert],[hidden],[aria-hidden="true"],[aria-disabled="true"],[aria-readonly="true"]')||!el.getClientRects().length)return null;
    if(typeof el.checkVisibility==='function'&&!el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}))return null;
    const style=getComputedStyle(el);if(style.visibility!=='visible'||style.opacity==='0')return null;
    const labelled=(el.getAttribute('aria-labelledby')||'').split(/\s+/).map(id=>document.getElementById(id)?.textContent||'');
    const explicit=[...Array.from(el.labels||[],l=>l.textContent),el.getAttribute('aria-label'),...labelled].map(norm).filter(Boolean);
    const fallback=[el.name,el.id,el.placeholder].map(norm).filter(Boolean);
    const group=el.closest('fieldset');const legend=group?.querySelector('legend')?.textContent||'';
    if(sensitive.test([...explicit,...fallback,el.autocomplete,norm(legend)].join(' ')))return null;
    const terms=explicit.length?explicit:fallback;
    const matches=Object.entries(labels).filter(([,values])=>terms.some(t=>values.includes(t))).map(([k])=>k);
    const auto=ac[el.autocomplete.toLowerCase().split(/\s+/).at(-1)];
    if(matches.length>1||(auto&&matches.length&&auto!==matches[0]))return null;
    const key=matches[0]||(!explicit.length?auto:null);if(!key)return null;
    if(el.type==='email'&&key!=='email'||el.type==='tel'&&key!=='phone'||el.type==='url'&&!['website','linkedin','github'].includes(key))return null;
    return {key,label:(explicit[0]||fallback[0]||key).slice(0,80),signature:JSON.stringify([key,explicit,fallback,el.autocomplete,el.type])};
  }
  const current=globalThis.__capsuleCompanionScan;
  if(operation==='scan'){
    const entries=[];const keys=new Set(payload.keys);const inputs=[...document.querySelectorAll('input')].slice(0,500);
    for(const el of inputs){const d=describe(el);if(d&&keys.has(d.key))entries.push({el,...d,id:crypto.randomUUID()});}
    // Multiple identical fields are ambiguous (e.g. applicant and another contact).
    const unique=entries.filter(e=>!e.el.value&&entries.filter(x=>x.key===e.key).length===1);
    globalThis.__capsuleCompanionScan={id:payload.id,entries:unique,changes:[],url:location.href};
    return {matches:unique.map(({id,key,label})=>({id,key,label})),eligible:entries.filter(e=>!e.el.value).length};
  }
  if(!current||current.id!==payload.id||current.url!==location.href)return {stale:true,count:0};
  const setValue=(el,value)=>{Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(el,value);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));};
  let count=0;
  if(operation==='fill'){
    for(const entry of current.entries){const value=payload.values[entry.id],el=entry.el,d=describe(el);if(typeof value!=='string'||!value||value.length>400||!el.isConnected||el.value||d?.signature!==entry.signature||(el.maxLength>=0&&value.length>el.maxLength))continue;
      const probe=el.cloneNode(false);probe.value=value;if(probe.value!==value||!probe.checkValidity()||(el.minLength>=0&&value.length<el.minLength))continue;
      setValue(el,value);if(el.isConnected&&el.value===value){current.changes.push({el,value,signature:entry.signature});count++;}}
  }else if(operation==='undo'){
    for(const change of current.changes){if(change.el.isConnected&&change.el.value===change.value&&describe(change.el)?.signature===change.signature){setValue(change.el,'');if(!change.el.value)count++;}}
    current.changes=[];
  }
  return {count};
}
