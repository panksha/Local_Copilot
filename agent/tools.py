"""
Tool registry — all tools the agent can call autonomously.
The agent emits [TOOL: tool_name(args)] and core.py executes them here.
"""

import os
import re
import subprocess
import glob as glob_module
import urllib.request
import urllib.error
import datetime
from typing import Dict, Any


# ──────────────────────────────────────────────
# Tool implementations
# ──────────────────────────────────────────────

def read_file(path: str) -> str:
    """Read the full contents of a file (up to 8000 chars)."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        if len(content) > 8000:
            content = content[:8000] + "\n... [truncated — file has more content]"
        return content
    except Exception as e:
        return f"ERROR reading file: {e}"


def read_file_lines(path: str, start: int, end: int) -> str:
    """Read a specific line range from a file (1-indexed, inclusive)."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        start = max(1, start)
        end = min(len(lines), end)
        selected = lines[start - 1:end]
        return f"Lines {start}-{end} of {path}:\n" + "".join(selected)
    except Exception as e:
        return f"ERROR reading lines: {e}"


def write_file(path: str, content: str) -> str:
    """Write (overwrite) content to a file, creating parent directories if needed."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        line_count = content.count("\n") + 1
        return f"✅ File written: {path} ({line_count} lines)"
    except Exception as e:
        return f"ERROR writing file: {e}"


def append_file(path: str, content: str) -> str:
    """Append content to the end of a file without overwriting."""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(content)
        return f"✅ Content appended to: {path}"
    except Exception as e:
        return f"ERROR appending to file: {e}"


def replace_in_file(path: str, old_text: str, new_text: str) -> str:
    """Find and replace a specific string inside a file."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        if old_text not in content:
            return f"❌ Text not found in {path}: '{old_text[:80]}...'"
        count = content.count(old_text)
        new_content = content.replace(old_text, new_text)
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        return f"✅ Replaced {count} occurrence(s) in {path}"
    except Exception as e:
        return f"ERROR replacing in file: {e}"


def delete_file(path: str) -> str:
    """Delete a file (not directories)."""
    BLOCKED_PATHS = ["system32", "windows", "program files", ".env", "config.py"]
    path_lower = path.lower()
    for blocked in BLOCKED_PATHS:
        if blocked in path_lower:
            return f"❌ BLOCKED: refusing to delete protected path: {path}"
    try:
        if not os.path.isfile(path):
            return f"❌ Not a file or does not exist: {path}"
        os.remove(path)
        return f"✅ Deleted: {path}"
    except Exception as e:
        return f"ERROR deleting file: {e}"


def list_files(directory: str) -> str:
    """List files and directories inside a path, with sizes."""
    try:
        entries = os.listdir(directory)
        if not entries:
            return "(empty directory)"
        lines = []
        for e in sorted(entries):
            full = os.path.join(directory, e)
            if os.path.isdir(full):
                lines.append(f"[DIR]  {e}/")
            else:
                size = os.path.getsize(full)
                lines.append(f"[FILE] {e}  ({size} bytes)")
        return "\n".join(lines)
    except Exception as e:
        return f"ERROR listing directory: {e}"


def create_directory(path: str) -> str:
    """Create a directory (and all parent directories)."""
    try:
        os.makedirs(path, exist_ok=True)
        return f"✅ Directory created: {path}"
    except Exception as e:
        return f"ERROR creating directory: {e}"


def search_files(directory: str, pattern: str) -> str:
    """Search for files matching a glob pattern recursively."""
    try:
        matches = glob_module.glob(
            os.path.join(directory, "**", pattern), recursive=True
        )
        if not matches:
            return "No files found matching pattern."
        return "\n".join(sorted(matches)[:50])
    except Exception as e:
        return f"ERROR searching files: {e}"


def get_file_info(path: str) -> str:
    """Get metadata about a file: size, line count, last modified."""
    try:
        if not os.path.exists(path):
            return f"❌ Path does not exist: {path}"
        stat = os.stat(path)
        size = stat.st_size
        modified = datetime.datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        if os.path.isdir(path):
            children = len(os.listdir(path))
            return f"Directory: {path}\nChildren: {children}\nModified: {modified}"
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        return (
            f"File: {path}\n"
            f"Size: {size:,} bytes\n"
            f"Lines: {len(lines):,}\n"
            f"Modified: {modified}"
        )
    except Exception as e:
        return f"ERROR getting file info: {e}"


def fetch_url(url: str) -> str:
    """Fetch content from a URL (web page, API, documentation)."""
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "LocalCopilot/2.0 (AI Agent)"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            content = resp.read().decode("utf-8", errors="replace")
        if len(content) > 6000:
            content = content[:6000] + "\n... [truncated]"
        return content
    except urllib.error.HTTPError as e:
        return f"ERROR: HTTP {e.code} — {e.reason} for URL: {url}"
    except Exception as e:
        return f"ERROR fetching URL: {e}"


def install_package(package: str) -> str:
    """Install a Python package using pip."""
    # Sanitize: only allow simple package names (letters, digits, dash, underscore, dot, ==, >=, <=)
    if not re.match(r'^[\w\-\.\=\>\<\!]+$', package.strip()):
        return f"❌ BLOCKED: invalid package name format: '{package}'"
    try:
        result = subprocess.run(
            ["python", "-m", "pip", "install", package.strip()],
            capture_output=True, text=True, timeout=120
        )
        output = result.stdout + result.stderr
        if len(output) > 3000:
            output = output[-3000:]  # Keep tail (most relevant for errors)
        return output.strip() or "(no output)"
    except subprocess.TimeoutExpired:
        return "ERROR: pip install timed out after 120 seconds"
    except Exception as e:
        return f"ERROR installing package: {e}"


def run_shell(command: str) -> str:
    """Run a shell command and return its output."""
    BLOCKED = [
        "rm -rf /", "rm -rf ~", "del /f /s /q c:\\",
        "format c:", "shutdown", "reboot", "mkfs", "dd if=",
        ":(){:|:&};:", "fork bomb"
    ]
    cmd_lower = command.lower().strip()
    for blocked in BLOCKED:
        if blocked.lower() in cmd_lower:
            return f"❌ BLOCKED: dangerous command detected: '{blocked}'"
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True,
            text=True, timeout=60
        )
        output = (result.stdout + result.stderr).strip()
        if len(output) > 4000:
            output = output[:4000] + "\n... [truncated]"
        if result.returncode != 0 and not output:
            output = f"(command exited with code {result.returncode}, no output)"
        return output or "(no output)"
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out after 60 seconds"
    except Exception as e:
        return f"ERROR running command: {e}"


# ──────────────────────────────────────────────
# Tool registry
# ──────────────────────────────────────────────

TOOLS: Dict[str, Dict[str, Any]] = {
    "read_file": {
        "fn": read_file,
        "description": 'read_file("/path/to/file") — Read the full contents of a file',
    },
    "read_file_lines": {
        "fn": read_file_lines,
        "description": 'read_file_lines("/path/to/file", 10, 50) — Read lines 10–50 of a file',
    },
    "write_file": {
        "fn": write_file,
        "description": 'write_file("/path/to/file", "content") — Write/overwrite a file with new content',
    },
    "append_file": {
        "fn": append_file,
        "description": 'append_file("/path/to/file", "content") — Append content to a file',
    },
    "replace_in_file": {
        "fn": replace_in_file,
        "description": 'replace_in_file("/path/to/file", "old text", "new text") — Find and replace in a file',
    },
    "delete_file": {
        "fn": delete_file,
        "description": 'delete_file("/path/to/file") — Delete a file',
    },
    "list_files": {
        "fn": list_files,
        "description": 'list_files("/path/to/dir") — List all files and subdirectories',
    },
    "create_directory": {
        "fn": create_directory,
        "description": 'create_directory("/path/to/dir") — Create a directory',
    },
    "search_files": {
        "fn": search_files,
        "description": 'search_files("/path/to/dir", "*.py") — Search for files by glob pattern',
    },
    "get_file_info": {
        "fn": get_file_info,
        "description": 'get_file_info("/path/to/file") — Get file size, line count, last modified',
    },
    "fetch_url": {
        "fn": fetch_url,
        "description": 'fetch_url("https://example.com") — Fetch content from a URL or API',
    },
    "install_package": {
        "fn": install_package,
        "description": 'install_package("requests") — Install a Python package using pip',
    },
    "run_shell": {
        "fn": run_shell,
        "description": 'run_shell("command") — Run any shell command and return its output',
    },
    "search_memory": {
        "fn": None,  # Injected at runtime to avoid circular import
        "description": 'search_memory("query") — Search agent long-term memory for past context',
    },
}

# Late-bind search_memory to avoid circular import (memory → tools → memory)
def _init_memory_tool():
    from agent.memory import search_memory
    TOOLS["search_memory"]["fn"] = search_memory

_init_memory_tool()



# ──────────────────────────────────────────────
# Tool call parser
# ──────────────────────────────────────────────

# Matches [TOOL: name(args)] with multi-line support
TOOL_PATTERN = re.compile(r'\[TOOL:\s*(\w+)\(([\s\S]*?)\)\]', re.DOTALL)


def parse_and_execute_tools(text: str) -> tuple[str, bool]:
    """
    Scan LLM output for [TOOL: name(args)] calls.
    Execute each tool and return (result_text, had_tool_calls).
    """
    matches = TOOL_PATTERN.findall(text)
    if not matches:
        return text, False

    results = []
    for tool_name, raw_args in matches:
        tool_name = tool_name.strip()
        if tool_name not in TOOLS:
            results.append(f"[TOOL RESULT: unknown tool '{tool_name}'] — available tools: {', '.join(TOOLS.keys())}")
            continue

        try:
            # Safe argument parsing — allow strings and numbers only
            args = eval(f"({raw_args},)", {"__builtins__": {}})
            output = TOOLS[tool_name]["fn"](*args)
        except SyntaxError as e:
            # Attempt a desperate fix for multi-line unescaped strings
            try:
                fixed_args = raw_args.strip()
                if fixed_args.startswith('"') and fixed_args.endswith('"'):
                    fixed_args = '"""' + fixed_args[1:-1] + '"""'
                elif fixed_args.startswith("'") and fixed_args.endswith("'"):
                    fixed_args = '"""' + fixed_args[1:-1] + '"""'
                args = eval(f"({fixed_args},)", {"__builtins__": {}})
                output = TOOLS[tool_name]["fn"](*args)
            except Exception:
                output = f"ERROR: bad tool syntax — {e}. Hint: use triple quotes `\"\"\"` for multi-line strings! Raw args were: {raw_args!r}"
        except TypeError as e:
            output = f"ERROR: wrong number of arguments — {e}"
        except Exception as e:
            output = f"ERROR calling tool: {e}"

        results.append(f"[TOOL RESULT: {tool_name}]\n{output}")

    combined = text + "\n\n" + "\n\n".join(results)
    return combined, True