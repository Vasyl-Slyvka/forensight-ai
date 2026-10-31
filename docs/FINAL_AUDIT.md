# Final engineering audit — v0.1.0

**Date:** 2026-10-31, Europe/Kyiv. **Decision:** GO for the declared single-user,
localhost media workbench. No known P0/P1 implementation defect remains in that
scope. This decision does not certify detector accuracy, native-code security or
public-hosting readiness.

The implementation was reviewed against the published release candidate
`v0.1.0-rc.1` (`a6aa7bd0fe53cee735cf874c9dbb0436005d539c`). The starting working
tree matched that tag. The tested final implementation commits are:

- `ae962e4`: UI/accessibility/privacy corrections and browser regressions.
- **`d9c64e28bd8ef76fe7e38b022e4d7fd910adf353`**: final deployment and smoke tooling.

Subsequent commits contain portfolio assets and documentation. The immutable
`v0.1.0` tag identifies the final source/assets tree; the release's
`RELEASE_MANIFEST.json` records its exact final commit and asset checksums. Existing
history and `v0.1.0-rc.1` are retained.

## Audited scope and verified findings

| Area | Concrete review / executed evidence |
| --- | --- |
| API and ingestion | Typed options, real content identification, streamed/body/pixel/duration limits, two validation slots, random storage directories and safe failures; native and API tests exercised malformed/unsupported media and oversized requests. |
| Durable lifecycle | SQLite is the queue; atomic enqueue/claim, exclusive OS lease, queued cancellation, running-job refusal, interrupted-job failure without paid replay, retention, terminal deletion and source-hash rechecking are implemented and tested. A completed report/hash survived an actual API-container restart. |
| Evidence correctness | Real C2PA tests covered absent credentials, valid/untrusted signatures, explicit-anchor trust and tampered pixels. Fusion tests preserve dependent SynthID observations, opposing same-target findings, original/derived scope and distinct AI-origin/manipulation targets. Diagnostics never vote as classifiers. |
| Provider isolation | Individual detector failure remains error evidence. Global enablement, credentials, job consent, separate watermark consent and invocation limits precede external calls. Creation POSTs are not retried; bounded idempotent polls retain explicit failures. Contract fixtures are not live account proof. |
| Model integration | Reviewed model/revision, manifest, config/processor/weight hashes, Fake/Real map, local safetensors and CPU execution are enforced. Actual inference passed on Windows and Linux, including a network-disabled/read-only container. |
| UI and reports | Every main page, real upload/progress/results/evidence/history/settings/export/deletion, mobile navigation, empty states and connection/error messages were reviewed. Browser tests cover real reports plus clearly labeled state/capability fixtures. HTML reports escape untrusted values. |
| Security/privacy | Localhost bindings, origin/host guards, bounded subprocesses, disabled remote C2PA/OCSP, secret exclusion, consent/cost boundaries, safe resolved deletion and dependency audits were reviewed. No paid requests or private-media uploads occurred. |
| Reproducibility | Fresh native installation, frozen frontend lockfile, production Docker builds/startup, generated lawful fixtures, actual HTTP/ML/browser checks and versioned environment records. Docker/native setup instructions were checked against executed commands. |
| Portfolio | Six actual application PNGs, actual JSON/HTML exports, a 63.16-second unedited browser recording, capture metadata and an English Upwork preparation package. No mocked responses were used for these assets. |

The backend pipeline, adapters, categorical fusion and database architecture were
retained. No new detector, distributed subsystem or public service was introduced.

## Actual defects corrected

| Finding | Correction and regression evidence |
| --- | --- |
| An unavailable provider retained in browser preferences could stay selected and prevent submission while its checkbox was disabled. | New jobs include only currently available selected methods; settings allow removing an old unavailable selection. A browser regression creates a real diagnostics-only job from that state. |
| A parsed preference with `detectors: null` crashed upload with `Cannot read properties of null (reading 'includes')`. | Validate persisted structure, known detector IDs, mode and bounded numeric fields. Invalid preferences recover to safe defaults; the browser regression asserts no page error. |
| Browser-storage write failure could throw without truthful persistence feedback. | Preferences remain usable for the session; the UI explicitly states storage is unavailable and does not claim a successful saved preference. |
| File/provider changes retained earlier external/watermark consent, and hidden watermark consent could remain after removing Resemble. | Reset both consents on file or selection changes and when consent is revoked; watermark submission also requires selected Resemble. The regression uses a UI-only availability fixture and sends an actual local diagnostics job with both consents false. No paid endpoint is invoked. |
| Closed mobile navigation remained keyboard-focusable off screen; the first focus target was at x = -241. | Closed mobile navigation is inert. Added expanded/controlled/current/pressed state, Escape handling, a skip link and main-content focus after navigation. Keyboard and mobile regressions pass. |
| The file input lacked an accessible name; the footer and evidence timing text failed contrast scans. | Added the input label and improved text colors/sizes while retaining the dark teal identity. Targeted WCAG 2 A/AA and 2.1 AA axe scans now report no violations. |
| Scrollable evidence JSON could not receive keyboard focus. | Named, focusable evidence/technical regions with visible focus outlines; actual evidence-view scans pass. |
| A late poll for an older analysis could replace a newly opened record. | Ignore disposed/outdated selection responses and avoid overlapping polls. A regression delays an older real job's response, opens another real job, then releases the old response. |
| Deleting the only item on the final history page could leave an empty page and an inverted range. | Refresh clamps to a valid populated server page. The regression uses pagination metadata fixtures and actual analysis deletion. |
| The web container had no actual healthcheck. | Added a bounded localhost nginx check. Both API and web now report healthy, and browser/HTTP checks run through the production proxy. |
| Documentation retained an old Transformers version, draft-only support status and a technical-first README. | Updated runtime/support status, moved detailed setup into INSTALLATION.md, retained historical records and added a product-first README, navigation guide and genuine portfolio assets. |

No corrected fusion interpretation was needed; existing regression cases were
rerun rather than changing scientifically scoped rules without evidence.

## Fresh execution results

| Check | Actual outcome |
| --- | --- |
| Windows backend, optional real model enabled | **84 passed** |
| New `.venv-stable`, `./backend[dev,c2pa]`, no ML extra | **83 passed, 1 skipped**; deliberate optional-model skip |
| Linux optional-ML container, tests run as `forensight` | **84 passed**, including real inference |
| Ruff lint / format | Passed; final backend/scripts source checked |
| Mypy | Passed, **20** application source files, on Windows and Linux |
| `pip check` | No broken requirements in tested fresh base, native ML and Linux verification environments |
| TypeScript / ESLint / Prettier / production build | Passed; final frontend bundle built successfully |
| Final default production-container browser run | **8 passed**; missing optional model remained unavailable |
| Final ML-enabled production-container browser run | **8 passed**, including consent renewal and actual CPU classification |
| Targeted automated accessibility | Zero violations for the exercised WCAG tags across main pages, mobile settings, result summary and expanded evidence; not an accessibility certification |
| Compose default and ML configuration | Passed |
| Production image builds / loopback health | Passed; API UID 10001, both services healthy on localhost:8000/5173 |
| Image, WAV and MP4 HTTP checks | Completed, source hashes matched, history/JSON/HTML worked, video derivatives recorded, deletion returned 404 |
| Container restart persistence | Passed; completed report/hash survived restart and was deleted afterwards |
| Actual model without network | Passed with `--network none`, read-only root and read-only verified weights |
| Workflow syntax | actionlint **1.7.12** passed; optional ShellCheck/Pyflakes integrations were not run |
| GitHub-hosted Actions | **Externally blocked**; read-only run listing showed no executions. No dispatch retry or billing action was performed in this pass. |

Chromium ran on Windows against the actual Linux Docker services. This is not a
claim that GitHub-hosted Linux browser jobs executed. The test runner's color-env
warning and Starlette's HTTPX deprecation warning remain non-failing maintenance
items; no application page/console error occurred in the asserted real workflow.
Server-log review found transient nginx connection refusals during the deliberate
API restart; the restored stack's subsequent checks had no new server errors.

### Executed commands

Commands were run from the repository root unless a working directory is stated.
PowerShell used the explicit virtual-environment executable; `pnpm` below denotes
the declared **11.25.0** manager (invoked through its installed runtime executable).

```powershell
$env:FORENSIGHT_TEST_MODEL_PATH='models/dima806'
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m ruff check --config backend/pyproject.toml backend scripts
.\.venv\Scripts\python.exe -m ruff format --check --config backend/pyproject.toml backend scripts
.\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml backend/app
.\.venv\Scripts\python.exe -m pip check
```

Fresh native installation was executed in `.venv-stable`, followed by `pip check`
and `pytest backend/tests -q` with the model opt-in unset. Frontend commands in
`frontend`: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm build`, and
`pnpm test:e2e`. The final browser run set `FORENSIGHT_E2E_MODEL=1` against the
configured ML backend. No paid credentials are needed by these checks.

```sh
docker compose config --quiet
docker compose -f docker-compose.yml -f docker-compose.ml.yml config --quiet
docker compose build
docker compose -f docker-compose.yml -f docker-compose.ml.yml up -d --wait --wait-timeout 120
python scripts/smoke.py --base-url http://127.0.0.1:5173
python scripts/smoke.py --base-url http://127.0.0.1:5173 --media-file examples/generated/sample.wav
python scripts/smoke.py --base-url http://127.0.0.1:5173 --media-file examples/generated/sample.mp4
```

The Linux verification container installed `./backend[dev,c2pa]`, mounted public
`scripts/` read-only for evaluator tests, and ran pytest/Ruff/Mypy via
`runuser -u forensight`. Model opt-in was `/models/dima806`; installation used root
only inside that disposable test container. Runtime API operations use UID 10001.

The offline inference check used the optional image with `--network none
--read-only --tmpfs /tmp`, read-only model/input mounts and
`python -m app.adapters.local_ml /input/sample.png /models/dima806`. Its JSON was
checked for a finite score, documented label and the expected weights hash, not
merely a zero exit code. The existing weights were reused; no checkpoint was
downloaded during finalization.

## Dependency review and coverage limits

Fresh evidence is retained in [validation/v0.1.0/](validation/v0.1.0/):

- [Default Python CycloneDX inventory](validation/v0.1.0/runtime-python-sbom.cdx.json):
  **33** catalogued third-party runtime packages, no reported advisories.
- [Optional Linux ML audit](validation/v0.1.0/ml-dependency-audit.json): **56**
  catalogued packages, no reported advisories. `torch 2.15.0+cpu` could not be
  catalogued by that PyPI lookup and was explicitly skipped.
- [Separate upstream torch 2.15.0 lookup](validation/v0.1.0/torch-upstream-audit.json):
  no reported advisories. It does not certify the CPU wheel's native binaries.
- [Frontend production audit](validation/v0.1.0/frontend-production-audit.json):
  no reported advisories in the production package set.
- [Complete frontend audit](validation/v0.1.0/frontend-audit.json): **one moderate,
  development-only** advisory, zero high/critical findings. minimatch 10.2.6 is
  reached by lint tooling; [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249)
  describes attacker-controlled glob amplification and lists 11.0.1 as fixed.
  Current upstream ESLint/typescript-eslint constraints still request 10.x.
  Uploaded media never supply lint glob patterns, and minimatch is not part of
  the shipped browser application. A forced cross-major override was not applied.
  This is a tracked development-tool limitation, not a P0/P1 local-runtime blocker.

Audits used `pip-audit 2.10.1` with pinned installed inventories, `--no-deps
--disable-pip`, and no advisory ignore list. They do not inventory/certify OS
packages, FFmpeg/C2PA/native binaries, model safety or all application logic.
The narrow tracked-file scanner is also not a comprehensive security audit.

## Scientific scope and demonstration provenance

The supported model revision remains
`29e4cf9efc543845610045f6ba7e88e5cf9d9301`; weights SHA-256 remains
`b38e7d3de2be44b224cb4cffe881a0c4b75f7283c5d4a2017fbadd58bd41fdef`.
Tested optional runtime: PyTorch **2.15.0+cpu**, Transformers **5.22.1**,
safetensors **0.8.0**. Labels/scores retain their actual meaning and are uncalibrated.

CIFAKE was assessed as a possible small pilot but not used: underlying image-rights
provenance and model-training independence were not established, and its tiny
generic-object domain differs from this older face-oriented model. See the
[candidate assessment and reproducible guide](EVALUATION.md). Evaluation arithmetic
tests passed; **independent empirical detector accuracy remains unestablished**.

The [portfolio package](../portfolio/README.md) uses one original procedural PNG,
not private media or accuracy ground truth. Six PNGs, actual JSON/HTML reports and
an unedited **63.16-second** silent 1280×960 WebM were inspected. Capture method
versions and the sample hash are recorded in
[CAPTURE.json](../portfolio/screenshots/CAPTURE.json); video duration/hash are in
[VIDEO.json](../portfolio/demo/VIDEO.json). English-locale captures contain no
mocked findings, credentials, private paths or OS dialogs. Only the owned demo job
was removed afterwards. The 561-character Upwork description is preparation copy;
no Upwork account was accessed or modified.

## Residual limitations and release gates

| Gate / limitation | Assessment |
| --- | --- |
| Known critical implementation defects | None remaining in declared localhost/single-user scope after the concrete corrections and fresh checks above |
| Build, tests, upload/report/deletion, Docker, optional ML | Passed locally; genuine artifacts and exact environment snapshots retained |
| Public assets / secrets | Reviewed procedural assets only; staged hygiene passed for **130 tracked files**, and **25** Markdown files had no broken local links; no uploads, weights, database or populated `.env` are included |
| External provider access | OpenAI/Resemble remain contract-tested and paid-live-unverified; no billing request is a release gate |
| Unsupported methods | No audio classifier, temporal/lip-sync/cross-modal neural detector or automated Google/ElevenLabs integration |
| Native and public-service security | No hardened native sandbox, authentication, tenant isolation or secure-erasure guarantee; keep deployment local |
| Research performance | No independent accuracy/calibration result; no procedural fixture is presented as a benchmark |
| Development dependency | One scoped moderate lint-only advisory remains as described above |
| Remote CI | External account restriction; owner reports an existing support ticket. No billing settings, payment methods, paid services or bypasses were touched. Remote CI is not a software failure or release gate here. |

Final review retained the existing local-workbench scope and stopped after release
acceptance. Future research/public deployment are roadmap items, not unfinished
requirements for this version. The owner only needs to upload the prepared
portfolio assets/copy to Upwork and continue their already-submitted GitHub support
case separately.

### Environment records

Windows: Python **3.13.15**, Node **24.22.1**, pnpm **11.25.0**; Playwright
**1.62.1** Chromium and axe-core Playwright **4.14.0**. Docker Desktop Linux engine
**29.8.1**, Compose **5.5.1**, x86_64. Native base/ML and Docker base/ML package
snapshots are retained beside the audit outputs. Cached Docker layers were reused
where inputs were unchanged; no clean-room/no-cache build is claimed.
