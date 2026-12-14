"""No network or real credentials, including in the public Pi transport tests."""

import fcntl
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from astra_amp import subscription as sub
from astra_amp.sim import Sim


@pytest.fixture(autouse=True)
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("OPENAI_API_KEY", "unused-test-key")
    monkeypatch.setenv("NODE_OPTIONS", "--invalid-option")
    return tmp_path / ".tidybot-subscription"


def test_subscription_requires_private_directory(home):
    assert sub.bridge({}, 2) == {"error": "chatgpt_sign_in_required"}
    home.mkdir()
    home.chmod(0o755)
    assert sub.bridge({}, 2) == {"error": "unsafe_subscription_directory"}
    home.rmdir()
    home.symlink_to(home.parent)
    assert sub.bridge({}, 2) == {"error": "unsafe_subscription_directory"}


def test_subscription_refuses_concurrent_client(home):
    home.mkdir(mode=0o700)
    directory = os.open(home, os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert sub.bridge({}, 2) == {"error": "subscription_busy"}
    finally:
        os.close(directory)


def test_only_sensor_data_and_matching_results(home, monkeypatch):
    calls = []
    home.mkdir(mode=0o700)

    def request(cmd, *, input, env, **options):
        assert cmd == ["/test/node", str(sub.BRIDGE), "request"]
        assert env == {"HOME": str(home)}
        assert "OPENAI_API_KEY" not in env and "unused-test-key" not in input
        assert "seed" not in input and "mock" not in input and "trajectory" not in input
        assert options["timeout"] == 5 and options["check"]
        req = json.loads(input)
        assert req["model"] == "gpt-6.3-astra"
        assert len(req["images"]) == 2 and len(req["tools"]) == 1
        calls.append(req)
        if len(calls) == 1:
            assert not req["prior"]
            call = {"id": "a", "name": "inspect_view", "arguments": {"view": "wrist"}}
        else:
            assert req["prior"][0]["call"]["id"] == "a"
            assert req["prior"][0]["result"] == {"status": "fresh"}
            call = {"id": "b", "name": "report_complete", "arguments": {"reason": "observed"}}
        return subprocess.CompletedProcess(cmd, 0, json.dumps({"usage": [100, 50], "call": call}))

    monkeypatch.setattr(sub.shutil, "which", lambda binary: "/test/" + binary)
    monkeypatch.setattr(sub.subprocess, "run", request)
    client = sub.Subscription(smoke=True)
    with Sim() as sim:
        assert client.ask(sim.observe(), [], 5)[0] == "inspect_view"
        assert client.ask(sim.observe(), [{"status": "fresh"}], 5)[0] == "report_complete"
    assert client.tokens == [[100, 50], [100, 50]]


def test_subscription_error_does_not_retry_or_substitute(monkeypatch):
    requests = []

    def fail(payload, remaining):
        requests.append(payload)
        return {"error": "subscription_error"}

    monkeypatch.setattr(sub, "bridge", fail)
    with Sim() as sim, pytest.raises(RuntimeError, match="subscription_error"):
        sub.Subscription().ask(sim.observe(), [], 5)
    assert len(requests) == 1
    assert {tool["name"] for tool in requests[0]["tools"]} == set(sub.FIELDS)


@pytest.fixture
def pi(home, monkeypatch):
    if (
        not shutil.which("node")
        or not (sub.BRIDGE.parents[1] / "node_modules/@earendil-works/pi-ai").is_dir()
    ):
        pytest.skip("optional public Pi integration requires Node and npm ci --ignore-scripts")
    preload = Path(__file__).with_name("subscription_mock.mjs").as_uri()
    run = subprocess.run

    def offline(cmd, **kwargs):
        assert kwargs["cwd"] == home and kwargs["env"]["HOME"] == str(home)
        return run([cmd[0], "--import", preload, *cmd[1:]], **kwargs)

    monkeypatch.setattr(sub.subprocess, "run", offline)
    return home / "chatgpt.json"


def test_pi_rejects_other_credentials_and_insecure_files(pi):
    pi.parent.mkdir(mode=0o700)
    for contents in [
        "not json",
        '{"openai-codex":{"type":"api_key","key":"test"}}',
        '{"openai-codex":{"type":"oauth"}}',
    ]:
        pi.write_text(contents)
        pi.chmod(0o600)
        assert sub.bridge({}, 5, action="check") == {"error": "chatgpt_sign_in_required"}
    assert sub.bridge({}, 5, action="login") == {"ready": True}
    pi.chmod(0o644)
    assert sub.bridge({}, 5, action="check") == {"error": "chatgpt_sign_in_required"}
    pi.chmod(0o600)
    pi.symlink_to(pi.rename(pi.with_name("other")))
    assert sub.bridge({}, 5, action="check") == {"error": "chatgpt_sign_in_required"}


def test_pi_public_oauth_refresh_and_tool_transport(pi):
    assert sub.bridge({}, 5, action="login") == {"ready": True}
    assert pi.stat().st_mode & 0o777 == 0o600
    auth = json.loads(pi.read_text())
    assert auth["openai-codex"]["refresh"] == "initial-test"
    auth["openai-codex"]["expires"] = 1
    pi.write_text(json.dumps(auth))
    assert sub.bridge({}, 5, action="check") == {"ready": True}
    assert json.loads(pi.read_text()) == auth  # local check never refreshes
    payload = {
        "brief": "observe",
        "state": "new",
        "images": ["dGVzdA=="],
        "tools": [
            {
                "name": "inspect_view",
                "description": "inspect",
                "parameters": sub.TOOLS[0]["parameters"],
            }
        ],
        "prior": [
            {
                "state": "old",
                "usage": [10, 5],
                "result": {"status": "fresh"},
                "call": {
                    "name": "inspect_view",
                    "arguments": {"view": "front"},
                    "id": "call_old|fc_old",
                },
            }
        ],
    }
    assert sub.bridge(payload, 5) == {
        "call": {"name": "inspect_view", "arguments": {"view": "wrist"}, "id": "call_test|fc_test"},
        "usage": [23, 7],
    }
    assert pi.stat().st_mode & 0o777 == 0o600
    assert json.loads(pi.read_text())["openai-codex"]["refresh"] == "rotated-test"
    requests = pi.with_name("requests.jsonl")
    body = json.loads(requests.read_text())
    assert (
        body["model"] == "gpt-6.3-astra" and body["input"][0]["tools"][0]["name"] == "inspect_view"
    )
    assert any(
        t.get("type") == "function_call_output" and t["call_id"] == "call_old"
        for t in body["input"]
    )
    assert "data:image/png;base64,dGVzdA==" in requests.read_text()
    assert "rotated-test" not in requests.read_text()
    assert sub.bridge(dict(payload, brief="fail"), 5) == {
        "error": "subscription_error",
        "usage": [0, 0],
    }
    auth["openai-codex"]["refresh"] = "invalid-test"
    pi.write_text(json.dumps(auth))
    assert sub.bridge(payload, 5) == {"error": "subscription_error", "usage": [0, 0]}
    assert json.loads(pi.read_text()) == auth
    assert len(requests.read_text().splitlines()) == 2  # no retry or API fallback
