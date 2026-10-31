# Reproducible evaluation

The offline evaluator consumes local JSONL ground truth and actual predictions.
It performs no training, model downloads, provider requests or dataset uploads.
Procedural samples and contract fixtures test plumbing, not detector accuracy.

## Dataset manifest

One object per line:

```json
{"sample_id":"camera-001","path":"media/camera-001.png","label":false,"target":"ai_origin","modality":"image","manipulation_type":"none","split":"test"}
```

Required: unique nonempty `sample_id`, local `path` relative to the manifest (or
absolute), boolean `label`, target `ai_origin` or `manipulation`, modality, string
`manipulation_type`, and split `train`, `validation` or `test`. Optional `sha256`
is checked against file bytes. Exact content repeated across splits is rejected.
Related clips, derivative frames, subjects and generator families also need proper
split isolation; byte deduplication alone cannot prevent semantic/source leakage.

Labels must have documented creation/edit histories and authorized sources. AI
generation is not malicious manipulation. A watermark and arbitrary C2PA presence
are not interchangeable ground truth. Respect consent and dataset licensing.
No copyrighted/restricted dataset is automatically downloaded.

## Predictions

```json
{"sample_id":"camera-001","detector_id":"my-detector@revision","target":"ai_origin","prediction":false,"score":0.13,"score_semantics":"higher_is_positive","runtime_ms":120.5}
```

Every evaluated sample needs exactly one prediction per selected detector. Boolean
decisions or explicit `null` abstention are accepted. Missing predictions are
rejected, not treated as negative. Optional score/runtime must be finite; runtime
is nonnegative. Only declare `higher_is_positive` when it matches the actual output.
Prediction and label targets must agree. A score is not assumed calibrated.

Choose thresholds on training/validation data, freeze them before the test set,
and record model revision, preprocessing, versions, seeds, hardware and operating
mode alongside predictions. Do not tune against the held-out report.

## Individual and configuration comparisons

```sh
python scripts/evaluate.py --manifest research/manifest.jsonl --predictions research/predictions.jsonl --target ai_origin --detector my-detector@revision --output research/detector-metrics.json

python scripts/evaluate.py --manifest research/manifest.jsonl --predictions research/content-predictions.jsonl --target ai_origin --detector content-only --output research/content-metrics.json

python scripts/evaluate.py --manifest research/manifest.jsonl --predictions research/fusion-predictions.jsonl --target ai_origin --detector provenance-fusion --output research/fusion-metrics.json
```

These commands consume genuine predictions; they do not manufacture decisions or
turn uncertain reports into ground truth. Record an explicit positive/negative/
abstention mapping for fusion categories. Incomplete evidence should generally
abstain. Missing credentials are not negative authenticity proof. Evaluate editing
or manipulation separately with `--target manipulation` and compatible labels.
Automatic prediction runners are a future extension.

## Metrics and uncertainty

Reports include input hashes, target/split, per-detector confusion matrices,
precision, recall, F1, false-positive rate, coverage/abstentions, observed runtime,
and stratification by modality/manipulation type. Classification metrics exclude
abstentions, so compare coverage. Undefined denominators become JSON null.

ROC-AUC requires both covered classes and compatible scores on every covered sample.
Tied ranks are averaged. AUC is ranking, not calibration; no fabricated fused score
is supplied. Wilson 95% intervals cover precision, recall, false-positive rate and
coverage. They assume independent examples; related frames/subjects violate that
assumption. F1/AUC intervals, clustered bootstrap and calibration curves are future
work. Small biased strata cannot establish generalization.

Tests exercise arithmetic, ties, abstention, target mismatch, missing predictions,
invalid scores and exact cross-split leakage. None establish model accuracy.

## Stable-release candidate assessment

Finalization reviewed [CIFAKE's author repository](https://github.com/jordan-bird/CIFAKE-Real-and-AI-Generated-Synthetic-Images)
and its published test folders as a possible small pilot. The author identifies
REAL as CIFAR-10 images and FAKE as Stable Diffusion 1.4 output, with separate
dataset train/test folders. No images were downloaded for an accuracy study.

Two requirements could not be established sufficiently for an independent result:

- The author's MIT-license reference for underlying CIFAR-10 images links to a
  [third-party software license](https://github.com/wichtounet/cifar-10/blob/master/LICENSE).
  The [original CIFAR source](https://www.cs.toronto.edu/~kriz/cifar.html) describes
  Tiny Images provenance, but the reviewed page did not establish that particular
  image-license grant. This is a rights-provenance gap, not a conclusion that use
  is prohibited.
- The [supported model card](https://huggingface.co/dima806/deepfake_vs_real_image_detection)
  describes an older face-oriented task and concept drift without a complete
  training-image inventory. A CIFAKE test split does not establish independence
  from the detector's training/pretraining. Its 32×32 generic objects and one
  older generator also differ substantially from the model's intended domain.

No pilot accuracy is reported. Independent detector performance remains
unestablished; this does not block the scoped local-workbench release.

## Running a defensible evaluation later

1. Obtain a documented image-use license and creation/source labels for each class.
2. Define `ai_origin` or `manipulation` before selecting data; do not mix targets.
3. Record source/generator/subject groups and exclude model-training overlap where
   the necessary inventory is available. Record unresolved overlap instead of
   claiming that hashes alone establish independence.
4. Write the manifest above, including byte hashes and split assignments. Keep
   private/restricted media outside Git. Freeze sampling/threshold decisions on
   training/validation data before viewing held-out results.
5. Run the actual local classifier/API on each authorized original, then record its
   real finding, Fake-class score, model revision and runtime in predictions JSONL.
   Map unavailable/error/unsupported checks to explicit abstentions; never invent
   missing predictions. Do not evaluate the categorical fusion as a calibrated score.
6. Run the documented evaluator. Report sample counts, class/source composition,
   coverage, precision/recall/F1/FPR, eligible AUC and uncertainty, alongside the
   exact model/software/data versions. Small source-biased pilots do not establish
   general deployment performance.

The unit suite validates evaluation arithmetic using clearly labeled test fixtures.
The portfolio's procedural demonstration is excluded from performance claims.
