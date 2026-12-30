import test from 'node:test';
import assert from 'node:assert/strict';
import {WEB,API} from '../static/matching.js';
let listener,storage={},activeTab={id:8,url:'https://employer.example.test/apply'},injections=[],created;
const chrome={
 sidePanel:{setPanelBehavior:async()=>{}},
 storage:{session:{get:async key=>({[key]:storage[key]}),set:async data=>Object.assign(storage,data),remove:async keys=>{for(const key of Array.isArray(keys)?keys:[keys])delete storage[key]}}},
 tabs:{create:async opts=>{created=opts.url;return {id:42}},query:async()=>[activeTab],onRemoved:{addListener(){}}},
 runtime:{id:'extension-test-id',getURL:path=>'chrome-extension://extension-test-id/'+path,onMessage:{addListener(fn){listener=fn}}},
 scripting:{executeScript:async options=>{injections.push(options);const [kind,payload]=options.args;return [{documentId:'test-doc',result:kind==='scan'?{matches:[{id:'field-1',key:'email',label:'email'}],eligible:1}:{count:kind==='fill'?Object.keys(payload.values).length:1}}]}}
};
globalThis.chrome=chrome;
const token='header.'+Buffer.from(JSON.stringify({exp:Math.floor(Date.now()/1000)+600})).toString('base64url')+'.signature';
const data={'/auth/me':{id:7,auth_mode:'neon'},'/blocks':[{id:1,title:'Personal',category:'Personal',content:'Email: tailored@example.test'},{id:2,title:'Answer',category:'Answers',content:'Example answer'}],'/capsules':[{id:3,title:'Developer',block_ids:[1,2],overrides:[]}],'/api/v1/profile':{first_name:'Alex',last_name:'Morgan',email:'profile@example.test'},'/api/v1/profile/links':[]};
globalThis.fetch=async (url,opts)=>{assert.ok(url.startsWith(API));assert.equal(opts.headers.Authorization,'Bearer '+token);return {ok:true,json:async()=>data[url.slice(API.length)]}};
await import('../static/worker.js');
const panel={id:chrome.runtime.id,url:chrome.runtime.getURL('companion.html')};
function send(message,sender=panel){return new Promise(resolve=>listener(message,sender,resolve));}
test('connection binds to one trusted tab and state; explicit selection, scoped injection and disconnect',async()=>{
 assert.equal((await send({type:'load'})).ok,false);
 assert.equal((await send({type:'connect'})).ok,true);assert.ok(created.startsWith(WEB+'/companion/connect?state='));assert.ok(!created.includes(token));
 const state=storage.pending.state;const source={id:chrome.runtime.id,frameId:0,tab:{id:42},url:created};
 assert.equal((await send({type:'complete-connect',state,token},{...source,url:'https://malicious.example/companion/connect'})).ok,false);
 assert.equal((await send({type:'complete-connect',state,token},{...source,tab:{id:43}})).ok,false);
 assert.equal((await send({type:'complete-connect',state:'wrong',token},source)).ok,false);
 assert.equal(storage.access,undefined);
 assert.equal((await send({type:'complete-connect',state,token},source)).ok,true);assert.equal(storage.access,token);assert.equal(storage.pending,undefined);
 assert.equal((await send({type:'complete-connect',state,token},source)).ok,false);
 assert.equal((await send({type:'load'},source)).ok,false);
 const loaded=await send({type:'load'});assert.equal(loaded.fields.email,'profile@example.test');assert.ok(!JSON.stringify(loaded).includes(token));
 const chosen=await send({type:'choose',choice:'3'});assert.equal(chosen.fields.email,'tailored@example.test');assert.equal(chosen.answers.length,1);
 assert.equal((await send({type:'scan',choice:'3',approved:false})).ok,false);
 assert.equal((await send({type:'scan',choice:'3',approved:true,origin:'https://wrong.example',tabId:8})).ok,false);
 const inspected=await send({type:'inspect'});assert.equal(inspected.origin,'https://employer.example.test');
 const scanned=await send({type:'scan',choice:'3',approved:true,origin:inspected.origin,tabId:inspected.tabId});assert.equal(scanned.matches.length,1);assert.equal(scanned.fields.email,'tailored@example.test');
 assert.deepEqual(injections[0].args[1].keys,['email']);assert.ok(!JSON.stringify(injections[0]).includes(token));
 const filled=await send({type:'fill',ids:['field-1','fake']});assert.equal(filled.count,1);assert.deepEqual(injections[1].args[1].values,{'field-1':'tailored@example.test'});assert.deepEqual(injections[1].target.documentIds,['test-doc']);assert.ok(!JSON.stringify(injections[1]).includes(token));
 activeTab={id:9,url:'https://employer.example.test/apply'};assert.equal((await send({type:'undo'})).ok,false);
 activeTab={id:8,url:'https://employer.example.test/apply'};assert.equal((await send({type:'undo'})).count,1);
 activeTab={id:8,url:'https://www.linkedin.com/jobs'};assert.equal((await send({type:'inspect'})).ok,false);
 assert.equal((await send({type:'disconnect'})).ok,true);assert.equal(storage.access,undefined);
});
