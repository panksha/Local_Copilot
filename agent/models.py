"""
Model layer -- communicates with the Ollama /api/chat endpoint.
Supports streaming (SSE yield) and blocking modes.
"""

import json
import requests
from typing import List, Generator
from config import OLLAMA_CHAT_URL

JUNK_TOKENS = [
    "[Inst]", "[/Inst]", "[PYTHON]", "[/PYTHON]",
    "[TESTS]", "[/TESTS]",
    "<|assistant|>", "<|user|>", "<|system|>", "<|im_start|>", "<|im_end|>",
    "```python", "```javascript", "```typescript",
    "```html", "```css", "```sql", "```bash", "```",
]


def clean(text: str) -> str:
    for tok in JUNK_TOKENS:
        text = text.replace(tok, "")
    lines = text.strip().split("\n")
    if lines and lines[0].strip().lower() in {"python", "javascript", "bash", "sql"}:
        lines = lines[1:]
    return "\n".join(lines).strip()


def call_model(model: str, messages: List[dict], stream: bool = False):
    """
    Call Ollama /api/chat.
    stream=True  -> yields text chunks (Generator)
    stream=False -> returns full response string
    """
    payload = {"model": model, "messages": messages, "stream": stream}
    if stream:
        return _stream(payload)
    return _blocking(payload)


def _blocking(payload: dict) -> str:
    try:
        resp = requests.post(OLLAMA_CHAT_URL, json=payload, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        text = data.get("message", {}).get("content", "")
        return clean(text)
    except requests.exceptions.ConnectionError:
        return "ERROR: Cannot connect to Ollama. Is it running? (ollama serve)"
    except Exception as e:
        return f"ERROR: {e}"


def _stream(payload: dict) -> Generator[str, None, None]:
    try:
        with requests.post(OLLAMA_CHAT_URL, json=payload, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    chunk = data.get("message", {}).get("content", "")
                    if chunk:
                        yield chunk
                    if data.get("done"):
                        break
                except json.JSONDecodeError:
                    continue
    except requests.exceptions.ConnectionError:
        yield "ERROR: Cannot connect to Ollama. Is it running? (ollama serve)"
    except Exception as e:
        yield f"ERROR: {e}"
