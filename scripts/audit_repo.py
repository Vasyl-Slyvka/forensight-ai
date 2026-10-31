"""Check tracked-file hygiene without displaying potential secret values.

This is a narrow release check, not a comprehensive secret scanner or security audit.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "private-key header": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "OpenAI-style key": re.compile(rb"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{32,}\b"),
    "GitHub-style token": re.compile(rb"\bgh[pousr]_[A-Za-z0-9]{30,}\b"),
    "AWS-style access key": re.compile(rb"\bAKIA[A-Z0-9]{16}\b"),
}


def main() -> int:
    raw = subprocess.check_output(
        ["git", "-c", f"safe.directory={ROOT.as_posix()}", "ls-files", "-z"], cwd=ROOT
    )
    issues: list[str] = []
    files = [name.decode("utf-8") for name in raw.split(b"\0") if name]
    for name in files:
        path = ROOT / name
        if not path.is_file():
            issues.append(f"Missing tracked file: {name}")
            continue
        if any(
            part in {"data", "uploads", "models", ".venv", "node_modules"}
            for part in Path(name).parts
        ):
            issues.append(f"Runtime directory tracked: {name}")
        if path.suffix in {
            ".db",
            ".sqlite",
            ".safetensors",
            ".pt",
            ".pth",
            ".ckpt",
            ".pem",
            ".key",
        }:
            issues.append(f"Sensitive or large runtime artifact tracked: {name}")
        if path.name.startswith(".env") and path.name != ".env.example":
            issues.append(f"Environment file tracked: {name}")
        if path.suffix.lower() in {
            ".png",
            ".jpg",
            ".jpeg",
            ".webp",
            ".wav",
            ".mp3",
            ".flac",
            ".aac",
            ".opus",
            ".mp4",
            ".mov",
            ".webm",
        } and not (
            name.startswith("docs/images/")
            or name.startswith("portfolio/screenshots/")
            and path.suffix.lower() == ".png"
            or name == "portfolio/demo/forensight-walkthrough.webm"
        ):
            issues.append(f"Media outside reviewed documentation/portfolio screenshots: {name}")
        if path.stat().st_size > 5 * 1024 * 1024:
            issues.append(f"Tracked file exceeds 5 MiB: {name}")
            continue
        payload = path.read_bytes()
        for label, pattern in PATTERNS.items():
            for match in pattern.finditer(payload):
                line = payload.count(b"\n", 0, match.start()) + 1
                issues.append(f"Potential {label}: {name}:{line} (value withheld)")
    for issue in issues:
        print(issue)
    print(f"Inspected {len(files)} tracked files; {len(issues)} hygiene issue(s).")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())
