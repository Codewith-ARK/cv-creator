import test from 'node:test';
import assert from 'node:assert/strict';
import {allowedPage,capsuleData} from '../static/matching.js';
const blocks=[{id:1,title:'Contact',category:'Personal',content:'First name: Alex\nLast name: Morgan\nEmail: alex@example.test\nWebsite: https://example.test'},{id:2,title:'Question',category:'Answers',content:'A reviewed answer.'},{id:3,title:'Experience',category:'Experience',content:'Email: wrong@example.test'}];
const capsules=[{id:4,block_ids:[1,2],overrides:[{...blocks[0],content:'Email: tailored@example.test\nFirst name: Alex'}]}];
test('restricted domains and schemes fail closed',()=>{
 for(const url of ['https://www.linkedin.com/jobs','https://indeed.com/apply','https://uk.indeed.com','https://indeed.co.uk','chrome://extensions','http://example.com','https://cv-creator-frontend.vercel.app/app','https://cv-creator-eta-puce.vercel.app/docs'])assert.equal(allowedPage(url),false,url);
 assert.equal(allowedPage('http://127.0.0.1:9000/fixture'),true);
 assert.equal(allowedPage('https://example.test/careers'),true); // explicit permission required at scan time
});
test('capsule overrides and exclusions are respected',()=>{
 const r=capsuleData(blocks,capsules,{email:'private@example.test'},[],'4');
 assert.deepEqual(r.fields,{email:'tailored@example.test',firstName:'Alex'});assert.equal(r.answers.length,1);
 assert.deepEqual(capsuleData(blocks,capsules,null,[],'missing').fields,{});
});
test('typed profile is used only in all-information mode',()=>{
 const r=capsuleData(blocks,capsules,{first_name:'Alex',last_name:'Morgan',email:'typed@example.test',city:'Karachi',website:'javascript:alert(1)'},[{label:'LinkedIn',url:'https://linkedin.com/in/example'}],'all');
 assert.equal(r.fields.email,'typed@example.test');assert.equal(r.fields.fullName,'Alex Morgan');assert.equal(r.fields.city,'Karachi');assert.equal(r.fields.website,undefined);assert.equal(r.fields.linkedin,'https://linkedin.com/in/example');
});
test('conflicting personal values are never silently selected',()=>{
 const r=capsuleData([...blocks,{id:5,title:'Another identity',category:'Personal',content:'Email: other@example.test'}],[],null,[],'all');assert.equal(r.fields.email,undefined);assert.ok(r.ambiguous.includes('email'));
});
