"""Coverage for the optional Anthropic assistant engine."""

from __future__ import annotations

import sys
import types

from caliber.assistant.anthropic_engine import AnthropicAssistantEngine
from caliber.assistant.models import AssistantTurnRequest
from caliber.config import provider_request_timeout


def turn_request() -> AssistantTurnRequest:
    return AssistantTurnRequest(
        session_id="sess-1",
        user_message="Help me build a workflow",
        history=[
            {"role": "system", "content": "ignore"},
            {"role": "developer", "content": "normalize me"},
            {"role": "assistant", "content": "ready"},
        ],
        goal="Create an event-driven workflow",
    )


def test_run_turn_reports_missing_sdk(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "anthropic", None)

    result = AnthropicAssistantEngine(api_key="test-key").run_turn(turn_request())

    assert result.error == "anthropic package not installed"
    assert "Anthropic SDK is not installed" in result.reply


def test_run_turn_sends_normalized_messages_and_parses_json(monkeypatch) -> None:
    calls: dict[str, object] = {}

    class FakeMessages:
        def create(self, **kwargs):
            calls.update(kwargs)
            return types.SimpleNamespace(
                content=[
                    types.SimpleNamespace(
                        text=(
                            '{"reply":"Use an object-created trigger.",'
                            '"questions":[{"question":"Which bucket?","field":"bucket"}],'
                            '"draft_deltas":[{"title":"Add webhook trigger"}],'
                            '"done":true}'
                        )
                    )
                ]
            )

    class FakeAnthropic:
        def __init__(self, *, api_key: str, timeout: float | None = None) -> None:
            calls["api_key"] = api_key
            # Recorded so the bound is asserted, not merely tolerated: an
            # unbounded provider call can hold a worker far past any
            # CALIBER-side deadline.
            calls["timeout"] = timeout
            self.messages = FakeMessages()

    monkeypatch.setitem(
        sys.modules,
        "anthropic",
        types.SimpleNamespace(Anthropic=FakeAnthropic),
    )

    result = AnthropicAssistantEngine(model="claude-test", api_key="secret").run_turn(
        turn_request()
    )

    assert calls["api_key"] == "secret"
    # Every provider call carries a wall-clock ceiling. Without one the SDK
    # default governs and a hung provider holds a worker far past any
    # CALIBER-side deadline.
    assert calls["timeout"] == provider_request_timeout()
    assert calls["model"] == "claude-test"
    assert calls["messages"] == [
        {"role": "user", "content": "normalize me"},
        {"role": "assistant", "content": "ready"},
        {"role": "user", "content": "Help me build a workflow"},
    ]
    assert result.reply == "Use an object-created trigger."
    assert result.questions[0].question == "Which bucket?"
    assert result.draft_deltas[0].title == "Add webhook trigger"
    assert result.done is True


def test_run_turn_returns_api_errors(monkeypatch) -> None:
    class FailingMessages:
        def create(self, **_kwargs):
            raise RuntimeError("provider unavailable")

    class FakeAnthropic:
        def __init__(self, *, api_key: str, timeout: float | None = None) -> None:
            self.messages = FailingMessages()

    monkeypatch.setitem(
        sys.modules,
        "anthropic",
        types.SimpleNamespace(Anthropic=FakeAnthropic),
    )

    result = AnthropicAssistantEngine(api_key="secret").run_turn(turn_request())

    assert result.reply == "I encountered an error: RuntimeError"
    assert result.error == "provider unavailable"


def test_run_turn_tool_use_loop(monkeypatch) -> None:
    """Claude requests a tool on turn 1, observes the result, replies on turn 2."""
    import json as _json

    seen: dict[str, object] = {"n": 0, "first_tools": None}

    class FakeMessages:
        def create(self, **kwargs):
            seen["n"] = int(seen["n"]) + 1  # type: ignore[arg-type]
            if seen["n"] == 1:
                seen["first_tools"] = kwargs.get("tools")
                return types.SimpleNamespace(
                    stop_reason="tool_use",
                    content=[
                        types.SimpleNamespace(
                            type="tool_use", id="tu_1", name="list_skills", input={}
                        )
                    ],
                )
            return types.SimpleNamespace(
                stop_reason="end_turn",
                content=[types.SimpleNamespace(type="text", text="Found 1 skill.")],
            )

    class FakeAnthropic:
        def __init__(self, *, api_key: str, timeout: float | None = None) -> None:
            self.messages = FakeMessages()

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeAnthropic))

    class StubToolset:
        def specs(self):
            return [
                {
                    "type": "function",
                    "function": {
                        "name": "list_skills",
                        "description": "List skills.",
                        "parameters": {"type": "object", "properties": {}},
                    },
                }
            ]

        def dispatch(self, name, arguments):
            return _json.dumps({"ok": True, "data": [{"name": "billing"}]})

    result = AnthropicAssistantEngine(api_key="k").run_turn(turn_request(), toolset=StubToolset())

    assert seen["n"] == 2  # looped: tool turn + final turn
    # Tools were advertised in Anthropic format on the first call.
    first_tools = seen["first_tools"]
    assert isinstance(first_tools, list) and first_tools[0]["name"] == "list_skills"
    assert "input_schema" in first_tools[0]
    assert result.reply == "Found 1 skill."
    assert len(result.tool_calls) == 1
    assert result.tool_calls[0].name == "list_skills"
    assert result.tool_calls[0].ok is True


def test_parse_response_falls_back_to_plain_text() -> None:
    result = AnthropicAssistantEngine(api_key="secret")._parse_response("plain answer")

    assert result.reply == "plain answer"
    assert result.questions == []


def _capture_messages(monkeypatch) -> dict[str, object]:
    calls: dict[str, object] = {}

    class FakeMessages:
        def create(self, **kwargs):
            calls.update(kwargs)
            return types.SimpleNamespace(content=[types.SimpleNamespace(text='{"reply":"ok"}')])

    class FakeAnthropic:
        def __init__(self, *, api_key: str, timeout: float | None = None) -> None:
            self.messages = FakeMessages()

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeAnthropic))
    return calls


def test_a_turn_with_only_a_user_message_still_sends_it(monkeypatch) -> None:
    """The draft reviewer passes its prompt as ``user_message`` with no history.

    Claude rejects a request with no messages, so Agent review and Full autonomy failed on the
    Anthropic engine with "at least one message is required".
    """
    calls = _capture_messages(monkeypatch)

    AnthropicAssistantEngine(api_key="k").run_turn(
        AssistantTurnRequest(session_id="review:d1", user_message="Review this draft")
    )

    assert calls["messages"] == [{"role": "user", "content": "Review this draft"}]


def test_a_user_message_already_in_history_is_not_sent_twice(monkeypatch) -> None:
    calls = _capture_messages(monkeypatch)

    AnthropicAssistantEngine(api_key="k").run_turn(
        AssistantTurnRequest(
            session_id="s",
            user_message="Build a tool",
            history=[{"role": "user", "content": "Build a tool"}],
        )
    )

    assert calls["messages"] == [{"role": "user", "content": "Build a tool"}]


def _scripted(monkeypatch, responses: list[object]) -> list[dict[str, object]]:
    """Fake client that returns ``responses`` in order and records every request."""
    requests: list[dict[str, object]] = []

    class FakeMessages:
        def create(self, **kwargs):
            requests.append({**kwargs, "messages": list(kwargs["messages"])})
            return responses[len(requests) - 1]

    class FakeAnthropic:
        def __init__(self, *, api_key: str, timeout: float | None = None) -> None:
            self.messages = FakeMessages()

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=FakeAnthropic))
    return requests


def test_a_reply_cut_off_at_max_tokens_is_a_failed_turn_not_raw_json(monkeypatch) -> None:
    """With 4096 tokens a tool draft with sandbox tests stopped mid-envelope and the user saw raw JSON."""
    requests = _scripted(
        monkeypatch,
        [
            types.SimpleNamespace(
                stop_reason="max_tokens",
                content=[types.SimpleNamespace(type="text", text='{"reply": "Here is the dra')],
            )
        ],
    )

    result = AnthropicAssistantEngine(api_key="k").run_turn(turn_request())

    assert requests[0]["max_tokens"] == AnthropicAssistantEngine._MAX_OUTPUT_TOKENS >= 16000
    assert result.error == "Anthropic reply stopped at max_tokens"
    assert "{" not in result.reply
    assert result.draft_deltas == []


def test_a_refusal_is_a_failed_turn(monkeypatch) -> None:
    _scripted(monkeypatch, [types.SimpleNamespace(stop_reason="refusal", content=[])])

    result = AnthropicAssistantEngine(api_key="k").run_turn(turn_request())

    assert result.error == "Anthropic reply stopped with a refusal"


def test_thinking_blocks_go_back_unchanged_in_the_tool_loop(monkeypatch) -> None:
    """Current Claude models think before a tool call and expect that block back on the next request."""

    class Block(types.SimpleNamespace):
        def model_dump(self, *, exclude_none: bool = False) -> dict[str, object]:
            return {k: v for k, v in vars(self).items() if not (exclude_none and v is None)}

    thinking = Block(type="thinking", thinking="", signature="sig-1", extra=None)
    use = types.SimpleNamespace(type="tool_use", id="tu_1", name="list_skills", input={})
    requests = _scripted(
        monkeypatch,
        [
            types.SimpleNamespace(stop_reason="tool_use", content=[thinking, use]),
            types.SimpleNamespace(
                stop_reason="end_turn", content=[types.SimpleNamespace(type="text", text="Done.")]
            ),
        ],
    )

    class StubToolset:
        def specs(self):
            return [{"type": "function", "function": {"name": "list_skills", "parameters": {}}}]

        def dispatch(self, name, arguments):
            return '{"ok": true}'

    result = AnthropicAssistantEngine(api_key="k").run_turn(turn_request(), toolset=StubToolset())

    assistant_turn = requests[1]["messages"][-2]
    assert assistant_turn["role"] == "assistant"
    assert assistant_turn["content"][0] == {
        "type": "thinking",
        "thinking": "",
        "signature": "sig-1",
    }
    assert assistant_turn["content"][1]["type"] == "tool_use"
    assert result.reply == "Done."
