import json, sys
BAR = 60 / 84 * 3
TOTAL = 87.5
OUT = sys.argv[1]

# (photos, start_bar, bars, side, kicker, caption, sub)
S = [
    (["014"], 4, 2, "L", "제주의 저녁", "하늘이 가장<br>고운 시간", "노을 지는 도시를 내려다보며"),
    (["017"], 6, 2, "R", "설레는 마음", "오늘을 위해<br>모인 자리", "모두가 기다린 하루"),
    (["022"], 8, 2, "L", "메뉴 고르기", "무엇을 드실까요,<br>아버님?", "손녀가 먼저 골라 드릴게요"),
    (["007"], 10, 2, "R", "우리 가족", "온 가족이<br>한자리에", "그 무엇보다 든든한 풍경"),
    (["023"], 12, 2, "L", "오늘의 주인공", "아버님,<br>생신 축하드려요", "오늘만큼은 마음껏 즐기세요"),
    (["024"], 14, 2, "R", "고마운 마음", "늘 묵묵히<br>지켜주신 자리", "그 사랑 덕분에 우리가 있어요"),
    (["025"], 16, 2, "L", "행복한 식탁", "웃음이<br>끊이지 않던 저녁", "엄마 곁의 꼬마 미식가"),
    (["036"], 18, 2, "R", "생신 상차림", "푸짐한<br>한 상 가득", "맛있게 드시고 오래오래"),
    (["039", "041"], 20, 2, "D", "", "두 분이 함께라서 더 행복한 날", ""),
    (["038", "037"], 22, 2, "D", "", "이야기꽃이 피어나는 시간", ""),
    (["043", "044"], 24, 2, "D", "", "축하의 마음을 담아, 건배!", ""),
    (["064"], 26, 2, "L", "밤이 깊어도", "할아버지, 할머니<br>품이 제일 좋아", "손녀의 반가운 손인사"),
    (["050"], 28, 3, "R", "세상에 하나뿐인 선물", "손녀가 그린<br>생신 카드", "삐뚤빼뚤 ‘사랑해’ 한마디"),
    (["060"], 31, 2, "L", "사랑을 담아", "아버님의<br>손하트", "받은 사랑 그대로 돌려드려요"),
    (["074"], 33, 1, "R", "반짝이는 겨울", "크리스마스를<br>앞둔 거리", ""),
    (["081"], 34, 2, "L", "함께여서 감사한", "올해도<br>모두 함께", "다가오는 겨울도 따뜻하게"),
]

def r(x):
    return round(x, 3)

scenes_html = []
tl = []
z = 10
for i, (ph, sb, nb, side, kick, cap, sub) in enumerate(S):
    st = sb * BAR
    dur = nb * BAR
    a = r(st - 0.6)
    d = r(dur + 1.2)
    sid = f"s{i+1}"
    z += 1
    bgk = ph[0]
    if side == "D":
        cards = "".join(
            f'<div class="card dip dip{j}"><img src="assets/photos/p{p}.jpg" alt="" /></div>'
            for j, p in enumerate(ph)
        )
        text = f'<div class="dtext"><div class="cap">{cap}</div><div class="rule"></div></div>'
    else:
        cards = f'<div class="scrim {side}"></div><div class="card single {side}"><img src="assets/photos/p{ph[0]}.jpg" alt="" /></div>'
        subh = f'<div class="sub">{sub}</div>' if sub else ""
        text = (
            f'<div class="text {side}"><div class="kick">{kick}</div>'
            f'<div class="cap">{cap}</div><div class="rule"></div>{subh}</div>'
        )
    scenes_html.append(
        f'<div id="{sid}" class="scene clip" style="z-index:{z}" data-start="{a}" data-duration="{d}" data-track-index="1">'
        f'<div class="bg" style="background-image:url(assets/photos/bg{bgk}.jpg)"></div>'
        f"{cards}{text}</div>"
    )
    rot = -1.6 if side == "L" else 1.6
    tl.append(f'tl.fromTo("#{sid}",{{opacity:0}},{{opacity:1,duration:0.9,ease:"sine.inOut"}},{a});')
    tl.append(f'tl.fromTo("#{sid} .bg",{{scale:1.08}},{{scale:1.0,duration:{d},ease:"none"}},{a});')
    if side == "D":
        tl.append(f'tl.fromTo("#{sid} .dip0",{{y:60,rotation:-5,opacity:0}},{{y:0,rotation:-2.2,opacity:1,duration:1.1,ease:"power3.out"}},{r(a+0.25)});')
        tl.append(f'tl.fromTo("#{sid} .dip1",{{y:60,rotation:5,opacity:0}},{{y:0,rotation:2.2,opacity:1,duration:1.1,ease:"power3.out"}},{r(a+0.45)});')
        tl.append(f'tl.fromTo("#{sid} .dip img",{{scale:1.0}},{{scale:1.07,duration:{d},ease:"none"}},{a});')
        tl.append(f'tl.fromTo("#{sid} .dtext",{{y:24,opacity:0}},{{y:0,opacity:1,duration:0.9,ease:"power2.out"}},{r(a+0.8)});')
    else:
        tl.append(f'tl.fromTo("#{sid} .card",{{y:50,rotation:{rot*2.5},scale:0.95,opacity:0}},{{y:0,rotation:{rot},scale:1,opacity:1,duration:1.2,ease:"power3.out"}},{r(a+0.2)});')
        tl.append(f'tl.fromTo("#{sid} .card img",{{scale:1.0}},{{scale:1.09,duration:{d},ease:"none"}},{a});')
        tl.append(f'tl.fromTo("#{sid} .kick",{{y:20,opacity:0}},{{y:0,opacity:1,duration:0.7,ease:"power2.out"}},{r(a+0.7)});')
        tl.append(f'tl.fromTo("#{sid} .cap",{{y:30,opacity:0}},{{y:0,opacity:1,duration:0.9,ease:"power2.out"}},{r(a+0.85)});')
        tl.append(f'tl.fromTo("#{sid} .rule",{{scaleX:0}},{{scaleX:1,duration:0.8,ease:"power2.out"}},{r(a+1.1)});')
        tl.append(f'tl.fromTo("#{sid} .sub",{{y:16,opacity:0}},{{y:0,opacity:1,duration:0.8,ease:"power2.out"}},{r(a+1.3)});')

END_A = r(36 * BAR - 0.6)
END_D = r(TOTAL - END_A)

html = f"""<!doctype html>
<html lang="ko" data-resolution="landscape">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="assets/gsap.min.js"></script>
    <style>
      @font-face {{ font-family: "NotoSansKR"; src: url("assets/fonts/NotoSansKR.ttf"); font-weight: 100 900; }}
      @font-face {{ font-family: "GowunBatang"; src: url("assets/fonts/GowunBatang-Bold.ttf"); font-weight: 700; }}
      @font-face {{ font-family: "NanumPen"; src: url("assets/fonts/NanumPenScript.ttf"); }}
      :root {{
        --ground: #14100c;
        --ink: #fff8ec;
        --gold: #e9c46a;
        --peach: #f6d7a7;
        --paper: #fbf6ec;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: var(--ground); }}
      #root {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; font-family: "NotoSansKR", sans-serif; color: var(--ink); }}
      .scene {{ position: absolute; inset: 0; overflow: hidden; background: var(--ground); }}
      .bg {{ position: absolute; inset: -30px; background-size: cover; background-position: center; }}
      .scrim {{ position: absolute; inset: 0; background: linear-gradient(90deg, rgba(10,8,6,0) 0%, rgba(10,8,6,0) 50%, rgba(10,8,6,0.55) 62%, rgba(10,8,6,0.55) 100%); }}
      .scrim.R {{ transform: scaleX(-1); }}
      .full {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
      .vignette {{ position: absolute; inset: 0; background: radial-gradient(ellipse at center, rgba(20,16,12,0.15) 0%, rgba(20,16,12,0.55) 60%, rgba(20,16,12,0.9) 100%); }}
      .card {{ position: absolute; overflow: hidden; border: 16px solid var(--paper); border-radius: 6px; background: var(--paper);
               box-shadow: 0 30px 60px rgba(0,0,0,0.55), 0 8px 18px rgba(0,0,0,0.35); }}
      .card img {{ width: 100%; height: 100%; object-fit: cover; object-position: center 35%; display: block; }}
      .single {{ width: 860px; height: 860px; top: 110px; }}
      .single.L {{ left: 170px; }}
      .single.R {{ right: 170px; }}
      .dip {{ width: 700px; height: 700px; top: 105px; }}
      .dip0 {{ left: 225px; }}
      .dip1 {{ left: 995px; }}
      .text {{ position: absolute; top: 0; height: 1080px; width: 770px; display: flex; flex-direction: column; justify-content: center; }}
      .text.L {{ left: 1080px; }}
      .text.R {{ left: 70px; align-items: flex-end; text-align: right; }}
      .kick {{ font-size: 42px; font-weight: 700; letter-spacing: 0.18em; text-shadow: 0 2px 12px rgba(0,0,0,0.6); color: var(--gold); margin-bottom: 26px; }}
      .cap {{ font-family: "GowunBatang", serif; font-weight: 700; font-size: 84px; line-height: 1.26; color: var(--ink);
              text-shadow: 0 4px 24px rgba(0,0,0,0.45); word-break: keep-all; }}
      .rule {{ width: 120px; height: 3px; background: var(--gold); margin: 34px 0 30px; transform-origin: left center; }}
      .text.R .rule {{ transform-origin: right center; }}
      .sub {{ font-family: "NanumPen", cursive; font-size: 88px; color: #ffe2b0; line-height: 1.1; word-break: keep-all; text-shadow: 0 2px 4px rgba(0,0,0,0.9), 0 0 18px rgba(0,0,0,0.6); }}
      .dtext {{ position: absolute; left: 0; right: 0; top: 880px; text-align: center; display: flex; flex-direction: column; align-items: center; }}
      .dtext .cap {{ font-size: 76px; }}
      .dtext .rule {{ margin: 22px 0 0; transform-origin: center; }}
      .center {{ position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }}
      .t-kick {{ font-size: 44px; font-weight: 700; letter-spacing: 0.6em; color: var(--gold); margin-bottom: 36px; padding-left: 0.6em; }}
      .t-title {{ font-family: "GowunBatang", serif; font-weight: 700; font-size: 118px; line-height: 1.2; text-shadow: 0 6px 30px rgba(0,0,0,0.6); word-break: keep-all; }}
      .t-rule {{ width: 180px; height: 3px; background: var(--gold); margin: 44px 0 36px; }}
      .t-sub {{ font-family: "NanumPen", cursive; font-size: 100px; color: #ffe2b0; text-shadow: 0 2px 4px rgba(0,0,0,0.9), 0 0 18px rgba(0,0,0,0.6); }}
      .e-sign {{ margin-top: 40px; font-size: 46px; font-weight: 700; letter-spacing: 0.3em; color: rgba(255,248,236,0.85); }}
      .bokeh {{ position: absolute; border-radius: 50%; background: radial-gradient(circle, rgba(255,226,160,0.9) 0%, rgba(233,196,106,0.35) 45%, rgba(233,196,106,0) 70%); }}
      #blackout {{ position: absolute; inset: 0; background: #000; z-index: 999; opacity: 0; pointer-events: none; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1920" data-height="1080">
      <audio id="bgm" src="assets/bgm.wav" data-start="0" data-duration="{TOTAL}" data-volume="0.85" data-fade-out="2.5"></audio>

      <div id="title" class="scene clip" style="z-index:5" data-start="0" data-duration="{r(4*BAR+0.6)}" data-track-index="1">
        <img class="full" src="assets/photos/full003.jpg" alt="" />
        <div class="vignette"></div>
        <div id="bokeh1"></div>
        <div class="center">
          <div class="t-kick">HAPPY BIRTHDAY</div>
          <div class="t-title">아버님, 생신 축하드립니다</div>
          <div class="t-rule"></div>
          <div class="t-sub">사랑하는 가족이 마음을 모아</div>
        </div>
      </div>

      {chr(10).join('      ' + s for s in scenes_html)}

      <div id="end" class="scene clip" style="z-index:50" data-start="{END_A}" data-duration="{END_D}" data-track-index="1">
        <div class="bg" style="background-image:url(assets/photos/bg007.jpg)"></div>
        <div class="vignette"></div>
        <div id="bokeh2"></div>
        <div class="center">
          <div class="t-kick">HAPPY BIRTHDAY</div>
          <div class="t-title">아버님, 늘 건강하세요</div>
          <div class="t-rule"></div>
          <div class="t-sub">언제나 사랑하고 존경합니다</div>
          <div class="e-sign">사랑하는 가족 일동</div>
        </div>
      </div>
      <div id="blackout" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="2"></div>
    </div>
    <script>
      // deterministic bokeh (seeded LCG, no Math.random)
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
          b.style.left = rnd() * 1920 + "px"; b.style.top = 200 + rnd() * 900 + "px";
          host.appendChild(b);
          const o = 0.25 + rnd() * 0.5;
          tl.fromTo(b, {{ y: 0, x: 0, opacity: 0 }}, {{ y: -(160 + rnd() * 320), x: (rnd() - 0.5) * 120, opacity: o, duration: dur, ease: "none" }}, t0);
        }}
      }}
      // title
      tl.fromTo("#title .full", {{ scale: 1.12 }}, {{ scale: 1.0, duration: {r(4*BAR+0.6)}, ease: "none" }}, 0);
      tl.fromTo("#title .t-kick", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.2, ease: "power2.out" }}, 0.6);
      tl.fromTo("#title .t-title", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.6, ease: "power3.out" }}, 1.2);
      tl.fromTo("#title .t-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 1.2, ease: "power2.out" }}, 2.2);
      tl.fromTo("#title .t-sub", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.2, ease: "power2.out" }}, 2.8);
      bokeh("bokeh1", 26, 0, {r(4*BAR+0.6)});
      // scenes
      {chr(10).join('      ' + x for x in tl)}
      // ending
      tl.fromTo("#end", {{ opacity: 0 }}, {{ opacity: 1, duration: 1.2, ease: "sine.inOut" }}, {END_A});
      tl.fromTo("#end .bg", {{ scale: 1.1 }}, {{ scale: 1.0, duration: {END_D}, ease: "none" }}, {END_A});
      tl.fromTo("#end .t-kick", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.0, ease: "power2.out" }}, {r(END_A+0.8)});
      tl.fromTo("#end .t-title", {{ y: 40, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.4, ease: "power3.out" }}, {r(END_A+1.2)});
      tl.fromTo("#end .t-rule", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 1.0, ease: "power2.out" }}, {r(END_A+2.0)});
      tl.fromTo("#end .t-sub", {{ y: 20, opacity: 0 }}, {{ y: 0, opacity: 1, duration: 1.1, ease: "power2.out" }}, {r(END_A+2.5)});
      tl.fromTo("#end .e-sign", {{ opacity: 0 }}, {{ opacity: 1, duration: 1.2, ease: "power2.out" }}, {r(END_A+3.4)});
      bokeh("bokeh2", 30, {END_A}, {END_D});
      tl.fromTo("#blackout", {{ opacity: 0 }}, {{ opacity: 1, duration: 2.0, ease: "sine.in" }}, {r(TOTAL-2.2)});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
open(OUT, "w").write(html)
print("scenes", len(S), "end", END_A, END_D)
