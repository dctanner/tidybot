from astra_amp import recognition as r


def test_synthetic_screen_proposals_and_vote_separation(monkeypatch):
    images, count, truth = r.screen(0)
    assert len(images) == 2 and count == 10 and len(truth) == 10
    assert sum(label in r.shapes.NAMES for label, _ in truth) == 5
    # Every proposed object must land inside the second, wrist-camera view.
    for sheet in images:
        for i in range(5):
            x = int((i + 0.5) * sheet.width / 5)
            assert sheet.getpixel((x - 90, 350)) != (0, 0, 0)
            assert sheet.getpixel((x + 90, 530)) != (0, 0, 0)

    def answer(req, timeout):
        assert [t["name"] for t in req["tools"]] == ["screen"]
        assert req["prior"] == [] and len(req["images"]) == 2
        assert req["state"] == "Numbers 1 through 10."
        return {
            "call": {"name": "screen", "arguments": {"labels": ["uncertain"] * count}},
            "usage": [100, 10],
        }

    monkeypatch.setattr(r, "bridge", answer)
    labels, _ = r.classify(images, count)
    assert not any(e["false_positive"] or e["true_positive"] for e in r.grade(truth, labels))
    assert sum(e["false_positive"] for e in r.grade(truth, ["toy"] * count)) == 5


def test_missed_and_split_detections_cannot_inflate_recall():
    truth = [("duck", []), ("block", [1, 2]), ("container", [3, 4])]
    results = r.grade(truth, ["toy", "toy", "uncertain", "toy"])
    assert not any(x["true_positive"] for x in results)
    assert results[-1]["false_positive"]
