"""Plan compact, non-overlapping peak cuts before encoding any video."""
from __future__ import annotations

import tempfile
import uuid
from pathlib import Path

from .errors import SharkyClipsError, require_tool

BANDS = {"low": (0, 40), "medium": (40, 75), "high": (75, 101)}


def plan(candidates: list[dict], rating: str, count: int, duration: float) -> list[list[dict]]:
    if not isinstance(rating, str) or rating not in BANDS or type(count) is not int or count not in (1, 2):
        raise SharkyClipsError("Choose a rating and one or two Shorts.")
    lo, hi = BANDS[rating]
    cuts = []
    for c in candidates:
        ai = (c.get("publish") or {}).get("viral_score")
        score = ai if ai is not None else c.get("hype_score", 0)
        signals = c.get("signal_scores") or {}
        # A relative maximum is always 100 even if the only event was loud audio.
        if ai is None and not c.get("marked") and not any(
            value >= 0.45 for key, value in signals.items() if key not in ("loudness", "speech", "steady_speech")
        ):
            score = min(score, 74)
        if not lo <= score < hi:
            continue
        left, right = max(0., c["start"]), min(duration, c["end"])
        peak = max(left, min(right, c.get("peak", (left + right) / 2)))
        events = [r for r in c.get("reasons", []) if r.get("signal") == "game"
                  and r.get("confirmed") and left <= r.get("t", -1) <= right]
        if events and not c.get("marked"):
            event = max(events, key=lambda r: (r.get("strength", 0) * r.get("confidence", 1), -abs(r["t"] - peak)))
            peak = event["t"]
        start, end = max(left, peak - 3), min(right, peak + 5)
        if end - start >= 1:
            cuts.append({"id": c["id"], "start": round(start, 2), "end": round(end, 2),
                         "score": round(score), "title": ((c.get("publish") or {}).get("titles") or [c.get("text") or c["id"]])[0][:90]})
    chosen = []
    for cut in sorted(cuts, key=lambda x: (-x["score"], x["start"], x["id"])):
        if any(cut["start"] < s["end"] and cut["end"] > s["start"] for s in chosen):
            continue
        chosen.append(cut)
        if len(chosen) == count * 3:
            break
    chosen.sort(key=lambda x: x["start"])
    if count == 2 and len(chosen) > 1:
        mid = (len(chosen) + 1) // 2
        return [chosen[:mid], chosen[mid:]]
    return [chosen] if chosen else []


def render(project, groups, candidates, review, on_progress):
    from .clips import ClipOptions, Facecam, render_clip
    from .render import run_ffmpeg
    from .web.state import effective_cand

    out = project.dir / "shorts"
    out.mkdir(exist_ok=True)
    facecam = Facecam.from_dict(review.get("facecam"))
    total = sum(c["end"] - c["start"] for group in groups for c in group)
    done = 0.
    files = []
    with tempfile.TemporaryDirectory(dir=out) as work:
        folder = Path(work)
        for group in groups:
            parts = []
            for i, cut in enumerate(group):
                cand = effective_cand(candidates[cut["id"]], review)
                length = cut["end"] - cut["start"]
                cand = {**cand, "start": cut["start"], "end": cut["end"], "duration": length}
                part = folder / f"part{i}.mp4"
                render_clip(project, cand, ClipOptions(hook=False), facecam, part,
                            on_progress=lambda sec: on_progress(min(0.98, (done + min(length, sec)) / total)))
                done += length
                parts.append(part)
            name = "short-" + uuid.uuid4().hex + ".mp4"
            if len(parts) == 1:
                parts[0].replace(folder / name)
            else:
                (folder / "parts.txt").write_text("".join(f"file '{p.name}'\n" for p in parts), encoding="ascii")
                rc, error = run_ffmpeg([require_tool("ffmpeg"), "-y", "-hide_banner", "-loglevel", "error",
                                       "-f", "concat", "-safe", "1", "-i", "parts.txt", "-c", "copy",
                                       "-movflags", "+faststart", name], total, cwd=folder)
                if rc:
                    raise SharkyClipsError("Could not join the Short.", error[-400:])
            files.append(name)
        for name in files:
            (folder / name).replace(out / name)
    on_progress(1.0)
    return {"files": files}
