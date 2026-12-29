"""Exercise the real Pi SDK with a local Responses fixture, never a paid call."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from astra_amp.pi_session import ROBOT, PiSession
from astra_amp.provider import Budget
from astra_amp.sim import Sim

pytestmark = pytest.mark.skipif(
    not shutil.which("node")
    or not (ROBOT / "node_modules/@earendil-works/pi-coding-agent").is_dir(),
    reason="install software/robot npm dependencies",
)


def test_provider_selection(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    budget = Budget(1, 1, 1, 10000)
    with pytest.raises(ValueError, match="missing OPENAI"):
        PiSession(True, budget)
    with pytest.raises(ValueError, match="one explicit"):
        PiSession(True, budget, tmp_path)


@pytest.mark.parametrize("fail", [False, True])
def test_real_pi_session_mock_openai(monkeypatch, fail):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-fake-offline-dummy")
    monkeypatch.setenv("NODE_OPTIONS", "--invalid-option")
    launch = subprocess.Popen
    preload = Path(__file__).with_name("pi_session_mock.mjs").as_uri()

    def offline(cmd, **kwargs):
        assert set(kwargs["env"]) == {"HOME", "OPENAI_API_KEY"}
        if fail:
            kwargs["env"]["FAIL_OFFLINE"] = "yes"
        return launch([cmd[0], "--import", preload, *cmd[1:]], **kwargs)

    budget = Budget(1, 1, 1, 10000)
    client = PiSession(True, budget)
    try:
        with Sim() as sim:
            snap = sim.observe()
            monkeypatch.setattr(subprocess, "Popen", offline)
            if fail:
                with pytest.raises(RuntimeError, match="provider_pi_"):
                    client.ask(snap, [], 5)
                assert (
                    len((Path(client.temp.name) / "requests.jsonl").read_text().splitlines()) == 1
                )
                assert not client.seen and budget.spent > 0
                return
            assert client.ask(snap, [], 5) == ("inspect_view", {"view": "wrist"})
            assert (
                client.ask(snap, [{"view": "wrist", "status": "fresh"}], 5)[0] == "report_complete"
            )
        reqs = [
            json.loads(line)
            for line in (Path(client.temp.name) / "requests.jsonl").read_text().splitlines()
        ]
        assert len(reqs) == 2
        assert all(r["max_output_tokens"] == 2048 for r in reqs)
        assert [[t["name"] for t in r["input"][0]["tools"]] for r in reqs] == [
            ["inspect_view"],
            ["report_complete"],
        ]
        assert "fresh" in json.dumps(reqs[1])
        assert budget.tokens == [(100, 15), (100, 15)]
        assert all("sk-fake-offline-dummy" not in json.dumps(r) for r in reqs)
    finally:
        client.close()


def test_roam_rejects_multiple_calls_without_executing(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-cross-the-pipe")
    client = PiSession(False, exchange=tmp_path / "exchange")

    def reply(request, until):
        assert "must-not-cross-the-pipe" not in json.dumps(request)
        assert {t["name"] for t in request["tools"]} == {
            "inspect_view",
            "run_program",
            "give_up",
            "report_complete",
        }
        return {
            "model": client.model,
            "role": "assistant",
            "stopReason": "toolUse",
            "timestamp": 0,
            "content": [
                {"type": "toolCall", "id": name, "name": name, "arguments": args}
                for name, args in [
                    ("inspect_view", {"view": "front"}),
                    ("run_program", {"source": "invalid"}),
                ]
            ],
            "usage": {
                "input": 1,
                "output": 1,
                "cacheRead": 0,
                "cacheWrite": 0,
                "totalTokens": 2,
                "cost": {"total": 0},
            },
        }

    client.relay = reply
    try:
        with Sim() as sim, pytest.raises(RuntimeError, match="provider_pi_invalid_tool_batch"):
            client.ask(sim.observe(), [], 5)
        assert not client.seen
    finally:
        client.close()
    assert not client.exchange.exists()
