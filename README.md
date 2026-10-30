# ForenSight

A local-first, open-source workbench for multimodal AI-content verification. ForenSight combines C2PA inspection, media diagnostics, optional local classification, and explicitly enabled provider checks into reports that preserve each finding's scope and limitations.

**Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation.**

AI origin, editing, trusted provenance, and truthfulness are different questions. Missing credentials or an absent watermark cannot prove human authorship. ForenSight uses transparent categories instead of a fabricated overall probability.

## Capabilities

- Content-validated PNG, JPEG, WebP; WAV, MP3, FLAC, AAC, Opus; supported MP4, MOV and WebM. Original bytes receive a SHA-256 fingerprint.
- Image dimensions, bounded audio/video decoding, container/codec/stream diagnostics, and representative video frames with decoded timestamps and separate derived hashes.
- Local C2PA inspection through the official SDK: missing, invalid, valid/untrusted, and trusted under explicit operator-supplied anchors remain distinct.
- Persistent SQLite jobs, atomic claiming, a single worker, interrupted-job recovery, retention cleanup and deletion of associated media.
- Normalized evidence, dependent-watermark grouping, explicit uncertainty, and explainable fusion without averaging unrelated scores.
- A responsive dashboard, upload previews and detector selection, history, evidence explorer, JSON downloads and printable HTML reports.
- Optional original-file OpenAI/Resemble adapters, disabled by default. Contract tests do not imply verified live account access.
- An optional licensed CPU image classifier with explicit weight provisioning; genuine local diagnostics and C2PA work without it.
- An offline evaluation CLI with compatible labeled targets, abstentions, confusion matrices, stratification, AUC when meaningful, and Wilson uncertainty intervals.

See [provider capabilities](docs/PROVIDER_CAPABILITIES.md) for exact integration status and official references. Google SynthID and ElevenLabs do not have invented endpoints or automated protected interfaces. See [executed validation](docs/VALIDATION.md) for actual test/build results and remaining limitations.

## Actual application

![Local ForenSight dashboard](docs/images/dashboard.png)

[Results and evidence](docs/images/results.png) · [Mobile layout](docs/images/mobile.png).
These are real localhost captures using original procedural test media, not mockups
or accuracy benchmarks.

## Architecture

```mermaid
flowchart LR
    UI[React / TypeScript dashboard] --> API[FastAPI API]
    API --> Validation[Content validation / hashing]
    Validation --> Files[Local originals / derived assets]
    API --> DB[(SQLite jobs / reports)]
    DB --> Worker[Single durable worker]
    Worker --> Local[Diagnostics / C2PA / optional CPU ML]
    Worker --> Cloud[Opt-in provider adapters]
    Local --> Evidence[Typed evidence]
    Cloud --> Evidence
    Evidence --> Fusion[Dependency-aware rules]
    Fusion --> Report[JSON / printable HTML]
    Report --> DB
```

The API and worker share one process; the queue is persisted in SQLite. An OS lock prevents a second worker sharing the data directory. Run exactly one Uvicorn worker. Read [architecture](docs/ARCHITECTURE.md), [evidence semantics](docs/EVIDENCE_MODEL.md) and [fusion methodology](docs/FUSION_METHODOLOGY.md).

## Quick start: local only

Requirements: Python 3.11+ (3.13 tested), Node.js 24, and pnpm 11.25.0. Install pnpm with `npm install --global pnpm@11.25.0` if needed. A current FFmpeg/ffprobe installation on PATH is recommended. The imageio-ffmpeg dependency supplies a fallback FFmpeg executable; detailed stream timing benefits from ffprobe.

PowerShell, from the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e './backend[dev,c2pa]'
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

POSIX shell, from the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e './backend[dev,c2pa]'
cp .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

In a second terminal:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open [the dashboard](http://127.0.0.1:5173), [API health](http://127.0.0.1:8000/api/v1/health), or [OpenAPI documentation](http://127.0.0.1:8000/docs). Vite proxies `/api` to the backend. The API's schema is available offline at `/openapi.json`; Swagger UI uses its normal CDN assets.

Create original lightweight fixtures, using the activated virtual environment:

```sh
python scripts/create_samples.py --video
```

Upload `examples/generated/sample.png`, leave mode Local, select diagnostics and C2PA, and inspect the completed evidence. The procedural fixtures exercise the pipeline; they do not measure detector accuracy. Videos also produce bounded frame samples and an extracted audio derivative; these operations are not temporal classification or lip-sync detection.

## Optional local machine learning

The Apache-2.0 [ViT model card](https://huggingface.co/dima806/deepfake_vs_real_image_detection) warns of concept drift. Its published metrics are not ForenSight validation results. Provisioning is explicit; inference uses local safetensors only, verifies checksums, disables remote code, and runs in a bounded CPU subprocess.

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e './backend[ml]'
python scripts/provision_model.py
```

The script resolves an immutable revision, checks upstream license/LFS metadata, downloads about 343 MB, and records hashes in the ignored model directory. For reproduction, supply `--revision FULL_COMMIT_SHA`. Set the printed `FORENSIGHT_LOCAL_MODEL_PATH` and `FORENSIGHT_LOCAL_MODEL_REVISION` in `.env`, restart the backend, and select the local classifier. No weights or datasets are committed. Its Fake-class softmax is uncalibrated; it addresses AI-origin classification, not proof of malicious manipulation.

## Configuration and cloud use

The backend reads `.env` from its working directory; start it from the repository root. Settings validate at startup. Key values are never returned by the API.

| Environment variable | Default / meaning |
| --- | --- |
| `FORENSIGHT_DATA_DIR` | `data`; database and sensitive originals/derivatives |
| `FORENSIGHT_MAX_UPLOAD_MB` | `50`; file limit in MiB |
| `FORENSIGHT_MAX_DURATION_SECONDS` | `300`; decoded audio/video duration ceiling |
| `FORENSIGHT_MAX_PIXELS` | `24000000`; image/video dimension ceiling |
| `FORENSIGHT_RETENTION_HOURS` | `24`; terminal records/files expire during periodic sweeps |
| `FORENSIGHT_FRAME_INTERVAL_SECONDS` / `FORENSIGHT_MAX_FRAMES` | `5` / `12`; sampling default and server frame ceiling |
| `FORENSIGHT_MAX_PENDING_JOBS` | `20`; queued/running backlog ceiling |
| `FORENSIGHT_SUBPROCESS_TIMEOUT_SECONDS` | `30`; bounded media/C2PA/ML subprocess duration |
| `FORENSIGHT_C2PA_TRUST_ANCHORS_PATH` | Empty; operator-managed PEM anchors, at most 1 MiB |
| `FORENSIGHT_ENABLE_EXTERNAL` | `false`; global transmission gate |
| `FORENSIGHT_OPENAI_API_KEY` / `FORENSIGHT_RESEMBLE_API_KEY` | Empty; optional credentials |
| `FORENSIGHT_MAX_EXTERNAL_INVOCATIONS` | `2`; selected outbound provider submissions per job, not a currency budget |
| `FORENSIGHT_PROVIDER_TIMEOUT_SECONDS` | `60`; provider execution deadline |
| `FORENSIGHT_ENABLE_RESEMBLE_WATERMARK` | `false`; additional billable watermark gate |
| `FORENSIGHT_LOCAL_MODEL_PATH` / `FORENSIGHT_LOCAL_MODEL_REVISION` | Empty; explicitly provisioned local model |
| `FORENSIGHT_FFMPEG_PATH` / `FORENSIGHT_FFPROBE_PATH` | Empty; optional executable overrides |

Enable an external adapter by configuring its key and global enablement, restarting, choosing Hybrid or Cloud, explicitly selecting it, and granting per-analysis upload/possible billing consent. Optional Resemble watermark checks also require the separate server setting and per-analysis watermark consent. Provider-controlled prices are not hardcoded. A key alone never enables transmission. Local mode prohibits provider requests, and arbitrary server-side URL import is not offered.

## API and reporting

```sh
curl -F 'file=@examples/generated/sample.png;type=image/png' \
  -F 'options={"mode":"local","detectors":["diagnostics","c2pa"]}' \
  http://127.0.0.1:8000/api/v1/analyses
```

Poll `GET /api/v1/analyses/{id}` to a terminal state. Retrieve `/evidence`, `/report?format=json`, or `/report?format=html` for printing. History supports `?limit=20&offset=0`. DELETE removes a terminal analysis and associated files. POST `/api/v1/analyses/{id}/cancel` cancels queued work; running work returns 409 because an in-flight provider request cannot be recalled. Every new submission creates a new job, including identical file bytes; intentional resubmission may incur a new external charge.

## Docker

Requires Docker Engine and Compose 2.24+:

```sh
docker compose up --build
```

The web UI and API bind localhost:5173 and localhost:8000. A named volume persists data. `docker compose down` retains it; adding `-v` deletes it permanently. Use one API process/container. Base images are pinned by digest; Dependabot proposes updates for review. The default images do not bundle ML weights or optional ML dependencies. Local host model paths in `.env` do not automatically mount into a container.

Image builds, healthy startup, image/audio/video analysis and the desktop/mobile
browser workflow were executed on Docker Desktop's Linux engine. See
[validation](docs/VALIDATION.md) for scope and exact environment records.

For optional CPU classification, first provision the reviewed weights using the
model instructions above. `FORENSIGHT_LOCAL_MODEL_PATH` in `.env` must identify the
existing host directory; its model manifest and pinned revision are still checked.
The following overlay installs CPU ML dependencies and mounts that directory
read-only. It never downloads weights during a build or inference:

```sh
docker compose -f docker-compose.yml -f docker-compose.ml.yml up --build -d --wait
```

Use both `-f` arguments for subsequent ML-stack operations. To stop it while
retaining data, use
`docker compose -f docker-compose.yml -f docker-compose.ml.yml down`.
The first ML build downloads additional CPU dependencies. The default build skips
the ML stage and remains independent of weights or the PyTorch index.

## Verification and research

From the root in the virtual environment:

```sh
python -m ruff check --config backend/pyproject.toml backend scripts
python -m ruff format --check --config backend/pyproject.toml backend scripts
python -m mypy --config-file backend/pyproject.toml backend/app
python -m pytest backend/tests -q
python scripts/smoke.py
python scripts/audit_repo.py
```

From `frontend`, run `pnpm typecheck`, `pnpm lint`, and `pnpm build`. The smoke command requires a running backend and performs a real upload, completion, JSON/HTML retrieval and deletion. CI's contract tests never require paid calls. See [evaluation methodology](docs/EVALUATION.md) for genuine labeled manifests, real predictions, abstentions and outcome-compatible comparisons. No detector accuracy is claimed without a real evaluation.

Browser regression tests can start both local servers automatically (the backend
must already be installed in `.venv`, or in the active Python environment):

```sh
cd frontend
pnpm exec playwright install chromium
pnpm test:e2e
pnpm format:check
```

The optional real-model pytest check runs only when `FORENSIGHT_TEST_MODEL_PATH`
points to a provisioned model. Set `FORENSIGHT_E2E_MODEL=1` to include that detector
in browser testing against a backend configured with the same weights. Default CI
does not download model weights. Settings persist browser preferences; server
retention, credentials, budgets and resource ceilings are configured in `.env`.

## Repository and maintenance

Published source: [Vasyl-Slyvka/forensight-ai](https://github.com/Vasyl-Slyvka/forensight-ai).
The default branch is `main`. Monthly Dependabot proposals cover Python, pnpm,
Actions and Docker base images; merging updates requires review and validation.
Repository dependency alerts/security-fix proposals, secret scanning and push
protection are enabled. Workflow actions use verified immutable commit IDs.

GitHub currently rejects CI dispatch with `Actions has been disabled for this user`.
Local validation does not imply remote CI success. The owner can use the prepared
[support request and recovery steps](docs/GITHUB_ACTIONS_SUPPORT.md); no request
has been sent automatically. See [validation](docs/VALIDATION.md) for executed checks.

## Limitations, contribution and license

This is an educational/research workbench, not a certified forensic instrument. Valid signatures do not make every signed claim truthful. Sparse coverage, degraded watermarks and out-of-distribution inputs can remain inconclusive. There is no authentication or multi-user isolation: keep deployment local. Ordinary retention cleanup is not guaranteed secure erasure from SSDs, backups, copied reports, or remote providers.

Priorities are independent labeled evaluation/calibration, additional licensed detectors, real temporal/cross-modal models, stronger native-code sandboxing and authenticated deployment. See [roadmap](docs/ROADMAP.md), [decisions](docs/DECISIONS.md), [security/privacy](docs/SECURITY_PRIVACY.md), [contribution guidance](CONTRIBUTING.md) and [security reporting](SECURITY.md).

Original project source is MIT-licensed; see [LICENSE](LICENSE). Dependencies, FFmpeg builds, models and datasets retain their own licenses. Read [third-party notices](docs/THIRD_PARTY_NOTICES.md).
