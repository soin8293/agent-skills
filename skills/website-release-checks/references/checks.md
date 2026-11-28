# Scope, schemas and result meanings

The checker uses native Node HTTP/DNS requests, not a browser. It requests only
the configured pages, supported manifest/files and explicitly enabled CAA lookups.
Profile paths reject query strings, traversal and common private/decoy path names.
Review the actual list: an unknown alerting endpoint cannot be identified by name
patterns alone. Do not use the checker as a crawler or scanner of arbitrary targets.

Pages: 1 through 20, expected status 200. Headers are a conservative static baseline
for enforced CSP, object/base/framing restrictions, nosniff, HSTS, referrer policy,
Permissions-Policy presence and absence of Refresh/Location. Duplicate/combined CSP
needs manual review. Inline/eval allowances, cookie observation, shorter HSTS and
policy limits remain visible review notes. Legitimate embedding or another policy
may need the site's own checks; a failed generic baseline is not permission to
change production headers until those requirements are understood.

CAA: `enabled:false` requires empty names/issuer arrays and records NOT RUN. Enabled
or legacy scope requires names (up to ten); ordinary issuers must be explicitly
supplied for a passing evaluation. Queries use public Google/Cloudflare DoH with
bounded responses. Alias chains/lookup totals are capped. Failures are indeterminate,
not proof of absent restrictions. Wildcard, critical/parameterized, extra-issuer
or missing policies need manual review and certificate-renewal dependency checks.

The supported local manifest has `schemaVersion:1`, `canonicalOrigin`, `fileCount`,
`totalBytes`, and `files:[{path,bytes,sha256}]`. It supports 1 through 1000 relative
public files, up to 64 MiB each and 256 MiB total. It excludes the manifest itself.
Remote manifest bytes must match the supplied local file exactly, including JSON
formatting. `artifactRoutes` map a declared file to a reviewed public path, such as
`{"index.html":"/"}`. A redirect is never silently accepted as equivalent bytes.

The baseline does not generate or approve a manifest. Use the project's existing
artifact builder/verifier to prove local completeness and candidate identity first.
No scripts or files from the original site's immutable example are required.

Inputs and an existing output receipt are checked before requests. Page bodies
are limited to 4 MiB, DNS responses to 1 MiB, and each request times out after 20s.
Artifact requests use the declared byte size plus one. Four workers compare files.
There is no cross-request atomicity: a changing live release may produce a mixed
observation; retain the receipt and recheck within the actual release procedure.

Exit 0: configured checks passed; warnings and out-of-scope/NOT RUN work can remain.
Exit 1: invalid input, local/output error or execution failure.
Exit 2: a configured check failed, needs CAA review or is indeterminate.
Receipts refuse overwrite and use private file mode where the OS supports it.
Network error details are not echoed. File modes do not establish Windows ACLs;
keep private operational records in the project's appropriate store.

All packaged network tests intercept requests using synthetic responses. They
do not prove current site reachability, resolver behavior, TLS validity, platform
deployment identity, complete CSP effectiveness, browser consent or backend safety.
