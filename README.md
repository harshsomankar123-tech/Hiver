# AI Customer Support Agent & Evaluation Pipeline

An end-to-end AI customer support agent for **`@AppleSupport`** on Twitter/X that classifies a customer message, retrieves a matching resolution, drafts a reply, and decides whether to hand off to a human.

The test cases and resolutions were written for this project. They are not real customer data or official Apple content.

---

## Quickstart

The entire core evaluation pipeline runs out-of-the-box using the **Python standard library** with zero heavy server or API key requirements.

```bash
# 1. Clone repository
git clone https://github.com/harshsomankar123-tech/Hiver.git
cd Hiver

# 2. (Optional) Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 3. Run the complete evaluation benchmark (runs in ~0.5s)
python3 run_eval.py
```

### Run Unit Tests
```bash
python3 -m unittest discover -s tests -v
```

---

## Results

142 written test cases (48% easy, 32% medium, 20% hard). Full output: [data/results_summary.md](data/results_summary.md).

| System | Intent macro F1 | Intent accuracy | Escalation precision | Escalation recall | Escalation F1 | Missed escalations | Over-escalation |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline 0 (canned reply) | 0.057 | 24.6% | 0.000 | 0.000 | 0.000 | 100.0% | 0.0% |
| Baseline 1 (simple keywords) | 0.581 | 59.9% | 0.000 | 0.000 | 0.000 | 100.0% | 1.1% |
| Support agent | 0.873 | 88.0% | 0.571 | 0.392 | 0.465 | 60.8% | 16.5% |

**Read these numbers with care:**
- **They are development-set scores.** The classifier's keywords were written alongside the test cases, and many match only one case. Expect lower scores on new messages.
- **The agent misses 61% of cases that need a human**, including 2 of the 13 marked critical. It is not safe to run unsupervised.

### LLM judge and human ratings: not run yet

An earlier version of this README reported LLM-judge scores and human agreement (κ = 0.63, r = 0.93). Those were wrong and have been removed: the judge was a set of keyword rules, and the "human" ratings were generated from its scores plus random noise.

The judge now calls a real model, and ratings come from a person:

```bash
python3 -m scripts.rate_replies --rater yourname   # rate 50 replies by hand; stop and resume any time
python3 -m scripts.run_judge                       # 50 API calls; needs a key in .env (--delay 6 if rate limited)
python3 run_eval.py                                # adds both to the results
```

Rate first, so the judge's scores don't influence yours. If the same model writes the replies and judges them, it may favour itself; set `JUDGE_MODEL` in `.env` to use a different one.

---

## Dual-Mode Architecture & Execution

The agent operates in two interchangeable execution modes designed for high reliability and zero-configuration benchmarking:

1. **Live Cloud LLM Mode (Google Gemini & OpenAI ChatGPT)**:
   - When an API key (`GEMINI_API_KEY` or `OPENAI_API_KEY`) is configured in `.env`, the agent uses **Google Gemini 2.5 Flash** or **OpenAI GPT-4o-mini** to synthesize conversational, brand-aligned customer responses.
   - Retrieved resolutions are added to the LLM prompt as context to reduce hallucinations.
   - Features multi-turn context retention across up to 6 dialogue turns for interactive troubleshooting.
   - Built with native standard-library HTTP clients (`urllib.request`) and an 8-second timeout, failing over silently to offline mode if the external API is unreachable.

2. **Offline Local Deterministic Fallback Mode (Zero API Keys Required)**:
   - When no API keys are provided, the system executes locally using pure Python standard library modules.
   - Delivers sub-millisecond responses (~0.5 ms) taken from the resolution file (`data/historical_resolutions.jsonl`).
   - Ensures deterministic, audited escalation responses for high-risk queries (battery hazards, account security, financial fraud).
   - Gives the same results on every run. `run_eval.py` uses this mode unless you pass `--live`.

For an in-depth architectural breakdown, module responsibilities, and a complete Mermaid workflow diagram, see [structure.md](structure.md).

---

## Repository Structure

```
Hiver/
├── README.md                          # Quickstart (<15s reproduction guide) & project overview
├── structure.md                       # Full architecture documentation & Mermaid workflow diagram
├── REPORT.md                          # Technical report: results, failures, limitations
├── DECISION_LOG.md                    # 12 non-obvious engineering decisions & trade-offs
├── run_eval.py                        # Single-command evaluation pipeline runner
├── interactive.py                     # Terminal CLI test console
├── requirements.txt                   # Optional dependencies
├── data/
│   ├── historical_resolutions.jsonl   # Resolution knowledge base written for this project
│   ├── golden_eval_set.jsonl          # 142 written, labelled test cases
│   ├── rating_sample.jsonl            # 50 replies for the human and the judge to score
│   ├── evaluation_results.json        # Complete structured metrics output
│   └── results_summary.md             # Generated benchmark markdown table
├── docs/
│   ├── annotation_guidelines.md       # Golden set sampling methodology & taxonomy definitions
│   └── judge_rubric.md                # 4-dimensional LLM-as-a-Judge scoring rubric
├── src/
│   ├── __init__.py
│   ├── config.py                      # Taxonomies, thresholds, risk patterns
│   ├── models.py                      # Data classes (CustomerTweet, AgentResponse, etc.)
│   ├── classifier.py                  # Intent classification with confidence scoring
│   ├── retriever.py                   # In-process BM25 hybrid knowledge retriever
│   ├── escalation.py                  # Operational escalation engine (safety, fraud, confidence)
│   ├── agent.py                       # SupportAgent orchestrator (Classify -> Retrieve -> Draft -> Decide)
│   ├── baselines.py                   # Baseline 0 (Trivial Canned) and Baseline 1 (simple keywords)
│   ├── evaluator.py                   # Automated metrics (Macro F1, Precision, Recall, FAR, ROUGE)
│   ├── judge.py                       # LLM judge (real model call, no offline fallback)
│   ├── rule_checks.py                 # Keyword-based reply checks
│   └── human_study.py                 # Human vs judge agreement (kappa, Pearson r)
├── scripts/
│   ├── generate_data.py               # Writes the test set
│   ├── build_rating_sample.py         # Picks the 50 replies to rate
│   ├── rate_replies.py                # Rate replies by hand
│   └── run_judge.py                   # Run the LLM judge and report agreement
└── tests/
    ├── test_agent.py                  # Agent, retriever and escalation tests
    └── test_evaluation.py             # Judge, agreement and dataset tests
```
