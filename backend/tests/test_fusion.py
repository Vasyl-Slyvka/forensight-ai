from app.adapters.local import normalize_c2pa
from app.fusion import fuse
from app.schemas import Evidence, MediaAsset


def item(**changes):
    return Evidence.model_validate(
        dict(
            provider_id="one",
            detector_id="synthid",
            modality="image",
            signal_type="provenance",
            status="completed",
            finding="detected",
            summary="signal",
            source_asset_hash="a" * 64,
            evidence_group="synthid",
        )
        | changes
    )


def test_deduplicate_shared_watermark():
    result = fuse([item(), item(provider_id="two", evidence_group="different:synthid")])
    assert len(result.groups) == 1
    assert result.groups[0]["independent_signals"] == 1
    assert "AI-origin signal detected" in result.overall_assessment


def test_missing_never_authentic():
    result = fuse([item(finding="not_detected")])
    assert result.overall_assessment == ["No supported signal detected"]
    assert result.ai_origin_evidence == "Not established"


def test_unavailable_is_not_negative():
    result = fuse([item(status="unavailable", finding="unavailable")])
    assert result.overall_assessment == ["Insufficient evidence"]


def test_conflicting_signal_preserved():
    result = fuse([item(), item(provider_id="two", finding="not_detected")])
    assert "Conflicting evidence" in result.overall_assessment


def test_diagnostics_do_not_vote():
    result = fuse([item(signal_type="diagnostic", finding="detected")])
    assert result.overall_assessment == ["Insufficient evidence"]


def test_invalid_c2pa_ai_claim_not_endorsed():
    media = MediaAsset(modality="image", mime_type="image/png", size_bytes=10, sha256="a" * 64)
    raw = {
        "state": "read",
        "store": {
            "active_manifest": "active",
            "validation_state": "Invalid",
            "manifests": {
                "active": {
                    "assertions": [
                        {
                            "label": "c2pa.actions",
                            "data": {
                                "actions": [
                                    {
                                        "action": "c2pa.created",
                                        "digitalSourceType": "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia",
                                    }
                                ]
                            },
                        }
                    ]
                }
            },
        },
    }
    evidence = normalize_c2pa(raw, media)
    assert evidence.details["ai_generation_declared"]
    result = fuse([evidence])
    assert result.ai_origin_evidence == "Not established"
    assert result.provenance_integrity == "Invalid credentials observed"


def test_c2pa_camera_signature_is_not_ai_claim():
    result = fuse(
        [
            item(
                provider_id="c2pa",
                detector_id="c2pa-sdk",
                evidence_group="c2pa:a",
                details={"validation_state": "valid", "ai_generation_declared": False},
            )
        ]
    )
    assert result.ai_origin_evidence == "Not established"
    assert result.provenance_integrity == "Valid signature; signer trust not established"


def test_synthetic_image_classification_is_not_manipulation_proof():
    result = fuse(
        [
            item(
                signal_type="content",
                detector_id="vit",
                evidence_group="vit:a",
                details={"target": "ai_origin"},
            )
        ]
    )
    assert result.manipulation_evidence == "Not established"
    assert result.overall_assessment == ["AI-origin classifier indicators detected"]
    assert "uncalibrated" in result.ai_origin_evidence.lower()


def test_c2pa_presence_and_provider_attribution_are_different_claims():
    result = fuse(
        [
            item(
                provider_id="c2pa",
                detector_id="c2pa-sdk",
                evidence_group="c2pa:a",
                details={"validation_state": "valid", "ai_generation_declared": False},
            ),
            item(
                provider_id="openai",
                detector_id="c2pa",
                evidence_group="c2pa:a",
                finding="not_detected",
            ),
        ]
    )
    assert "Conflicting evidence" not in result.overall_assessment
