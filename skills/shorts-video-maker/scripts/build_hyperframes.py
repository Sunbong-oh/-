#!/usr/bin/env python3
"""
build_hyperframes.py — storyboard JSON -> HyperFrames project -> animated 9:16 video.

Usage:
    python build_hyperframes.py storyboard.json -o out_dir            # build, check, render
    python build_hyperframes.py storyboard.json -o out_dir --frames-only   # build, check, stills only

Same storyboard.json as make_video.py (see references/storyboard.md). What this adds over
make_video.py: every scene is an HTML composition animated with GSAP — headlines and cards land on
the narrated word that names them, numbers count up, photos move, captions follow word timings —
and HyperFrames renders it frame by frame.

Writes in out_dir:
    project/          the HyperFrames project (index.html, compositions/, assets/) — editable,
                      re-render with `npx hyperframes render` inside it
    video.mp4         1080x1920, 30fps, H.264/AAC, loudness -14 LUFS
    captions.srt, thumbnail.png, frames/scene_XX.png (each scene's settled end state), report.json

Needs Node.js >= 22 and ffmpeg. Uses a global `hyperframes` binary if present, else npx.
If HyperFrames cannot run, prints why and exits 3 so the caller can fall back to make_video.py.
"""
import argparse
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_video as mv  # noqa: E402  (TTS, chunking, alignment, themes, fonts)

HF_VERSION = "0.10.17"
W, H = 1080, 1920
LEAD, TAIL = 0.25, 0.45
# Vertical safe zone shared by Shorts / Reels / TikTok: text within y 288..1248, x 120..888,
# and only up to x 780 below y 840 (TikTok's action rail).
X0, WIDE, NARROW = 120, 768, 660
CAPTION_BOTTOM = 1920 - 1248


# --------------------------------------------------------------------------- helpers
def esc(s):
    return html.escape(s or "", quote=True)


def rich_html(text, hl_class="hl"):
    """'**강조**' -> <span class=hl>, '\n' -> <br>, emoji stripped, HTML escaped."""
    text = mv.strip_emoji(text or "")
    out = []
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            out.append(f'<span class="{hl_class}">{esc(part[2:-2])}</span>')
        else:
            out.append(esc(part))
    return "".join(out).replace("\n", "<br>")


def tw(sel, frm, to, at):
    return f"    tl.fromTo({json.dumps(sel)}, {json.dumps(frm)}, {json.dumps(to)}, {at:.3f});"


def fit(n_chars, table):
    """Font size from visible length: table = [(max_chars, size), ...]."""
    for mx, size in table:
        if n_chars <= mx:
            return size
    return table[-1][1]


def hf_cmd():
    if shutil.which("hyperframes"):
        return ["hyperframes"]
    if shutil.which("npx"):
        return ["npx", "--yes", f"hyperframes@{HF_VERSION}"]
    return None


def node_ok():
    if not shutil.which("node"):
        return False, "node not found"
    v = subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip().lstrip("v")
    try:
        major = int(v.split(".")[0])
    except ValueError:
        return False, f"unreadable node version {v}"
    return (major >= 22, f"node {v}" + ("" if major >= 22 else " (need >= 22)"))


class Anchors:
    """Scene-local times of narrated words, to land visuals on the word that names them."""

    def __init__(self, words, a_dur):
        self.words = [(LEAD + s, LEAD + e, mv._key(t)) for s, e, t in words]
        self.a_dur = a_dur

    def find(self, text, default, after=0.0):
        key = mv._key(text)[:2]
        if key:
            for s, _, k in self.words:
                if s + 1e-6 >= after and (k.startswith(key) or key in k):
                    return max(0.05, s - 0.08)  # light arrives a touch before the word
        return default

    def frac(self, f):
        return LEAD + self.a_dur * f


# --------------------------------------------------------------------------- scene builders
CSS_BASE = """
    #root { position: absolute; inset: 0; overflow: hidden; font-family: 'NotoKR', sans-serif;
            background: linear-gradient(180deg, var(--bg1) 0%, var(--bg2) 100%); }
    .photo { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }
    .scrim { position: absolute; inset: 0; background: linear-gradient(180deg,
             rgba(0,0,0,calc(.62 + var(--dim))) 0%, rgba(0,0,0,calc(.28 + var(--dim))) 34%,
             rgba(0,0,0,var(--dim)) 52%, rgba(0,0,0,calc(.12 + var(--dim))) 70%,
             rgba(0,0,0,calc(.6 + var(--dim))) 100%); }
    .orb { position: absolute; border-radius: 50%; background: var(--accent); opacity: .10; }
    .chip { position: absolute; left: 120px; top: 300px; padding: 10px 26px; border-radius: 999px;
            background: var(--accent); color: var(--accent-text); font-weight: 900; font-size: 32px;
            white-space: nowrap; }
    .t { position: absolute; left: 120px; width: 768px; color: var(--ink); font-weight: 900;
         line-height: 1.14; letter-spacing: -0.02em; word-break: keep-all;
         text-shadow: var(--tshadow); }
    .narrow { width: 660px; }
    .sub { color: var(--sub); font-weight: 700; }
    .hl { color: var(--hl); background: linear-gradient(transparent 62%, var(--mark) 62%); }
    .card { position: absolute; left: 120px; width: 660px; border-radius: 26px; background: var(--card);
            box-shadow: 0 14px 40px rgba(0,0,0,.14); }
    .src { position: absolute; left: 120px; width: 660px; top: 1080px; font-size: 28px; font-weight: 700;
           color: var(--muted); word-break: keep-all; line-height: 1.3; }
"""


def theme_vars(theme, on_photo, dim):
    ink = "#FFFFFF" if on_photo else theme["text"]
    sub = "#E8ECF2" if on_photo else theme["sub"]
    muted = "#D5DAE2" if on_photo else theme["muted"]
    hl = theme["accent"] if on_photo else theme.get("accent_ink", theme["accent"])
    if theme.get("marker") and not on_photo:
        hl = ink
    card = "rgba(10,20,35,.55)" if on_photo else theme["card"]
    card_ink = "#FFFFFF" if on_photo else theme["text"]
    return (f"--bg1:{theme['bg'][0]}; --bg2:{theme['bg'][1]}; --ink:{ink}; --sub:{sub}; --muted:{muted};"
            f" --accent:{theme['accent']}; --accent-text:{theme['accent_text']}; --hl:{hl};"
            f" --card:{card}; --card-ink:{card_ink}; --dim:{dim};"
            f" --up:{theme.get('up', '#E0322B')}; --down:{theme.get('down', '#1F5FCC')};"
            f" --mark:{theme['accent'] + '99' if (theme.get('marker') and not on_photo) else 'transparent'};"
            f" --tshadow:{'0 6px 26px rgba(0,0,0,.38)' if on_photo else 'none'};")


KB_MOVES = [({"scale": 1.12}, {"scale": 1.0}), ({"scale": 1.04, "x": 70}, {"scale": 1.04, "x": -20}),
            ({"scale": 1.0, "y": 0}, {"scale": 1.08, "y": -40}), ({"scale": 1.2}, {"scale": 1.03})]


def build_scene(sid, idx, total_scenes, sc, plan, theme, meta, assets):
    """Returns the scene composition HTML (a <template> file)."""
    D = plan["dur"]
    A = Anchors(plan["words"], plan["a_dur"])
    stype = sc.get("type", "bullets")
    photo = sc.get("bg") or (sc.get("image") if sc.get("image_mode") == "full" else None)
    photo_src = assets.get(photo) if photo else None
    on_photo = bool(photo_src)
    dim = float(sc.get("dim", 0.0 if on_photo else 0))
    body, js = [], []
    first = idx == 0

    # background
    if photo_src:
        pos = esc(sc.get("photo_position", "center"))
        body.append(f'    <img id="{sid}-photo" class="photo" data-layout-allow-overflow src="{photo_src}" '
                    f'style="object-position:{pos};" alt="" />')
        body.append(f'    <div id="{sid}-scrim" class="scrim" data-layout-ignore></div>')
        frm, to = KB_MOVES[idx % len(KB_MOVES)]
        js.append(f"    tl.fromTo('#{sid}-photo', {json.dumps(frm)}, "
                  f"{json.dumps({**to, 'duration': D, 'ease': 'none'})}, 0);")
    else:
        for k, (x, y, r) in enumerate([(780, 260, 260), (-120, 1380, 340)]):
            body.append(f'    <div id="{sid}-orb{k}" class="orb" data-layout-ignore data-layout-allow-overflow '
                        f'style="left:{x}px; top:{y}px; width:{r*2}px; height:{r*2}px;"></div>')
            js.append(tw(f"#{sid}-orb{k}", {"x": 0, "y": 0},
                         {"x": -40 if k == 0 else 40, "y": 30 if k == 0 else -30, "duration": D, "ease": "none"}, 0))

    # chip: kicker, else brand
    chip = mv.strip_emoji(sc.get("kicker") or meta.get("brand") or "")
    if chip and stype != "outro":
        body.append(f'    <div id="{sid}-chip" class="chip">{esc(chip)}</div>')
        if first:
            js.append(tw(f"#{sid}-chip", {"opacity": 1}, {"opacity": 1, "duration": 0.1}, 0))
        else:
            js.append(tw(f"#{sid}-chip", {"opacity": 0, "x": -40},
                         {"opacity": 1, "x": 0, "duration": 0.3, "ease": "power3.out"}, 0.05))

    src = sc.get("source") or meta.get("source")
    shift = max(0, int(sc.get("text_top", 380)) - 380)
    if src:
        lines = len(mv.wrap_rich([(mv.strip_emoji(src), False)], mv.font(28, 700), 768)) or 1
        body.append(f'    <div id="{sid}-src" class="src" style="top:{372 + shift}px; width:768px;">'
                    f'{esc(mv.strip_emoji(src))}</div>')
        shift += 20 + int(lines * 28 * 1.3)

    def headline(text, top, table, width_cls="", at=None, hook=False):
        top += shift
        n = mv.vis_len(mv.plain(text))
        size = fit(n, table)
        body.append(f'    <h1 id="{sid}-h" class="t {width_cls}" style="top:{top}px; font-size:{size}px;">'
                    f'{rich_html(text)}</h1>')
        if hook:  # frame 0 is the thumbnail: the line is already there, it only settles
            js.append(tw(f"#{sid}-h", {"opacity": 1, "y": 8}, {"opacity": 1, "y": 0, "duration": 0.6,
                                                               "ease": "power2.out"}, 0))
        else:
            js.append(tw(f"#{sid}-h", {"opacity": 0, "y": 50},
                         {"opacity": 1, "y": 0, "duration": 0.4, "ease": "power4.out"}, at or 0.12))
        # highlighted words pop when they are spoken
        for j, m in enumerate(re.findall(r"\*\*(.+?)\*\*", text or "")):
            js.append(f"    tl.fromTo('#{sid}-h .hl:nth-of-type({j+1})', {{scale: 1}}, "
                      f"{{scale: 1.08, duration: 0.18, yoyo: true, repeat: 1, ease: 'power2.out', "
                      f"transformOrigin: 'left center'}}, {A.find(m, A.frac(0.3)):.3f});")
        lines = len(mv.wrap_rich(mv.parse_rich(text or ""), mv.font(size, 900), 768 - 8)) or 1
        return top + int(lines * size * 1.14) + 10

    if stype == "title":
        bottom = headline(sc.get("headline", ""), 380, [(8, 128), (14, 112), (22, 96), (99, 82)], hook=first)
        if sc.get("sub"):
            body.append(f'    <div id="{sid}-sub" class="t narrow sub" style="top:{bottom + 30}px; font-size:52px;">'
                        f'{rich_html(sc["sub"])}</div>')
            js.append(tw(f"#{sid}-sub", {"opacity": 0, "y": 24}, {"opacity": 1, "y": 0, "duration": 0.35,
                                                                  "ease": "power3.out"},
                         A.find(sc["sub"], A.frac(0.45))))
    elif stype == "outro":
        bottom = headline(sc.get("headline", ""), 380, [(8, 120), (14, 104), (22, 90), (99, 78)], at=0.1)
        y = bottom + 30
        if sc.get("sub"):
            body.append(f'    <div id="{sid}-sub" class="t narrow sub" style="top:{y}px; font-size:50px;">'
                        f'{rich_html(sc["sub"])}</div>')
            js.append(tw(f"#{sid}-sub", {"opacity": 0, "y": 24}, {"opacity": 1, "y": 0, "duration": 0.35,
                                                                  "ease": "power3.out"}, 0.5))
            y += 90
        if sc.get("cta"):
            y = max(y, 820 + shift)
            body.append(f'    <div id="{sid}-ctaw" style="position:absolute; left:120px; width:660px; top:{y}px;">'
                        f'<span id="{sid}-cta" style="display:inline-block; padding:18px 48px; border-radius:999px;'
                        f' background:var(--accent); color:var(--accent-text); font-weight:900; font-size:46px;">'
                        f'{esc(mv.strip_emoji(sc["cta"]))}</span></div>')
            at = A.find(sc["cta"], A.frac(0.55))
            js.append(tw(f"#{sid}-cta", {"opacity": 0, "scale": 0.5},
                         {"opacity": 1, "scale": 1, "duration": 0.45, "ease": "back.out(2.4)",
                          "transformOrigin": "left center"}, at))
            js.append(f"    tl.to('#{sid}-cta', {{scale: 1.06, duration: 0.35, yoyo: true, repeat: 3, "
                      f"ease: 'sine.inOut', transformOrigin: 'left center'}}, {at + 0.6:.3f});")
            y += 120
        if sc.get("disclaimer"):
            body.append(f'    <div id="{sid}-disc" class="src" style="top:{max(y + 20, 960)}px;">'
                        f'{esc(mv.strip_emoji(sc["disclaimer"]))}</div>')
            js.append(tw(f"#{sid}-disc", {"opacity": 0}, {"opacity": 1, "duration": 0.4}, 0.6))
    else:
        top = 380
        if sc.get("headline"):
            top = headline(sc["headline"], 380, [(8, 104), (14, 92), (22, 80), (99, 70)]) + 40
        top = max(top, 560 + shift)
        if stype == "bullets":
            items = (sc.get("bullets") or [])[:4]
            fs = 46 if len(items) <= 3 else 40
            gap, pad = 22, 26
            card_h = int(fs * 1.3) + pad * 2
            y = top
            for k, b in enumerate(items):
                at = A.find(b, A.frac(0.12 + 0.8 * k / max(1, len(items))), after=0)
                body.append(
                    f'    <div id="{sid}-b{k}" class="card" style="top:{y}px; height:{card_h}px;">'
                    f'<div style="position:absolute; left:26px; top:{(card_h-60)//2}px; width:60px; height:60px;'
                    f' border-radius:50%; background:var(--accent); color:var(--accent-text); font-weight:900;'
                    f' font-size:34px; line-height:60px; text-align:center;">{k+1}</div>'
                    f'<div style="position:absolute; left:110px; right:24px; top:{pad}px; color:var(--card-ink);'
                    f' font-weight:700; font-size:{fs}px; line-height:1.3; white-space:nowrap; overflow:visible;">'
                    f'{rich_html(b)}</div></div>')
                js.append(tw(f"#{sid}-b{k}", {"opacity": 0, "x": -60},
                             {"opacity": 1, "x": 0, "duration": 0.35, "ease": "power3.out"}, at))
                y += card_h + gap
        elif stype == "stat":
            val = mv.strip_emoji(sc.get("value", ""))
            trend = sc.get("trend")
            if trend is None and theme.get("finance"):
                trend = "up" if re.match(r"^[+▲↑]", val) else "down" if re.match(r"^[-−▼↓]", val) else None
            color = {"up": "var(--up)", "down": "var(--down)"}.get(trend, "var(--hl)" if not theme.get("marker") else "var(--ink)")
            vs = fit(len(val), [(5, 200), (7, 170), (9, 140), (99, 110)])
            at = A.find(re.sub(r"[^0-9]", "", val)[:2] or val, A.frac(0.25))
            m = re.match(r"^([^0-9]*)([0-9][0-9,]*\.?[0-9]*)(.*)$", val)
            body.append(f'    <div id="{sid}-v" class="t" style="top:{top}px; font-size:{vs}px; color:{color};'
                        f' white-space:nowrap; line-height:1.05;">{esc(val)}</div>')
            js.append(tw(f"#{sid}-v", {"opacity": 0, "scale": 0.6}, {"opacity": 1, "scale": 1, "duration": 0.45,
                                                                      "ease": "back.out(1.8)",
                                                                      "transformOrigin": "left center"}, at))
            if m:  # count up to the value while it lands
                pre, num, suf = m.groups()
                dec = len(num.split(".")[1]) if "." in num else 0
                target = float(num.replace(",", ""))
                commas = "," in num
                js.append(
                    f"    (function(){{ const el = document.querySelector('#{sid}-v'); const o = {{v: 0}};\n"
                    f"      const f = v => {json.dumps(pre)} + (({dec} ? v.toFixed({dec}) : Math.round(v).toString())"
                    f"{'.replace(/\\B(?=(\\d{3})+(?!\\d))/g, \",\")' if commas else ''}) + {json.dumps(suf)};\n"
                    f"      tl.fromTo(o, {{v: 0}}, {{v: {target}, duration: 0.9, ease: 'power2.out', "
                    f"onUpdate: () => {{ el.textContent = f(o.v); }}}}, {at:.3f}); }})();")
            if sc.get("label"):
                body.append(f'    <div id="{sid}-lab" class="t narrow sub" style="top:{top + int(vs*1.1) + 20}px;'
                            f' font-size:50px;">{rich_html(sc["label"])}</div>')
                js.append(tw(f"#{sid}-lab", {"opacity": 0, "y": 24}, {"opacity": 1, "y": 0, "duration": 0.35,
                                                                      "ease": "power3.out"}, at + 0.5))
        elif stype == "compare":
            colw, y = 315, top
            for j, (side, xx) in enumerate(((sc.get("left", {}), 120), (sc.get("right", {}), 120 + colw + 30))):
                items = side.get("items", [])
                ch = 110 + 40 + len(items) * 70
                head_bg = "var(--accent)" if j == 1 else "var(--muted)"
                head_ink = "var(--accent-text)" if j == 1 else "#FFFFFF"
                lis = "".join(f'<div style="margin:0 22px 14px; color:var(--card-ink); font-weight:700;'
                              f' font-size:36px; line-height:1.3; word-break:keep-all;">· {rich_html(it)}</div>'
                              for it in items)
                body.append(f'    <div id="{sid}-c{j}" class="card" style="left:{xx}px; width:{colw}px; top:{y}px;'
                            f' height:{ch}px; overflow:hidden;"><div style="height:96px; background:{head_bg};'
                            f' color:{head_ink}; font-weight:900; font-size:40px; line-height:96px;'
                            f' text-align:center;">{esc(mv.strip_emoji(side.get("title", "")))}</div>'
                            f'<div style="height:34px"></div>{lis}</div>')
                at = A.find((items or [""])[0] or side.get("title", ""), A.frac(0.1 + 0.45 * j))
                js.append(tw(f"#{sid}-c{j}", {"opacity": 0, "rotationY": -70 if j == 0 else 70},
                             {"opacity": 1, "rotationY": 0, "duration": 0.5, "ease": "power3.out"}, at))
        elif stype == "image":
            src = assets.get(sc.get("image"))
            if src and sc.get("image_mode", "card") != "full":
                ih = 1040 - top - (80 if sc.get("text") else 0)
                body.append(f'    <div id="{sid}-frame" class="card" style="top:{top}px; height:{ih}px;'
                            f' overflow:hidden;"><img id="{sid}-img" src="{src}" alt="" data-layout-allow-overflow'
                            f' style="width:100%; height:100%; object-fit:cover;" /></div>')
                js.append(tw(f"#{sid}-frame", {"opacity": 0, "scale": 0.85}, {"opacity": 1, "scale": 1,
                                                                              "duration": 0.45,
                                                                              "ease": "back.out(1.6)"}, 0.2))
                js.append(tw(f"#{sid}-img", {"scale": 1.12}, {"scale": 1.0, "duration": D, "ease": "none"}, 0))
                top += ih + 20
            if sc.get("text"):
                body.append(f'    <div id="{sid}-txt" class="t narrow sub" style="top:{top}px; font-size:44px;">'
                            f'{rich_html(sc["text"])}</div>')
                js.append(tw(f"#{sid}-txt", {"opacity": 0}, {"opacity": 1, "duration": 0.4}, 0.7))
        elif stype == "quote":
            body.append(f'    <div id="{sid}-qm" class="t" style="top:{top - 40}px; font-size:200px;'
                        f' color:var(--accent); line-height:1;">“</div>')
            words = mv.strip_emoji(sc.get("quote", "")).split(" ")
            spans = " ".join(f'<span id="{sid}-q{k}" style="display:inline-block;">{rich_html(w)}</span>'
                             for k, w in enumerate(words))
            body.append(f'    <div id="{sid}-q" class="t narrow" style="top:{top + 140}px; font-size:68px;'
                        f' line-height:1.3;">{spans}</div>')
            js.append(tw(f"#{sid}-qm", {"opacity": 0, "scale": 0.5}, {"opacity": 1, "scale": 1, "duration": 0.4,
                                                                       "ease": "back.out(2)"}, 0.1))
            for k, w in enumerate(words):
                js.append(tw(f"#{sid}-q{k}", {"opacity": 0, "y": 20}, {"opacity": 1, "y": 0, "duration": 0.25,
                                                                         "ease": "power2.out"},
                             A.find(w, A.frac(0.05 + 0.85 * k / max(1, len(words))))))
            if sc.get("by"):
                body.append(f'    <div id="{sid}-by" class="t narrow sub" style="top:1000px; font-size:40px;">'
                            f'— {esc(mv.strip_emoji(sc["by"]))}</div>')
                js.append(tw(f"#{sid}-by", {"opacity": 0}, {"opacity": 1, "duration": 0.4}, A.frac(0.8)))
        elif stype == "text":
            body.append(f'    <div id="{sid}-body" class="t narrow" style="top:{top}px; font-size:54px;'
                        f' line-height:1.4; font-weight:700;">{rich_html(sc.get("body", ""))}</div>')
            js.append(tw(f"#{sid}-body", {"opacity": 0, "y": 30}, {"opacity": 1, "y": 0, "duration": 0.45,
                                                                     "ease": "power3.out"}, 0.3))

    font_css = "".join(
        f"\n    @font-face {{ font-family: 'NotoKR'; font-weight: {w}; src: url('assets/fonts/NotoSansKR-{w}.ttf'); }}"
        for w in (400, 700, 900))
    return f"""<template>
  <style>{font_css}{CSS_BASE}
    #root {{ {theme_vars(theme, on_photo, dim)} }}
  </style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}">
{chr(10).join(body)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
    window.__timelines["{sid}"] = tl;
  </script>
</template>
"""


def build_captions(groups, theme):
    font_css = "".join(
        f"\n    @font-face {{ font-family: 'NotoKR'; font-weight: {w}; src: url('assets/fonts/NotoSansKR-{w}.ttf'); }}"
        for w in (700,))
    hl = theme["accent"] if theme["accent"] not in ("#14A37F",) else "#5BE0B8"
    divs, js = [], []
    for k, (s, e, text) in enumerate(groups):
        gid = f"cap{k}"
        divs.append(f'    <div id="{gid}" class="cap"><span class="cap-in">{rich_html(text, "chl")}</span></div>')
        js.append(tw(f"#{gid}", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0, "duration": 0.14,
                                                            "ease": "power2.out"}, s))
        js.append(f"    tl.to('#{gid}', {{opacity: 0, duration: 0.12, ease: 'power2.in'}}, {e - 0.12:.3f});")
        js.append(f"    tl.set('#{gid}', {{opacity: 0, visibility: 'hidden'}}, {e:.3f});")
    return f"""<template>
  <style>{font_css}
    #root {{ position: absolute; inset: 0; font-family: 'NotoKR', sans-serif; }}
    .cap {{ position: absolute; left: 0; width: 900px; bottom: {CAPTION_BOTTOM + 10}px; text-align: center;
            opacity: 0; overflow: visible; }}
    .cap-in {{ display: inline-block; max-width: 640px; padding: 14px 30px; border-radius: 22px;
               background: rgba(8,14,24,.74); color: #fff; font-weight: 700; font-size: 52px; line-height: 1.3;
               word-break: keep-all; }}
    .chl {{ color: {hl}; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{W}" data-height="{H}">
{chr(10).join(divs)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
    window.__timelines["captions"] = tl;
  </script>
</template>
"""


def build_chrome(total, bar_color):
    """Progress bar along the top edge (decoration, outside the safe zone on purpose)."""
    return f"""<template>
  <style>
    #root {{ position: absolute; inset: 0; }}
    #bar {{ position: absolute; left: 0; top: 0; width: 1080px; height: 10px; background: {bar_color};
            transform-origin: left center; }}
  </style>
  <div id="root" data-composition-id="chrome" data-width="{W}" data-height="{H}">
    <div id="bar" data-layout-ignore></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    tl.fromTo("#bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: {total:.3f}, ease: "none" }}, 0);
    window.__timelines["chrome"] = tl;
  </script>
</template>
"""


def build_root(hosts, total, voice, bgm):
    h = []
    for sid, start, dur in hosts:
        h.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html"'
                 f' data-start="{start:.3f}" data-duration="{dur:.3f}" data-track-index="1"'
                 f' data-track-kind="graphics" data-width="{W}" data-height="{H}"></div>')
    h.append(f'      <div id="chrome" data-composition-id="chrome" data-composition-src="compositions/chrome.html"'
             f' data-start="0" data-duration="{total:.3f}" data-track-index="2" data-track-kind="graphics"'
             f' data-width="{W}" data-height="{H}" style="z-index: 9;"></div>')
    h.append(f'      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html"'
             f' data-start="0" data-duration="{total:.3f}" data-track-index="3" data-track-kind="captions"'
             f' data-width="{W}" data-height="{H}" style="z-index: 10;"></div>')
    if voice:
        h.append(f'      <audio id="voice" class="clip" src="{voice[0]}" data-start="0" data-duration="{voice[1]:.3f}"'
                 f' data-track-index="4" data-volume="1"></audio>')
    if bgm:
        h.append(f'      <audio id="bgm" class="clip" src="{bgm[0]}" data-start="0" data-duration="{bgm[1]:.3f}"'
                 f' data-track-index="5" data-volume="{bgm[2]}" data-fade-out="1.5"></audio>')
    return f"""<!doctype html>
<html lang="ko" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #000; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}">
{chr(10).join(h)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""


# --------------------------------------------------------------------------- pipeline
def run(cmd, cwd, timeout=1800):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def check_project(hf, proj):
    code, out, err = run(hf + ["check", "--json"], proj, 600)
    try:
        d = json.loads(out[out.index("{"):])
    except Exception:
        return False, [f"check output unreadable: {(err or out)[-400:]}"]
    issues = []
    for sec, v in d.items():
        if isinstance(v, dict):
            for f in (v.get("findings") or v.get("issues") or []):
                if isinstance(f, dict) and f.get("severity") in ("error", "warning"):
                    issues.append(f"{sec}: {f.get('severity')} {f.get('code') or f.get('rule')}: "
                                  f"{str(f.get('message'))[:160]}")
    return bool(d.get("ok")), issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("storyboard")
    ap.add_argument("-o", "--out", default="video_out")
    ap.add_argument("--frames-only", action="store_true", help="build + check + stills, no video render")
    ap.add_argument("--no-tts", action="store_true")
    ap.add_argument("--quality", default="looks", help="hyperframes render quality: draft|looks|delivery")
    args = ap.parse_args()

    ok, why = node_ok()
    hf = hf_cmd()
    if not ok or not hf:
        print(f"HyperFrames unavailable ({why if not ok else 'no hyperframes/npx'}); use make_video.py instead.")
        sys.exit(3)

    sb_path = Path(args.storyboard).resolve()
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    base = sb_path.parent
    out = Path(args.out).resolve()
    proj = out / "project"
    if proj.exists():
        shutil.rmtree(proj)
    for d in ("compositions", "assets/fonts", "assets/media", "assets/audio"):
        (proj / d).mkdir(parents=True, exist_ok=True)
    (out / "frames").mkdir(parents=True, exist_ok=True)
    for f in glob.glob(str(out / "frames" / "*.png")):
        os.remove(f)

    theme = dict(mv.THEMES.get(sb.get("theme", "dark"), mv.THEMES["dark"]))
    theme.update(sb.get("theme_overrides") or {})
    scenes = sb.get("scenes") or []
    if not scenes:
        sys.exit("storyboard has no scenes")
    meta = {"brand": sb.get("brand"), "source": sb.get("source")}

    # fonts and media into the project
    for w in (400, 700, 900):
        shutil.copy(mv.font_path(w), proj / "assets" / "fonts" / f"NotoSansKR-{w}.ttf")
    assets = {}
    for sc in scenes:
        for key in ("bg", "image"):
            p = mv.resolve(sc.get(key), base)
            if p and sc.get(key) not in assets:
                dest = proj / "assets" / "media" / f"m{len(assets):02d}{p.suffix.lower()}"
                shutil.copy(p, dest)
                assets[sc[key]] = f"assets/media/{dest.name}"

    # narration: one TTS call per scene, word timings kept
    tts = mv.TTS(sb.get("voice") or {}, disabled=args.no_tts)
    plans, t = [], 0.0
    work = proj / "assets" / "audio"
    for i, sc in enumerate(scenes):
        spoken = mv.tts_clean(sc.get("tts_text") or sc.get("narration", ""))
        a_dur, words, audio = None, [], None
        if spoken:
            f = work / f"part_{i:02d}.mp3"
            a_dur, words = tts.synth(spoken, f)
            audio = f if a_dur else None
        if a_dur is None:
            a_dur = max(1.5, mv.vis_len(mv.plain(sc.get("narration", ""))) / 6.5) if sc.get("narration") else 0
        dur = max(float(sc.get("min_duration") or 0), LEAD + a_dur + TAIL, 2.0)
        plans.append(dict(start=t, dur=dur, a_dur=a_dur, words=words, audio=audio))
        t += dur
    total = round(t, 3)

    voice = None
    parts = [(p["audio"], p["start"] + LEAD) for p in plans if p["audio"]]
    if parts:
        inputs, filt = [], []
        for k, (f, st) in enumerate(parts):
            inputs += ["-i", str(f)]
            ms = int(st * 1000)
            filt.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
        filt.append("".join(f"[a{k}]" for k in range(len(parts))) +
                    f"amix=inputs={len(parts)}:normalize=0,apad,atrim=0:{total:.3f}[out]")
        mv.run_ff([*inputs, "-filter_complex", ";".join(filt), "-map", "[out]", "-ar", "44100",
                   str(proj / "assets" / "audio" / "voice.mp3")])
        for f, _ in parts:
            Path(f).unlink(missing_ok=True)
        voice = ("assets/audio/voice.mp3", total)
    bgm = None
    if sb.get("bgm"):
        p = mv.resolve(sb["bgm"], base)
        if p:
            mv.run_ff(["-stream_loop", "-1", "-i", str(p), "-t", f"{total:.3f}", "-ar", "44100",
                       str(proj / "assets" / "audio" / "bgm.mp3")])
            bgm = ("assets/audio/bgm.mp3", total, float(sb.get("bgm_volume", 0.14)))

    # captions: chunks timed by word timings, else by character share
    groups, timing_modes = [], []
    for sc, p in zip(scenes, plans):
        if not sc.get("captions", True):
            continue
        cap_text = re.sub(r"</?(en|ko|ja|zh)>", "", sc.get("narration", ""))
        chunks = mv.chunk_narration(cap_text, max_chars=12)
        if not chunks:
            continue
        starts = mv.align_chunks(chunks, p["words"])
        if starts:
            starts = [LEAD + x for x in starts]
            timing_modes.append("word")
        else:
            wts = [max(mv.vis_len(c), 1) + 2 for c in chunks]
            starts, cur = [], LEAD
            for wv in wts:
                starts.append(cur)
                cur += p["a_dur"] * wv / sum(wts)
            timing_modes.append("proportional")
        for k, c in enumerate(chunks):
            s = p["start"] + max(starts[k], 0.12)
            e = p["start"] + (starts[k + 1] if k < len(chunks) - 1 else min(p["dur"] - 0.05, LEAD + p["a_dur"] + 0.4))
            groups.append((round(s, 3), round(e, 3), re.sub(r"[.,。]+$", "", c.strip())))

    # write the project
    hosts = []
    for i, (sc, p) in enumerate(zip(scenes, plans)):
        sid = f"s{i+1:02d}"
        (proj / "compositions" / f"{sid}.html").write_text(
            build_scene(sid, i, len(scenes), sc, p, theme, meta, assets), encoding="utf-8")
        hosts.append((sid, p["start"], p["dur"]))
    (proj / "compositions" / "captions.html").write_text(build_captions(groups, theme), encoding="utf-8")
    (proj / "compositions" / "chrome.html").write_text(build_chrome(total, theme.get("band", theme["accent"])),
                                                       encoding="utf-8")
    (proj / "index.html").write_text(build_root(hosts, total, voice, bgm), encoding="utf-8")
    (proj / "hyperframes.json").write_text(json.dumps({
        "$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
        "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
        "media": {"autoProxy": True}}, indent=2))
    (proj / "meta.json").write_text(json.dumps({"id": sb_path.stem, "name": sb.get("title") or sb_path.stem},
                                               ensure_ascii=False))
    (proj / "package.json").write_text(json.dumps({
        "name": "shorts-video", "private": True, "type": "module",
        "scripts": {"dev": f"npx --yes hyperframes@{HF_VERSION} preview",
                    "check": f"npx --yes hyperframes@{HF_VERSION} check",
                    "render": f"npx --yes hyperframes@{HF_VERSION} render"}}, indent=2))
    with open(out / "captions.srt", "w", encoding="utf-8") as f:
        for n, (s, e, txt) in enumerate(groups, 1):
            f.write(f"{n}\n{mv.fmt_srt(s)} --> {mv.fmt_srt(e)}\n{mv.plain(txt)}\n\n")
    print(f"  project written: {len(scenes)} scenes, {total:.1f}s", flush=True)

    # check
    ok, issues = check_project(hf, proj)
    print(f"  hyperframes check: {'ok' if ok else 'FAILED'}, {len(issues)} warnings/errors", flush=True)

    # stills: each scene's settled end state (+ thumbnail)
    thumb_i = int(sb.get("thumbnail_scene", 1)) - 1
    at = [round(p["start"] + p["dur"] - 0.2, 2) for p in plans]
    snap_dir = out / ".snap"
    shutil.rmtree(snap_dir, ignore_errors=True)
    run(hf + ["snapshot", "--at", ",".join(str(x) for x in at), "--no-end", "--output", str(snap_dir)], proj, 900)
    snaps = sorted(glob.glob(str(snap_dir / "*.png")))
    for i, s in enumerate(snaps[:len(plans)]):
        shutil.copy(s, out / "frames" / f"scene_{i+1:02d}.png")
    if 0 <= thumb_i < len(snaps):
        shutil.copy(snaps[thumb_i], out / "thumbnail.png")
    shutil.rmtree(snap_dir, ignore_errors=True)

    video = None
    if not args.frames_only:
        raw = out / ".render.mp4"
        code, so, se = run(hf + ["render", "--output", str(raw), "--quality", args.quality, "--quiet"], proj, 3600)
        if code != 0 or not raw.exists():
            sys.exit("hyperframes render failed:\n" + (se or so)[-2000:])
        video = out / "video.mp4"
        mv.run_ff(["-i", str(raw), "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p",
                   "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k",
                   "-movflags", "+faststart", str(video)])
        raw.unlink(missing_ok=True)

    report = {
        "renderer": "hyperframes",
        "video": str(video) if video else None,
        "project": str(proj),
        "duration_sec": total,
        "tts_engine": tts.used or "none (silent, captions only)",
        "caption_timing": ("word-level" if timing_modes and all(m == "word" for m in timing_modes)
                           else "proportional" if "word" not in timing_modes else "mixed"),
        "theme": sb.get("theme", "dark"),
        "scenes": [{"type": sc.get("type"), "start": round(p["start"], 2), "duration": round(p["dur"], 2)}
                   for sc, p in zip(scenes, plans)],
        "check_ok": ok,
        "check_issues": issues,
        "warnings": mv.WARNINGS,
    }
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
