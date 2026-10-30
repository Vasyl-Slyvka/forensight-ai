# Architecture

ForenSight is a single-user localhost monorepo: React/TypeScript/Vite frontend,
FastAPI/Pydantic API, SQLAlchemy/SQLite persistence, a single durable worker,
filesystem assets, independent adapters, deterministic fusion and JSON/HTML reports.

```mermaid
flowchart TD
    Browser[React application] -->|Multipart file and validated options| API[FastAPI /api/v1]
    API --> Guard[Body, origin and host guards]
    Guard --> Media[Content validation / bounded decoding / hashing]
    Media --> Assets[Random original asset directory]
    API --> SQLite[(SQLite jobs and reports)]
    SQLite --> Claim[Atomic claim by single worker]
    Claim --> Original[Preserved original file]
    Original --> C2PA[Isolated local C2PA SDK]
    Original --> Diagnostic[Technical diagnostics]
    Original --> Sampling[Bounded frames and extracted audio]
    Original --> ML[Optional isolated image classifier]
    Original --> Providers[Selected and consented providers]
    C2PA --> Evidence[Typed evidence]
    Diagnostic --> Evidence
    ML --> Evidence
    Providers --> Evidence
    Evidence --> Fusion[Dependency-aware rules]
    Fusion --> Report[Versioned JSON / escaped HTML]
    Sampling --> Report
    Report --> SQLite
    SQLite --> API
    API --> Browser
```

## Responsibilities

`core/config.py` validates environment settings. `core/database.py` owns durable
records, serialization and atomic queue operations. API handlers validate requests
and return stable schemas; media services identify actual content, enforce limits,
inspect originals and record transformations. The common `Analyze` protocol and
typed capabilities describe adapters. Selected checks report unsupported inputs
explicitly and cannot crash unrelated checks. Fusion performs no media or network
operations. Reporting renders the same stored object as JSON or escaped HTML.

The initial local classifier accepts original images only. Video sampling is a
diagnostic/preprocessing facility; the application does not feed these frames to
a temporal classifier or pretend that frame extraction is lip-sync analysis.

## Jobs and storage

Jobs transition queued → running → completed/failed. Queued jobs can be cancelled;
running cancellation returns 409 because remote requests cannot be recalled.
Provider failures are individual evidence records and need not fail the analysis.

SQLite is the queue, not a mirror of an in-memory task list. `BEGIN IMMEDIATE`
serializes capacity reservation and claiming. WAL and a busy timeout support API
reads during processing. An OS-held lease prevents a second worker sharing the
directory. Startup fails previously running jobs explicitly while preserving queued
work; uncertain billable operations are never silently replayed.

Each random UUID directory holds `original` and optional `derived` assets. User
filenames are presentation data only. Provenance reads original bytes; derivatives
have their own hashes, operations and decoded/requested timestamp distinction.
The worker rechecks original size and SHA-256 before invoking any detector; changed
stored bytes fail the job rather than receiving the upload's original attribution.
History queries omit large report payloads until the specific analysis is requested.

## Resource and privacy boundaries

There are at most two simultaneous upload validations and one executing analysis.
Upload/body size, pixels, duration, stream/channel count, sampling, backlog and
execution times are bounded. Native tools use argument arrays without a shell,
four-MiB stdout/stderr ceilings and hard process timeouts. C2PA and ML run in child
processes. Local C2PA disables remote manifests and OCSP. Local model inference
checks a provisioning manifest and file hashes before loading local safetensors.

Retention sweeps run approximately every minute between jobs, deleting expired terminal records
and asset directories. Orphan upload directories older than one hour are cleaned.
Resolved-path checks prevent deletion of the storage root or an outside directory.
Long-running jobs can delay sweeps, and no cleanup runs while the backend is closed.
Ordinary deletion is not guaranteed secure erasure.

## Deployment

Vite proxies `/api` in development. Docker uses unprivileged nginx for the static UI
and one API process with a named data volume. Host ports bind to loopback. The initial
design deliberately avoids Redis/Celery and horizontal scaling. Public deployment
requires authentication, tenant isolation, stronger sandboxing and cost controls.
See PROVIDER_CAPABILITIES.md and VALIDATION.md for exact verified scope.
