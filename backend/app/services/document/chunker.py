import re
from typing import List, Dict, Any
from app.services.document.cleaner import ClinicalTextCleaner

class ClinicalChunker:
    """
    Section-aware medical chunker that preserves dosage context and tags metadata:
    - Drug name
    - Section name (Dosage, Contraindications, Warnings, Indications)
    - Page number
    - Clinical keywords (adult, pediatric, renal, hepatic, maximum dose)
    """

    KNOWN_SECTIONS = [
        "INDICATIONS AND USAGE",
        "DOSAGE AND ADMINISTRATION",
        "CONTRAINDICATIONS",
        "WARNINGS AND PRECAUTIONS",
        "WARNINGS",
        "ADVERSE REACTIONS",
        "OVERDOSAGE",
        "DRUG INTERACTIONS",
        "USE IN SPECIFIC POPULATIONS",
    ]

    @classmethod
    def chunk_document(cls, document_text: str, document_id: str, drug_name: str = "") -> List[Dict[str, Any]]:
        cleaned_text = ClinicalTextCleaner.clean(document_text)
        
        # If drug name wasn't explicitly provided, infer from text
        if not drug_name:
            match = re.search(r'DOCUMENT:\s*([A-Za-z]+)', cleaned_text, re.IGNORECASE)
            drug_name = match.group(1).capitalize() if match else "Unknown"

        # Split on SECTION: headers or known section titles
        section_pattern = r'(?:^|\n)(?:SECTION:\s*)?([A-Z\s]{4,35})(?::|\n)'
        
        chunks: List[Dict[str, Any]] = []
        raw_sections = re.split(section_pattern, cleaned_text)
        
        current_section = "GENERAL INFORMATION"
        page_num = 1
        chunk_idx = 0

        # When re.split with a group is used, odd indices are section titles, even indices are contents
        if len(raw_sections) > 1:
            # Handle potential preamble
            preamble = raw_sections[0].strip()
            if preamble:
                chunks.append(cls._create_chunk(preamble, document_id, drug_name, current_section, page_num, chunk_idx))
                chunk_idx += 1

            for i in range(1, len(raw_sections), 2):
                sec_title = raw_sections[i].strip()
                sec_body = raw_sections[i+1].strip() if i+1 < len(raw_sections) else ""
                
                # Normalize section title
                matched_sec = None
                for known in cls.KNOWN_SECTIONS:
                    if known in sec_title.upper():
                        matched_sec = known
                        break
                current_section = matched_sec or sec_title

                # Check if body is long, split by paragraphs if needed
                paragraphs = [p.strip() for p in sec_body.split('\n\n') if p.strip()]
                for p in paragraphs:
                    if len(p) > 20:
                        chunks.append(cls._create_chunk(p, document_id, drug_name, current_section, page_num, chunk_idx))
                        chunk_idx += 1
        else:
            # Fallback paragraph-based chunking
            paragraphs = [p.strip() for p in cleaned_text.split('\n\n') if p.strip()]
            for p in paragraphs:
                chunks.append(cls._create_chunk(p, document_id, drug_name, current_section, page_num, chunk_idx))
                chunk_idx += 1

        return chunks

    @classmethod
    def _create_chunk(cls, text: str, doc_id: str, drug: str, section: str, page: int, idx: int) -> Dict[str, Any]:
        tags = []
        lower = text.lower()
        if "pediatric" in lower or "child" in lower or "kg" in lower:
            tags.append("pediatric")
        if "adult" in lower:
            tags.append("adult")
        if "contraindicated" in lower or "contraindication" in lower:
            tags.append("contraindication")
        if "renal" in lower or "kidney" in lower:
            tags.append("renal")
        if "hepatic" in lower or "liver" in lower:
            tags.append("hepatic")
        if "maximum" in lower or "max" in lower:
            tags.append("max_dose")

        return {
            "chunk_id": f"{doc_id}_c{idx:03d}",
            "document_id": doc_id,
            "drug_name": drug,
            "section": section,
            "page_number": page,
            "text": text,
            "tags": tags,
        }
