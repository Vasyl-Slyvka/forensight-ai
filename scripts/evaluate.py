"""Offline binary evaluation; labels and scores must have compatible meanings."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]
    if not all(isinstance(row, dict) for row in rows):
        raise ValueError("JSONL records must be objects")
    return rows


def ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def wilson(successes: int, n: int) -> list[float] | None:
    if not n:
        return None
    z = 1.959963984540054
    p = successes / n
    scale = 1 + z * z / n
    center = (p + z * z / (2 * n)) / scale
    radius = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / scale
    return [max(0.0, center - radius), min(1.0, center + radius)]


def auc(labels: list[bool], scores: list[float]) -> float | None:
    positives = sum(labels)
    negatives = len(labels) - positives
    if not positives or not negatives:
        return None
    ordered = sorted(zip(scores, labels, strict=True))
    ranks = 0.0
    start = 0
    while start < len(ordered):
        end = start + 1
        while end < len(ordered) and ordered[end][0] == ordered[start][0]:
            end += 1
        ranks += (start + 1 + end) / 2 * sum(label for _, label in ordered[start:end])
        start = end
    return (ranks - positives * (positives + 1) / 2) / (positives * negatives)


def metrics(pairs: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
    covered = [(truth, pred) for truth, pred in pairs if pred["prediction"] is not None]
    tp = sum(t["label"] and p["prediction"] for t, p in covered)
    fp = sum(not t["label"] and p["prediction"] for t, p in covered)
    fn = sum(t["label"] and not p["prediction"] for t, p in covered)
    tn = sum(not t["label"] and not p["prediction"] for t, p in covered)
    compatible = bool(covered) and all(
        p.get("score") is not None and p.get("score_semantics") == "higher_is_positive"
        for _, p in covered
    )
    area = (
        auc([t["label"] for t, _ in covered], [float(p["score"]) for _, p in covered])
        if compatible
        else None
    )
    times = [p["runtime_ms"] for _, p in pairs if p.get("runtime_ms") is not None]
    return {
        "samples": len(pairs),
        "covered": len(covered),
        "abstained": len(pairs) - len(covered),
        "coverage": ratio(len(covered), len(pairs)),
        "confusion_matrix": {
            "true_positive": tp,
            "false_positive": fp,
            "false_negative": fn,
            "true_negative": tn,
        },
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "f1": ratio(2 * tp, 2 * tp + fp + fn),
        "false_positive_rate": ratio(fp, fp + tn),
        "roc_auc": area,
        "roc_auc_note": "Ranking statistic, not calibration."
        if area is not None
        else "Requires both classes and compatible scores on every covered sample.",
        "runtime_ms": {
            "observed_samples": len(times),
            "mean": ratio(sum(times), len(times)),
            "total": sum(times) if times else None,
        },
        "confidence_intervals_95": {
            "method": "Wilson score intervals for proportions; independent-sample assumption",
            "precision": wilson(tp, tp + fp),
            "recall": wilson(tp, tp + fn),
            "false_positive_rate": wilson(fp, fp + tn),
            "coverage": wilson(len(covered), len(pairs)),
        },
    }


def evaluate(
    manifest_path: Path,
    predictions_path: Path,
    target: str,
    split: str,
    detector: str | None = None,
) -> dict[str, Any]:
    manifest = read_jsonl(manifest_path)
    by_id: dict[str, dict[str, Any]] = {}
    content_splits: dict[str, str] = {}
    for row in manifest:
        sample_id = row.get("sample_id")
        if not isinstance(sample_id, str) or not sample_id or sample_id in by_id:
            raise ValueError("sample_id must be unique and nonempty")
        if type(row.get("label")) is not bool:
            raise ValueError(f"{sample_id}: label must be a JSON boolean")
        if row.get("target") not in {"ai_origin", "manipulation"} or row.get("split") not in {
            "train",
            "validation",
            "test",
        }:
            raise ValueError(f"{sample_id}: invalid target or split")
        if row.get("modality") not in {"image", "audio", "video"} or not isinstance(
            row.get("manipulation_type"), str
        ):
            raise ValueError(f"{sample_id}: invalid stratum")
        if not isinstance(row.get("path"), str):
            raise ValueError(f"{sample_id}: missing path")
        digest = hashlib.sha256()
        with (manifest_path.parent / row["path"]).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        sha256 = digest.hexdigest()
        if row.get("sha256") and row["sha256"] != sha256:
            raise ValueError(f"{sample_id}: SHA-256 mismatch")
        if content_splits.setdefault(sha256, row["split"]) != row["split"]:
            raise ValueError("identical media occurs in multiple splits")
        by_id[sample_id] = row
    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for pred in read_jsonl(predictions_path):
        sample_id, detector_id = pred.get("sample_id"), pred.get("detector_id")
        if (
            not isinstance(sample_id, str)
            or sample_id not in by_id
            or not isinstance(detector_id, str)
            or not detector_id
        ):
            raise ValueError("unknown sample or invalid detector_id")
        if pred.get("target") != by_id[sample_id]["target"]:
            raise ValueError("prediction and ground-truth targets differ")
        if "prediction" not in pred or (
            pred["prediction"] is not None and type(pred["prediction"]) is not bool
        ):
            raise ValueError("prediction must be true, false, or null")
        for field in ("score", "runtime_ms"):
            value = pred.get(field)
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or (field == "runtime_ms" and value < 0)
            ):
                raise ValueError(f"invalid {field}")
        detector_rows = grouped.setdefault(detector_id, {})
        if sample_id in detector_rows:
            raise ValueError("duplicate prediction")
        detector_rows[sample_id] = pred
    selected = [r for r in manifest if r["target"] == target and r["split"] == split]
    if not selected:
        raise ValueError("no samples match target and split")
    detector_ids = [detector] if detector else sorted(grouped)
    if not detector_ids:
        raise ValueError("predictions file is empty")
    results = {}
    for detector_id in detector_ids:
        predictions = grouped.get(detector_id, {})
        if any(r["sample_id"] not in predictions for r in selected):
            raise ValueError("missing predictions; record null abstentions explicitly")
        pairs = [(r, predictions[r["sample_id"]]) for r in selected]
        strata = {
            key: {
                value: metrics([(t, p) for t, p in pairs if t[key] == value])
                for value in sorted({t[key] for t, _ in pairs})
            }
            for key in ("modality", "manipulation_type")
        }
        results[detector_id] = {"overall": metrics(pairs), "strata": strata}
    return {
        "schema_version": "1.0",
        "target": target,
        "split": split,
        "detectors": results,
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "predictions_sha256": hashlib.sha256(predictions_path.read_bytes()).hexdigest(),
        "limitations": [
            "Labels and licensing are the evaluator responsibility.",
            "Abstentions excluded from classification metrics; compare coverage.",
            "Intervals assume independent samples; correlated frames violate the assumption.",
            "AI origin and malicious manipulation are different targets.",
            "No training, calibration, or external uploads occur.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--target", choices=["ai_origin", "manipulation"], required=True)
    parser.add_argument("--split", choices=["train", "validation", "test"], default="test")
    parser.add_argument("--detector")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = evaluate(args.manifest, args.predictions, args.target, args.split, args.detector)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(result, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)


if __name__ == "__main__":
    main()
