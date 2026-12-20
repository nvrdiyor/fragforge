"""Kill-feed helpers (FragForge, used for Counter-Strike 2).

A kill feed is a short stack of rows ("attacker [weapon] victim") on a dark, see-through box.
CS2 draws a red frame around the rows that involve the local player (their kills and their
death). These helpers cut the rows out of a colour crop, test for the red frame, and tell an
old row (still on screen, maybe moved down a line) from a new one.

Pure image code (numpy / OpenCV), tested on synthetic frames; it was not tuned on real CS2
footage yet.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class FeedRow:
    y0: int
    y1: int
    x0: int
    x1: int


def _text_mask(img_bgr: np.ndarray) -> np.ndarray:
    """Thin bright strokes (names are white, blue or yellow in CS2): a white top-hat on the
    brightest channel keeps text and drops large bright areas of the map behind the feed."""
    v = img_bgr.max(axis=2)
    k = max(9, img_bgr.shape[0] // 12) | 1
    hat = cv2.morphologyEx(v, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    return ((hat > 60) & (v > 130) & (_red_mask(img_bgr) == 0)).astype(np.uint8)  # the red frame is not text


def _red_mask(img_bgr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
    hue, sat, val = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    return (((hue <= 8) | (hue >= 170)) & (sat >= 110) & (val >= 110)).astype(np.int8)


def segment_rows(img_bgr: np.ndarray) -> list[FeedRow]:
    """Rows of a kill feed: bands of bright text on a dark box."""
    if img_bgr.size == 0:
        return []
    h, w = img_bgr.shape[:2]
    edges = _text_mask(img_bgr)
    prof = edges.sum(axis=1).astype(np.float32)
    active = prof >= max(3.0, 0.01 * w)
    rows: list[FeedRow] = []
    min_h = max(4, int(h * 0.015))
    max_h = max(min_h + 2, int(h * 0.30))
    y = 0
    while y < h:
        if not active[y]:
            y += 1
            continue
        y0, gap = y, 0
        while y < h and (active[y] or gap < 2):
            gap = 0 if active[y] else gap + 1
            y += 1
        y1 = y - gap
        if min_h <= (y1 - y0) <= max_h:
            cols = np.flatnonzero(edges[y0:y1].sum(axis=0) > 0)
            if len(cols):
                band = img_bgr[y0:y1, cols[0]:cols[-1] + 1]
                v = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)[..., 2]
                if np.median(v) < 140 and (v > 190).mean() > 0.02:  # dark box, bright text
                    rows.append(FeedRow(y0, y1, int(cols[0]), int(cols[-1]) + 1))
    return rows


def _longest_run(mask: np.ndarray) -> int:
    best = 0
    for line in mask:
        if line.sum() < 10:
            continue
        d = np.diff(np.concatenate([[0], line, [0]]))
        starts, ends = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
        if len(starts):
            best = max(best, int((ends - starts).max()))
    return best


def red_frame(img_bgr: np.ndarray, row: FeedRow, margin: int | None = None) -> float:
    """0..1: how sure a red frame runs along this row (the "it's you" mark in CS2). The frame
    is a box around the row: a red line above the text AND one below it (a neighbour row's
    frame shows on one side only)."""
    h, w = img_bgr.shape[:2]
    if margin is None:
        margin = max(5, int(0.8 * (row.y1 - row.y0)))
    y0, y1 = max(0, row.y0 - margin), min(h, row.y1 + margin)
    x0, x1 = max(0, row.x0 - margin * 3), min(w, row.x1 + margin * 3)
    red = _red_mask(img_bgr[y0:y1, x0:x1])
    if red.size == 0:
        return 0.0
    mid = (row.y0 + row.y1) // 2 - y0
    best = min(_longest_run(red[:mid]), _longest_run(red[mid:]))
    if best < 20:
        return 0.0
    return float(min(1.0, best / max(1, row.x1 - row.x0) / 0.6))


SIG_H = 16


def row_signature(img_bgr: np.ndarray, row: FeedRow) -> np.ndarray:
    """The row's bright text, cropped tight and scaled to SIG_H rows (so a row that moved a
    line down, or shifted a pixel by compression, still looks the same)."""
    band = img_bgr[row.y0:row.y1, row.x0:row.x1].max(axis=2).astype(np.float32)
    soft = np.clip((band - 140.0) / 60.0, 0.0, 1.0)
    ys, xs = np.nonzero(soft > 0.5)
    if len(xs) < 8:
        return np.zeros((SIG_H, 4), np.float32)
    crop = soft[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = crop.shape
    return cv2.resize(crop, (max(4, int(round(w * SIG_H / max(1, h)))), SIG_H), interpolation=cv2.INTER_AREA)


def row_similarity(a: np.ndarray, b: np.ndarray, max_shift: int = 2) -> float:
    """0..1. Different widths = different rows. Otherwise the best correlation over a few pixels
    of shift, but one letter-sized window that differs a lot (another victim with a similar
    name) makes it a different row."""
    wa, wb = a.shape[1], b.shape[1]
    if abs(wa - wb) > max(3, int(0.04 * max(wa, wb))):
        return 0.0
    if wb != wa:
        b = cv2.resize(b, (wa, a.shape[0]), interpolation=cv2.INTER_AREA)
    best_corr, best_diff = -1.0, None
    for dx in range(-max_shift, max_shift + 1):
        aa, bb = (a[:, dx:], b[:, :wa - dx]) if dx >= 0 else (a[:, :wa + dx], b[:, -dx:])
        if aa.shape[1] < 4:
            continue
        va, vb = aa - aa.mean(), bb - bb.mean()
        den = float(np.linalg.norm(va) * np.linalg.norm(vb))
        corr = float((va * vb).sum() / den) if den > 1e-6 else 0.0
        if corr > best_corr:
            best_corr, best_diff = corr, np.abs(aa - bb)
    if best_diff is None:
        return 0.0
    win = max(3, int(SIG_H * 0.7))
    col = best_diff.sum(axis=0)
    if len(col) >= win and np.convolve(col, np.ones(win), mode="valid").max() / (win * SIG_H) > 0.15:
        return min(best_corr, 0.3)
    return max(0.0, best_corr)


class NoveltyTracker:
    """Remembers the rows seen in the last `memory` seconds; is_new() = not one of them."""

    def __init__(self, memory: float = 14.0, threshold: float = 0.8) -> None:
        self.memory, self.threshold = memory, threshold
        self._sigs: list[tuple[float, np.ndarray]] = []

    def is_new(self, sig: np.ndarray, t: float) -> bool:
        self._sigs = [(st, s) for st, s in self._sigs if t - st <= self.memory]
        for i, (_st, s) in enumerate(self._sigs):
            if row_similarity(s, sig) >= self.threshold:
                self._sigs[i] = (t, s)  # still on screen
                return False
        self._sigs.append((t, sig))
        return True


def parse_round_timer(text: str) -> float | None:
    """'1:42' / '0.35' -> seconds left in the round."""
    m = re.search(r"([0-2])\s*[:.]\s*([0-5]\d)", text or "")
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None
