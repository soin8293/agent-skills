// Explicit public requests only. No crawling, redirects, Refresh processing or JavaScript.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { relevantCaa } from './caa-policy.mjs';
import { hash, validateProfile, inspectHeaders, assessCaa, validateManifest, artifactRoute } from './policy.mjs';

const { values } = parseArgs({ options: {
  profile: { type: 'string' }, 'allow-origin': { type: 'string' },
  manifest: { type: 'string' }, out: { type: 'string' },
}});
try {
  if (process.env.NODE_TLS_REJECT_UNAUTHORIZED === '0') throw new Error('Refusing disabled TLS validation');
  if (!values.profile || !values['allow-origin']) throw new Error('Required: --profile <file> --allow-origin <exact HTTPS origin>');
  const p = validateProfile(JSON.parse(readFileSync(values.profile, 'utf8')), values['allow-origin']);
  if (values.out && existsSync(values.out)) throw new Error('Output already exists');
  let local, manifest;
  if (values.manifest) {
    local = readFileSync(values.manifest);
    manifest = validateManifest(JSON.parse(local), p.origin);
    if (Object.keys(p.artifactRoutes || {}).some(file => !manifest.files.some(e => e.path === file))) throw new Error('Route map references an absent artifact file');
  }
  const report = { schemaVersion: 1, checkedAt: new Date().toISOString(), origin: p.origin,
    scope: 'Read-only baseline; not a security certification', pages: [], caa: [],
    artifact: { status: 'NOT RUN', reason: 'No reviewed local manifest provided' },
    limitations: ['No browser execution, consent validation, backend tests, mailbox check or account audit.',
      'No crawling or redirect/Refresh processing. Keep alert-trigger routes out of the reviewed path list. Enabled DNS uses Google/Cloudflare DoH.',
      'Passing header checks does not prove effective CSP against injection.',
      'Manifest equality proves byte identity to the supplied baseline, not that the baseline is trustworthy.'] };
  let failed = false;
  async function get(url, limit = 4 * 1024 * 1024, headers) {
    const response = await fetch(url, { headers, redirect: 'manual', signal: AbortSignal.timeout(20000) });
    const reader = response.body?.getReader(); const chunks = []; let count = 0;
    if (reader) {
      try {
        while (true) {
          const { done, value } = await reader.read(); if (done) break;
          count += value.length; if (count > limit) throw new Error('Response exceeds reviewed byte limit');
          chunks.push(Buffer.from(value));
        }
      } finally { await reader.cancel().catch(() => {}); }
    }
    return { response, bytes: Buffer.concat(chunks) };
  }
  for (const page of p.pages) {
    try {
      const { response } = await get(p.origin + page.path);
      const result = inspectHeaders(response.status, response.headers);
      const ok = Object.values(result.checks).every(Boolean);
      failed ||= !ok;
      report.pages.push({ path: page.path, status: ok ? 'PASS' : 'FAIL', httpStatus: response.status, ...result });
    } catch { failed = true; report.pages.push({ path: page.path, status: 'INDETERMINATE', reason: 'HTTPS request failed or exceeded limits' }); }
  }
  for (const provider of (p.caa.enabled === false ? [] : ['https://dns.google/resolve', 'https://cloudflare-dns.com/dns-query'])) {
    // No cache: keep every actual lookup trace, including conflicting anycast answers.
    for (const name of p.caa.names) {
      try {
        const result = await relevantCaa(name, async query => {
          const url = new URL(provider); url.searchParams.set('name', query); url.searchParams.set('type', 'CAA');
          const {response, bytes} = await get(url, 1024 * 1024, {accept:'application/dns-json'});
          if (!response.ok || response.status !== 200) throw new Error('Resolver error');
          return JSON.parse(bytes.toString('utf8'));
        });
        const evaluation = assessCaa(result.records, p.caa.expectedIssuers);
        failed ||= evaluation.status !== 'PASS';
        report.caa.push({ provider: new URL(provider).hostname, ...result, ...evaluation });
      } catch { failed = true; report.caa.push({ provider: new URL(provider).hostname, name, status: 'INDETERMINATE', reason: 'DNS lookup failed, not evidence of absent policy' }); }
    }
  }
  if (p.caa.enabled === false) report.caa.push({ status: 'NOT RUN', reason: 'DNS checks explicitly excluded from this profile' });
  if (values.manifest) {
    const { response, bytes } = await get(p.origin + '/release-manifest.json');
    const same = response.status === 200 && hash(bytes) === hash(local);
    const checks = [];
    // Never accept a remote manifest as its own proof. Review local baseline first.
    if (same) {
      let cursor = 0;
      async function worker() {
        while (cursor < manifest.files.length) {
          const entry = manifest.files[cursor++];
          try {
            const { response, bytes } = await get(p.origin + artifactRoute(p, entry.path), entry.bytes + 1);
            checks.push({ path: entry.path, matches: response.status === 200 && bytes.length === entry.bytes && hash(bytes) === entry.sha256 });
          } catch { checks.push({ path: entry.path, matches: false }); }
        }
      }
      await Promise.all(Array.from({ length: 4 }, worker));
    }
    const ok = same && checks.length === manifest.files.length && checks.every(c => c.matches);
    failed ||= !ok;
    report.artifact = { status: ok ? 'PASS' : 'FAIL', manifestMatches: same,
      manifestSha256: hash(local), expectedFiles: manifest.files.length, checkedFiles: checks.length,
      matchingFiles: checks.filter(c => c.matches).length, mismatches: checks.filter(c => !c.matches) };
  }
  report.configuredChecksPassed = !failed;
  report.completedAt = new Date().toISOString();
  const json = JSON.stringify(report, null, 2) + '\n';
  if (values.out) writeFileSync(values.out, json, { flag: 'wx', mode: 0o600 });
  console.log(json);
  process.exitCode = failed ? 2 : 0;
} catch (error) {
  // Do not echo arbitrary network errors containing URLs or local file contents.
  console.error(JSON.stringify({ status: 'ERROR', message: error.code === 'EEXIST' ? 'Output already exists; choose a fresh receipt name' : 'Audit failed; verify inputs, local file permissions and network. No partial success claimed.' }));
  process.exitCode = 1;
}
