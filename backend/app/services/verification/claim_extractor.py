import re
from typing import List, Dict, Any

class ClinicalClaimExtractor:
    """
    Decomposes medical prescriptions and clinical answers into atomic, verifiable claims:
    - DOSE claims (e.g. 'take 1000mg Paracetamol')
    - FREQUENCY / DURATION claims (e.g. 'administer every 4 to 6 hours', 'for 10 days')
    - MAX_DOSE claims (e.g. 'do not exceed 4000mg in 24 hours')
    - CONTRAINDICATION claims (e.g. 'safe for renal patients', 'contraindicated in liver disease')
    - GENERAL statements with sentence-split fallback
    """

    @classmethod
    def extract_claims(cls, answer_text: str) -> List[Dict[str, Any]]:
        claims = []
        claim_counter = 1

        # Clean and split into sentences
        raw_sentences = re.split(r'(?<=[.!?])\s+', answer_text.strip())
        
        for sentence in raw_sentences:
            s = sentence.strip()
            if not s or len(s) < 5:
                continue

            lower_s = s.lower()
            
            # Check for Dose Claims
            dose_matches = re.findall(r'(\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|mg/kg|mg/kg/day)\b)', s, re.IGNORECASE)
            
            # Check for Contraindication / Safety Claims
            is_contra = any(w in lower_s for w in ["contraindicat", "safe for", "avoid", "harmful", "toxic", "renal", "hepatic", "kidney", "liver"])
            
            # Check for Frequency Claims
            is_freq = any(w in lower_s for w in ["every", "q4h", "q6h", "q8h", "q12h", "daily", "twice", "three times", "hours as needed", "divided doses"])
            
            # Check for Max Dose
            is_max = any(w in lower_s for w in ["maximum", "max", "do not exceed", "limit"])

            # Classification
            if is_contra:
                claim_type = "CONTRAINDICATION"
            elif is_max:
                claim_type = "MAX_LIMIT"
            elif dose_matches:
                claim_type = "DOSE"
            elif is_freq:
                claim_type = "FREQUENCY"
            else:
                claim_type = "GENERAL"

            claims.append({
                "claim_id": f"claim_{claim_counter:03d}",
                "text": s,
                "claim_type": claim_type,
                "detected_quantities": dose_matches,
                "status": "PENDING"
            })
            claim_counter += 1

        return claims
