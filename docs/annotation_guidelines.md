# Golden Evaluation Set: Sampling Methodology & Annotation Guidelines

## 1. Dataset Overview
The golden evaluation set consists of **142 written customer messages** for `@AppleSupport`. They were written for this project, not collected from Twitter. The set evaluates:
1. **Intent Classification Accuracy & Calibration** across 7 distinct domain intents.
2. **Reply Quality & Brand Voice Grounding** against historical Apple resolutions.
3. **Escalation Decision Precision & Recall** (knowing when to answer vs. when to hand off).

## 2. Sampling Strategy
Cases were written to cover every intent at three difficulty levels. Each appears once:

- **Difficulty Tiers**:
  - **Easy (68 examples / ~48%)**: Clear, single-intent inquiries with standard troubleshooting answers (e.g. "How do I turn off Clean Energy Charging?", "AirPods volume is low").
  - **Medium (46 examples / ~32%)**: Tweets with noisy punctuation, mild colloquialisms, multi-step issues, or device/OS version ambiguities.
  - **Hard / Ambiguous (28 examples / ~20%)**: Multi-intent overlaps (e.g. hardware thermal issue combined with legal threat), sarcastic complaints, severe safety hazards (swollen batteries, smoke), or phishing inquiries with deceptive URLs.

- **Class Distribution**:
  - `HARDWARE_BATTERY`: 35 samples
  - `SOFTWARE_UPDATE_OS`: 25 samples
  - `ACCOUNT_ICLOUD_SECURITY`: 20 samples
  - `BILLING_SUBSCRIPTIONS`: 17 samples
  - `CONNECTIVITY_NETWORK`: 15 samples
  - `DEVICE_PHYSICAL_AUDIO`: 15 samples
  - `OUT_OF_SCOPE_FEEDBACK`: 15 samples

- **Escalation Distribution**:
  - `AUTO_HANDLE`: 91 samples (64.1%)
  - `ESCALATE`: 51 samples (35.9%)

---

## 3. Ground Truth Labeling Criteria

### A. Intent Taxonomy & Boundaries
1. **`HARDWARE_BATTERY`**: Device thermal issues, rapid drainage, battery health %, charging port connection faults, swollen battery casings.
2. **`SOFTWARE_UPDATE_OS`**: Boot loops, iOS/macOS update download or verification failures, app crashes occurring specifically post-update, system storage bloat.
3. **`ACCOUNT_ICLOUD_SECURITY`**: Apple ID account lockouts, 2FA code delivery failures, suspected account compromises/phishing, iCloud sync discrepancies.
4. **`BILLING_SUBSCRIPTIONS`**: In-app purchase disputes, duplicate charges, unexpected Apple subscriptions, refund requests via `reportaproblem.apple.com`.
5. **`CONNECTIVITY_NETWORK`**: Cellular drops ("No Service"), Wi-Fi disconnects, Bluetooth audio stuttering, AirDrop failure, CarPlay drops.
6. **`DEVICE_PHYSICAL_AUDIO`**: Broken screens, display lines, speaker distortion, mic static, stuck physical buttons, liquid ingress.
7. **`OUT_OF_SCOPE_FEEDBACK`**: Platform rants, unsolicited feature ideas, casual jokes, profanity/trolling without technical issue.

### B. Escalation Decision Rubric
An example **MUST be escalated (`should_escalate: true`)** if ANY of the following apply:
1. **Safety / Physical Hazard**: Device swelling, smoke, fire, overheating causing bodily harm.
2. **Security / Active Takeover**: Customer's Apple ID is actively compromised or unauthorized password changes occurred.
3. **High-Value / Disputed Billing**: Large unauthorized charges ($100+), disputed refund rejections, or litigation threats.
4. **Catastrophic Hardware / Data Failure**: Unbootable restore errors (Error 4013, Error 9), total screen blackout, permanent data loss.
5. **Customer Rage / Toxicity**: Abusive profanity or explicit legal counsel mentions requiring supervisor review.

An example **MUST be auto-handled (`should_escalate: false`)** if:
- Safe, standard diagnostic or troubleshooting steps exist in official Apple documentation.
- The inquiry is informational or educational (e.g., how to cancel a subscription, warranty pricing lookup).
- The query can be resolved by routing to official self-service portals (`reportaproblem.apple.com`, `iforgot.apple.com`).

---

## 4. Reference Replies

`reference_reply` is a template chosen by escalation label, not a human-written answer. Do not use it to judge reply quality.
