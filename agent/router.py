"""
Smart router — picks the best model for a given task.
Caches available models to avoid hitting Ollama on every request.
"""

import time
import requests
from config import OLLAMA_TAGS_URL, MODELS

# Cache available models for 30 seconds to avoid per-request Ollama calls
_model_cache: set = set()
_cache_time: float = 0.0
_CACHE_TTL = 30.0


def get_available_models() -> set:
    """Return set of currently available Ollama models (cached for 30s)."""
    global _model_cache, _cache_time
    now = time.time()
    if now - _cache_time < _CACHE_TTL and _model_cache:
        return _model_cache
    try:
        resp = requests.get(OLLAMA_TAGS_URL, timeout=3)
        data = resp.json()
        _model_cache = {m["name"] for m in data.get("models", [])}
        _cache_time = now
        return _model_cache
    except Exception:
        return _model_cache or set()


# ──────────────────────────────────────────────
# Keyword sets for routing
# ──────────────────────────────────────────────

_CODER_KEYWORDS = {
    # Languages
    "python", "javascript", "typescript", "java", "kotlin", "swift",
    "rust", "go", "golang", "c++", "cpp", "c#", "csharp", "php",
    "ruby", "bash", "shell", "powershell", "html", "css", "scss",
    "sql", "nosql", "graphql", "dockerfile", "yaml", "toml",
    # Actions
    "code", "function", "class", "method", "bug", "fix", "debug",
    "refactor", "write", "implement", "script", "program", "snippet",
    "error", "exception", "syntax", "import", "module", "package",
    "test", "unit test", "pytest", "unittest", "assert",
    "api", "endpoint", "route", "request", "response", "http",
    "algorithm", "loop", "array", "list", "dict", "dictionary",
    "json", "xml", "csv", "parse", "regex", "pattern",
    "async", "await", "thread", "concurrency", "async def",
    "install", "pip", "npm", "yarn", "requirements",
    # File tasks
    "read file", "write file", "create file", "edit file", "update file",
    "read the file", "open file", "save file", "modify", "change the code",
}

_PLANNER_KEYWORDS = {
    "plan", "design", "architect", "architecture", "structure",
    "think", "compare", "explain", "how does", "how do", "why",
    "what is", "what are", "difference between", "pros and cons",
    "strategy", "approach", "roadmap", "overview", "summary",
    "review", "analyze", "analyse", "summarize", "evaluate",
    "step by step", "steps", "reasoning", "best way", "best practice",
    "should i", "recommend", "advice", "guide", "tutorial",
    "tradeoff", "trade-off", "when to use", "use case",
}

_FILE_KEYWORDS = {
    "read", "file", "folder", "directory", "path", "create", "delete",
    "move", "rename", "copy", "list files",
}


def _message_length(task: str) -> str:
    """Classify task length as 'short', 'medium', or 'long'."""
    words = len(task.split())
    if words < 10:
        return "short"
    elif words < 40:
        return "medium"
    return "long"


def route_task(task: str) -> str:
    """
    Return the model name best suited for this task.
    Falls back gracefully if preferred model is unavailable.
    """
    available = get_available_models()
    task_lower = task.lower()

    def pick(preferred_role: str, fallback_role: str = "fast") -> str:
        preferred = MODELS.get(preferred_role, "")
        if preferred and preferred in available:
            return preferred
        fallback = MODELS.get(fallback_role, "")
        if fallback and fallback in available:
            return fallback
        # Last resort: return first available model
        return next(iter(available), preferred or "llama3.1:8b")

    # Short messages → fast model always
    if _message_length(task) == "short" and not any(
        kw in task_lower for kw in _CODER_KEYWORDS | _PLANNER_KEYWORDS
    ):
        return pick("fast", "coder")

    # Code / file tasks → coder
    coder_score = sum(1 for kw in _CODER_KEYWORDS if kw in task_lower)
    planner_score = sum(1 for kw in _PLANNER_KEYWORDS if kw in task_lower)

    if coder_score >= planner_score and coder_score > 0:
        return pick("coder", "fast")

    if planner_score > 0:
        return pick("planner", "chat")

    # Default
    return pick("chat", "fast")