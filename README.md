# Verdikt

**Diploma Thesis at UTM (Technical University of Moldova)**

**Topic:** Hybrid static application analysis system for vulnerability detection based on taint analysis with exploitability validation using LLM

**Prepared by:** Bagrin Dan

**Scientific Advisor:** Alexei Arina

> Work in progress. The sections below describe the target architecture; see the roadmap at the end for what is done and what is planned.

### How it works

CodeQL finds potential vulnerabilities and records, for each one, the data-flow path from an untrusted source to a sink. Verdikt turns every path into a compact, cleaned-up piece of code and gives it to the **Verdikt LLM**, which decides whether untrusted data really reaches the sink unneutralized, i.e. whether the alert is exploitable. For the alerts that remain, **RAG** retrieves material about the vulnerability class (CWE description, typical fixes), and the **Report LLM** uses it to explain the problem and propose a fix. The result is a structured report that shows every finding together with the verdict, the confidence and the output of each component.

The system is designed to run **fully locally** (Docker + Ollama), so source code never leaves the machine. An external model can be enabled explicitly as an optional mode for demonstrations and measurements on public code.

### Pipeline

```
Code / Git repo -> CodeQL -> Verdikt LLM -> RAG -> Report LLM -> Report
```

```
[1] Source code / Git repository
          ↓
[2] CodeQL
    Builds a database and runs the security queries. Result: SARIF with alerts and taint paths.
          ↓
[3] SarifParser
    SARIF -> TaintPath objects (source -> steps -> sink) with the surrounding code.
          ↓
[4] Verdikt LLM (detector)
    Reads the cleaned path and answers: real vulnerability or false positive, with a confidence value.
    Alerts are never closed silently: the ones judged "false" go to a separate, collapsed section.
          ↓
[5] RAG
    For every real / uncertain alert retrieves material from the knowledge base by CWE
    (description, typical fixes, references).
          ↓
[6] Report LLM (advisor)
    Uses the retrieved material and the code path to write the explanation and a suggested fix,
    instead of relying on the model's own memory.
          ↓
[7] Report
    Web view and PDF: summary, findings with verdicts, advice, and the output of each component
    (what CodeQL returned, what the LLM saw and answered, timing and token usage).
```

Both LLM roles are configurable (model name, parameters) and work through a common client interface, so the pipeline does not depend on a particular model. Models are chosen by measurement on labeled benchmarks (OWASP Benchmark, Juliet, SecuriBench).

### Target architecture (planned extensions)

The base pipeline above is built first. Everything below is added step by step on top of it, behind common interfaces (`Scanner`, `LlmInterface`, one verdict stage), so the orchestrator, the advisor and the report do not change.

```
Separate job (not part of a scan): "Update rules"
    CodeQL query packs, Semgrep rule library (base + validated generated rules),
    Trivy database, knowledge base for RAG (CWE catalog, OWASP cheat sheets)

Clone (once)
    |
    +-- CodeQL  --+
    +-- Semgrep --+-- run in parallel --> barrier --> merge and agreement --+
    +-- Trivy   --+                                                        |
                                                                           v
                                                  Detector (first pass, LLM)
                                                    |  calm      -> verdict accepted
                                                    |  suspicious -> StrongDetector (LLM) -> verdict
                                                    v
                                      real / undetermined findings -> RAG -> Advisor
                                                    |
                                                  Report
```

- **Scanners:** CodeQL (taint paths, official rules) and Semgrep (second opinion, gaps, fresh rules) are the code cluster; Trivy (configuration, secrets, dependencies) is the infrastructure cluster. Agreement between scanners is counted only inside a cluster. A scanner that fails does not stop the others.
- **Merge and agreement:** duplicates are merged by file, sink location and vulnerability class; the number of scanners that found an alert is one of the signals for escalation.
- **Verdict stage, two modes:** "Single" (one detector) and "Escalation" (the strong detector re-checks only suspicious alerts and serious closures); enabled only if the `llm_test` measurements show it pays off.
- **Rules:** rule generation (public advisory + public fix commit, validated locally on the code before and after the fix) runs outside the scan; a scan only reads the library of validated rules and stores its version in the result; new rules can be applied after a scan as a delta (only the new rules on the already copied code).
- **Findings that are judged false are kept** in a collapsed section of the report, not deleted.

### Running

Docker Compose runs the application and the CodeQL container; the models are served by Ollama. Details: `docker-compose.yml`, `.env.example`, `docs/`.

### Roadmap / TODO

**Done**
- [x] CodeQL scan service (clone, database, analysis) with local and Docker executors
- [x] `SarifParser`: SARIF -> `TaintPath` with source code context
- [x] Scan orchestrator with streamed progress events
- [x] Web UI with a stepper and a status line

**Core pipeline**
- [ ] LLM client layer (common interface, Ollama implementation, token and timing metrics)
- [ ] Verdikt LLM (detector): prompt, answer parsing, verdict + confidence
- [ ] `Finding` record per alert (CodeQL data + LLM data) and `findings.json` per scan
- [ ] RAG over a CWE knowledge base
- [ ] Report LLM (advisor): explanation and fix suggestions grounded by the RAG material
- [ ] Report: web page + PDF export
- [ ] `ollama` service in `docker-compose.yml`
- [ ] Validation of stage outputs (SARIF parsed, LLM answer well-formed, no refusal, patch compiles)

**Quality and accuracy**
- [ ] Rules for provably safe code before the LLM (encoders by CWE, constant conditions)
- [ ] Stepwise context expansion (5 -> 10 -> 40 lines -> whole method) driven by the confidence threshold, with a hard limit
- [ ] Handling of alerts without a data-flow path (`codeFlows`)
- [ ] Confidence calibration per model (model profiles); unknown models show "not calibrated"
- [ ] Self-consistency checks and grounding checks (names mentioned by the LLM exist in the code)
- [ ] Knowledge base for the advisor (RAG): snapshot of the CWE catalog and OWASP cheat sheets, exact lookup by the CWE id from the scanner rule tag (embeddings only for related material), version of the catalog shown in the report; the advisor must use only the retrieved material and name the source; `update-kb` (incremental by id and hash, version and date on the System tab) and a CVE / advisory sync (OSV or GitHub Advisory first, Java and Python only, optional block "similar real-world cases") are later steps; evaluation: advice with and without the retrieved material (invented CWE ids, wrong fixes, manual rating)
- [ ] Coverage map: compare the CWE catalog with the CWE tags of the installed scanner queries, show which classes are checked and which new ones are not covered, with a hint to update the query packs (a new CWE in the knowledge base does not create detection, only the scanner rules do)
- [ ] Advisory-driven detection (optional: only if time allows after the main measurements, otherwise a topic for a master's thesis; it is a separate research topic, rule generation by a model): fresh advisory with a fix commit -> the model extracts the dangerous function or pattern and writes a scanner rule (Semgrep first) -> the rule is validated on the code before and after the fix (must fire before, stay silent after) -> a working rule is applied to the scanned project -> findings go to the detector and the advisor; one ecosystem, one vulnerability class, 20-30 recent advisories; report the share of working rules and their precision
- [ ] Verification of suggested fixes by re-running CodeQL on the patched code
- [ ] Model selection by measurement (local 7B/14B vs. external models) and a comparison table: quality vs. isolation
- [ ] LLM mode for the verdict stage, only after the whole pipeline works (`llm_mode` in `ScanProfile`, independent of the CodeQL preset): "Single" (one detector judges every alert) and "Escalation" (a weak model judges first, the detector as the strong stage re-checks only suspicious alerts; the advisor and RAG are unchanged); suspicion is a score from cheap signals (weak model confidence, agreement of scanners, path structure, CWE severity) and the strong stage gets the top K% by rank, K set by the preset, plus a second opinion on every closure of a serious CWE; enabled only if the `llm_test` measurements show it pays off (recall and tokens against the single detector), models loaded once per stage; no separate LLM router (tested as a hypothesis in `llm_test`)
- [ ] Optional "Spec inference" stage before CodeQL (idea from IRIS, ICLR 2025): CodeQL query lists third-party methods, the LLM labels them as source / sink / propagator per CWE (strict JSON, batched, cached by signature), the result is written as CodeQL models-as-data extensions and CodeQL runs with them; off by default; minimal experiment on one CWE and 3-5 projects: new paths found vs. how many are real (the detector then filters the extra false alerts)
- [ ] Multi-scanner agreement experiment: run Semgrep next to CodeQL on OWASP Benchmark (match alerts by test case and vulnerability class), compare the share of real alerts among "found by both" and "found by one tool"; if agreement is a useful signal, use it to route alerts (agreed -> fast path, unique -> more context or the stronger model); agreement only inside one kind of scanner (code scanners together, configuration scanners together); confirm on PyGoat / WebGoat because Benchmark is synthetic
- [ ] Second scanner kind behind a common `Scanner` interface (CodeQL first; Trivy next for Dockerfile / compose / secrets with SARIF output, Checkov / hadolint later; static analysis of gateway configuration (nginx, Kong, Envoy, Traefik: routes without authentication, open CORS, TLS settings, missing rate limits, internal routes exposed) and of OpenAPI specs against the code, no live traffic): needs a general `Alert` (data-flow or configuration) instead of only `TaintPath`, handling of results without `codeFlows`, a separate alert rendering and prompt for configuration alerts (is it dangerous in this context: dev or production, reachable from outside), a rule-to-topic table for RAG (configuration alerts have no CWE), `scanners` list in `ScanProfile`, a source badge in the report; scanners run one after another (first CodeQL with its detector pass, then the infrastructure scanner with its own pass, then advice for all findings once), so each model is loaded once and code results can be shown before the infrastructure part finishes; possibly a separate detector model for configuration alerts if the quality is low; first ask the scientific advisor whether configuration analysis is within the topic (source code of web platforms)
- [ ] Future work, not planned for the thesis: dynamic confirmation of exploitability on a locally started test application (WebGoat) with a request to the live instance, only for targets owned by the user (explicit confirmation and an allow list of addresses); live infrastructure scanning (ports, TLS) is outside the topic
- [ ] Detector with a short per-CWE hint (safe / unsafe patterns, 5-10 lines) vs. without, on the same alerts (idea from Vul-RAG: knowledge in the detector prompt, not only in the advisor); compare ROC-AUC and recall

**Usability**
- [ ] Scan modes (Quick / Standard / Deep presets: query suite, `--max-paths`, flows per alert, context size)
- [ ] CodeQL settings: `security-extended` suite, `--threads`, `--max-paths`, query help in SARIF
- [ ] Automatic language detection by file extensions (Auto mode), scan of several languages in one repository
- [ ] Component outputs in the UI: what CodeQL returned, what the LLMs answered, duration and token counts per stage
- [ ] Scan time estimate before the run (linear regression over logged stage metrics: input tokens, output tokens -> seconds, per model and machine; shown as an estimate with a spread)
- [ ] Main UI ("Basic"): tabs Scan / Results / System, stage cards under the stepper, results list with a detail panel (sketch: `ml/ui_sketch/version_1.html`)
- [ ] UI version 2 ("Advanced", later, optional): cross-shaped navigation between panels with WASD / arrow keys and edge zones, preset and model settings, History and Components panels, Basic / Advanced switch (sketch: `ml/ui_sketch/version_2.html`)
- [ ] Code viewer (read-only): file tree with alert counts, source with markers on the source / step / sink lines, side-by-side diff of a suggested fix (strict path checks inside the scan directory, size limit, no code execution; editor library served locally; diff needs a structured patch from the advisor)
- [ ] Interactive application map (static, rebuilt on every scan, no live traffic), in steps: (1) path of one alert as a small graph in the alert card (source, steps, sink; the data is already in `TaintPath`); (2) graph of files / modules built from all taint paths; (3) component map from configuration (compose or Kubernetes services, gateway routes and their targets, database, queue; only what the configuration states explicitly); (4) findings drawn on the map (real vulnerability, open port, route without authentication); (5) limited user input: flags "reachable from outside" and "trust boundary" per component and a note / status per finding (accepted risk, fixed, false), which feed the priority of findings; full diagram editor is future work; graph library served locally, user text always escaped (no HTML from user input); depends on the second scanner and on the allowed-input checks
- [ ] Scan history per repository with a trend chart (new / fixed / persisting findings, stable alert fingerprints from SARIF, SQLite)
- [ ] Local folder scan next to the Git URL: the folder is copied into the scan workspace (without `.git`, `node_modules`, `venv`, `target`, `build`, with a size limit) and CodeQL runs on the copy, so the user's project is never modified and the copy can serve the code viewer and the fix check; `ScanRequest` gets a source (`git` or `local`) and `local_path`; the path is checked against a list of allowed roots (`realpath`, no escape from them) because a web page that accepts any path can read the whole disk; in Docker the folder is mounted read-only (`./projects:/projects:ro`); uncommitted changes are scanned too; the form gets a "Git URL / Local folder" switch
- [ ] Fallback between `main` and `master` branches with a message to the user

**Optional external model mode**
- [ ] Provider adapter (Ollama and OpenAI-compatible APIs), enabled explicitly with a data-sharing warning
- [ ] Use only public code in this mode; the report states which model produced each verdict and where it ran

**Evaluation**
- [ ] Run the detector on the labeled review set with different context sizes and models
- [ ] Manually labeled real projects (PyGoat, WebGoat) for an independent check
- [ ] Comparison with similar tools (Vulnhalla, sast-triage) on the same models and benchmark
- [ ] Tests for the parser, the orchestrator and the output validators
