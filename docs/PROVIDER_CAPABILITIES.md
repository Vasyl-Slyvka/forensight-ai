# Provider capabilities

Last documentation verification: **2026-10-30**. External API contracts are tested
with explicitly identified fixtures; no live paid/account checks or provider
accuracy evaluation occurred. “Available” means configured prerequisites, not a
successful live account check. External transmission is disabled by default.

## OpenAI Content Provenance

Official [guide](https://developers.openai.com/api/docs/guides/content-provenance)
and [API reference](https://developers.openai.com/api/reference/resources/content_provenance_checks/methods/create).

- Implemented HTTPX adapter: authenticated multipart `POST /v1/content_provenance_checks`, original bytes only. The documented Python SDK minimum is 2.52.0; it is not required by this adapter.
- PNG/JPEG/WebP and supported MP3/Opus/AAC/FLAC/WAV audio. Maximum 50 MiB; decoded audio at most 60 seconds. Opus uses `audio/ogg`; video is unsupported.
- Requires `FORENSIGHT_OPENAI_API_KEY`, global enablement, explicit selection and per-analysis transmission consent. Account/access/rate restrictions apply. No unverified price is hardcoded.
- Each applicable C2PA/SynthID result is separate. C2PA validation state and issuer/model are retained; invalid credentials cannot establish supported attribution. Missing signals do not establish human origin.
- One creation POST, without automatic retry. HTTP and malformed-response failures remain errors, never negative findings. Rate-limited submission can be retried intentionally later.
- Privacy: original media leaves the machine. Retained responses are bounded and sanitized for URLs/secrets; review current provider data terms before enabling.
- Status: implemented, contract-tested; live account access and network/billing behavior unverified.

## Resemble Detect

Official [overview](https://docs.resemble.ai/detect),
[creation](https://docs.resemble.ai/api-reference/deepfake-detection/create-detection)
and [retrieval](https://docs.resemble.ai/api-reference/deepfake-detection/get-detection).

- Bearer-authenticated multipart `POST https://app.resemble.ai/api/v2/detect` uploads the original with a canonical filename. `GET /api/v2/detect/{uuid}` polls bounded processing/completed/failed states and checks `success`; HTTP 200 alone is insufficient.
- Supported image/audio/video MIME types; direct uploads capped at 150 MB. No public URL hosting or remote URL import is needed.
- Requires a suitable account/credits, `FORENSIGHT_RESEMBLE_API_KEY`, global enablement and explicit upload/possible billing consent. No monetary estimate is invented.
- Optional watermark analysis requires both `FORENSIGHT_ENABLE_RESEMBLE_WATERMARK=true` and per-analysis watermark consent. Extra billable analysis is off by default. Its independent asynchronous state is awaited; failures/timeouts preserve classifier evidence from an already received top-level `completed` payload. Preservation of metrics from a still-`processing` payload is not implemented because their finality is unverified.
- Native labels and scores remain uncalibrated. A broad fake-content label is not automatically equated with malicious manipulation. SynthID shares a dependency group across providers; other watermark identities remain separate.
- Zero-retention mode is requested, not locally enforceable or guaranteed. Optional intelligence/reverse search/tracing are disabled. Remote processing may continue after local failure or shutdown.
- Exactly one creation POST. Idempotent status reads have bounded transient backoff and respect numeric Retry-After headers within the overall timeout. Responses omit credential and URL fields.
- Status: implemented, contract-tested; live account access, charges and provider retention compliance unverified.

Resemble upload naming was rechecked on **2026-11-01** against the official
[direct-upload constraints](https://docs.resemble.ai/detect/create): Ogg Opus uses
the multipart filename `asset.ogg` and MIME `audio/ogg`, preserving original bytes.
OpenAI retains its separate `.opus` filename. A strict local contract test covers
both requests; no paid live rejection or acceptance was tested.

## Google SynthID

The [official overview](https://deepmind.google/models/synthid/) describes watermark
technology and supported verification experiences. The inspected documentation does
not establish a public arbitrary-media detector REST API. Direct automation is
therefore **unavailable/manual**; no endpoint is invented, protected UI scraped or
authentication bypassed. Integrated providers report their own attributed SynthID
findings. Coverage/access vary and an absent watermark never proves authenticity.

For manual verification, use the officially supported interface available to your
account. Preserve the displayed result, date, media hash and exact signal type in
a separate research note. This version does not import manual notes into reports.
Manual third-party uploads have that service's privacy/access conditions.

## ElevenLabs Audio Detector

The [official browser-tool documentation](https://elevenlabs.io/docs/eleven-creative/audio-tools/audio-detector)
does not establish a supported programmatic detector endpoint. Automated integration
is **unavailable/manual**. Sign in, open Audio Tools → Audio Detector, upload the
original and record the exact result with its SHA-256 in a separate note.

The interface may check ElevenLabs watermark evidence and then use the legacy
classifier. Preserve which method was reported; a combined positive must not
automatically be labeled a watermark. Account terms, supported generation models,
size/duration limits and access can change; this application neither uploads to nor
automates that UI. Manual results do not enter automated fusion.

## Local C2PA

Official [SDK introduction](https://opensource.contentauthenticity.org/docs/introduction/),
[Python SDK](https://github.com/contentauth/c2pa-python), and
[Context settings](https://github.com/contentauth/c2pa-python/blob/main/docs/context-settings.md).

The official c2pa-python 0.38 SDK reads original files in an isolated subprocess.
No cloud account or paid service is needed. Formats depend on SDK support; missing,
unsupported and reader errors remain distinct. Remote manifests and OCSP fetching
are disabled. Operator-supplied PEM anchors are optional and bounded to 1 MiB.

Real tests exercised unsigned PNG → missing credentials, signed PNG → valid but
untrusted, an explicit test trust anchor → trusted under that policy, and altered
signed pixels → invalid. A signed AI assertion is not factual proof or universal
issuer trust. This integrates SDK validation rather than independently certifying
its cryptographic implementation. Raw manifests may contain sensitive metadata.

## Optional local CPU classifier

Official [model card](https://huggingface.co/dima806/deepfake_vs_real_image_detection)
and [weight repository](https://huggingface.co/dima806/deepfake_vs_real_image_detection/tree/main).

`dima806/deepfake_vs_real_image_detection` is an Apache-2.0 pretrained ViT image
classifier with approximately 343 MB safetensors weights. The model card warns of
concept drift; original author metrics are not reproduced as ForenSight results.
New generators and inputs outside its training distribution require caution.

The CPU adapter checks a provisioning manifest and file hashes, rejects remote code
and pickle weights, checks the Fake/Real label map and emits an uncalibrated Fake
softmax score. It addresses AI-origin classification, not proof of malicious editing.
Inference uses offline mode and a bounded subprocess; images only, no temporal video
or audio classifier. Missing optional dependencies/weights remain unavailable.

Runtime verified on an original procedural fixture, **without an accuracy claim**:

- Revision: `29e4cf9efc543845610045f6ba7e88e5cf9d9301`.
- Weight SHA-256: `b38e7d3de2be44b224cb4cffe881a0c4b75f7283c5d4a2017fbadd58bd41fdef`, matched against official Hub LFS metadata.
- Current tested runtime: CPU PyTorch 2.15.0+cpu, Transformers 5.22.1 and safetensors 0.8.0 on Python 3.13/Windows and the optional Linux image. The earlier 4.57.6 environment was upgraded after dependency advisories; see [final audit](FINAL_AUDIT.md) and retained [validation history](VALIDATION.md).

Explicit provisioning, after installing `backend[ml]`:

```sh
python scripts/provision_model.py --revision 29e4cf9efc543845610045f6ba7e88e5cf9d9301
```

Configure the printed model path/revision and restart. Provisioning resolves an
immutable revision, checks upstream license/hash metadata and writes the local
manifest; inference never downloads anything. No checkpoint is committed to Git.
