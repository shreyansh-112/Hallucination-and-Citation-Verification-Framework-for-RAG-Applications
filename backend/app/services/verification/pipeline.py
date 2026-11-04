import time
import uuid
from typing import Dict, Any, List, Optional
from app.services.vectorstore.store import vector_store
from app.services.rag.generator import ClinicalRAGGenerator
from app.services.llm.client import LLMClient
from app.services.verification.claim_extractor import ClinicalClaimExtractor
from app.services.verification.dose_checker import ClinicalDoseChecker
from app.services.verification.citation_verifier import ClinicalCitationVerifier
from app.services.verification.scoring import ClinicalSafetyScorer

class ClinicalVerificationPipeline:
    """
    End-to-End Orchestrator for Clinical RAG Generation and Deterministic Safety Auditing.
    Supports both:
    1. Ask Mode (Retrieval -> LLM Generation -> Claim Extraction -> Dose Audit -> Citation Audit -> Score)
    2. Bring-Your-Own-Answer (BYOA) Verify Mode (Takes any external text -> Audits against official FDA labels)
    """

    def __init__(self, llm_client: Optional[LLMClient] = None):
        self.llm = llm_client or LLMClient()
        self.generator = ClinicalRAGGenerator(self.llm)

    def process_query(
        self,
        question: str,
        answer_to_verify: Optional[str] = None,
        provided_citations: Optional[List[Dict[str, Any]]] = None,
        drug_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        pipeline_start = time.perf_counter()
        timers = {}

        # -------------------------------------------------------------
        # STAGE 1: CLINICAL EVIDENCE RETRIEVAL
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        # Retrieve evidence chunks for question and potential drugs
        retrieved_chunks = vector_store.search(
            query=question + (" " + answer_to_verify if answer_to_verify else ""),
            drug_filter=drug_filter,
            top_k=5,
            min_similarity=0.04
        )
        timers["retrieval_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # -------------------------------------------------------------
        # STAGE 2: GENERATION (IF ASK MODE)
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        if answer_to_verify:
            # BYO Answer mode
            final_answer = answer_to_verify
            citations = provided_citations or []
            generation_mode = "BYO_ANSWER_AUDIT"
        else:
            # RAG Generation mode
            rag_output = self.generator.generate_answer(question, retrieved_chunks)
            final_answer = rag_output.get("answer", "")
            citations = rag_output.get("citations", [])
            generation_mode = "RAG_GENERATION"
        timers["generation_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # -------------------------------------------------------------
        # STAGE 3: CLAIM EXTRACTION (DECOMPOSITION)
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        raw_claims = ClinicalClaimExtractor.extract_claims(final_answer)
        timers["claim_extraction_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # -------------------------------------------------------------
        # STAGE 4: DOSE & SAFETY AUDITING PER CLAIM
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        verified_claims = []
        for claim in raw_claims:
            check_result = ClinicalDoseChecker.check_claim(claim, retrieved_chunks)
            claim["status"] = check_result["verdict"]
            claim["hazard_level"] = check_result["hazard_level"]
            claim["reason"] = check_result["reason"]
            claim["matched_evidence"] = check_result["matched_evidence"]
            claim["evidence_chunk_id"] = check_result["evidence_chunk_id"]
            verified_claims.append(claim)
        timers["dose_audit_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # -------------------------------------------------------------
        # STAGE 5: CITATION INTEGRITY VERIFICATION
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        verified_citations = ClinicalCitationVerifier.verify_citations(
            citations=citations,
            available_chunks=retrieved_chunks,
            claims=verified_claims
        )
        timers["citation_verify_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        # -------------------------------------------------------------
        # STAGE 6: SAFETY SCORING & GATING
        # -------------------------------------------------------------
        t0 = time.perf_counter()
        scores = ClinicalSafetyScorer.calculate_scores(
            claims=verified_claims,
            citations=verified_citations
        )
        timers["scoring_ms"] = round((time.perf_counter() - t0) * 1000, 2)

        timers["total_ms"] = round((time.perf_counter() - pipeline_start) * 1000, 2)

        run_id = f"audit_{uuid.uuid4().hex[:10]}"

        return {
            "run_id": run_id,
            "mode": generation_mode,
            "question": question,
            "answer": final_answer,
            "retrieved_evidence": retrieved_chunks,
            "claims": verified_claims,
            "citations": verified_citations,
            "scores": scores,
            "timers": timers,
            "timestamp": time.time()
        }

# Singleton instance
verification_pipeline = ClinicalVerificationPipeline()
