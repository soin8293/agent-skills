import { createHash } from 'node:crypto';

export const hash = bytes => createHash('sha256').update(bytes).digest('hex');
export function originOnly(value) {
  const u = new URL(value);
  if (u.origin !== value || u.protocol !== 'https:' || u.username || u.password || u.port ||
      !/^(?:[a-z0-9-]+\.)+[a-z]{2,63}$/.test(u.hostname)) throw new Error('Expected an exact public HTTPS origin, no port or credentials');
  return u.origin;
}
export function publicPath(path) {
  if (typeof path !== 'string' || !/^\/(?:[A-Za-z0-9_.@-]+\/)*[A-Za-z0-9_.@-]*$/.test(path) ||
      path.split('/').some(p => p === '..' || p === '.') ||
      /(?:^|\/)(?:internal-ops|canary|\.env|\.git)(?:[/.]|$)/i.test(path)) throw new Error('Unsafe or private audit path');
  return path;
}
export function validateProfile(p, allowed) {
  if (p?.schemaVersion !== 1 || originOnly(p.origin) !== originOnly(allowed)) throw new Error('Profile must match --allow-origin exactly');
  if (!Array.isArray(p.pages) || !p.pages.length || p.pages.length > 20) throw new Error('Provide 1 to 20 reviewed public pages');
  for (const page of p.pages) {
    publicPath(page.path);
    if (page.status !== 200) throw new Error('Baseline accepts final HTML pages with expected status 200 only');
  }
  const c = p.caa;
  if (!c || !Array.isArray(c.names) || c.names.length > 10 || !Array.isArray(c.expectedIssuers)) throw new Error('Provide explicit CAA scope');
  if (c.enabled !== undefined && typeof c.enabled !== 'boolean') throw new Error('CAA enabled must be boolean');
  if (c.enabled === false && (c.names.length || c.expectedIssuers.length)) throw new Error('Disabled CAA scope must be empty');
  if (c.enabled !== false && !c.names.length) throw new Error('Enabled CAA scope needs names');
  for (const name of [...c.names, ...c.expectedIssuers]) {
    if (!/^(?:[a-z0-9-]+\.)+[a-z]{2,63}$/.test(name)) throw new Error('Invalid DNS name or issuer');
  }
  if (p.artifactRoutes !== undefined) {
    if (!p.artifactRoutes || Array.isArray(p.artifactRoutes) || typeof p.artifactRoutes !== 'object') throw new Error('Invalid artifact route map');
    for (const [file, route] of Object.entries(p.artifactRoutes)) {
      if (file.startsWith('/')) throw new Error('Artifact file must be relative');
      publicPath('/' + file); publicPath(route);
    }
  }
  return p;
}
export function artifactRoute(profile, file) {
  return publicPath(Object.hasOwn(profile.artifactRoutes || {}, file) ? profile.artifactRoutes[file] : '/' + file);
}
export function inspectHeaders(status, headers) {
  const h = new Headers(headers);
  const csp = h.get('content-security-policy') || '';
  const directiveNames = csp.split(';').map(s => s.trim().split(/\s+/)[0]).filter(Boolean);
  const unambiguous = new Set(directiveNames).size === directiveNames.length && !csp.includes(',');
  const directives = new Map(csp.split(';').filter(Boolean).map(s => {
    const [key, ...values] = s.trim().split(/\s+/); return [key, values];
  }));
  const exact = (key, value) => directives.get(key)?.join(' ') === value;
  const age = /(?:^|;)\s*max-age=(\d+)(?:;|$)/i.exec(h.get('strict-transport-security') || '');
  return {
    checks: {
      http200: status === 200,
      enforcedCsp: Boolean(csp),
      unambiguousCsp: unambiguous,
      objectSourcesDenied: exact('object-src', "'none'"),
      framingDenied: directives.has('frame-ancestors') ? exact('frame-ancestors', "'none'") : h.get('x-frame-options')?.toUpperCase() === 'DENY',
      baseUriRestricted: exact('base-uri', "'self'") || exact('base-uri', "'none'"),
      nosniff: h.get('x-content-type-options')?.toLowerCase() === 'nosniff',
      hstsEnabled: Boolean(age && Number(age[1]) > 0),
      referrerRestricted: ['no-referrer', 'same-origin', 'strict-origin', 'strict-origin-when-cross-origin'].includes(h.get('referrer-policy')),
      permissionsPolicyPresent: Boolean(h.get('permissions-policy')),
      noRefreshOrRedirect: !h.has('refresh') && !h.has('location'),
    },
    review: [
      ...(!unambiguous ? ['Duplicate directives or combined CSP policies need manual review.'] : []),
      ...(!directives.has('default-src') ? ['Missing explicit default-src; review every resource directive.'] : []),
      ...(csp.includes("'unsafe-inline'") ? ['CSP allows inline content; injection protection is weaker.'] : []),
      ...(csp.includes("'unsafe-eval'") ? ['CSP allows eval; remove if compatible.'] : []),
      ...(h.has('set-cookie') ? ['Cookies observed; inspect flags, purposes and consent in a browser.'] : []),
      ...(age && Number(age[1]) < 31536000 ? ['HSTS is shorter than one year; assess rollout readiness.'] : []),
      'Header checks are a baseline, not full CSP or Permissions-Policy validation.',
    ],
  };
}
export function assessCaa(records, expected) {
  const ordinary = records.filter(r => /^\d+\s+issue\s+/i.test(r.data));
  const parsed = ordinary.map(r => /^(\d+)\s+issue\s+"([^";]*)([^"]*)"$/.exec(r.data));
  const issuers = parsed.filter(Boolean).map(m => m[2].trim().toLowerCase());
  const extras = issuers.filter(i => i && !expected.includes(i));
  const complex = records.some(r => !/^0\s+issue\s+"[^";]+"$/.test(r.data));
  const pass = Boolean(expected.length && ordinary.length && parsed.every(Boolean) &&
    expected.every(i => issuers.includes(i)) && !extras.length && !complex);
  return { status: pass ? 'PASS' : expected.length ? 'REVIEW' : 'NOT RUN',
    ordinaryIssuers: issuers, extraIssuers: extras, complexPolicyNeedsReview: complex,
    note: 'Ordinary issue policy only; wildcard, critical flags, parameters and renewal dependencies need manual review.' };
}
export function validateManifest(m, origin) {
  if (m?.schemaVersion !== 1 || m.canonicalOrigin !== origin || !Array.isArray(m.files) ||
      !m.files.length || m.files.length > 1000 || m.fileCount !== m.files.length) throw new Error('Invalid manifest identity or counts');
  const seen = new Set(); let total = 0;
  for (const e of m.files) {
    if (typeof e.path !== 'string' || e.path.startsWith('/') || e.path === 'release-manifest.json') throw new Error('Invalid manifest path');
    publicPath('/' + e.path);
    if (seen.has(e.path) || !/^[a-f0-9]{64}$/.test(e.sha256 || '') || !Number.isSafeInteger(e.bytes) ||
        e.bytes < 0 || e.bytes > 64 * 1024 * 1024) throw new Error('Duplicate or invalid manifest entry');
    seen.add(e.path); total += e.bytes;
  }
  if (m.totalBytes !== total || total > 256 * 1024 * 1024) throw new Error('Invalid manifest size');
  return m;
}
