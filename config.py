import os
from dotenv import load_dotenv

load_dotenv()

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_URL = f"{OLLAMA_BASE_URL}/api/chat"
OLLAMA_GENERATE_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_TAGS_URL = f"{OLLAMA_BASE_URL}/api/tags"

CHROMA_PATH = os.getenv("CHROMA_PATH", "./memory_db")

MODELS = {
    "planner": os.getenv("MODEL_PLANNER", "deepseek-r1:14b"),
    "coder":   os.getenv("MODEL_CODER",   "qwen2.5-coder:14b"),
    "chat":    os.getenv("MODEL_CHAT",    "coney_/gpt-oss_claude-sonnet4.6:latest"),
    "fast":    os.getenv("MODEL_FAST",    "llama3.1:8b"),
}

PORT = int(os.getenv("PORT", 8000))