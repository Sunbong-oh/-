"""Storyboard sheet generator.

Usage:  python3 storyboard.py plan.json out.png [fontfile.ttf]

plan.json:
{
  "title": "아버님 생신 축하 영상",
  "music": "생일축하 왈츠 · 84 BPM · 87초",
  "scenes": [
    {"no": 1, "start": 0.0, "end": 8.6, "photos": ["/path/a.jpg"],
     "kind": "타이틀", "caption": "아버님, 생신 축하드립니다",
     "sub": "사랑하는 가족이 마음을 모아", "music": "인트로 아르페지오",
     "motion": "천천히 줌아웃 + 금빛 보케"}
  ]
}
"""
import json, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps

plan = json.load(open(sys.argv[1], encoding="utf-8"))
out = sys.argv[2]
font = sys.argv[3] if len(sys.argv) > 3 else None

def F(size, wght=500):
    if font:
        f = ImageFont.truetype(font, size)
        try:
            f.set_variation_by_axes([wght])
        except Exception:
            pass
        return f
    return ImageFont.load_default()

COLS, CW, CH, PAD = 2, 600, 770, 30
THUMB = 560
scenes = plan["scenes"]
rows = (len(scenes) + COLS - 1) // COLS
W = COLS * CW + (COLS + 1) * PAD
H = 240 + rows * (CH + PAD) + PAD
img = Image.new("RGB", (W, H), "#FAF8F3")
d = ImageDraw.Draw(img)
def wrap(text, f, width):
    lines, cur = [], ""
    for para in text.split("\n"):
        for w in para.split(" "):
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= width:
                cur = t
            elif d.textlength(w, font=f) > width:
                for ch in w:
                    if d.textlength(cur + ch, font=f) > width:
                        lines.append(cur); cur = ch
                    else:
                        cur += ch
            else:
                lines.append(cur); cur = w
        lines.append(cur); cur = ""
    return [l for l in lines if l]

d.rectangle([0, 0, W, 200], fill="#3D3A35")
d.text((PAD, 28), "STORYBOARD  ·  " + plan.get("title", ""), font=F(50, 700), fill="#FFFFFF")
d.text((PAD, 96), "\n".join(wrap(plan.get("music", ""), F(34), W - 2*PAD)), font=F(34), fill="#F2A900")

for i, s in enumerate(scenes):
    r, c = divmod(i, COLS)
    x = PAD + c * (CW + PAD); y = 230 + r * (CH + PAD)
    d.rectangle([x, y, x + CW, y + CH], fill="#FFFFFF", outline="#D9D4C7", width=2)
    d.rectangle([x, y, x + CW, y + 60], fill="#F2A900")
    d.text((x + 14, y + 7), f"#{s['no']:02d}  {s.get('kind','')}", font=F(36, 700), fill="#3D3A35")
    tm = f"{s['start']:.1f}–{s['end']:.1f}s"
    d.text((x + CW - 14 - d.textlength(tm, font=F(32)), y + 12), tm, font=F(32), fill="#3D3A35")
    ph = s.get("photos", [])
    if ph:
        n = len(ph); tw = (THUMB - (n - 1) * 8) // n
        for j, p in enumerate(ph):
            t = ImageOps.fit(ImageOps.exif_transpose(Image.open(p)).convert("RGB"), (tw, 380))
            img.paste(t, (x + 20 + j * (tw + 8), y + 80))
    ty = y + 480
    for ln in wrap(s.get("caption", "").replace("<br>", " "), F(44, 700), CW - 40)[:2]:
        d.text((x + 20, ty), ln, font=F(44, 700), fill="#3D3A35"); ty += 56
    for label, key in (("자막", "sub"), ("음악", "music"), ("연출", "motion")):
        if s.get(key):
            for ln in wrap(f"{label} · {s[key]}", F(34), CW - 40)[:2]:
                d.text((x + 20, ty), ln, font=F(34), fill="#4A463F"); ty += 44
img.save(out, quality=92)
print(out, img.size)
