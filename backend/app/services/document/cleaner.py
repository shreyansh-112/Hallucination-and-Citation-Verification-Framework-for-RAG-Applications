import re

class ClinicalTextCleaner:
    """
    Cleans medical texts while strictly preserving clinical syntax:
    - Decimals in dosages (e.g., 0.5 mg, 0.25 mcg, 1.5 g)
    - Weight-based formulas (e.g., mg/kg, mg/kg/day, mcg/kg/min)
    - Frequency abbreviations (e.g., q4h, q6h, q8h, q12h, BID, TID, QID, PRN)
    - Percentage concentrations (e.g., 0.9% NaCl, 2% lidocaine)
    - Section boundaries and line structures
    """
    
    @staticmethod
    def clean(text: str) -> str:
        if not text:
            return ""
        
        # Normalize non-breaking spaces and irregular whitespace
        cleaned = text.replace('\xa0', ' ').replace('\r\n', '\n').replace('\r', '\n')
        
        # Preserve decimals in numbers (e.g. 0. 5 mg -> 0.5 mg)
        cleaned = re.sub(r'(\d+)\s*\.\s*(\d+)', r'\1.\2', cleaned)
        
        # Preserve unit slashes (e.g. mg / kg -> mg/kg)
        cleaned = re.sub(r'(mg|mcg|g|ml|mmol)\s*/\s*(kg|day|dose|min|hr|h)', r'\1/\2', cleaned, flags=re.IGNORECASE)
        
        # Normalize multiple spaces (but preserve single newlines for headers)
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        
        return cleaned.strip()
