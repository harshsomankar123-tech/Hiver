# Decision Log: 12 Non-Obvious Engineering & Design Decisions

This document records 12 non-obvious decisions made during the architecture, dataset curation, and evaluation design for the Hiver AI Customer Support Agent.

---

### 1. Selected `@AppleSupport` Over Retail / E-commerce Brands
* **Context**: The assignment allowed a choice of support brand.
* **Decision**: Focused strictly on `@AppleSupport`.
* **Rationale**: Apple has the most distinct, high-stakes operational boundary between public Twitter triage and private DM/in-store escalation. Hardware safety (thermal runaway, battery swelling) and account security (Apple ID lockouts, 2FA) have unambiguous ground truths compared to subjective retail delivery complaints.

---

### 2. Collapsed Taxonomy to 7 Domain Intents Instead of 77 Intents (e.g., Banking77)
* **Context**: The assignment allowed using Banking77 (77 intents) or creating our own.
* **Decision**: Designed a targeted 7-intent taxonomy (`HARDWARE_BATTERY`, `SOFTWARE_UPDATE_OS`, `ACCOUNT_ICLOUD_SECURITY`, `BILLING_SUBSCRIPTIONS`, `CONNECTIVITY_NETWORK`, `DEVICE_PHYSICAL_AUDIO`, `OUT_OF_SCOPE_FEEDBACK`).
* **Rationale**: Twitter customer messages average 12–18 words. Fine-grained taxonomies (>30 classes) suffer severe boundary ambiguity on noisy tweets (e.g., "my phone died" could be battery, boot loop, or screen). A 7-intent structure provides high operational clarity where each intent maps cleanly to distinct diagnostic workflows.

---

### 3. Decoupled Escalation Decision from Intent Classification
* **Context**: Many conversational AI architectures treat "Escalate to Agent" or "Human_Handoff" as a single intent class.
* **Decision**: Modeled Escalation as an independent, orthogonal decision engine that evaluates risk across *all* intents.
* **Rationale**: An issue like `HARDWARE_BATTERY` can be either an automated resolution (how to toggle Low Power Mode) or a life-safety emergency (battery swelling and smoking). Treating escalation as an intent forces artificial trade-offs and blinds the model to the underlying technical domain.

---

### 4. Prioritized Minimizing False Automation Rate Over Deflection Rate
* **Context**: Business stakeholders often celebrate high "deflection rates" (percentage of tickets handled without humans).
* **Decision**: Optimized the agent to minimize the **False Automation Rate (FAR)** (percentage of high-risk cases that the bot incorrectly tried to handle), accepting a higher Over-Escalation Rate (~19–22%).
* **Rationale**: In customer support, an unnecessary escalation costs $3–$5 in human agent time. An unescalated battery explosion, account takeover, or legal litigation can cost tens of thousands in liability, churn, and regulatory scrutiny. Safety and security strictly supersede automation deflection.

---

### 5. Deterministic Guardrail Layer for Critical Safety & Legal Triggers
* **Context**: We could have relied entirely on an LLM prompt to identify safety hazards.
* **Decision**: Implemented an explicit deterministic regex/keyword safety filter that intercepts inputs prior to generation.
* **Rationale**: Pure probabilistic LLMs exhibit non-zero variance and can fail on adversarial phrasing, typos, or jailbreaks. Critical hazards (smoke, fire, child fraud, legal action) require deterministic zero-tolerance enforcement.

---

### 6. Retrieval-Augmented Grounding (RAG) Over LLM Fine-Tuning
* **Context**: We could have fine-tuned an open-weight model (e.g. Llama-3-8B) on AppleSupport tweets.
* **Decision**: Adopted few-shot RAG over a small set of written resolutions.
* **Rationale**: Support policies, iOS versions, and official URLs change constantly. Fine-tuned models suffer from knowledge cutoffs and parametric hallucination (fabricating non-existent URLs like `apple.com/fix-my-phone`). RAG provides strict provenance: replies can be traced to a source entry.

---

### 7. In-Process BM25 Retriever Over External Heavy Vector Databases
* **Context**: Standard RAG tutorials default to running Chroma, Pinecone, or Qdrant daemons.
* **Decision**: Built a high-performance in-process BM25 retriever with intent-gated scoring using standard Python libraries.
* **Rationale**: Eliminates cold-start server dependencies, network latency, and heavyweight binary requirements. Any evaluator can clone the repository and run the full evaluation benchmark in **under 15 seconds** offline.

---

### 8. Test Set Split by Difficulty, Each Case Counted Once
* **Context**: An easy or repetitive test set hides failures.
* **Decision**: Wrote 142 cases across easy (48%), medium (32%) and hard (20%) tiers.
* **Correction**: This was previously 200 cases, padded with near-copies that differed only in case or punctuation. Those were removed because they counted the same result several times.

---

### 9. Separate Rubric Dimensions for the LLM Judge
* **Context**: A single "rate 1 to 5" score hides why a reply is bad.
* **Decision**: Score groundedness, tone and actionability separately, and do not combine them into one number.
* **Rationale**: A polite but wrong reply should not average out to a good score. Escalation is left out because it is measured directly against labels.

---

### 10. Check the Judge Against a Person
* **Context**: An LLM judge is only useful if it agrees with people.
* **Decision**: A person rates 50 replies without seeing the judge's scores, then agreement is measured.
* **Correction**: The agreement figures published earlier (κ = 0.627, r = 0.928) came from simulated ratings and were withdrawn. The study has not been run yet.

---

### 11. 280-Character Limit (Not Enforced Yet)
* **Context**: Replies are meant to fit in a tweet.
* **Status**: The rule-based checks mark down replies over 280 characters, but the agent does not shorten them, and a few template replies exceed the limit.

---

### 12. De-Emphasized Lexical ROUGE in Favor of Groundedness Metrics
* **Context**: NLP benchmarks frequently report ROUGE-1/ROUGE-L.
* **Decision**: Kept ROUGE as a diagnostic metric but explicitly warned against using it as a primary success metric.
* **Rationale**: In conversational support, multiple completely different responses can be equally valid (e.g. "Try a force restart by pressing Volume Up..." vs. "Please restart your iPhone and check if the Apple logo disappears"). ROUGE severely penalizes semantic paraphrases that are factually perfect.
