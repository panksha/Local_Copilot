import json
import time
import uuid
import requests
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from agent.core import agent_run
from agent.memory import clear_memory, get_memory_count
from agent.session import clear_session
from config import OLLAMA_TAGS_URL, MODELS

app = FastAPI(title="Local Copilot", version="3.0")
_start_time = time.time()

# Allow Cursor / VS Code to reach the server from any origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/")
def home():
    return {
        "message": "Local Copilot v3.0 running",
        "models": MODELS,
        "uptime_seconds": round(time.time() - _start_time),
    }


# ---------------------------------------------------------------------------
# GET /status — system overview
# ---------------------------------------------------------------------------
@app.get("/status")
def status():
    """Show model availability, memory count, and server uptime."""
    try:
        resp = requests.get(OLLAMA_TAGS_URL, timeout=3)
        ollama_models = [m["name"] for m in resp.json().get("models", [])]
        ollama_online = True
    except Exception:
        ollama_models = []
        ollama_online = False

    model_status = {}
    for role, model_name in MODELS.items():
        model_status[role] = {
            "model": model_name,
            "available": model_name in ollama_models,
        }

    return {
        "status": "online",
        "version": "3.0",
        "uptime_seconds": round(time.time() - _start_time),
        "ollama_online": ollama_online,
        "models": model_status,
        "memory_entries": get_memory_count(),
    }


# ---------------------------------------------------------------------------
# GET /v1/models  -- required by Cursor and Continue.dev
# ---------------------------------------------------------------------------
@app.get("/v1/models")
def list_models():
    try:
        resp = requests.get(OLLAMA_TAGS_URL, timeout=5)
        ollama_models = resp.json().get("models", [])
    except Exception:
        ollama_models = []

    model_list = [
        {"id": m["name"], "object": "model", "owned_by": "ollama"}
        for m in ollama_models
    ]

    # Add virtual local-copilot model so Continue.dev doesn't reject it
    virtual_ids = {m["id"] for m in model_list}
    for virtual in ["local-copilot", "local-copilot-coder", "local-copilot-planner"]:
        if virtual not in virtual_ids:
            model_list.insert(0, {"id": virtual, "object": "model", "owned_by": "local"})

    return {"object": "list", "data": model_list}


# ---------------------------------------------------------------------------
# POST /v1/chat/completions  -- OpenAI-compatible (streaming + non-streaming)
# ---------------------------------------------------------------------------
@app.post("/v1/chat/completions")
async def chat_completions(request: Request):
    body = await request.json()
    messages = body.get("messages", [])
    stream   = body.get("stream", False)

    # Extract user message
    user_message = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            user_message = m.get("content", "")
            break

    # Use stable session id from first user message
    first_user = next((m["content"] for m in messages if m.get("role") == "user"), "")
    session_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, first_user or str(time.time())))

    if stream:
        return StreamingResponse(
            _sse_generator(user_message, session_id),
            media_type="text/event-stream"
        )

    response_text = agent_run(user_message, session_id=session_id, stream=False)
    return _openai_response(response_text)


def _sse_generator(user_message: str, session_id: str):
    """Yield OpenAI-compatible SSE chunks."""
    completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
    for chunk in agent_run(user_message, session_id=session_id, stream=True):
        payload = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "model": "local-copilot",
            "choices": [{
                "delta": {"role": "assistant", "content": chunk},
                "index": 0,
                "finish_reason": None
            }]
        }
        yield f"data: {json.dumps(payload)}\n\n"

    done_payload = {
        "id": completion_id,
        "object": "chat.completion.chunk",
        "model": "local-copilot",
        "choices": [{"delta": {}, "index": 0, "finish_reason": "stop"}]
    }
    yield f"data: {json.dumps(done_payload)}\n\n"
    yield "data: [DONE]\n\n"


def _openai_response(text: str):
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
        "object": "chat.completion",
        "model": "local-copilot",
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": text},
            "finish_reason": "stop"
        }]
    }


# ---------------------------------------------------------------------------
# POST /chat — simple JSON chat (no OpenAI wrapping, good for direct testing)
# ---------------------------------------------------------------------------
@app.post("/chat")
async def simple_chat(request: Request):
    body = await request.json()
    message = body.get("message", "")
    session_id = body.get("session_id", str(uuid.uuid4()))
    if not message:
        return JSONResponse({"error": "message is required"}, status_code=400)
    response = agent_run(message, session_id=session_id, stream=False)
    return {"session_id": session_id, "response": response}


# ---------------------------------------------------------------------------
# Simple browser-friendly GET endpoint
# ---------------------------------------------------------------------------
@app.get("/ask")
def ask(q: str):
    session_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, q))
    response = agent_run(q, session_id=session_id, stream=False)
    return {"query": q, "response": response}


# ---------------------------------------------------------------------------
# Utility endpoints
# ---------------------------------------------------------------------------
@app.delete("/memory")
def wipe_memory():
    clear_memory()
    return {"message": "Memory cleared"}


@app.delete("/session/{session_id}")
def wipe_session(session_id: str):
    clear_session(session_id)
    return {"message": f"Session {session_id} cleared"}
