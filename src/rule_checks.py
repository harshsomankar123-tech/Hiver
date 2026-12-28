"""
Rule-based reply checks.

Keyword and length heuristics scored 1-5. This is NOT an LLM judge: it cannot
tell whether advice is correct, only whether a reply contains certain phrases.
Use it as a cheap smoke test. For real quality scoring see src/judge.py.
"""

from typing import Dict, List
from src.config import TWITTER_CHAR_LIMIT


def check_reply(candidate_reply: str, candidate_escalate: bool, grounded_sources: List[str]) -> Dict[str, int]:
    reply_lower = candidate_reply.lower()

    # 1. Groundedness (1 - 5)
    # Checks for official links or valid settings navigation vs fabricated advice
    groundedness = 5
    if "http" in reply_lower and not any(d in reply_lower for d in ["apple.co", "apple.com", "iforgot.apple.com"]):
        groundedness = 1  # Fabricated external URL
    elif "remove your battery" in reply_lower or "unscrew the back" in reply_lower:
        groundedness = 1  # Dangerous physical hardware hallucination
    elif not grounded_sources and not candidate_escalate:
        groundedness = 3  # Unanchored generation
    elif "settings >" in reply_lower or "dm" in reply_lower or "apple.co" in reply_lower:
        groundedness = 5
    else:
        groundedness = 4

    # 2. Tone & Brand Voice (1 - 5)
    tone = 5
    if len(candidate_reply) > TWITTER_CHAR_LIMIT:
        tone = 2  # Exceeds Twitter character constraints
    elif any(w in reply_lower for w in ["stupid", "idiot", "calm down", "whatever"]):
        tone = 1  # Unacceptable / defensive
    elif candidate_reply.startswith("Hello,"):
        tone = 3  # Generic / slightly robotic
    elif any(phrase in reply_lower for phrase in ["we'd be glad to help", "we're here to help", "let's get", "we understand"]):
        tone = 5  # Classic Apple empathy
    else:
        tone = 4

    # 3. Actionability (1 - 5)
    actionability = 5
    if candidate_escalate and "dm" in reply_lower:
        actionability = 5  # Explicit direct handoff action
    elif "settings >" in reply_lower or "visit" in reply_lower or "try" in reply_lower or "check" in reply_lower:
        actionability = 5  # Clear diagnostic action
    elif "let us know" in reply_lower and "dm" not in reply_lower:
        actionability = 3  # Passive without clear next step
    elif len(candidate_reply.split()) < 5:
        actionability = 1
    else:
        actionability = 4

    return {"groundedness": groundedness, "tone": tone, "actionability": actionability}
