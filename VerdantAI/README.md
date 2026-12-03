# Verdant AI — Clarity, naturally.

A complete Python Flask chatbot workspace with five NLP classifiers, a forest-glass UI, subtle CSS 3D animation, mobile layouts, explainable results, and optional conversational AI.

**Start here on Windows:** extract the entire ZIP, open the `VerdantAI` folder, and double-click **`START_WINDOWS.bat`**. After setup, open **http://127.0.0.1:5000**. Keep the server window open.

The default Local mode works without an AI key. It is a real trained text classifier with predefined guidance and a small knowledge base. Open-ended ChatGPT-style generation requires a configured Ollama model or OpenAI API account. This project does not claim to outperform ChatGPT, Claude, or Gemini.

## What you get

| Specialist | What it classifies | Categories |
|---|---|---|
| Hospital queries | Hospital service requests | Appointments, billing/insurance, lab reports, pharmacy, services, possible emergency |
| Student support | Student questions and requests | Study help, assignments/projects, exams/results, attendance/leave, careers/skills |
| Email priority | The wording and likely priority of an email | Critical, high, normal, low, possible spam |
| Resume roles | Role families suggested by skills and projects | ML/AI, data analytics, backend, frontend, cybersecurity, full-stack, general/early-career |
| College queries | College inquiry topics | Admissions, fees/scholarships, courses, placements, campus/hostel |

Student and college classifiers categorize **queries**, not people's ability or institution quality. Resume roles are text-based suggestions, not hiring decisions. Hospital mode routes queries and does not diagnose symptoms or provide reliable medical triage. Email priority does not authenticate the sender.

- Auto routing or a manually chosen specialist.
- Streaming replies with stop controls and transparent provider fallback.
- PDF, DOCX, TXT, MD, and EML text extraction, up to 5 MB.
- Insights: suggested category, model score, alternative labels, evidence, skills, time signals, and simple sentiment.
- Human label confirmation/correction, with optional consent to save text for retraining.
- Classifier lab: compare all five models on the same text.
- Actual evaluation on a separate synthetic dataset, with exportable results.
- New chats, searchable recent chats, conversation export, optional browser persistence.
- Forest and light Mist themes, keyboard shortcuts, and reduced-motion support.
- Self-contained front end. No UI CDN, npm build, database server, or language-model download is required for Local mode.

## Manual installation on Windows / VS Code

Use Python 3.11 or newer. The delivered build was tested with **Python 3.12.14**. If a package wheel is unavailable for your Python version, use Python 3.12 or 3.13 in a fresh virtual environment.

Extract the ZIP to a simple path such as `C:\VerdantAI`. Make sure the folder you open directly contains **both `app.py` and `requirements.txt`**. A ZIP extractor may create an additional outer folder; open the actual `VerdantAI` project folder.

Open that folder in VS Code. In its PowerShell terminal:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Then visit **http://127.0.0.1:5000**. These commands do not require activating the virtual environment, so they avoid PowerShell activation-policy issues. The first package installation needs internet access. Once installed, Local mode can run offline.

On macOS or Linux:

```bash
bash start.sh
```

If port 5000 is already in use, copy `.env.example` to `.env`, set `PORT=5001`, and open http://127.0.0.1:5001.

## Connect real conversational AI

Both connections are optional. The five classification models continue to run locally regardless of the reply engine.

### Ollama — local language model

1. Install [Ollama](https://ollama.com/), install a model suited to your computer, and keep the Ollama service running.
2. Run `ollama list` to find the exact installed model name. No model is bundled with this project.
3. Copy `.env.example` to `.env` and set:

```dotenv
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=your-installed-model-name
AI_TIMEOUT=90
```

4. Replace the placeholder with the exact model name, restart Flask, then choose **Ollama** under **Engine & preferences**. A first response can take longer while the model loads.

The default Ollama endpoint is on your computer. For this project, the configured host is restricted to localhost. The integration uses the documented [Ollama chat endpoint](https://docs.ollama.com/api/chat).

### OpenAI — cloud language model

1. Use an API key from your own [OpenAI API account](https://platform.openai.com/). API usage is billed separately from a ChatGPT subscription.
2. Put the key and a model your API account can access in `.env`:

```dotenv
AI_PROVIDER=openai
OPENAI_API_KEY=your-api-key
OPENAI_MODEL=your-available-model-id
```

3. Replace both placeholders and restart Flask.
4. Select **OpenAI** in preferences. Before sending each message, explicitly check **Allow this message and recent chat context to be sent to cloud AI**.

Keys stay on the Flask server and are never returned by the status endpoint. The adapter calls the [Responses API](https://developers.openai.com/api/docs/guides/text) with streaming and `store=false`. This does not imply the provider has no other retention; check its current data policies. Only the message and up to ten recent messages, each capped at 2,000 characters, are included as chat context. No web-search tool is enabled.

“Configured” means settings exist; it does not certify that the service or model is reachable. If AI fails before producing text, the UI explains the error and uses local guidance. If it fails after producing text, the partial answer is marked as interrupted. Live provider availability cannot be validated without your installed model or API credentials.

## How the NLP pipeline works

1. Normalize Unicode and whitespace, then lowercase text.
2. Extract TF-IDF word and two-word phrase features.
3. Predict a domain with a logistic regression router.
4. Run a separate logistic regression model within that domain.
5. Apply explicit wording rules for technical learning requests, possible hospital emergencies, and certain email alerts or suspicious offers.
6. Report positive feature contributions, skills, time signals, word counts, and simple word-list sentiment.
7. Ask for more context when the vocabulary or category support is weak.
8. Produce local guidance or send the tentative result to an explicitly chosen AI engine.
9. Let the user review or correct the category.

TF-IDF and logistic regression use [scikit-learn](https://scikit-learn.org/stable/modules/feature_extraction.html). Sentiment and extraction use small auditable word lists and regular expressions. They do not use a pretrained transformer or an external linguistic corpus.

**Analysis is not fact checking.** The app checks structure and text signals. It does not verify patient records, university rules, fees, job listings, resumes, email identities, or claims against external sources. “Reviewed by you” only records a human label review. Scores are uncalibrated model estimates and can be wrong. Rule matches are displayed separately and are not assigned a fabricated probability. Negation and resolved-status wording prompt extra review, but the simple wording checks may still miss context.

The baseline is English. Other languages, ambiguous queries, very short inputs, and substantially different real-world wording require additional data and review.

## Dataset, evaluation, and retraining

- `data/training.json`: **280 authored synthetic examples**, ten per label across 28 labels.
- `data/evaluation.json`: **84 separately authored synthetic examples**, three per label.
- Dataset digests identify the model run. Models are rebuilt from the text at app startup, avoiding incompatible or untrusted serialized model files.
- Evaluation reports raw model accuracy and macro F1 with the domain already given. The router is evaluated separately. Rules and abstention are not part of those raw-model scores.

These small synthetic datasets are suitable for demonstrating the pipeline. They are not representative production benchmarks and do not establish real-world accuracy. The app intentionally allows uncertainty and human correction.

Run evaluation:

```powershell
.\.venv\Scripts\python.exe train.py
```

To include examples a user explicitly consented to save:

```powershell
.\.venv\Scripts\python.exe train.py --feedback
```

To have Flask include those consented examples at startup, set `USE_FEEDBACK=true` in `.env`, then restart it. `train.py --feedback` evaluates the feedback-aware models; it does not silently update the currently running server. Label correction alone does not train anything.

Improve a real project with consented, de-identified examples, consistent labels, near-duplicate checks, representative class balance, independent test data, and confidence calibration. Keep personal data out of project ZIPs and source control.

## Where information is saved

| Information | Behavior |
|---|---|
| Uploaded file | Extracted in server memory; no automatic permanent upload storage |
| Extracted text | Placed in the visible composer for review before sending |
| Conversation | Kept in browser memory by default |
| Saved history | Only if enabled; stored in this browser's local storage, up to 20 recent conversations and 60 messages per conversation |
| Label review | Metadata written to `instance/feedback.jsonl` |
| Training text | Written to that feedback file only if the training checkbox is explicitly selected |
| Evaluation export | Downloaded by the browser or written by `train.py` to `instance/evaluation.json` |
| API credentials | In your private `.env` file on the server |

Turning browser history off removes its stored copy while retaining the current in-memory session until reload. **Clear conversations** removes the current browser workspace and saved browser chat history. It does not remove feedback you previously saved on the server. To remove that feedback, stop the app and delete `instance/feedback.jsonl`.

Uploads allow only text formats and are capped. PDFs over 30 pages and encrypted PDFs are rejected. Scanned PDFs need OCR first. Extraction uses at most 20,000 characters and reports truncation. DOCX expanded size is bounded. EML files are treated as UTF-8 text; there is no attachment parsing or automatic email sending. The app cannot execute model-produced HTML; chat text is rendered with safe DOM text nodes.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The suite checks automatic routing, all five specialists, unknown-input abstention, negated alerts, streaming, AI consent and transparent fallback, document extraction, input validation, safe uploads, review storage, dataset separation, and key redaction. Provider stream tests use mocks; they do not call a live model or consume API credits.

## Project layout

```text
VerdantAI/
  app.py                     Flask server, routes, CSRF, streaming
  train.py                   Training/evaluation command
  START_WINDOWS.bat          Windows setup and run
  start.sh                   macOS/Linux setup and run
  requirements.txt           Python dependencies
  .env.example               Optional AI settings
  services/
    catalog.py               Labels and local routing guidance
    nlp.py                   Normalization, text signals, skills
    classifier.py            Router and five ML models
    responder.py             Local guidance/knowledge base
    ai.py                    Optional streamed AI adapters
    files.py                 In-memory document extraction
  templates/index.html       Chat and lab interface
  static/css/style.css       Forest glass, themes, responsive layout
  static/js/app.js            Chat, review, upload, and export interactions
  static/icons/              Local SVG icons and logo
  data/                      Synthetic training and independent tests
  tests/test_app.py           Behavioral API tests
  instance/                  Explicit review data and evaluation
```

## Local deployment

This build starts on `127.0.0.1` with debugging disabled. It is a single-user local educational project and has no login, shared database, or tenant isolation. For a local WSGI server instead of Flask's development server:

```powershell
.\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:5000 app:app
```

Before offering it publicly, add authentication, user-specific storage, HTTPS, robust per-account quotas, and appropriate handling of real-world sensitive data. Do not expose the development server directly.

## Common setup fixes

| Issue | Fix |
|---|---|
| `can't open file app.py` | Open the extracted folder containing `app.py`; do not run from the outer download folder |
| `requirements.txt` not found | Extract the entire ZIP and run from the same folder as `requirements.txt` |
| `No module named flask` | Install requirements with the same `.venv` Python you use to run the app |
| PowerShell blocks activation | Use the direct `.venv\Scripts\python.exe` commands above |
| Port already in use | Set `PORT=5001` in `.env` and use that port in the browser |
| “Server unavailable” | Keep Flask running and open its `http://127.0.0.1` URL; do not double-click `index.html` |
| Session expired | Refresh the page after restarting the server |
| Ollama fallback | Check the service, installed model name, and timeout |
| OpenAI fallback | Check the key, model access, billing, and provider limits |
| Scanned PDF has no text | Run OCR separately or paste the text |

## Official implementation references

- [Flask uploads and size limits](https://flask.palletsprojects.com/en/stable/patterns/fileuploads/)
- [scikit-learn TF-IDF](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html)
- [scikit-learn logistic regression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html)
- [Ollama chat API](https://docs.ollama.com/api/chat)
- [OpenAI text generation / Responses API](https://developers.openai.com/api/docs/guides/text)

The UI is an original implementation inspired by clean conversational workspaces. No third-party logos or interface assets are used.
