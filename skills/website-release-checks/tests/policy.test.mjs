import test from 'node:test';
import assert from 'node:assert/strict';
import { originOnly, publicPath, validateProfile, inspectHeaders, assessCaa, validateManifest, hash, artifactRoute } from '../scripts/policy.mjs';
const origin = 'https://www.example.com';
const profile = () => ({ schemaVersion: 1, origin, pages: [{ path: '/', status: 200 }], caa: { names: ['example.com'], expectedIssuers: ['letsencrypt.org'] } });
const headers = () => ({
  'Content-Security-Policy': "default-src 'self'; base-uri 'self'; object-src 'none'; frame-ancestors 'none'",
  'X-Content-Type-Options': 'nosniff', 'Strict-Transport-Security': 'max-age=31536000',
  'Referrer-Policy': 'strict-origin-when-cross-origin', 'Permissions-Policy': 'camera=()',
});
test('configured baseline passes', () => assert.ok(Object.values(inspectHeaders(200, headers()).checks).every(Boolean)));
test('duplicate CSP directives cannot produce a clean baseline', () => {
  const h=headers(); h['Content-Security-Policy'] += "; object-src *";
  assert.equal(inspectHeaders(200,h).checks.unambiguousCsp,false);
});
test('permissive frame-ancestors is not rescued by X-Frame-Options', () => {
  const h=headers(); h['Content-Security-Policy']=h['Content-Security-Policy'].replace("frame-ancestors 'none'",'frame-ancestors *');
  h['X-Frame-Options']='DENY'; assert.equal(inspectHeaders(200,h).checks.framingDenied,false);
});
test('DNS is optional only with an explicit empty disabled scope', () => {
  const p=profile(); p.caa={enabled:false,names:[],expectedIssuers:[]};
  assert.equal(validateProfile(p,origin).caa.enabled,false);
  p.caa.names=['example.com']; assert.throws(()=>validateProfile(p,origin));
});
test('report-only is not enforcement', () => { const h = headers(); h['Content-Security-Policy-Report-Only'] = h['Content-Security-Policy']; delete h['Content-Security-Policy']; assert.equal(inspectHeaders(200, h).checks.enforcedCsp, false); });
test('inline CSP remains a review warning', () => { const h = headers(); h['Content-Security-Policy'] += "; script-src 'self' 'unsafe-inline'"; assert.ok(inspectHeaders(200, h).review.some(s => s.includes('inline'))); });
test('Refresh never accepted on ordinary page', () => assert.equal(inspectHeaders(200, { ...headers(), Refresh: '0; url=/other' }).checks.noRefreshOrRedirect, false));
test('redirect response fails', () => assert.equal(inspectHeaders(301, headers()).checks.http200, false));
for (const value of ['http://example.com', 'https://example.com/', 'https://user:pass@example.com', 'https://example.com:444', 'https://127.0.0.1', 'https://localhost']) {
  test('reject unsafe origin: ' + value, () => assert.throws(() => originOnly(value)));
}
for (const value of ['//elsewhere.example', '/../x', '/%2e%2e/x', '/x?token=x', '/x#y', '/internal-ops/hidden', '/.env', '/.git/config', '/x\\y']) {
  test('reject unsafe/private path: ' + value, () => assert.throws(() => publicPath(value)));
}
test('origin authorization must be exact', () => assert.throws(() => validateProfile(profile(), 'https://other.example')));
test('valid profile accepted', () => assert.equal(validateProfile(profile(), origin).origin, origin));
test('clean URLs require explicit reviewed routes', () => { const p=profile(); p.artifactRoutes={'index.html':'/','privacy-policy/index.html':'/privacy-policy'}; validateProfile(p,origin); assert.equal(artifactRoute(p,'index.html'),'/'); assert.equal(artifactRoute(p,'privacy-policy/index.html'),'/privacy-policy'); });
test('unmapped file is not silently redirected or normalized', () => assert.equal(artifactRoute(profile(),'index.html'),'/index.html'));
test('route mapping cannot change origin', () => { const p=profile(); p.artifactRoutes={'index.html':'https://other.example/'}; assert.throws(()=>validateProfile(p,origin)); });
test('route mapping cannot visit a private decoy', () => { const p=profile(); p.artifactRoutes={'index.html':'/internal-ops/private-route'}; assert.throws(()=>validateProfile(p,origin)); });
test('two required issuers accepted', () => assert.equal(assessCaa([{data:'0 issue "pki.goog"'},{data:'0 issue "letsencrypt.org"'}], ['pki.goog','letsencrypt.org']).status,'PASS'));
test('no records is review, not secure', () => assert.equal(assessCaa([], ['pki.goog']).status,'REVIEW'));
test('no expected issuer is unassessed', () => assert.equal(assessCaa([], []).status,'NOT RUN'));
test('extra issuer requires review', () => assert.equal(assessCaa([{data:'0 issue "pki.goog"'},{data:'0 issue "other.example"'}], ['pki.goog']).status,'REVIEW'));
test('critical flags require review', () => assert.equal(assessCaa([{data:'128 issue "pki.goog"'}], ['pki.goog']).status,'REVIEW'));
test('wildcard policy is not ordinary issuance', () => assert.equal(assessCaa([{data:'0 issuewild "pki.goog"'}], ['pki.goog']).status,'REVIEW'));
const manifest = () => ({schemaVersion:1, canonicalOrigin:origin, fileCount:1, totalBytes:1, files:[{path:'index.html',bytes:1,sha256:hash('x')}]});
test('valid manifest accepted', () => assert.equal(validateManifest(manifest(),origin).fileCount,1));
test('mismatched canonical origin rejected', () => assert.throws(() => validateManifest(manifest(),'https://other.example')));
test('manifest duplicate rejected', () => { const m=manifest(); m.files.push({...m.files[0]}); m.fileCount++; m.totalBytes++; assert.throws(()=>validateManifest(m,origin)); });
test('manifest traversal rejected before network', () => { const m=manifest(); m.files[0].path='../outside'; assert.throws(()=>validateManifest(m,origin)); });
test('manifest total size mismatch rejected', () => { const m=manifest(); m.totalBytes++; assert.throws(()=>validateManifest(m,origin)); });
test('huge file rejected', () => { const m=manifest(); m.files[0].bytes=1e9; m.totalBytes=1e9; assert.throws(()=>validateManifest(m,origin)); });
test('absolute manifest URL rejected', () => { const m=manifest(); m.files[0].path='https://elsewhere.example/x'; assert.throws(()=>validateManifest(m,origin)); });
