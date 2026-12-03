# Verification record

Verified October 1, 2026 in Python 3.12.14, with scikit-learn 1.8.0 and Flask 3.1.3.

## Automated behavior checks

**26 tests passed.** The test suite is included under `tests/`.

It covers the five automatic routes, specialist classification, unknown-input abstention, technical learning queries, negated/resolved alert wording, local streaming, cloud consent, optional provider fallback, partial provider failure, PDF/DOCX/text extraction, upload bounds, malformed requests, review storage, independent evaluation data, CSRF, same-origin checks, and API-key redaction.

## Browser checks

Verified in a headless Chromium browser:

- Welcome screen, forest theme, and desktop layout.
- Sending a message, a streamed answer, and the matching Insights result.
- Reviewing a category and changing the displayed result.
- Classifier lab producing all five results.
- Evaluation table and export controls.
- Text upload, extracted content in the composer, and resume classification.
- Opt-in browser history, reloading a saved chat, and removing saved history.
- Valid JSON conversation export.
- Mist theme and motion preference.
- Clear-conversation confirmation.
- Mobile navigation, specialist choice, and the Insights drawer.
- HTML-like input rendered as text, with no injected image element.
- Layout widths of 320, 375, 390, 768, 1024, 1280, 1366, 1440, and 1920 pixels. No horizontal page overflow was observed at the checked sizes; the send control remained visible.
- No browser JavaScript errors were observed in the exercised flows.

Screenshots in `preview/` show the actual running app, not an image mockup.

## Synthetic evaluation

280 training examples and 84 separate evaluation examples. No exact training/evaluation text overlap.

| Specialist | Test examples | Raw ML accuracy | Macro F1 |
|---|---:|---:|---:|
| Hospital queries | 18 | 94.4% | 0.943 |
| Student support | 15 | 100.0% | 1.000 |
| Email priority | 15 | 100.0% | 1.000 |
| Resume roles | 21 | 100.0% | 1.000 |
| College queries | 15 | 100.0% | 1.000 |

Raw automatic-router accuracy: **97.6%** on these same separate examples. Specialist accuracy is measured with the correct domain supplied. Rules, abstention, conversational answer quality, and human corrections are not included in these raw ML scores.

These results describe this small, synthetic educational dataset. They are **not estimates of real-world performance**. The accompanying evaluation JSON contains the per-class precision, recall, F1, sample counts, and dataset digests.

## Limits of this verification

The optional OpenAI and Ollama adapters were checked with mocked provider streams and real fallback/error paths. No live API key, installed Ollama model, or external model-generated reply was available for end-to-end verification. The browser UI and local mode were tested live.

Windows launch instructions and the batch launcher are included; the build itself was executed on Linux. Package availability on a particular Windows/Python combination depends on current dependency wheels. The app remains a local, single-user educational project.
