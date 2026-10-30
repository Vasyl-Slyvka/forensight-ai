# Executed validation and independent audit

Date: **2026-10-30**. This records executed checks, not estimated detector accuracy.
Implementation host: Windows, Python 3.13.15, Node 24.22.1 and pnpm 11.25.0.
Exact tested package snapshots are in validation-environment.txt (clean base install)
and validation-ml-environment.txt (optional CPU inference environment). They are
environment records, not a promise that every package/version supports every OS.

## Local execution results

| Check | Executed result |
| --- | --- |
| Clean virtualenv installation of `./backend[dev,c2pa]` | Passed in a second environment |
| `python -m pip check` | No broken requirements in tested base/ML environments |
| `python -m pytest backend/tests -q`, real model opted in | **84 passed**; includes actual CPU inference |
| Same suite in clean local-only environment | **83 passed, 1 skipped**; skipped test requires deliberately provisioned model |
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
| Local Docker build | Attempted; installed Docker Desktop briefly reported engine 29.8.1, then the build connection ended with EOF and the Linux engine pipe disappeared; retry failed |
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
python -m ruff check backend scripts
python -m ruff format --check backend scripts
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

## Remaining limitations and external verification

OpenAI/Resemble live credentials, access and billing were not exercised. Their
contracts passing is not live integration proof. Google/ElevenLabs automation
remains unavailable/manual. No labeled performance or calibration study was run.
Cross-modal/lip-sync/temporal models, public authentication, currency quotas,
secure erasure and independently certified forensic conclusions are not implemented.

Local container execution remains unverified. Starting the already installed Docker
Desktop made the Linux engine briefly reachable, but it stopped responding during
the build. A subsequent build failed because its named pipe was absent. Compose
configuration validation passed; image builds, container startup and container smoke
did not complete. No operating-system, WSL or Docker installation changes were made.

GitHub CI includes Linux native/browser checks and container
build/startup/upload/report/deletion smoke. The repository permits Actions and the
workflow is active, but an explicit dispatch returned HTTP 422:
`Actions has been disabled for this user`. No remote run was created, so Linux CI
and container checks must not be described as passing. Restoring account-level
Actions access requires the repository owner or GitHub; the cause was not established.
After access is restored, run:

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
