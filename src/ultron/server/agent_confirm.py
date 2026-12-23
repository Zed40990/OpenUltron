"""Agents ask the user before a tool that changes something.

The server used to answer every "allow this tool?" itself with yes. Now the question
goes to the bell in the app (Agent approvals) and the tool waits for the answer.
No answer in time, or nobody who could answer, counts as no.

The questions are kept here in memory, not in ApprovalStore: agents have tools
that read and decide that store, so an agent could approve its own request there.
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

logger = logging.getLogger(__name__)

WAIT_SECONDS = int(os.environ.get("ULTRON_AGENT_CONFIRM_SECONDS", "120"))

# Tools that only read, search, think or compute, or write to Ultron's own notes.
# Everything else asks, so a new or MCP tool nobody has looked at asks too.
NO_QUESTION = frozenset(
    """think calculator file_read pdf_extract pdf_tool web_search weather get_weather
    retrieval llm llm_call knowledge_search knowledge_sql scan_chunks digest_collect
    memory_store memory_retrieve memory_search memory_index memory_manage
    user_profile_manage kg_add_entity kg_add_relation kg_query kg_neighbors
    git_status git_diff git_log browser_navigate browser_screenshot browser_extract
    browser_axtree channel_list channel_status agent_list check_permission
    queue_action get_pending_actions text_to_speech audio_transcribe""".split()
)


class _Question:
    def __init__(self, tool: str, prompt: str) -> None:
        now = datetime.now(timezone.utc)
        self.id = uuid.uuid4().hex
        self.tool = tool
        self.prompt = prompt
        self.created_at = now.isoformat()
        self.expires_at = (now + timedelta(seconds=WAIT_SECONDS)).isoformat()
        self.answer: bool | None = None
        self.answered = threading.Event()


_open: dict[str, _Question] = {}
_lock = threading.Lock()


def pending() -> list[dict[str, Any]]:
    """The open questions, in the shape the approval bell shows."""
    with _lock:
        questions = list(_open.values())
    return [
        {
            "id": q.id,
            "action_type": q.tool,
            "description": q.prompt,
            "payload": {},
            "permission_key": f"agent_tool:{q.tool}",
            "tier": "high",
            "status": "pending",
            "created_at": q.created_at,
            "expires_at": q.expires_at,
        }
        for q in questions
    ]


def decide(question_id: str, allow: bool) -> bool:
    """Answer a question. False when it isn't open (any more)."""
    with _lock:
        q = _open.pop(question_id, None)
        if q is None:
            return False
        q.answer = allow
    q.answered.set()
    return True


class _AskUser:
    """The confirm callback for agents run by the server."""

    def needs(self, tool: Any) -> bool:
        """ToolExecutor asks this on top of the tool's own requires_confirmation."""
        from ultron.tools.mcp_adapter import MCPToolAdapter

        while wrapped := getattr(tool, "__dict__", {}).get("_wrapped"):
            tool = wrapped  # an agent's settings can show a tool under another name
        # An outside MCP server picks its own tool names, so "think" proves nothing.
        return isinstance(tool, MCPToolAdapter) or tool.spec.name not in NO_QUESTION

    def __call__(self, prompt: str) -> bool:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            # Waiting here would freeze the server, and with it the answer.
            logger.error("Agent tool refused: asked on the server's event loop")
            return False
        tool = prompt.split("'")[1] if prompt.count("'") > 1 else "tool"
        q = _Question(tool, prompt)
        with _lock:
            _open[q.id] = q
        logger.info("Agent tool %s is waiting for the user's yes", tool)
        q.answered.wait(WAIT_SECONDS)
        with _lock:
            _open.pop(q.id, None)
            return q.answer is True


ask_user = _AskUser()
