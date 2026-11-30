#!/usr/bin/env python3
"""Six Degrees Custom at 4K: sharper shapes on a 3840x2160 GUI.

The skin is laid out at 1920x1080 and Kodi draws it at 3840x2160, so a texture made at 1080 size is magnified 2x
(or more) and its curves go soft. Two fixes, both from the textures as they are (same shapes):

1. Fixed-size shapes (discs, rings, badges, connectors, masks, ...) - everything drawn without a border - are
   redrawn in place at 2-4x their pixels, as large as their largest use needs. Kodi scales a texture to its
   control, so the skin doesn't change. The geometric ones are drawn again exactly (supersampled): poster masks
   (rounded rectangles, radius measured from the original's corner area), discs and rings (radii measured on the
   middle row). Upscaling a 1080 curve keeps its pixel staircase, which re-sharpening brings back out (jagged
   corners), so only the drawn icons (badges, connectors, compass, star, ...) are upscaled: edges re-sharpened
   (alpha contrast); soft ones (shadows) only resampled. Always from the 1080 originals (git show ORIGINALS),
   so a re-run never works on a redrawn file.
2. Border (9-slice) textures on fixed-size controls (card rings, frames, panels): Kodi draws a border region at
   its texture pixels in skin units (bordersize doesn't change that), so it can't be sharper. Each size in use
   gets its own texture, drawn exactly at 2x from the shape in GEOM, and the control loses its border.
   Pills, chips and keys (auto / variable width) keep their border textures.
3. Rounded corners on every poster and backdrop, whatever the image: Kodi crops a diffuse mask together with an
   image drawn with aspectratio "scale", so a file a little off its slot's shape (TMDb's Anacondas poster is
   342 x 486, not 2:3) loses the mask's corners on the cropped sides. Every masked image in a 2:3 (poster) or
   16:9 (backdrop, tile) slot is drawn "stretch" instead: a few percent of squash on an odd file, never square
   corners. Square and round slots (cast photos, portraits in a square) keep "scale" - they need the crop.

4. The skin's add-on lists (every <content> from a $VAR): Kodi reloads a list without a sort order whenever
   playback starts, resumes or stops (guilib/listproviders/DirectoryProvider.cpp, OnEventPublished), so Home's
   lines reloaded - one more add-on Python - just as POV went on to the next episode, and with two running at
   once Kodi 22 RC lost the load (the line stayed "updating", and Home waits on it). sortby="playlist" keeps the
   add-on's own order (a stable sort on a count POV doesn't set) and leaves them alone; each list reloads when its
   path changes. And a list whose variable comes out empty loaded the root folder (android, bin, dev ...): each such
   variable ends in an empty folder (extras/empty) instead.

Run after the other generators (it rewrites their output's references):  python3 tools/make_sd_4k.py
Needs Pillow and numpy.
"""
import io
import math
import re
import subprocess
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SKIN = ROOT / "skin.sixdegrees.custom"
XML = SKIN / "1080i"
MEDIA = SKIN / "media"
# border textures redrawn per size (variable-width ones - pills, chips, keys, rr12 badges - are left alone)
PER_SIZE = {"sd/frame_o4.png", "sd/ring_card.png", "sd/ring_card_fill.png", "sd/ring_focus.png", "sd/ringf_6.png",
            "sd/ringf_7.png", "sd/ringf_fill.png", "sd/rr20.png"}
SOFT = ("shadow", "clear", "gradient", "scrim")
# the border textures' shapes, measured from the originals (outer corner radius, stroke; no stroke = filled):
# concentric, inner radius = outer - stroke
GEOM = {"sd/frame_o4.png": (11, 4), "sd/ring_card.png": (17, 5), "sd/ring_card_fill.png": (17, None),
        "sd/ring_focus.png": (21, 6), "sd/ringf_6.png": (19, 6), "sd/ringf_7.png": (19, 7),
        "sd/ringf_fill.png": (19, None), "sd/rr20.png": (20, None),
        # drawn only per size (no 1080 original): the station page's focused synopsis card
        "sd/card_fill.png": (16, None), "sd/card_o3.png": (16, 3),
        # Home's collection tiles (tools/make_sd_hub.py): a 12 px corner, the focus frame 4 px out and 4 px thick
        "sd/tile_fill.png": (12, None), "sd/tile_o4.png": (20, 4),
        # and their corner caps: the ground outside the 12 px corners, drawn over a cover of another shape
        "sd/tile_caps.png": (12, "caps"),
        # Continue Watching's pills (tools/make_sd_hub.py): 32 high, fully round ends
        "sd/cwpill.png": (16, None)}
SS = 8   # supersampling
ORIGINALS = "c50175f"   # the last commit with the 1080 textures
HIRES = {"sd/box_46x34_fill.png", "sd/box_46x34_o3.png",   # made at 2x already (make_sd_home.py's boxes)
         "sd/chevron_left.png", "sd/chevron_right.png",   # Passe-partout's page chevrons (240 px for 120)
         "sd/tab_line.png"}   # the grid's tab underline: a 4 px border on a 48 px button (border pixels = skin units)


def original(rel):
    """the 1080 original (as committed before the 4K redraw, so a re-run never works on a redrawn file)"""
    try:
        data = subprocess.run(["git", "show", f"{ORIGINALS}:skin.sixdegrees.custom/media/{rel}"], cwd=ROOT,
                              capture_output=True, check=True).stdout
        return Image.open(io.BytesIO(data)).convert("RGBA")
    except subprocess.CalledProcessError:
        return Image.open(MEDIA / rel).convert("RGBA")


def upscale(im, k, soft=False):
    """k x the pixels: colour resampled premultiplied (no dark fringes), alpha re-sharpened at the edges"""
    import numpy as np
    w, h = im.size
    src = np.asarray(im, dtype=np.float32) / 255.0
    a = src[..., 3:4]
    prem = Image.fromarray((src[..., :3] * a * 255).round().astype(np.uint8)).resize((w * k, h * k), Image.LANCZOS)
    alin = im.split()[3].resize((w * k, h * k), Image.LANCZOS)
    P = np.asarray(prem, dtype=np.float32)
    A = np.asarray(alin, dtype=np.float32)[..., None]
    rgb = np.where(A > 0.5, np.clip(P * 255.0 / np.maximum(A, 1e-3), 0, 255), 0)
    if soft:
        alpha = A[..., 0]
    else:
        a0 = np.asarray(im.split()[3].resize((w * k, h * k), Image.BICUBIC), dtype=np.float32)
        alpha = np.clip((a0 - 128.0) * max(k * 0.85, 1.0) + 128.0, 0, 255)
    out = np.dstack([rgb, alpha]).round().astype(np.uint8)
    return Image.fromarray(out)


def rrect(w, h, r, stroke=None, k=2):
    """a rounded rectangle (or its outline, concentric) w x h skin units at k pixels per unit"""
    from PIL import ImageDraw
    W, H, R = w * k * SS, h * k * SS, r * k * SS
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], R, fill=255)
    if stroke == "caps":                      # the inverse: only what lies outside the rounded corners
        from PIL import ImageChops
        im = ImageChops.invert(im)
    elif stroke:
        t = stroke * k * SS
        d.rounded_rectangle([t, t, W - 1 - t, H - 1 - t], max(R - t, 0), fill=0)
    a = im.resize((w * k, h * k), Image.BOX)
    return Image.merge("RGBA", (Image.new("L", a.size, 255),) * 3 + (a,))


def circle(size, outer, inner, cx, cy, k):
    """a disc (inner 0) or ring: radii and centre in the original's pixels, drawn at k x"""
    from PIL import ImageDraw
    W, H = size[0] * k * SS, size[1] * k * SS
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    f = k * SS
    d.ellipse([(cx - outer) * f, (cy - outer) * f, (cx + outer) * f - 1, (cy + outer) * f - 1], fill=255)
    if inner > 0:
        d.ellipse([(cx - inner) * f, (cy - inner) * f, (cx + inner) * f - 1, (cy + inner) * f - 1], fill=0)
    a = im.resize((size[0] * k, size[1] * k), Image.BOX)
    return Image.merge("RGBA", (Image.new("L", a.size, 255),) * 3 + (a,))


def crossings(row):
    """sub-pixel positions where a row's alpha crosses half (pixel centres at x + 0.5)"""
    out = []
    for x in range(len(row) - 1):
        a, b = row[x], row[x + 1]
        if (a - 0.5) * (b - 0.5) < 0:
            out.append(x + 0.5 + (0.5 - a) / (b - a))
    return out


def redraw(rel, im, k):
    """the geometric textures drawn again exactly; None for anything else"""
    import numpy as np
    name = rel.split("/")[-1]
    A = np.asarray(im)[..., 3].astype(float) / 255
    h, w = A.shape
    if re.match(r"mask_\d+x\d+\.png$", name):
        q = min(w, h) // 3
        r = math.sqrt((1 - A[:q, :q]).sum() / (1 - math.pi / 4))
        return rrect(w, h, round(r), None, k)
    if re.match(r"(disc|ring)_\d+(_\d+)?\.png$", name):
        xs = crossings(A[h // 2]); ys = crossings(A[:, w // 2])
        cx, cy = (xs[0] + xs[-1]) / 2, (ys[0] + ys[-1]) / 2
        outer = (xs[-1] - xs[0]) / 2
        inner = (xs[-2] - xs[1]) / 2 if len(xs) >= 4 else 0
        return circle((w, h), outer, inner, cx, cy, k)
    return None


def nine_slice(im, w, h, border):
    """Kodi's border drawing at 1x: corners as they are, edges stretched, centre stretched"""
    l, t, r, b = border
    W, H = im.size
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    xs = [(0, l, 0, l), (l, W - r, l, w - r), (W - r, W, w - r, w)]
    ys = [(0, t, 0, t), (t, H - b, t, h - b), (H - b, H, h - b, h)]
    for sx0, sx1, dx0, dx1 in xs:
        for sy0, sy1, dy0, dy1 in ys:
            if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
                continue
            out.paste(im.crop((sx0, sy0, sx1, sy1)).resize((dx1 - dx0, dy1 - dy0), Image.BICUBIC), (dx0, dy0))
    return out


def parse_border(s):
    v = [int(x) for x in s.split(",")]
    return (v[0],) * 4 if len(v) == 1 else tuple(v)


CONTROL = re.compile(r'<control type="(?:image|button|radiobutton|togglebutton|progress)"(?:(?!</control>).)*?</control>', re.S)
TEX = re.compile(r'<(texture\w*)([^>]*)>([^<$]*\.png)</\1>')


def num(c, tag):
    m = re.search(rf'<{tag}>(\d+)</{tag}>', c)
    return int(m.group(1)) if m else None


IMAGE = re.compile(r'<control type="image"(?:(?!</control>).)*?</control>', re.S)
SHAPES = (1.5, 0.5625)      # slot height / width: posters 2:3, backdrops and tiles 16:9


def stretch_masked(texts):
    """3. masked images in poster / backdrop slots: "stretch", not "scale" (see the docstring)"""
    changed = 0
    for f, s in texts.items():
        def fix(cm):
            nonlocal changed
            c = cm.group(0)
            w, h = num(c, "width"), num(c, "height")
            if not (w and h) or not re.search(r'<texture[^>]*\sdiffuse="', c):
                return c
            if not any(abs(h / w - r) / r < 0.03 for r in SHAPES):
                return c
            new = re.sub(r"(<aspectratio[^>]*>)scale(</aspectratio>)", r"\1stretch\2", c)
            changed += new != c
            return new
        new = IMAGE.sub(fix, s)
        if new != s:
            texts[f] = new
            f.write_text(new)
    print(f"masked posters / backdrops drawn stretch: {changed}")


EMPTY = "special://skin/extras/empty/"


def lists_box_wide(texts):
    """4. the add-on lists: no reload on play / stop, and an empty folder for an empty source (see the docstring)"""
    names, sorted_n = set(), 0
    for f, s in texts.items():
        def sort(m):
            nonlocal sorted_n
            attrs, val = m.group(1), m.group(2)
            if "$VAR[" not in val:
                return m.group(0)
            names.update(re.findall(r"\$VAR\[(\w+)\]", val))
            if "sortby=" in attrs:
                return m.group(0)
            sorted_n += 1
            return f'<content{attrs} sortby="playlist">{val}</content>'
        new = re.sub(r"<content([^>]*)>([^<]+)</content>", sort, s)
        if new != s:
            texts[f] = new
            f.write_text(new)
    fallback_n = 0
    for f, s in texts.items():
        def fallback(m):
            nonlocal fallback_n
            name, body = m.group(1), m.group(2)
            if name not in names:
                return m.group(0)
            body2 = re.sub(r"<value>\s*</value>", f"<value>{EMPTY}</value>", body)
            if not re.search(r"<value>(?!\s*</value>)", body2):
                body2 = body2.rstrip() + f"\n\t\t<value>{EMPTY}</value>\n\t"
                if "\n" not in body:
                    body2 = body2.replace("\n\t\t", "").replace("\n\t", "")
            if body2 != body:
                fallback_n += 1
            return f'<variable name="{name}">{body2}</variable>'
        new = re.sub(r'<variable name="(\w+)">(.*?)</variable>', fallback, s, flags=re.S)
        if new != s:
            texts[f] = new
            f.write_text(new)
    print(f"add-on lists: {sorted_n} sorted by playlist order, {fallback_n} sources given an empty-folder fallback")


def main():
    files = sorted(XML.glob("*.xml"))
    texts = {f: f.read_text() for f in files}
    stretch_masked(texts)
    lists_box_wide(texts)
    # 1. every fixed-size use (texture or diffuse) of each texture, and whether it is ever drawn with a border
    draws, bordered = {}, set()
    for s in texts.values():
        for c in CONTROL.findall(s):
            w, h = num(c, "width"), num(c, "height")
            for m in TEX.finditer(c):
                attrs, rel = m.group(2), m.group(3).strip()
                names = [rel] + re.findall(r'\sdiffuse="([^"$]*\.png)"', attrs)
                for n in names:
                    if not n.startswith("sd/"):
                        continue
                    if n == rel and 'border="' in attrs:
                        bordered.add(n)
                    if w and h:
                        draws.setdefault(n, []).append((w, h))
    done = 0
    for rel, sizes in sorted(draws.items()):
        if rel in bordered or rel.endswith("_2x.png") or rel in HIRES or not (MEDIA / rel).exists():
            continue
        im = original(rel)
        W, H = im.size
        if im.getextrema()[3][1] == 0:
            continue   # fully transparent: only its size matters (a slider bar sets the nib's scale) - keep it
        need = max(max(w / W, h / H) for w, h in sizes)        # skin units per texture pixel, at most
        k = max(2, min(4, math.ceil(2 * need - 1e-6)))           # 2 screen pixels per skin unit
        out = redraw(rel, im, k) or upscale(im, k, soft=any(x in rel for x in SOFT))
        out.save(MEDIA / rel)
        done += 1
    print(f"redrawn in place: {done} textures")
    # 2. border textures on fixed-size controls -> one texture per size
    made = set()
    for f, s in texts.items():
        def fix(cm):
            c = cm.group(0)
            w, h = num(c, "width"), num(c, "height")
            if not (w and h):
                return c

            def tex(m):
                tag, attrs, rel = m.group(1), m.group(2), m.group(3).strip()
                b = re.search(r'\sborder="([^"]*)"', attrs)
                if rel not in PER_SIZE or not b:
                    return m.group(0)
                out = rel.replace(".png", f"_{w}x{h}_2x.png")
                made.add(out)
                return f'<{tag}{attrs.replace(b.group(0), "")}>{out}</{tag}>'
            return TEX.sub(tex, c)
        new = CONTROL.sub(fix, s)
        if new != s:
            f.write_text(new)
            print("pointed", f.name, "at per-size textures")
    # every per-size texture the skin uses (this run's and earlier runs'), drawn exactly
    for s in (f.read_text() for f in files):
        for m in re.finditer(r'(sd/[a-z_0-9]+)_(\d+)x(\d+)_2x\.png', s):
            if m.group(1) + ".png" in GEOM:
                made.add(m.group(0))
    for out in sorted(made):
        m = re.match(r'(sd/[a-z_0-9]+)_(\d+)x(\d+)_2x\.png', out)
        r, stroke = GEOM[m.group(1) + ".png"]
        rrect(int(m.group(2)), int(m.group(3)), r, stroke, 2).save(MEDIA / out)
    print(f"per-size textures: {len(made)}")


if __name__ == "__main__":
    main()
