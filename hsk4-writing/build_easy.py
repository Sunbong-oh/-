# -*- coding: utf-8 -*-
"""쉬운 버전: 짧은 문장 12개로 80자 쓰기 (교사용·학생용).

python3 build_easy.py   → easy_teacher.html, easy_student.html
node render.js easy     → PDF
"""
import os

from build import HERE, doc, grid, hz, bank

FOOT = "HSK 3.0 4급 쓰기 70번 · 짧은 문장 12개로 80자 쓰기"

# 질문(한국어), 문장 틀 (□ = 빈칸), 외우는 문장 여부
FRAME = [
    ("무엇을 제일 좋아해요?", "我最喜欢 □。", False),
    ("그게 어때요?", "□ 很 □。", False),
    ("또 어때요?", "□ 也很 □。", False),
    ("주말에 뭐 해요?", "周末我常常 □。", False),
    ("누구랑 같이 해요?", "我常常和 □ 一起 □。", False),
    ("같이 뭐 해요?", "我们一起 □。", False),
    ("또 뭐 해요?", "我们还一起 □。", False),
    ("기분이 어때요?", "我觉得很开心。", True),
    ("또 어때요?", "我也觉得很 □。", True),
    ("친구는요?", "我的朋友也很喜欢 □。", True),
    ("앞으로는요?", "我想每天都 □。", True),
    ("그래서?", "所以我最喜欢 □。", True),
]

MODELS = [
    ("가장 좋아하는 계절", "春天", ["我最喜欢春天。", "春天很舒服。", "春天的花也很漂亮。", "周末我常常去公园。",
                            "我常常和朋友一起去。", "我们一起散步。", "我们还一起拍照。", "我觉得很开心。",
                            "我也觉得很放松。", "我的朋友也很喜欢春天。", "我想每天都去公园。", "所以我最喜欢春天。"]),
    ("가장 좋아하는 음식", "饺子", ["我最喜欢饺子。", "饺子很好吃。", "饺子也很便宜。", "周末我常常吃饺子。",
                            "我常常和妈妈一起做。", "我们一起包饺子。", "我们还一起吃饭。", "我觉得很开心。",
                            "我也觉得很幸福。", "我的朋友也很喜欢饺子。", "我想每天都吃饺子。", "所以我最喜欢饺子。"]),
    ("가장 좋아하는 운동", "跑步", ["我最喜欢跑步。", "跑步很简单。", "跑步也很有意思。", "周末我常常去跑步。",
                            "我常常和朋友一起去。", "我们一起去公园。", "我们还一起吃饭。", "我觉得很开心。",
                            "我也觉得很舒服。", "我的朋友也很喜欢跑步。", "我想每天都去跑步。", "所以我最喜欢跑步。"]),
    ("가장 좋아하는 장소", "咖啡馆", ["我最喜欢咖啡馆。", "咖啡馆很安静。", "咖啡也很好喝。", "周末我常常去咖啡馆。",
                             "我常常和朋友一起去。", "我们一起喝咖啡。", "我们还一起聊天。", "我觉得很开心。",
                             "我也觉得很放松。", "我的朋友也很喜欢咖啡馆。", "我想每天都去咖啡馆。", "所以我最喜欢咖啡馆。"]),
]
for _, _, ss in MODELS:
    assert len(ss) == 12 and sum(hz(s) for s in ss) >= 85, ss

BANK_SEASON = [("春天", "chūntiān", "봄"), ("夏天", "xiàtiān", "여름"), ("秋天", "qiūtiān", "가을"), ("冬天", "dōngtiān", "겨울"),
               ("舒服", "shūfu", "편하다"), ("漂亮", "piàoliang", "예쁘다"), ("凉快", "liángkuai", "시원하다"),
               ("公园", "gōngyuán", "공원"), ("海边", "hǎibiān", "바닷가"), ("散步", "sànbù", "산책하다"),
               ("拍照", "pāizhào", "사진 찍다"), ("爬山", "páshān", "등산하다"), ("游泳", "yóuyǒng", "수영하다"),
               ("放松", "fàngsōng", "마음이 편하다")]
BANK_FOOD = [("饺子", "jiǎozi", "만두"), ("面条", "miàntiáo", "국수"), ("炸鸡", "zhájī", "치킨"), ("火锅", "huǒguō", "훠궈"),
             ("好吃", "hǎochī", "맛있다"), ("便宜", "piányi", "싸다"), ("方便", "fāngbiàn", "간편하다"),
             ("妈妈", "māma", "엄마"), ("家人", "jiārén", "가족"), ("做", "zuò", "만들다"),
             ("包饺子", "bāo jiǎozi", "만두 빚다"), ("吃饭", "chīfàn", "밥 먹다"), ("幸福", "xìngfú", "행복하다"),
             ("朋友", "péngyou", "친구")]
BANK_TEST = [("跑步", "pǎobù", "달리기"), ("游泳", "yóuyǒng", "수영"), ("简单", "jiǎndān", "간단하다"),
             ("有意思", "yǒu yìsi", "재미있다"), ("咖啡馆", "kāfēiguǎn", "카페"), ("安静", "ānjìng", "조용하다"),
             ("好喝", "hǎohē", "(마시기에) 맛있다"), ("喝咖啡", "hē kāfēi", "커피 마시다"), ("聊天", "liáotiān", "이야기하다"),
             ("看书", "kàn shū", "책 읽다"), ("同学", "tóngxué", "학교 친구"), ("公园", "gōngyuán", "공원")]

EXTRA_CSS = """
.big { font-size: 20pt; font-weight: 700; color: #1F3A5F; text-align: center; margin: 3mm 0 1mm; }
.big b { color: #C53030; }
.frame td { font-size: 10.5pt; padding: 1.2mm 2mm; height: 9.6mm; vertical-align: middle; }
.frame td.n { width: 8mm; text-align: center; font-weight: 700; color: #1F3A5F; }
.frame td.q { width: 40mm; font-size: 9.5pt; color: #444; }
.frame td.cnt { width: 12mm; text-align: center; font-size: 9pt; color: #777; }
.frame tr.star td { background: #FFF8E1; }
.frame .zh { font-size: 12pt; }
.slot { display: inline-block; min-width: 20mm; border-bottom: 1.5px solid #2B6CB0; margin: 0 1mm; height: 6mm; vertical-align: -1mm; }
.star-tag { color: #B7791F; font-weight: 700; font-size: 9pt; }
.frame.compact td { height: auto; padding: 0.7mm 2mm; } .frame.compact .zh { font-size: 11pt; }
"""


def slotify(frame):
    return frame.replace("□", "<span class='slot'></span>")


def epage(title, tag, inner, foot, name=True):
    nm = "<div class='name'>이름<span></span> 날짜<span style='width:22mm'></span></div>" if name else ""
    return ("<section class='page'><div class='top'><div class='t'><small>%s</small>%s</div>%s</div>%s"
            "<div class='foot'><span>%s</span><span>%s</span></div></section>" % (tag, title, nm, inner, FOOT, foot))


def frame_table(example=None, fill_star=None):
    """example: 12개 예문을 그대로 보여 줌. fill_star: 외우는 문장 빈칸에 넣을 B (None이면 빈칸)."""
    rows = []
    for i, (q, f, star) in enumerate(FRAME):
        if example:
            body = "<span class='zh'>%s</span>" % example[i]
            cnt = "%d자" % hz(example[i])
        else:
            body = "<span class='zh'>%s</span>" % slotify(f)
            cnt = "자"
        tag = " <span class='star-tag'>★외우기</span>" if star else ""
        rows.append("<tr class='%s'><td class='n'>%d</td><td class='q'>%s%s</td><td>%s</td><td class='cnt'>%s</td></tr>"
                    % ("star" if star else "", i + 1, q, tag, body, cnt))
    total = ("<tr><th colspan='3' style='text-align:right'>합계</th><td class='cnt'><b>%s</b></td></tr>"
             % (("%d자" % sum(hz(s) for s in example)) if example else "자"))
    return "<table class='frame%s'>%s%s</table>" % (" compact" if example else "", "".join(rows), total)


def student():
    P = []
    gen = "".join("<tr class='%s'><td class='n'>%d</td><td class='q'>%s%s</td><td><span class='zh'>%s</span></td></tr>"
                  % ("star" if st else "", i + 1, q, " <span class='star-tag'>★외우기</span>" if st else "", slotify(f))
                  for i, (q, f, st) in enumerate(FRAME))
    P.append(epage("짧은 문장 12개로 80자 쓰기", "학생용", """
<div class='big'>짧은 문장 <b>12개</b> = <b>80자</b></div>
<p style='text-align:center'>한 문장은 6~8자면 충분해요. 질문에 하나씩 대답하고, 대답을 이어서 쓰면 글이 됩니다.</p>
<h2><span class='tag'>문장 틀</span>빈칸(＿)에 단어만 넣으세요</h2>
<table class='frame'><tr><th>번</th><th>질문</th><th>문장 틀</th></tr>%s</table>
<div class='box tip'><b>★ 8~12번은 외우는 문장</b>입니다. 주제 단어만 바꾸면 어떤 문제에도 쓸 수 있어요. 외우면 공짜로 약 40자!</div>
<div class='box tip'><b>글자 수 세는 법</b> — 한자만 셉니다. 문장부호(，。)는 세지 않아요.</div>
<h2><span class='tag'>기록표</span>내가 쓴 글자 수</h2>
<table><tr><th class='c'>첫날</th><th class='c'>1차시 (계절)</th><th class='c'>2차시 (음식)</th><th class='c'>3차시 (실전)</th><th class='c'>숙제</th></tr>
<tr>%s</tr></table>
""" % (gen, "<td style='height:11mm'></td>" * 5), "방법"))

    # 1차시
    P.append(epage("계절 — 질문에 대답하기", "1차시", """
<div class='goal'>문제: <b>당신이 가장 좋아하는 계절을 소개하는 글을 쓰세요.</b> &nbsp;→ 빈칸에 단어를 넣고, 오른쪽에 글자 수를 적으세요.</div>
%s
%s
<div class='box tip'><b>완성 예시 (%d자)</b><br><span class='zh'>%s</span></div>
""" % (bank("단어 보기", BANK_SEASON, 7), frame_table(), sum(hz(x) for x in MODELS[0][2]), "".join(MODELS[0][2])), "1차시 · 1/2"))
    P.append(epage("계절 — 원고지에 이어 쓰기", "1차시", """
<h2><span class='tag'>옮겨 쓰기</span>앞쪽 12문장을 순서대로 이어서 쓰세요</h2>
<p class='small'>한 칸에 한 글자, 문장부호도 한 칸에 씁니다. 빨간 칸(80자)을 넘으면 성공!</p>
%s
<p class='small' style='text-align:right'>글자 수: ______ 자</p>
<div class='box tip'><b>숙제</b> — ★ 외우는 문장 5개(8~12번)를 보지 않고 쓸 수 있게 외우기.</div>
""" % grid(120, marks=(80,)), "1차시 · 2/2"))

    # 2차시
    P.append(epage("음식 — 질문에 대답하기", "2차시", """
<div class='goal'>문제: <b>당신이 가장 좋아하는 음식을 소개하는 글을 쓰세요.</b> &nbsp;→ ★ 문장은 외운 대로 쓰고, 주제 단어만 바꾸세요.</div>
%s
%s
<p class='small'>예) 1. <span class='zh'>我最喜欢饺子。</span> &nbsp;5. <span class='zh'>我常常和妈妈一起做。</span> &nbsp;6. <span class='zh'>我们一起包饺子。</span></p>
""" % (bank("단어 보기", BANK_FOOD, 7), frame_table()), "2차시 · 1/2"))
    P.append(epage("음식 — 원고지에 이어 쓰기", "2차시", """
<h2><span class='tag'>옮겨 쓰기</span>12문장을 순서대로 이어서 쓰세요</h2>
<p class='small'>빨간 칸(80자)을 넘으면 성공!</p>
%s
<p class='small' style='text-align:right'>글자 수: ______ 자</p>
<div class='box tip'><b>숙제</b> — 1차시 계절 글과 오늘 음식 글을 나란히 놓고, 똑같은 문장에 동그라미 치기.</div>
""" % grid(120, marks=(80,)), "2차시 · 2/2"))

    # 3차시
    P.append(epage("실전 — 처음 보는 주제", "3차시", """
<div class='goal'>둘 중 하나를 고르세요. &nbsp;☐ 가장 좋아하는 <b>운동</b> &nbsp;&nbsp;☐ 가장 좋아하는 <b>장소</b> &nbsp;&nbsp;<span class='timer' style='float:none'>⏱ 12분</span></div>
%s
<h2><span class='tag'>1단계</span>빈칸만 먼저 채우세요 (3분)</h2>
%s
""" % (bank("단어 보기", BANK_TEST, 6), frame_table()), "3차시 · 1/2"))
    checks = "<ul class='checks'>%s</ul>" % "".join("<li>%s</li>" % c for c in [
        "12문장을 모두 썼다", "1번에 주제 단어가 있다", "12번은 所以我最喜欢…로 끝냈다", "한자만 세어 80자가 넘는다"])
    P.append(epage("실전 — 원고지에 쓰기", "3차시", """
<h2><span class='tag'>2단계</span>원고지에 이어서 쓰세요 (9분)</h2>
%s
<p class='small' style='text-align:right'>글자 수: ______ 자</p>
<h2><span class='tag'>3단계</span>확인하세요</h2>
%s
<p class='small'>다 쓰면 첫 장의 기록표에 글자 수를 적으세요.</p>
""" % (grid(120, marks=(80,)), checks), "3차시 · 2/2"))
    return doc("HSK 4급 쓰기 70번 쉬운 버전 학생용", "<style>%s</style>%s" % (EXTRA_CSS, "".join(P)))


def teacher():
    P = []
    flow = lambda rows: ("<table class='flow'><tr><th>단계</th><th class='c'>시간</th><th>진행</th></tr>%s</table>"
                         % "".join("<tr><td>%s</td><td>%s분</td><td>%s</td></tr>" % r for r in rows))
    P.append(epage("쉬운 버전 수업 방법", "교사용", """
<div class='goal'><b>핵심</b> — 긴 문장을 가르치지 않습니다. 학생이 지금 쓸 수 있는 <b>짧은 문장(6~8자)</b>을 12개 쓰게 하면 80자를 넘습니다.
문장 틀 12개 가운데 8~12번(★)은 주제 단어만 바꾸는 외우는 문장이라, 외우면 약 40자를 공짜로 얻습니다.</div>
<h2><span class='tag'>수업 원리</span>말로 먼저, 쓰기는 나중에</h2>
<ol style='margin:0 0 2mm;padding-left:5mm'>
<li>선생님이 질문 12개를 한국어나 쉬운 중국어로 묻습니다 (<span class='zh'>你最喜欢什么季节？春天怎么样？周末你常常做什么？</span>).</li>
<li>학생은 단어 하나로 대답해도 됩니다 (<span class='zh'>春天！舒服！公园！</span>).</li>
<li>그 단어를 문장 틀 빈칸에 넣습니다. 문법을 새로 설명할 필요가 없습니다.</li>
<li>12문장을 원고지에 이어 쓰고 한자 수를 셉니다.</li></ol>
<h2><span class='tag'>3차시 진행</span>각 50분</h2>
%s
<h2><span class='tag'>지도 팁</span></h2>
<ul style='margin:0;padding-left:5mm'>
<li>문장이 짧아도 괜찮습니다. 이 단계의 목표는 <b>80자를 채우는 습관</b>입니다.</li>
<li>2~3번은 <span class='zh'>很</span> / <span class='zh'>也很</span>을 빠뜨리기 쉽습니다 (<span class='zh'>春天舒服 → 春天很舒服</span>).</li>
<li>5번은 <span class='zh'>和 ○○ 一起</span> 뒤에 동사(<span class='zh'>去 / 做</span>)가 꼭 와야 합니다.</li>
<li>학생이 익숙해지면 기존 교안의 긴 문장(<span class='zh'>因为…，而且…</span>)으로 넘어가면 됩니다.</li>
<li>HSK 3.0 4급 쓰기의 공식 채점 기준은 아직 공개되지 않았습니다 (2026년 12월 5일 기준). 그래서 한자만 세어 85자 이상을 목표로 합니다.</li></ul>
""" % flow([
        ("1차시 계절", "50", "질문 12개 말로 주고받기(15) → 연습지 빈칸 채우기(15) → 원고지 옮겨 쓰기(12) → 글자 수 세고 기록(5) → ★ 문장 외우기 숙제(3)"),
        ("2차시 음식", "50", "★ 문장 5개 받아쓰기(5) → 음식 질문 말로(10) → 빈칸 채우기(12) → 옮겨 쓰기(12) → 계절 글과 비교: 같은 문장 찾기(8) → 정리(3)"),
        ("3차시 실전", "50", "★ 받아쓰기(5) → 주제 고르기 → 빈칸 3분 + 원고지 9분 = 12분 실전(15) → 짝과 글자 수 확인(10) → 잘 쓴 글 읽기·피드백(15) → 기록표(5)"),
    ]), "교사용 1", name=False))

    mt = []
    for t, b, ss in MODELS:
        mt.append("<h3>%s — <span class='zh'>%s</span> (%d자)</h3>%s" % (t, b, sum(hz(s) for s in ss), frame_table(example=ss)))
    P.append(epage("모범답안 (1)", "교사용", "".join(mt[:2]), "교사용 2", name=False))
    P.append(epage("모범답안 (2)", "교사용", "".join(mt[2:]), "교사용 3", name=False))
    return doc("HSK 4급 쓰기 70번 쉬운 버전 교사용", "<style>%s</style>%s" % (EXTRA_CSS, "".join(P)))


if __name__ == "__main__":
    for fn, html in (("easy_student.html", student()), ("easy_teacher.html", teacher())):
        with open(os.path.join(HERE, fn), "w", encoding="utf-8") as f:
            f.write(html)
        print("wrote", fn)
