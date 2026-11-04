import io
from pathlib import Path
from typing import List, Dict, Any, Union

class MedicalDocumentParser:
    """
    Parses clinical documents from PDF, plain text, and markdown files,
    preserving page numbering and formatting.
    """

    @classmethod
    def parse_file(cls, file_path_or_bytes: Union[str, Path, bytes], filename: str = "") -> List[Dict[str, Any]]:
        name = filename or (str(file_path_or_bytes) if isinstance(file_path_or_bytes, (str, Path)) else "document.txt")
        is_pdf = name.lower().endswith(".pdf")
        
        pages = []
        if is_pdf:
            pages = cls._parse_pdf(file_path_or_bytes)
        else:
            # Plain text / Markdown
            if isinstance(file_path_or_bytes, bytes):
                text = file_path_or_bytes.decode("utf-8", errors="replace")
            else:
                with open(file_path_or_bytes, "r", encoding="utf-8", errors="replace") as f:
                    text = f.read()
            pages = [{"page_number": 1, "text": text}]
        
        return pages

    @classmethod
    def _parse_pdf(cls, file_source: Union[str, Path, bytes]) -> List[Dict[str, Any]]:
        pages = []
        try:
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(file_source) if isinstance(file_source, bytes) else file_source)
            for idx, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages.append({"page_number": idx + 1, "text": text})
        except Exception as e:
            # Fallback if pypdf has issues
            try:
                import pdfplumber
                with pdfplumber.open(io.BytesIO(file_source) if isinstance(file_source, bytes) else file_source) as pdf:
                    for idx, page in enumerate(pdf.pages):
                        text = page.extract_text() or ""
                        pages.append({"page_number": idx + 1, "text": text})
            except Exception as e2:
                pages.append({"page_number": 1, "text": f"Error extracting PDF: {e} / {e2}"})
        
        return pages
