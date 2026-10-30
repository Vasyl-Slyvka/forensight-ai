# Security and privacy

ForenSight is for one trusted user on localhost. It has no authentication, tenant
isolation or public-service abuse defense. Bind both services to loopback and do
not expose development servers publicly without additional controls.

## Ingestion and native processing

Upload/body bytes are bounded before and while reading. Two simultaneous validation
operations and a bounded durable backlog limit resource use. Actual content is
inspected, images decoded under pixel limits, and audio/video probed with a bounded
first-second decode. This is not a guarantee of integrity throughout a long file.
Duration, pixel, stream, sample-rate/channel and sample-count limits also apply.

Random identifiers determine internal paths. User names are presentation metadata,
not trusted filenames. Deletion resolves and checks a target inside the asset root.
No arbitrary server URL fetching is supported. FFmpeg restricts input protocols to
file/pipe and executes without a shell. Native stdout/stderr each have a four-MiB
cap; processes are terminated on timeout/overflow. C2PA and ML use child processes.

C2PA remote manifests and OCSP are disabled. Optional PEM trust anchors are bounded
to one MiB and operator managed. Model provisioning checks the official license,
immutable revision and weight hash. Inference rechecks local file hashes, permits
only local safetensors and disables Hub access/telemetry and remote code.

Native decoders remain a trust boundary. Image decoding uses only PNG/JPEG/WebP
parsers and requires Pillow 13 or later for the reviewed upstream fixes. Keep
actual FFmpeg builds, Pillow, C2PA,
PyTorch, Python and dependencies current. These process bounds are not a hardened
OS security sandbox or certified forensic environment.

## Storage and lifecycle

Original/derived files and SQLite reports are sensitive local data. Restrict OS
access and use disk encryption where needed. Manifests, metadata, hashes and raw
evidence can themselves reveal information. Default retention is 24 hours from
ingestion; approximately minute-wise sweeps between jobs delete expired terminal records/files.
Queued/running work is not removed mid-execution. Stale orphan uploads are cleaned
after an hour. Terminal analyses can also be deleted manually. Long jobs can delay
sweeps, and no cleanup runs while the backend is closed.

Ordinary deletion does not guarantee erasure from SSD cells, SQLite/WAL remnants,
snapshots, backups, external logs, Docker volumes or copied reports. Downloaded
reports leave this retention boundary. No secure-erasure guarantee is made.

## External transmission and costs

Cloud analysis requires operator enablement, a key, compatible provider selection,
Hybrid/Cloud mode and per-analysis transmission consent. A key alone is insufficient.
Extra watermark analysis has its own server flag and per-analysis consent.
The invocation ceiling counts selected creation requests, not currency or every GET.
Prices/access/retention remain provider-controlled; consult current terms.

Original files leave the machine only for selected external checks. Resemble
zero-retention is a request to that provider, not a local guarantee. Provider JSON
is bounded and sanitized for secrets/URLs. Keys are excluded from Git and API output.
No raw authorization or uploaded filenames are intentionally logged.

Creation POSTs are not automatically repeated. Status-read retries are bounded.
Interrupted running jobs fail explicitly after restart to avoid paid replay.
Queued cancellation prevents execution; an already transmitted request cannot be
recalled. Identical intentional resubmissions create new jobs and may cost again.

## Browser and reporting

Untrusted browser origins cannot mutate the API; trusted-host checks address host
rebinding. These localhost controls do not replace authenticated authorization.
React escapes display text and printable reports HTML-escape metadata, filenames
and provider fields. Reports have restrictive content security policy and no
executable user content. API documentation alone permits its usual Swagger CDN.

Public deployment still requires a reviewed production origin/CSRF strategy, TLS,
authentication/authorization, per-user cost quotas and isolation, stricter native
sandboxing, secret management, incident response and tested backup/retention policy.
See SECURITY.md and THIRD_PARTY_NOTICES.md.
