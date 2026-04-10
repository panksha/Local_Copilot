# Local Copilot — Setup Guide

## 1. Install Dependencies

```bash
cd c:\Users\Admin\Documents\Agent\Local_Copilot
pip install -r requirements.txt
```

## 2. Make Sure Ollama is Running

Open a terminal and run:
```bash
ollama serve
```
Leave this running in the background.

## 3. Start the Agent Server

Double-click **`start.bat`** — or run:
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The server starts at: `http://localhost:8000`

Verify it works:
- Browser: http://localhost:8000
- Models list: http://localhost:8000/v1/models
- Quick test: http://localhost:8000/ask?q=write a python hello world

---

## 4. Connect VS Code (Continue.dev)

1. Install the **Continue** extension from VS Code Marketplace
2. Open Continue sidebar → click the **gear icon** (settings)
3. Edit `config.json` and add:

```json
{
  "models": [
    {
      "title": "Local Copilot",
      "provider": "openai",
      "model": "local-copilot",
      "apiBase": "http://localhost:8000",
      "apiKey": "local"
    }
  ]
}
```

4. Save and reload Continue — you'll see "Local Copilot" in the model selector.

---

## 5. Connect Cursor

1. Open Cursor → `File > Preferences > Cursor Settings`
2. Go to **Models** tab
3. Scroll down to **OpenAI API Key** section, click **"Add Model"**
4. Set:
   - **Model name**: `local-copilot`
   - **API Base URL**: `http://localhost:8000`
   - **API Key**: `local` (any non-empty string)
5. Click Save — select "local-copilot" from the model dropdown in chat.

---

## 6. Model Roles

| Role | Model | Trigger |
|---|---|---|
| 🧠 Planner | `deepseek-r1:14b` | "plan", "design", "explain", "compare" |
| 💻 Coder | `qwen2.5-coder:14b` | "code", "function", "debug", "fix", "refactor" |
| 🗣️ Chat | `claude-sonnet4.6` | General questions |
| ⚡ Fast | `llama3.1:8b` | Quick/short tasks |

The router picks the model **automatically** based on your message — no manual switching needed.

---

## 7. Agent Tools (Autonomous Actions)

The agent can call these tools on its own when needed:

| Tool | What it does |
|---|---|
| `read_file("/path")` | Read any file |
| `write_file("/path", "content")` | Write/create a file |
| `list_files("/path")` | List directory contents |
| `search_files("/path", "*.py")` | Find files by pattern |
| `run_shell("command")` | Run shell commands |

**Example prompt:** *"Read my main.py and fix the import error"*
The agent will automatically read the file, identify the issue, and write the fix.

---

## 8. Useful API Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `/` | GET | Health check |
| `/v1/models` | GET | List available models |
| `/v1/chat/completions` | POST | OpenAI-compatible chat (streaming supported) |
| `/ask?q=...` | GET | Quick question via browser |
| `/memory` | DELETE | Wipe long-term memory |
| `/session/{id}` | DELETE | Clear a specific conversation |
