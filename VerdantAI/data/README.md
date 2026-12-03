# Dataset provenance

`training.json` and `evaluation.json` are independently authored, synthetic English examples created for this educational project. They contain no collected patient, student, applicant, college, or email records. They are not a representative benchmark or a source of institutional facts.

Training is used for the TF-IDF + logistic regression pipelines. The separate evaluation examples are never used in training. A SHA-256 digest of the dataset is reported with each model run. Scores on these small synthetic examples must not be interpreted as production accuracy.

To improve the classifiers, add consented and de-identified real examples, check label balance, remove near duplicates, and keep a genuinely independent evaluation set. Explicitly saved feedback is only included when `python train.py --feedback` is run; changing a label in the UI does not silently train the model.
