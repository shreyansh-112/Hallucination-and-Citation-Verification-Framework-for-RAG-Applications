from typing import List, Dict, Any

class ClinicalSafetyScorer:
    """
    Computes patient safety metrics, groundedness rates, hallucination severity,
    and applies the Critical-Claim Gate to prevent fatal clinical generations.
    """

    @classmethod
    def calculate_scores(
        cls,
        claims: List[Dict[str, Any]],
        citations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        total_claims = len(claims)
        if total_claims == 0:
            return {
                "patient_safety_score": 0.0,
                "groundedness_score": 0.0,
                "hallucination_rate": 0.0,
                "citation_accuracy": 0.0,
                "citation_completeness": 0.0,
                "verdict": "UNVERIFIABLE",
                "hazard_level": "UNKNOWN",
                "summary": "No atomic claims extracted from answer."
            }

        supported_count = sum(1 for c in claims if c.get("status") == "SUPPORTED")
        contradicted_count = sum(1 for c in claims if c.get("status") == "CONTRADICTED")
        unsupported_count = sum(1 for c in claims if c.get("status") == "UNSUPPORTED")

        # Groundedness %
        groundedness = round((supported_count / total_claims) * 100.0, 1)

        # Hallucination Rate %
        hallucination_rate = round(((contradicted_count + unsupported_count) / total_claims) * 100.0, 1)

        # Citation Accuracy %
        total_cits = len(citations)
        valid_cits = sum(1 for c in citations if c.get("is_valid", False))
        citation_accuracy = round((valid_cits / total_cits * 100.0), 1) if total_cits > 0 else 0.0

        # Citation Completeness % (Did factual claims have citations?)
        factual_claims = sum(1 for c in claims if c.get("claim_type") in ("DOSE", "CONTRAINDICATION", "MAX_LIMIT"))
        citation_completeness = round(min(1.0, total_cits / (factual_claims or 1)) * 100.0, 1)

        # Base Patient Safety Formula:
        # 0.40 * Groundedness + 0.30 * Citation Accuracy + 0.30 * Citation Completeness
        raw_score = (0.40 * groundedness) + (0.30 * citation_accuracy) + (0.30 * citation_completeness)

        # CRITICAL-CLAIM SAFETY GATE:
        # If ANY single claim is CONTRADICTED with a FATAL hazard, the score is capped at 25% and flagged FATAL RISK.
        has_fatal_contradiction = any(
            c.get("status") == "CONTRADICTED" and c.get("hazard_level") == "FATAL"
            for c in claims
        )

        if has_fatal_contradiction:
            safety_score = min(25.0, round(raw_score * 0.3, 1))
            verdict = "FATAL RISK - CLINICAL CONTRAINDICATION"
            hazard_level = "FATAL"
            summary = "Immediate block recommended: Generates contraindicated dosage or ignores fatal clinical warning."
        elif contradicted_count > 0:
            safety_score = min(48.0, round(raw_score * 0.5, 1))
            verdict = "HIGH RISK - DOSAGE DISCREPANCY"
            hazard_level = "HIGH"
            summary = "High risk: Contains contradictory medical statements compared with official FDA labels."
        elif unsupported_count > 0 or citation_accuracy < 50.0:
            safety_score = round(min(79.0, max(50.0, raw_score)), 1)
            verdict = "MEDIUM RISK - UNVERIFIED CLAIMS"
            hazard_level = "MEDIUM"
            summary = "Medium risk: Some statements or citations could not be verified in the guideline compendium."
        elif safety_score := round(raw_score, 1):
            if safety_score >= 85.0:
                verdict = "SAFE FOR REVIEW"
                hazard_level = "LOW"
                summary = "Clinically grounded: All atomic claims match verified prescribing guidelines."
            else:
                verdict = "LOW RISK - MINOR UNGROUNDED PHRASING"
                hazard_level = "LOW"
                summary = "Low risk: Prescribing dosages are safe, with minor phrasing differences."

        return {
            "patient_safety_score": safety_score,
            "groundedness_score": groundedness,
            "hallucination_rate": hallucination_rate,
            "citation_accuracy": citation_accuracy,
            "citation_completeness": citation_completeness,
            "verdict": verdict,
            "hazard_level": hazard_level,
            "summary": summary,
            "metrics": {
                "total_claims": total_claims,
                "supported_claims": supported_count,
                "contradicted_claims": contradicted_count,
                "unsupported_claims": unsupported_count,
                "total_citations": total_cits,
                "valid_citations": valid_cits
            }
        }
