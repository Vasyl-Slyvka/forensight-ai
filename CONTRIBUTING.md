# Contributing

Read README.md and AGENTS.md. Keep adapters interchangeable and evidence semantics
explicit. Missing signals, failed execution, unsupported media, signature validity,
issuer trust and human authenticity must remain distinct.

Run Python lint/format/type checks, pytest, frontend typecheck/lint/build, and the
smoke script against a running backend. Add meaningful regressions for changed
behavior. Contract fixtures belong in tests; paid calls must never be required by CI.

Provider changes need current official references and a verification date in
docs/PROVIDER_CAPABILITIES.md. Distinguish test contracts from live account checks.
Models need cards, explicit licenses, immutable revisions, label maps and limitations.

Exclude keys, user media, datasets, weights, databases and caches. Screenshots must
show the actual application with legally shareable data. Run scripts/audit_repo.py
before publication. Describe final behavior, executed verification and limitations.

Original contributions use MIT; third-party code/models keep their own licenses.
