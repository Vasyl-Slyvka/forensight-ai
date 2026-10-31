# Technical highlights

These points describe implemented engineering choices. Current executed checks
and remaining release limitations are recorded in the [final audit](../docs/FINAL_AUDIT.md).

| Area | Implemented decision | What a reviewer can inspect |
| --- | --- | --- |
| API design | FastAPI/Pydantic schemas separate upload options, jobs, media, evidence and reports. | [Backend](../backend/app/main.py), OpenAPI and API tests |
| Durable work | SQLite is the actual queue; atomic claiming and an OS-held lease enforce one worker. Interrupted running jobs fail explicitly without paid replay. | [Persistence](../backend/app/core/database.py), [worker](../backend/app/services/worker.py) |
| Media processing | Content identification, bounded decoding, hashes and recorded derivative operations preserve original/derived distinctions. | [Media service](../backend/app/services/media.py) |
| Provenance | The local native C2PA SDK reports missing/invalid/valid/trusted states separately. AI declarations are not inferred from credential presence. | [Local adapters](../backend/app/adapters/local.py), [evidence model](../docs/EVIDENCE_MODEL.md) |
| Model integration | Optional CPU inference verifies model identity, revision and checksums, disables remote code/downloads and loads local safetensors. | [ML adapter](../backend/app/adapters/local_ml.py), [model provisioning](../scripts/provision_model.py) |
| Evidence interpretation | Deterministic rules group dependent observations, preserve disagreement and never average unrelated scores into an authenticity percentage. | [Fusion rules](../backend/app/fusion/engine.py), [methodology](../docs/FUSION_METHODOLOGY.md) |
| Failure boundaries | Unsupported modalities, unavailable prerequisites and execution errors remain visible; one detector failure does not become a negative result. | Adapter contracts and regression tests |
| Full-stack workflow | React/TypeScript supports available-method selection, real job progress, evidence exploration, export, history and deletion. | [Frontend](../frontend/src/App.tsx), browser tests |
| Reproducibility | Docker/Compose support localhost deployment and an optional CPU target with a read-only model mount. | [Docker setup](../docker-compose.yml), [ML overlay](../docker-compose.ml.yml) |
| Verification | Native/media tests, contract fixtures, actual inference checks, browser tests and repository hygiene checks cover distinct layers. | [Tests](../backend/tests), [browser suite](../frontend/e2e), [audit script](../scripts/audit_repo.py) |

External processing is disabled by default and requires explicit server configuration
and per-analysis consent. Invocation limits are not currency budgets. Provider
contract tests do not establish live account access or billing behavior.

The product is intentionally local-first and single-user. It does not include public
authentication, a hardened OS sandbox, temporal/lip-sync models or independently
established detector accuracy. A valid signature is not proof of factual truth;
an absent watermark is not proof of human origin. These boundaries are part of
the implementation's evidence model, not omitted caveats.

The owner defined requirements, directed architecture, reviewed outputs and
managed the project using Codex-assisted development. Technical discussion should
reflect those contributions accurately.
