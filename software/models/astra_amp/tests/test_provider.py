from types import SimpleNamespace as NS

import pytest

from astra_amp.provider import MODEL, Astra, Budget
from astra_amp.sim import Sim


class API:
    def __init__(self):
        self.requests = []

    def create(self, **kwargs):
        self.requests.append(kwargs)
        if len(self.requests) == 1:
            call = NS(
                type="function_call",
                name="inspect_view",
                call_id="i1",
                arguments='{"view":"wrist"}',
            )
        else:
            call = NS(
                type="function_call",
                name="report_complete",
                call_id="i2",
                arguments='{"reason":"smoke"}',
            )
        return NS(usage=NS(input_tokens=200, output_tokens=30), output=[call])


def test_image_call_and_correct_output_id():
    with Sim() as sim:
        a = sim.observe()
    api = API()
    budget = Budget(1, 2, 10, 10000)
    client = Astra(budget, smoke=True, client=NS(responses=api))
    assert client.ask(a, [], 5) == ("inspect_view", {"view": "wrist"})
    assert client.ask(a, [{"status": "fresh"}], 4)[0] == "report_complete"
    assert api.requests[0]["model"] == MODEL and not api.requests[0]["store"]
    inputs = api.requests[-1]["input"]
    assert inputs[-2]["type"] == "function_call_output" and inputs[-2]["call_id"] == "i1"
    assert len([x for x in inputs[-1]["content"] if x["type"] == "input_image"]) == 2
    assert "seed" not in str(inputs) and "mock" not in str(inputs)
    assert budget.spent == pytest.approx(0.0014)
    with pytest.raises(RuntimeError, match="duplicate"):
        client.ask(a, [{"status": "duplicate"}], 3)


def test_budget_reservation():
    api = API()
    with pytest.raises(ValueError):
        Budget(float("inf"), 1, 2, 3)
    with Sim() as sim:
        a = sim.observe()
    client = Astra(Budget(0.01, 1, 2, 10000), client=NS(responses=api))
    with pytest.raises(RuntimeError, match="budget"):
        client.ask(a, [], 5)
    assert not api.requests
