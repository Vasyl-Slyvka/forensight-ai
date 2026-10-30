# Evidence model

The generated OpenAPI schema is authoritative. Analyses contain durable job state,
options, timestamps, the user-facing filename, validated media, a safe error if
needed, and an eventual report. Media includes content-derived MIME type, modality,
byte count, original SHA-256 and technical metadata. Reports are schema-versioned.

| Field | Meaning |
| --- | --- |
| `evidence_id` | Unique local record identity |
| `provider_id`, `detector_id` | Integration and specific method |
| `detector_version` | SDK, implementation or pinned model version |
| `modality` | Image, audio or video scope of this finding |
| `signal_type` | Provenance, content or diagnostic; cross_modal is reserved, not currently emitted |
| `status` | Execution: completed, unavailable, unsupported, error or cancelled |
| `finding` | Detected, not_detected, unavailable, unsupported, inconclusive or error |
| `summary` | Qualified human-readable finding |
| `raw_score`, `score_semantics` | Optional output and its exact interpretation; no automatic probability assumption |
| `calibration_status` | Independent calibration status; defaults to uncalibrated |
| `timestamp_range` | Optional ordered, nonnegative finite media-time interval |
| `source_asset_hash` | SHA-256 of original uploaded bytes |
| `derived_asset_hash` | SHA-256 of an analyzed derivative, if applicable |
| `preprocessing_history` | Transformations before this method |
| `issuer`, `model_identifier` | Explicit attribution where available |
| `evidence_group` | Signal/dependency key for deduplication |
| `error` | Safe failure text without credentials or internal paths |
| `execution_time_ms` | Measured elapsed detector time |
| `raw_response_reference` | Nullable reference to retained raw details, including inline JSON; never a local file path |
| `details` | Validation data, diagnostics, target and sanitized provider fields |

## Execution is distinct from interpretation

A completed check may find no supported signal or remain inconclusive. HTTP 200
does not establish provider-job success. Unavailable prerequisites, unsupported
inputs and execution errors are not negative findings. Schema validation rejects
nonfinite raw scores, malformed hashes/timestamps, and unsuccessful execution
misrepresented as `not_detected`.

## Credentials, trust and generation claims

C2PA presence is not AI generation. Local evidence records SDK validation state,
declared actions, issuer when supplied, cryptographic validity, signer trust and
operator trust policy separately. No manifest means no embedded credential found;
unsupported formats and reader errors remain separate. Remote manifests and OCSP
are disabled. A valid/untrusted signed declaration is not universally trusted.
Even trusted signatures do not prove that every assertion is factually true.

The local adapter recognizes the explicit trained-algorithmic digital source types
in C2PA action assertions, preserving the raw actions rather than inferring AI use
from an arbitrary issuer name. Invalid manifests do not support reliable AI origin.
Cloud validation/attribution is tagged as a provider claim and remains identifiable.

Classifiers retain their actual target: AI origin, manipulation, or a provider's
broader unspecified fake-content category. Scores are uncalibrated unless an
independent methodology establishes otherwise. Diagnostics never become classifiers.

## Original versus derivative

The source hash always identifies the upload. Derived frames have their own hash,
requested seek time, decoded presentation timestamp and timestamp basis. A negative
check on transformed media cannot erase an original-file signal. Sampling is not
full temporal detection. Current provenance checks transmit/read the original only.

Every report states: "Automated analysis provides supporting evidence, not definitive proof of authenticity or manipulation."
