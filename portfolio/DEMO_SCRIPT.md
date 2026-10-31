# ForenSight browser demonstration

Target length: **45–90 seconds**. Record the real running application and retain
actual waiting time. If processing takes longer, use a longer honest recording or
show an already completed real analysis; do not simulate progress or findings.

The package already includes a genuine, silent **63.16-second** browser walkthrough
at [demo/forensight-walkthrough.webm](demo/forensight-walkthrough.webm), plus actual
JSON/HTML exports. It records application content and actual waiting time, without
OS dialogs, narration, edited results or simulated progress.

To reproduce captures after installing the frontend development dependencies and
Chromium, start the local app in an **empty demonstration workspace**, generate the
safe sample, then run from the repository root:

```sh
node portfolio/capture.mjs --video
```

Omit `--video` for screenshots/exports only. The helper refuses to capture existing
user history, selects only local methods, and removes only its own terminal demo
job. Read [capture metadata](screenshots/CAPTURE.json) for the actual sample hash,
method versions and original capture time. The upload screenshot captures the full
form; the browser locale is English for portfolio presentation.

## Prepare before recording

1. Follow the [README setup](../README.md). Keep the app on localhost and external
   providers disabled. If the reviewed model is already provisioned, start the
   CPU variant with `docker compose -f docker-compose.yml -f docker-compose.ml.yml up -d --wait`.
   Finish any build or download before recording.
2. Run `python scripts/create_samples.py` in the documented Python environment.
   Use the original `examples/generated/sample.png` fixture. It is a workflow
   demonstration, not independently labeled accuracy data.
3. Open `http://127.0.0.1:5173`, check provider availability, and choose a clean
   browser viewport. Capture browser content only; exclude private tabs, file-dialog
   paths, credentials, unrelated history and desktop notifications.
4. Select only methods actually available in that environment. If optional ML is
   unavailable, demonstrate diagnostics and C2PA and state that limitation.

## Recording sequence

| Time | Action | Suggested narration |
| --- | --- | --- |
| 0–8 s | Show dashboard and live method availability. | “ForenSight is a local media analysis workbench that keeps provenance and classifier evidence separate.” |
| 8–20 s | Open **New analysis**, choose the prepared PNG and keep **Local** mode. Select available diagnostics, Content Credentials and optional image classifier. | “I choose the actual checks to run. This demonstration uses original procedural media and does not measure accuracy.” |
| 20–36 s | Click **Analyze media** and show real processing. | “The file is validated and fingerprinted. Processing progress is not an authenticity score.” |
| 36–52 s | Show the completed evidence summary and uncertainty text. | “The result preserves each method's scope. Missing credentials do not establish human origin, and a classifier indicator is not proof.” |
| 52–66 s | Open **Evidence explorer** and expand one actual method. | “The report includes execution status, method version, source hash and raw score semantics. Classifier scores remain uncalibrated.” |
| 66–78 s | Download **JSON report** and open **Printable report**. | “The same evidence can be exported as structured JSON or a printable HTML report.” |
| 78–88 s | Return to **Analysis history** and reopen the real entry. | “Analysis records persist locally. Stored media and terminal analyses can be deleted from the workbench.” |

Adapt pacing to actual execution. Narrate the displayed result rather than
promising a positive detection or a particular score. Do not call a procedural
fixture “authentic” or “AI-generated ground truth.”

Close with: **“Automated analysis provides supporting evidence, not definitive
proof of authenticity or manipulation.”**

## After recording

Inspect the complete recording for legibility and sensitive information. Keep
source files and public exports free of private media. Remove only the demo
analysis you created if it is no longer needed. When video recording is unavailable,
use the genuine screenshot sequence with the same captions instead.
