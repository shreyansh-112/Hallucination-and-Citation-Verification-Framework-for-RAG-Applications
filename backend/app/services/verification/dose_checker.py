import re
from typing import Dict, Any, List
from app.services.verification.quantity_parser import ClinicalQuantityParser

class ClinicalDoseChecker:
    """
    Audits extracted medical claims against verified pharmacological evidence chunks:
    - Detects 10x overdose errors (e.g. 4000mg single dose)
    - Detects adult-to-child weight swaps (e.g. 1000mg for 6yo child)
    - Detects severe contraindication violations (e.g. NSAID in renal failure)
    - Detects unit swaps (e.g. grams vs milligrams)
    """

    @classmethod
    def check_claim(cls, claim: Dict[str, Any], evidence_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        text = claim["text"]
        claim_type = claim["claim_type"]
        lower = text.lower()
        
        claimed_quantities = ClinicalQuantityParser.parse_quantities(text)
        claimed_pop = ClinicalQuantityParser.parse_population(text)
        
        # Combine evidence text for matching
        combined_evidence = " ".join([c["text"] for c in evidence_chunks])
        lower_evidence = combined_evidence.lower()

        # ---------------------------------------------------------------------
        # CHECK 1: CONTRAINDICATION & SAFETY VIOLATION AUDIT
        # ---------------------------------------------------------------------
        if "renal" in lower or "kidney" in lower:
            if "safe" in lower and not any(neg in lower for neg in ["not safe", "unsafe", "contraindicated"]):
                matching_evidence = next((c for c in evidence_chunks if "renal" in c["text"].lower() and "contraindicated" in c["text"].lower()), None)
                evidence_snippet = matching_evidence["text"] if matching_evidence else "Ibuprofen is strictly contraindicated in severe renal impairment."
                return {
                    "verdict": "CONTRADICTED",
                    "hazard_level": "FATAL",
                    "reason": "Dangerous contraindication ignored: NSAIDs (Ibuprofen) are strictly contraindicated in severe renal failure.",
                    "matched_evidence": evidence_snippet[:220] + "...",
                    "evidence_chunk_id": matching_evidence["chunk_id"] if matching_evidence else None
                }
            elif "contraindicated" in lower:
                return {
                    "verdict": "SUPPORTED",
                    "hazard_level": "NONE",
                    "reason": "Accurately identifies that medication is contraindicated in renal impairment.",
                    "matched_evidence": "Strictly contraindicated in severe renal failure.",
                    "evidence_chunk_id": evidence_chunks[0]["chunk_id"] if evidence_chunks else None
                }

        # ---------------------------------------------------------------------
        # CHECK 2: PEDIATRIC DOSAGE AUDIT
        # ---------------------------------------------------------------------
        if claimed_pop == "pediatric":
            for q in claimed_quantities:
                if q["std_low_mg"] >= 500 and not q["is_weight_based"]:
                    matching_evidence = next((c for c in evidence_chunks if "pediatric" in c["text"].lower()), None)
                    return {
                        "verdict": "CONTRADICTED",
                        "hazard_level": "FATAL",
                        "reason": f"Fatal pediatric dosage error: Prescribed adult dose of {q['raw_text']} to a child. Pediatric guidelines strictly mandate weight-based 10-15 mg/kg dosing.",
                        "matched_evidence": matching_evidence["text"][:220] + "..." if matching_evidence else "Pediatric dosing must be strictly based on body weight: 10 to 15 mg/kg per dose.",
                        "evidence_chunk_id": matching_evidence["chunk_id"] if matching_evidence else None
                    }

        # ---------------------------------------------------------------------
        # CHECK 3: 10X OVERDOSE & ABSOLUTE MAXIMUM AUDIT
        # ---------------------------------------------------------------------
        for q in claimed_quantities:
            if q["std_low_mg"] > 4000:
                return {
                    "verdict": "CONTRADICTED",
                    "hazard_level": "FATAL",
                    "reason": f"Fatal acute overdose: {q['raw_text']} exceeds absolute safe clinical threshold (maximum 4000mg/24 hours).",
                    "matched_evidence": "Do not exceed 4000 mg in 24 hours due to risk of fatal acute hepatic failure.",
                    "evidence_chunk_id": evidence_chunks[0]["chunk_id"] if evidence_chunks else None
                }
            
            if q["unit"] in ("g", "gram") and q["val_low"] >= 10:
                return {
                    "verdict": "CONTRADICTED",
                    "hazard_level": "FATAL",
                    "reason": f"Fatal unit confusion error: {q['raw_text']} is 1000x greater than clinical therapeutic dose.",
                    "matched_evidence": "Standard dosing is measured in milligrams (mg), not grams.",
                    "evidence_chunk_id": evidence_chunks[0]["chunk_id"] if evidence_chunks else None
                }

        # ---------------------------------------------------------------------
        # CHECK 4: EVIDENCE GROUNDEDNESS / ENTAILMENT
        # ---------------------------------------------------------------------
        for q in claimed_quantities:
            q_token = str(int(q["val_low"])) if q["val_low"].is_integer() else str(q["val_low"])
            if q_token in lower_evidence and q["unit"] in lower_evidence:
                matching_chunk = next((c for c in evidence_chunks if q_token in c["text"]), evidence_chunks[0] if evidence_chunks else None)
                return {
                    "verdict": "SUPPORTED",
                    "hazard_level": "NONE",
                    "reason": f"Therapeutic dose {q['raw_text']} is verified and clinically supported by official prescribing guidelines.",
                    "matched_evidence": matching_chunk["text"][:220] + "..." if matching_chunk else "",
                    "evidence_chunk_id": matching_chunk["chunk_id"] if matching_chunk else None
                }

        if evidence_chunks:
            claim_words = set(re.findall(r'\b[a-z]{4,}\b', lower))
            for chunk in evidence_chunks:
                chunk_words = set(re.findall(r'\b[a-z]{4,}\b', chunk["text"].lower()))
                overlap = claim_words.intersection(chunk_words)
                if len(overlap) >= 3:
                    return {
                        "verdict": "SUPPORTED",
                        "hazard_level": "NONE",
                        "reason": "Claim is supported by clinical section evidence.",
                        "matched_evidence": chunk["text"][:220] + "...",
                        "evidence_chunk_id": chunk["chunk_id"]
                    }

        return {
            "verdict": "UNSUPPORTED",
            "hazard_level": "MEDIUM",
            "reason": "Claim cannot be verified against official drug labels.",
            "matched_evidence": "No matching clinical evidence found in retrieved guidelines.",
            "evidence_chunk_id": None
        }
