import importlib.util
import json
from pathlib import Path

import pytest

_module_path = Path(__file__).resolve().parents[2] / "scripts" / "evaluate.py"
_spec = importlib.util.spec_from_file_location("forensight_evaluate", _module_path)
assert _spec and _spec.loader
evaluation = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(evaluation)


def fixture_files(tmp_path):
    rows, predictions = [], []
    for index, (label, prediction) in enumerate(
        [(True, True), (False, True), (True, False), (False, False), (True, None)]
    ):
        name = f"{index}.dat"
        (tmp_path / name).write_bytes(f"original fixture {index}".encode())
        rows.append(
            {
                "sample_id": str(index),
                "path": name,
                "label": label,
                "target": "ai_origin",
                "split": "test",
                "modality": "image",
                "manipulation_type": "fixture",
            }
        )
        predictions.append(
            {
                "sample_id": str(index),
                "detector_id": "fixture-only",
                "target": "ai_origin",
                "prediction": prediction,
                "score": 0.9 - index * 0.1,
                "score_semantics": "higher_is_positive",
                "runtime_ms": 1,
            }
        )
    manifest, predicted = tmp_path / "manifest.jsonl", tmp_path / "predictions.jsonl"
    manifest.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    predicted.write_text("\n".join(json.dumps(row) for row in predictions), encoding="utf-8")
    return manifest, predicted


def test_confusion_and_abstention(tmp_path):
    manifest, predictions = fixture_files(tmp_path)
    report = evaluation.evaluate(manifest, predictions, "ai_origin", "test")
    result = report["detectors"]["fixture-only"]["overall"]
    assert result["confusion_matrix"] == {
        "true_positive": 1,
        "false_positive": 1,
        "false_negative": 1,
        "true_negative": 1,
    }
    assert result["coverage"] == 0.8
    assert result["precision"] == result["recall"] == result["f1"] == 0.5
    assert result["abstained"] == 1
    json.dumps(report, allow_nan=False)


def test_auc_ties_and_missing_class():
    assert evaluation.auc([True, False], [0.5, 0.5]) == 0.5
    assert evaluation.auc([False, True], [0.1, 0.9]) == 1
    assert evaluation.auc([True, True], [0.1, 0.9]) is None


def test_target_mismatch_rejected(tmp_path):
    manifest, predictions = fixture_files(tmp_path)
    rows = evaluation.read_jsonl(predictions)
    rows[0]["target"] = "manipulation"
    predictions.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="targets differ"):
        evaluation.evaluate(manifest, predictions, "ai_origin", "test")


def test_missing_prediction_rejected(tmp_path):
    manifest, predictions = fixture_files(tmp_path)
    rows = evaluation.read_jsonl(predictions)[:-1]
    predictions.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="missing predictions"):
        evaluation.evaluate(manifest, predictions, "ai_origin", "test")


def test_cross_split_duplicate_rejected(tmp_path):
    manifest, predictions = fixture_files(tmp_path)
    rows = evaluation.read_jsonl(manifest)
    rows[1].update(path=rows[0]["path"], split="train")
    manifest.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="multiple splits"):
        evaluation.evaluate(manifest, predictions, "ai_origin", "test")


def test_nonfinite_score_rejected(tmp_path):
    manifest, predictions = fixture_files(tmp_path)
    rows = evaluation.read_jsonl(predictions)
    rows[0]["score"] = float("nan")
    predictions.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="invalid score"):
        evaluation.evaluate(manifest, predictions, "ai_origin", "test")
