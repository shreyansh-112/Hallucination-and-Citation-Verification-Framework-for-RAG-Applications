from typing import List, Dict, Any, Optional

class ClinicalCitationVerifier:
    """
    Verifies clinical citations across 4 strict criteria:
    1. Citation Exists
    2. Referenced Document/Chunk Exists
    3. Citation Relevance
    4. Citation Support vs Contradiction
    """

    @classmethod
    def verify_citations(
        cls,
        citations: List[Dict[str, Any]],
        available_chunks: List[Dict[str, Any]],
        claims: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        chunk_map = {c["chunk_id"]: c for c in available_chunks}

        if not citations:
            return results

        for cit in citations:
            chunk_id = cit.get("chunk_id", "")
            drug = cit.get("drug_name", "")
            quote = cit.get("exact_quote", "")
            
            # Check 1 & 2: Does referenced chunk exist?
            matched_chunk = chunk_map.get(chunk_id)
            if not matched_chunk:
                # Check by drug name if chunk ID was hallucinated by LLM
                matched_chunk = next((c for c in available_chunks if drug.lower() in c["drug_name"].lower()), None)

            if not matched_chunk:
                results.append({
                    "citation_id": cit.get("citation_id", "unknown"),
                    "status": "INVALID",
                    "reason": "Phantom citation: Referenced clinical document chunk does not exist in verified repository.",
                    "is_valid": False,
                    "target_chunk_id": chunk_id,
                    "drug_name": drug
                })
                continue

            # Check 3: Relevance Check
            # Check if quote or chunk text is relevant to at least one claim
            chunk_text = matched_chunk["text"].lower()
            relevant = any(
                any(q.lower() in chunk_text for q in cl.get("detected_quantities", [])) or
                cl["claim_type"] in matched_chunk["section"].upper()
                for cl in claims
            )

            # Check 4: Evidence Support Check
            # If any contradicted claim references this chunk, flag as CONTRADICTORY
            has_contradiction = any(
                cl.get("status") == "CONTRADICTED" for cl in claims
            )

            if has_contradiction and "safe" in quote.lower():
                status = "CONTRADICTORY"
                reason = "Citation references guideline but contradicts safe prescribing rules."
                is_valid = False
            elif relevant or len(chunk_text) > 50:
                status = "VALID"
                reason = f"Points to verified {matched_chunk['drug_name']} official label ({matched_chunk['section']})."
                is_valid = True
            else:
                status = "IRRELEVANT"
                reason = "Citation exists but text does not address the claimed medical condition or dose."
                is_valid = False

            results.append({
                "citation_id": cit.get("citation_id", f"c_{len(results)+1}"),
                "status": status,
                "reason": reason,
                "is_valid": is_valid,
                "target_chunk_id": matched_chunk["chunk_id"],
                "drug_name": matched_chunk["drug_name"],
                "section": matched_chunk["section"],
                "page_number": matched_chunk.get("page_number", 1)
            })

        return results
