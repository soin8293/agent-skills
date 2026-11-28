import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname,basename,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {hash} from '../scripts/policy.mjs';

const cli=fileURLToPath(new URL('../scripts/audit-site.mjs',import.meta.url));
function run(t,mode){
  const root=mkdtempSync(join(tmpdir(),'release-artifact-'));
  t.after(()=>{assert.equal(dirname(root),resolve(tmpdir()));assert.ok(basename(root).startsWith('release-artifact-'));rmSync(root,{recursive:true,force:true});});
  const body='<h1>Fictional release</h1>';
  const origin='https://www.example.com';
  const manifest={schemaVersion:1,canonicalOrigin:origin,fileCount:1,totalBytes:Buffer.byteLength(body),files:[{path:'index.html',bytes:Buffer.byteLength(body),sha256:hash(body)}]};
  const raw=JSON.stringify(manifest);
  const manifestPath=join(root,'manifest.json');writeFileSync(manifestPath,raw);
  const profile=join(root,'profile.json');writeFileSync(profile,JSON.stringify({schemaVersion:1,origin,pages:[{path:'/',status:200}],caa:{enabled:false,names:[],expectedIssuers:[]},artifactRoutes:{'index.html':'/'}}));
  const preload=`
    let pageRequests=0;
    const headers={'content-security-policy':"default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'",'x-content-type-options':'nosniff','strict-transport-security':'max-age=31536000','referrer-policy':'no-referrer','permissions-policy':'camera=()'};
    globalThis.fetch=async(input,options={})=>{
      const u=new URL(input);if(u.origin!==${JSON.stringify(origin)}||options.redirect!=='manual')throw Error('Unexpected scope');
      if(u.pathname==='/release-manifest.json')return new Response(${JSON.stringify(mode==='manifest-mismatch'?'{}':raw)},{status:200});
      if(u.pathname!=='/')throw Error('Unexpected path');
      pageRequests++;
      if(pageRequests>1&&${JSON.stringify(mode)}==='asset-redirect')return new Response('',{status:302,headers:{location:'https://unapproved.invalid/'}});
      const body=pageRequests>1&&${JSON.stringify(mode)}==='asset-mismatch'?'changed':${JSON.stringify(body)};
      return new Response(body,{status:200,headers});
    };
  `;
  return spawnSync(process.execPath,['--import','data:text/javascript;base64,'+Buffer.from(preload).toString('base64'),cli,'--profile',profile,'--allow-origin',origin,'--manifest',manifestPath],{encoding:'utf8',timeout:10000});
}
test('matching reviewed manifest and all mapped bytes pass',t=>{
  const r=run(t,'pass');assert.equal(r.status,0,r.stderr);const report=JSON.parse(r.stdout);
  assert.equal(report.artifact.status,'PASS');assert.equal(report.artifact.checkedFiles,1);
});
test('a remote manifest cannot validate itself',t=>{
  const r=run(t,'manifest-mismatch');assert.equal(r.status,2);const report=JSON.parse(r.stdout);
  assert.equal(report.artifact.manifestMatches,false);assert.equal(report.artifact.checkedFiles,0);
});
test('mismatched asset bytes cannot pass release identity',t=>{
  const r=run(t,'asset-mismatch');assert.equal(r.status,2);assert.equal(JSON.parse(r.stdout).artifact.status,'FAIL');
});
test('artifact redirects are refused without following their destination',t=>{
  const r=run(t,'asset-redirect');assert.equal(r.status,2);assert.equal(JSON.parse(r.stdout).artifact.status,'FAIL');
});
