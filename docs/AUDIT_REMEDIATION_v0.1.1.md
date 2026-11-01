# Audit remediation — v0.1.1

This is the historical pre-publication remediation record. Its authorization and
release recommendation describe that earlier task. See the
[release notes](releases/v0.1.1.md) and
[GitHub release](https://github.com/Vasyl-Slyvka/forensight-ai/releases/tag/v0.1.1)
for the subsequent owner-authorized publication.

Date: **2026-11-01**, Europe/Kyiv. Baseline:
`12ecf17a954d135a1d93790b198537e2f37471fc` on main.
Branch: `fix/audit-remediation-v0.1.1`. Existing stable `v0.1.0` remains at
`409d04f28fccaa95c69bc94868714aa93688c00d`.

The independent QA, feature, security, AI/ML, test, roadmap and verdict reports
were consulted as investigation evidence. Corrections were made in the source
repository. The external audit directory was not modified or copied into it.

## Findings, reproductions and corrections

All provider responses below are labeled offline fixtures, not paid live results.

| ID / severity | Original reproduction and root cause | Correction / regression | Post-fix and second-pass verdict | Remaining risk |
| --- | --- | --- | --- | --- |
| AF-001 / P2 | Injected `PermissionError` for expired-record and orphan directories kept a real new job queued. Cleanup shared the claim try-block and failed before rescheduling. | `services/worker.py`: isolate each failed removal, retain unresolved DB rows, continue other targets, isolate whole-sweep failure, and schedule the next attempt 60 seconds after each sweep, including failures. Log only event/error type. `test_retention.py`: 3 tests cover job completion, other deletion, bounded retries, retained assets/rows, recovery on restart and whole-sweep failure. | **PASS**. Both original regressions failed before the fix; all three now pass on Windows/Linux. | Persistent filesystem failures still require operator repair; this preserves retries, not a hard erasure guarantee. OS calls can still be slow. |
| AF-002 / P2 | Actual local/OpenAI normalizers with invalid/valid C2PA fixtures omitted a verifier-disagreement summary. Five new semantic cases failed before correction. | `adapters/local.py` retains manifest ID. `fusion/engine.py` compares validation states only within matching media scope, excludes known different issuers/manifests, and distinguishes an identifiable same-manifest/default-policy conflict from unresolved verifier scope. `test_c2pa_disagreement.py`: 16 cases; existing fusion and real-signature tests retained. | **PASS**. Contradictions/disagreements are explicit; valid vs trusted and missing provider attribution do not become false contradictions. | Cloud manifest/policy identity is not exposed by the current adapter contract. Its invalid/valid disagreement is qualified, never adjudicated. Real incidence remains unverified. |
| AF-003 / P2 | Real Chromium Settings saved `2.5`; an ordinary PNG submission returned **422**. The edit path preserved fractions although the backend requires an integer. | Shared `src/preferences.ts` normalizes load/save/submission; Settings rejects invalid current edits with feedback and uses integer frame limits. Intervals retain floating-point semantics. `e2e/preferences.spec.ts`: 2 tests exercise invalid edits, persisted invalid values, actual server limits, image/video recovery and a 1.5-second interval. | **PASS**. Original UI regression failed before correction; both tests now pass with real completed jobs and no 422. | Server remains authoritative if policy changes between capability discovery and submission. |
| AF-004 / P3 | Actual forced fallback rejected generated 8×8, 8×64 and 64×8 MP4; HD passed. Dimension regex required at least two digits. | `services/media.py`: positive 1–6-digit dimensions bounded to a stream field. `test_fallback_dimensions.py`: 12 cases cover real tiny/HD clips, malformed/missing/zero/oversized text, attached pictures and pixel limits. Existing ordinary video tests exercised Linux ffprobe. | **PASS**. Three original tiny-video regressions failed before correction; all cases now pass. | FFmpeg fallback remains a bounded text parser; ffprobe is preferred when installed. |
| AF-005 / supported P2 | Generated Ogg Opus reached the real multipart adapter with `asset.opus`; a strict `.ogg` assertion failed. No live rejection was attempted. | `adapters/providers.py`: Resemble-specific extension map. `test_opus_contract.py` checks `.ogg`/`audio/ogg`, original bytes, suppressed private filename, one request, and unchanged OpenAI `.opus` handling. | **PASS — documented contract**. **UNVERIFIED — live acceptance/rejection**. | Provider account access and actual codec acceptance remain live-unverified. |

Resemble's [official direct-upload constraints](https://docs.resemble.ai/detect/create),
checked 2026-11-01, list `.ogg` and matching audio MIME types, but not `.opus`.
No provider calls, billing changes or credentials were used for these contract tests.

## Separate second-pass review

After implementation, final function boundaries/diffs were reread against failure
and adversarial cases, rather than accepting the first targeted green runs.

- Added whole-sweep fault injection to verify that the outer error path also
  reschedules cleanup and permits claiming. Verified failed-removal records survive,
  other terminal targets disappear, retries do not occur on each idle poll, and a
  fresh Database/Worker instance cleans the retained target after the fault clears.
- Found that equal `operator-supplied anchors` descriptions do **not** prove equal
  trust policies. Tightened the direct-conflict gate and added two cases for
  unidentified anchors and differing verifier versions. Both stay qualified.
- Reviewed original/derived hashes, modality, issuer, manifest, validation/trust,
  missing attribution, duplicate SynthID and classifier-target boundaries. No
  score averaging, majority decision or human-origin inference was added.
- Checked load/edit/save/serialization alignment, empty/negative/zero/large and
  fractional frames, old invalid preferences and valid fractional intervals.
- Checked multipart bytes and local-storage identity remain unchanged, and that
  strict dimension boundaries retain malformed-media/pixel-limit rejection.
- Reviewed final dependencies, logs, Docker mounts and Git scope. No dependency
  requirements or lockfile changed; only application version declarations became
  `0.1.1`. No new P0/P1 issue was found in this focused review.

The secondary review was a separate self-review phase, not a claim that a new human
auditor or independent agent certified the patch. Historical audits remain intact.

## Executed verification

| Check | Actual result |
| --- | --- |
| Windows full backend with existing CPU weights | **116 passed, 0 failed, 0 skipped**; 32 new regression cases |
| Linux existing CPU runtime, corrected source mounted read-only, non-root pytest | **116 passed, 0 failed, 0 skipped** |
| Ruff lint / format / Mypy / pip check | Passed; 39 Python files formatted, 20 app files typed |
| Frozen frontend install / TypeScript / ESLint / Prettier / production build | Passed; dependency lock unchanged |
| Complete Chromium suite against default production containers | **10 passed**, including all original 8 tests and 2 sampling regressions |
| Optional ML browser upload/evidence/export/history/deletion workflow | **1 passed**, actual CPU classification enabled |
| Default and optional ML Compose configuration | Passed |
| Default production builds/startup | Passed; API and frontend healthy on isolated loopback ports 18000/8080 |
| Optional ML startup | Passed using existing CPU image/dependencies with corrected backend source mounted read-only; no fresh ML dependency-image build claimed |
| Image/WAV/MP4 HTTP smoke | Passed through nginx: completion, hashes, derivatives where applicable, history, JSON/HTML and deletion |
| Actual API restart | Completed report/hash survived; owned test job then deleted |
| CPU inference, `--network none --read-only --tmpfs /tmp` | Passed; corrected source and existing model mounted read-only; label, score bounds and weight SHA checked |
| Repository hygiene / documentation links / whitespace | Passed: 137 tracked files, zero hygiene issues; 26 Markdown files, zero broken local links; clean diff check |

An initial ESLint failure in the new test fixture's empty destructuring was
corrected, then lint/format/build passed. Expected pre-fix regression failures are
recorded above. Starlette's HTTPX deprecation and Playwright color-environment
warnings were non-failing. Logs showed transient nginx connection refusals during
the deliberate API restart; completed workflows recovered. Browser assertions
found no application console/page errors or unexpected external HTTP requests.

### Commands

PowerShell from the repository root (frontend commands run in `frontend`). `pnpm`
denotes the declared 11.25.0 runtime, invoked through its installed Node executable.

```powershell
$env:FORENSIGHT_TEST_MODEL_PATH='models/dima806'
.\.venv\Scripts\python.exe -m pytest backend/tests -q --tb=short
.\.venv\Scripts\python.exe -m ruff check --config backend/pyproject.toml backend scripts
.\.venv\Scripts\python.exe -m ruff format --check --config backend/pyproject.toml backend scripts
.\.venv\Scripts\python.exe -m mypy --config-file backend/pyproject.toml backend/app
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe scripts/audit_repo.py
.\.venv\Scripts\python.exe .browser-qa/link_audit.py
```

```powershell
pnpm install --frozen-lockfile --store-dir .pnpm-store
pnpm typecheck
pnpm lint
pnpm format:check
pnpm build
$env:FORENSIGHT_E2E_BASE_URL='http://127.0.0.1:8080'
pnpm test:e2e
# After starting the isolated optional ML backend:
$env:FORENSIGHT_E2E_MODEL='1'
pnpm test:e2e local.spec.ts --grep 'real local upload'
```

```powershell
docker compose config --quiet
docker compose -f docker-compose.yml -f docker-compose.ml.yml config --quiet
docker compose -p forensight-remediation -f docker-compose.yml -f .browser-qa/remediation.compose.yml up --build -d --wait --wait-timeout 120
.\.venv\Scripts\python.exe scripts/smoke.py --base-url http://127.0.0.1:8080
.\.venv\Scripts\python.exe scripts/smoke.py --base-url http://127.0.0.1:8080 --media-file examples/generated/sample.wav
.\.venv\Scripts\python.exe scripts/smoke.py --base-url http://127.0.0.1:8080 --media-file examples/generated/sample.mp4
.\.venv\Scripts\python.exe .browser-qa/remediation_persistence.py
.\.venv\Scripts\python.exe .browser-qa/remediation_offline.py
docker compose -p forensight-remediation -f docker-compose.yml -f docker-compose.ml.yml -f .browser-qa/remediation.compose.yml -f .browser-qa/remediation-ml.compose.yml up --no-build -d --wait --wait-timeout 120
```

Disposable `.browser-qa` helpers/overlays are local verification tooling, not release
artifacts. The base overlay resets `env_file`, disables external/watermark processing,
empties model settings and replaces port mappings with 18000/8080. The separate
project uses its own named volume. The ML overlay reuses `forensight-api-cpu:local`,
sets `PYTHONPATH=/opt/forensight/backend`, and mounts `./backend` there read-only;
the normal ML Compose file supplies the read-only model mount. Linux verification
used `compose run --rm --no-deps --user root` with that configuration, mounted
`scripts/` read-only, installed pytest/pytest-asyncio only inside the disposable
container, ran `pip check`, then:

```sh
runuser -u forensight -- python -m pytest backend/tests -q -p no:cacheprovider --basetemp=/tmp/remediation-pytest
```

Its model opt-in was `/models/dima806`. Offline verification ran
`python -m app.adapters.local_ml /input/sample.png /models/dima806` in the same
existing CPU runtime with networking disabled, read-only source/input/weights and
a temporary `/tmp`. No model download occurred. Verified weight SHA-256:
`b38e7d3de2be44b224cb4cffe881a0c4b75f7283c5d4a2017fbadd58bd41fdef`.

Environment: Windows Python 3.13.15, Node 24.22.1, pnpm 11.25.0,
Playwright 1.62.1/Chromium; Docker Linux engine 29.8.1, Compose 5.5.1.
Existing optional runtime: PyTorch 2.15.0+cpu, Transformers 5.22.1.

## Browser harness investigation

The independent audit used an unsupported origin (15173), which the server
correctly rejected, and did not rerun the complete suite successfully. The patch
adds an explicit already-running-server option, `FORENSIGHT_E2E_BASE_URL`, and
checks browser requests against that exact origin. This run used supported 8080
with a separate Docker volume and did not weaken application origin controls.
No tests were disabled or timeouts increased. The entire 10-test suite passed.

## Remaining limitations and recommendation

**Ready for owner-approved v0.1.1 release within the existing localhost scope.**
No confirmed audit defect remains unresolved. The branch is prepared for review;
this task does not authorize publishing a new tag/release or merging into main.

- Paid provider behavior is live-unverified; no real rejection is claimed for AF-005.
- Potential intermediate Resemble classifier metrics while top-level status is
  `processing` remain unverified. Documentation now limits preservation claims to
  a received `completed` payload; no speculative provider behavior was implemented.
- GitHub Actions remains externally restricted; no dispatch, billing change or
  successful remote CI claim was made.
- Independent accuracy/calibration, audio/temporal/lip-sync models and public
  deployment hardening remain outside scope. Native parser safety is not certified.
- The previously documented moderate development-only minimatch advisory and
  Python dependency-lock/native audit coverage limits remain; no fresh advisory
  scan or dependency upgrade is claimed in this remediation.
- `.env`, credentials, verified weights and existing user volumes were not edited
  by the tests. All created jobs belonged to the isolated project and were removed;
  existing user data and the v0.1.0 release assets/tag were preserved.
