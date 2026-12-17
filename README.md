# AlgebraSense AI — technical and user guide

A local ontology-driven tutoring prototype for single-variable linear equations of the form ax+b=c (a≠0). Python 3.10+ recommended; verified in Python 3.13.5 with RDFLib 7.5.0. No API key or account is required.

## Run on Windows, macOS or Linux
1. Extract the ZIP; open a terminal in the `AlgebraSense` directory (where `app.py` is located).
2. Install dependency: `python -m pip install -r requirements.txt` (use `py` on Windows or `python3` where necessary).
3. Run `python app.py`.
4. In your browser, open **http://127.0.0.1:8765** exactly (not localhost). Keep the terminal open. Use Ctrl+C to stop the server. If port 8765 is in use, close the other application or edit the default port in app.py and use the corresponding URL.
5. Enter an answer (integer, decimal, or fraction). Check answer, request a hint, and continue after solving. Three distinct first-attempt unaided correct answers unlock the next prerequisite-dependent skill. Restart clears the current session. Progress is temporary, not a certified mastery score.

## Mandatory Protégé completion (not yet performed)
The supplied `algebra.owl` is programmatically authored RDF/XML, not an ontology created inside the Protégé GUI. The assignment expressly requires use of Protégé. Download the official desktop editor at https://protege.stanford.edu/software/. Open algebra.owl, inspect Classes and Object/Data Properties, inspect Individuals, and inspect Question cardinality restrictions. Under Classes, add a meaningful custom subclass `RemediationQuestion` under `Question` or make a documented, meaningful modelling refinement; for example add a class annotation explaining its intended purpose. Save the revised ontology as RDF/XML named algebra.owl (back up the original first). Run the installed reasoner (e.g., HermiT), check consistency and record the actual outcome; inspect prerequisite links and individual assertions. Take screenshots of the actual editor with class hierarchy, properties, individuals and reasoner result. Restart app.py and run the tests below. Include the verified screenshots and describe the actual change in the report. Do not regenerate from build_ontology.py after saving unless you intend to overwrite your changes. No Protégé reasoner output is represented as already verified. Do not claim completion until performed.

## Source map
- `algebra.owl`: OWL 2/RDF/XML, 405 triples, 4 Skill individuals, 24 Question individuals, 5 Misconception individuals. `build_ontology.py` is reproducible authoring source.
- `engine.py`: RDF graph loading, explicit assertion validation, exact Fraction-based solving, misconception-pattern matching, prerequisite policy and session state.
- `app.py`: local HTTP service; `index.html`, `style.css`, `ui.js`: accessible-labelled responsive UI.
- `tests/test_tutor.py`: engine and HTTP integration tests (including ontology mutation). `tests/benchmark.py`: sequential loopback benchmark. `tests/offline_ui.py`: optional Playwright offline DOM harness using actual Python engine. `tests/browser_evidence.py`: live browser verification to run on your own machine (blocked in this environment). For optional browser tests install `playwright` and Chromium; if executable isn't on PATH, adjust browser launch to use the Playwright bundled browser after `python -m playwright install chromium`.
- `evidence/`: actual test logs, local benchmark, interface screenshots captured using offline harness (not live server screenshots).

## Verification
Run `python -m unittest discover -s tests -v` and `python tests/benchmark.py`. Complete the live manual workflow in your own browser: first question x+5=12, enter 17, check feedback, hint, enter 7, next question; repeat independent successes to unlock skills; reset; narrow viewport. Record genuine results and screenshots. For optional automated full live test, use `python tests/browser_evidence.py` after configuring Chromium. The test uses a separate temporary loopback port. For offline UI test use `python tests/offline_ui.py`.

## Safety and limitations
Local loopback only; do not expose Python http.server to the internet. No personal details collected; ephemeral in-memory session state, expires after one hour of inactivity on subsequent request; 128-session cap. CSP, origin/host checks, strict session cookies, size and input validation are implemented but not a full security audit. No public production deployment, formal OWL reasoner check, teacher usability trial or learner outcomes study has been completed. OWL axioms document semantics; Python performs operational validation and inference using explicitly asserted triples. Finite item bank, no step-level tracking, no calibrated ability model and no long-term data. Do not use as a grading system. Future production release requires a maintained server, HTTPS, secure cookies, throttling, access controls where relevant, accessibility and privacy review, independent content review and deployment tests.

## Submission
Confirm Moodle accepts supplementary files or include the essential code/ontology as appendices in the required Word report. Preserve anonymous marking; add only permitted identifier if required. Verify Protégé, actual live browser and submission package before upload. Reflect on your own actual experience; do not describe AI-produced artefacts as manually authored. The brief permits full AI use.

## Verification upgrade — 10 December 2026
The additional `tests/ontology_audit.py` ran 10/10 closed-world checks on the original 405-triple OWL graph. This is not formal OWL-DL classification. The original 28 automated tests also passed again. The live Chromium navigation retry failed with `ERR_BLOCKED_BY_ADMINISTRATOR`; see `evidence/live_browser_blocked.txt`. Earlier offline browser evidence is retained without relabelling it.

`deployment.py` implements a separate HTTPS ASGI staging service (Python 3.11+). Install its pinned dependencies with `python -m pip install -r requirements-staging.txt`. On a machine with OpenSSL available, run `python tests/staging_https.py`: the script starts Uvicorn on a free loopback port using a temporary one-day, self-signed certificate, trusts that specific certificate in its Python test client and verifies 14 integration/security checks. It removes the certificate and private key afterwards. The included staging test output is actual; no public service was deployed. For ordinary local browser use, retain `python app.py` as above.

For an authorised staging host, configure `ALGEBRA_ORIGIN` as the exact HTTPS origin, set the corresponding DNS and TLS certificate, and use Uvicorn with one worker, explicit certificate/key files, no proxy headers unless a trusted proxy is deliberately configured, concurrency and keep-alive limits, and a restricted bind address. Do not expose the original development server. The ASGI variant includes a service-wide 600-request/minute cap, 1 KiB request limit, five-second body deadline, 128-session cap and session-token rotation on reset. The global cap can itself deny service to legitimate users; per-client throttling at a trusted edge, dependency vulnerability checks, concurrent-load and timeout testing, logging/monitoring, accessible live browser checks, and privacy/security approval remain release gates. In-memory sessions require one worker; restarting discards progress. HTTPS staging is not production certification. No secrets or real learner data are included.

### Stronger actual Protégé edit to perform
Instead of a cosmetic annotation, create a new class `TwoStepPracticeQuestion` and add the equivalent class expression `Question and (hasSkill value two)` in Manchester OWL syntax. Start HermiT and query `TwoStepPracticeQuestion` in the DL Query tab with instances selected: six items are expected (`two_1` to `two_6`), not yet observed in HermiT. Inspect the inferred hierarchy for unexpected unsatisfiable named classes and record the actual result. Save RDF/XML to algebra.owl, preserving the original IRI and existing assertions; rerun `python tests/ontology_audit.py` and the original test suite. Do not claim that a structural audit or expected result is a reasoner result. The additional defined class documents domain semantics; the application still uses explicit graph assertions and its own tutoring rules.

### Post-edit ontology refinement (16 December 2026)
The corrected ontology contains 417 RDF triples and 8 named domain classes. `TwoStepPracticeQuestion` is defined by an OWL equivalent intersection (Question and hasSkill value two). No individuals of this new class are manually asserted. This archive was regenerated from the clean original, so it does not include accidental entities from the desktop editing attempt. See `evidence/FINAL_VERIFICATION_README.txt` for the distinction between programmatic completion and the student's actual Protégé activities.

```bash
python tests/practice_class_check.py
python -m unittest discover -s tests -v
python tests/ontology_audit.py
python tests/local_concurrency.py
```

HermiT and live browser verification still need an unrestricted, authorised local environment. The finite candidate-model checker is targeted, not an OWL-DL reasoner. No human learning study or public deployment was performed.
