# Actual demonstration exports

- [Browser walkthrough](forensight-walkthrough.webm): 63.16 seconds, 1280×960 WebM,
  genuine unedited browser content with actual processing time; no voiceover.
- [JSON report](forensight-demo-report.json) and [printable HTML](forensight-demo-report.html):
  actual exported evidence from the recorded procedural-image analysis.

The demonstration used the original file produced by `scripts/create_samples.py`.
Its SHA-256 and actual provider versions are in
[capture metadata](../screenshots/CAPTURE.json). These assets contain no private
user uploads, credentials or operating-system file dialogs.

The model's displayed label and score are its real outputs for this procedural
input. They are not ground-truth labels, measured accuracy or authenticity proof.
The optional model remains independently uncalibrated and subject to concept drift.

See [the repeatable script](../DEMO_SCRIPT.md) before recording a different input.
