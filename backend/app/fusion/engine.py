from collections import defaultdict

from app.schemas import Evidence, FusionResult


def fuse(evidence: list[Evidence]) -> FusionResult:
    """Categorical evidence rules, not a probability model. Diagnostics never vote."""
    groups: dict[str, list[Evidence]] = defaultdict(list)
    for item in evidence:
        # Include the asset hash even if a provider supplies a broad group name.
        family = (
            "synthid"
            if "synthid" in item.detector_id.lower() or "synthid" in item.evidence_group.lower()
            else item.evidence_group
        )
        groups[
            f"{item.source_asset_hash}:{item.derived_asset_hash or 'original'}:{item.modality}:{family}"
        ].append(item)
    positive_origin = False
    positive_content = False
    origin_classifier = False
    manipulation_classifier = False
    generic_classifier = False
    content_findings: dict[tuple[str, str, str, str], set[str]] = defaultdict(set)
    origin_positive_scopes: set[tuple[str, str, str]] = set()
    origin_negative_scopes: set[tuple[str, str, str]] = set()
    invalid_provenance = False
    provenance_states: set[str] = set()
    conflicts: list[str] = []
    usable = [e for e in evidence if e.status == "completed" and e.signal_type != "diagnostic"]
    limitations = [
        "No overall probability is computed; provider scores are not independently calibrated.",
        "Absent watermarks or metadata do not establish authenticity or human origin.",
        "Technical metadata diagnostics do not establish manipulation.",
        "No lip synchronization or temporal multimodal classifier is implemented.",
    ]
    summaries = []
    for key, items in sorted(groups.items()):
        completed = [e for e in items if e.status == "completed"]
        findings = {e.finding for e in completed}
        if (
            "detected" in findings
            and "not_detected" in findings
            and all(e.signal_type == "provenance" for e in completed)
            and all(
                "synthid" in e.detector_id.lower() or "synthid" in e.evidence_group.lower()
                for e in completed
            )
        ):
            conflicts.append(f"Providers disagree within provenance group {key}.")
        summaries.append(
            {
                "group": key,
                "evidence_ids": [e.evidence_id for e in items],
                "providers": sorted({e.provider_id for e in items}),
                "findings": sorted(findings),
                "independent_signals": int(
                    any(
                        e.finding == "detected" and e.signal_type != "diagnostic" for e in completed
                    )
                ),
                "interpretation": "Corroboration within a group is not independent confirmation.",
            }
        )
    for item in evidence:
        if item.status != "completed":
            limitations.append(f"{item.provider_id}: {item.status}. {item.error or item.summary}")
            continue
        if item.signal_type == "provenance":
            scope = (item.source_asset_hash, item.derived_asset_hash or "original", item.modality)
            state = str(item.details.get("validation_state", "")).lower()
            if state:
                provenance_states.add(state)
            if state == "invalid":
                invalid_provenance = True
            is_c2pa = "c2pa" in item.detector_id.lower() or "c2pa" in item.evidence_group.lower()
            if is_c2pa:
                # Local signed declarations require positive SDK validation. API outcome
                # carries a provider attribution, with its validation state retained.
                if state in {"valid", "trusted"} and item.finding == "detected":
                    if item.provider_id != "c2pa" or item.details.get("ai_generation_declared"):
                        positive_origin = True
                        origin_positive_scopes.add(scope)
            elif item.finding == "detected":
                positive_origin = True
                origin_positive_scopes.add(scope)
        elif item.signal_type == "content":
            positive_content |= item.finding == "detected"
            target = str(item.details.get("target", "unspecified"))
            scope = (item.source_asset_hash, item.derived_asset_hash or "original", item.modality)
            content_findings[(*scope, target)].add(item.finding)
            if target == "ai_origin" and item.finding == "not_detected":
                origin_negative_scopes.add(scope)
            if item.finding == "detected":
                origin_classifier |= target == "ai_origin"
                manipulation_classifier |= target == "manipulation"
                generic_classifier |= target not in {"ai_origin", "manipulation"}
    if origin_positive_scopes & origin_negative_scopes:
        conflicts.append(
            "An origin signal and a negative content classifier finding coexist; they measure different things."
        )
    if any({"detected", "not_detected"} <= findings for findings in content_findings.values()):
        conflicts.append(
            "Content detectors produced opposing findings; no majority vote is applied."
        )
    assessments = []
    if positive_origin:
        assessments.append("AI-origin signal detected")
    if positive_content:
        if origin_classifier:
            assessments.append("AI-origin classifier indicators detected")
        if manipulation_classifier:
            assessments.append("Manipulation indicators detected")
        if generic_classifier:
            assessments.append("Content-based indicators detected")
        limitations.append(
            "A content classifier flag is an indicator of its documented target, not proof of malicious manipulation."
        )
    if conflicts:
        assessments.append("Conflicting evidence")
        limitations.extend(conflicts)
    if not positive_origin and not positive_content:
        assessments.append(
            "No supported signal detected"
            if usable and all(e.finding == "not_detected" for e in usable)
            else "Insufficient evidence"
        )
    return FusionResult(
        ai_origin_evidence="Supported provenance signal detected"
        if positive_origin
        else "Uncalibrated content classifier indicators; provenance not established"
        if origin_classifier
        else "Not established",
        manipulation_evidence="Content classifier indicators require review"
        if manipulation_classifier
        else "Not established",
        provenance_integrity="Invalid credentials observed"
        if invalid_provenance
        else (
            "Trusted according to verifier policy"
            if "trusted" in provenance_states
            else "Valid signature; signer trust not established"
            if "valid" in provenance_states
            else "No validated credentials established"
        ),
        cross_modal_consistency="Not assessed: no implemented cross-modal model",
        overall_assessment=assessments,
        uncertainty="Evidence is partial and may be missing, degraded, or outside detector training distributions.",
        limitations=list(dict.fromkeys(limitations)),
        groups=summaries,
    )
