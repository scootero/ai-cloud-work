"""Tests for the tiny agent. They use a pretend Claude, so no key is needed."""
import sys
from pathlib import Path
from types import SimpleNamespace as N

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tiny-agent"))
import agent  # noqa: E402


def test_calculator():
    assert agent.calculator("2340 * 0.175") == "409.5"
    assert agent.calculator("-(2 + 3) ** 2") == "-25"


def test_calculator_blocks_code():
    try:
        agent.calculator("__import__('os').system('ls')")
        assert False, "should have refused"
    except ValueError:
        pass


def test_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(agent, "NOTES", tmp_path / "notes.txt")
    assert agent.read_notes() == "(no notes yet)"
    agent.save_note("hello")
    assert agent.read_notes() == "hello\n"


def test_loop_runs_tools_then_answers(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(agent, "NOTES", tmp_path / "notes.txt")
    replies = [
        N(stop_reason="tool_use", content=[N(type="tool_use", id="t1", name="calculator",
                                             input={"expression": "2340*0.175"})]),
        N(stop_reason="tool_use", content=[N(type="tool_use", id="t2", name="save_note",
                                             input={"text": "409.5"})]),
        N(stop_reason="end_turn", content=[N(type="text", text="It is 409.5.")]),
    ]
    sent = []

    def fake_create(**kwargs):
        sent.append(kwargs["messages"][-1])
        return replies.pop(0)

    monkeypatch.setattr(agent, "client", N(beta=N(messages=N(create=fake_create))))
    agent.run_agent("What is 17.5% of 2340?")

    assert "It is 409.5." in capsys.readouterr().out
    assert sent[1]["content"][0]["content"] == "409.5"   # calculator result went back to Claude
    assert agent.read_notes() == "409.5\n"
