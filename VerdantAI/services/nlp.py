"""Small, auditable NLP utilities. No external language-model downloads."""
import re
import unicodedata
from collections import Counter

STOP = set("a an the to for of in on at is are was were be been and or but i we you it this that my our your me with from as by can could should would do does did how what when where please want need have has tell about some any am will not".split())
POSITIVE = set("good great happy excellent helpful thanks thank amazing satisfied love improved congratulations success successful".split())
NEGATIVE = set("bad poor unhappy terrible broken failed failure problem upset disappointed delayed wrong error worried urgent".split())
SKILLS = {
    "Python": ["python"], "SQL": ["sql", "postgresql", "mysql"],
    "Machine learning": ["machine learning", "scikit-learn", "sklearn"],
    "Deep learning": ["deep learning", "pytorch", "tensorflow"],
    "NLP": ["nlp", "natural language processing"], "Pandas": ["pandas"],
    "Power BI": ["power bi", "powerbi"], "Excel": ["excel", "spreadsheets"],
    "Flask": ["flask"], "Django": ["django"], "FastAPI": ["fastapi"],
    "REST APIs": ["rest api", "rest apis", "restful"],
    "JavaScript": ["javascript"], "TypeScript": ["typescript"],
    "React": ["react", "reactjs"], "HTML / CSS": ["html", "css"],
    "Node.js": ["node.js", "nodejs", "node js"], "Docker": ["docker"],
    "Git": ["git", "github"], "Linux": ["linux"], "Wireshark": ["wireshark"],
    "Network security": ["network security", "penetration testing", "vapt"],
    "Java": ["java"], "C++": ["c++"],
}


def normalize(text):
    text = unicodedata.normalize("NFKC", text).replace("\x00", " ")
    return re.sub(r"\s+", " ", text).strip().lower()


def contains(text, phrase):
    return bool(re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text))


def analyze_text(text):
    normalized = normalize(text)
    words = re.findall(r"[\w]+(?:[.+#-][\w+#]+)*", normalized)
    counts = Counter(w for w in words if w not in STOP and len(w) > 2)
    polarity = 0
    cues = []
    for i, word in enumerate(words):
        value = 1 if word in POSITIVE else -1 if word in NEGATIVE else 0
        if value:
            if any(w in {"not", "never", "no"} for w in words[max(0, i - 2):i]):
                value *= -1
            polarity += value
            cues.append(word)
    sentiment = "Positive" if polarity > 0 else "Negative" if polarity < 0 else "Neutral"
    skills = [name for name, variants in SKILLS.items() if any(contains(normalized, item) for item in variants)]
    deadlines = re.findall(r"\b(?:today|tomorrow|tonight|immediately|asap|within\s+\d+\s+(?:hours?|days?)|by\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b", normalized)
    email_count = len(re.findall(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", text))
    return {
        "word_count": len(words), "character_count": len(text),
        "sentence_count": len([s for s in re.split(r"[.!?]+(?:\s|$)", text) if s.strip()]),
        "keywords": [w for w, _ in counts.most_common(8)],
        "sentiment": sentiment, "sentiment_cues": list(dict.fromkeys(cues))[:8],
        "sentiment_method": "Small word list with simple negation; not a trained sentiment model.",
        "skills": skills, "time_signals": list(dict.fromkeys(deadlines)),
        "contact_details_detected": email_count > 0,
        "language": "English classifier; other languages may need human review.",
    }
