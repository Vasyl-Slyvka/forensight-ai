# Roadmap

## Implemented foundation

Content-based ingestion/decoding/hashing, diagnostics, actual C2PA validation with
optional anchors, a genuine optional CPU image classifier, persistent jobs/recovery,
bounded preprocessing, normalized evidence, dependency-aware rules, reports/history/
deletion, the dashboard, consented provider adapters, and offline evaluation.
PROVIDER_CAPABILITIES.md and VALIDATION.md define exact verified scope.

## Next by technical value

1. Independently labeled, held-out evaluation with compatible targets, coverage, source/generator stratification and reproducible versions.
2. Authorized live provider checks covering access, rate limits, schema, costs and privacy; keep CI independent of paid calls.
3. Additional maintained, licensed audio/image models with immutable weights and documented preprocessing/label maps.
4. Source-cluster bootstrap, F1/AUC intervals, calibration, paired comparisons and reproducible prediction runners.
5. Genuine temporal/cross-modal methods after licensing and evaluation; preserve segment/frame scope and never infer lip-sync from metadata.
6. Native-code OS sandboxing, authenticated per-user isolation, reviewed production origin/CSRF controls, monetary budgets and secret management.
7. Broader accessibility/browser regressions, human evidence annotations, signed exports and tested trust-store update policy.
8. Extend executed container validation and Python CycloneDX inventory to OS/native/npm inventories, image vulnerability scanning and reproducible multi-platform builds.

## Not implemented by implication

Universal authenticity proof, certification, overall percentages, undocumented
watermark endpoints, protected UI automation, unmeasured accuracy claims, arbitrary
URL import, training pipelines, distributed workers, multi-user authentication and
guaranteed secure erasure are not features of this version.
