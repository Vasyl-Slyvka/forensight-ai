# ForenSight portfolio package

ForenSight demonstrates a local-first media analysis application: Python/FastAPI,
React/TypeScript, durable SQLite jobs, provenance inspection, optional CPU model
inference, and traceable evidence reports.

Use this package to prepare an Upwork portfolio entry or a technical project
presentation. It does not publish anything to Upwork or create a Project Catalog
offering.

| Material | Purpose |
| --- | --- |
| [Project overview](PROJECT_OVERVIEW.md) | Problem, implementation, contribution and scope |
| [Upwork portfolio copy](UPWORK_PORTFOLIO.md) | Titles, ready-to-copy description, skills and captions |
| [Technical highlights](TECHNICAL_HIGHLIGHTS.md) | Engineering decisions for a technical reviewer |
| [Demonstration script](DEMO_SCRIPT.md) | Repeatable 45–90-second browser walkthrough |
| `screenshots/` | Genuine captures from the running application |
| [63-second walkthrough](demo/forensight-walkthrough.webm) | Unedited, silent recording of the actual browser workflow |
| [Example JSON report](demo/forensight-demo-report.json) / [HTML report](demo/forensight-demo-report.html) | Actual exports from the same safe demonstration run |

Recommended image order: dashboard, upload, completed results, evidence explorer,
printable report, mobile layout. The proposed filenames and captions are listed
in [UPWORK_PORTFOLIO.md](UPWORK_PORTFOLIO.md). Use only inspected captures produced
by the application; do not reconstruct findings or replace them with mockups.

The demo uses original procedural media. Its predictions establish that the
pipeline executes, not that a detector is accurate. No private uploads, credentials
or personal contact details belong in public assets. A video is optional; the
recording script and screenshots are sufficient when recording is unavailable.

Read the [final audit](../docs/FINAL_AUDIT.md) for current executed checks, release
gates and remaining limitations. Check [GitHub releases](https://github.com/Vasyl-Slyvka/forensight-ai/releases)
for actual publication status. A prepared document is not evidence that a release
has been published or a remote CI workflow has executed.

Original project source is MIT-licensed. Dependencies and optional weights retain
their own licenses; see [third-party notices](../docs/THIRD_PARTY_NOTICES.md).
