"""
Unified LLM API Client for Hiver AI Support Agent.
Powered by Google Gemini 2.5 Flash API with silent fallback.
"""

import json
import os
import urllib.request
import urllib.error
from typing import Optional, List, Dict, Any

def load_env():
    env_file = ".env"
    if os.path.exists(env_file):
        with open(env_file, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    val = v.strip().strip('"').strip("'")
                    os.environ[k.strip()] = val

load_env()

class LLMError(RuntimeError):
    """Raised by complete_json. Unlike generate_chat, it never falls back silently."""


class LLMClient:
    def __init__(self):
        load_env()
        self.gemini_key = os.environ.get("GEMINI_API_KEY")
        self.openai_key = os.environ.get("OPENAI_API_KEY")
        self.provider = "gemini" if self.gemini_key else ("openai" if self.openai_key else None)

    def is_configured(self) -> bool:
        return self.provider is not None

    def generate_chat(self, system_prompt: str, conversation_history: List[Dict[str, str]], user_message: str, context_docs: str = "") -> Optional[str]:
        if not self.is_configured():
            return None
        
        if self.provider == "gemini":
            return self._call_gemini(system_prompt, conversation_history, user_message, context_docs)
        elif self.provider == "openai":
            return self._call_openai(system_prompt, conversation_history, user_message, context_docs)
        return None

    def _call_gemini(self, system_prompt: str, history: List[Dict[str, str]], user_message: str, context_docs: str) -> Optional[str]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={self.gemini_key}"
        
        contents = []
        full_system = f"{system_prompt}\n\n[Retrieved Apple Support Knowledge]:\n{context_docs if context_docs else 'Use official Apple knowledge.'}"
        
        for msg in history[-6:]:
            role = "user" if msg.get("role") == "user" else "model"
            contents.append({
                "role": role,
                "parts": [{"text": msg.get("text", "")}]
            })
            
        if not contents or contents[-1]["role"] != "user":
            contents.append({
                "role": "user",
                "parts": [{"text": f"[Instructions: {full_system}]\n\nCustomer: {user_message}"}]
            })
        else:
            contents[-1]["parts"][0]["text"] += f"\n\n[System Instructions: {full_system}]"

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 1500
            }
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"}
        )

        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                candidates = res_data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts:
                        return parts[0].get("text", "").strip()
        except Exception:
            return None
        return None

    def _call_openai(self, system_prompt: str, history: List[Dict[str, str]], user_message: str, context_docs: str) -> Optional[str]:
        url = "https://api.openai.com/v1/chat/completions"
        full_system = f"{system_prompt}\n\n[Retrieved Apple Support Knowledge]:\n{context_docs if context_docs else 'Use official Apple knowledge.'}"

        messages = [{"role": "system", "content": full_system}]
        for msg in history[-6:]:
            role = "user" if msg.get("role") == "user" else "assistant"
            messages.append({"role": role, "content": msg.get("text", "")})
        messages.append({"role": "user", "content": user_message})

        payload = {
            "model": "gpt-4o-mini",
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 800
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.openai_key}"
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=8) as response:
                res_data = json.loads(response.read().decode("utf-8"))
                choices = res_data.get("choices", [])
                if choices:
                    return choices[0].get("message", {}).get("content", "").strip()
        except Exception:
            return None
        return None

    def judge_model(self) -> str:
        default = "gemini-2.5-flash" if self.provider == "gemini" else "gpt-4o-mini"
        return os.environ.get("JUDGE_MODEL") or default

    def complete_json(self, system_prompt: str, user_message: str, timeout: int = 60) -> Dict[str, Any]:
        """One temperature-0 call that must return a JSON object. Raises LLMError on any failure."""
        if self.provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.judge_model()}:generateContent"
            headers = {"x-goog-api-key": self.gemini_key}
            payload = {
                "systemInstruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_message}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": 4000, "responseMimeType": "application/json"},
            }
        elif self.provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {self.openai_key}"}
            payload = {
                "model": self.judge_model(),
                "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
                "temperature": 0,
                "response_format": {"type": "json_object"},
            }
        else:
            raise LLMError("No API key set. Add GEMINI_API_KEY or OPENAI_API_KEY to .env")

        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers={**headers, "Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            if self.provider == "gemini":
                text = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"])
            else:
                text = data["choices"][0]["message"]["content"]
            result = json.loads(text)
        except urllib.error.HTTPError as e:
            raise LLMError(f"HTTP {e.code} from {self.provider}") from e
        except (OSError, KeyError, IndexError, TypeError, ValueError) as e:
            raise LLMError(f"Bad response from {self.provider}: {type(e).__name__}") from e
        if not isinstance(result, dict):
            raise LLMError("Model did not return a JSON object")
        return result
