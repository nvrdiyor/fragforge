"""Manual Shorts planning and rendering against a synthetic source."""
import json
import subprocess

import pytest

from sharkyclips import shorts
from test_publishing import _client, _project


def candidate(i, score, start, end, peak):
    return {"id": str(i), "hype_score": 100, "start": start, "end": end,
            "peak": peak, "publish": {"viral_score": score}}


def test_rating_boundaries_and_noise():
    cands = [candidate(i, score, 0, 10, 4) for i, score in enumerate([39, 40, 74, 75])]
    for rating, expected in [("low", 39), ("medium", 74), ("high", 75)]:
        assert shorts.plan(cands, rating, 1, 10)[0][0]["score"] == expected
    noise = candidate(1, None, 0, 10, 5)
    noise["signal_scores"] = {"loudness": 1.0, "speech": 0.9}
    assert shorts.plan([noise], "high", 2, 10) == []
    noise["signal_scores"]["game"] = 0.9
    assert shorts.plan([noise], "high", 2, 10)[0][0]["score"] == 100


def test_centers_the_confirmed_play_in_a_long_candidate():
    c = candidate(1, 91, 0, 60, 10)
    c["reasons"] = [{"signal": "game", "confirmed": True, "t": 42, "strength": 0.9},
                    {"signal": "game", "confirmed": False, "t": 11, "strength": 1}]
    cut = shorts.plan([c], "high", 1, 60)[0][0]
    assert (cut["start"], cut["end"]) == (39, 47)


def test_retry_keeps_the_approved_selection(monkeypatch):
    from sharkyclips.web import app, shorts_api

    selection = {"rating": "medium", "count": 2, "groups": []}
    monkeypatch.setattr(shorts_api, "submit", lambda pid, body, job_id, attempt: (pid, body, attempt))
    saved = {"id": "old", "kind": "montage", "project_id": "p",
             "params": {"shorts": True, "selection": selection}}
    assert app.rebuild_job(saved, attempt=2) == ("p", selection, 2)


def test_selects_best_non_overlapping_peaks():
    cands = [candidate(i, 80 + i, i * 10, i * 10 + 40, i * 10 + 15) for i in range(7)]
    cands.append(candidate("overlap", 99, 60, 100, 74))
    groups = shorts.plan(cands, "high", 2, 100)
    assert [len(group) for group in groups] == [3, 3]
    cuts = [c for group in groups for c in group]
    assert all(a["end"] <= b["start"] for a, b in zip(cuts, cuts[1:]))
    assert all(c["end"] - c["start"] <= 8 for c in cuts)
    assert {c["id"] for c in cuts} == {"1", "2", "3", "4", "5", "overlap"}


@pytest.mark.requires_ffmpeg
def test_preview_then_render_selected_short():
    project = _project("pub-shorts-preview", 2)
    base = f"/api/easy/projects/{project.id}"
    with _client() as client:
        manual = client.post(base + "/prepare").json()
        assert manual["manual_shorts"] and manual["queued"] == []
        groups = client.get(base + "/shorts?rating=high&count=1").json()["groups"]
        assert len(groups) == 1 and len(groups[0]) == 2
        assert not (project.dir / "shorts").exists()
        stale = client.post(base + "/shorts", json={"rating": "high", "count": 1, "groups": []})
        assert stale.status_code == 400
        from test_publishing import _wait
        from sharkyclips.web.app import jobs

        job = client.post(base + "/shorts", json={"rating": "high", "count": 1, "groups": groups}).json()
        _wait(lambda: jobs.get(job["id"]).status not in ("queued", "running"))
        completed = jobs.get(job["id"])
        assert completed.status == "done", completed.error
        name, = completed.result["files"]
        assert client.get(base + "/shorts/" + name).status_code == 200
        info = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams",
            "-show_format", "-of", "json", str(project.dir / "shorts" / name)]))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        assert video["width"] * 16 == video["height"] * 9
        expected = sum(c["end"] - c["start"] for c in groups[0])
        assert abs(float(info["format"]["duration"]) - expected) < 0.3
