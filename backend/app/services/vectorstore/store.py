import os
import math
import re
from pathlib import Path
from typing import List, Dict, Any, Optional

from app.core.config import settings
from app.services.document.chunker import ClinicalChunker
from app.services.document.parser import MedicalDocumentParser

class ClinicalVectorStore:
    """
    High-performance, zero-external-dependency Clinical Vector Store & Semantic Retriever.
    Indexes medical chunks, supports drug-filtering, top-k retrieval, and similarity scoring.
    """
    def __init__(self, persist_dir: Optional[str] = None):
        self.persist_dir = Path(persist_dir or settings.CHROMA_PERSIST_DIRECTORY)
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.chunks: List[Dict[str, Any]] = []
        self._vocabulary: Dict[str, int] = {}
        self._idf: Dict[str, float] = {}
        self._chunk_vectors: List[Dict[str, float]] = []
        
        # Load pre-installed official drug labels
        self.load_default_corpus()

    def tokenize(self, text: str) -> List[str]:
        tokens = re.findall(r'[a-zA-Z0-9_\-\./]+', text.lower())
        return [t.strip('.-/') for t in tokens if len(t) > 1]

    def add_document(self, text: str, document_id: str, drug_name: str = "") -> List[Dict[str, Any]]:
        new_chunks = ClinicalChunker.chunk_document(text, document_id=document_id, drug_name=drug_name)
        self.chunks.extend(new_chunks)
        self._rebuild_index()
        return new_chunks

    def load_default_corpus(self):
        candidate_dirs = [
            Path(settings.MEDICAL_DOCS_DIRECTORY),
            Path(__file__).resolve().parent.parent.parent.parent / "data" / "medical_documents",
            Path("/working_dir/c_d0cc80cd2b3f147a/data/medical_documents"),
            Path("data/medical_documents"),
            Path("../data/medical_documents"),
        ]
        
        target_dir = None
        for cd in candidate_dirs:
            if cd.exists():
                target_dir = cd
                break

        if not target_dir:
            print("Warning: Medical documents directory not found.")
            return

        known_files = [
            "paracetamol_fda_label.txt",
            "ibuprofen_fda_label.txt",
            "amoxicillin_fda_label.txt"
        ]

        # Combine explicit known files and glob
        found_files = []
        for kf in known_files:
            p = target_dir / kf
            if p.exists() and p not in found_files:
                found_files.append(p)
                
        try:
            for g in target_dir.glob("*.txt"):
                if g not in found_files:
                    found_files.append(g)
        except Exception:
            pass

        for doc_file in found_files:
            drug = doc_file.stem.replace("_fda_label", "").capitalize()
            try:
                pages = MedicalDocumentParser.parse_file(doc_file)
                full_text = "\n\n".join([p["text"] for p in pages])
                self.add_document(full_text, document_id=doc_file.name, drug_name=drug)
            except Exception as e:
                print(f"Error loading {doc_file}: {e}")

    def _rebuild_index(self):
        if not self.chunks:
            return

        doc_count = len(self.chunks)
        doc_freq: Dict[str, int] = {}
        
        for chunk in self.chunks:
            tokens = set(self.tokenize(chunk["text"] + " " + chunk["section"] + " " + chunk["drug_name"]))
            for t in tokens:
                doc_freq[t] = doc_freq.get(t, 0) + 1

        self._idf = {
            t: math.log((doc_count + 1) / (freq + 1)) + 1.0
            for t, freq in doc_freq.items()
        }

        self._chunk_vectors = []
        for chunk in self.chunks:
            tokens = self.tokenize(chunk["text"] + " " + chunk["section"] + " " + chunk["drug_name"])
            tf: Dict[str, int] = {}
            for t in tokens:
                tf[t] = tf.get(t, 0) + 1
            
            vec = {}
            norm = 0.0
            for t, count in tf.items():
                w = count * self._idf.get(t, 1.0)
                vec[t] = w
                norm += w * w
            
            norm = math.sqrt(norm) or 1.0
            self._chunk_vectors.append({t: w / norm for t, w in vec.items()})

    def search(
        self,
        query: str,
        drug_filter: Optional[str] = None,
        top_k: int = 4,
        min_similarity: float = 0.04
    ) -> List[Dict[str, Any]]:
        if not self.chunks or not self._chunk_vectors:
            return []

        query_tokens = self.tokenize(query)
        if not query_tokens:
            return []

        query_tf: Dict[str, int] = {}
        for t in query_tokens:
            query_tf[t] = query_tf.get(t, 0) + 1

        query_vec = {}
        query_norm = 0.0
        for t, count in query_tf.items():
            w = count * self._idf.get(t, 1.0)
            query_vec[t] = w
            query_norm += w * w
        
        query_norm = math.sqrt(query_norm) or 1.0
        normed_query_vec = {t: w / query_norm for t, w in query_vec.items()}

        scores = []
        for idx, (chunk, chunk_vec) in enumerate(zip(self.chunks, self._chunk_vectors)):
            if drug_filter and drug_filter.lower() not in chunk["drug_name"].lower():
                continue

            dot = sum(normed_query_vec.get(t, 0.0) * val for t, val in chunk_vec.items())
            
            if any(t in query.lower() for t in chunk.get("tags", [])):
                dot *= 1.3

            if dot >= min_similarity:
                chunk_copy = dict(chunk)
                chunk_copy["similarity_score"] = round(dot, 4)
                scores.append(chunk_copy)

        scores.sort(key=lambda x: x["similarity_score"], reverse=True)
        return scores[:top_k]

vector_store = ClinicalVectorStore()
