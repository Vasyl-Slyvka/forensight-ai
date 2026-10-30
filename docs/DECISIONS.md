# Architectural decisions

1. **Local-first single-user deployment.** No proprietary key or provider request is needed by default. Public deployment requires a different security boundary.
2. **FastAPI/Pydantic and SQLite/SQLAlchemy.** Typed evidence and durable relational state avoid unnecessary distributed services.
3. **One persistent worker.** Atomic claims and an OS lease prevent duplicate execution; interrupted running jobs fail instead of replaying unknown paid operations. Queued work survives restarts.
4. **Preserved originals.** Provenance examines original bytes; derivatives have separate hashes and decoded/requested timestamp records. Sampling is not temporal inference.
5. **Evidence before verdict.** Applicability, execution, findings, trust, integrity and calibration remain separate. Rules never average incompatible scores into a percentage.
6. **Official provider contracts.** Implement only documented APIs. No invented Google/ElevenLabs endpoints, protected-interface scraping or reverse engineering.
7. **Visible transmission and costs.** Global enablement, explicit selection, per-job consent and a separate watermark gate precede cloud calls. Invocation ceilings are not monetary budgets.
8. **Explicit model provisioning.** Review license, pin a revision and verify hashes. Inference disables network access and remote code and uses a bounded CPU subprocess. No weights enter Git.
9. **Operator-managed trust.** Local C2PA disables remote/OCSP retrieval. Optional anchors define a local policy; signature integrity never makes a claim universally trustworthy.
10. **Independent licensing.** MIT covers original source. Dependencies, FFmpeg builds, weights and datasets retain their licenses.
11. **Contracts are not live account validation.** Test fixtures remain in tests, with no paid CI calls. Runtime smoke tests do not establish accuracy.
12. **Conservative cancellation.** Only queued work is cancellable; running work may already have externally visible/billable effects. Terminal deletion removes local assets, not a remote provider's copy.
