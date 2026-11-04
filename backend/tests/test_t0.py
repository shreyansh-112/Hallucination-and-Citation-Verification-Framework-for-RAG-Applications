import os
import sys
import unittest
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app
from app.services.llm.client import LLMClient

class TestPhase0Setup(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_t01_health_check(self):
        """T0.1 'Done when': GET /health returns 200 and {'status': 'ok'}"""
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ok"})

    def test_t02_llm_client_and_disk_cache(self):
        """T0.2 'Done when': a smoke-test prompt returns and is cached."""
        test_cache_dir = backend_dir / ".cache" / "test_llm"
        llm = LLMClient(cache_dir=str(test_cache_dir))
        
        prompt = "What is the pediatric dose of Paracetamol?"
        # First call: should generate and cache
        res1 = llm.generate(prompt)
        self.assertIn("content", res1)
        self.assertFalse(res1["cached"])
        
        # Second call with same prompt: MUST be a cache hit
        res2 = llm.generate(prompt)
        self.assertEqual(res1["content"], res2["content"])
        self.assertTrue(res2["cached"])

    def test_t02_corpus_files_exist(self):
        """Check that official labels and SOURCES.md exist"""
        root_dir = backend_dir.parent
        sources_md = root_dir / "data" / "SOURCES.md"
        self.assertTrue(sources_md.exists(), "data/SOURCES.md must exist")
        
        docs_dir = root_dir / "data" / "medical_documents"
        self.assertTrue((docs_dir / "paracetamol_fda_label.txt").exists())
        self.assertTrue((docs_dir / "ibuprofen_fda_label.txt").exists())
        self.assertTrue((docs_dir / "amoxicillin_fda_label.txt").exists())

if __name__ == "__main__":
    unittest.main()
