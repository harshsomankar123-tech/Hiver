# Comprehensive Technical Report: AI Support Agent & Rigorous Evaluation Harness

**Target Brand**: `@AppleSupport` (Twitter / X Customer Care)  
**Dataset**: 142 test cases written for this project  
**Deliverable**: Hiver SDE Intern Take-Home Assignment

---

## 1. Problem Framing: What "Good" Means for `@AppleSupport`

Customer support on public Twitter operates under very different constraints than private email or authenticated in-app chat:
- **Public Visibility & Brand Liability**: Every response is public. A bad hallucination (e.g., promising a free replacement or fabricating an unsupported troubleshooting command) immediately damages brand credibility or spreads virally.
- **The 280-Character Ceiling**: Diagnostic steps must be concise, punchy, and actionable. There is no room for pleasantry filler or 5-paragraph explanations.
- **Strict Escalation Boundaries**: Real Apple advisors use public tweets to do two things:
  1. Solve simple, publicly verifiable issues with authoritative self-serve links (`support.apple.com`, `iforgot.apple.com`, `reportaproblem.apple.com`).
  2. Deflect sensitive, high-risk, or account-specific inquiries into **Direct Messages (DMs)** or physical **Genius Bar** appointments.

### Defining "Good" Support
For `@AppleSupport`, a "good" AI agent is defined by three non-negotiable principles:
1. **Zero Dangerous Hallucinations**: Never invent settings menus, warranty terms, or external URLs.
2. **High Escalation Recall on Safety & Security**: A single failure to escalate a smoking battery, an account takeover, or an extortion threat is a catastrophic event.
3. **Conversational Dignity & Empathy**: Calm, helpful, and non-defensive even when customers express extreme frustration or post profanity.

### What We Chose *NOT* to Build (Scope Boundaries)
To maintain engineering discipline and system safety, we explicitly excluded:
- **Autonomous Financial Transactions / Refunds**: The bot will *never* attempt to execute refunds directly via APIs. It routes users to the authenticated self-service portal (`reportaproblem.apple.com`) or escalates to human billing teams.
- **Unauthenticated Account Operations**: The agent never asks for or handles passwords, 2FA codes, or credit card numbers in public or private chat.
- **Autonomous Hardware Diagnostics Execution**: Remote diagnostic sessions require carrier and Apple server certificates; the bot directs users to official diagnostic flows rather than mocking execution.
- **Fine-Grained 77-Class Taxonomies**: We rejected bloated taxonomies (e.g. Banking77) in favor of 7 well-separated intents that directly drive downstream operational routing.

---

## 2. Results vs. Baselines

Three systems were run on 142 written test cases (48% easy, 32% medium, 20% hard):

1. **Baseline 0 (canned reply)**: always predicts `HARDWARE_BATTERY`, sends one canned greeting and never escalates.
2. **Baseline 1 (simple keywords)**: a short keyword list, template replies, and escalation only when the customer asks for a human.
3. **Support agent**: a larger weighted keyword classifier, BM25 retrieval over the resolution file, and rule-based escalation.

| System | Intent macro F1 | Intent accuracy | Escalation precision | Escalation recall | Escalation F1 | Missed escalations | Over-escalation |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Baseline 0 (canned reply) | 0.057 | 24.6% | 0.000 | 0.000 | 0.000 | 100.0% | 0.0% |
| Baseline 1 (simple keywords) | 0.581 | 59.9% | 0.000 | 0.000 | 0.000 | 100.0% | 1.1% |
| Support agent | 0.873 | 88.0% | 0.571 | 0.392 | 0.465 | 60.8% | 16.5% |

The agent classifies intent far better than either baseline and is the only one that escalates anything useful. It still misses most cases that need a human.

---

## 3. Failure Analysis

Every example below is in the test set, with the output the agent actually gives.

1. **Critical security cases missed (2 of 13 critical cases).** *"URGENT: Someone from Russia signed into my Apple ID and changed my trusted phone number!"* and *"HELP! Hacker is currently inside my iCloud deleting all my family photos live!!"* are both auto-handled. The rules look for "hacked" and "someone changed my", not these wordings.
2. **Hardware faults treated as routine.** *"My iPhone screen is unresponsive to touch on the bottom half."* is auto-handled. Most missed escalations are of this kind: the rules cover a few named faults only.
3. **Rules broken by word boundaries.** *"F\*\*\* this company, worst customer support on planet earth!"* and *"Wi-Fi toggle in Control Center is grayed out and cannot be turned on!"* both have a rule meant for them that never fires. A `\b` after `*` cannot match before a space, and the Wi-Fi rule only accepts "wifi".
4. **Shared keywords pick the wrong intent.** *"Why did Apple charge me $14.99 yesterday? I don't have any active subscriptions!"* is classed as a battery issue, because "charge" counts for both battery and billing.
5. **Over-escalation from low confidence.** *"Android notification shade is 100x better than iOS, facts."* is escalated because two intents tie, although it needs no action.

These are reported rather than patched, because fixing rules against the same cases used for scoring would only inflate the results.

---

## 4. What Is Misleading About the Headline Number

1. **Intent F1 is a development-set score.** The classifier's keywords were written alongside the test cases. About 50 of its 164 keywords (such as "meaning of life" and "thanksgiving") match exactly one test case and nothing in the resolution file. A fair score needs new cases written by someone who has not seen the keyword list.
2. **The test cases are not real customer messages.** They were written for this project, so they are cleaner than real support traffic.
3. **One person's labels.** Escalation labels reflect a single view of where the boundary sits.
4. **ROUGE-L is not reported in the tables.** The reference replies are templates chosen by escalation label, so overlap with them says little about quality. The value is still in `evaluation_results.json`.
5. **Rule-based reply checks are not quality scores.** They look for phrases such as "Settings >". The agent's 5.0 for groundedness means its replies contain those phrases, not that they are correct.

---

## 5. LLM Judge and Human Agreement

**Status: not run yet.**

Earlier versions of this report claimed κ = 0.627 and r = 0.928 between human raters and an LLM judge. Both claims were wrong. The "judge" was the keyword rules now in `src/rule_checks.py`, and the "human" ratings were its own scores with random noise added.

The replacement:
- `src/judge.py` sends each reply, its sources and the rubric to a real model, and rejects invalid scores. It has no offline fallback.
- `scripts/rate_replies.py` collects ratings from a person, without showing which system wrote the reply or what the judge said.
- `src/human_study.py` compares the two on the same 50 replies.

The judge does not score the escalation decision. That is already measured exactly against the labels in section 2.

---

## 6. What We Would Build Next With One More Week

If granted one additional week of engineering time, we would implement:

1. **Contextual Thread Disambiguation (Multi-Turn RNN/Transformer)**:
   - Extend the agent to ingest the entire conversational history (customer tweet $\to$ previous bot question $\to$ customer clarification) rather than isolated single turns.
2. **Small Language Model (SLM) LoRA Fine-Tuning**:
   - Fine-tune a quantized `Llama-3-8B-Instruct` or `Gemma-2-9B` specifically on Apple's tone and JSON output schema, enabling edge deployment with sub-50ms latency and zero external API dependency.
3. **Active Learning & Negative Mining Pipeline**:
   - Automatically cluster customer queries where retrieval similarity score is between 0.10 and 0.25 (the "uncertainty zone") and route them to human agents for active annotation.
4. **Interactive Human-in-the-Loop Triage Dashboard**:
   - A real-time web interface for support leads displaying live tweets, agent-drafted replies, risk confidence meters, and one-click "Approve & Send" or "Edit & Escalate" buttons.
5. **Real-time Diagnostic Webhook Integration**:
   - Integration with mock Apple System Status APIs (e.g. checking whether iCloud Private Relay or App Store servers are currently experiencing widespread outages) to automatically append live status alerts to customer replies.
