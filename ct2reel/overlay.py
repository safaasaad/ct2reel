"""Step 6 – Arabic captions + counter over the rendered frames, then encode the MP4 with music."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, features

W, H = 1080, 1920
CYAN = (40, 230, 255)
HAS_RAQM = features.check("raqm")


def ffmpeg_bin():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


_CMAP = None


def set_font_cmap(font_path):
    """Remember which code points the font has (used by the no-raqm fallback)."""
    global _CMAP
    if HAS_RAQM:
        return
    from fontTools.ttLib import TTFont
    _CMAP = set(TTFont(font_path).getBestCmap())


def shape(txt):
    """Without libraqm (e.g. Pillow on Windows), reshape + reorder Arabic so Pillow draws it correctly."""
    if HAS_RAQM:
        return txt
    import unicodedata
    import arabic_reshaper
    from bidi.algorithm import get_display
    out = get_display(arabic_reshaper.reshape(txt))
    if _CMAP:  # fall back to the base letter when the font lacks a presentation form
        out = "".join(c if ord(c) in _CMAP else unicodedata.normalize("NFKC", c) for c in out)
    return out


class Painter:
    def __init__(self, font_path):
        self.font_path = font_path
        set_font_cmap(font_path)

    def font(self, size, weight="Bold"):
        kw = {"layout_engine": ImageFont.Layout.RAQM if HAS_RAQM else ImageFont.Layout.BASIC}
        f = ImageFont.truetype(self.font_path, size, **kw)
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
        return f

    @staticmethod
    def _kw():
        return {"direction": "rtl", "language": "ar"} if HAS_RAQM else {}

    def width(self, shaped, f):
        bb = ImageDraw.Draw(Image.new("RGBA", (8, 8))).textbbox((0, 0), shaped, font=f, **self._kw())
        return bb[2] - bb[0], bb[0], bb[1], bb[3]

    def fit(self, txt, size, maxw=940, weight="Black"):
        while size > 36:
            f = self.font(size, weight)
            if self.width(shape(txt), f)[0] <= maxw:
                return f
            size -= 4
        return self.font(size, weight)

    def text(self, txt, f, y, fill=(255, 255, 255), glow=CYAN, glow_r=14):
        txt = shape(txt)
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        w, x0, _, _ = self.width(txt, f)
        x = (W - w) / 2 - x0
        if glow:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(g).text((x, y), txt, font=f, fill=glow + (200,), **self._kw())
            L = Image.alpha_composite(L, g.filter(ImageFilter.GaussianBlur(glow_r)))
        d = ImageDraw.Draw(L)
        d.text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, 160), **self._kw())
        d.text((x, y), txt, font=f, fill=fill + (255,), **self._kw())
        return L

    def pill(self, txt, y):
        f = self.font(36, "Bold")
        L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(L)
        bb = d.textbbox((0, 0), shape(txt), font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.rounded_rectangle(((W - tw) / 2 - 34, y, (W + tw) / 2 + 34, y + th + 34), radius=40,
                            fill=(10, 30, 45, 210), outline=CYAN + (255,), width=3)
        d.text(((W - tw) / 2 - bb[0], y + 17 - bb[1]), shape(txt), font=f, fill=CYAN + (255,))
        return L


class Layer:
    """An RGBA overlay cropped to its visible box, so blending touches only those pixels."""

    def __init__(self, rgba):
        rgba = np.asarray(rgba)
        ys, xs = np.nonzero(rgba[..., 3])
        if len(ys) == 0:
            self.box = None
            return
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        self.box = (y0, y1, x0, x1)
        crop = rgba[y0:y1, x0:x1]
        self.alpha = crop[..., 3:4].astype(np.float32) / 255
        self.rgb = crop[..., :3].astype(np.float32)


def _over(base, layer, a=1.0):
    if layer.box is None or a <= 0:
        return
    y0, y1, x0, x1 = layer.box
    al = layer.alpha * a
    region = base[y0:y1, x0:x1]
    region[:] = (region * (1 - al) + layer.rgb * al).astype(np.uint8)


def _ease(x):
    return 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)


def compose(frames: Path, n: int, fps: int, font: Path, captions: Path, meta: dict, music: Path, out: Path):
    cfg = json.loads(Path(captions).read_text(encoding="utf-8"))
    count = len(meta["structures"])
    seen, organs = set(), []
    for s in sorted(meta["structures"], key=lambda s: -s.get("faces", 0)):
        if s.get("ar") and s["ar"] not in seen:
            seen.add(s["ar"])
            organs.append(s["ar"])
    organs_txt = " • ".join(organs[:5])

    P = Painter(str(font))
    layers = []
    for seg in cfg["segments"]:
        t = seg["title"].format(count=count, organs=organs_txt)
        s = seg["sub"].format(count=count, organs=organs_txt)
        L = P.text(t, P.fit(t, 84), 200)
        L = Image.alpha_composite(L, P.text(s, P.fit(s, 46, 980, "SemiBold"), 330, fill=(220, 235, 245), glow=None))
        layers.append((max(1, round(seg["from"] * n)), round(seg["to"] * n), Layer(L)))
    static = Image.alpha_composite(P.pill(cfg["pill"], 90),
                                   P.text(cfg["disclaimer"], P.font(28, "Regular"), 1845, fill=(170, 180, 190), glow=None))
    static = Layer(static)

    c0, c1, c2 = round(0.153 * n), round(0.393 * n), round(0.593 * n)
    big, lab = P.font(120, "Black"), P.font(46, "SemiBold")
    label_layer = Layer(P.text(cfg["counter_label"], lab, 1710, fill=(200, 230, 240), glow=None))
    num_cache = {}

    tmp = out.parent / "_comp"
    tmp.mkdir(parents=True, exist_ok=True)
    for i in range(1, n + 1):
        img = np.array(Image.open(frames / f"f_{i:04d}.png").convert("RGB"))
        for s, e, L in layers:
            if s <= i <= e:
                a = _ease((i - s) / 8) if e >= n - 1 else min(_ease((i - s) / 8), _ease((e - i) / 8))
                _over(img, L, a)
        _over(img, static)
        if c0 <= i <= c2:
            k = int(round(count * _ease((i - c0) / max(c1 - c0, 1))))
            if k not in num_cache:
                num_cache[k] = Layer(P.text(str(k), big, 1560, glow_r=18))
            a = min(_ease((i - c0) / 6), _ease((c2 - i) / 8))
            _over(img, num_cache[k], a)
            _over(img, label_layer, a)
        Image.fromarray(img).save(tmp / f"c_{i:04d}.jpg", quality=93)

    subprocess.run([ffmpeg_bin(), "-y", "-loglevel", "error", "-framerate", str(fps),
                    "-i", str(tmp / "c_%04d.jpg"), "-i", str(music),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    shutil.rmtree(tmp, ignore_errors=True)
    return out
