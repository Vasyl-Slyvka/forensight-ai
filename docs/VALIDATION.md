# Executed validation and independent audit

This is the preserved **release-candidate** engineering record. For fresh stable
release results and the final audit, read [FINAL_AUDIT.md](FINAL_AUDIT.md).

Dates: **2026-10-30–31** (Europe/Kyiv). This records executed checks, not estimated detector accuracy.
Implementation host: Windows, Python 3.13.15, Node 24.22.1 and pnpm 11.25.0.
Exact tested package snapshots are in validation-environment.txt (clean base install)
and validation-ml-environment.txt (optional CPU inference environment).
validation-docker-environment.txt records the default Linux runtime, and
validation-docker-ml-environment.txt records its optional CPU variant. They are
environment records, not a promise that every package/version supports every OS.

## Local execution results

| Check | Executed result |
| --- | --- |
| Clean virtualenv installation of `./backend[dev,c2pa]` | Passed in a second environment |
| `python -m pip check` | No broken requirements in tested base/ML environments |
| `python -m pytest backend/tests -q`, real model opted in | **84 passed**; includes actual CPU inference |
| Same suite in clean local-only environment | **83 passed, 1 skipped**; skipped test requires deliberately provisioned model |
| Linux application container backend suite | **83 passed, 1 skipped** as nonroot; optional ML is not installed |
| Linux Ruff / format / Mypy | Passed with explicit project configuration; Mypy checked 20 source files |
| Ruff check and format check, backend/scripts | Passed |
| `mypy --config-file backend/pyproject.toml backend/app` | Passed, 20 source files |
| Frontend typecheck, ESLint, formatting, production build | Passed |
| pnpm peer compatibility and vulnerability audit | No peer conflicts or known vulnerabilities at execution time |
| Real browser E2E | **2 passed**, including fresh automatic startup of both servers |
| Browser E2E with real local ML selected | Passed; three local evidence providers completed |
| Browser page/console errors and external requests during local workflow | No errors or outbound requests in the asserted workflow |
| Image HTTP smoke: upload → completion → evidence/JSON/HTML → deletion | Passed |
| Generated WAV and MP4 HTTP jobs | Both completed; C2PA and diagnostics completed; video frame/audio derivatives recorded and deleted |
| Docker Compose configuration validation | Passed |
| Local Docker image builds | Passed on Docker Desktop Linux engine 29.8.1, with digest-pinned Python, Node and nginx bases |
| Container startup / health | API and web healthy; runtime API executes as nonroot UID 10001 |
| Container HTTP smoke | Image via nginx and native WAV/MP4 jobs passed, including reports and deletion |
| Container browser workflow | **2 passed**, desktop/mobile against production nginx and FastAPI |
| Optional Docker CPU inference | Passed with `--network none`, read-only root filesystem and read-only checksum-verified weights |
| Optional Docker ML backend suite | **84 passed**, including genuine inference, followed by passing Ruff/format/Mypy checks |
| Optional Docker ML browser workflow | **2 passed**, with diagnostics/C2PA/classifier all required to complete |
| Real backend-container restart | Completed report and original hash persisted in the named volume; nginx access and deletion passed afterwards |
| Runtime Python dependency audit | No known vulnerabilities after upgrading Pillow to 13.0.0; exact 33 third-party packages audited |
| Workflow syntax | actionlint 1.7.12 passed; all third-party Actions use verified 40-character commit IDs |
| GitHub Actions dispatch | Blocked by GitHub HTTP 422: `Actions has been disabled for this user`; no remote CI run executed |

The Python test client emits a Starlette HTTPX deprecation warning. The Node test
runner emits a FORCE_COLOR/NO_COLOR warning. Neither is a failed validation or a
detector result. They should be reviewed during future dependency maintenance.

## What the tests actually establish

- Real PNG/JPEG/WebP, WAV/MP3/FLAC/AAC/Opus and MP4/MOV/WebM inspection/decoding, including MP3 album artwork and surround channel metadata.
- Upload/hash/pixel/duration/body bounds, streamed oversized-request rejection, subprocess timeout and stdout/stderr limits, host/origin guards and safe resolved deletion targets.
- Actual SDK behavior for missing credentials, valid/untrusted signed data, explicit test-anchor trust and pixel-tampered invalid manifests. Test certificates are generated locally and are not production roots.
- SQLite persistence, atomic concurrent claims, exclusive worker leases, queued cancellation, interrupted-job failure without paid replay, cleanup and rejection of a changed stored original.
- Normalized schemas, HTML escaping, serialization, unavailable/unsupported/error separation, dependent SynthID grouping, conflicting evidence and distinct classifier targets.
- Test-only OpenAI/Resemble response contracts, multipart filenames/auth, secret/URL removal, no paid POST retry, independent watermark completion and classifier preservation when watermark polling fails.
- Evaluation arithmetic, ties, abstention, incompatible targets, missing predictions, nonfinite scores and exact cross-split leakage rejection.
- Desktop upload/report/evidence/history/deletion and mobile navigation/preferences persistence against the actual API. Screenshots in images/ show original procedural media, never private user content or fabricated results.

## Real optional model verification

Official model: `dima806/deepfake_vs_real_image_detection`, Apache-2.0.
Revision: `29e4cf9efc543845610045f6ba7e88e5cf9d9301`.
Weights SHA-256: `b38e7d3de2be44b224cb4cffe881a0c4b75f7283c5d4a2017fbadd58bd41fdef`.
The digest matched official Hub LFS metadata. Actual offline CPU execution and its
isolated adapter completed. Source identity, license, config/processor/weight
checksums and Fake/Real labels are checked. No model weights enter Git.

The fixture was a procedural image, not a labeled test corpus. These runs establish
runtime interoperability, **not accuracy, generalization, calibration or malicious
manipulation detection**. The model card's concept-drift limitation remains explicit.

## Reproducing the checks

Install the backend and frontend as README describes. From the project root:

```sh
python -m pytest backend/tests -q
python -m ruff check --config backend/pyproject.toml backend scripts
python -m ruff format --check --config backend/pyproject.toml backend scripts
python -m mypy --config-file backend/pyproject.toml backend/app
python scripts/create_samples.py --video
python scripts/smoke.py
python scripts/audit_repo.py
docker compose config --quiet
```

The smoke command requires the backend to be running. For the actual-model test,
set `FORENSIGHT_TEST_MODEL_PATH` to a valid provisioned directory before pytest.
From frontend, run `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm build`,
`pnpm exec playwright install chromium`, and `pnpm test:e2e`. Set
`FORENSIGHT_E2E_MODEL=1` for the model path configured in the backend. Test-generated
media and browser artifacts are ignored. Owned test servers are stopped afterwards.

For the production container workflow (the preview is intentionally kept on
localhost), run:

```sh
docker compose build
docker compose up -d --wait --wait-timeout 120
python scripts/smoke.py --base-url http://127.0.0.1:5173
docker compose exec -T api id
```

From `frontend`, `pnpm test:e2e` reuses these healthy localhost servers when `CI`
is unset. Keep `FORENSIGHT_E2E_MODEL` unset because optional ML is not bundled in
the default containers. `docker compose down` stops the stack and retains its data.

For backend native tests inside an ephemeral Linux application container, this
POSIX-shell example mounts only the public scripts needed by evaluation tests:

```sh
docker compose run --rm --no-deps --user root \
  --volume "$PWD/scripts:/opt/forensight/scripts:ro" \
  api sh -c "python -m pip install './backend[dev,c2pa]' && runuser -u forensight -- python -m pytest backend/tests -q -p no:cacheprovider"
```

Installing dev tooling uses root in that disposable container; the tests execute
as the production `forensight` user. It does not install optional model weights.

## Independent engineering review

| Dimension | Conclusion and practical limit |
| --- | --- |
| Correctness | Real native and HTTP paths tested; no universal authenticity conclusion |
| Architecture | Ingestion, storage/queue, adapters, typed evidence, fusion, reporting and frontend pages separated |
| Security | Upload/process/path/transmission boundaries tested; localhost deployment has no authentication or hardened OS sandbox |
| API reliability | Durable jobs, bounded execution, partial provider failure, explicit errors and no uncertain paid replay |
| Offline usability | Diagnostics/C2PA work without paid credentials; provisioned ML is genuinely offline |
| Failure handling | Missing models and unsupported providers are visible; metadata absence is never human-origin proof |
| Evidence interpretation | Target/scope-aware conflicts and shared-watermark grouping; no invented fused percentage |
| Test coverage | Unit/integration/contract/native/browser checks above; no paid live provider tests |
| Reproducibility | Clean backend install, pinned frontend lockfile, model revision/hashes, generated legal fixtures and environment snapshots |
| Portfolio readiness | Source, documentation, CI, license/notices, contributor/security guidance and logical commits prepared |

Critical review fixes included streamed request limits, atomic queue capacity,
conditional cancellation, deletion-boundary checks, actual video timestamps,
album-art classification, source-file integrity rechecking, original/derived
distinction, target-aware fusion and independently awaited watermark results.
The Linux extension also fixed test isolation from operator model-revision
environment variables and made the Windows/POSIX worker-lock branch recognizable
to type checking on both platforms. Ruff explicitly declares `app` as first-party
and uses the same project configuration for backend and scripts.

## Remaining limitations and external verification

OpenAI/Resemble live credentials, access and billing were not exercised. Their
contracts passing is not live integration proof. Google/ElevenLabs automation
remains unavailable/manual. No labeled performance or calibration study was run.
Cross-modal/lip-sync/temporal models, public authentication, currency quotas,
secure erasure and independently certified forensic conclusions are not implemented.

The initial Docker build was interrupted when Docker Desktop quit. Its local log
records an orderly menu-quit request; no engine crash was established. Restarting
the installed Desktop allowed complete Linux image builds, healthy startup, real
image/audio/video HTTP jobs, and browser tests against production nginx. No WSL
reset, reinstall, operating-system changes or external container publication was
needed. The optional ML weights/runtime are not included in the production image.

The extended audit initially reported 39 advisory records for Pillow 12.3.0, with
13.0.0 identified as the fixed version. The backend now requires Pillow >=13,<14
and restricts image decoding to its supported PNG/JPEG/WebP parsers. Native media,
actual ML and browser regressions were rerun after the update. See the upstream
[Pillow security release notes](https://github.com/python-pillow/Pillow/blob/main/docs/releasenotes/13.0.0.rst).

The exact container third-party Python package inventory was audited with
`pip-audit --no-deps --disable-pip`, without an ignore list. No known vulnerabilities
remained at execution time. [runtime-python-sbom.cdx.json](runtime-python-sbom.cdx.json)
is its generated CycloneDX inventory. It excludes the unpublished first-party
ForenSight package and does not inventory Debian packages, native binaries, npm
packages, optional ML dependencies or model weights. This is not a comprehensive
container/OS or application security certification. The pinned package list was
captured before installing audit tooling; no provider credentials were involved.

The optional ML audit additionally found 14 advisory records across the old
Transformers 4.57.6 and setuptools 78.1.0 dependencies. The optional extra now
requires Transformers >=5.10,<6, a compatible Hub 1.x, and setuptools >=84.1.
The tested versions are Transformers 5.22.1, Hub 1.33.0, setuptools 84.2.1 and
PyTorch 2.15.0+cpu. Real inference was rerun after the upgrade, including a
network-disabled Linux container with a read-only filesystem and model mount.

`pip-audit` 2.10.1 reported no advisories in the 56 catalogued optional Linux ML
packages, with no ignored advisories. Its exact output is
[ml-dependency-audit.json](ml-dependency-audit.json). It **could not catalogue the
PyTorch 2.15.0+cpu wheel**. A separate lookup for upstream torch 2.15.0 reported no
advisories ([lookup output](torch-upstream-audit.json)); that does not audit or
certify the CPU wheel's native binaries. The tested Windows ML environment had
66 catalogued packages with no advisories and the same CPU-wheel coverage gap.
The Python inventories do not establish native/OS/model security.

GitHub CI includes Linux native/browser checks and container
build/startup/upload/report/deletion smoke. The repository permits Actions and the
workflow is active, but an explicit dispatch returned HTTP 422:
`Actions has been disabled for this user`. No remote run was created, so Linux CI
and container checks must not be described as passing. Restoring account-level
Actions access requires the repository owner or GitHub; the cause was not established.
The owner has a prepared [support request](GITHUB_ACTIONS_SUPPORT.md); none was sent
automatically. After access is restored, run:

```sh
gh workflow run ci.yml --repo Vasyl-Slyvka/forensight-ai --ref main
gh run list --repo Vasyl-Slyvka/forensight-ai --workflow ci.yml
```

Publication verified: [Vasyl-Slyvka/forensight-ai](https://github.com/Vasyl-Slyvka/forensight-ai)
is public, its default branch is `main`, and the initial published commit matched
local commit `0e7f5b33357f62212316fc77fd9f90fd4c10ef0d`. A new repository was created;
no existing repository was overwritten. Subsequent CI/validation documentation
commits are also published on `main`. Publication succeeds independently of the
account-level Actions restriction above. No successful remote CI result is claimed.
