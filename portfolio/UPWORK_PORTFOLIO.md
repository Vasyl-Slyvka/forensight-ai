# Upwork portfolio preparation

Prepared copy only. No Upwork account changes, submission or Project Catalog
publication are part of this package.

## Project title

**Recommended:** ForenSight — AI Content Verification Workbench

Alternatives:

- Local-First Media Analysis with Python, React & Docker
- ForenSight — Provenance Inspection & Offline AI Integration

## Developer role

Project owner and AI-assisted software engineering lead. I defined requirements,
directed architecture, reviewed outputs and managed development using Codex. I
directed the implementation, integration, validation and release preparation of
the workbench. This describes project ownership and engineering decisions without
claiming manual authorship of every line.

## Short summary

A local-first full-stack media analysis application combining C2PA inspection,
technical diagnostics and optional offline CPU classification in traceable reports.

## Ready-to-copy portfolio description

The following paragraph contains **561 characters**, including spaces and punctuation:

ForenSight is a local-first media verification workbench built with Python, FastAPI, React, TypeScript, SQLite and Docker. It validates image, audio and video uploads, inspects C2PA credentials, runs optional offline CPU image classification, and produces traceable JSON/HTML evidence reports. Durable jobs, bounded processing, explicit cloud consent and uncertainty-aware results support a reliable workflow. I defined requirements, directed architecture and reviewed an AI-assisted implementation using Codex. Independent detector accuracy is not established.

## Extended technical description

ForenSight implements a modular pipeline from content-validated uploads to stored
evidence reports. FastAPI accepts media, SQLite persists jobs, and a single worker
executes selected methods with separate failure records. Original files receive
SHA-256 fingerprints; video-derived frames and audio retain their own transformation
history. C2PA validation distinguishes credential presence, signature integrity,
signer trust and relevant AI-generation assertions.

An optional pretrained ViT image classifier runs on CPU using pinned,
checksum-verified local safetensors weights. Its output remains an uncalibrated
classifier score. Dependency-aware rules group observations of the same signal
and preserve disagreements instead of averaging unrelated scores into a single
authenticity percentage.

The React dashboard supports upload previews, available-method selection, progress,
evidence inspection, history, deletion and JSON/HTML export. Docker supports the
default local workflow and an optional CPU ML variant. External adapters require
server enablement and per-analysis consent; their contract tests do not establish
live paid-provider access. See the [final audit](../docs/FINAL_AUDIT.md) for current
executed validation and release status.

## Problem and solution

**Problem:** Media provenance, metadata and classifier outputs are easy to confuse,
especially when unavailable methods or correlated watermark observations are hidden.

**Solution:** A local workbench that exposes method availability, preserves original
and derived evidence, makes processing explicit and exports findings with their
limitations intact.

## Key deliverables

- Typed REST API and durable analysis-job workflow.
- Bounded image/audio/video ingestion and media processing.
- Real local C2PA verification and optional pretrained CPU image inference.
- Normalized evidence, dependency grouping and explainable categorical results.
- Responsive dashboard with reporting, history and local data deletion.
- Docker workflows, automated checks, documentation and genuine demonstration assets.

## Technology stack and skills

**Core:** Python, FastAPI, Pydantic, SQLAlchemy, SQLite, React, TypeScript, Vite,
REST APIs, Docker, Docker Compose and Git.

**Media and provenance:** Pillow, FFmpeg, SHA-256 and c2pa-python/C2PA.

**Optional ML:** PyTorch, Transformers, safetensors and a licensed pretrained ViT
image classifier. Model training, audio classification and temporal/lip-sync
detection are not implemented features.

**Quality:** Pytest, Ruff, Mypy, ESLint and Playwright browser testing.

Suggested skills to select when available in the portfolio form: **Python,
FastAPI, React, TypeScript, Docker**. Supporting skills include REST API design,
AI/ML integration, SQL, automation, testing and media/data processing.

## Genuine screenshot order and captions

Use the inspected files in `portfolio/screenshots/`. Do not replace actual
findings with illustrative scores or label screenshots as accuracy evidence.

| Order / file | Caption |
| --- | --- |
| `01-dashboard.png` | Local workspace overview with live analysis-method availability. |
| `02-upload.png` | Original media upload, available detector selection and an explicit analysis plan. |
| `03-results.png` | Completed analysis with separate evidence dimensions and visible uncertainty. |
| `04-evidence.png` | Inspectable method status, version, source fingerprint and score semantics. |
| `05-report.png` | Printable HTML report containing the actual exported evidence and limitations. |
| `06-mobile.png` | Responsive mobile layout for the same local analysis workflow. |

Use dashboard, completed results and evidence explorer first when the form permits
fewer images. A genuine optional video can follow the [demo script](DEMO_SCRIPT.md).

## GitHub and promotional copy

**Repository:** https://github.com/Vasyl-Slyvka/forensight-ai

**Description:** Local-first media verification workbench with C2PA, optional CPU
image classification, durable jobs and traceable evidence reports.

**Topics:** `content-provenance`, `c2pa`, `media-forensics`, `deepfake-detection`,
`local-first`, `fastapi`, `react`, `typescript`, `pytorch`, `docker`, `open-source`.

**Short post:**

I built ForenSight through AI-assisted software engineering with Codex, directing
the requirements, architecture and review. The local workbench combines Python
APIs, a React interface, durable jobs, C2PA inspection and optional CPU inference.
Its reports keep evidence and uncertainty visible. Source, reproducible workflows
and genuine application captures are available on GitHub; independent detector
accuracy remains unvalidated.

## Client-facing positioning

Use this project to discuss delivery of Python applications, REST APIs, AI/ML
integration, full-stack interfaces, media/data processing, automation, Docker
workflows and reproducible testing. Explain a concrete design decision, such as
durable job recovery or preserving incompatible evidence rather than inventing
a combined probability.

Do not position it as a commercially certified deepfake detection service,
public multi-user SaaS, guarantee of authenticity or evidence of measured detector
accuracy. Avoid unsupported customer outcomes, time savings or production-scale
claims. No personal contact details are embedded in these materials.
