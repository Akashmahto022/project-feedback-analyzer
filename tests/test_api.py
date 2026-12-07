import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient
from google.genai import errors

from api import app


class AnalyzeApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_analyze_returns_structured_result(self) -> None:
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            with patch("api.genai.Client") as client_class:
                client_class.return_value.__enter__.return_value.models.generate_content.return_value = (
                    SimpleNamespace(parsed={"label": "positive", "score": 5, "theme": "service"})
                )
                response = self.client.post("/analyze", json={"text": " Great service "})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"label": "positive", "score": 5, "theme": "service"})
        request = client_class.return_value.__enter__.return_value.models.generate_content.call_args
        self.assertIn("Great service", request.kwargs["contents"])

    def test_blank_review_is_rejected(self) -> None:
        response = self.client.post("/analyze", json={"text": "   "})
        self.assertEqual(response.status_code, 422)

    def test_missing_api_key_returns_service_unavailable(self) -> None:
        with patch.dict("os.environ", {}, clear=True):
            response = self.client.post("/analyze", json={"text": "Good coffee"})
        self.assertEqual(response.status_code, 503)

    def test_temporary_gemini_failure_is_retried(self) -> None:
        busy = errors.ServerError(503, {"error": {"message": "High demand"}})
        result = SimpleNamespace(parsed={"label": "positive", "score": 5, "theme": "coffee"})
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            with patch("api.genai.Client") as client_class, patch("api.time.sleep") as sleep:
                generate = client_class.return_value.__enter__.return_value.models.generate_content
                generate.side_effect = [busy, result]
                response = self.client.post("/analyze", json={"text": "Great coffee"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(generate.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_persistent_gemini_busy_error_is_explained(self) -> None:
        busy = errors.ServerError(503, {"error": {"message": "High demand"}})
        with patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
            with patch("api.genai.Client") as client_class, patch("api.time.sleep"):
                generate = client_class.return_value.__enter__.return_value.models.generate_content
                generate.side_effect = busy
                response = self.client.post("/analyze", json={"text": "Great coffee"})

        self.assertEqual(response.status_code, 503)
        self.assertIn("temporarily busy", response.json()["detail"])
        self.assertEqual(generate.call_count, 3)


if __name__ == "__main__":
    unittest.main()
