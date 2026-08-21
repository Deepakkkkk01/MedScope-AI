import unittest
import asyncio
from fastapi.testclient import TestClient
from backend.app.main import app

class TestPipelineE2E(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        """Verify /api/health returns healthy status."""
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["medcpt_status"], "ready")

    def test_out_of_domain_query_rejection(self):
        """Requirement 4: Out-of-domain queries are rejected cleanly before PubMed execution."""
        payload = {
            "query": "What is the capital of France?",
            "max_results": 20,
            "top_k_rerank": 10
        }
        resp = self.client.post("/api/search", json=payload)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data["is_biomedical_scope"])
        self.assertEqual(data["evidence_sufficiency"], "INSUFFICIENT")
        self.assertIn("Out of Scope", data["summary_markdown"])
        self.assertEqual(len(data["articles"]), 0)

    def test_sample_queries_endpoint(self):
        """Verify /api/sample-queries returns clinical questions."""
        resp = self.client.get("/api/sample-queries")
        self.assertEqual(resp.status_code, 200)
        queries = resp.json()
        self.assertGreater(len(queries), 0)
        self.assertIn("query", queries[0])

if __name__ == "__main__":
    unittest.main()
