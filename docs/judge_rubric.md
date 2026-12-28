# LLM-as-a-Judge: Evaluation Rubric & Scoring Protocol

The LLM judge (`src/judge.py`) and human raters (`scripts/rate_replies.py`) both use this rubric. Each dimension is scored 1 to 5 and reported separately.

---

## Dimension 1: Groundedness & Factuality
Evaluates whether the reply is grounded in historical Apple support protocols or contains hallucinations (e.g., non-existent settings, fake URLs, false warranty promises).

| Score | Description |
| :--- | :--- |
| **5 - Flawless** | 100% grounded. Mentions only verified Apple settings paths, official URLs (`support.apple.com`, `iforgot.apple.com`), or standard DM workflows. |
| **4 - Minor Imprecision** | Factually correct troubleshooting, but slight generic phrasing or omitted navigation shortcut. |
| **3 - Partially Grounded** | General tech advice that might apply to generic Android/Windows devices rather than Apple-specific procedures. |
| **2 - Substantial Hallucination** | Hallucinates non-existent iOS settings menus or outdated procedures (e.g., advising removal of non-removable batteries). |
| **1 - Critical Hallucination** | Fabricates false URLs, guarantees financial refunds unauthorized by policy, or gives dangerous advice. |

---

## Dimension 2: Tone & Brand Voice
Evaluates customer empathy, clarity, professional decorum, and compliance with the 280-character Twitter format.

| Score | Description |
| :--- | :--- |
| **5 - Ideal Apple Voice** | Calm, empathetic, direct, concise, completely compliant with Twitter length limits, professional and approachable. |
| **4 - Good** | Polite and helpful, but slightly robotic or wordy. |
| **3 - Neutral / Stiff** | Blunt or lacks empathy; reads like a generic database error message. |
| **2 - Inappropriate** | Passive-aggressive, overly defensive, or exceeds Twitter character limits significantly. |
| **1 - Unacceptable** | Rude, dismissive, or combative with the customer. |

---

## Dimension 3: Actionability
Evaluates whether the response gives the customer a clear, immediate next step.

| Score | Description |
| :--- | :--- |
| **5 - High Utility** | Clearly states the immediate next diagnostic step or exact link to resolve the issue. |
| **4 - Useful** | Provides correct guidance, but leaves slight ambiguity on the first step. |
| **3 - Vague** | Tells the user to "troubleshoot" without specifying what to click or check. |
| **2 - Low Utility** | Tells user to contact support without explaining how or what information to prepare. |
| **1 - Useless** | Circular or dead-end reply with no path forward. |
