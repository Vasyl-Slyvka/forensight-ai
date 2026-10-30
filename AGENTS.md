# ForenSight contributor guidance

Keep ingestion, adapters, fusion, persistence and reporting separate. The backend is
Python/FastAPI in `backend/app`; the UI is React/TypeScript in `frontend`.
Use one backend process and one durable SQLite worker. Never substitute an in-memory
queue or silently retry an uncertain billable submission.

## Development and checks

From the repository root, create a virtual environment and install
`python -m pip install -e "./backend[dev,c2pa]"`.
Run `python -m pytest backend/tests`,
`python -m ruff check --config backend/pyproject.toml backend scripts`,
`python -m ruff format --check --config backend/pyproject.toml backend scripts`, and
`python -m mypy --config-file backend/pyproject.toml backend/app`.
For frontend commands, use the package manager/version declared in its package.json:
install with the frozen lockfile, then run typecheck, lint and build.
Run format:check for frontend source and test:e2e for workflow changes; Playwright
can start both servers and defaults to local, unpaid checks. Optional model runtime
tests require explicitly provisioned weights and the documented opt-in variables.
Run the local API smoke test after backend changes affecting ingestion or reports.

## Evidence and security boundaries

Never invent a detector, score, API endpoint or successful validation result.
Keep execution status separate from finding. Missing, unavailable, unsupported and
negative evidence must remain distinguishable. C2PA signature validation and signer
trust are different properties. Diagnostics are not deepfake classifiers.
Deduplicate dependent provenance signals. Never average uncalibrated scores or infer
human origin from an absent watermark. Preserve uncertainty and disagreements.

External analysis stays disabled unless server configuration and per-job consent
both allow it. Watermark surcharges require separate consent and server enablement.
Do not log keys, file contents, private filenames, or provider response URLs.
Do not add URL fetching. Use content validation, bounded native subprocesses, random
storage names, and the configured retention policy. Keep original provenance checks
separate from transformed media. Never commit uploads, model weights or databases.

## Definition of done

Run checks appropriate to the change, fix failures, and update documentation to match
the implementation. Provider tests use clearly labeled fixtures and no paid calls.
Report any unexecuted check or unavailable dependency explicitly. New models require
an official model card, compatible license, pinned revision and honest limitations.
New provider behavior requires official documentation and a contract test.
