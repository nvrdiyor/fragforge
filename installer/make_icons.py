"""Draw the FragForge brand (logo, app icon, favicons) in every format the app needs.

    python installer/make_icons.py        (needs Pillow: pip install -r backend/requirements-dev.txt)

The mark: an angular, forward-leaning "F" forged in an electric-cyan-to-neon-purple gradient (a
bright bevel on its top edge gives the metal look), with a small crosshair locked onto the corner
the F points at. Three versions of one geometry:
  dark   gradient F + cyan crosshair on the #10131D tile  (app icon, tray, dark UI, favicon)
  light  deeper gradient on white                         (light UI, README on white)
  mark   no tile, currentColor                            (monochrome uses)
The full logo is the mark + the FRAGFORGE wordmark + the tagline "PLAY. FRAG. CREATE.".

Writes assets/icon/fragforge{,-light,-mark}.svg, fragforge.png (512), fragforge-1024.png,
fragforge-light.png, fragforge.ico, fragforge.icns, assets/logo/fragforge-logo{,-light}.{svg,png},
assets/logo/fragforge-logo-transparent.png, frontend/public/{favicon.svg,favicon.ico,
apple-touch-icon.png,logo-light.svg,logo-dark.svg,icon-192/512.png,icon-maskable-512.png} and
docs/logo-120.png. The shapes live here once (frontend/src/components/Brand.tsx and
backend/sharkyclips/web/splash.html copy the same paths), so every format matches.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_glyphs as glyphs  # noqa: E402  (outlines of the wordmark, generated data)

# Brand colours
BG = "#10131D"       # dark background
PANEL = "#222B3D"    # panel gray
CYAN = "#55E6FF"     # electric cyan
PURPLE = "#7957FF"   # neon purple
WHITE = "#FFFFFF"
CYAN_DEEP = "#0FA9CF"    # light-theme gradient (contrast on white)
PURPLE_DEEP = "#5A36EC"
TAGLINE = "PLAY. FRAG. CREATE."
RADIUS = 14          # tile corner radius on the 64 x 64 grid

# ------------------------------------------------------------------ geometry (64 x 64 grid)

SLANT = 0.2  # forward lean of the F


def _lean(pts):
    return [(round(x - 4 + (52 - y) * SLANT, 2), float(y)) for x, y in pts]


# Upright F with chamfered (cut) ends, then leaned forward.
F = _lean([(16, 12), (51, 12), (47, 20), (25, 20), (25, 28), (42, 28), (38, 35), (25, 35), (25, 48),
           (21, 52), (16, 52)])
# Bevel: a thin bright strip along the top edge of the top bar (the "forged metal" highlight).
BEVEL = _lean([(16.6, 12.6), (50.0, 12.6), (49.1, 14.4), (16.6, 14.4)])
CROSS_C, CROSS_R, CROSS_W = (44.5, 45.0), 6.4, 2.2
TICK_IN, TICK_OUT = 3.6, 10.2  # ticks from the centre: gap inside, past the ring outside


def _poly_d(pts) -> str:
    return "M" + "L".join(f"{x:g} {y:g}" for x, y in pts) + "Z"


def f_path() -> str:
    return _poly_d(F)


def bevel_path() -> str:
    return _poly_d(BEVEL)


def cross_path() -> str:
    """Ring (two arcs) + four ticks, drawn as one stroked path."""
    cx, cy = CROSS_C
    r = CROSS_R
    d = f"M{cx - r:g} {cy:g}a{r:g} {r:g} 0 1 0 {2 * r:g} 0a{r:g} {r:g} 0 1 0 {-2 * r:g} 0"
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        d += (f"M{cx + dx * TICK_IN:g} {cy + dy * TICK_IN:g}"
              f"L{cx + dx * TICK_OUT:g} {cy + dy * TICK_OUT:g}")
    return d


def svg(theme: str = "dark", tile: bool = True, size: int | None = None, gid: str = "ff") -> str:
    """theme: dark (gradient on #10131D) | light (deeper gradient on white) | mark (currentColor)."""
    attrs = f' width="{size}" height="{size}"' if size else ""
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"{attrs}>']
    if theme in ("dark", "light"):
        a, b = (CYAN, PURPLE) if theme == "dark" else (CYAN_DEEP, PURPLE_DEEP)
        p.append(f'<defs><linearGradient id="{gid}-f" x1="0.1" y1="0" x2="0.75" y2="1">'
                 f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'
                 f'<linearGradient id="{gid}-edge" x1="0" y1="0" x2="1" y2="1">'
                 f'<stop offset="0" stop-color="{CYAN}" stop-opacity="0.55"/>'
                 f'<stop offset="1" stop-color="{PURPLE}" stop-opacity="0.55"/></linearGradient></defs>')
        if tile:
            fill, edge = (BG, f"url(#{gid}-edge)") if theme == "dark" else (WHITE, "#D9DDF0")
            p.append(f'<rect x="0.5" y="0.5" width="63" height="63" rx="{RADIUS}" fill="{fill}" stroke="{edge}"/>')
        fcol, ccol = f"url(#{gid}-f)", (CYAN if theme == "dark" else PURPLE_DEEP)
        p.append(f'<path d="{f_path()}" fill="{fcol}"/>')
        p.append(f'<path d="{bevel_path()}" fill="#FFFFFF" opacity="0.5"/>')
        p.append(f'<path d="{cross_path()}" fill="none" stroke="{ccol}" stroke-width="{CROSS_W}" '
                 'stroke-linecap="round"/>')
    else:
        p.append(f'<path d="{f_path()}" fill="currentColor"/>')
        p.append(f'<path d="{cross_path()}" fill="none" stroke="currentColor" stroke-width="{CROSS_W}" '
                 'stroke-linecap="round" opacity="0.75"/>')
    p.append("</svg>")
    return "".join(p) + "\n"


# ------------------------------------------------------------------ raster


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _gradient(size: tuple[int, int], a: str, b: str, box: tuple[float, float, float, float]) -> Image.Image:
    """Diagonal gradient a -> b across box (x0, y0, x1, y1)."""
    w, h = size
    x0, y0, x1, y1 = box
    ca, cb = _hex(a), _hex(b)
    # project each pixel on the box diagonal; computed on a small image and scaled up (smooth anyway)
    sw, sh = max(2, w // 8), max(2, h // 8)
    small = Image.new("RGB", (sw, sh))
    px = small.load()
    dx, dy = (x1 - x0), (y1 - y0)
    den = dx * dx + dy * dy or 1.0
    for j in range(sh):
        for i in range(sw):
            X, Y = i * w / sw, j * h / sh
            t = min(1.0, max(0.0, ((X - x0) * dx + (Y - y0) * dy) / den))
            px[i, j] = tuple(round(u + (v - u) * t) for u, v in zip(ca, cb))
    return small.resize((w, h), Image.Resampling.BILINEAR).convert("RGBA")


def _stroke_mask(size: int, s: float, inset: float) -> Image.Image:
    """Crosshair (ring + ticks) as an alpha mask."""
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    cx, cy = inset + CROSS_C[0] * s, inset + CROSS_C[1] * s
    r, w = CROSS_R * s, CROSS_W * s
    d.ellipse([cx - r - w / 2, cy - r - w / 2, cx + r + w / 2, cy + r + w / 2], fill=255)
    d.ellipse([cx - r + w / 2, cy - r + w / 2, cx + r - w / 2, cy + r - w / 2], fill=0)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        x0, y0 = cx + dx * TICK_IN * s, cy + dy * TICK_IN * s
        x1, y1 = cx + dx * TICK_OUT * s, cy + dy * TICK_OUT * s
        d.line([(x0, y0), (x1, y1)], fill=255, width=max(1, round(w)))
        for x, y in ((x0, y0), (x1, y1)):  # round caps
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=255)
    return m


def render(size: int, theme: str = "dark", margin: float = 0.0, tile: bool = True, glow: bool = True) -> Image.Image:
    """The square mark. margin: transparent border as a share of the size (macOS icon grid)."""
    big = 1024
    inset = big * margin
    s = (big - 2 * inset) / 64

    def tr(pts):
        return [(inset + x * s, inset + y * s) for x, y in pts]

    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rect = [inset, inset, big - inset - 1, big - inset - 1]
    if tile:
        if theme == "light":
            d.rounded_rectangle(rect, radius=RADIUS * s, fill=WHITE, outline="#D9DDF0", width=max(1, round(s * 0.8)))
        else:
            d.rounded_rectangle(rect, radius=RADIUS * s, fill=BG)
            edge = Image.new("L", (big, big), 0)
            ImageDraw.Draw(edge).rounded_rectangle(rect, radius=RADIUS * s, outline=150, width=max(1, round(s * 0.9)))
            img.paste(_gradient((big, big), CYAN, PURPLE, (inset, inset, big - inset, big - inset)), (0, 0), edge)
    a, b = (CYAN, PURPLE) if theme != "light" else (CYAN_DEEP, PURPLE_DEEP)
    fmask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(fmask).polygon(tr(F), fill=255)
    if glow and theme == "dark":  # soft neon glow behind the F
        halo = fmask.filter(ImageFilter.GaussianBlur(s * 2.2)).point(lambda v: int(v * 0.45))
        img.paste(Image.new("RGBA", (big, big), _hex(PURPLE) + (255,)), (0, 0), halo)
    img.paste(_gradient((big, big), a, b, (inset + 14 * s, inset + 10 * s, inset + 50 * s, inset + 54 * s)), (0, 0), fmask)
    bmask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(bmask).polygon(tr(BEVEL), fill=128)
    img.paste(Image.new("RGBA", (big, big), (255, 255, 255, 255)), (0, 0), bmask)
    cmask = _stroke_mask(big, s, inset)
    ccol = CYAN if theme == "dark" else PURPLE_DEEP
    if theme == "mark":
        ccol = WHITE
    img.paste(Image.new("RGBA", (big, big), _hex(ccol) + (255,)), (0, 0), cmask)
    if tile:  # keep everything inside the rounded tile
        clip = Image.new("L", (big, big), 0)
        ImageDraw.Draw(clip).rounded_rectangle(rect, radius=RADIUS * s, fill=255)
        img.putalpha(ImageChops.multiply(img.getchannel("A"), clip))
    return img.resize((size, size), Image.Resampling.LANCZOS)


# ------------------------------------------------------------------ full logo (mark + wordmark)


def _bbox(polys):
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    return min(xs), min(ys), max(xs), max(ys)


def _lockup_layout(tile: float):
    """Positions (in px for a mark of `tile` px) of the wordmark and the tagline."""
    wx0, wy0, wx1, wy1 = _bbox(glyphs.WORD)
    ws = tile * 0.50 / (wy1 - wy0)  # cap height = half the tile
    word_x = tile * 1.22 - wx0 * ws
    word_y = tile * 0.12 - wy0 * ws
    tx0, ty0, tx1, ty1 = _bbox(glyphs.TAG)
    ts = tile * 0.105 / (ty1 - ty0)
    tag_x = tile * 1.22 + tile * 0.035 - tx0 * ts
    tag_y = tile * 0.76 - ty0 * ts
    width = max(word_x + wx1 * ws, tag_x + tx1 * ts) + tile * 0.12
    return (ws, word_x, word_y), (ts, tag_x, tag_y), width


def _word_parts():
    """Contours of "FRAG" and "FORGE" (split by where each contour sits)."""
    frag, forge = [], []
    for poly in glyphs.WORD:
        cx = sum(x for x, _ in poly) / len(poly)
        (forge if cx >= glyphs.WORD_SPLIT else frag).append(poly)
    return frag, forge


def logo_svg(theme: str = "dark") -> str:
    T = 256.0
    (ws, wx, wy), (ts, tx, ty), width = _lockup_layout(T)
    frag, forge = _word_parts()
    text_col = WHITE if theme == "dark" else BG
    tag_col = CYAN if theme == "dark" else PURPLE_DEEP
    a, b = (CYAN, PURPLE) if theme == "dark" else (CYAN_DEEP, PURPLE_DEEP)

    def d_of(polys, s, ox, oy):
        return "".join("M" + "L".join(f"{ox + x * s:.1f} {oy + y * s:.1f}" for x, y in p) + "Z" for p in polys)

    f0 = wx + glyphs.WORD_SPLIT * ws
    f1 = wx + glyphs.WORD_WIDTH * ws
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.0f} {T:.0f}" '
         f'role="img" aria-label="FragForge - {TAGLINE}">',
         f'<defs><linearGradient id="ffw" gradientUnits="userSpaceOnUse" x1="{f0:.0f}" y1="0" x2="{f1:.0f}" y2="0">'
         f'<stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>']
    if theme == "dark":
        p.append(f'<rect width="{width:.0f}" height="{T:.0f}" rx="28" fill="{BG}"/>')
    mark = svg(theme, gid=f"ffl{theme[0]}").replace('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">', "")
    mark = mark.replace("</svg>\n", "")
    p.append(f'<g transform="translate({T * 0.06:.1f} {T * 0.06:.1f}) scale({T * 0.88 / 64:.4f})">{mark}</g>')
    p.append(f'<path d="{d_of(frag, ws, wx, wy)}" fill="{text_col}" fill-rule="evenodd"/>')
    p.append(f'<path d="{d_of(forge, ws, wx, wy)}" fill="url(#ffw)" fill-rule="evenodd"/>')
    p.append(f'<path d="{d_of(glyphs.TAG, ts, tx, ty)}" fill="{tag_col}" fill-rule="evenodd"/>')
    p.append("</svg>")
    return "".join(p) + "\n"


def _poly_mask(size, polys, s, ox, oy) -> Image.Image:
    """Even-odd fill: every contour XORs into the mask (holes in A, R, G, O stay open)."""
    m = Image.new("1", size, 0)
    for poly in polys:
        layer = Image.new("1", size, 0)
        ImageDraw.Draw(layer).polygon([(ox + x * s, oy + y * s) for x, y in poly], fill=1)
        m = ImageChops.logical_xor(m, layer)
    return m.convert("L")


def render_logo(height: int, theme: str = "dark", background: bool = True) -> Image.Image:
    scale = 4  # supersample, then downscale
    T = height * scale
    (ws, wx, wy), (ts, tx, ty), width = _lockup_layout(T)
    W = int(round(width))
    img = Image.new("RGBA", (W, T), (*_hex(BG), 255) if (background and theme == "dark") else (0, 0, 0, 0))
    if background and theme == "light":
        img = Image.new("RGBA", (W, T), (255, 255, 255, 255))
    pad = round(T * 0.06)
    mark = render(T - 2 * pad, theme)
    img.alpha_composite(mark, (pad, pad))
    frag, forge = _word_parts()
    text_col = WHITE if theme == "dark" else BG
    img.paste(Image.new("RGBA", img.size, _hex(text_col) + (255,)), (0, 0), _poly_mask(img.size, frag, ws, wx, wy))
    a, b = (CYAN, PURPLE) if theme == "dark" else (CYAN_DEEP, PURPLE_DEEP)
    f0, f1 = wx + glyphs.WORD_SPLIT * ws, wx + glyphs.WORD_WIDTH * ws
    img.paste(_gradient(img.size, a, b, (f0, 0, f1, 0.0001)), (0, 0), _poly_mask(img.size, forge, ws, wx, wy))
    tag_col = CYAN if theme == "dark" else PURPLE_DEEP
    img.paste(Image.new("RGBA", img.size, _hex(tag_col) + (255,)), (0, 0), _poly_mask(img.size, glyphs.TAG, ts, tx, ty))
    return img.resize((W // scale, height), Image.Resampling.LANCZOS)


# ------------------------------------------------------------------ outputs


def google_logo(path: Path) -> None:
    """OAuth consent screen logo: 120 x 120 PNG on a solid square (no transparent corners)."""
    img = Image.new("RGB", (120, 120), _hex(BG))
    tile = render(120, "dark")
    img.paste(tile, (0, 0), tile)
    img.save(path, optimize=True)


def pwa_icons(pub: Path) -> None:
    """The phone approval page's app icons (manifest.json): normal + maskable (safe zone)."""
    render(192, "dark").save(pub / "icon-192.png")
    render(512, "dark").save(pub / "icon-512.png")
    tile = Image.new("RGBA", (512, 512), (*_hex(BG), 255))
    tile.alpha_composite(render(512, "dark", margin=0.12))
    tile.save(pub / "icon-maskable-512.png")


def main() -> None:
    out = ROOT / "assets" / "icon"
    logo = ROOT / "assets" / "logo"
    pub = ROOT / "frontend" / "public"
    out.mkdir(parents=True, exist_ok=True)
    logo.mkdir(parents=True, exist_ok=True)

    def write(path: Path, text: str) -> None:
        path.write_text(text, encoding="utf-8", newline="\n")

    write(out / "fragforge.svg", svg("dark"))
    write(out / "fragforge-light.svg", svg("light"))
    write(out / "fragforge-mark.svg", svg("mark", tile=False))
    write(pub / "favicon.svg", svg("dark"))
    write(pub / "logo-light.svg", svg("light"))
    write(pub / "logo-dark.svg", svg("dark"))
    render(512, "dark").save(out / "fragforge.png")          # tray + app icon
    render(1024, "dark").save(out / "fragforge-1024.png")    # store / social
    render(1024, "light").save(out / "fragforge-light.png")  # light backgrounds
    render(180, "dark").save(pub / "apple-touch-icon.png")
    pwa_icons(pub)
    ico_sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    # small sizes without the glow (it would only blur them)
    frames = {s: render(s, "dark", glow=s >= 48) for s in ico_sizes}
    frames[256].save(out / "fragforge.ico", sizes=[(s, s) for s in ico_sizes],
                     append_images=[frames[s] for s in ico_sizes[:-1]])
    frames[48].save(pub / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)],
                    append_images=[frames[16], frames[32]])
    render(1024, "dark", margin=0.09).save(out / "fragforge.icns")  # macOS: Pillow writes every icns size
    write(logo / "fragforge-logo.svg", logo_svg("dark"))
    write(logo / "fragforge-logo-light.svg", logo_svg("light"))
    render_logo(320, "dark").save(logo / "fragforge-logo.png")
    render_logo(320, "light").save(logo / "fragforge-logo-light.png")
    render_logo(320, "dark", background=False).save(logo / "fragforge-logo-transparent.png")
    google_logo(ROOT / "docs" / "logo-120.png")
    print(f"Icons written to {out}, {logo} and {pub}")


if __name__ == "__main__":
    main()
