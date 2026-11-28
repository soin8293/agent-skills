import test from 'node:test';
import assert from 'node:assert/strict';
import {relevantCaa} from '../scripts/caa-policy.mjs';

test('CAA records at the selected name are retained with lookup trace',async()=>{
  const result=await relevantCaa('www.example.com',async()=>({Status:0,Answer:[{name:'www.example.com',type:257,data:'0 issue "letsencrypt.org"'}]}));
  assert.equal(result.records.length,1);assert.equal(result.trace.length,1);
});
test('empty alias lookup climbs the original name parent',async()=>{
  const calls=[];
  const result=await relevantCaa('www.example.com',async name=>{
    calls.push(name);
    if(name==='www.example.com')return {Status:0,Answer:[{name,type:5,data:'provider.example.net.'}]};
    if(name==='example.com')return {Status:0,Answer:[{name,type:257,data:'0 issue "letsencrypt.org"'}]};
    return {Status:0};
  });
  assert.deepEqual(calls,['www.example.com','provider.example.net','example.com']);
  assert.equal(result.treeLevel,'example.com');
});
test('alias loops, malformed targets and resolver errors cannot pass',async()=>{
  await assert.rejects(relevantCaa('www.example.com',async name=>({Status:0,Answer:[{name,type:5,data:name}]})));
  await assert.rejects(relevantCaa('www.example.com',async name=>({Status:0,Answer:[{name,type:5,data:'not/a/name'}]})));
  await assert.rejects(relevantCaa('www.example.com',async()=>({Status:2})));
});
