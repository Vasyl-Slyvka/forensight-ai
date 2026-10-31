# ForenSight — project overview

ForenSight is a single-user media verification workbench for localhost. It brings
provenance, technical diagnostics and optional classifier output into one reviewable
record, with each method's scope and uncertainty visible.

## Problem and solution

A file's metadata, credentials and classifier score answer different questions.
Combining them into a confident real/fake percentage can hide missing coverage and
dependent evidence. ForenSight preserves individual findings, groups observations
of the same signal and produces explainable categories without inventing a fused
probability.

## Implemented product

- Image, audio and video upload with content validation, limits and SHA-256 hashes.
- Actual local C2PA inspection, keeping signature validity separate from signer trust.
- Media diagnostics and bounded video-frame/audio preprocessing.
- Optional licensed pretrained image classification using verified local weights
  and offline CPU inference; it is not an audio or temporal video detector.
- Persistent SQLite analysis jobs, isolated detector failures, history and deletion.
- Responsive React dashboard, detector selection, evidence explorer and JSON/HTML reports.
- Docker and optional CPU ML configuration for repeatable local deployment.
- Consent-gated OpenAI/Resemble adapters with contract tests; paid live calls remain
  externally unverified. Google/ElevenLabs are manual/unavailable integrations.

The stack is Python, FastAPI, Pydantic, SQLAlchemy, SQLite, Pillow, FFmpeg,
c2pa-python, React, TypeScript, Vite and Docker. Optional ML uses PyTorch,
Transformers and safetensors. Testing uses Pytest, Ruff, Mypy, ESLint and Playwright.

## Developer contribution

The owner defined requirements, directed architecture, reviewed outputs and
managed the project through AI-assisted software engineering using Codex. The
work includes choosing the local-first scope, setting evidence/privacy boundaries,
reviewing integration decisions and directing implementation, testing and release
preparation. It does not imply that the owner manually authored every line.

## What the project demonstrates

The project demonstrates Python API development, full-stack application delivery,
pretrained-model integration, media/data processing, workflow automation, Docker
deployment and reproducible testing. Its engineering evidence is separate from
detector performance: independent empirical accuracy has not been established.

There is no public multi-user service, authentication, forensic certification,
lip-sync model or temporal deepfake model. Missing watermarks or credentials do
not prove authenticity. Read the [final audit](../docs/FINAL_AUDIT.md) and
[evidence model](../docs/EVIDENCE_MODEL.md) before describing results.
