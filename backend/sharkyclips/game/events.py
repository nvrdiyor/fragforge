"""Turn raw HUD observations (from all segments, merged) into game events.

An event: {"t", "code", "value"?, "strength" 0..1, "start", "end", "source", "confirmed",
"confidence"}. start/end is the span a clip must contain (all kills of a multikill); t is the
moment itself (the last kill).

FragForge: every event says whether it is CONFIRMED (the game itself showed it: a kill message,
a red kill-feed row with the streamer's name, a K/D/A change) or only a guess ("confirmed":
false, e.g. a possible clutch, a sound, a kill-feed row whose side is unknown), with a
"confidence" 0..1. The UI marks the guesses; they are never presented as facts.
"""

from __future__ import annotations

from difflib import SequenceMatcher

from .presets import (LOL_ENEMY, LOL_STEAL, has_headshot, kill_count, match_rules, multi_count, nickname,
                      normalize)

# How much each event lifts the hype curve (0..1): pentakill >> double kill.
STRENGTH = {
    "lol_pentakill": 1.0, "lol_quadrakill": 0.9, "lol_triplekill": 0.75, "lol_doublekill": 0.55,
    "lol_kill": 0.4, "lol_assist": 0.12, "lol_death": 0.2,
    "lol_first_blood": 0.55, "lol_shutdown": 0.65, "lol_ace": 0.75,
    "lol_baron_steal": 0.95, "lol_dragon_steal": 0.85, "lol_baron": 0.5, "lol_dragon": 0.35,
    "lol_victory": 0.6, "lol_defeat": 0.35,
    "df_multikill": 0.6, "df_kill": 0.4, "df_revenge": 0.45, "df_knock": 0.18, "df_revive": 0.15,
    "df_assist": 0.08, "df_death": 0.3, "df_extracted": 0.8, "df_extract_failed": 0.5,
    # FragForge
    "pubg_kill": 0.5, "pubg_headshot": 0.6, "pubg_knock": 0.3, "pubg_multikill": 0.7,
    "pubg_chicken_dinner": 1.0, "pubg_death": 0.3,
    "cs2_kill": 0.45, "cs2_headshot": 0.55, "cs2_multikill": 0.7, "cs2_ace": 1.0, "cs2_clutch": 0.7,
    "cs2_death": 0.25, "cs2_match_win": 0.6, "cs2_match_loss": 0.3,
}
# Codes that are guesses by nature (never confirmed by the game's own HUD).
ALWAYS_UNCONFIRMED = {"cs2_clutch"}
MULTI_NAMES = {2: "lol_doublekill", 3: "lol_triplekill", 4: "lol_quadrakill", 5: "lol_pentakill"}
LOL_MULTI_GAP = 10.0  # seconds between kills of a multikill (the game's own rule)
LOL_PENTA_GAP = 30.0  # the 5th kill may come later (if nobody else on the enemy team respawns)
DF_MULTI_GAP = 10.0
DF_LINE_PRIORITY = ["df_multi_line", "df_revenge", "df_revive", "df_assist", "df_kill", "df_knock"]


def df_multikill_strength(n: int) -> float:
    return {2: 0.65, 3: 0.85, 4: 0.95}.get(n, 1.0 if n >= 5 else 0.4)


def _ev(t: float, code: str, value=None, start: float | None = None, end: float | None = None,
        source: str = "screen", strength: float | None = None, confirmed: bool = True,
        confidence: float = 0.9) -> dict:
    confirmed = bool(confirmed) and code not in ALWAYS_UNCONFIRMED
    e = {"t": round(t, 2), "code": code, "strength": round(strength if strength is not None else STRENGTH[code], 3),
         "start": round(start if start is not None else t, 2), "end": round(end if end is not None else t, 2),
         "source": source, "confirmed": confirmed, "confidence": round(float(confidence), 3)}
    if value is not None:
        e["value"] = value
    return e


def _dedupe(events: list[dict], window: float) -> list[dict]:
    out: list[dict] = []
    last: dict[str, float] = {}
    for e in sorted(events, key=lambda e: e["t"]):
        if e["t"] - last.get(e["code"], -1e9) < window:
            continue
        last[e["code"]] = e["t"]
        out.append(e)
    return out


# ------------------------------------------------------------------ League of Legends


def _plausible(a: dict, b: dict) -> bool:
    dk, dd, da = b["k"] - a["k"], b["d"] - a["d"], b["a"] - a["a"]
    return min(dk, dd, da) >= 0 and dk <= 5 and dd <= 3 and da <= 8


def lol_kda_series(obs: list[dict]) -> list[dict]:
    """Confirmed K/D/A values in time order (with the time each was first seen). A new value
    counts once a later reading agrees with it (the same value, or one that can follow it), so
    a single misread never becomes a kill. A confirmed drop to ~0/0/0 is a new game."""
    readings = sorted((o for o in obs if o["kind"] == "kda"), key=lambda o: o["t"])
    out: list[dict] = []
    cur = None
    for i, o in enumerate(readings):
        key = (o["k"], o["d"], o["a"])
        if cur is not None and key == (cur["k"], cur["d"], cur["a"]):
            continue
        nxt = readings[i + 1] if i + 1 < len(readings) else None
        if nxt is not None and (nxt["k"], nxt["d"], nxt["a"]) != key and not _plausible(o, nxt):
            continue  # not confirmed by the next reading
        if cur is None:
            if sum(key) <= 3:
                cur = o
                out.append(o)
        elif _plausible(cur, o):
            cur = o
            out.append(o)
        elif sum(key) <= 2 and nxt is not None and (nxt["k"], nxt["d"], nxt["a"]) == key:
            cur = {**o, "new_game": True}
            out.append(cur)
    return out


# Banners the game shows for every player: they only count when the streamer got a kill
# at the same moment.
GLOBAL_BANNERS = {"lol_first_blood", "lol_shutdown", "lol_doublekill", "lol_triplekill", "lol_quadrakill",
                  "lol_pentakill"}


def lol_events(obs: list[dict], game_name: str = "lol") -> list[dict]:
    events: list[dict] = []
    series = lol_kda_series(obs)
    teams = sorted((o for o in obs if o["kind"] == "team"), key=lambda o: o["t"])
    kills: list[float] = []
    prev = None
    for o in series:
        if prev is not None and not o.get("new_game"):
            dk, dd, da = o["k"] - prev["k"], o["d"] - prev["d"], o["a"] - prev["a"]
            kills += [o["t"]] * dk
            if da > 0:
                events.append(_ev(o["t"], "lol_assist", value=str(da) if da > 1 else None, source="kda"))
            if dd > 0:
                events.append(_ev(o["t"], "lol_death", source="kda"))
        prev = o

    # Multikills from kill timing (works for any client language).
    chains: list[list[float]] = []
    for t in kills:
        if chains and len(chains[-1]) < 5 and (t - chains[-1][-1] <= LOL_MULTI_GAP
                                               or (len(chains[-1]) == 4 and t - chains[-1][-1] <= LOL_PENTA_GAP)):
            chains[-1].append(t)
        else:
            chains.append([t])
    for ch in chains:
        if len(ch) >= 2:
            events.append(_ev(ch[-1], MULTI_NAMES[len(ch)], value=str(len(ch)), start=ch[0], end=ch[-1], source="kda"))
        else:
            events.append(_ev(ch[0], "lol_kill", source="kda"))
    # First blood: the streamer's kill that made the game's first point.
    if kills:
        t = kills[0]
        seen = [x for x in teams if x["t"] <= t + 3]
        if seen and all(x["ally"] + x["enemy"] <= 1 for x in seen):
            events.append(_ev(t, "lol_first_blood", source="kda"))

    # Announcer banners and result screens (OCR text).
    for o in obs:
        if o["kind"] != "text":
            continue
        for code in match_rules(game_name, o["region"], o["text"]):
            norm = normalize(o["text"])
            if code in GLOBAL_BANNERS and not any(abs(o["t"] - c) <= 6 for c in kills):
                continue  # announced for another player
            if code in ("lol_baron", "lol_dragon"):
                if any(w.startswith(e[:4]) for w in norm.split() for e in LOL_ENEMY):
                    continue  # the enemy took it
                if any(w in norm for w in LOL_STEAL):
                    code = code + "_steal"
            events.append(_ev(o["t"], code, source="banner", value=o["text"][:60]))

    # A banner multikill confirms (or upgrades) the K/D/A one near it; keep one per moment.
    multi = [e for e in events if e["code"] in MULTI_NAMES.values()]
    multi.sort(key=lambda e: (-e["strength"], e["t"]))
    kept: list[dict] = []
    for e in multi:
        if any(abs(e["t"] - k["t"]) <= 12 for k in kept):
            continue
        kept.append(e)
    others = [e for e in events if e["code"] not in MULTI_NAMES.values()]
    for e in kept:  # single kills inside a multikill are part of it
        others = [o for o in others if not (o["code"] == "lol_kill" and e["start"] - 1 <= o["t"] <= e["end"] + 1)]
    windows = {"lol_victory": 60, "lol_defeat": 60, "lol_first_blood": 300}
    out = kept + [e for e in others if e["code"] not in windows and e["source"] != "banner"]
    for code, w in windows.items():
        out += _dedupe([e for e in others if e["code"] == code], w)
    out += _dedupe([e for e in others if e["source"] == "banner" and e["code"] not in windows], 8)
    return sorted(out, key=lambda e: e["t"])


# ------------------------------------------------------------------ Delta Force


def df_events(obs: list[dict], game_name: str = "delta_force") -> list[dict]:
    """Kills from the skull icon (one "episode" per time it appears), counted with the score
    lines read while it is shown ("Öldürme +100 DP" x2 = two kills at once)."""
    obs = sorted(obs, key=lambda o: o["t"])
    events: list[dict] = []
    onsets = [o["t"] for o in obs if o["kind"] == "icon" and o["icon"] == "skull"]
    reads = [o for o in obs if o["kind"] == "lines"]
    kills: list[tuple[float, int]] = []  # (time, kills at that moment)
    for i, t0 in enumerate(onsets):
        t1 = min(onsets[i + 1] if i + 1 < len(onsets) else 1e12, t0 + 4.0)
        n, revenge = 1, False
        for r in reads:
            if not t0 <= r["t"] < t1:
                continue
            codes = [next((c for c in DF_LINE_PRIORITY if c in match_rules(game_name, "lines", x)), None)
                     for x in r["texts"]]
            n = max(n, codes.count("df_kill"))
            for x, c in zip(r["texts"], codes):
                if c == "df_multi_line":
                    n = max(n, multi_count(x) or 2)
                revenge = revenge or c == "df_revenge"
        kills.append((t0, min(n, 5)))
        if revenge:
            events.append(_ev(t0, "df_revenge", source="icon"))
    for o in obs:
        if o["kind"] == "icon" and o["icon"] in ("revive", "assist"):
            events.append(_ev(o["t"], f"df_{o['icon']}", source="icon"))
        elif o["kind"] == "text" and o["region"] == "center":
            for code in match_rules(game_name, "center", o["text"]):
                events.append(_ev(o["t"], code, source="screen", value=o["text"][:60]))
        elif o["kind"] == "killcard":
            events.append(_ev(o["t"], "df_death", source="screen"))

    chains: list[list[tuple[float, int]]] = []
    for k in kills:
        if chains and k[0] - chains[-1][-1][0] <= DF_MULTI_GAP:
            chains[-1].append(k)
        else:
            chains.append([k])
    for ch in chains:
        n = sum(c for _, c in ch)
        if n >= 2:
            events.append(_ev(ch[-1][0], "df_multikill", value=str(n), start=ch[0][0], end=ch[-1][0], source="icon",
                              strength=df_multikill_strength(n)))
        else:
            events.append(_ev(ch[0][0], "df_kill", source="icon"))
    screen = [e for e in events if e["code"] in ("df_extracted", "df_extract_failed")]
    deaths = [e for e in events if e["code"] == "df_death"]
    rest = [e for e in events if e["code"] not in ("df_extracted", "df_extract_failed", "df_death")]
    return sorted(rest + _dedupe(screen, 60) + _dedupe(deaths, 15), key=lambda e: e["t"])


# ------------------------------------------------------------------ FragForge: PUBG: Battlegrounds

PUBG_MULTI_GAP = 20.0  # seconds between kills that still count as one fight
PUBG_SAME_MSG = 4.5  # one message stays ~3-4 s on screen (it is read up to 3 times)


def multikill_strength(n: int) -> float:
    return {2: 0.65, 3: 0.82, 4: 0.93}.get(n, 1.0 if n >= 5 else 0.45)


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def _conf_from_ocr(conf: float | None, base: float = 0.55) -> float:
    c = 0.75 if conf is None else float(conf)
    return min(0.98, base + (1 - base) * max(0.0, min(1.0, c)))


def _name_side(text: str, name: str) -> tuple[str | None, float]:
    """Where the streamer's name is in a kill-feed row: "left" (attacker), "right" (victim),
    None; and how well it matched (0..1)."""
    words = normalize(text).split()
    target = normalize(name).replace(" ", "")
    if not words or len(target) < 2:
        return None, 0.0
    best, best_i = 0.0, -1
    for i, w in enumerate(words):
        r = 1.0 if w == target else SequenceMatcher(None, w, target).ratio()
        if r > best:
            best, best_i = r, i
    if best < 0.75:
        return None, best
    # by characters, so a long victim name doesn't shift the middle
    pos = sum(len(w) + 1 for w in words[:best_i]) + len(words[best_i]) / 2
    total = sum(len(w) + 1 for w in words)
    return ("left" if pos < total / 2 else "right"), best


def _chain(kills: list[dict], gap: float) -> list[list[dict]]:
    chains: list[list[dict]] = []
    for k in sorted(kills, key=lambda e: e["t"]):
        if chains and k["t"] - chains[-1][-1]["t"] <= gap:
            chains[-1].append(k)
        else:
            chains.append([k])
    return chains


def pubg_events(obs: list[dict], game_name: str = "pubg") -> list[dict]:
    """Kills and knocks from the message under the crosshair ("YOU KILLED x WITH y", the kill
    counter, "headshot"); the kill feed with the streamer's name only backs them up; end
    screens (chicken dinner / better luck next time)."""
    obs = sorted(obs, key=lambda o: o["t"])
    events: list[dict] = []
    kills: list[dict] = []
    knocks: list[dict] = []
    for o in obs:
        if o["kind"] != "text":
            continue
        if o["region"] == "center":
            for code in match_rules(game_name, "center", o["text"]):
                events.append(_ev(o["t"], code, source="screen", value=o["text"][:60],
                                  confidence=_conf_from_ocr(o.get("conf"))))
            continue
        if o["region"] != "kill_msg":
            continue
        codes = match_rules(game_name, "kill_msg", o["text"])
        if not codes:
            continue
        kind = "kill" if "pubg_kill" in codes else "knock"
        whole = o.get("all") or o["text"]
        item = {"t": o["t"], "text": o["text"], "n": kill_count(whole), "hs": has_headshot(whole),
                "conf": _conf_from_ocr(o.get("conf"))}
        bucket = kills if kind == "kill" else knocks
        last = bucket[-1] if bucket else None
        same = (last is not None and item["t"] - last["t_last"] <= PUBG_SAME_MSG
                and not (item["n"] and last["n"] and item["n"] > last["n"])
                and _similar(item["text"], last["text"]) >= 0.55)
        if same:  # the same message read again: keep what the clearer read saw
            last["t_last"] = item["t"]
            last["hs"] = last["hs"] or item["hs"]
            last["n"] = last["n"] or item["n"]
            last["conf"] = max(last["conf"], item["conf"])
        else:
            bucket.append({**item, "t_last": item["t"]})

    # Kill feed (only recorded with an in-game name): backs up a message kill, or adds an
    # unconfirmed one (the feed alone can't tell a knock from a kill).
    name = nickname(game_name)
    for o in obs:
        if o["kind"] != "feed" or not name:
            continue
        for text in o["texts"]:
            side, how = _name_side(text, name)
            if side != "left":
                continue
            near = [k for k in kills + knocks if abs(k["t"] - o["t"]) <= 5]
            if near:
                for k in near:
                    k["feed"] = True
            elif not any(abs(k["t"] - o["t"]) <= 5 and k.get("from_feed") for k in kills):
                kills.append({"t": o["t"], "t_last": o["t"], "text": text, "n": None, "hs": has_headshot(text),
                              "conf": round(0.45 + 0.1 * how, 3), "from_feed": True})

    for k in knocks:
        events.append(_ev(k["t"], "pubg_knock", source="kill_msg", value="HS" if k["hs"] else None,
                          confidence=k["conf"]))
    for ch in _chain(kills, PUBG_MULTI_GAP):
        confirmed = all(not k.get("from_feed") for k in ch)
        if len(ch) >= 2:
            conf = min(k["conf"] for k in ch)
            events.append(_ev(ch[-1]["t"], "pubg_multikill", value=str(len(ch)), start=ch[0]["t"], end=ch[-1]["t"],
                              source="kill_msg", strength=multikill_strength(len(ch)), confirmed=confirmed,
                              confidence=conf))
            for k in ch:
                if k["hs"]:
                    events.append(_ev(k["t"], "pubg_headshot", source="kill_msg", confirmed=not k.get("from_feed"),
                                      confidence=k["conf"]))
        else:
            k = ch[0]
            src = "kill_feed" if k.get("from_feed") else ("kill_msg+feed" if k.get("feed") else "kill_msg")
            events.append(_ev(k["t"], "pubg_headshot" if k["hs"] else "pubg_kill", source=src,
                              confirmed=not k.get("from_feed"),
                              confidence=min(0.98, k["conf"] + (0.05 if k.get("feed") else 0))))
    screens = [e for e in events if e["code"] in ("pubg_chicken_dinner", "pubg_death")]
    rest = [e for e in events if e not in screens]
    return sorted(rest + _dedupe(screens, 60), key=lambda e: e["t"])


# ------------------------------------------------------------------ FragForge: Counter-Strike 2

CS2_ROUND_GAP = 40.0  # without the round timer: kills further apart are another round
CS2_ROUND_MAX = 160.0


def _same_name(a: str, b: str) -> bool:
    """The same player name read with OCR noise ("zorr0" ~ "zorro"); names that differ only in
    their trailing number ("enemy1", "enemy2") are different players."""
    if a == b:
        return True
    if a.rstrip("0123456789") == b.rstrip("0123456789"):
        return False
    return SequenceMatcher(None, a, b).ratio() >= 0.8


def learn_nickname(rows: list[dict]) -> tuple[str | None, int]:
    """The streamer's name from the red-framed kill-feed rows: every one of them involves the
    streamer, so the word they share is the name. (name, rows it was found in)."""
    sets = [{w for w in normalize(r["text"]).split() if len(w) >= 3 and not w.isdigit()} for r in rows]
    sets = [s for s in sets if s]
    if len(sets) < 2:
        return None, 0
    words = sorted({w for s in sets for w in s})
    # Rank by exact repeats first ("enemy1", "enemy2" look alike but are different players),
    # then by near repeats (OCR noise: "zorr0"), then the longer word.
    best, best_key = None, (0, 0, 0)
    for w in words:
        exact = sum(1 for s in sets if w in s)
        near = sum(1 for s in sets if any(_same_name(x, w) for x in s))
        key = (exact, near, len(w))
        if key > best_key:
            best, best_key = w, key
    exact, support = best_key[0], best_key[1]
    if best is None or exact < 2 or support < max(2, int(0.6 * len(sets) + 0.5)):
        return None, support
    return best, support


def split_rounds(kills: list[dict]) -> list[tuple[list[dict], bool]]:
    """Kills -> rounds; (kills, True when the round timer confirmed it is one round)."""
    rounds: list[tuple[list[dict], bool]] = []
    cur: list[dict] = []
    timer_ok = True
    for k in sorted(kills, key=lambda e: e["t"]):
        if not cur:
            cur, timer_ok = [k], True
            continue
        prev = cur[-1]
        dt = k["t"] - prev["t"]
        t1, t2 = prev.get("timer"), k.get("timer")
        same = None
        if t1 is not None and t2 is not None:  # the timer counted down by about the time that passed
            same = t2 <= t1 + 1 and abs((t1 - t2) - dt) <= 10
        if same is None:
            timer_ok = False
            same = dt <= CS2_ROUND_GAP and k["t"] - cur[0]["t"] <= CS2_ROUND_MAX
        if same:
            cur.append(k)
        else:
            rounds.append((cur, timer_ok))
            cur, timer_ok = [k], True
    if cur:
        rounds.append((cur, timer_ok and len(cur) > 1))
    return rounds


def cs2_events(obs: list[dict], game_name: str = "cs2") -> list[dict]:
    """Own kills and deaths from the red-framed kill-feed rows: the streamer's name on the left
    = a kill, on the right = their death. The name comes from Settings (game nicknames) or is
    learned from the rows; without it a red row is only an unconfirmed kill. Kills in one round
    make 2K-4K / ace; a possible clutch is always only a guess."""
    obs = sorted(obs, key=lambda o: o["t"])
    rows = [o for o in obs if o["kind"] == "feed_row"]
    given = nickname(game_name)
    learned, support = (None, 0) if given else learn_nickname(rows)
    name = given or learned
    kills: list[dict] = []
    events: list[dict] = []
    for r in rows:
        side, how = _name_side(r["text"], name) if name else (None, 0.0)
        ocr = _conf_from_ocr(r.get("conf"), base=0.5)
        hs = r.get("hs") is not None and r["hs"] >= 0.8
        if side == "right":
            conf = (0.9 if given else 0.8) * min(1.0, 0.6 + 0.4 * how) * ocr
            events.append(_ev(r["t"], "cs2_death", source="kill_feed", confidence=round(conf, 3),
                              confirmed=bool(given) or support >= 3))
            continue
        if side == "left":
            conf = (0.95 if given else 0.85) * min(1.0, 0.6 + 0.4 * how) * ocr
            confirmed = bool(given) or support >= 3
        else:  # a red row, but whose side is unknown: probably a kill (a death happens once a round)
            conf, confirmed = 0.45 * ocr, False
        kills.append({"t": r["t"], "timer": r.get("timer"), "hs": hs, "conf": round(conf, 3), "confirmed": confirmed})
    deaths = [e["t"] for e in events if e["code"] == "cs2_death"]
    for rnd, timer_ok in split_rounds(kills):
        k = len(rnd)
        if k < 2:
            x = rnd[0]
            events.append(_ev(x["t"], "cs2_headshot" if x["hs"] else "cs2_kill", source="kill_feed",
                              confirmed=x["confirmed"], confidence=x["conf"]))
            continue
        base = sum(x["conf"] for x in rnd) / k
        conf = base * (0.95 if timer_ok else 0.75)
        confirmed = all(x["confirmed"] for x in rnd) and timer_ok
        if k >= 5:
            events.append(_ev(rnd[-1]["t"], "cs2_ace", value=str(k), start=rnd[0]["t"], end=rnd[-1]["t"],
                              source="kill_feed", confirmed=confirmed, confidence=round(conf, 3)))
        else:
            events.append(_ev(rnd[-1]["t"], "cs2_multikill", value=str(k), start=rnd[0]["t"], end=rnd[-1]["t"],
                              source="kill_feed", strength=multikill_strength(k), confirmed=confirmed,
                              confidence=round(conf, 3)))
        for x in rnd:
            if x["hs"]:
                events.append(_ev(x["t"], "cs2_headshot", source="kill_feed", confirmed=x["confirmed"],
                                  confidence=x["conf"]))
        span = rnd[-1]["t"] - rnd[0]["t"]
        died = any(rnd[0]["t"] <= d <= rnd[-1]["t"] + 10 for d in deaths)
        if k >= 3 and span >= 15 and not died:
            # Not checkable from the HUD (how many teammates were alive): a candidate only.
            events.append(_ev(rnd[-1]["t"], "cs2_clutch", value=str(k), start=rnd[0]["t"], end=rnd[-1]["t"],
                              source="guess", confirmed=False, confidence=0.35))
    for o in obs:
        if o["kind"] == "text" and o["region"] == "center":
            for code in match_rules(game_name, "center", o["text"]):
                events.append(_ev(o["t"], code, source="screen", value=o["text"][:60],
                                  confidence=_conf_from_ocr(o.get("conf"))))
    screens = [e for e in events if e["code"] in ("cs2_match_win", "cs2_match_loss")]
    dead = [e for e in events if e["code"] == "cs2_death"]
    rest = [e for e in events if e not in screens and e not in dead]
    return sorted(rest + _dedupe(screens, 120) + _dedupe(dead, 20), key=lambda e: e["t"])


def build_events(game: str, obs: list[dict]) -> list[dict]:
    if game == "lol":
        return lol_events(obs)
    if game == "delta_force":
        return df_events(obs)
    if game == "pubg":
        return pubg_events(obs)
    if game == "cs2":
        return cs2_events(obs)
    return []
