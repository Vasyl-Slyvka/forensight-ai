# Fusion methodology

Fusion is deterministic engineering policy over typed evidence and dependency
groups. It does not average unrelated scores, compute an overall authenticity
percentage or infer human authorship from missing checks.

## Output dimensions

- `ai_origin_evidence`: supported provenance or scoped synthetic-origin classifier indicators.
- `manipulation_evidence`: explicitly scoped manipulation indicators, separately reported.
- `provenance_integrity`: the missing/invalid/valid/trusted state actually inspected.
- `cross_modal_consistency`: not assessed; no implemented multimodal consistency model.
- `overall_assessment`: coexisting categorical findings rather than an exclusive real/fake answer.
- `uncertainty`, `limitations`, `groups`: scope, dependence and applicability explanations.

## Rules

Unavailable models, execution errors and unsupported modalities cannot vote as
negative detections. With no applicable successful check, the result is insufficient
evidence. Only applicable negative checks justify the narrower category “No supported
signal detected”; this never proves authenticity. Diagnostics do not vote.

A detected watermark contributes one provenance signal. Providers observing the
same SynthID signal on the same asset scope corroborate it without becoming two
independent content classifiers. Individual records and disagreements remain visible.
The group signal count is descriptive and is never used as a confidence percentage.

Valid C2PA credentials require relevant AI assertions before contributing AI-origin
evidence. Signer trust is a separate dimension. A cloud attribution claim stays
provider-supplied even when it reports validated credentials. A generic local manifest
and an OpenAI-specific AI attribution check answer different questions, so their
presence/absence does not automatically conflict.

C2PA validation comparisons require matching original/derived hashes and modality;
known distinct issuers or manifests remain separate. Opposing validation states for
the same manifest and identifiable default SDK policy produce “Conflicting evidence”.
If manifest identity or policy cannot be matched, “C2PA verifier disagreement”
discloses the unresolved scope without claiming a proven same-claim contradiction.
An operator-anchor description alone does not identify a trust policy. Valid and
trusted states do not conflict with each other, and absent OpenAI attribution does
not contradict another issuer's credentials. Every verifier record remains intact.

The classifier's documented target controls the resulting category. AI-origin and
manipulation positives can coexist. A broader Resemble fake-content result is labeled
“Content-based indicators detected” rather than automatically called malicious
manipulation. Raw scores remain labeled and uncalibrated.

Positive/negative findings within the same watermark group remain conflicts.
Classifier disagreement is compared within the same original/derived asset,
modality and target. Opposing results for different questions do not become false
contradictions. A supported origin signal and a negative AI-origin classifier on
the same scope retain their disagreement without a majority vote.

## Validation and limitations

Tests cover missing evidence, failure, trust/integrity, duplicate watermark evidence,
conflicting findings and orthogonal targets. These verify rule behavior, not detector
accuracy. Better statistical fusion requires compatible labeled data, controlled
dependence, independent calibration and measured generalization. Until then,
uncertainty and sparse coverage remain explicit.
