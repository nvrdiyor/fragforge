"""FragForge: PUBG + Counter-Strike 2 events (text rules, event building, kill-feed image code,
the scanner on synthetic frames). No real gameplay here: these check the logic, not how well
it works on real PUBG / CS2 videos."""

from __future__ import annotations

import cv2
import numpy as np
import pytest

from sharkyclips import config
from sharkyclips.game import combine, feed
from sharkyclips.game.events import _name_side, cs2_events, learn_nickname, pubg_events, split_rounds
from sharkyclips.game.frames import Frame
from sharkyclips.game.hud import Scanner
from sharkyclips.game.presets import has_headshot, kill_count, match_rules, scaled_boxes


# ------------------------------------------------------------------ text rules


def test_pubg_kill_message_rules():
    m = lambda s: match_rules("pubg", "kill_msg", s)  # noqa: E731
    assert m("YOU KILLED Enemy123 WITH M416") == ["pubg_kill"]
    assert m("You killed Enemy123 with Kar98k by headshot 3 kills") == ["pubg_kill"]
    assert m("YOU KNOCKED OUT Enemy123 WITH AKM") == ["pubg_knock"]
    assert m("Y0U KlLLED Enemy WITH AWM") == ["pubg_kill"]  # OCR noise
    assert m("YOU WERE KILLED BY Enemy123") == []  # the streamer's own death is not a kill
    assert m("Enemy123 knocked you out") == []
    assert kill_count("YOU KILLED x WITH M416 3 KILLS") == 3
    assert kill_count("YOU KILLED x WITH M416") is None
    assert has_headshot("YOU KILLED x WITH AWM BY HEADSHOT") and not has_headshot("YOU KILLED x WITH AWM")


def test_end_screen_rules():
    assert match_rules("pubg", "center", "WINNER WINNER CHICKEN DINNER!") == ["pubg_chicken_dinner"]
    assert match_rules("pubg", "center", "BETTER LUCK NEXT TIME") == ["pubg_death"]
    assert match_rules("cs2", "center", "VICTORY") == ["cs2_match_win"]
    assert match_rules("cs2", "center", "DEFEAT") == ["cs2_match_loss"]


def test_new_games_have_boxes_at_720p():
    for game, regions in (("pubg", {"kill_msg", "killfeed", "center"}), ("cs2", {"killfeed", "timer", "center"})):
        boxes = scaled_boxes(game, 1280, 720)
        assert regions <= set(boxes)
        for b in boxes.values():
            assert b.x >= 0 and b.y >= 0 and b.x + b.w <= 1280 and b.y + b.h <= 720


# ------------------------------------------------------------------ PUBG events


def _msg(t, text, conf=0.9):
    return {"t": t, "kind": "text", "region": "kill_msg", "text": text, "conf": conf}


def test_pubg_one_message_read_three_times_is_one_kill():
    obs = [_msg(10, "YOU KILLED Bob WITH M416"), _msg(11, "YOU KILLED Bob WITH M416 1 KILL"),
           _msg(12, "Y0U KILLED B0b WITH M416")]
    ev = pubg_events(obs)
    assert [e["code"] for e in ev] == ["pubg_kill"]
    assert ev[0]["confirmed"] is True and 0.5 < ev[0]["confidence"] <= 0.98


def test_pubg_multikill_headshot_and_knock():
    obs = [_msg(100, "YOU KNOCKED OUT Ann WITH AKM"),
           _msg(104, "YOU KILLED Ann WITH AKM 1 KILL"),
           _msg(105, "YOU KILLED Bob WITH AKM BY HEADSHOT 2 KILLS"),  # counter grew: a new kill
           _msg(118, "YOU KILLED Cid WITH AKM 3 KILLS"),
           _msg(300, "YOU KILLED Dan WITH AWM 4 KILLS")]  # much later: on its own
    ev = pubg_events(obs)
    codes = [e["code"] for e in ev]
    assert codes.count("pubg_knock") == 1
    multi = [e for e in ev if e["code"] == "pubg_multikill"]
    assert len(multi) == 1 and multi[0]["value"] == "3" and multi[0]["start"] == 104 and multi[0]["end"] == 118
    assert multi[0]["confirmed"] is True
    assert [e["t"] for e in ev if e["code"] == "pubg_headshot"] == [105]
    assert [e["t"] for e in ev if e["code"] == "pubg_kill"] == [300]


def test_pubg_chicken_dinner_once():
    obs = [{"t": 900 + i, "kind": "text", "region": "center", "text": "WINNER WINNER CHICKEN DINNER"} for i in range(3)]
    ev = pubg_events(obs)
    assert [e["code"] for e in ev] == ["pubg_chicken_dinner"]


def test_pubg_kill_feed_needs_the_nickname(monkeypatch):
    feed_obs = [{"t": 50, "kind": "feed", "texts": ["StreamerX [M416] Enemy"], "confs": [0.9]},
                {"t": 80, "kind": "feed", "texts": ["Enemy [AKM] StreamerX"], "confs": [0.9]}]
    assert pubg_events(feed_obs) == []  # no name: the feed says nothing about the streamer
    monkeypatch.setattr(config, "get", lambda k, d=None: {"pubg": "StreamerX"} if k == "game_nicknames" else d)
    ev = pubg_events(feed_obs)
    assert [e["code"] for e in ev] == ["pubg_kill"]  # their own death on the right is not a kill
    assert ev[0]["t"] == 50 and ev[0]["confirmed"] is False and ev[0]["confidence"] < 0.6
    # with the message under the crosshair it is a confirmed kill, a bit surer
    ev2 = pubg_events(feed_obs + [_msg(49, "YOU KILLED Enemy WITH M416")])
    assert [(e["code"], e["confirmed"]) for e in ev2] == [("pubg_kill", True)]
    assert ev2[0]["source"] == "kill_msg+feed"


# ------------------------------------------------------------------ CS2 events


def _row(t, text, timer=None, hs=None, conf=0.9):
    return {"t": t, "kind": "feed_row", "text": text, "conf": conf, "red": 0.9, "timer": timer, "hs": hs}


def test_name_side():
    assert _name_side("s1mpleFan AK-47 Enemy", "s1mplefan") == ("left", 1.0)
    assert _name_side("Enemy AK-47 s1mpleFan", "s1mplefan")[0] == "right"
    assert _name_side("Enemy AK-47 Other", "s1mplefan")[0] is None


def test_cs2_learns_the_name_from_red_rows():
    rows = [_row(10, "Zorro ak47 enemy1"), _row(20, "Zorro awp enemy2"), _row(30, "enemy3 m4a1 Zorro"),
            _row(200, "Zorro deagle enemy4")]
    name, support = learn_nickname(rows)
    assert name == "zorro" and support == 4
    ev = cs2_events(rows)
    codes = [(e["code"], e["confirmed"]) for e in ev]
    assert ("cs2_death", True) in codes
    assert ("cs2_multikill", True) not in codes  # no round timer: two kills 10 s apart = unsure round
    multi = [e for e in ev if e["code"] == "cs2_multikill"]
    assert len(multi) == 1 and multi[0]["value"] == "2" and multi[0]["confirmed"] is False
    assert [e["t"] for e in ev if e["code"] == "cs2_kill"] == [200]


def test_cs2_without_a_name_only_guesses():
    ev = cs2_events([_row(10, "a b c")])
    assert len(ev) == 1 and ev[0]["code"] == "cs2_kill" and ev[0]["confirmed"] is False
    assert ev[0]["confidence"] < 0.5


def test_cs2_ace_with_round_timer_and_clutch_is_only_a_guess(monkeypatch):
    monkeypatch.setattr(config, "get", lambda k, d=None: {"cs2": "Zorro"} if k == "game_nicknames" else d)
    rows = [_row(100 + dt, f"Zorro ak47 enemy{i}", timer=90 - dt, hs=0.9 if i == 0 else None)
            for i, dt in enumerate((0, 6, 12, 20, 31))]
    ev = cs2_events(rows)
    ace = [e for e in ev if e["code"] == "cs2_ace"]
    assert len(ace) == 1 and ace[0]["value"] == "5" and ace[0]["confirmed"] is True
    assert ace[0]["start"] == 100 and ace[0]["end"] == 131
    clutch = [e for e in ev if e["code"] == "cs2_clutch"]
    assert len(clutch) == 1 and clutch[0]["confirmed"] is False and clutch[0]["confidence"] < 0.5
    assert [e["t"] for e in ev if e["code"] == "cs2_headshot"] == [100]


def test_cs2_no_clutch_when_the_streamer_died(monkeypatch):
    monkeypatch.setattr(config, "get", lambda k, d=None: {"cs2": "Zorro"} if k == "game_nicknames" else d)
    rows = [_row(100, "Zorro ak47 a", timer=90), _row(110, "Zorro ak47 b", timer=80),
            _row(120, "Zorro ak47 c", timer=70), _row(125, "enemy ak47 Zorro", timer=65)]
    codes = [e["code"] for e in cs2_events(rows)]
    assert "cs2_multikill" in codes and "cs2_death" in codes and "cs2_clutch" not in codes


def test_split_rounds_by_timer():
    k = [{"t": 0, "timer": 100}, {"t": 10, "timer": 90}, {"t": 20, "timer": 110}]  # timer jumped up: new round
    rounds = split_rounds(k)
    assert [len(r) for r, _ok in rounds] == [2, 1] and rounds[0][1] is True
    k2 = [{"t": 0}, {"t": 30}, {"t": 100}]  # no timer: 40 s gap rule
    assert [len(r) for r, _ok in split_rounds(k2)] == [2, 1]


# ------------------------------------------------------------------ sounds alone are guesses


def test_sound_alone_is_never_confirmed():
    evs = combine("cs2", {"obs": []}, [{"t": 5.0, "code": "cs2_kill", "score": 0.82, "file": "kill.wav"}])
    assert len(evs) == 1 and evs[0]["confirmed"] is False and evs[0]["confidence"] <= 0.6
    assert evs[0]["strength"] <= 0.6


# ------------------------------------------------------------------ kill feed image code


def _feed_image(rows: list[tuple[str, bool]], w: int = 560, row_h: int = 30, top: int = 6) -> np.ndarray:
    """A synthetic CS2-like kill feed: dark see-through rows with white text, a red frame on
    the streamer's rows."""
    rng = np.random.default_rng(1)
    noise = rng.integers(40, 170, (top + row_h * len(rows) + 20, w, 3)).astype(np.uint8)
    img = cv2.GaussianBlur(noise, (0, 0), 2.5)  # the map behind the feed: busy, but not text
    for i, (text, mine) in enumerate(rows):
        y0 = top + i * row_h
        (tw, _th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 1)
        x0 = w - tw - 20
        cv2.rectangle(img, (x0 - 8, y0 + 2), (w - 8, y0 + row_h - 4), (25, 25, 25), -1)
        if mine:
            cv2.rectangle(img, (x0 - 8, y0 + 2), (w - 8, y0 + row_h - 4), (30, 30, 220), 2)
        cv2.putText(img, text, (x0, y0 + row_h - 11), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (245, 245, 245), 1, cv2.LINE_AA)
    return img


def test_segment_rows_and_red_frame():
    img = _feed_image([("Enemy1 AK-47 Enemy2", False), ("Zorro AWP Enemy3", True), ("Mate M4A1 Enemy4", False)])
    rows = feed.segment_rows(img)
    assert len(rows) == 3
    reds = [feed.red_frame(img, r) for r in rows]
    assert reds[1] >= 0.5 and reds[0] < 0.5 and reds[2] < 0.5


def test_novelty_old_row_moved_down_is_not_new():
    a = _feed_image([("Zorro AWP Enemy3", True)])
    b = _feed_image([("Other AK-47 Enemy9", False), ("Zorro AWP Enemy3", True)])  # pushed one line down
    c = _feed_image([("Zorro AWP Enemy8", True)])  # another victim
    ra, rb, rc = feed.segment_rows(a)[0], feed.segment_rows(b)[1], feed.segment_rows(c)[0]
    sa, sb, sc = feed.row_signature(a, ra), feed.row_signature(b, rb), feed.row_signature(c, rc)
    tr = feed.NoveltyTracker()
    assert tr.is_new(sa, 0.0)
    assert not tr.is_new(sb, 1.0)
    assert tr.is_new(sc, 2.0)
    assert tr.is_new(sa, 30.0)  # forgotten after the memory window


def test_parse_round_timer():
    assert feed.parse_round_timer("1:42") == 102
    assert feed.parse_round_timer("0.35") == 35
    assert feed.parse_round_timer("bomb") is None


# ------------------------------------------------------------------ scanner on synthetic frames


class FakeReader:
    """Stands in for OCR: returns the next scripted text for line(); area() reads nothing."""

    def __init__(self, text: str = "Zorro AWP Enemy3"):
        self.text, self.calls = text, 0

    def line(self, img):
        self.calls += 1
        return self.text, 0.95

    def area(self, img, min_score=0.5):
        return []


def _nv12(bgr: np.ndarray, t: float) -> Frame:
    h, w = bgr.shape[:2]
    yuv = cv2.cvtColor(bgr, cv2.COLOR_BGR2YUV_I420)
    y = yuv[:h]
    u = yuv[h:h + h // 4].reshape(h // 2, w // 2)
    v = yuv[h + h // 4:].reshape(h // 2, w // 2)
    return Frame(t, np.ascontiguousarray(y), np.ascontiguousarray(np.dstack([u, v])))


@pytest.mark.parametrize("mine", [True, False])
def test_scanner_reads_a_red_row_once(mine):
    w, h = 1920, 1080
    boxes = scaled_boxes("cs2", w, h)
    box = boxes["killfeed"]
    base = np.full((h, w, 3), 90, np.uint8)
    fimg = _feed_image([("Zorro AWP Enemy3", mine)], w=box.w)
    base[box.y:box.y + fimg.shape[0], box.x:box.x + fimg.shape[1]] = fimg[:, :box.w]
    reader = FakeReader()
    sc = Scanner("cs2", boxes, reader, 0, 10, nickname="Zorro")
    for i in range(8):  # the row stays on screen for 4 s
        sc.handle(_nv12(base, i * 0.5))
    rows = [o for o in sc.obs if o["kind"] == "feed_row"]
    if mine:
        assert len(rows) == 1 and rows[0]["text"] == "Zorro AWP Enemy3" and rows[0]["red"] >= 0.5
    else:
        assert rows == []


def test_pubg_scanner_reads_a_new_message_and_stops():
    w, h = 1920, 1080
    boxes = scaled_boxes("pubg", w, h)
    box = boxes["kill_msg"]
    rng = np.random.default_rng(3)
    base = cv2.GaussianBlur(rng.integers(30, 120, (h, w, 3)).astype(np.uint8), (0, 0), 4)
    shown = base.copy()
    cv2.putText(shown, "YOU KILLED Enemy WITH M416", (box.x + 200, box.y + 120), cv2.FONT_HERSHEY_SIMPLEX, 1.1,
                (250, 250, 250), 2, cv2.LINE_AA)
    reader = FakeReader("YOU KILLED Enemy WITH M416")
    sc = Scanner("pubg", boxes, reader, 0, 20)
    for i in range(20):  # 10 s: the message is on screen from 2 s to 5 s
        sc.handle(_nv12(shown if 4 <= i < 10 else base, i * 0.5))
    msgs = [o for o in sc.obs if o.get("region") == "kill_msg"]
    assert 1 <= len(msgs) <= 3 and all(2.0 <= o["t"] <= 4.5 for o in msgs)
    ev = pubg_events(sc.obs)
    assert [e["code"] for e in ev] == ["pubg_kill"] and ev[0]["confirmed"] is True


# ------------------------------------------------------------------ what users see


def test_reasons_carry_confirmed_and_text_says_unconfirmed():
    from sharkyclips.analyze import game_events_text
    from sharkyclips.highlights.signals.base import ReasonEvent
    from sharkyclips.shaping import reason_chips

    assert "confirmed" not in ReasonEvent(1.0, "laughter").to_dict()  # not a game event
    d = ReasonEvent(3.0, "cs2_clutch", "3", 0.7, confirmed=False, confidence=0.35).to_dict()
    assert d["confirmed"] is False and d["confidence"] == 0.35
    cand = {"start": 0.0, "end": 30.0, "reasons": [
        {"t": 5.0, "code": "cs2_multikill", "value": "3", "strength": 0.82, "confirmed": True, "confidence": 0.9},
        {"t": 6.0, "code": "cs2_kill", "strength": 0.45, "confirmed": True, "confidence": 0.9},
        {"t": 9.0, "code": "cs2_clutch", "value": "3", "strength": 0.7, "confirmed": False, "confidence": 0.35}]}
    text = game_events_text(cand)
    assert "3 kills in one round at +5s" in text and "possible clutch" in text and "unconfirmed, 35%" in text
    chips = reason_chips(cand)
    codes = [c["code"] for c in chips]
    assert "cs2_kill" not in codes  # the multikill says it already
    clutch = next(c for c in chips if c["code"] == "cs2_clutch")
    assert clutch["confirmed"] is False and clutch["confidence"] == 0.35
    multi = next(c for c in chips if c["code"] == "cs2_multikill")
    assert multi["value"] == "3" and multi["confirmed"] is True


def test_pubg_bank_and_other_game_names():
    from sharkyclips.titles import banks

    assert "pubg" in banks.ids() and banks.get("pubg")["name"] == "PUBG: Battlegrounds"
    assert banks.other_game("PUBG chicken dinner on Erangel", "pubg") is None
    assert banks.other_game("PUBG moments", "cs2") is not None
    assert banks.other_game("CS2 ace on Mirage", "pubg") is not None


def test_a_guess_never_names_the_event_in_titles():
    from sharkyclips.titles import banks

    bank = banks.get("cs2")
    sure = {"start": 0, "end": 30, "reasons": [{"t": 5, "code": "cs2_ace", "value": "5", "confirmed": True}]}
    guess = {"start": 0, "end": 30, "reasons": [{"t": 5, "code": "cs2_ace", "value": "5", "confirmed": False}]}
    keys = lambda c: [e["key"] for e in banks.clip_facts(bank, c, None)["events"]]  # noqa: E731
    assert "cs2_ace" in keys(sure)
    assert "cs2_ace" not in keys(guess)

