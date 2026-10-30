"""Isolated native SDK reader. Never follows remote references or fetches OCSP."""

import json
import sys
from pathlib import Path
from typing import Any


def main() -> None:
    try:
        import c2pa
    except ImportError:
        print(json.dumps({"state": "unavailable", "error": "Install the c2pa extra"}))
        return
    try:
        settings: dict[str, Any] = {
            "verify": {
                "remote_manifest_fetch": False,
                "ocsp_fetch": False,
                "verify_after_reading": True,
                "verify_trust": True,
            },
        }
        anchored = len(sys.argv) > 3 and bool(sys.argv[3])
        if anchored:
            anchors = Path(sys.argv[3])
            if anchors.stat().st_size > 1024 * 1024:
                raise ValueError("Trust anchor file exceeds limit")
            settings["trust"] = {"trust_anchors": anchors.read_text(encoding="utf-8")}
        with c2pa.Context.from_dict(settings) as context:
            with open(sys.argv[1], "rb") as stream:
                with c2pa.Reader(sys.argv[2], stream, context=context) as reader:
                    raw = json.loads(reader.json())
                    print(
                        json.dumps(
                            {"state": "read", "store": raw, "trust_anchors_configured": anchored}
                        )
                    )
    except Exception as exc:
        # Map only the SDK's documented no-manifest error; other failures stay errors.
        name = type(exc).__name__
        message = str(exc)
        if (
            "ManifestNotFound" in name
            or "ManifestNotFound" in message
            or "JumbfNotFound" in message
        ):
            print(json.dumps({"state": "missing"}))
        elif "UnsupportedType" in name or "UnsupportedType" in message:
            print(json.dumps({"state": "unsupported"}))
        else:
            print(
                json.dumps(
                    {
                        "state": "error",
                        "error": "C2PA SDK could not validate this asset",
                        "error_type": name,
                    }
                )
            )


if __name__ == "__main__":
    main()
