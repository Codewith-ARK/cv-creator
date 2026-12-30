import {WEB,API,allowedPage,capsuleData} from './matching.js';
import {pageAction} from './page-action.js';
chrome.sidePanel.setPanelBehavior({openPanelOnActionClick:true}).catch(()=>{});
const session=chrome.storage.session;
let scan=null;
let epoch=0;
let consuming=false;
function expiry(token){try{const part=token.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');const exp=JSON.parse(atob(part)).exp;return Number.isFinite(exp)?exp*1000:0;}catch{return 0;}}
async function privateGet(path,token){
  const r=await fetch(API+path,{headers:{Authorization:`Bearer ${token}`},cache:'no-store',redirect:'error',credentials:'omit'});
  if(!r.ok){if(r.status===401){const current=await session.get('access');if(current.access===token){epoch++;scan=null;await session.remove('access');}throw Error('Session expired. Reconnect your account.');}throw Error('Capsule API unavailable. Try again.');}return r.json();
}
async function active(){const [tab]=await chrome.tabs.query({active:true,lastFocusedWindow:true});if(!tab?.id||!tab.url||!allowedPage(tab.url))throw Error('This page is restricted or unavailable. Use manual copy.');return tab;}
async function ensureData(){
  const {access}=await session.get('access');if(!access)throw Error('Connect your Capsule account first.');
  const expiresAt=expiry(access);if(expiresAt<=Date.now()){epoch++;scan=null;await session.remove('access');throw Error('Session expired. Reconnect your account.');}
  // Check current session for every new scan or data refresh; no persistent career cache.
  const version=epoch;
  const [me,blocks,capsules,profile,links]=await Promise.all(['/auth/me','/blocks','/capsules','/api/v1/profile','/api/v1/profile/links'].map(p=>privateGet(p,access)));
  if(version!==epoch)throw Error('Account connection changed. Retry.');
  if(me.auth_mode!=='neon')throw Error('Hosted Neon account required.');
  return {blocks,capsules,profile,links,expiresAt};
}
function panelSender(sender){return sender.id===chrome.runtime.id&&sender.url===chrome.runtime.getURL('companion.html');}
async function handle(message,sender){
  if(message?.type==='complete-connect'){
    if(consuming)throw Error('Connection request already being processed.');
    consuming=true;try{
    const {pending}=await session.get('pending');
    if(typeof message.token!=='string'||message.token.length>16384||expiry(message.token)<=Date.now()||!pending||pending.expires<Date.now()||pending.state!==message.state||sender.id!==chrome.runtime.id||sender.frameId!==0||sender.tab?.id!==pending.tab||!sender.url||new URL(sender.url).origin!==WEB||new URL(sender.url).pathname!=='/companion/connect')throw Error('Connection request expired.');
    // Consume the one-time state before verification; no tokens in URLs or durable storage.
    const version=epoch;await session.remove('pending');
    const me=await privateGet('/auth/me',message.token);if(me.auth_mode!=='neon'||!Number.isInteger(me.id))throw Error('Invalid workspace session.');
    if(epoch!==version)throw Error('Account connection changed. Retry.');
    epoch++;scan=null;await session.set({access:message.token});return {ok:true};
    }finally{consuming=false;}
  }
  if(!panelSender(sender))throw Error('Unsupported sender.');
  switch(message?.type){
    case 'connect': {
      epoch++;scan=null;await session.remove(['access','pending']);
      const version=epoch;const state=crypto.randomUUID();const tab=await chrome.tabs.create({url:WEB+'/companion/connect?state='+encodeURIComponent(state)});
      if(version!==epoch)throw Error('Account connection changed. Retry.');await session.set({pending:{state,tab:tab.id,expires:Date.now()+300000}});return {ok:true};
    }
    case 'disconnect': epoch++;scan=null;await session.remove(['access','pending']);return {ok:true};
    case 'inspect': {const tab=await active();return {ok:true,origin:new URL(tab.url).origin,tabId:tab.id};}
    case 'load': {const data=await ensureData();return {ok:true,expiresAt:data.expiresAt,capsules:data.capsules.map(c=>({id:c.id,title:c.title})),...capsuleData(data.blocks,data.capsules,data.profile,data.links,'all')};}
    case 'choose': {const data=await ensureData();scan=null;return {ok:true,expiresAt:data.expiresAt,...capsuleData(data.blocks,data.capsules,data.profile,data.links,String(message.choice))};}
    case 'scan': {
      if(message.approved!==true)throw Error('Confirm the website permits assisted filling.');
      const tab=await active();if(message.origin!==new URL(tab.url).origin||message.tabId!==tab.id)throw Error('Page changed. Confirm the current site again.');const data=await ensureData();const source=capsuleData(data.blocks,data.capsules,data.profile,data.links,String(message.choice));
      const current=await active();if(current.id!==tab.id||current.url!==tab.url)throw Error('Page changed. Scan again.');
      const id=crypto.randomUUID();const [execution]=await chrome.scripting.executeScript({target:{tabId:tab.id},func:pageAction,args:['scan',{id,keys:Object.keys(source.fields)}]});
      if(!execution?.result||!execution.documentId)throw Error('Page unavailable. Click the extension icon on the application tab.');
      scan={id,tab:tab.id,url:tab.url,documentId:execution.documentId,matches:execution.result.matches,fields:source.fields,choice:String(message.choice)};
      return {ok:true,fields:source.fields,expiresAt:data.expiresAt,matches:scan.matches,eligible:execution.result.eligible};
    }
    case 'fill': case 'undo': {
      const previous=scan,tab=await active();if(!previous||previous.tab!==tab.id||previous.url!==tab.url)throw Error('Page changed. Scan again.');
      if(message.type==='fill'){
        const data=await ensureData();const source=capsuleData(data.blocks,data.capsules,data.profile,data.links,previous.choice);
        if(scan!==previous||JSON.stringify(source.fields)!==JSON.stringify(previous.fields))throw Error('Career information changed. Scan again.');
      }
      const current=await active();if(current.id!==previous.tab||current.url!==previous.url||scan!==previous)throw Error('Page changed. Scan again.');
      const chosen=new Set(Array.isArray(message.ids)?message.ids:[]),values={};
      if(message.type==='fill')for(const m of previous.matches)if(chosen.has(m.id))values[m.id]=previous.fields[m.key];
      const [execution]=await chrome.scripting.executeScript({target:{tabId:previous.tab,documentIds:[previous.documentId]},func:pageAction,args:[message.type,{id:previous.id,values}]});
      if(!execution?.result||execution.result.stale)throw Error('Page changed. Scan again.');return {ok:true,count:execution.result.count};
    }
    default:throw Error('Unsupported action.');
  }
}
chrome.runtime.onMessage.addListener((message,sender,reply)=>{handle(message,sender).then(reply).catch(e=>reply({ok:false,error: e instanceof Error&&/^(Connect|Session|Capsule API|Hosted|Invalid workspace|Connection request|Confirm|This page|Page|Career information|Account connection|Unsupported)/.test(e.message)?e.message:'Action unavailable. Open the application tab and click the extension icon again.'}));return true;});
chrome.tabs.onRemoved.addListener(id=>{if(scan?.tab===id)scan=null;});
