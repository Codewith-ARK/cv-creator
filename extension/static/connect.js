// Only injected on the Capsule Hub connection page, never on a job website.
window.addEventListener('message', async event=>{
  if(event.source!==window||event.origin!==location.origin||location.pathname!=='/companion/connect'||event.data?.type!=='capsule-companion-connect')return;
  const {state,token}=event.data;
  if(typeof state!=='string'||typeof token!=='string'||token.length>16384)return;
  try {
    const response=await chrome.runtime.sendMessage({type:'complete-connect',state,token});
    window.postMessage({type:'capsule-companion-result',state,ok:response?.ok===true},location.origin);
  } catch {window.postMessage({type:'capsule-companion-result',state,ok:false},location.origin);}
});
