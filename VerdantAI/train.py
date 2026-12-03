"""Evaluate the actual models and optionally include consented feedback."""
import argparse
import json
from pathlib import Path

from services.classifier import ClassifierSuite

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train and evaluate Verdant's local classifiers.")
    parser.add_argument("--feedback", action="store_true", help="Include examples explicitly saved for training.")
    arguments = parser.parse_args()
    root = Path(__file__).resolve().parent
    suite = ClassifierSuite(root / "instance/feedback.jsonl" if arguments.feedback else None)
    metrics = suite.evaluate()
    target = root / "instance/evaluation.json"
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print("Model:", suite.version)
    print("Training examples:", metrics["training_samples"], "| Separate test examples:", metrics["evaluation_samples"])
    for row in metrics["domains"]:
        print(f"{row['name']:22} Accuracy: {row['accuracy']:.1%}   Macro F1: {row['macro_f1']:.3f}   Test samples: {row['evaluation_samples']}")
    print("Router accuracy:", f"{metrics['router_accuracy']:.1%}")
    print(metrics["caveat"])
    print("Report:", target)
    if arguments.feedback:
        print("To use these examples in the app, set USE_FEEDBACK=true in .env and restart.")
