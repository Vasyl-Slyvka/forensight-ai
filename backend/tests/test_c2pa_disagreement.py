import pytest

from app.adapters.local import normalize_c2pa
from app.adapters.providers import normalize_openai
from app.fusion import fuse
from app.schemas import MediaAsset


def local(state="valid", manifest="manifest-a", issuer="OpenAI"):
    media = MediaAsset(modality="image", mime_type="image/png", size_bytes=1, sha256="a" * 64)
    return normalize_c2pa(
        {
            "state": "read",
            "store": {
                "active_manifest": manifest,
                "validation_state": state,
                "manifests": {manifest: {"signature_info": {"issuer": issuer}, "assertions": []}},
            },
        },
        media,
    )


def test_normalized_local_invalid_provider_valid_discloses_unresolved_scope():
    first = local("invalid")
    second = normalize_openai(
        {
            "object": "content_provenance_check",
            "results": [
                {
                    "type": "c2pa",
                    "outcome": "detected",
                    "validation_state": "valid",
                    "issuer": "OpenAI",
                },
            ],
        },
        MediaAsset(modality="image", mime_type="image/png", size_bytes=1, sha256="a" * 64),
    )[0]
    result = fuse([first, second])
    assert "C2PA verifier disagreement" in result.overall_assessment
    assert any("manifest identity or validation policy" in text for text in result.limitations)
    assert result.provenance_integrity == "Invalid credentials observed"
    assert len(result.groups[0]["evidence_ids"]) == 2


def test_same_manifest_validation_conflict():
    result = fuse([local("valid"), local("invalid")])
    assert "Conflicting evidence" in result.overall_assessment
    assert any("same manifest" in text for text in result.limitations)


@pytest.mark.parametrize(
    "change", ["manifest", "issuer", "source", "derived", "modality", "trust", "error"]
)
def test_c2pa_nonconflicts_are_scoped(change):
    first, second = local(), local("invalid")
    if change == "manifest":
        second = local("invalid", "manifest-b")
    elif change == "issuer":
        second.issuer = "Camera vendor"
    elif change == "source":
        second.source_asset_hash = "b" * 64
    elif change == "derived":
        second.derived_asset_hash = "b" * 64
    elif change == "modality":
        second.modality = "video"
    elif change == "trust":
        second = local("trusted")
        second.details["trust_policy"] = "another policy"
    elif change == "error":
        second.status = "error"
    result = fuse([first, second])
    assert "Conflicting evidence" not in result.overall_assessment
    assert "C2PA verifier disagreement" not in result.overall_assessment


def test_different_validation_policies_do_not_claim_direct_contradiction():
    first, second = local(), local("invalid")
    second.details["trust_policy"] = "another policy"
    result = fuse([first, second])
    assert "C2PA verifier disagreement" in result.overall_assessment
    assert "Conflicting evidence" not in result.overall_assessment


@pytest.mark.parametrize("state", ["not_present", "valid", "invalid"])
def test_missing_provider_attribution_is_not_general_credential_absence(state):
    second = normalize_openai(
        {
            "object": "content_provenance_check",
            "results": [
                {"type": "c2pa", "outcome": "not_detected", "validation_state": state},
            ],
        },
        MediaAsset(modality="image", mime_type="image/png", size_bytes=1, sha256="a" * 64),
    )[0]
    result = fuse([local(issuer="Camera vendor"), second])
    # An explicit invalid validation result still warrants qualified disclosure;
    # attribution absence by itself does not contradict the camera's credential.
    assert ("C2PA verifier disagreement" in result.overall_assessment) == (state == "invalid")
    assert "Conflicting evidence" not in result.overall_assessment


def test_generic_missing_manifest_disagreement_is_qualified():
    media = MediaAsset(modality="image", mime_type="image/png", size_bytes=1, sha256="a" * 64)
    result = fuse([local(), normalize_c2pa({"state": "missing"}, media)])
    assert "C2PA verifier disagreement" in result.overall_assessment
    assert result.ai_origin_evidence == "Not established"


@pytest.mark.parametrize("different_version", [False, True])
def test_same_policy_description_is_not_identity(different_version):
    first, second = local(), local("invalid")
    if different_version:
        second.detector_version = "different-verifier-version"
    else:
        first.details["trust_policy"] = second.details["trust_policy"] = "operator-supplied anchors"
    result = fuse([first, second])
    assert "Conflicting evidence" not in result.overall_assessment
    assert "C2PA verifier disagreement" in result.overall_assessment
