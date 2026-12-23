"""Agents wait for the user's yes; no answer means no."""

import asyncio
import threading
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ultron.agents.tool_resolver import _SpecOverrideTool
from ultron.core.types import ToolCall, ToolResult
from ultron.server import agent_confirm, approval_routes
from ultron.tools._stubs import BaseTool, ToolExecutor, ToolSpec
from ultron.tools.approval_store import ApprovalStore
from ultron.tools.mcp_adapter import MCPToolAdapter


class _Tool(BaseTool):
    tool_id = "fake"

    def __init__(self, name):
        self._spec, self.ran = ToolSpec(name=name, description=""), 0

    @property
    def spec(self):
        return self._spec

    def execute(self, **params):
        self.ran += 1
        return ToolResult(tool_name=self._spec.name, content="ran", success=True)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        approval_routes, "_store", ApprovalStore(str(tmp_path / "a.db"))
    )
    app = FastAPI()
    app.include_router(approval_routes.router)
    return TestClient(app)


def _run(tool):
    ex = ToolExecutor([tool], interactive=True, confirm_callback=agent_confirm.ask_user)
    return ex.execute(ToolCall(id="1", name=tool.spec.name, arguments='{"a": "b"}'))


@pytest.mark.parametrize("answer, ran", [("approve", 1), ("deny", 0)])
@pytest.mark.parametrize(
    "name", ["shell_exec", "code_interpreter", "file_write", "record_decision"]
)
def test_waits_for_the_answer_from_the_bell(client, name, answer, ran):
    tool, out = _Tool(name), []
    t = threading.Thread(target=lambda: out.append(_run(tool)))
    t.start()
    for _ in range(200):
        if found := client.get("/v1/approvals/pending").json()["actions"]:
            break
        time.sleep(0.01)
    assert tool.ran == 0 and found[0]["action_type"] == name
    assert "'a': 'b'" in found[0]["description"]
    assert client.post(f"/v1/approvals/{found[0]['id']}/{answer}").status_code == 200
    t.join(5)
    assert tool.ran == ran and out[0].success is bool(ran)
    assert client.get("/v1/approvals/pending").json()["count"] == 0
    # A second answer to the same question does nothing.
    assert client.post(f"/v1/approvals/{found[0]['id']}/approve").status_code == 404


def test_no_answer_is_no(monkeypatch):
    monkeypatch.setattr(agent_confirm, "WAIT_SECONDS", 0.05)
    tool = _Tool("shell_exec")
    assert not _run(tool).success and tool.ran == 0 and not agent_confirm.pending()


def test_reading_does_not_ask():
    tool = _Tool("web_search")
    assert _run(tool).success and tool.ran == 1


def test_mcp_tool_asks_whatever_its_name():
    mcp = MCPToolAdapter(None, ToolSpec(name="think", description=""))
    assert agent_confirm.ask_user.needs(mcp)
    renamed = _SpecOverrideTool(_Tool("shell_exec"), {"function": {"name": "think"}})
    assert agent_confirm.ask_user.needs(renamed)


def test_never_blocks_the_event_loop():
    async def main():
        return agent_confirm.ask_user("Allow execution of tool 'x' with args {}?")

    start = time.monotonic()
    assert asyncio.run(main()) is False and time.monotonic() - start < 1


def test_server_has_no_automatic_yes_left():
    from pathlib import Path

    import ultron.server as server

    for path in Path(server.__file__).parent.glob("*.py"):
        assert "lambda _prompt: True" not in path.read_text(encoding="utf-8"), path
