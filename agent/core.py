"""
Agent core — orchestrates model calls, tool loops, memory, and streaming.
"""

import uuid
from typing import Generator
from agent.models import call_model
from agent.memory import save_memory, get_memory
from agent.router import route_task
from agent.tools import parse_and_execute_tools
from agent.session import get_history, add_message, init_session

MAX_TOOL_LOOPS = 10  # Up from 5 — allows complex multi-step tasks


def agent_run(user_input: str, session_id: str = None, stream: bool = False):
    """Entry point for the agent. Returns str (blocking) or Generator (streaming)."""
    if session_id is None:
        session_id = str(uuid.uuid4())

    init_session(session_id)

    # Inject relevant past memories as context
    memories = get_memory(user_input)
    if memories:
        add_message(session_id, "system", f"[Relevant past context from memory]\n{memories}")

    add_message(session_id, "user", user_input)
    model = route_task(user_input)

    if stream:
        return _stream_loop(session_id, model, user_input)
    return _blocking_loop(session_id, model, user_input)


def _blocking_loop(session_id: str, model: str, original_input: str) -> str:
    """
    Run the tool loop until the model produces a clean response or hits MAX_TOOL_LOOPS.
    Falls back to alternate model if primary fails.
    """
    messages = get_history(session_id)

    for loop_num in range(MAX_TOOL_LOOPS):
        response = call_model(model, messages, stream=False)

        # Detect model error and try fallback
        if response.startswith("ERROR:") and loop_num == 0:
            from config import MODELS
            fallback = MODELS.get("fast", model)
            if fallback != model:
                response = call_model(fallback, messages, stream=False)

        result_text, had_tools = parse_and_execute_tools(response)

        if had_tools:
            # Feed tool outputs back into the conversation
            add_message(session_id, "assistant", response)
            add_message(session_id, "system", f"[Tool results from loop {loop_num + 1}]\n{result_text}")
            messages = get_history(session_id)
        else:
            add_message(session_id, "assistant", response)
            save_memory(
                f"Task: {original_input[:200]}\nAnswer: {response[:400]}",
                session_id=session_id
            )
            return response.strip()

    # Reached max loops — return last response anyway
    final = messages[-1].get("content", "(agent reached max tool loops)") if messages else "(no response)"
    return final.strip()


def _stream_loop(session_id: str, model: str, original_input: str) -> Generator[str, None, None]:
    """
    Streaming agent loop:
    1. Run tool loops (blocking) until no more tools are needed.
    2. Simulate streaming the final computed response back to the client.
    """
    messages = get_history(session_id)

    # Phase 1: handle tool loops (must be blocking — tools need full response)
    for loop_num in range(MAX_TOOL_LOOPS - 1):
        test_resp = call_model(model, messages, stream=False)

        # Detect model error and try fallback
        if test_resp.startswith("ERROR:") and loop_num == 0:
            from config import MODELS
            fallback = MODELS.get("fast", model)
            if fallback != model:
                test_resp = call_model(fallback, messages, stream=False)

        result_text, had_tools = parse_and_execute_tools(test_resp)
        if had_tools:
            add_message(session_id, "assistant", test_resp)
            add_message(session_id, "system", f"[Tool results from loop {loop_num + 1}]\n{result_text}")
            messages = get_history(session_id)
        else:
            # No tools needed — stream this response
            add_message(session_id, "assistant", test_resp)
            save_memory(
                f"Task: {original_input[:200]}\nAnswer: {test_resp[:400]}",
                session_id=session_id
            )
            # Simulate streaming the already-computed response
            chunk_size = max(1, len(test_resp) // 30)
            for i in range(0, len(test_resp), chunk_size):
                import time
                time.sleep(0.01)
                yield test_resp[i:i + chunk_size]
            return

    # Maximum loops reached - warn user and output last state
    final_resp = "I reached my tool loop limit (10 iterations) and had to stop to prevent an infinite loop. Here is what I have so far."
    add_message(session_id, "assistant", final_resp)
    yield final_resp
