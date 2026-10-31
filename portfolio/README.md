# ForenSight demo assets

These assets show the actual ForenSight application running locally with original
procedural demonstration media. They cover upload, analysis, evidence inspection,
report export and responsive navigation.

## Guides and walkthrough

| Material | Contents |
| --- | --- |
| [Project overview](PROJECT_OVERVIEW.md) | Purpose, implementation, contribution and scope |
| [Technical highlights](TECHNICAL_HIGHLIGHTS.md) | Architecture and engineering decisions with source references |
| [Demonstration script](DEMO_SCRIPT.md) | Repeatable 45–90-second browser walkthrough |
| [Video walkthrough](demo/forensight-walkthrough.webm) | Genuine, unedited, silent 63.16-second browser recording |
| [Sample JSON report](demo/forensight-demo-report.json) / [HTML report](demo/forensight-demo-report.html) | Actual exports from the recorded demonstration |
| [Report and video notes](demo/README.md) | Sample provenance and recording details |

## Screenshots

The following captures show real application states in workflow order:

| Screenshot | View |
| --- | --- |
| [01-dashboard.png](screenshots/01-dashboard.png) | Dashboard and available analysis methods |
| [02-upload.png](screenshots/02-upload.png) | Media upload and detector selection |
| [03-results.png](screenshots/03-results.png) | Completed analysis summary and uncertainty |
| [04-evidence.png](screenshots/04-evidence.png) | Method status, versions, fingerprints and score semantics |
| [05-report.png](screenshots/05-report.png) | Printable HTML report |
| [06-mobile.png](screenshots/06-mobile.png) | Responsive mobile layout |

## Provenance and interpretation

The screenshots, recording and reports use the same original procedural PNG.
[Capture metadata](screenshots/CAPTURE.json) records its SHA-256, analysis ID,
method versions and viewports. [Video metadata](demo/VIDEO.json) records the
recording's duration, dimensions and SHA-256. The [capture helper](capture.mjs)
documents the browser workflow used to produce the assets.

No mocked responses or edited findings were used. These assets demonstrate
software execution; they do not establish detector accuracy. Classifier outputs
remain uncalibrated, and absent credentials do not prove human authorship.

See the [v0.1.0 final audit](../docs/FINAL_AUDIT.md) for the historical release
validation record and [GitHub releases](https://github.com/Vasyl-Slyvka/forensight-ai/releases)
for published artifacts. Original project source is MIT-licensed; dependencies
and optional weights retain their own licenses. See [third-party notices](../docs/THIRD_PARTY_NOTICES.md).
