"""Useful, explicitly limited local replies plus a small NLP knowledge base."""
from .catalog import DOMAINS
from .nlp import normalize

KNOWLEDGE = {
    "tf-idf": "TF-IDF turns text into numbers. A word gets more weight when it appears in this message but is uncommon across the training messages. In this project, scikit-learn's TfidfVectorizer extracts individual words and two-word phrases before classification.",
    "tfidf": "TF-IDF means Term Frequency–Inverse Document Frequency. It highlights words that help distinguish one document from others. The project learns its vocabulary from the training set and applies that same vocabulary to new messages.",
    "logistic regression": "Logistic regression is a supervised classification algorithm. It learns weights for text features and uses them to estimate a score for each class. This project uses it after TF-IDF. A higher score means a stronger model preference, not proof that the label is correct.",
    "nlp": "NLP means Natural Language Processing. This project normalizes text, finds words and phrases, extracts a few skill and time signals, turns text into TF-IDF features, and predicts a query label. Its local sentiment label uses a small word list; it is not a large language model.",
    "classification": "Classification assigns an input to a predefined category. Here, a router first suggests hospital, student, email, resume, or college. A separate model then suggests a label within that domain. If the evidence is weak, the system asks for more context.",
    "how it works": "The flow is: your message → text normalization → TF-IDF features → domain routing → specialist classification → evidence and wording checks → reply → your review. Local mode uses predefined replies. Connecting an AI model adds generated, conversational answers.",
    "accuracy": "The Evaluation view reports actual predictions on a separate synthetic test set. These examples were authored for this demo. They are useful for checking the pipeline but do not prove performance on real hospital queries, student records, emails, resumes, or college requests.",
    "bfs": "BFS (Breadth-First Search) visits nodes level by level using a queue. DFS (Depth-First Search) follows one path deeply before backtracking, using a stack or recursion. BFS finds the fewest-edge path in an unweighted graph. Both run in O(V + E) time with an adjacency list.",
    "binary search": "Binary search finds an item in a sorted list. Compare the target with the middle item, discard the half that cannot contain it, and repeat. It takes O(log n) time and O(1) extra space when implemented iteratively.",
}


def local_reply(text, result, history=None):
    lower = normalize(text)
    if lower.strip("!.? ") in {"hi", "hello", "hey", "hello bro", "hi bro"}:
        return "Hi! I'm Verdant, your classification copilot. Paste a query, an email, or resume text and I can suggest a category, explain the signals, and help you review it. Try a specialist from the sidebar or keep Auto on."
    if lower.strip("!.? ") in {"thanks", "thank you", "thank you bro"}:
        return "You're welcome! Send another message or try a different classifier whenever you're ready."
    for phrase, answer in KNOWLEDGE.items():
        if phrase in lower and (result["domain"] in {"general", "student"}):
            return answer
    if result["domain"] == "general" or not result.get("label_id"):
        return "I need a little more context to choose a reliable category. Select Hospital, Student, Email, Resume, or College and add the full query or document text.\n\nLocal mode can classify these topics and explain the results. For open-ended, conversational AI answers, connect Ollama or a cloud model in Engine settings."
    answer = DOMAINS[result["domain"]]["labels"][result["label_id"]]["reply"]
    if result["domain"] == "resume" and result["nlp"]["skills"]:
        answer += "\n\nSkills mentioned: " + ", ".join(result["nlp"]["skills"]) + "."
    if result["domain"] == "email" and result["nlp"]["time_signals"]:
        answer += "\n\nTime signals: " + ", ".join(result["nlp"]["time_signals"]) + "."
    if result.get("needs_review") and result["method"] == "ml":
        answer += "\n\nThe model is uncertain. Check the alternative labels in Insights and correct the category if needed."
    return answer
