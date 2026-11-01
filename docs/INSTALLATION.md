# Installation and configuration

For the fastest local start, use [Docker in the README](../README.md#quick-start-with-docker).
The default build installs diagnostics/C2PA and excludes optional model weights.
Run one backend process and one worker, with ports bound to loopback.

## Native development

Requirements: Python **3.11+** (3.13 tested), Node **24**, and pnpm **11.25.0**.
Install pnpm with `npm install --global pnpm@11.25.0` if needed. A current
FFmpeg/ffprobe installation on PATH is recommended. imageio-ffmpeg supplies a
fallback executable; detailed stream timing benefits from ffprobe.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e './backend[dev,c2pa]'
if (-not (Test-Path -LiteralPath .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

POSIX shell:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e './backend[dev,c2pa]'
test -f .env || cp .env.example .env
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

In a second terminal, from the repository root:

```sh
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open http://127.0.0.1:5173. Vite proxies `/api` to port 8000. Keep the backend
working directory at the repository root so it reads the intended `.env`.

For a safe original workflow fixture, use the activated Python environment:

```sh
python scripts/create_samples.py --video
```

Upload `examples/generated/sample.png`, `.wav` or `.mp4`. These procedural files
exercise application behavior; they are not labeled detector-accuracy examples.

## Optional CPU model

The reviewed model is `dima806/deepfake_vs_real_image_detection`, Apache-2.0.
Its concept-drift warning applies; see [provider scope](PROVIDER_CAPABILITIES.md).
The tested immutable revision is
`29e4cf9efc543845610045f6ba7e88e5cf9d9301`.

With the native virtual environment active:

```sh
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e './backend[ml]'
python scripts/provision_model.py --revision 29e4cf9efc543845610045f6ba7e88e5cf9d9301
```

On PowerShell, substitute `.\.venv\Scripts\python.exe` if the environment is not
activated. Provisioning checks the official license, immutable revision and Hub
weight digest, downloads approximately 343 MB when needed, and writes a local
manifest. Reuse existing validated files rather than downloading them again.

Set the printed `FORENSIGHT_LOCAL_MODEL_PATH` and `FORENSIGHT_LOCAL_MODEL_REVISION`
in `.env` and restart the backend. Inference checks config/processor/weight hashes,
uses local safetensors, disables remote code and Hub/telemetry access, and executes
on CPU in a bounded subprocess. Missing dependencies/weights remain unavailable.

For Docker CPU inference, configure the **host** model directory in `.env`, then:

```sh
docker compose -f docker-compose.yml -f docker-compose.ml.yml up --build -d --wait
```

The host directory must already exist. The overlay mounts it read-only at
`/models/dima806`; it never silently creates a model directory. Model weights are
not copied into the image. Use both `-f` arguments for `logs`, `restart` and `down`.

## Server configuration

The backend reads `.env` from its working directory. Never commit populated files.
Changing server configuration requires a restart. Browser preferences do not edit
server limits, credentials or retention.

| Variable | Default / meaning |
| --- | --- |
| `FORENSIGHT_DATA_DIR` | `data`; SQLite and sensitive original/derived assets |
| `FORENSIGHT_MAX_UPLOAD_MB` | `50`; file ceiling in MiB |
| `FORENSIGHT_MAX_DURATION_SECONDS` | `300`; audio/video duration ceiling |
| `FORENSIGHT_MAX_PIXELS` | `24000000`; image/video dimension ceiling |
| `FORENSIGHT_RETENTION_HOURS` | `24`; terminal-data expiry |
| `FORENSIGHT_FRAME_INTERVAL_SECONDS` / `FORENSIGHT_MAX_FRAMES` | `5` / `12`; sampling default/server ceiling |
| `FORENSIGHT_MAX_PENDING_JOBS` | `20`; queued/running backlog ceiling |
| `FORENSIGHT_SUBPROCESS_TIMEOUT_SECONDS` | `30`; native-processing deadline |
| `FORENSIGHT_C2PA_TRUST_ANCHORS_PATH` | Empty; optional operator-managed PEM, at most 1 MiB |
| `FORENSIGHT_ENABLE_EXTERNAL` | `false`; global transmission gate |
| `FORENSIGHT_OPENAI_API_KEY` / `FORENSIGHT_RESEMBLE_API_KEY` | Empty; optional credentials |
| `FORENSIGHT_MAX_EXTERNAL_INVOCATIONS` | `2`; selected provider submissions per job, not currency |
| `FORENSIGHT_PROVIDER_TIMEOUT_SECONDS` | `60`; external execution deadline |
| `FORENSIGHT_ENABLE_RESEMBLE_WATERMARK` | `false`; additional billable-analysis gate |
| `FORENSIGHT_LOCAL_MODEL_PATH` / `FORENSIGHT_LOCAL_MODEL_REVISION` | Empty; explicitly provisioned model |
| `FORENSIGHT_FFMPEG_PATH` / `FORENSIGHT_FFPROBE_PATH` | Empty; optional executable overrides |

Cloud use additionally requires Hybrid/Cloud mode, explicit provider selection and
per-analysis transmission/possible-billing consent. Watermark surcharges have
separate server and per-analysis gates. A key alone does not enable transmission.
This finalization did not make paid requests or change billing settings.

## Verification

From the root with the Python environment active:

```sh
python -m pytest backend/tests -q
python -m ruff check --config backend/pyproject.toml backend scripts
python -m ruff format --check --config backend/pyproject.toml backend scripts
python -m mypy --config-file backend/pyproject.toml backend/app
python -m pip check
python scripts/audit_repo.py
python scripts/smoke.py --base-url http://127.0.0.1:5173
```

The smoke requires a running app. Frontend checks: `pnpm typecheck`, `pnpm lint`,
`pnpm format:check`, `pnpm build`. For a real browser:

```sh
cd frontend
pnpm exec playwright install chromium
pnpm test:e2e
```

Playwright can start both servers or reuse the running localhost deployment when
`CI` is unset. To test a separately started disposable stack, set
`FORENSIGHT_E2E_BASE_URL=http://127.0.0.1:8080`; the runner then uses that server
without starting or reusing the default services. Use an origin already allowed
by the server (8080 is supported); do not weaken origin checks for testing.
Sampling regressions generate their own original media under `test-results/`.
Set `FORENSIGHT_E2E_MODEL=1` only when that backend has verified
weights. Set `FORENSIGHT_TEST_MODEL_PATH` to the local model directory to opt into
the genuine model pytest test; the default suite deliberately skips that test.

## Troubleshooting

- **Docker engine unavailable:** start the already installed Docker Desktop/Engine;
  `docker compose config --quiet` validates syntax without proving engine execution.
- **Port 5173/8000 occupied:** stop the other local deployment before starting the
  native version. Do not run a second worker against the same data directory.
- **Model unavailable:** verify the installed optional extra, manifest, configured
  revision and existing host mount. Do not substitute a score for an unavailable model.
- **File rejected:** read the server's content-based error. Renaming an extension
  does not add format support. Animated images require a supported video instead.
- **Data remains after stopping:** named volumes are deliberately persistent;
  deleting a terminal job removes its local assets. Ordinary deletion is not secure erasure.
- **Remote CI unavailable:** the owner has already contacted GitHub Support about
  an account restriction. See [Actions status](GITHUB_ACTIONS_SUPPORT.md); do not
  repeatedly dispatch workflows, alter billing or bypass that restriction.
