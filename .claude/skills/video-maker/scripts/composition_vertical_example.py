import re, sys
BAR = 60 / 84 * 3
TOTAL = 87.5
OUT = sys.argv[1]
src = open(sys.argv[2], encoding="utf-8").read()
S = eval(re.search(r"S = (\[.*?\n\])", src, re.S).group(1))


def r(x):
    return round(x, 3)


scenes, tl = [], []
z = 10
for i, (ph, sb, nb, side, kick, cap, sub) in enumerate(S):
    a = r(sb * BAR - 0.6)
    d = r(nb * BAR + 1.2)
    sid = f"s{i+1}"
    z += 1
    rot = -1.6 if side == "L" else 1.6
    if side == "D":
        cards = "".join(
            f'<div class="card dip dip{j}"><img src="assets/photos/p{p}.jpg" alt="" /></div>' for j, p in enumerate(ph)
        )
        text = f'<div class="text"><div class="cap">{cap}</div><div class="rule"></div></div>'
    else:
        cards = f'<div class="card single"><img src="assets/photos/p{ph[0]}.jpg" alt="" /></div>'
        subh = f'<div class="sub">{sub}</div>' if sub else ""
        text = f'<div class="text"><div class="kick">{kick}</div><div class="cap">{cap}</div><div class="rule"></div>{subh}</div>'
    scenes.append(
        f'<div id="{sid}" class="scene clip" style="z-index:{z}" data-start="{a}" data-duration="{d}" data-track-index="1">'
        f'<div class="bg" style="background-image:url(assets/photos/bgv{ph[0]}.jpg)"></div><div class="scrim"></div>'
        f"{cards}{text}</div>"
    )
    tl.append(f'tl.fromTo("#{sid}",{{opacity:0}},{{opacity:1,duration:0.9,ease:"sine.inOut"}},{a});')
    tl.append(f'tl.fromTo("#{sid} .bg",{{scale:1.08}},{{scale:1.0,duration:{d},ease:"none"}},{a});')
    if side == "D":
        tl.append(f'tl.fromTo("#{sid} .dip0",{{x:-60,rotation:-5,opacity:0}},{{x:0,rotation:-2.5,opacity:1,duration:1.1,ease:"power3.out"}},{r(a+0.25)});')
        tl.append(f'tl.fromTo("#{sid} .dip1",{{x:60,rotation:5,opacity:0}},{{x:0,rotation:2.5,opacity:1,duration:1.1,ease:"power3.out"}},{r(a+0.5)});')
    else:
        tl.append(f'tl.fromTo("#{sid} .card",{{y:60,rotation:{rot*2.5},scale:0.95,opacity:0}},{{y:0,rotation:{rot},scale:1,opacity:1,duration:1.2,ease:"power3.out"}},{r(a+0.2)});')
        tl.append(f'tl.fromTo("#{sid} .kick",{{y:20,opacity:0}},{{y:0,opacity:1,duration:0.7,ease:"power2.out"}},{r(a+0.7)});')
        tl.append(f'tl.fromTo("#{sid} .sub",{{y:16,opacity:0}},{{y:0,opacity:1,duration:0.8,ease:"power2.out"}},{r(a+1.3)});')
    tl.append(f'tl.fromTo("#{sid} .card img",{{scale:1.0}},{{scale:1.08,duration:{d},ease:"none"}},{a});')
    tl.append(f'tl.fromTo("#{sid} .cap",{{y:30,opacity:0}},{{y:0,opacity:1,duration:0.9,ease:"power2.out"}},{r(a+0.85)});')
    tl.append(f'tl.fromTo("#{sid} .rule",{{scaleX:0}},{{scaleX:1,duration:0.8,ease:"power2.out"}},{r(a+1.1)});')

END_A = r(36 * BAR - 0.6)
END_D = r(TOTAL - END_A)
TD = r(4 * BAR + 0.6)
NL = "\n      "

html = f"""<!doctype html>
<html lang="ko" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="assets/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "NotoSansKR"; src: url("assets/fonts/NotoSansKR.ttf"); font-weight: 100 900; }}
      @font-face {{ font-family: "GowunBatang"; src: url("assets/fonts/GowunBatang-Bold.ttf"); font-weight: 700; }}
      @font-face {{ font-family: "NanumPen"; src: url("assets/fonts/NanumPenScript.ttf"); }}
      :root {{ --ground: #14100c; --ink: #fff8ec; --gold: #e9c46a; --paper: #fbf6ec; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: var(--ground); }}
      #root {{ position: relative; width: 1080px; height: 1920px; overflow: hidden; font-family: "NotoSansKR", sans-serif; color: var(--ink); }}
      .scene {{ position: absolute; inset: 0; overflow: hidden; background: var(--ground); }}
      .bg {{ position: absolute; inset: -30px; background-size: cover; background-position: center; }}
      .scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(10,8,6,0) 0%, rgba(10,8,6,0) 58%, rgba(10,8,6,0.6) 70%, rgba(10,8,6,0.7) 100%); }}
      .full {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .vignette {{ position: absolute; inset: 0; background: radial-gradient(ellipse at center, rgba(20,16,12,0.25) 0%, rgba(20,16,12,0.6) 60%, rgba(20,16,12,0.9) 100%); }}
      .card {{ position: absolute; overflow: hidden; border: 18px solid var(--paper); border-radius: 6px; background: var(--paper);
               box-shadow: 0 30px 60px rgba(0,0,0,0.55), 0 8px 18px rgba(0,0,0,0.35); }}
      .card img {{ width: 100%; height: 100%; object-fit: cover; object-position: center 35%; display: block; }}
      .single {{ width: 920px; height: 920px; left: 80px; top: 230px; }}
      .dip {{ width: 700px; height: 700px; }}
      .dip0 {{ left: 50px; top: 130px; }}
      .dip1 {{ left: 330px; top: 640px; }}
      .text {{ position: absolute; left: 70px; right: 70px; top: 1230px; bottom: 120px; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; text-align: center; }}
      .dip ~ .text {{ top: 1420px; }}
      .kick {{ font-size: 44px; font-weight: 700; letter-spacing: 0.18em; color: var(--gold); margin-bottom: 28px; padding-left: 0.18em; text-shadow: 0 2px 12px rgba(0,0,0,0.6); }}
      .cap {{ font-family: "GowunBatang", serif; font-weight: 700; font-size: 92px; line-height: 1.25; text-shadow: 0 4px 24px rgba(0,0,0,0.5); word-break: keep-all; }}
      .dip ~ .text .cap {{ font-size: 84px; }}
      .rule {{ width: 140px; height: 4px; background: var(--gold); margin: 34px 0 30px; }}
      .sub {{ font-family: "NanumPen", cursive; font-size: 96px; color: #ffe2b0; line-height: 1.1; word-break: keep-all;
              text-shadow: 0 2px 4px rgba(0,0,0,0.9), 0 0 18px rgba(0,0,0,0.6); }}
      .center {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 0 60px; }}
      .t-kick {{ font-size: 46px; font-weight: 700; letter-spacing: 0.4em; padding-left: 0.4em; color: var(--gold); margin-bottom: 44px; }}
      .t-title {{ font-family: "GowunBatang", serif; font-weight: 700; font-size: 128px; line-height: 1.22; text-shadow: 0 6px 30px rgba(0,0,0,0.6); word-break: keep-all; }}
      .t-rule {{ width: 180px; height: 4px; background: var(--gold); margin: 50px 0 40px; }}
      .t-sub {{ font-family: "NanumPen", cursive; font-size: 104px; color: #ffe2b0; line-height: 1.15; text-shadow: 0 2px 4px rgba(0,0,0,0.9), 0 0 18px rgba(0,0,0,0.6); }}
      .e-sign {{ margin-top: 56px; font-size: 48px; font-weight: 700; letter-spacing: 0.25em; color: rgba(255,248,236,0.9); }}
      .bokeh {{ position: absolute; border-radius: 50%; background: radial-gradient(circle, rgba(255,226,160,0.9) 0%, rgba(233,196,106,0.35) 45%, rgba(233,196,106,0) 70%); }}
      #blackout {{ position: absolute; inset: 0; background: #000; z-index: 999; opacity: 0; pointer-events: none; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">
      <audio id="bgm" src="assets/bgm.wav" data-start="0" data-duration="{TOTAL}" data-volume="0.85" data-fade-out="2.5"></audio>
      <div id="title" class="scene clip" style="z-index:5" data-start="0" data-duration="{TD}" data-track-index="1">
        <img class="full" src="assets/photos/fullv003.jpg" alt="" />
        <div class="vignette"></div>
        <div id="bokeh1"></div>
        <div class="center">
          <div class="t-kick">HAPPY BIRTHDAY</div>
          <div class="t-title">아버님,<br>생신<br>축하드립니다</div>
          <div class="t-rule"></div>
          <div class="t-sub">사랑하는 가족이<br>마음을 모아</div>
        </div>
      </div>
      {NL.join(scenes)}
      <div id="end" class="scene clip" style="z-index:50" data-start="{END_A}" data-duration="{END_D}" data-track-index="1">
        <div class="bg" style="background-image:url(assets/photos/bgv007.jpg)"></div>
        <div class="vignette"></div>
        <div id="bokeh2"></div>
        <div class="center">
          <div class="t-kick">HAPPY BIRTHDAY</div>
          <div class="t-title">아버님,<br>늘 건강하세요</div>
          <div class="t-rule"></div>
          <div class="t-sub">언제나 사랑하고<br>존경합니다</div>
          <div class="e-sign">사랑하는 가족 일동</div>
        </div>
      </div>
      <div id="blackout" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="2"></div>
    </div>
    <script>
      let seed = 20261207;
      const rnd = () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296);
      const tl = gsap.timeline({{ paused: true }});
      function bokeh(id, n, t0, dur) {{
        const host = document.getElementById(id);
        for (let i = 0; i < n; i++) {{
          const b = document.createElement("div");
          b.className = "bokeh";
          const s = 18 + rnd() * 70;
          b.style.width = s + "px"; b.style.height = s + "px";
          b.style.left = rnd() * 1080 + "px"; b.style.top = 300 + rnd() * 1600 + "px";
          host.appendChild(b);
          const o = 0.25 + rnd() * 0.5;
          tl.fromTo(b, {{ y: 0, x: 0, opacity: 0 }}, {{ y: -(200 + rnd() * 400), x: (rnd() - 0.5) * 120, opacity: o, duration: dur, ease: "none" }}, t0);
        }}
      }}
      tl.fromTo("#title .full", {{ scale: 1.12 }}, {{ scale: 1.0, duration: {TD}, ease: "none" }}, 0);
      tl.fromTo("#title .t-kick", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.2, ease: "power2.out" }}, 0.6);
      tl.fromTo("#title .t-title", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.6, ease: "power3.out" }}, 1.2);
      tl.fromTo("#title .t-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 1.2, ease: "power2.out" }}, 2.2);
      tl.fromTo("#title .t-sub", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.2, ease: "power2.out" }}, 2.8);
      bokeh("bokeh1", 30, 0, {TD});
      {NL.join(tl)}
      tl.fromTo("#end", {{ opacity: 0 }}, {{ opacity: 1, duration: 1.2, ease: "sine.inOut" }}, {END_A});
      tl.fromTo("#end .bg", {{ scale: 1.1 }}, {{ scale: 1.0, duration: {END_D}, ease: "none" }}, {END_A});
      tl.fromTo("#end .t-kick", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.0, ease: "power2.out" }}, {r(END_A+0.8)});
      tl.fromTo("#end .t-title", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.4, ease: "power3.out" }}, {r(END_A+1.2)});
      tl.fromTo("#end .t-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 1.0, ease: "power2.out" }}, {r(END_A+2.0)});
      tl.fromTo("#end .t-sub", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.1, ease: "power2.out" }}, {r(END_A+2.5)});
      tl.fromTo("#end .e-sign", {{ opacity: 0 }}, {{ opacity: 1, duration: 1.2, ease: "power2.out" }}, {r(END_A+3.4)});
      bokeh("bokeh2", 34, {END_A}, {END_D});
      tl.fromTo("#blackout", {{ opacity: 0 }}, {{ opacity: 1, duration: 2.0, ease: "sine.in" }}, {r(TOTAL-2.2)});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
open(OUT, "w", encoding="utf-8").write(html)
print("ok", len(S))
