# ForenSight

**A local-first workbench for media provenance and AI-content evidence.**

Upload an image, audio recording or video. Inspect Content Credentials, technical
signals and an optional offline image classifier, then export a report that keeps
each finding's scope, source and uncertainty visible.

![ForenSight dashboard](portfolio/screenshots/01-dashboard.png)

[Upload workflow](portfolio/screenshots/02-upload.png) ·
[Analysis results](portfolio/screenshots/03-results.png) ·
[Evidence explorer](portfolio/screenshots/04-evidence.png) ·
[Mobile view](portfolio/screenshots/06-mobile.png)

These are genuine captures of the running application using original procedural
demonstration media. They show executed workflows, **not measured detector accuracy**.

[Quick start](#quick-start-with-docker) · [Final audit](docs/FINAL_AUDIT.md) ·
[Documentation](docs/README.md) · [Demo assets](portfolio/README.md) ·
[GitHub releases](https://github.com/Vasyl-Slyvka/forensight-ai/releases)

## Why it exists

Credentials, metadata and classifier outputs answer different questions. ForenSight
puts them in one reviewable record while preserving missing coverage, correlated
signals and disagreements. It is a single-user local application for research,
inspection and engineering demonstrations.

**Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation.**

## What works

| Capability | Implemented scope |
| --- | --- |
| Media ingestion | Content-validated PNG/JPEG/WebP; WAV/MP3/FLAC/AAC/Opus; supported MP4/MOV/WebM, with size/duration/pixel limits and SHA-256 fingerprints |
| Local provenance | Real C2PA SDK inspection: missing, invalid, valid/untrusted and trusted under explicit operator anchors |
| Media diagnostics | Metadata/container/stream inspection, bounded video frames and derived audio with transformation records |
| Optional local AI | Licensed pretrained ViT image classifier, verified local safetensors, CPU inference and explicit uncalibrated score semantics |
| Durable workflow | SQLite queue, one worker, restart recovery, isolated detector failures, history and deletion |
| Reports | Scoped evidence, dependency-aware categorical fusion, JSON downloads and printable HTML |
| External adapters | OpenAI/Resemble implementations with contract tests; disabled by default and **not live-verified with paid accounts** |

Google/ElevenLabs remain manual/unavailable. Audio classification, temporal deepfake
and lip-sync models are not implemented. See [provider capabilities](docs/PROVIDER_CAPABILITIES.md).

## How the system works

```mermaid
flowchart LR
    UI[React / TypeScript dashboard] --> API[FastAPI: validate and fingerprint]
    API --> Files[Preserved originals / bounded derivatives]
    API --> DB[(SQLite durable jobs)]
    DB --> Worker[Single worker]
    Worker --> Local[Diagnostics / C2PA / optional CPU model]
    Worker --> Cloud[Selected, consented provider adapters]
    Local --> Evidence[Typed evidence and dependency groups]
    Cloud --> Evidence
    Evidence --> Report[Categorical fusion / JSON / printable HTML]
    Report --> DB
    DB --> UI
```

The API and worker share one process; SQLite is the actual persistent queue. An OS
lease prevents a second worker sharing the same data directory. Provenance checks
use original bytes; derivatives retain separate hashes and transformation history.
Read the [architecture](docs/ARCHITECTURE.md) for implementation details.

**Stack:** Python, FastAPI, Pydantic, SQLAlchemy/SQLite, React, TypeScript, Vite,
FFmpeg, c2pa-python and Docker/nginx. Optional ML uses PyTorch, Transformers and
safetensors. Verification uses Pytest, Ruff, Mypy, ESLint, Playwright and axe-core.

## Quick start with Docker

Requirements: a running Docker Engine and Compose **2.24+**. The default application
needs no API key, model download, Python or Node installation on the host.

```sh
git clone https://github.com/Vasyl-Slyvka/forensight-ai.git
cd forensight-ai
docker compose up --build -d --wait
```

Open [the dashboard](http://127.0.0.1:5173), [API health](http://127.0.0.1:8000/api/v1/health)
or [API documentation](http://127.0.0.1:8000/docs). Ports bind to localhost. Both
containers have health checks. The first build downloads dependencies; subsequent
local analyses need no paid provider.

```sh
docker compose down
```

Stopping the stack retains the named data volume. Adding `-v` deletes it. Keep one
API process/container. See [installation and configuration](docs/INSTALLATION.md)
for tested PowerShell/POSIX setup, native development, limits and troubleshooting.

## Optional offline image classification

The default image runs diagnostics and C2PA without model weights. For the optional
classifier, explicitly provision the reviewed Apache-2.0 model and record its pinned
revision/checksums. Existing validated weights can be reused.

With the host model directory configured in `.env`:

```sh
docker compose -f docker-compose.yml -f docker-compose.ml.yml up --build -d --wait
```

The CPU overlay installs optional dependencies and mounts the existing weights
read-only. Builds do not bundle or download model weights; inference is offline.
Use both `-f` arguments for later ML-stack operations. Exact provisioning commands
and the tested revision are in [installation](docs/INSTALLATION.md#optional-cpu-model).

The [model card](https://huggingface.co/dima806/deepfake_vs_real_image_detection)
warns of concept drift. Independent accuracy and calibration are not established.
Its Fake-class softmax is not an authenticity probability or proof of malicious editing.

## Example workflow

1. Open **New analysis** and choose an original supported file.
2. Keep **Local** mode and select available checks.
3. Run analysis; processing progress measures stages, not authenticity.
4. Read the evidence dimensions, individual method findings and limitations.
5. Inspect versions, source hashes, uncalibrated scores and dependency groups.
6. Download JSON or open the printable report; revisit history or delete local data.

The [Demo assets](portfolio/README.md) include six genuine screenshots, a
63.16-second video walkthrough, sample reports and a repeatable demonstration script.

## API overview

| Endpoint | Purpose |
| --- | --- |
| `GET /api/v1/health`, `/capabilities`, `/providers` | Runtime status, limits and actual method availability |
| `POST /api/v1/analyses` | Multipart media plus validated options; returns a persistent job |
| `GET /api/v1/analyses` | Paginated local history |
| `GET /api/v1/analyses/{id}` | Job state and eventual report |
| `GET /api/v1/analyses/{id}/evidence` | Normalized method records |
| `GET /api/v1/analyses/{id}/report?format=json` or `html` | Download or printable report |
| `POST /api/v1/analyses/{id}/cancel` | Cancel queued work; running jobs return 409 |
| `DELETE /api/v1/analyses/{id}` | Delete terminal analysis and associated local media |

See the generated OpenAPI schema at `/openapi.json`. Swagger UI uses its usual CDN
assets; the application itself uses local assets and system fonts.

## Tests and validation

Fresh release results, exact commands, environment records and acceptance gates
are in [FINAL_AUDIT.md](docs/FINAL_AUDIT.md). The earlier
[release-candidate validation](docs/VALIDATION.md) is retained as an engineering record.

```sh
python -m pytest backend/tests -q
python -m ruff check --config backend/pyproject.toml backend scripts
python -m ruff format --check --config backend/pyproject.toml backend scripts
python -m mypy --config-file backend/pyproject.toml backend/app
python scripts/audit_repo.py
```

From `frontend`: `pnpm typecheck`, `pnpm lint`, `pnpm format:check`, `pnpm build`,
and `pnpm test:e2e`. Tests use local checks and labeled contract fixtures, with no
paid provider calls. Real-model tests require the documented explicit opt-in.

GitHub-hosted Actions remains externally blocked at account level; the owner has
already contacted support. Local verification is recorded separately. No successful
remote CI run is claimed, and billing settings are not changed by this project.

## Reading evidence and handling sensitive media

Missing watermarks or credentials do not prove human authorship. Signature validity
and signer trust are separate; neither proves that a signed claim is factually true.
Dependent watermark observations are grouped, and incompatible scores are never
averaged into an overall percentage. Read the [evidence model](docs/EVIDENCE_MODEL.md)
and [fusion policy](docs/FUSION_METHODOLOGY.md).

External processing requires server enablement, selected providers and fresh
per-analysis consent. Extra billable watermark checks have separate consent gates.
Invocation limits are not monetary budgets. This release made no paid detection calls.

Default retention is 24 hours; cleanup runs while the backend is active between
jobs. Reports can contain sensitive metadata. Ordinary deletion is not guaranteed
secure erasure. The app has no authentication or multi-user isolation: keep it local.
See [security/privacy](docs/SECURITY_PRIVACY.md) and [SECURITY.md](SECURITY.md).

## Scope, contribution and license

ForenSight is a local research workbench, not a certified forensic detector or
public SaaS. Runtime tests do not establish detector accuracy. The
[evaluation guide](docs/EVALUATION.md) explains the requirements for genuine labeled
evaluation; [the roadmap](docs/ROADMAP.md) separates future research from this release.

Original source is MIT-licensed. Dependencies, FFmpeg binaries, models and datasets
retain their own licenses. Read [third-party notices](docs/THIRD_PARTY_NOTICES.md).
[Contributions](CONTRIBUTING.md) should preserve the evidence/privacy boundaries.
