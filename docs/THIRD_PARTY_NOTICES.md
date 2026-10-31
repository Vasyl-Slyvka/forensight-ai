# Third-party software and model licenses

The repository's MIT license applies to original ForenSight source. It does not
relicense dependencies, externally downloaded model weights, or sample datasets.
No model checkpoint or FFmpeg executable is committed to this repository.

Direct Python dependencies include FastAPI (MIT), Uvicorn (BSD-3-Clause),
SQLAlchemy (MIT), Pydantic and pydantic-settings (MIT), python-multipart
(Apache-2.0), HTTPX (BSD-3-Clause), Pillow (HPND), NumPy (BSD-3-Clause),
and imageio-ffmpeg (BSD-2-Clause for its Python wrapper). Consult the installed
distribution metadata and upstream notices for the precise version's terms.
C2PA Python and its native SDK retain their upstream Apache-2.0/MIT notices;
cryptographic and transitive dependencies retain their respective licenses.

The web application uses React (MIT), Vite (MIT), TypeScript (Apache-2.0),
and Lucide icons (ISC). Their notices must be retained in redistributed builds.
Development-only accessibility checks use axe-core/@axe-core/playwright (MPL-2.0)
with Playwright (Apache-2.0). These test libraries are not imported into the shipped
browser application bundle.

## FFmpeg is a separately licensed executable

FFmpeg's license depends on build options. The Windows executable supplied by
the tested imageio-ffmpeg 0.7.0 installation identifies itself as FFmpeg 7.1
`essentials_build-www.gyan.dev`, compiled with `--enable-gpl --enable-version3`.
Its executed `-L` command reports GPL-3.0-or-later. Other platform builds,
including OS packages installed in Docker, may have different configurations.

ForenSight invokes FFmpeg as a separate subprocess. Installing the Python wrapper
does not make its bundled executable BSD-licensed. If distributing a container,
installer, or bundle containing FFmpeg, review that specific build's notices,
license, and corresponding-source obligations. Do not describe the whole bundle
as MIT-only. Inspect your installation with `ffmpeg -L` and `ffmpeg -version`.

References: [FFmpeg legal information](https://ffmpeg.org/legal.html),
[imageio-ffmpeg source and distribution notes](https://github.com/imageio/imageio-ffmpeg).

## Optional models

Optional local weights are separately obtained by the operator. Review the model
card, license, pinned revision, dataset restrictions, and intended use before
downloading or redistributing them. Model authors' reported benchmark results are
not ForenSight validation results. Generated test media used by this project only
exercise engineering behavior and do not establish model accuracy.

External providers are not bundled code or weights. Their terms, access limits,
privacy conditions, and billing apply separately to opted-in requests.
