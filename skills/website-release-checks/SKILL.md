---
name: website-release-checks
description: Check a website release using scoped read-only HTTP header and reviewed artifact-byte checks, optional DNS CAA evaluation and separate functional/security evidence. Use for release verification and static-site baselines; it does not deploy, modify accounts or certify an application secure.
---

# Website release checks

Reuse the project's build, artifact verifier, browser tests, secret scanner and
release path. The packaged checker was extracted from an existing website toolkit;
its original site's profiles, exceptions, accounts, decoy routes and records are
not included. Node 22+ is required; there are no npm dependencies.

## Establish the release boundary

Read project instructions. Identify the actual checkout/head, reviewed build output,
target site/origin and relevant existing tests. Distinguish source, deployment
artifact, hosted preview and current live release. A static-page baseline does not
cover APIs, authentication, payments, admin interfaces or cloud account settings.
Record applicable, unknown and out-of-scope controls without inventing N/A results.

Preserve the candidate and rollback reference before any requested release action.
This skill's checker is read-only; a request to verify does not itself authorize
deployment, DNS changes, merge, credential rotation, alert tests or monitoring.

## Run the bounded public checks

Prepare a project-local copy of [site-profile.json](templates/site-profile.json).
List reviewed final public paths and the exact authorized HTTPS origin. Do not
put alert-trigger/decoy/private routes in the profile. No crawling or redirects
are followed, and no page JavaScript or Refresh is executed.

```text
node scripts/audit-site.mjs --profile PROJECT/site-profile.json --allow-origin https://www.example.com --out PROJECT/NEW_RECEIPT.json
```

Use the real selected origin, not the example. The explicit allow-origin must match
the profile. TLS validation cannot be disabled. The checker preserves review notes,
failed/indeterminate results and NOT RUN items; `configuredChecksPassed` is not a
complete release approval. Read [scope and receipts](references/checks.md).

DNS checks are disabled in the template. If CAA is in scope, enable it explicitly,
name the approved DNS targets and actual provider issuers, and understand that
queries go to Google/Cloudflare DNS-over-HTTPS. Do not inherit another site's issuer
list. Complex, absent or indeterminate policies require review, not automatic fixes.

## Compare reviewed release bytes

When the project uses the supported schema-v1 manifest, supply the reviewed local
baseline with `--manifest FILE`. The tool compares the public `/release-manifest.json`
with those exact local bytes, then verifies every declared file. Explicit
`artifactRoutes` handle clean URLs. It never accepts the remote manifest as its
own trust root. A matching baseline still needs the baseline's review/provenance.

Do not invent or weaken a manifest to match a failing deployment. Other hosting
formats should use their established verifier rather than being forced into this
schema. The checker does not validate local artifact completeness, undisclosed
remote files, platform control-plane release IDs or a rebuild from another source.

## Complete the relevant release checks

Reuse existing local checks and Gitleaks for the actual source/history/staged/build
surfaces. [Secret-scanner negative controls](scripts/test-secret-detector.mjs) use
synthetic input and the included default-only [.gitleaks.toml](.gitleaks.toml);
they need an existing Gitleaks executable and make no provider calls. Do not copy
project-specific allowlists. Report missing tools or unrun checks honestly.

Use the project's browser/functional suite for cold load, mobile, keyboard,
navigation, forms and consent where relevant. Read back actual platform identity
and settings only within the user's scope. A header's presence is not proof that
all intended behavior is enforced. Alert delivery and owner account controls need
their own evidence when requested; this tool does not exercise them.

Finish [release-receipt.md](templates/release-receipt.md) with PASS, FAIL, REVIEW,
NOT RUN or N/A plus evidence, scope and remaining actions. A passing baseline,
technical validation, owner acceptance and public release are distinct states.
No background service or scheduled monitor is installed by this skill.
