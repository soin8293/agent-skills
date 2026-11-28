import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync, readFileSync, rmSync } from 'node:fs';
import { dirname, basename, resolve, join } from 'node:path';
import { tmpdir } from 'node:os';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const cli = fileURLToPath(new URL('../scripts/audit-site.mjs', import.meta.url));

function setup(t) {
  const root=mkdtempSync(join(tmpdir(),'website-security-test-'));
  t.after(()=>{ assert.equal(dirname(root),resolve(tmpdir())); assert.ok(basename(root).startsWith('website-security-test-')); rmSync(root,{recursive:true,force:true}); });
  const profile=join(root,'profile.json');
  writeFileSync(profile,JSON.stringify({schemaVersion:1,origin:'https://www.example.com',pages:[{path:'/',status:200}],caa:{names:['example.com'],expectedIssuers:['letsencrypt.org']}}));
  return {root,profile};
}
function run(profile,mode='pass',args=[]) {
  // Hermetic child: every request is intercepted; no real DNS or HTTP is made.
  const preload = `
    globalThis.fetch=async (input, options={})=>{
      const u=new URL(input);
      if ('${mode}'==='no-network') {process.stdout.write('UNEXPECTED_NETWORK');throw Error('Network must not run');}
      if(u.hostname==='dns.google'||u.hostname==='cloudflare-dns.com') {
        return new Response(JSON.stringify({Status:0,Answer:[{name:'example.com',type:257,data:'0 issue "letsencrypt.org"'}]}),{status:200,headers:{'content-type':'application/json'}});
      }
      if(u.href!=='https://www.example.com/' || options.redirect!=='manual') throw Error('Unexpected request');
      if('${mode}'==='fail') throw Error('Do not print private network details');
      if('${mode}'==='redirect') return new Response('',{status:302,headers:{location:'https://unapproved.invalid/'}});
      return new Response('<h1>Example</h1>',{status:200,headers:{
        'content-security-policy':"default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'",
        'x-content-type-options':'nosniff','strict-transport-security':'max-age=31536000',
        'referrer-policy':'no-referrer','permissions-policy':'camera=()'
      }});
    };
  `;
  return spawnSync(process.execPath,['--import','data:text/javascript;base64,'+Buffer.from(preload).toString('base64'),cli,'--profile',profile,'--allow-origin','https://www.example.com',...args],{encoding:'utf8',timeout:10000});
}
test('CLI emits an evidence receipt, unrun artifact stays NOT RUN',t=>{
  const f=setup(t);const out=join(f.root,'receipt.json');const r=run(f.profile,'pass',['--out',out]);
  assert.equal(r.status,0,r.stderr);const report=JSON.parse(readFileSync(out));
  assert.equal(report.configuredChecksPassed,true);assert.equal(report.artifact.status,'NOT RUN');
});
test('CLI does not follow redirects and reports failing page',t=>{
  const r=run(setup(t).profile,'redirect');assert.equal(r.status,2);assert.equal(JSON.parse(r.stdout).pages[0].status,'FAIL');
});
test('CLI never claims network error is a clean result',t=>{
  const r=run(setup(t).profile,'fail');assert.equal(r.status,2);assert.equal(JSON.parse(r.stdout).pages[0].status,'INDETERMINATE');
  assert.ok(!r.stdout.includes('private network details'));
});
test('CLI refuses to overwrite a previous receipt',t=>{
  const f=setup(t);const out=join(f.root,'receipt.json');writeFileSync(out,'preserve');
  const r=run(f.profile,'pass',['--out',out]);assert.equal(r.status,1);assert.equal(readFileSync(out,'utf8'),'preserve');
});

test('invalid local manifest is refused before any request',t=>{
  const f=setup(t);const manifest=join(f.root,'manifest.json');writeFileSync(manifest,'{}');
  const r=run(f.profile,'no-network',['--manifest',manifest]);
  assert.equal(r.status,1);assert.equal(r.stdout,'');
});
test('existing output is refused before any request',t=>{
  const f=setup(t);const out=join(f.root,'keep.json');writeFileSync(out,'keep');
  const r=run(f.profile,'no-network',['--out',out]);
  assert.equal(r.status,1);assert.equal(r.stdout,'');assert.equal(readFileSync(out,'utf8'),'keep');
});
test('explicit DNS exclusion makes no resolver requests and remains visible',t=>{
  const f=setup(t);const p=JSON.parse(readFileSync(f.profile));p.caa={enabled:false,names:[],expectedIssuers:[]};writeFileSync(f.profile,JSON.stringify(p));
  const r=run(f.profile);assert.equal(r.status,0,r.stderr);
  assert.equal(JSON.parse(r.stdout).caa[0].status,'NOT RUN');
});
