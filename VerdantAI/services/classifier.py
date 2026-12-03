"""Five independently trained intent classifiers and an automatic domain router."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import Pipeline

from .catalog import DOMAINS
from .nlp import analyze_text, contains, normalize

ROOT = Path(__file__).resolve().parents[1]


def pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=normalize, ngram_range=(1, 2),
                                  sublinear_tf=True, max_features=14000)),
        ("classifier", LogisticRegression(C=7.0, max_iter=1200,
                                           class_weight="balanced", random_state=42)),
    ])


def asserted(text, phrase):
    """Conservative word-window check for simple negated/resolved alert phrases."""
    import re
    for match in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text):
        prefix = re.findall(r"\b\w+\b", text[max(0, match.start() - 65):match.start()])[-5:]
        suffix = re.findall(r"\b\w+\b", text[match.end():match.end() + 50])[:5]
        suppress = {"no", "not", "never", "resolved", "restored", "fixed", "ended", "false"}
        if not suppress.intersection(prefix) and not {"resolved", "restored", "fixed", "ended"}.intersection(suffix):
            return True
    return False


def routing_rule(domain, text):
    if domain == "student" and learning_intent(text):
        return "study", ["request to explain a technical topic"]
    if domain == "hospital":
        phrases = ["unconscious", "unresponsive", "cannot breathe", "difficulty breathing",
                   "heavy bleeding", "severe bleeding", "collapsed", "ambulance now"]
        matched = [phrase for phrase in phrases if asserted(text, phrase)]
        if matched:
            return "emergency", matched
    if domain == "email":
        spam = ["bank password", "share your otp", "sharing your otp", "guaranteed cash",
                "lottery", "card pin", "login credentials", "guaranteed prize"]
        matched = [phrase for phrase in spam if asserted(text, phrase)]
        if matched:
            return "spam", matched
        critical = ["production is down", "production down", "server is down", "server down",
                    "data breach", "ransomware", "security breach", "system outage", "service outage"]
        matched = [phrase for phrase in critical if asserted(text, phrase)]
        if matched:
            return "critical", matched
    return None, []


def learning_intent(text):
    import re
    asks_to_learn = bool(re.search(r"\b(?:explain|teach|understand|what is|what are|how does|how do|help me learn)\b", text))
    topics = ["nlp", "natural language processing", "tf-idf", "tfidf", "logistic regression",
              "machine learning", "bfs", "dfs", "binary search", "operating systems", "classification"]
    return asks_to_learn and any(contains(text, topic) for topic in topics) and not contains(text, "resume")


class ClassifierSuite:
    def __init__(self, feedback_path=None):
        train_bytes = (ROOT / "data/training.json").read_bytes()
        self.rows = json.loads(train_bytes)["examples"]
        self.feedback_count = 0
        self.fingerprint = hashlib.sha256(train_bytes).hexdigest()[:12]
        if feedback_path and Path(feedback_path).exists():
            with Path(feedback_path).open(encoding="utf-8") as source:
                for line in source:
                    try:
                        row = json.loads(line)
                        if row.get("use_for_training") and row.get("domain") in DOMAINS and row.get("label") in DOMAINS[row["domain"]]["labels"] and isinstance(row.get("text"), str) and row["text"].strip():
                            self.rows.append({k: row[k] for k in ["domain", "label", "text"]})
                            self.feedback_count += 1
                    except (ValueError, KeyError):
                        continue
            self.fingerprint = hashlib.sha256(json.dumps(self.rows, sort_keys=True).encode()).hexdigest()[:12]
        self.models = {}
        for domain in DOMAINS:
            examples = [r for r in self.rows if r["domain"] == domain]
            self.models[domain] = pipeline().fit([r["text"] for r in examples], [r["label"] for r in examples])
        self.router = pipeline().fit([r["text"] for r in self.rows], [r["domain"] for r in self.rows])
        self.version = "tfidf-lr-" + self.fingerprint

    @staticmethod
    def ranked(model, text, names):
        values = model.predict_proba([text])[0]
        order = np.argsort(values)[::-1]
        return [{"id": str(model.classes_[i]), "name": names[str(model.classes_[i])],
                 "score": round(float(values[i]), 4)} for i in order]

    @staticmethod
    def evidence(model, text, label):
        vector = model.named_steps["tfidf"].transform([text])
        names = model.named_steps["tfidf"].get_feature_names_out()
        lr = model.named_steps["classifier"]
        label_idx = list(lr.classes_).index(label)
        weights = lr.coef_[label_idx]
        contributions = [(str(names[index]), float(weights[index] * value))
                         for index, value in zip(vector.indices, vector.data)
                         if weights[index] > 0]
        contributions.sort(key=lambda row: row[1], reverse=True)
        return [{"term": term, "weight": round(weight, 4)} for term, weight in contributions[:8]]

    def classify(self, text, mode="auto"):
        nlp = analyze_text(text)
        route_scores = self.ranked(self.router, text, {key: value["name"] for key, value in DOMAINS.items()})
        route_vector = self.router.named_steps["tfidf"].transform([text])
        auto_uncertain = route_vector.nnz < 2 or route_scores[0]["score"] < 0.42 or route_scores[0]["score"] - route_scores[1]["score"] < 0.10
        domain = route_scores[0]["id"] if mode == "auto" else mode
        domain_method = "automatic-ml" if mode == "auto" else "manual"
        if mode == "auto" and learning_intent(normalize(text)):
            domain, auto_uncertain, domain_method = "student", False, "explicit-learning-intent"
        result = {
            "domain": domain, "mode": mode, "domain_scores": route_scores, "domain_method": domain_method,
            "domain_name": DOMAINS[domain]["name"], "nlp": nlp,
            "model_version": self.version, "source": "Synthetic demonstration dataset",
            "fact_check": "No external facts checked", "verified_by_user": False,
            "limitations": ["Model scores are uncalibrated estimates, not guaranteed accuracy.",
                            "Routing and wording checks do not verify claims, identities, or documents."],
        }
        model = self.models[domain]
        labels = DOMAINS[domain]["labels"]
        scores = self.ranked(model, text, {key: value["name"] for key, value in labels.items()})
        vector = model.named_steps["tfidf"].transform([text])
        label = scores[0]["id"]
        rule_label, rule_signals = routing_rule(domain, normalize(text))
        if rule_label:
            label = rule_label
            if mode == "auto":
                auto_uncertain = False
        unsupported = vector.nnz < 2 or scores[0]["score"] < 0.25
        if (mode == "auto" and auto_uncertain) or (unsupported and not rule_label):
            result.update({"domain": "general", "domain_name": "General conversation" if mode == "auto" else DOMAINS[domain]["name"],
                           "suggested_domain": domain, "suggested_label": scores[0]["name"],
                           "label": "Needs more context", "label_id": None, "score": None,
                           "method": "abstained", "scores": [], "evidence": [], "rule_signals": [],
                           "needs_review": True, "action": "Choose a classifier or add more details.",
                           "verification": "More context needed"})
            return result
        score = next(item["score"] for item in scores if item["id"] == label)
        context_caution = domain in {"email", "hospital"} and any(contains(normalize(text), phrase) for phrase in ["no", "not", "never", "resolved", "restored", "fixed"])
        needs_review = bool(rule_label) or context_caution or score < 0.55 or scores[0]["score"] - scores[1]["score"] < 0.12
        if context_caution:
            result["limitations"].append("Negation or resolved-status wording was detected; check how it changes the request.")
        result.update({"label": labels[label]["name"], "label_id": label,
                       "score": score if not rule_label else None, "method": "rule" if rule_label else "ml",
                       "model_prediction": scores[0]["name"], "scores": scores,
                       "evidence": self.evidence(model, text, label), "rule_signals": rule_signals,
                       "needs_review": needs_review, "action": labels[label]["action"],
                       "verification": "Review suggested" if needs_review else "Ready for your review"})
        return result

    def evaluate(self):
        rows = json.loads((ROOT / "data/evaluation.json").read_text(encoding="utf-8"))["examples"]
        eval_hash = hashlib.sha256((ROOT / "data/evaluation.json").read_bytes()).hexdigest()[:12]
        results = []
        for domain, model in self.models.items():
            examples = [r for r in rows if r["domain"] == domain]
            truth = [r["label"] for r in examples]
            predicted = model.predict([r["text"] for r in examples])
            report = classification_report(truth, predicted, output_dict=True, zero_division=0)
            results.append({"id": domain, "name": DOMAINS[domain]["name"],
                            "training_samples": sum(r["domain"] == domain for r in self.rows),
                            "evaluation_samples": len(examples),
                            "accuracy": round(float(accuracy_score(truth, predicted)), 4),
                            "macro_f1": round(float(f1_score(truth, predicted, average="macro")), 4),
                            "report": report})
        routing_pred = self.router.predict([r["text"] for r in rows])
        return {"model_version": self.version, "evaluated_at": datetime.now(timezone.utc).isoformat(),
                "training_samples": len(self.rows), "evaluation_samples": len(rows),
                "feedback_samples": self.feedback_count, "evaluation_digest": eval_hash,
                "router_accuracy": round(float(accuracy_score([r["domain"] for r in rows], routing_pred)), 4),
                "domains": results, "scope": "Raw ML predictions on 84 separate, synthetic English examples. Rules and abstention are not counted in these accuracy scores.",
                "caveat": "Educational demonstration only. This small synthetic set does not establish real-world accuracy."}
