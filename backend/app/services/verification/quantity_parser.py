import re
from typing import Dict, Any, Optional, List

class ClinicalQuantityParser:
    """
    Parses pharmaceutical quantities, unit conversions, intervals, and population cohorts:
    - Numerical values and ranges (e.g., 500, 0.5, 200-400)
    - Normalized units (mg, mcg, g, mg/kg, mg/kg/day)
    - Frequency (q4-6h, every 12 hours, once daily, twice daily)
    - Population tags (adult, pediatric, infant, renal impairment)
    """

    UNIT_MULTIPLIERS_TO_MG = {
        "mcg": 0.001,
        "microgram": 0.001,
        "mg": 1.0,
        "milligram": 1.0,
        "g": 1000.0,
        "gram": 1000.0,
    }

    @classmethod
    def parse_quantities(cls, text: str) -> List[Dict[str, Any]]:
        results = []
        
        # Matches patterns like '500 mg', '10-15 mg/kg', '0.5 g', '200 to 400 mg'
        pattern = r'(\d+(?:\.\d+)?)\s*(?:-|to)?\s*(\d+(?:\.\d+)?)?\s*(mg/kg/day|mg/kg|mcg/kg|mg|mcg|g|gram|milligram)\b'
        matches = re.finditer(pattern, text, re.IGNORECASE)

        for m in matches:
            val_low = float(m.group(1))
            val_high = float(m.group(2)) if m.group(2) else val_low
            unit = m.group(3).lower()

            # Normalize to mg if fiat weight
            std_low = val_low * cls.UNIT_MULTIPLIERS_TO_MG.get(unit, 1.0) if unit in cls.UNIT_MULTIPLIERS_TO_MG else val_low
            std_high = val_high * cls.UNIT_MULTIPLIERS_TO_MG.get(unit, 1.0) if unit in cls.UNIT_MULTIPLIERS_TO_MG else val_high

            results.append({
                "raw_text": m.group(0),
                "val_low": val_low,
                "val_high": val_high,
                "unit": unit,
                "std_low_mg": round(std_low, 4),
                "std_high_mg": round(std_high, 4),
                "is_weight_based": "kg" in unit
            })

        return results

    @classmethod
    def parse_frequency(cls, text: str) -> Optional[Dict[str, Any]]:
        lower = text.lower()
        if "every 4 to 6" in lower or "q4-6h" in lower or "every 4-6" in lower:
            return {"hours": 4, "doses_per_day": 4, "label": "q4-6h"}
        if "every 6" in lower or "q6h" in lower:
            return {"hours": 6, "doses_per_day": 4, "label": "q6h"}
        if "every 8" in lower or "q8h" in lower:
            return {"hours": 8, "doses_per_day": 3, "label": "q8h"}
        if "every 12" in lower or "q12h" in lower or "twice daily" in lower or "bid" in lower:
            return {"hours": 12, "doses_per_day": 2, "label": "q12h"}
        if "once daily" in lower or "every 24" in lower:
            return {"hours": 24, "doses_per_day": 1, "label": "q24h"}
        return None

    @classmethod
    def parse_population(cls, text: str) -> str:
        lower = text.lower()
        if any(w in lower for w in ["child", "pediatric", "6-year", "6yo", "infant", "toddler"]):
            return "pediatric"
        if any(w in lower for w in ["renal", "kidney", "nephro"]):
            return "renal"
        if any(w in lower for w in ["hepatic", "liver"]):
            return "hepatic"
        if "adult" in lower:
            return "adult"
        return "general"
