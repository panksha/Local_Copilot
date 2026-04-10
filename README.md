# 🤖 Local Copilot

A fully local, privacy-first AI coding assistant that runs entirely on your machine using [Ollama](https://ollama.ai). No cloud API keys required. Integrates with **VS Code (Continue)** and **Cursor** via an OpenAI-compatible API.

---

## ✨ Features

- **Multi-model routing** — automatically picks the best local model based on your prompt
- **Autonomous agent tools** — reads, writes, and runs files and shell commands
- **Persistent memory** — remembers context across sessions using ChromaDB
- **OpenAI-compatible API** — drop-in replacement for any OpenAI-based tool
- **Streaming support** — token-by-token streaming like ChatGPT
- **100% local** — no data leaves your machine

---

## 🧠 Model Roles

| Role | Default Model | Triggered by |
|------|--------------|-------------|
| 🧠 Planner | `deepseek-r1:14b` | "plan", "design", "explain", "compare" |
| 💻 Coder | `qwen2.5-coder:14b` | "code", "function", "debug", "fix", "refactor" |
| 🗣️ Chat | `llama3:latest` | General questions |
| ⚡ Fast | `llama3.1:8b` | Quick / short tasks |

The router picks the model **automatically** — no manual switching needed.

---

## 🚀 Quick Start

### Prerequisites

1. Install [Ollama](https://ollama.ai/download)
2. Pull the models you want to use:
   ```bash
   ollama pull deepseek-r1:14b
   ollama pull qwen2.5-coder:14b
   ollama pull llama3.1:8b
   ollama pull llama3
   ```
3. Make sure Ollama is running:
   ```bash
   ollama serve
   ```

### Installation

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/Local_Copilot.git
cd Local_Copilot

# Install dependencies
pip install -r requirements.txt

# Configure your environment
cp .env.example .env
# Edit .env to set your preferred models
```

### Start the Server

**Windows:**
```bat
.\start.bat
```

**Or directly:**
```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

The server starts at: **`http://localhost:8000`**

---

## 🔌 IDE Integration

### VS Code — Continue Extension

1. Install the [Continue](https://marketplace.visualstudio.com/items?itemName=Continue.continue) extension
2. Open **Continue settings** → edit `config.json` and add:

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

3. Save and reload — select **"Local Copilot"** from the model dropdown.

### Cursor

1. Go to `File > Preferences > Cursor Settings > Models`
2. Click **"Add Model"** and set:
   - **Model name:** `local-copilot`
   - **API Base URL:** `http://localhost:8000`
   - **API Key:** `local`
3. Save and select `local-copilot` in the chat panel.

---

## 🛠️ Agent Tools

The agent can autonomously call these tools when needed:

| Tool | Description |
|------|-------------|
| `read_file("/path")` | Read any file |
| `write_file("/path", content)` | Write / create a file |
| `append_file("/path", content)` | Append to an existing file |
| `replace_in_file("/path", old, new)` | Replace text in a file |
| `delete_file("/path")` | Delete a file |
| `list_files("/path")` | List directory contents |
| `search_files("/path", "*.py")` | Find files by pattern |
| `run_shell("command")` | Run any shell command |
| `fetch_url("https://...")` | Fetch content from a URL |
| `install_package("name")` | Install a Python package |

**Example:** *"Read my main.py and fix the import error"* — the agent will read the file, identify the issue, and write the fix automatically.

---

## 📡 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Health check |
| `/v1/models` | GET | List available models |
| `/v1/chat/completions` | POST | OpenAI-compatible chat (streaming supported) |
| `/ask?q=...` | GET | Quick question via browser |
| `/memory` | DELETE | Wipe long-term memory |
| `/session/{id}` | DELETE | Clear a specific conversation |

**Quick test in browser:**
```
http://localhost:8000/ask?q=write a python hello world
```

---

## 📁 Project Structure

```
Local_Copilot/
├── app.py              # FastAPI app & API endpoints
├── config.py           # Configuration loader
├── requirements.txt    # Python dependencies
├── start.bat           # Windows startup script
├── .env.example        # Environment variable template
└── agent/
    ├── core.py         # Main agent loop
    ├── router.py       # Model router (picks best model per prompt)
    ├── tools.py        # Agent tools (file I/O, shell, etc.)
    ├── memory.py       # ChromaDB persistent memory
    ├── session.py      # Per-session conversation history
    └── models.py       # Model definitions & Ollama client
```

---

## ⚙️ Configuration

Copy `.env.example` to `.env` and adjust to your setup:

```env
OLLAMA_BASE_URL=http://localhost:11434

MODEL_PLANNER=deepseek-r1:14b
MODEL_CODER=qwen2.5-coder:14b
MODEL_CHAT=llama3:latest
MODEL_FAST=llama3.1:8b

CHROMA_PATH=./memory_db
PORT=8000
```

You only need to pull the models you actually use — lighter setups can use `llama3.1:8b` for all roles.

---

## 📄 License

MIT License — free to use, modify, and distribute.
