#!/usr/bin/env python3
"""
make_video.py — storyboard JSON -> vertical (9:16) narrated slide video.

Usage:
    python make_video.py storyboard.json -o out_dir [--preview] [--no-tts]

What it produces in out_dir:
    video.mp4        1080x1920, 30fps, H.264 + AAC (YouTube Shorts / Reels ready)
    captions.srt     subtitle file matching the burned-in captions
    thumbnail.png    first scene frame (use as cover)
    frames/          one still per scene (quick visual check without playing video)
    report.json      engine used for TTS, scene durations, warnings

Dependencies: ffmpeg/ffprobe on PATH, Pillow. Optional: edge-tts (best Korean voice),
gTTS (fallback, needs internet). With neither, the video is made silent with captions.
"""
import argparse
import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
MARGIN_X = 90
SAFE_W = W - MARGIN_X * 2          # 900 px usable width
CAPTION_W = 860                    # keep clear of the Shorts/Reels right-side buttons
CAPTION_Y = 1330                   # vertical centre of the caption block
LEAD = 0.25                        # silence before narration starts in each scene
TAIL = 0.45                        # silence after narration ends in each scene

SKILL_DIR = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------- themes
THEMES = {
    "dark":   dict(bg=("#12141A", "#1F2433"), text="#FFFFFF", sub="#C9CED8", accent="#FFD54A",
                   card="#262B3A", muted="#8A90A0", accent_text="#12141A"),
    "light":  dict(bg=("#F8F7F4", "#ECEAE4"), text="#1A1A1A", sub="#4A4A4A", accent="#FF5A36",
                   card="#FFFFFF", muted="#6E6E6E", accent_text="#FFFFFF", accent_ink="#D63A16"),
    "kb":     dict(bg=("#FAF8F3", "#F3EFE4"), text="#3D3A35", sub="#5E5A53", accent="#F2A900",
                   card="#FFFFFF", muted="#8C877D", accent_text="#3D3A35", band="#3D3A35",
                   up="#D7263D", down="#1F5FCC", finance=True, accent_ink="#9A6A00", marker=True),
    "navy":   dict(bg=("#0B1F3A", "#14305A"), text="#FFFFFF", sub="#C5D3E8", accent="#4FC3F7",
                   card="#1B3A66", muted="#8FA6C6", accent_text="#0B1F3A"),
    "pastel": dict(bg=("#FFF1F5", "#F1E8FF"), text="#4A2C5A", sub="#6E5480", accent="#FF6FA5",
                   card="#FFFFFF", muted="#7D6890", accent_text="#3A1D48", accent_ink="#C81E63"),
    "mint":   dict(bg=("#EFFAF6", "#DDF3EC"), text="#163B33", sub="#3E5F57", accent="#14A37F",
                   card="#FFFFFF", muted="#5E7A72", accent_text="#FFFFFF", accent_ink="#0B7A5E"),
}

# --------------------------------------------------------------------------- fonts
FONT_URLS = {  # Google Fonts css2 endpoint, resolved to a full .ttf at run time
    400: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400",
    700: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@700",
    900: "https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@900",
}
SYSTEM_FALLBACKS = [
    "Noto Sans CJK KR", "Noto Sans KR", "NanumGothic", "Apple SD Gothic Neo",
    "Malgun Gothic", "WenQuanYi Zen Hei",
]
_font_cache = {}
_font_paths = {}
WARNINGS = []


def _download_font(weight, dest):
    req = urllib.request.Request(FONT_URLS[weight], headers={"User-Agent": "Mozilla/5.0 (X11; Linux) Chrome/120"})
    css = urllib.request.urlopen(req, timeout=30).read().decode()
    m = re.search(r"url\((https://[^)]+\.ttf)\)", css)
    if not m:
        raise RuntimeError("no ttf url in css")
    data = urllib.request.urlopen(m.group(1), timeout=60).read()
    if len(data) < 1_000_000:
        raise RuntimeError("font download looks truncated")
    dest.write_bytes(data)


def _system_font():
    if not shutil.which("fc-match"):
        return None
    for fam in SYSTEM_FALLBACKS:
        try:
            out = subprocess.run(["fc-match", "-f", "%{file}|%{family}", f"{fam}:lang=ko"],
                                 capture_output=True, text=True, timeout=10).stdout
            path, family = out.split("|", 1)
            if fam.split()[0].lower() in family.lower() and os.path.exists(path):
                return path
        except Exception:
            continue
    return None


def font_path(weight):
    if weight in _font_paths:
        return _font_paths[weight]
    name = f"NotoSansKR-{weight}.ttf"
    candidates = [SKILL_DIR / "assets" / "fonts" / name,
                  Path.home() / ".cache" / "shorts-video-maker" / "fonts" / name]
    for c in candidates:
        if c.exists() and c.stat().st_size > 1_000_000:
            _font_paths[weight] = str(c)
            return str(c)
    dest = candidates[1]
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        _download_font(weight, dest)
        _font_paths[weight] = str(dest)
        return str(dest)
    except Exception as e:  # offline or blocked
        sysf = _system_font()
        if not sysf:
            raise SystemExit(f"Korean font unavailable (download failed: {e}); install Noto Sans KR "
                             f"or put NotoSansKR-{weight}.ttf in {candidates[0].parent}")
        WARNINGS.append(f"Noto Sans KR {weight} not downloadable ({e}); using system font {sysf}")
        _font_paths[weight] = sysf
        return sysf


def font(size, weight=700):
    key = (size, weight)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(font_path(weight), size)
    return _font_cache[key]


# --------------------------------------------------------------------------- text helpers
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF️‍]+")


def strip_emoji(s):
    return _EMOJI_RE.sub("", s or "").strip()


def parse_rich(text):
    """'**강조**' -> [(text, highlighted)]"""
    text = strip_emoji(text)
    parts = re.split(r"(\*\*.+?\*\*)", text)
    out = []
    for p in parts:
        if not p:
            continue
        if p.startswith("**") and p.endswith("**"):
            out.append((p[2:-2], True))
        else:
            out.append((p, False))
    return out


def plain(text):
    text = re.sub(r"</?(en|ko|ja|zh)>", "", text or "")
    return strip_emoji(re.sub(r"\*\*(.+?)\*\*", r"\1", text))


def hex_rgb(h, a=255):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def wrap_rich(segments, fnt, max_w):
    """Greedy wrap of rich segments. Breaks only at spaces, so '**휴식공간**에서' stays one word;
    a word wider than the line is broken by characters."""
    words, cur = [], []          # word = list of (text, hl) pieces with no space between them
    for txt, hl in segments:
        for piece in re.split(r"(\s+)", txt):
            if piece == "":
                continue
            if piece.isspace():
                if cur:
                    words.append(cur); cur = []
                if "\n" in piece:
                    words.extend([[("\n", hl)]] * piece.count("\n"))
            else:
                cur.append((piece, hl))
    if cur:
        words.append(cur)

    lines, line, line_w = [], [], 0.0
    space_w = fnt.getlength(" ")
    for wd in words:
        if wd[0][0] == "\n":
            lines.append(line); line, line_w = [], 0.0
            continue
        w = sum(fnt.getlength(t) for t, _ in wd)
        gap = space_w if line else 0.0
        if line_w + gap + w <= max_w:
            if line:
                line.append((" ", wd[0][1]))
            line.extend(wd); line_w += gap + w
            continue
        if line:
            lines.append(line); line, line_w = [], 0.0
        if w <= max_w:
            line, line_w = list(wd), w
            continue
        for t, hl in wd:  # very long word: hard break by characters
            for ch in t:
                cw = fnt.getlength(ch)
                if line_w + cw > max_w and line:
                    lines.append(line); line, line_w = [], 0.0
                line.append((ch, hl)); line_w += cw
    if line:
        lines.append(line)
    return [l for l in lines if l]


def line_width(line, fnt):
    return sum(fnt.getlength(t) for t, _ in line)


def draw_rich(draw, segments, xy, fnt, max_w, color, hl_color, align="left", line_gap=1.28,
              stroke=0, stroke_color=None, max_lines=None, hl_style="color", hl_fill=None):
    """Draw wrapped rich text. Returns bottom y. hl_style: 'color' or 'marker' (underline block)."""
    x0, y = xy
    lines = wrap_rich(segments, fnt, max_w)
    if max_lines and len(lines) > max_lines:
        lines = lines[:max_lines]
        WARNINGS.append("text cut to fit: '" + "".join(t for t, _ in lines[-1])[:20] + "…'")
    asc, desc = fnt.getmetrics()
    lh = int((asc + desc) * line_gap)
    for line in lines:
        lw = line_width(line, fnt)
        x = x0 + (max_w - lw) / 2 if align == "center" else x0
        for txt, hl in line:
            tw = fnt.getlength(txt)
            if hl and hl_style == "marker" and txt.strip():
                top = y + asc * 0.55
                draw.rectangle([x - 2, top, x + tw + 2, y + asc + desc * 0.4], fill=hl_fill or hl_color)
            fill = hl_color if (hl and hl_style == "color") else color
            draw.text((x, y), txt, font=fnt, fill=fill, stroke_width=stroke,
                      stroke_fill=stroke_color)
            x += tw
        y += lh
    return y


def text_height(segments, fnt, max_w, line_gap=1.28, max_lines=None):
    n = len(wrap_rich(segments, fnt, max_w))
    if max_lines:
        n = min(n, max_lines)
    asc, desc = fnt.getmetrics()
    return n * int((asc + desc) * line_gap)


# --------------------------------------------------------------------------- caption chunking
def chunk_narration(text, max_chars=26):
    """Split narration into caption chunks of at most ~max_chars visible characters, preferring
    sentence ends, then commas, then spaces. Keeps **highlight** markers intact."""
    text = strip_emoji(text).strip()
    if not text:
        return []
    sentences = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if s.strip()]
    chunks = []
    for s in sentences:
        if vis_len(s) <= max_chars:
            chunks.append(s); continue
        parts = re.split(r"(?<=,)\s+", s)
        for p in parts:
            if vis_len(p) <= max_chars:
                chunks.append(p); continue
            words, buf = p.split(" "), ""
            for w in words:
                cand = (buf + " " + w).strip()
                if vis_len(cand) > max_chars and buf:
                    chunks.append(buf); buf = w
                else:
                    buf = cand
            if buf:
                chunks.append(buf)
    # merge tiny trailing chunks
    merged = []
    for c in chunks:
        if merged and vis_len(c) <= 4 and vis_len(merged[-1]) + vis_len(c) <= max_chars + 6:
            merged[-1] = merged[-1] + " " + c
        else:
            merged.append(c)
    return [balance_markers(c) for c in merged]


def balance_markers(c):
    if c.count("**") % 2 == 1:
        c = c.replace("**", "")
    return c


def vis_len(s):
    return len(re.sub(r"\s|\*\*", "", s))


LANG_TAG = re.compile(r"<(en|ko|ja|zh)>(.*?)</\1>", re.S)


def tts_clean(s):
    """Text for the voice: drop **markers** and emoji, keep <en>..</en> language tags."""
    s = strip_emoji(re.sub(r"\*\*(.+?)\*\*", r"\1", s or ""))
    s = s.replace("~", " ").replace("·", ", ")
    return re.sub(r"\s+", " ", s).strip()


def split_lang(text, default="ko"):
    """'사과는 <en>apple</en>!' -> [('ko','사과는'), ('en','apple'), ('ko','!')]"""
    out, pos = [], 0
    for m in LANG_TAG.finditer(text):
        if text[pos:m.start()].strip():
            out.append((default, text[pos:m.start()].strip()))
        out.append((m.group(1), m.group(2).strip()))
        pos = m.end()
    if text[pos:].strip():
        out.append((default, text[pos:].strip()))
    # punctuation-only pieces are not worth a TTS call; glue them to the previous piece
    merged = []
    for lang, t in out:
        if merged and not re.search(r"[0-9A-Za-z\u3131-\uD79D\u3040-\u30FF\u4E00-\u9FFF]", t):
            merged[-1] = (merged[-1][0], merged[-1][1] + t)
        else:
            merged.append((lang, t))
    return merged


# --------------------------------------------------------------------------- TTS
def ffprobe_duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                          "default=nw=1:nk=1", str(path)], capture_output=True, text=True).stdout
    try:
        return float(out.strip())
    except ValueError:
        return 0.0


def _edge_network_setup():
    """edge-tts verifies TLS against certifi's bundle and ignores HTTPS_PROXY. Behind a corporate or
    sandbox proxy that re-signs TLS, point it at the system CA bundle the environment advertises and
    hand it the proxy explicitly. Verification stays on."""
    ca = os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
    if ca and os.path.exists(ca):
        try:
            import certifi
            certifi.where = lambda: ca
        except ImportError:
            pass
    return os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or None


def tts_edge(text, out, voice, rate, pitch):
    """Returns word timings [(start, end, text)] in seconds."""
    proxy = _edge_network_setup()
    import edge_tts  # noqa
    words = []

    async def run():
        kw = dict(voice=voice, rate=rate, pitch=pitch)
        try:
            comm = edge_tts.Communicate(text, proxy=proxy, boundary="WordBoundary", **kw)
        except TypeError:  # older edge-tts without these arguments
            comm = edge_tts.Communicate(text, **kw)
        with open(out, "wb") as f:
            async for ch in comm.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    st = ch["offset"] / 1e7
                    words.append((st, st + ch["duration"] / 1e7, ch["text"]))
    asyncio.run(asyncio.wait_for(run(), timeout=90))
    if not out.exists() or out.stat().st_size < 1000:
        raise RuntimeError("edge-tts produced no audio")
    return words


def tts_gtts(text, out, lang, speed):
    from gtts import gTTS  # noqa
    raw = out.with_suffix(".raw.mp3")
    gTTS(text=text, lang=lang).save(str(raw))
    filt = f"atempo={speed}" if abs(speed - 1.0) > 0.01 else "anull"
    run_ff(["-i", str(raw), "-af", filt, "-ar", "44100", "-ac", "1", str(out)])
    raw.unlink(missing_ok=True)
    return []


DEFAULT_VOICES = {"ko": "ko-KR-SunHiNeural", "en": "en-US-AnaNeural", "ja": "ja-JP-NanamiNeural",
                  "zh": "zh-CN-XiaoxiaoNeural"}


class TTS:
    def __init__(self, cfg, disabled=False):
        self.engine_pref = "none" if disabled else (cfg.get("engine") or "auto")
        self.lang = cfg.get("lang") or "ko"
        self.voices = dict(DEFAULT_VOICES)
        self.voices[self.lang] = cfg.get("name") or DEFAULT_VOICES.get(self.lang, DEFAULT_VOICES["ko"])
        self.voices.update(cfg.get("voices") or {})   # e.g. {"en": "en-US-GuyNeural"}
        self.rate = cfg.get("rate") or "+8%"
        self.pitch = cfg.get("pitch") or "+0Hz"
        self.gtts_speed = float(cfg.get("gtts_speed") or 1.25)
        self.used = None
        self.dead = set()

    def _one(self, lang, text, out):
        order = {"auto": ["edge", "gtts"], "edge": ["edge", "gtts"], "gtts": ["gtts"], "none": []}
        for eng in order.get(self.engine_pref, ["edge", "gtts"]):
            if eng in self.dead:
                continue
            try:
                if eng == "edge":
                    words = tts_edge(text, out, self.voices.get(lang, self.voices[self.lang]),
                                     self.rate, self.pitch)
                else:
                    words = tts_gtts(text, out, lang, self.gtts_speed)
                if self.used and self.used != eng:
                    WARNINGS.append(f"TTS engine switched mid-video: {self.used} -> {eng}")
                self.used = self.used or eng
                return ffprobe_duration(out), words
            except Exception as e:
                self.dead.add(eng)
                WARNINGS.append(f"TTS engine '{eng}' failed: {type(e).__name__}: {str(e)[:160]}")
        return None, []

    def synth(self, text, out):
        """Synthesize text (may contain <en>..</en> parts, each spoken by that language's voice).
        Returns (duration, word_timings) or (None, [])."""
        parts = split_lang(text, self.lang)
        if len(parts) <= 1:
            return self._one(parts[0][0] if parts else self.lang, parts[0][1] if parts else text, out)
        files, words, t = [], [], 0.0
        gap = 0.12
        for k, (lang, seg) in enumerate(parts):
            f = out.with_name(f"{out.stem}_p{k:02d}.mp3")
            d, w = self._one(lang, seg, f)
            if d is None:
                return None, []
            files.append(f)
            words += [(s + t, e + t, x) for s, e, x in w]
            t += d + gap
        lst = out.with_suffix(".txt")
        sil = out.with_name("gap.wav")
        run_ff(["-f", "lavfi", "-t", f"{gap}", "-i", "anullsrc=r=24000:cl=mono", str(sil)])
        lst.write_text("".join(f"file '{f}'\nfile '{sil}'\n" for f in files))
        run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-ar", "24000", "-ac", "1", str(out)])
        return ffprobe_duration(out), words


def _key(s):
    return re.sub(r"[^0-9A-Za-z\u3131-\uD79D\u3040-\u30FF\u4E00-\u9FFF]", "", plain(s))


def align_chunks(chunks, words):
    """Caption start times from TTS word timings. Returns None when the spoken words don't match the
    caption text closely enough (e.g. tts_text spells numbers differently) -> proportional fallback."""
    if not words or not chunks:
        return None
    clen = [len(_key(c)) for c in chunks]
    wlen = [len(_key(w[2])) for w in words]
    if sum(clen) == 0 or abs(sum(wlen) - sum(clen)) > 0.12 * sum(clen):
        return None
    starts, wi, consumed, target = [], 0, 0, 0
    for n in clen:
        if wi >= len(words):
            return None
        starts.append(words[wi][0])
        target += n
        while wi < len(words) and consumed + wlen[wi] <= target + 1:
            consumed += wlen[wi]
            wi += 1
    return starts


# --------------------------------------------------------------------------- rendering
def gradient(c1, c2):
    a, b = hex_rgb(c1), hex_rgb(c2)
    col = Image.new("RGB", (1, H))
    for y in range(H):
        t = y / (H - 1)
        col.putpixel((0, y), tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)))
    return col.resize((W, H))


def cover(img, w, h):
    img = img.convert("RGB")
    s = max(w / img.width, h / img.height)
    img = img.resize((max(w, int(img.width * s + 0.5)), max(h, int(img.height * s + 0.5))), Image.LANCZOS)
    l, t = (img.width - w) // 2, (img.height - h) // 2
    return img.crop((l, t, l + w, t + h))


def contain(img, w, h):
    img = img.convert("RGBA")
    s = min(w / img.width, h / img.height)
    return img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)


def rounded_paste(base, img, xy, radius=36, shadow=True):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width, img.height], radius, fill=255)
    if shadow:
        sh = Image.new("RGBA", (img.width + 80, img.height + 80), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([40, 52, 40 + img.width, 52 + img.height], radius,
                                             fill=(0, 0, 0, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(18))
        base.alpha_composite(sh, (xy[0] - 40, xy[1] - 40))
    base.paste(img, xy, mask)


def resolve(path, base_dir):
    if not path:
        return None
    p = Path(path).expanduser()
    if not p.is_absolute():
        p = (base_dir / p)
    if not p.exists():
        WARNINGS.append(f"image not found: {path}")
        return None
    return p


def render_background(scene, theme, base_dir):
    """Returns (RGB image, has_photo). Photo backgrounds get a Ken Burns zoom in ffmpeg."""
    bg_path = scene.get("bg") or (scene.get("image") if scene.get("image_mode", "card") == "full" else None)
    p = resolve(bg_path, base_dir)
    if p:
        img = cover(Image.open(p), W, H)
        # Keep photos bright: shade the top (headline zone) and bottom, leave the middle light.
        # "dim" (0..1, default 0.25) adds an even darkening on top, e.g. 0.5 for text-heavy scenes.
        dim = float(scene.get("dim", 0.25))
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(shade)
        for y in range(H):
            top = max(0.0, 1 - y / 760) ** 1.6 * 170          # headline area
            bot = max(0.0, (y - 1150) / 770) ** 1.4 * 150     # caption / platform UI area
            a = int(min(225, 255 * dim + top + bot))
            d.line([(0, y), (W, y)], fill=(0, 0, 0, a))
        img = Image.alpha_composite(img.convert("RGBA"), shade).convert("RGB")
        return img, True
    return gradient(*theme["bg"]), False


def render_foreground(scene, theme, meta, base_dir, idx, total):
    """Static overlay (RGBA): header, headline, body, footer."""
    on_photo = bool(scene.get("bg") or scene.get("image_mode") == "full")
    T = dict(theme)
    if on_photo:  # text on a darkened photo is always light
        T.update(text="#FFFFFF", sub="#E6E6E6", muted="#D0D0D0")
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    stype = scene.get("type", "bullets")

    # header: brand tag + scene counter
    top = 170
    if "band" in T and not on_photo:
        d.rectangle([0, 0, W, 14], fill=T["accent"])
    brand = strip_emoji(meta.get("brand") or "")
    if brand:
        bf = font(32, 700)
        bw = bf.getlength(brand)
        d.rounded_rectangle([MARGIN_X, top, MARGIN_X + bw + 44, top + 58], 29, fill=T["accent"])
        d.text((MARGIN_X + 22, top + 7), brand, font=bf, fill=T["accent_text"])
    if stype not in ("title", "outro") and total > 2:
        cf = font(30, 700)
        ctext = f"{idx:02d}"
        d.text((W - MARGIN_X - cf.getlength(ctext), top + 9), ctext, font=cf, fill=T["muted"])

    hl_color = T["accent"]
    y = 330

    if stype == "title":
        hf = font(104, 900)
        segs = parse_rich(scene.get("headline", ""))
        h = text_height(segs, hf, SAFE_W, 1.22, 4)
        y = 560 - h // 2 if h < 500 else 330
        if scene.get("kicker"):
            kf = font(42, 700)
            d.text((MARGIN_X, y - 80), strip_emoji(scene["kicker"]), font=kf, fill=T["accent"])
        y = draw_rich(d, segs, (MARGIN_X, y), hf, SAFE_W, T["text"], hl_color, line_gap=1.22, max_lines=4)
        d.rectangle([MARGIN_X, y + 20, MARGIN_X + 120, y + 32], fill=T["accent"])
        if scene.get("sub"):
            draw_rich(d, parse_rich(scene["sub"]), (MARGIN_X, y + 70), font(46, 400), SAFE_W, T["sub"],
                      hl_color, max_lines=3)
    elif stype == "outro":
        hf = font(88, 900)
        segs = parse_rich(scene.get("headline", ""))
        h = text_height(segs, hf, SAFE_W, 1.22, 4)
        y = 620 - h // 2
        y = draw_rich(d, segs, (MARGIN_X, y), hf, SAFE_W, T["text"], hl_color, align="center",
                      line_gap=1.22, max_lines=4)
        if scene.get("sub"):
            y = draw_rich(d, parse_rich(scene["sub"]), (MARGIN_X, y + 40), font(44, 400), SAFE_W,
                          T["sub"], hl_color, align="center", max_lines=3)
        if scene.get("cta"):
            cf = font(46, 700)
            ct = strip_emoji(scene["cta"])
            cw = cf.getlength(ct)
            x = (W - cw) / 2
            d.rounded_rectangle([x - 50, y + 70, x + cw + 50, y + 170], 50, fill=T["accent"])
            d.text((x, y + 88), ct, font=cf, fill=T["accent_text"])
    else:
        # headline for content scenes
        if scene.get("headline"):
            y = draw_rich(d, parse_rich(scene["headline"]), (MARGIN_X, y), font(76, 900), SAFE_W,
                          T["text"], hl_color, line_gap=1.2, max_lines=3)
            y += 30
        body_top, body_bottom = max(y, 560), CAPTION_Y - 170
        if stype == "bullets":
            items = scene.get("bullets") or []
            bf = font(50, 700)
            heights = [text_height(parse_rich(b), bf, SAFE_W - 150, 1.25, 3) for b in items]
            gap = 34
            total_h = sum(h + 64 for h in heights) + gap * (len(items) - 1)
            yy = body_top + max(0, (body_bottom - body_top - total_h) // 2)
            for i, (b, bh) in enumerate(zip(items, heights)):
                card_h = bh + 64
                d.rounded_rectangle([MARGIN_X, yy, W - MARGIN_X, yy + card_h], 28,
                                    fill=hex_rgb(T["card"], 235 if not on_photo else 60))
                cx, cy = MARGIN_X + 62, yy + card_h // 2
                d.ellipse([cx - 32, cy - 32, cx + 32, cy + 32], fill=T["accent"])
                nf = font(36, 900)
                n = str(i + 1)
                d.text((cx - nf.getlength(n) / 2, cy - 27), n, font=nf, fill=T["accent_text"])
                draw_rich(d, parse_rich(b), (MARGIN_X + 124, yy + 30), bf, SAFE_W - 150, T["text"],
                          hl_color, line_gap=1.25, max_lines=3)
                yy += card_h + gap
        elif stype == "stat":
            vf = font(200 if vis_len(scene.get("value", "")) <= 6 else 140, 900)
            val = strip_emoji(scene.get("value", ""))
            lf = font(48, 700)
            lab = parse_rich(scene.get("label", ""))
            lh = text_height(lab, lf, SAFE_W, 1.25, 3)
            asc, desc = vf.getmetrics()
            block = asc + desc + 30 + lh
            yy = body_top + max(0, (body_bottom - body_top - block) // 2)
            vw = vf.getlength(val)
            if vw > SAFE_W:
                vf = font(int(200 * SAFE_W / vw * 0.95), 900); vw = vf.getlength(val)
            # Korean market convention: rise = red, fall = blue. Explicit via "trend": "up"/"down"
            # (any theme); detected from a leading +/- sign automatically on the kb theme.
            trend = scene.get("trend")
            if trend is None and theme_is_finance(T):
                trend = "up" if re.match(r"^[+▲↑]", val) else "down" if re.match(r"^[-−▼↓]", val) else None
            vcol = {"up": T.get("up", "#E0322B"), "down": T.get("down", "#1F5FCC")}.get(trend, T["accent"])
            d.text(((W - vw) / 2, yy), val, font=vf, fill=vcol)
            draw_rich(d, lab, (MARGIN_X, yy + asc + desc + 30), lf, SAFE_W, T["text"], hl_color,
                      align="center", max_lines=3)
        elif stype == "image":
            p = resolve(scene.get("image"), base_dir)
            if scene.get("text"):
                body_bottom -= 90
            if p and scene.get("image_mode", "card") != "full":
                img = contain(Image.open(p), SAFE_W, body_bottom - body_top)
                rounded_paste(fg, img, ((W - img.width) // 2, body_top + (body_bottom - body_top - img.height) // 2))
            if scene.get("text"):
                draw_rich(d, parse_rich(scene["text"]), (MARGIN_X, body_bottom + 25), font(44, 400),
                          SAFE_W, T["sub"], hl_color, align="center", max_lines=2)
        elif stype == "quote":
            qf = font(66, 700)
            segs = parse_rich(scene.get("quote", ""))
            qh = text_height(segs, qf, SAFE_W - 40, 1.3, 6)
            yy = body_top + 150 + max(0, (body_bottom - body_top - 150 - qh - 90) // 2)
            d.text((MARGIN_X - 6, yy - 250), "“", font=font(220, 900), fill=T["accent"])
            yy = draw_rich(d, segs, (MARGIN_X + 20, yy), qf, SAFE_W - 40, T["text"], hl_color,
                           line_gap=1.3, max_lines=6)
            if scene.get("by"):
                d.text((MARGIN_X + 20, yy + 30), "— " + strip_emoji(scene["by"]), font=font(40, 400),
                       fill=T["sub"])
        elif stype == "text":
            draw_rich(d, parse_rich(scene.get("body", "")), (MARGIN_X, body_top), font(54, 700), SAFE_W,
                      T["text"], hl_color, line_gap=1.4, max_lines=8)
        elif stype == "compare":
            l, r = scene.get("left", {}), scene.get("right", {})
            colw = (SAFE_W - 30) // 2
            itf = font(42, 700)
            def items_h(side):
                return sum(text_height(parse_rich("· " + it), itf, colw - 60, 1.25, 3) + 18
                           for it in side.get("items", []))
            card_h = 100 + 40 + max(items_h(l), items_h(r)) + 30
            yy = body_top + max(0, (body_bottom - body_top - card_h) // 2)
            for j, side in enumerate((l, r)):
                x = MARGIN_X + j * (colw + 30)
                d.rounded_rectangle([x, yy, x + colw, yy + card_h], 30,
                                    fill=hex_rgb(T["card"], 235 if not on_photo else 60))
                d.rounded_rectangle([x, yy, x + colw, yy + 100], 30,
                                    fill=T["accent"] if j == 1 else T["muted"])
                draw_rich(d, parse_rich(side.get("title", "")), (x + 20, yy + 20), font(44, 900), colw - 40,
                          T["accent_text"] if j == 1 else "#FFFFFF", hl_color, align="center", max_lines=1)
                iy = yy + 140
                for it in side.get("items", []):
                    iy = draw_rich(d, parse_rich("· " + it), (x + 30, iy), itf, colw - 60,
                                   T["text"], hl_color, line_gap=1.25, max_lines=3) + 18

    # footer: source line (always bottom, above the platform UI)
    src = scene.get("source") or meta.get("source")
    if src:
        sf = font(26, 400)
        st = strip_emoji(src)
        draw_rich(d, [(st, False)], (MARGIN_X, 1752), sf, SAFE_W, T["muted"], hl_color, max_lines=2,
                  line_gap=1.3)
    if scene.get("disclaimer"):
        draw_rich(d, [(strip_emoji(scene["disclaimer"]), False)], (MARGIN_X, 1560), font(28, 400),
                  SAFE_W, T["muted"], hl_color, align="center", max_lines=6, line_gap=1.4)
    return fg


def theme_is_finance(T):
    return T.get("finance", False)


def render_caption(chunk, theme):
    """Caption overlay (RGBA, full frame). Dark pill + white text; highlights in theme accent."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cf = font(56, 700)
    segs = parse_rich(re.sub(r"[.,。、]+$", "", chunk.strip()))
    lines = wrap_rich(segs, cf, CAPTION_W - 70)[:3]
    asc, desc = cf.getmetrics()
    lh = int((asc + desc) * 1.22)
    bh = lh * len(lines) + 44
    bw = max(line_width(l, cf) for l in lines) + 70 if lines else 0
    x0 = (W - bw) / 2
    y0 = CAPTION_Y - bh / 2
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + bh], 26, fill=(10, 10, 12, 190))
    y = y0 + 22
    hl = theme["accent"] if theme["accent"] not in ("#14A37F",) else "#5BE0B8"
    for line in lines:
        x = (W - line_width(line, cf)) / 2
        for t, h in line:
            d.text((x, y), t, font=cf, fill=hl if h else "#FFFFFF")
            x += cf.getlength(t)
        y += lh
    return img


# --------------------------------------------------------------------------- ffmpeg
def run_ff(args):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + args
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-1500:])


def fmt_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_scene_clip(i, work, bg_png, fg_png, caps, audio, dur, has_photo, motion, t_offset, total_dur,
                     accent, preview):
    """caps: list of (png, start, end) relative to scene start. Captions are fed as ONE concat-demuxer
    image track (blank PNG in the gaps), so the filter graph stays small however many chunks there are."""
    blank = work / "blank.png"
    if not blank.exists():
        Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    timeline, cur = [], 0.0
    for png, s, e in caps:
        if s - cur > 0.001:
            timeline.append((blank, s - cur))
        timeline.append((png, e - s))
        cur = e
    if dur - cur > 0.001 or not timeline:
        timeline.append((blank, max(dur - cur, 0.04)))
    cap_list = work / f"caps_{i:02d}.txt"
    cap_list.write_text("".join(f"file '{p}'\nduration {d:.3f}\n" for p, d in timeline)
                        + f"file '{timeline[-1][0]}'\n")

    inputs = ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(bg_png),
              "-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", str(fg_png),
              "-f", "concat", "-safe", "0", "-i", str(cap_list),
              "-f", "lavfi", "-t", f"{dur:.3f}", "-i", f"color=c={accent.lstrip('#')}:s={W}x10:r={FPS}"]
    if audio:
        inputs += ["-i", str(audio)]
    else:
        inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=44100:cl=mono"]

    nframes = int(round(dur * FPS))
    if has_photo and motion:
        zoom_in = (i % 2 == 0)
        z = f"1+0.08*on/{nframes}" if zoom_in else f"1.08-0.08*on/{nframes}"
        bg_chain = (f"[0:v]scale={W*2}:{H*2},zoompan=z='{z}':x='iw/2-(iw/zoom/2)':"
                    f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},setsar=1[bg]")
    else:
        bg_chain = "[0:v]setsar=1[bg]"
    chain = [bg_chain,
             "[bg][1:v]overlay=0:0[v0]",
             f"[2:v]fps={FPS},format=rgba[cap]",
             "[v0][cap]overlay=0:0:eof_action=pass[v1]",
             # global progress bar along the very top edge
             f"[v1][3:v]overlay=x='-{W}+{W}*({t_offset:.3f}+t)/{total_dur:.3f}':y=0,format=yuv420p[vout]",
             f"[4:a]adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad,atrim=0:{dur:.3f},"
             f"aformat=sample_rates=44100:channel_layouts=stereo[aout]"]
    out = work / f"scene_{i:02d}.mp4"
    run_ff(inputs + ["-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "[aout]",
                     "-t", f"{dur:.3f}", "-r", str(FPS),
                     "-c:v", "libx264", "-preset", "ultrafast" if preview else "medium",
                     "-crf", "30" if preview else "20", "-pix_fmt", "yuv420p",
                     "-c:a", "aac", "-b:a", "160k", str(out)])
    return out


# --------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--out", default="video_out")
    ap.add_argument("--no-tts", action="store_true", help="skip narration (silent, captions only)")
    ap.add_argument("--preview", action="store_true", help="fast low-quality encode")
    ap.add_argument("--frames-only", action="store_true", help="render scene stills only (no video)")
    args = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool) and not args.frames_only:
            sys.exit(f"{tool} not found on PATH — install ffmpeg first")

    sb_path = Path(args.storyboard).resolve()
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    base_dir = sb_path.parent
    out = Path(args.out).resolve()
    (out / "frames").mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="svm_"))

    theme_name = sb.get("theme", "dark")
    theme = dict(THEMES.get(theme_name, THEMES["dark"]))
    theme.update(sb.get("theme_overrides") or {})
    scenes = sb.get("scenes") or []
    if not scenes:
        sys.exit("storyboard has no scenes")
    meta = {"brand": sb.get("brand"), "source": sb.get("source")}
    tts = TTS(sb.get("voice") or {}, disabled=args.no_tts or args.frames_only)

    # pass 1: audio + durations
    plan = []
    for i, sc in enumerate(scenes, 1):
        narration = sc.get("narration", "")
        spoken = tts_clean(sc.get("tts_text") or narration)
        audio, a_dur, words = None, None, []
        if spoken and not args.frames_only:
            apath = work / f"voice_{i:02d}.mp3"
            a_dur, words = tts.synth(spoken, apath)
            if a_dur:
                audio = apath
        if a_dur is None:  # silent: estimate reading time (~6.5 Korean chars/sec)
            a_dur = max(1.5, vis_len(plain(narration)) / 6.5) if narration else 0
        dur = max(float(sc.get("min_duration") or 0), LEAD + a_dur + TAIL, 2.0)
        plan.append(dict(scene=sc, audio=audio, a_dur=a_dur, dur=dur, words=words))
    total = sum(p["dur"] for p in plan)

    # pass 2: images + clips
    clips, srt, t = [], [], 0.0
    timing_modes = []
    body_idx = 0
    for i, p in enumerate(plan, 1):
        sc = p["scene"]
        if sc.get("type") not in ("title", "outro"):
            body_idx += 1
        bg, has_photo = render_background(sc, theme, base_dir)
        fg = render_foreground(sc, theme, meta, base_dir, body_idx, len(plan))
        bg_png, fg_png = work / f"bg_{i:02d}.png", work / f"fg_{i:02d}.png"
        bg.save(bg_png); fg.save(fg_png)

        cap_text = re.sub(r"</?(en|ko|ja|zh)>", "", sc.get("narration", ""))
        chunks = chunk_narration(cap_text) if sc.get("captions", True) else []
        # caption start times: exact word timings from edge-tts when they match the caption text,
        # otherwise proportional to character count (+2 approximates the pause between chunks)
        starts = align_chunks(chunks, p["words"])
        if starts:
            starts = [LEAD + x for x in starts]
            timing_modes.append("word")
        else:
            weights = [max(vis_len(c), 1) + 2 for c in chunks]
            starts, cur = [], LEAD
            for w in weights:
                starts.append(cur)
                cur += p["a_dur"] * w / sum(weights)
            if chunks:
                timing_modes.append("proportional")
        caps = []
        for k, c in enumerate(chunks):
            st = starts[k]
            end = starts[k + 1] if k < len(chunks) - 1 else p["dur"] - 0.05
            png = work / f"cap_{i:02d}_{k:02d}.png"
            render_caption(c, theme).save(png)
            caps.append((png, st, end))
            srt.append((t + st, t + min(end, LEAD + p["a_dur"] + 0.3), plain(c).rstrip(".,")))

        still = Image.alpha_composite(bg.convert("RGBA"), fg)
        if caps:
            still = Image.alpha_composite(still, Image.open(caps[0][0]))
        still.convert("RGB").save(out / "frames" / f"scene_{i:02d}.png")
        if i == int(sb.get("thumbnail_scene", 1)):
            Image.alpha_composite(bg.convert("RGBA"), fg).convert("RGB").save(out / "thumbnail.png")

        if not args.frames_only:
            clips.append(build_scene_clip(i, work, bg_png, fg_png, caps, p["audio"], p["dur"], has_photo,
                                          sb.get("motion", True), t, total, theme.get("band", theme["accent"]),
                                          args.preview))
        t += p["dur"]
        print(f"  scene {i}/{len(plan)}  {p['dur']:.1f}s  {sc.get('type','?')}", flush=True)

    with open(out / "captions.srt", "w", encoding="utf-8") as f:
        for n, (s, e, txt) in enumerate(srt, 1):
            f.write(f"{n}\n{fmt_srt(s)} --> {fmt_srt(e)}\n{txt}\n\n")

    if not args.frames_only:
        lst = work / "list.txt"
        lst.write_text("".join(f"file '{c}'\n" for c in clips))
        joined = work / "joined.mp4"
        run_ff(["-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
        final = out / "video.mp4"
        bgm = resolve(sb.get("bgm"), base_dir) if sb.get("bgm") else None
        vol = float(sb.get("bgm_volume", 0.12))
        if bgm:
            run_ff(["-i", str(joined), "-stream_loop", "-1", "-i", str(bgm), "-filter_complex",
                    f"[1:a]volume={vol},afade=t=out:st={max(total-1.5,0):.2f}:d=1.5[m];"
                    f"[0:a][m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                    f"loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                    "-movflags", "+faststart", "-t", f"{total:.3f}", str(final)])
        else:
            run_ff(["-i", str(joined), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(final)])

    report = {
        "renderer": "make_video",
        "video": None if args.frames_only else str(out / "video.mp4"),
        "duration_sec": round(total, 2),
        "tts_engine": tts.used or "none (silent, captions only)",
        "theme": theme_name,
        "caption_timing": ("word-level" if timing_modes and all(m == "word" for m in timing_modes)
                           else "proportional" if "word" not in timing_modes else "mixed"),
        "scenes": [{"type": p["scene"].get("type"), "duration": round(p["dur"], 2)} for p in plan],
        "warnings": WARNINGS,
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
