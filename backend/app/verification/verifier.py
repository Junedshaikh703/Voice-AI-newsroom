from typing import Any

from app.schemas.common import DataOrigin, VerificationStatus


def evaluate_verification(
    *,
    reliability_tier: int,
    source_count: int,
    total_claims: int,
    supported_claims_with_quotes: int,
    has_contradiction: bool,
    data_origin: DataOrigin,
) -> tuple[VerificationStatus, float, dict[str, Any], str]:
    """Evaluate claim/event verification transparently without false positives.

    Demo items and single-source uncorroborated items are never falsely marked as
    'verified'.
    """
    evidence_ratio = (supported_claims_with_quotes / total_claims) if total_claims > 0 else 0.0
    tier_score = max(0.0, (6 - reliability_tier) / 5.0)
    corroboration_score = min(1.0, source_count / 3.0)

    quality_score = round(
        (0.40 * tier_score + 0.40 * evidence_ratio + 0.20 * corroboration_score) * 100,
        1,
    )

    factors: dict[str, Any] = {
        "source_reliability_tier": reliability_tier,
        "independent_source_count": source_count,
        "total_claims": total_claims,
        "claims_with_verbatim_evidence": supported_claims_with_quotes,
        "direct_evidence_ratio": round(evidence_ratio, 2),
        "contradiction_detected": has_contradiction,
        "data_origin": data_origin.value,
    }

    if has_contradiction:
        status = VerificationStatus.CONFLICTING
        explanation = (
            "Conflicting claims or measurements were detected across source evidence. "
            "Flagged for human analyst review rather than selecting one version silently."
        )
    elif data_origin == DataOrigin.SAMPLE_DEMO:
        if evidence_ratio >= 0.5 and reliability_tier <= 2:
            status = VerificationStatus.PARTIALLY_VERIFIED
            explanation = (
                "Sample demonstration record with verbatim quote coverage from a tier-1/2 "
                "reference. Marked 'partially_verified' because demonstration items are never "
                "marked 'verified' without live independent corroboration."
            )
        else:
            status = VerificationStatus.UNVERIFIED
            explanation = (
                "Sample demonstration record without independent corroboration. "
                "Marked 'unverified' until corroborated by real external sources."
            )
    elif source_count >= 2 and evidence_ratio >= 0.8:
        if reliability_tier == 1:
            status = VerificationStatus.VERIFIED
            explanation = (
                f"Authoritative primary source (tier {reliability_tier}) corroborated across "
                f"{source_count} linked sources with direct verbatim evidence."
            )
        else:
            status = VerificationStatus.CORROBORATED
            explanation = (
                f"Supported by {source_count} independent sources with verbatim evidence quotes."
            )
    elif evidence_ratio >= 0.5 and reliability_tier <= 2:
        status = VerificationStatus.PARTIALLY_VERIFIED
        explanation = (
            f"Direct verbatim evidence extracted from a tier-{reliability_tier} primary/research "
            "source, awaiting independent secondary corroboration."
        )
    else:
        status = VerificationStatus.UNVERIFIED
        explanation = (
            "Insufficient independent corroboration or limited direct evidence; "
            "kept as 'unverified' pending analyst review or additional sources."
        )

    return status, quality_score, factors, explanation
