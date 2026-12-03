"""Run with `python app.py`. Open http://127.0.0.1:5000."""
import hmac
import json
import logging
import os
import secrets
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request, session, stream_with_context
from werkzeug.exceptions import HTTPException, RequestEntityTooLarge

from services.ai import ProviderError, provider_status, stream_ai
from services.catalog import DOMAINS, public_catalog
from services.classifier import ClassifierSuite
from services.files import MAX_TEXT, extract_upload
from services.responder import local_reply

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
log = logging.getLogger(__name__)


def create_app(test_config=None):
    app = Flask(__name__, instance_path=str(ROOT / "instance"))
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        MAX_CONTENT_LENGTH=6 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict",
        SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        AI_PROVIDER=os.getenv("AI_PROVIDER", "local").lower(),
        OPENAI_API_KEY=os.getenv("OPENAI_API_KEY", ""), OPENAI_MODEL=os.getenv("OPENAI_MODEL", ""),
        OLLAMA_MODEL=os.getenv("OLLAMA_MODEL", ""),
        OLLAMA_BASE_URL=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        AI_TIMEOUT=45,
        FEEDBACK_PATH=str(ROOT / "instance/feedback.jsonl"),
        USE_FEEDBACK=os.getenv("USE_FEEDBACK", "false").lower() == "true",
    )
    try:
        app.config["AI_TIMEOUT"] = max(5, min(120, int(os.getenv("AI_TIMEOUT", "45"))))
    except ValueError:
        pass
    if test_config:
        app.config.update(test_config)
    if app.config["AI_PROVIDER"] not in {"local", "ollama", "openai"}:
        app.config["AI_PROVIDER"] = "local"
    ollama_url = urlparse(app.config["OLLAMA_BASE_URL"])
    if ollama_url.scheme not in {"http", "https"} or ollama_url.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("OLLAMA_BASE_URL must point to localhost or 127.0.0.1.")
    suite = ClassifierSuite(app.config["FEEDBACK_PATH"] if app.config["USE_FEEDBACK"] else None)
    app.extensions["classifiers"] = suite
    metrics = suite.evaluate()
    feedback_lock = threading.Lock()
    rate_lock = threading.Lock()
    requests_by_session = defaultdict(deque)

    @app.before_request
    def guard():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        if request.method == "POST" and request.path.startswith("/api/"):
            supplied = request.headers.get("X-CSRF-Token", "")
            if not hmac.compare_digest(supplied.encode("utf-8"), session["csrf"].encode("utf-8")):
                return jsonify(error="The page session expired. Refresh the page and try again."), 403
            origin = request.headers.get("Origin")
            if origin and urlparse(origin).netloc != request.host:
                return jsonify(error="This request must come from this app."), 403
            now = time.monotonic()
            with rate_lock:
                queue = requests_by_session[session["csrf"]]
                while queue and queue[0] < now - 60:
                    queue.popleft()
                if len(queue) >= 30:
                    return jsonify(error="Too many requests. Wait a minute and try again."), 429
                queue.append(now)
                if len(requests_by_session) > 1000:
                    stale = [key for key, values in requests_by_session.items() if not values or values[-1] < now - 60]
                    for key in stale:
                        requests_by_session.pop(key, None)

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        if request.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/")
    def index():
        return render_template("index.html", csrf_token=session["csrf"])

    @app.get("/api/status")
    def status():
        return jsonify(ok=True, name="Verdant AI", providers=provider_status(app.config),
                       classifiers=public_catalog(), model_version=suite.version,
                       training_samples=len(suite.rows), max_characters=MAX_TEXT)

    @app.get("/api/evaluation")
    def evaluation():
        return jsonify(metrics)

    def message_body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return None, (jsonify(error="Send a JSON object."), 400)
        text = data.get("message")
        if not isinstance(text, str) or not text.strip():
            return None, (jsonify(error="Write a message before sending."), 400)
        if len(text) > MAX_TEXT:
            return None, (jsonify(error="Keep the message under 20,000 characters."), 400)
        mode = data.get("mode", "auto")
        if not isinstance(mode, str) or mode not in {"auto", *DOMAINS}:
            return None, (jsonify(error="Choose a supported classifier."), 400)
        data["message"] = text.strip()
        return data, None

    @app.post("/api/classify")
    def classify():
        data, error = message_body()
        if error:
            return error
        return jsonify(suite.classify(data["message"], data.get("mode", "auto")))

    @app.post("/api/chat")
    def chat():
        data, error = message_body()
        if error:
            return error
        provider = data.get("provider", app.config["AI_PROVIDER"])
        if not isinstance(provider, str) or provider not in {"local", "ollama", "openai"}:
            return jsonify(error="Choose a supported reply engine."), 400
        if provider == "openai" and data.get("allow_cloud") is not True:
            return jsonify(error="Allow cloud AI for this message or select Local mode."), 400
        history = data.get("history", [])
        if not isinstance(history, list) or len(history) > 50:
            return jsonify(error="The chat context is invalid. Start a new conversation."), 400
        text = data["message"]
        start = time.monotonic()
        result = suite.classify(text, data.get("mode", "auto"))
        config = dict(app.config)

        def event(kind, payload):
            return "event: " + kind + "\ndata: " + json.dumps(payload, ensure_ascii=False) + "\n\n"

        @stream_with_context
        def generate():
            yield event("analysis", result)
            produced = False
            actual_provider = provider
            if provider != "local":
                try:
                    for chunk in stream_ai(provider, text, history, result, config):
                        produced = True
                        yield event("token", {"text": chunk})
                except ProviderError as failure:
                    yield event("notice", {"message": str(failure), "partial": produced})
                    if produced:
                        yield event("done", {"provider": provider, "interrupted": True, "elapsed_ms": round((time.monotonic() - start) * 1000)})
                        return
                    actual_provider = "local"
            if not produced:
                answer = local_reply(text, result, history)
                for position in range(0, len(answer), 64):
                    yield event("token", {"text": answer[position:position + 64]})
            yield event("done", {"provider": actual_provider, "elapsed_ms": round((time.monotonic() - start) * 1000), "interrupted": False})

        return Response(generate(), mimetype="text/event-stream", headers={"X-Accel-Buffering": "no", "Cache-Control": "no-cache"})

    @app.post("/api/upload")
    def upload():
        file = request.files.get("file")
        if file is None:
            return jsonify(error="Select a document to upload."), 400
        try:
            return jsonify(extract_upload(file))
        except ValueError as error:
            return jsonify(error=str(error)), 400

    @app.post("/api/review")
    def review():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Invalid review."), 400
        domain, label = data.get("domain"), data.get("label")
        if not isinstance(domain, str) or not isinstance(label, str) or domain not in DOMAINS or label not in DOMAINS[domain]["labels"]:
            return jsonify(error="Choose a valid category to review."), 400
        use_for_training = data.get("use_for_training") is True
        text = data.get("text", "")
        if not isinstance(text, str) or len(text) > MAX_TEXT or (use_for_training and not text.strip()):
            return jsonify(error="A valid message is required to save a training example."), 400
        record = {"review_id": secrets.token_hex(8), "domain": domain, "label": label,
                  "use_for_training": use_for_training, "model_version": suite.version,
                  "time": datetime.now(timezone.utc).isoformat()}
        if use_for_training:
            record["text"] = text
        try:
            feedback_path = Path(app.config["FEEDBACK_PATH"])
            feedback_path.parent.mkdir(parents=True, exist_ok=True)
            with feedback_lock, feedback_path.open("a", encoding="utf-8") as target:
                target.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            return jsonify(error="The review could not be saved. Check write access to the instance folder."), 500
        return jsonify(ok=True, label=DOMAINS[domain]["labels"][label]["name"], label_id=label,
                       verification="Reviewed by you", training_saved=use_for_training,
                       notice="Saved. Retraining happens only when you explicitly run train.py with feedback." if use_for_training else "Review saved without message text.")

    @app.errorhandler(RequestEntityTooLarge)
    def too_large(_):
        return jsonify(error="The upload is too large. Choose a file under 5 MB."), 413

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    @app.errorhandler(Exception)
    def unexpected(error):
        log.error("Request failed (%s)", type(error).__name__)
        return jsonify(error="The app could not complete that request. Try again."), 500

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    print("\n  Verdant AI — http://127.0.0.1:" + str(port) + "\n  Press Ctrl+C to stop.\n")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
