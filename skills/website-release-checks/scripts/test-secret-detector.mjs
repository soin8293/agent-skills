import { spawnSync } from 'node:child_process';
import { randomBytes } from 'node:crypto';
import { fileURLToPath } from 'node:url';
const config = fileURLToPath(new URL('../.gitleaks.toml', import.meta.url));
const scan = input => spawnSync('gitleaks', ['stdin', '--no-banner', '--redact=100', '--log-level', 'error', '--ignore-gitleaks-allow', '--config', config], { input, encoding: 'utf8' });
const fake = ['ghp', randomBytes(18).toString('hex')].join('_');
const checks = {
  syntheticSecretRejected: scan('GITHUB_TOKEN="' + fake + '"').status === 1,
  inlineSuppressionRejected: scan('GITHUB_TOKEN="' + fake + '" # gitleaks:allow').status === 1,
  ordinarySourceAccepted: scan('const publicTitle = "Example website";').status === 0,
};
console.log(JSON.stringify({ ok: Object.values(checks).every(Boolean), checks, providerRequests: 0 }));
if (!Object.values(checks).every(Boolean)) process.exitCode = 1;
