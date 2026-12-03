"""Behavioral tests: python -m unittest discover -s tests -v."""
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from docx import Document
from pypdf import PdfWriter

from app import create_app
from services.ai import ProviderError
from services.classifier import ClassifierSuite


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.feedback = str(Path(cls.temp.name) / "feedback.jsonl")
        cls.app = create_app({"TESTING": True, "SECRET_KEY": "test-only-key",
                              "AI_PROVIDER": "local", "OPENAI_API_KEY": "", "OPENAI_MODEL": "",
                              "OLLAMA_MODEL": "", "USE_FEEDBACK": False, "FEEDBACK_PATH": cls.feedback})

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def setUp(self):
        self.client = self.app.test_client()
        page = self.client.get("/")
        self.csrf = re.search(r'name="csrf-token" content="([^"]+)"', page.get_data(as_text=True)).group(1)
        self.headers = {"X-CSRF-Token": self.csrf}

    def post(self, route, data):
        return self.client.post(route, json=data, headers=self.headers)

    def events(self, response):
        output = []
        for frame in response.get_data(as_text=True).strip().split("\n\n"):
            if frame:
                lines = frame.split("\n")
                kind = next(line[6:].strip() for line in lines if line.startswith("event:"))
                payload = json.loads(next(line[5:].strip() for line in lines if line.startswith("data:")))
                output.append((kind, payload))
        return output

    def test_home_and_static_assets(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        for name in ["css/style.css", "js/app.js", "icons/sprite.svg", "icons/logo.svg"]:
            with self.subTest(name=name):
                response = self.client.get("/static/" + name)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_missing_csrf_is_rejected(self):
        self.assertEqual(self.client.post("/api/classify", json={"message": "hello"}).status_code, 403)

    def test_foreign_origin_is_rejected(self):
        response = self.client.post("/api/classify", json={"message": "hello"}, headers={**self.headers, "Origin": "https://foreign.example"})
        self.assertEqual(response.status_code, 403)

    def test_valid_input_and_all_five_automatic_routes(self):
        examples = [
            ("hospital", "appointment", "I want to book a doctor appointment for Monday."),
            ("student", "study", "Explain BFS and DFS in simple words for my exam."),
            ("email", "critical", "Urgent: production is down and customers cannot log in. Please respond immediately."),
            ("resume", "data", "Resume: Python, pandas, SQL, Power BI; built sales dashboards and analyzed business data."),
            ("college", "admissions", "What documents are needed for college admission to BTech?"),
        ]
        for domain, label, text in examples:
            with self.subTest(domain=domain):
                response = self.post("/api/classify", {"message": text, "mode": "auto"})
                self.assertEqual(response.status_code, 200)
                result = response.get_json()
                self.assertEqual(result["domain"], domain)
                self.assertEqual(result["label_id"], label)
                self.assertFalse(result["verified_by_user"])
                self.assertEqual(result["fact_check"], "No external facts checked")

    def test_unknown_text_abstains_in_auto_and_manual(self):
        for mode in ["auto", "hospital", "student", "email", "resume", "college"]:
            with self.subTest(mode=mode):
                result = self.post("/api/classify", {"message": "zqxv plmn zzzxxx", "mode": mode}).get_json()
                self.assertEqual(result["method"], "abstained")
                self.assertIsNone(result["score"])

    def test_invalid_inputs_are_client_errors(self):
        inputs = [{}, {"message": "   "}, {"message": ["not text"]}, {"message": "a" * 20001},
                  {"message": "hello", "mode": "invalid"}, {"message": "hello", "mode": []},
                  {"message": "hello", "mode": {}}]
        for data in inputs:
            with self.subTest(data=str(data)[:70]):
                self.assertEqual(self.post("/api/classify", data).status_code, 400)

    def test_emergency_rule_is_explicit_not_a_diagnosis(self):
        result = self.post("/api/classify", {"message": "A person is unconscious and unresponsive.", "mode": "hospital"}).get_json()
        self.assertEqual(result["label_id"], "emergency")
        self.assertEqual(result["method"], "rule")
        self.assertIsNone(result["score"])
        self.assertTrue(result["needs_review"])

    def test_concept_question_is_routed_to_learning_not_a_resume(self):
        result = self.post("/api/classify", {"message": "Explain NLP classification processing.", "mode": "auto"}).get_json()
        self.assertEqual(result["domain"], "student")
        self.assertEqual(result["label_id"], "study")
        self.assertEqual(result["domain_method"], "explicit-learning-intent")

    def test_simple_negated_or_resolved_alert_does_not_trigger_rule(self):
        for text in ["There is no data breach; sharing our routine meeting update.", "The server down incident is resolved. Here are our meeting notes."]:
            result = self.post("/api/classify", {"message": text, "mode": "email"}).get_json()
            self.assertNotEqual(result["method"], "rule")

    def test_no_emergency_rule_for_negated_hospital_symptom(self):
        result = self.post("/api/classify", {"message": "The patient is not unconscious. Please book a doctor appointment.", "mode": "hospital"}).get_json()
        self.assertNotEqual(result["method"], "rule")

    def test_local_chat_is_real_sse_and_complete(self):
        response = self.post("/api/chat", {"message": "Explain BFS and DFS in simple words for my exam.", "provider": "local"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("text/event-stream", response.content_type)
        events = self.events(response)
        self.assertEqual(events[0][0], "analysis")
        self.assertEqual(events[-1][0], "done")
        answer = "".join(payload["text"] for kind, payload in events if kind == "token")
        self.assertIn("queue", answer)
        self.assertIn("O(V + E)", answer)
        self.assertEqual(events[-1][1]["provider"], "local")

    def test_cloud_cannot_receive_text_without_opt_in(self):
        with patch("app.stream_ai") as provider:
            response = self.post("/api/chat", {"message": "hello", "provider": "openai", "allow_cloud": False})
            self.assertEqual(response.status_code, 400)
            provider.assert_not_called()

    def test_unconfigured_ai_falls_back_transparently(self):
        response = self.post("/api/chat", {"message": "hello", "provider": "openai", "allow_cloud": True})
        events = self.events(response)
        self.assertTrue(any(kind == "notice" for kind, _ in events))
        self.assertEqual(events[-1][1]["provider"], "local")

    def test_provider_stream_contract_without_external_requests(self):
        with patch("app.stream_ai", return_value=iter(["Hello ", "there."])):
            events = self.events(self.post("/api/chat", {"message": "hello", "provider": "ollama", "history": []}))
        self.assertEqual("".join(payload["text"] for kind, payload in events if kind == "token"), "Hello there.")
        self.assertEqual(events[-1][1]["provider"], "ollama")

    def test_partial_provider_failure_does_not_append_local_reply(self):
        def partial(*_, **__):
            yield "A partial answer."
            raise ProviderError("Interrupted for test.")
        with patch("app.stream_ai", side_effect=partial):
            events = self.events(self.post("/api/chat", {"message": "hello", "provider": "ollama"}))
        self.assertEqual("".join(payload["text"] for kind, payload in events if kind == "token"), "A partial answer.")
        self.assertTrue(events[-1][1]["interrupted"])

    def test_upload_text_and_html_like_text_stay_data(self):
        text = '<script>alert("x")</script> Resume: Python SQL Power BI'
        response = self.client.post("/api/upload", data={"file": (io.BytesIO(text.encode()), "resume.txt")}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["text"], text)

    def test_docx_extraction_includes_text_and_tables(self):
        doc = Document(); doc.add_paragraph("Resume: Flask backend developer.")
        doc.add_table(rows=1, cols=1).cell(0, 0).text = "PostgreSQL REST APIs"
        stream = io.BytesIO(); doc.save(stream); stream.seek(0)
        response = self.client.post("/api/upload", data={"file": (stream, "resume.docx")}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertIn("PostgreSQL", response.get_json()["text"])

    def test_unreadable_or_unsupported_uploads_return_helpful_errors(self):
        for name, content in [("image.png", b"abc"), ("fake.pdf", b"not a PDF"), ("empty.txt", b""), ("binary.txt", b"a\x00b"), ("broken.docx", b"invalid")]:
            with self.subTest(name=name):
                response = self.client.post("/api/upload", data={"file": (io.BytesIO(content), name)}, headers=self.headers)
                self.assertEqual(response.status_code, 400)
                self.assertIn("error", response.get_json())

    def test_pdf_without_text_reports_ocr_requirement(self):
        writer = PdfWriter(); writer.add_blank_page(width=300, height=400); stream = io.BytesIO(); writer.write(stream); stream.seek(0)
        response = self.client.post("/api/upload", data={"file": (stream, "scan.pdf")}, headers=self.headers)
        self.assertEqual(response.status_code, 400)
        self.assertIn("OCR", response.get_json()["error"])

    def test_upload_length_is_explicitly_truncated(self):
        response = self.client.post("/api/upload", data={"file": (io.BytesIO(b"word " * 5000), "long.txt")}, headers=self.headers)
        data = response.get_json()
        self.assertTrue(data["truncated"])
        self.assertEqual(len(data["text"]), 20000)

    def test_file_size_limit(self):
        response = self.client.post("/api/upload", data={"file": (io.BytesIO(b"a" * (5 * 1024 * 1024 + 1)), "big.txt")}, headers=self.headers)
        self.assertEqual(response.status_code, 400)

    def test_review_saves_no_message_text_without_training_consent(self):
        response = self.post("/api/review", {"domain": "email", "label": "normal", "text": "private message", "use_for_training": False})
        self.assertEqual(response.status_code, 200)
        last = json.loads(Path(self.feedback).read_text().splitlines()[-1])
        self.assertNotIn("text", last)
        self.assertEqual(response.get_json()["verification"], "Reviewed by you")

    def test_training_example_requires_explicit_consent_and_valid_label(self):
        response = self.post("/api/review", {"domain": "email", "label": "high", "text": "Please reply before tomorrow's deadline.", "use_for_training": True})
        self.assertEqual(response.status_code, 200)
        last = json.loads(Path(self.feedback).read_text().splitlines()[-1])
        self.assertIn("text", last)
        self.assertTrue(last["use_for_training"])
        self.assertEqual(self.post("/api/review", {"domain": "email", "label": "invented"}).status_code, 400)
        self.assertEqual(self.post("/api/review", {"domain": [], "label": []}).status_code, 400)

    def test_evaluation_does_not_use_training_rows(self):
        suite = self.app.extensions["classifiers"]
        evaluation = self.client.get("/api/evaluation").get_json()
        train = {row["text"] for row in suite.rows}
        tests = json.loads((Path(__file__).parents[1] / "data/evaluation.json").read_text())["examples"]
        self.assertTrue(train.isdisjoint(row["text"] for row in tests))
        self.assertEqual(evaluation["evaluation_samples"], len(tests))
        self.assertEqual(len(evaluation["domains"]), 5)

    def test_status_does_not_reveal_api_keys(self):
        self.app.config["OPENAI_API_KEY"] = "test-secret-do-not-expose"
        try:
            text = self.client.get("/api/status").get_data(as_text=True)
            self.assertNotIn("test-secret-do-not-expose", text)
        finally:
            self.app.config["OPENAI_API_KEY"] = ""

    def test_browser_security_headers(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertIn("script-src 'self'", response.headers["Content-Security-Policy"])


if __name__ == "__main__":
    unittest.main()
