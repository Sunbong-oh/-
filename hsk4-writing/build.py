# -*- coding: utf-8 -*-
"""HSK 3.0 4급 쓰기 70번 교안·연습지 생성기.

python3 build.py            → teacher.html, student.html
node render.js             → PDF 두 개 (Node Playwright 필요)
환경변수 FONT_DIR 에 @fontsource 폰트 폴더가 있으면 로컬 폰트를 쓰고,
없으면 Google Fonts 를 불러옵니다.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def hz(s):
    """문장부호를 뺀 한자 수."""
    return len(re.findall(r"[一-鿿]", s))


# ---------------------------------------------------------------- 데이터
BLOCKS = [
    # key, 이름, 색 클래스, 공식(HTML), 예문, 설명
    ("1", "시작", "free", "我最喜欢的 <u>A</u> 是 <u>B</u>。",
     "我最喜欢的季节是春天。", "문제의 주제를 그대로 씁니다"),
    ("2", "이유", "why", "因为 <u>B</u> <u>특징1</u>，而且 <u>특징2</u>，我非常喜欢它。",
     "因为春天不冷也不热，而且花很漂亮，我非常喜欢它。", "왜 좋은지 두 가지"),
    ("3", "활동", "act", "<u>언제</u>，我常常和 <u>누구</u> 一起 <u>뭐 하다</u>，有时候还会 <u>또 뭐</u>。",
     "每个周末，我常常和朋友一起去公园散步，有时候还会拍照。", "언제·누구와·무엇을"),
    ("4", "느낌", "feel", "<u>뭐 하다</u> 的时候，我觉得 <u>느낌</u>，心情也特别好。",
     "散步的时候，我觉得很放松，心情也特别好。", "할 때 기분"),
    ("5", "마무리", "free", "所以，<u>B</u> 是我最喜欢的 <u>A</u>。",
     "所以，春天是我最喜欢的季节。", "①을 거꾸로 한 번 더"),
]

MODELS = [
    ("가장 좋아하는 계절", ["我最喜欢的季节是春天。", "因为春天不冷也不热，而且花很漂亮，我非常喜欢它。",
                     "每个周末，我常常和朋友一起去公园散步，有时候还会拍照。", "散步的时候，我觉得很放松，心情也特别好。",
                     "所以，春天是我最喜欢的季节。"]),
    ("가장 좋아하는 음식", ["我最喜欢的菜是饺子。", "因为饺子又好吃又方便，而且做起来不难，我非常喜欢它。",
                     "每个周末，我常常和妈妈一起在家包饺子，有时候还会请朋友来吃。", "吃饺子的时候，我觉得很幸福，心情也特别好。",
                     "所以，饺子是我最喜欢的菜。"]),
    ("가장 좋아하는 운동", ["我最喜欢的运动是跑步。", "因为跑步很简单，而且对身体很好，我非常喜欢它。",
                     "每天下班以后，我常常和同事一起去公园跑步，有时候还会去爬山。", "跑步的时候，我觉得很放松，心情也特别好。",
                     "所以，跑步是我最喜欢的运动。"]),
    ("가장 좋아하는 장소", ["我最喜欢的地方是咖啡馆。", "因为咖啡馆很安静，而且咖啡很好喝，我非常喜欢它。",
                     "每个周末，我常常和朋友一起去咖啡馆聊天，有时候还会看书。", "聊天的时候，我觉得很放松，心情也特别好。",
                     "所以，咖啡馆是我最喜欢的地方。"]),
    ("가장 좋아하는 명절", ["我最喜欢的节日是春节。", "因为春节可以休息，而且有很多好吃的，我非常喜欢它。",
                     "放假的时候，我常常和家人一起包饺子，有时候还会去看电影。", "和家人在一起的时候，我觉得很幸福，心情也特别好。",
                     "所以，春节是我最喜欢的节日。"]),
]

WHEN = [("每个周末", "měi ge zhōumò", "주말마다"), ("每天下班以后", "měitiān xiàbān yǐhòu", "매일 퇴근 후"),
        ("放假的时候", "fàngjià de shíhou", "방학·휴가 때"), ("有时间的时候", "yǒu shíjiān de shíhou", "시간 있을 때")]
WHO = [("朋友", "péngyou", "친구"), ("家人", "jiārén", "가족"), ("妈妈", "māma", "엄마"),
       ("同学", "tóngxué", "학교 친구"), ("同事", "tóngshì", "직장 동료")]
DO = [("去公园散步", "qù gōngyuán sànbù", "공원에 가서 산책하다"), ("去咖啡馆聊天", "qù kāfēiguǎn liáotiān", "카페에 가서 이야기하다"),
      ("去饭馆吃饭", "qù fànguǎn chīfàn", "식당에 가서 밥 먹다"), ("在家看电影", "zài jiā kàn diànyǐng", "집에서 영화 보다"),
      ("去图书馆看书", "qù túshūguǎn kàn shū", "도서관에 가서 책 읽다"), ("去公园跑步", "qù gōngyuán pǎobù", "공원에 가서 달리다"),
      ("在家包饺子", "zài jiā bāo jiǎozi", "집에서 만두 빚다")]
MORE = [("拍照", "pāizhào", "사진 찍다"), ("喝咖啡", "hē kāfēi", "커피 마시다"), ("吃东西", "chī dōngxi", "간식 먹다"),
        ("去爬山", "qù páshān", "등산 가다"), ("聊天", "liáotiān", "이야기하다"), ("去看电影", "qù kàn diànyǐng", "영화 보러 가다")]
FEAT = [("不冷也不热", "bù lěng yě bú rè", "춥지도 덥지도 않다"), ("花很漂亮", "huā hěn piàoliang", "꽃이 예쁘다"),
        ("又好吃又方便", "yòu hǎochī yòu fāngbiàn", "맛있고 간편하다"), ("又好吃又便宜", "yòu hǎochī yòu piányi", "맛있고 싸다"),
        ("做起来不难", "zuò qǐlai bù nán", "만들기 어렵지 않다"), ("很简单", "hěn jiǎndān", "간단하다"),
        ("对身体很好", "duì shēntǐ hěn hǎo", "몸에 좋다"), ("很安静", "hěn ānjìng", "조용하다"),
        ("咖啡很好喝", "kāfēi hěn hǎohē", "커피가 맛있다"), ("可以休息", "kěyǐ xiūxi", "쉴 수 있다"),
        ("有很多好吃的", "yǒu hěn duō hǎochī de", "맛있는 게 많다"), ("很有意思", "hěn yǒu yìsi", "재미있다")]
FEEL = [("很放松", "hěn fàngsōng", "마음이 편하다"), ("很开心", "hěn kāixīn", "즐겁다"),
        ("很幸福", "hěn xìngfú", "행복하다"), ("很舒服", "hěn shūfu", "편안하다")]
TOPIC_A = [("季节", "jìjié", "계절"), ("菜", "cài", "음식"), ("运动", "yùndòng", "운동"),
           ("地方", "dìfang", "장소"), ("节日", "jiérì", "명절"), ("水果", "shuǐguǒ", "과일"), ("颜色", "yánsè", "색깔")]

EXPAND = [  # 짧은 문장, 힌트, 정답
    ("我去公园。", "每个周末 · 朋友 · 散步 · 拍照", "每个周末，我常常和朋友一起去公园散步，有时候还会拍照。"),
    ("我看电影。", "放假的时候 · 家人 · 在家 · 吃东西", "放假的时候，我常常和家人一起在家看电影，有时候还会吃东西。"),
    ("我吃饭。", "每个周末 · 妈妈 · 去饭馆 · 喝咖啡", "每个周末，我常常和妈妈一起去饭馆吃饭，有时候还会喝咖啡。"),
    ("我跑步。", "每天下班以后 · 同事 · 去公园 · 去爬山", "每天下班以后，我常常和同事一起去公园跑步，有时候还会去爬山。"),
]
ORDER = [  # 섞인 덩어리, 정답
    (["一起", "每个周末，", "去公园散步。", "我常常", "和朋友"], "每个周末，我常常和朋友一起去公园散步。"),
    (["和同学", "有时间的时候，", "去图书馆看书。", "我常常", "一起"], "有时间的时候，我常常和同学一起去图书馆看书。"),
    (["有时候还会", "我常常和家人一起在家看电影，", "吃东西。", "放假的时候，"], "放假的时候，我常常和家人一起在家看电影，有时候还会吃东西。"),
]
WS2_TOPICS = [("가장 좋아하는 계절", "季节", "春天"), ("가장 좋아하는 음식", "菜", ""), ("가장 좋아하는 운동", "运动", ""),
              ("가장 좋아하는 장소", "地方", ""), ("가장 좋아하는 과일", "水果", ""), ("가장 좋아하는 색깔", "颜色", "")]
WS3_WHY = [("春天", "因为春天不冷也不热，而且花很漂亮，我非常喜欢它。"), ("饺子", "因为饺子又好吃又方便，而且做起来不难，我非常喜欢它。"),
           ("跑步", "因为跑步很简单，而且对身体很好，我非常喜欢它。"), ("咖啡馆", "因为咖啡馆很安静，而且咖啡很好喝，我非常喜欢它。")]
WS3_FEEL = [("散步", "散步的时候，我觉得很放松，心情也特别好。"), ("吃饺子", "吃饺子的时候，我觉得很幸福，心情也特别好。"),
            ("跑步", "跑步的时候，我觉得很开心，心情也特别好。"), ("聊天", "聊天的时候，我觉得很放松，心情也特别好。")]

CHECK = ["첫 문장에 문제의 주제 단어(A)를 그대로 썼다", "①과 ⑤가 같은 A·B로 짝이 맞는다",
         "因为 뒤에 특징 두 개(而且)를 썼다", "我常常和 ○○ 一起 + 동사 순서가 맞다",
         "的时候 앞에 동작(散步·跑步…)을 썼다", "문장 끝에 。, 나열에는 、를 썼다",
         "간체자로 썼다 (樂·對 말고 乐·对)", "한자만 세어 80자 이상이다"]

# ---------------------------------------------------------------- 공통 조각
CSS = r"""
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body { font-family: 'Noto Sans KR', 'Noto Sans SC', sans-serif; color: #222; font-size: 10.5pt; line-height: 1.5;
       -webkit-print-color-adjust: exact; print-color-adjust: exact; background: #e9e9e9; }
.zh, .zh * { font-family: 'Noto Sans SC', 'Noto Sans KR', sans-serif; }
.page { width: 210mm; height: 297mm; padding: 12mm 14mm 14mm; margin: 0 auto 8mm; background: #fff; position: relative;
        overflow: hidden; page-break-after: always; break-after: page; }
@media print { body { background: #fff; } .page { margin: 0; } }
.top { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2.5px solid #1F3A5F;
       padding-bottom: 2mm; margin-bottom: 4mm; }
.top .t { font-size: 15pt; font-weight: 700; color: #1F3A5F; }
.top .t small { font-size: 10pt; font-weight: 500; color: #C53030; margin-right: 2mm; }
.top .name { font-size: 9.5pt; color: #555; }
.top .name span { display: inline-block; width: 30mm; border-bottom: 1px solid #888; margin-left: 2mm; }
.foot { position: absolute; bottom: 6mm; left: 14mm; right: 14mm; font-size: 8pt; color: #888;
        display: flex; justify-content: space-between; border-top: 1px solid #ddd; padding-top: 1.5mm; }
h2 { font-size: 12pt; margin: 4mm 0 2mm; color: #1F3A5F; }
h2 .tag { display: inline-block; background: #1F3A5F; color: #fff; font-size: 9pt; padding: 0.3mm 2mm; border-radius: 2mm;
          margin-right: 2mm; vertical-align: 1px; }
h3 { font-size: 11pt; margin: 3mm 0 1.5mm; }
p { margin: 1mm 0 2mm; }
.goal { background: #FFF8E1; border-left: 4px solid #D69E2E; padding: 2mm 3mm; margin: 0 0 3mm; font-size: 10.5pt; }
table { border-collapse: collapse; width: 100%; margin: 1mm 0 3mm; }
th, td { border: 1px solid #bbb; padding: 1.4mm 2mm; vertical-align: top; text-align: left; }
th { background: #EEF2F7; font-weight: 700; font-size: 9.5pt; }
td.c, th.c { text-align: center; }
.bank td { font-size: 9.5pt; padding: 1mm 1.6mm; }
.py { color: #666; font-size: 8pt; display: block; line-height: 1.2; font-family: 'Noto Sans', sans-serif; }
.ko { color: #444; font-size: 8.5pt; }
.blk { display: inline-block; min-width: 7mm; text-align: center; font-weight: 700; border-radius: 1.5mm; padding: 0 1.5mm;
       color: #fff; font-size: 9pt; }
.free { --c: #2B6CB0; --b: #E6F0FA; } .why { --c: #2F855A; --b: #E6F4EA; }
.act { --c: #C05621; --b: #FDEBD8; } .feel { --c: #6B46C1; --b: #EFE9FB; }
.blk.free, .blk.why, .blk.act, .blk.feel { background: var(--c); }
.card { border: 2px solid #1F3A5F; border-radius: 3mm; padding: 2mm 3mm; margin: 2mm 0 3mm; }
.card .row { display: grid; grid-template-columns: 24mm 1fr 14mm; align-items: center; gap: 2mm; padding: 1.6mm 2mm;
             margin: 1.2mm 0; border-radius: 2mm; background: var(--b); border-left: 5px solid var(--c); }
.card .row .n { font-weight: 700; color: var(--c); }
.card .row .f { font-size: 12pt; }
.card .row .f u { text-decoration: none; display: inline-block; min-width: 9mm; border-bottom: 1.5px solid var(--c);
                  color: var(--c); font-size: 9pt; font-family: 'Noto Sans KR', sans-serif; text-align: center; padding: 0 1mm; }
.card .row .e { font-size: 9.5pt; color: #444; grid-column: 2 / 3; }
.card .row .cnt { text-align: right; font-weight: 700; color: var(--c); grid-row: 1 / 3; grid-column: 3; }
.line { border-bottom: 1px solid #999; height: 8.5mm; margin: 0 0 1mm; }
.ans { display: flex; align-items: flex-end; gap: 2mm; margin-bottom: 2mm; }
.ans .line { flex: 1; margin: 0; }
.ans .cntbox { width: 16mm; height: 8mm; border: 1px solid #999; font-size: 8pt; color: #777; padding: 0.5mm 1mm;
               text-align: right; flex: none; }
.q { margin: 2mm 0 0.5mm; }
.q b { color: #1F3A5F; }
.hint { font-size: 9.5pt; color: #C05621; }
.chunks span { display: inline-block; border: 1.2px solid #888; border-radius: 1.5mm; padding: 0.4mm 2mm; margin: 0 1mm 1mm 0;
               background: #fafafa; }
.grid { margin: 1mm 0 2mm; }
.grow { display: flex; align-items: center; }
.cell { width: 8.6mm; height: 8.6mm; border: 0.6px solid #9bb3cc; margin: 0 -0.3px -0.3px 0; position: relative; flex: none; }
.cell.mark { outline: 2px solid #C53030; outline-offset: -2px; z-index: 1; }
.cell.mark::after { content: attr(data-m); position: absolute; top: -3.6mm; left: 0; right: 0; text-align: center;
                    font-size: 6.5pt; color: #C53030; font-weight: 700; }
.rl { font-size: 7pt; color: #7a8ea3; margin-left: 1.2mm; width: 6mm; }
.gap { height: 1.6mm; }
.box { border: 1px solid #bbb; border-radius: 2mm; padding: 2mm 3mm; margin: 2mm 0; }
.box.tip { background: #F7FAFC; }
.box.warn { background: #FFF5F5; border-color: #FEB2B2; }
.checks { list-style: none; padding: 0; margin: 1mm 0; columns: 2; column-gap: 6mm; font-size: 9.5pt; }
.checks li { margin: 0.6mm 0; break-inside: avoid; }
.checks li::before { content: "☐ "; font-size: 11pt; }
.small { font-size: 9pt; color: #555; }
.timer { float: right; border: 2px solid #C53030; color: #C53030; font-weight: 700; padding: 0.5mm 3mm; border-radius: 2mm; }
.flow td:first-child { width: 27mm; font-weight: 700; color: #1F3A5F; }
.flow td:nth-child(2) { width: 12mm; text-align: center; }
.board { border: 3px solid #2F4F3F; background: #F3F7F4; border-radius: 2mm; padding: 2mm 4mm; margin: 2mm 0 3mm; font-size: 10.5pt; }
.board .bt { font-size: 8.5pt; color: #2F4F3F; font-weight: 700; margin-bottom: 1mm; }
.cover h1 { font-size: 18pt; color: #1F3A5F; margin: 10mm 0 2mm; }
.cover .sub { font-size: 12pt; color: #555; margin-bottom: 6mm; }
.ladder td { text-align: center; }
.hl { background: #FFF3BF; }
.card.sm .row { padding: 0.9mm 2mm; margin: 0.8mm 0; } .card.sm .row .f { font-size: 11pt; }
.two { display: flex; gap: 3mm; } .two > table { flex: 1; }
table.tight td, table.tight th { padding: 0.8mm 2mm; font-size: 9.5pt; }
.say { color: #1F3A5F; }
"""


def font_head():
    fdir = os.environ.get("FONT_DIR")
    if fdir and os.path.isdir(fdir):
        links = []
        for fam in ("noto-sans", "noto-sans-kr", "noto-sans-sc"):
            for w in ("400", "500", "700"):
                links.append('<link rel="stylesheet" href="file://%s/%s/%s.css">' % (fdir, fam, w))
        return "\n".join(links)
    return ('<link rel="preconnect" href="https://fonts.googleapis.com">'
            '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700'
            '&family=Noto+Sans+SC:wght@400;500;700&family=Noto+Sans:wght@400;700&display=swap">')


def doc(title, body):
    return ("<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><title>%s</title>%s<style>%s</style></head>"
            "<body>%s</body></html>" % (title, font_head(), CSS, body))


def page(title, tag, inner, foot, name=True):
    nm = "<div class='name'>이름<span></span> 날짜<span style='width:22mm'></span></div>" if name else ""
    return ("<section class='page'><div class='top'><div class='t'><small>%s</small>%s</div>%s</div>%s"
            "<div class='foot'><span>HSK 3.0 4급 쓰기 70번 · 5블록으로 80자 쓰기</span><span>%s</span></div></section>"
            % (tag, title, nm, inner, foot))


def grid(n, marks=(), cols=20):
    rows = []
    for r in range(n // cols):
        cells = []
        for c in range(cols):
            i = r * cols + c + 1
            if i in marks:
                cells.append("<div class='cell mark' data-m='%d자'></div>" % i)
            else:
                cells.append("<div class='cell'></div>")
        rows.append("<div class='grow'>%s<span class='rl'>%d</span></div><div class='gap'></div>"
                    % ("".join(cells), (r + 1) * cols))
    return "<div class='grid'>%s</div>" % "".join(rows)


def bank(title, items, cols=4):
    tds = ["<td><span class='zh'>%s</span><span class='py'>%s</span><span class='ko'>%s</span></td>" % it for it in items]
    while len(tds) % cols:
        tds.append("<td></td>")
    trs = "".join("<tr>%s</tr>" % "".join(tds[i:i + cols]) for i in range(0, len(tds), cols))
    return "<table class='bank'><tr><th colspan='%d'>%s</th></tr>%s</table>" % (cols, title, trs)


def card(only=None, show_count=True, sm=False):
    rows = []
    for k, nm, cls, f, ex, why in BLOCKS:
        if only and k not in only:
            continue
        rows.append("<div class='row %s'><div class='n'>%s %s</div><div class='f zh'>%s</div>"
                    "<div class='cnt'>%s</div><div class='e'><span class='zh'>%s</span> <span class='small'>· %s</span></div></div>"
                    % (cls, "①②③④⑤"[int(k) - 1], nm, f, ("%d자" % hz(ex)) if show_count else "", ex, why))
    return "<div class='card%s'>%s</div>" % (" sm" if sm else "", "".join(rows))


def ans(n=1):
    return "".join("<div class='ans'><div class='line'></div><div class='cntbox'>자</div></div>" for _ in range(n))


def blk(k):
    cls = BLOCKS[int(k) - 1][2]
    return "<span class='blk %s'>%s</span>" % (cls, "①②③④⑤"[int(k) - 1])


TOTAL = sum(hz(s) for s in MODELS[0][1])  # 계절 모범답안 총 글자 수
B3 = hz(BLOCKS[2][4]); B15 = hz(BLOCKS[0][4]) + hz(BLOCKS[4][4]); B2 = hz(BLOCKS[1][4]); B4 = hz(BLOCKS[3][4])
assert TOTAL == B3 + B15 + B2 + B4

# ---------------------------------------------------------------- 학생용
def student():
    P = []
    # 표지 + 공식 카드 + 기록표
    rec = "".join("<td style='height:12mm'></td>" for _ in range(6))
    P.append(page("5블록으로 80자 쓰기", "학생용 연습지", """
<div class='cover'><h1 style='margin-top:2mm'>HSK 4급 쓰기 70번</h1>
<div class='sub'>주제에 맞게 80자 이상 쓰기 — 한 블록씩 쌓으면 누구나 됩니다</div></div>
<h2><span class='tag'>공식 카드</span>5블록 = 약 %d자</h2>
<p class='small'>같은 색 ①과 ⑤는 <b>공짜 블록</b>입니다. 문제에 나온 단어를 그대로 넣기만 하면 됩니다.
<u>밑줄</u> 부분만 바꾸고 나머지는 외웁니다.</p>
%s
<div class='box tip'><b>글자 수 세는 법</b> — 한자만 셉니다. 문장부호(，。、)는 세지 않아요. 목표는 <b>한자 80자 이상</b>이고, 5블록을 다 쓰면 84자 안팎이 됩니다.
<br>A = 주제 종류 (季节·菜·运动·地方…) &nbsp; B = 내가 고른 답 (春天·饺子·跑步…)</div>
<h2><span class='tag'>성장 기록표</span>내가 쓴 글자 수</h2>
<table class='ladder'><tr><th class='c'>첫날 (진단)</th><th class='c'>1차시</th><th class='c'>2차시</th><th class='c'>3차시</th>
<th class='c'>4차시</th><th class='c'>숙제</th></tr><tr>%s</tr>
<tr><td class='small'>목표 —</td><td class='small'>③ 한 문장 %d자</td><td class='small'>①③⑤ %d자</td>
<td class='small'>5블록 %d자</td><td class='small'>새 주제 80자+</td><td class='small'>새 주제 80자+</td></tr></table>
""" % (TOTAL, card(), rec, B3, B3 + B15, TOTAL), "표지"))

    # ---- 1차시 (2쪽)
    order = "".join("<div class='q'><b>%d.</b> <span class='chunks zh'>%s</span></div>%s"
                    % (i + 1, "".join("<span>%s</span>" % c for c in ch), ans()) for i, (ch, _) in enumerate(ORDER))
    P.append(page("한 문장을 길게 — ③ 활동 블록", "1차시", """
<div class='goal'>오늘의 목표: <span class='zh'>我去公园。</span>(4자) 를 <b>%d자</b> 문장으로 늘리기</div>
<h2><span class='tag'>공식</span>질문 네 개에 답하면 문장이 길어져요</h2>
%s
<table><tr><th>질문</th><th>언제?</th><th>누구와?</th><th>뭐 해요?</th><th>또 뭐 해요?</th></tr>
<tr><td>자리</td><td class='zh'>___，</td><td class='zh'>我常常和 ___ 一起</td><td class='zh'>___ ，</td><td class='zh'>有时候还会 ___ 。</td></tr></table>
<h2><span class='tag'>단어 은행</span>골라 쓰세요</h2>
%s%s%s
<h2><span class='tag'>연습 A</span>순서대로 놓아 문장을 쓰세요</h2>
%s
""" % (B3, card(only="3"), "<div class='two'>" + bank("언제", WHEN, 2) + bank("누구와", WHO, 3) + "</div>", bank("뭐 해요", DO, 4),
       bank("또 뭐 해요 (有时候还会 + )", MORE, 6), order), "1차시 · 1/2"))

    exp = "".join("<div class='q'><b>%d.</b> <span class='zh'>%s</span> &nbsp;→&nbsp; <span class='hint zh'>%s</span></div>%s"
                  % (i + 1, s, h, ans()) for i, (s, h, _) in enumerate(EXPAND))
    P.append(page("한 문장을 길게 — ③ 활동 블록", "1차시", """
<h2><span class='tag'>연습 B</span>짧은 문장을 공식으로 늘리세요 (힌트 단어 사용)</h2>
<p class='small'>쓴 다음 오른쪽 칸에 한자 수를 적으세요. 모두 24자 이상이 나와야 해요.</p>
%s
<h2><span class='tag'>연습 C</span>내가 좋아하는 계절에 하는 일을 ③ 공식으로 쓰세요</h2>
<p class='small'>원고지 한 칸에 한 글자, 문장부호도 한 칸에 씁니다. 빨간 칸까지 오면 성공!</p>
%s
<div class='box tip'><b>숙제</b> — 연습 B의 네 문장을 소리 내어 읽고 두 번씩 쓰기. ③ 공식(언제 → 我常常和 ○ 一起 → 뭐 → 有时候还会 → 또 뭐) 외우기.</div>
""" % (exp, grid(40, marks=(24,))), "1차시 · 2/2"))

    # ---- 2차시 (2쪽)
    rows = "".join("<tr><td>%s</td><td class='zh c'>%s</td><td class='zh c'>%s</td><td class='zh'>%s</td><td class='zh'>%s</td></tr>"
                   % (q, a if b else "", b, ("我最喜欢的%s是%s。" % (a, b)) if b else "", ("所以，%s是我最喜欢的%s。" % (b, a)) if b else "")
                   for q, a, b in WS2_TOPICS)
    P.append(page("공짜 블록 — ① 시작과 ⑤ 마무리", "2차시", """
<div class='goal'>오늘의 목표: 문제에 있는 단어로 <b>공짜 %d자</b>를 얻고, ①+③+⑤ = <b>%d자</b> 쓰기</div>
%s
<div class='box tip'><b>문제를 보면 A가 보여요</b> — '당신이 가장 좋아하는 <u>계절</u>을 소개하세요' → A = <span class='zh'>季节</span>.
B는 내가 고르는 답이에요 (<span class='zh'>春天</span>). ①과 ⑤는 A와 B 자리만 바꿔요.</div>
%s
<h2><span class='tag'>연습 A</span>A를 찾고, B를 골라 ①과 ⑤를 쓰세요 (첫 줄은 예시)</h2>
<table><tr><th style='width:27mm'>문제</th><th class='c' style='width:14mm'>A</th><th class='c' style='width:19mm'>B (내 답)</th>
<th>① 시작</th><th>⑤ 마무리</th></tr>%s</table>
""" % (B15, B3 + B15, card(only="15"), bank("A 단어 은행", TOPIC_A, 7), rows.replace("<td class='zh'></td>", "<td class='zh' style='height:11mm'></td>")),
        "2차시 · 1/2"))

    P.append(page("공짜 블록 — ① 시작과 ⑤ 마무리", "2차시", """
<h2><span class='tag'>연습 B</span>순서를 기억하세요: %s → %s → %s</h2>
<p>문제: <b>당신이 가장 좋아하는 계절을 소개하는 글을 쓰세요.</b></p>
<p class='small'>1차시에 쓴 ③ 문장을 가운데에 넣으세요. 빨간 칸(40자)을 넘으면 성공!</p>
%s
<h2><span class='tag'>연습 C</span>같은 방법으로 음식 주제를 써 보세요</h2>
<p>문제: <b>당신이 가장 좋아하는 음식을 소개하는 글을 쓰세요.</b> &nbsp;<span class='small'>A = 菜</span></p>
%s
<div class='box tip'><b>숙제</b> — ①③⑤ 고정 부분 외우기: <span class='zh'>我最喜欢的___是___。 / ___，我常常和___一起___，有时候还会___。 / 所以，___是我最喜欢的___。</span></div>
""" % (blk(1), blk(3), blk(5), grid(80, marks=(40,)) + "<p class='small' style='text-align:right'>글자 수: ______ 자</p>",
       grid(80, marks=(40,)) + "<p class='small' style='text-align:right'>글자 수: ______ 자</p>"), "2차시 · 2/2"))

    # ---- 3차시 (3쪽)
    why = "".join("<div class='q'><b>%d.</b> B = <span class='zh'>%s</span></div>%s" % (i + 1, b, ans()) for i, (b, _) in enumerate(WS3_WHY))
    feel = "".join("<div class='q'><b>%d.</b> 동작 = <span class='zh'>%s</span></div>%s" % (i + 1, d, ans()) for i, (d, _) in enumerate(WS3_FEEL))
    P.append(page("이유와 느낌 — ② ④ 블록", "3차시", """
<div class='goal'>오늘의 목표: 이유(②)와 느낌(④)을 더해 <b>5블록 %d자</b> 완성 — 80자 돌파!</div>
%s
%s
<h2><span class='tag'>연습 A</span>특징 두 개를 골라 ② 이유를 쓰세요</h2>
<p class='small'>예) <span class='zh'>因为春天不冷也不热，而且花很漂亮，我非常喜欢它。</span></p>
%s
""" % (TOTAL, card(only="24"), bank("특징 은행 (② 이유)", FEAT, 4), why), "3차시 · 1/3"))

    five = ("<table><tr><th style='width:22mm'>블록</th><th>내 문장</th><th class='c' style='width:14mm'>자</th></tr>"
            + "".join("<tr><td>%s %s</td><td style='height:9.5mm'></td><td></td></tr>" % (blk(k), n)
                      for k, n in (("1", "시작"), ("2", "이유"), ("3", "활동"), ("4", "느낌"), ("5", "마무리")))
            + "<tr><th colspan='2' style='text-align:right'>합계</th><td></td></tr></table>")
    P.append(page("이유와 느낌 — ② ④ 블록", "3차시", """
%s
<h2><span class='tag'>연습 B</span>③에서 쓴 동작을 가져와 ④ 느낌을 쓰세요</h2>
<p class='small'>예) <span class='zh'>散步的时候，我觉得很放松，心情也特别好。</span></p>
%s
<h2><span class='tag'>연습 C</span>5블록을 차례로 채우세요</h2>
<p>문제: <b>당신이 가장 좋아하는 계절을 소개하는 글을 쓰세요.</b></p>
%s
""" % (bank("느낌 은행 (④)", FEEL, 4), feel, five), "3차시 · 2/3"))

    P.append(page("5블록 완성하기", "3차시", """
<h2><span class='tag'>연습 C</span>앞쪽 표의 다섯 문장을 원고지에 이어서 쓰세요</h2>
<p class='small'>원고지 한 칸에 한 글자, 문장부호도 한 칸. 빨간 칸(80자)을 넘으면 성공!</p>
%s
<h2><span class='tag'>도전 (선택)</span>③ 뒤에 묘사 문장 하나를 더 넣어 다시 쓰세요</h2>
<p class='small'>예) <span class='zh'>春天的时候，公园里有很多花，非常漂亮。</span> &nbsp;(___的时候，___有很多___，非常___。)</p>
%s
<div class='box tip'><b>숙제</b> — 오늘 쓴 계절 글을 소리 내어 세 번 읽기. 5블록 고정 부분을 보지 않고 쓸 수 있게 외우기.</div>
""" % (grid(100, marks=(80,)), grid(120, marks=(80, 100))), "3차시 · 3/3"))

    # ---- 4차시 (2쪽)
    memo = ("<table><tr><th style='width:22mm'>블록</th><th>들어갈 단어만 적기 (문장 말고 단어!)</th></tr>"
            "<tr><td>%s 시작·마무리</td><td>A = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; B =</td></tr>"
            "<tr><td>%s 이유</td><td>특징1 = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 특징2 =</td></tr>"
            "<tr><td>%s 활동</td><td>언제 = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 누구 = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 뭐 = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 또 뭐 =</td></tr>"
            "<tr><td>%s 느낌</td><td>동작 = &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; 느낌 =</td></tr></table>"
            % (blk(1), blk(2), blk(3), blk(4)))
    checks = "<ul class='checks'>%s</ul>" % "".join("<li>%s</li>" % c for c in CHECK)
    P.append(page("실전 모의 — 처음 보는 주제로 80자", "4차시", """
<div class='goal'>오늘의 목표: 처음 보는 주제로 <b>12분 안에 80자 이상</b> 쓰기 &nbsp;(메모 2분 + 쓰기 10분)</div>
<span class='timer'>⏱ 12분</span>
<h2><span class='tag'>실전 1</span>둘 중 하나를 골라 쓰세요</h2>
<p>☐ 당신이 가장 좋아하는 <b>장소</b>를 소개하는 글을 80자 이상 쓰세요.<br>
☐ 당신이 가장 좋아하는 <b>명절</b>을 소개하는 글을 80자 이상 쓰세요.</p>
<h3>① 메모 (2분)</h3>%s
<h3>② 쓰기 (10분)</h3>%s
<h3>③ 짝 채점 — 짝의 글을 보고 체크하세요 &nbsp;<span class='small'>글자 수: ______ 자</span></h3>%s
""" % (memo, grid(100, marks=(80,)), checks), "4차시 · 1/2"))

    P.append(page("실전 모의 — 숙제", "4차시", """
<span class='timer'>⏱ 12분</span>
<h2><span class='tag'>실전 2 (숙제)</span>타이머를 12분에 맞추고 쓰세요</h2>
<p>☐ 당신이 가장 좋아하는 <b>운동</b>을 소개하는 글을 80자 이상 쓰세요.<br>
☐ 당신이 가장 좋아하는 <b>과일</b>을 소개하는 글을 80자 이상 쓰세요.</p>
<h3>① 메모 (2분)</h3>%s
<h3>② 쓰기 (10분)</h3>%s
<h3>③ 스스로 채점 &nbsp;<span class='small'>글자 수: ______ 자 &nbsp;·&nbsp; 걸린 시간: ______ 분</span></h3>%s
<p class='small'>다 쓰면 표지의 성장 기록표에 글자 수를 적으세요.</p>
""" % (memo, grid(100, marks=(80,)), checks), "4차시 · 2/2"))
    return doc("HSK 4급 쓰기 70번 학생용 연습지", "".join(P))


# ---------------------------------------------------------------- 교사용
def flow(rows):
    trs = "".join("<tr><td>%s</td><td>%s분</td><td>%s</td></tr>" % r for r in rows)
    return "<table class='flow'><tr><th>단계</th><th class='c'>시간</th><th>진행 (<span class='say'>파란 글씨</span>는 교사 발문)</th></tr>%s</table>" % trs


def tpage(*a):
    return page(*a, name=False)


def teacher():
    P = []
    ladder = "".join("<tr><td>%s</td><td>%s</td><td><b>%s</b></td><td>%s</td></tr>" % r for r in [
        ("진단", "자유 작성 3분", "20~30자", "표지 기록표"),
        ("1차시", "%s 활동 — 한 문장 늘리기" % blk(3), "%d자 (한 문장)" % B3, "1차시 1~2쪽"),
        ("2차시", "%s %s 공짜 블록 + %s" % (blk(1), blk(5), blk(3)), "%d자" % (B3 + B15), "2차시 1~2쪽"),
        ("3차시", "%s 이유 + %s 느낌 → 5블록" % (blk(2), blk(4)), "%d자" % TOTAL, "3차시 1~3쪽"),
        ("4차시", "새 주제로 바꿔 끼우기 · 12분 실전", "80자 이상", "4차시 1~2쪽"),
    ])
    P.append(tpage("단원 개요", "교사용 교안", """
<div class='cover'><h1 style='margin-top:2mm'>HSK 3.0 4급 쓰기 70번 — 5블록으로 80자 쓰기</h1>
<div class='sub'>4차시 × 50분 · 대상: 한두 문장(20~30자)을 쓰는 학생</div></div>
<div class='goal'><b>단원 목표</b> — 4차시가 끝나면 처음 보는 '좋아하는 ○○ 소개' 주제로 12분 안에 한자 80자 이상을 쓴다.</div>
<h2><span class='tag'>핵심 아이디어</span>새 단어가 아니라 "블록"을 하나씩 쌓는다</h2>
<p>학생들이 지금 쓰는 20~30자는 블록 하나 분량입니다. 그래서 한 번에 80자를 요구하지 않고, 한 차시에 블록 하나씩 더합니다.
①과 ⑤는 문제 단어만 바꾸는 <b>공짜 블록</b>(%d자)이라, 학생이 "벌써 반"이라고 느끼게 하는 것이 2차시의 핵심입니다.
모든 학생 자료에서 블록 색을 똑같이 써서 색으로 구조를 기억하게 합니다.</p>
%s
<h2><span class='tag'>글자 수 사다리</span>차시별 목표</h2>
<table><tr><th>차시</th><th>배우는 블록</th><th>목표 글자 수</th><th>연습지</th></tr>%s</table>
<h2><span class='tag'>운영 원칙</span>매 차시 공통</h2>
<ul style='margin:0;padding-left:5mm'>
<li><b>시작 5분 = 공식 받아쓰기.</b> 지난 차시까지의 블록 고정 부분을 빈칸 없이 쓰게 합니다. 외우는 것이 가장 큰 무기입니다.</li>
<li><b>항상 글자 수를 센다.</b> 한자만 셉니다(문장부호 제외). 3.0 채점 기준이 아직 공개되지 않아, 5블록을 모두 써서 80자를 넉넉히 넘기게 합니다(84~90자).</li>
<li><b>칭찬 기준은 "지난번보다 몇 자 늘었나".</b> 성장 기록표를 매 차시 채웁니다.</li>
<li>B(학생의 답)는 자유롭게 고르게 하되, 단어 은행 밖의 어려운 단어는 쓰지 않게 합니다.</li></ul>
""" % (B15, card(sm=True), ladder), "교안 1"))

    # 1차시
    P.append(tpage("1차시 · ③ 활동 블록 — 한 문장을 길게", "교사용 교안", """
<div class='goal'><b>목표</b> — <span class='zh'>我去公园。</span>(4자)을 공식에 넣어 %d자 문장으로 늘린다. &nbsp; <b>준비물</b> — 학생용 표지·1차시 연습지, 타이머</div>
%s
<div class='board'><div class='bt'>판서 예시 — 질문 하나에 덩어리 하나</div><div class='zh'>
我去公园。 <span class='small'>(4자)</span><br>
→ <b>每个周末</b>，我去公园。 <span class='small'>← 언제? (8자)</span><br>
→ 每个周末，<b>我常常和朋友一起</b>去公园。 <span class='small'>← 누구와? (15자)</span><br>
→ 每个周末，我常常和朋友一起去公园<b>散步</b>。 <span class='small'>← 가서 뭐 해? (17자)</span><br>
→ 每个周末，我常常和朋友一起去公园散步，<b>有时候还会拍照</b>。 <span class='small'>← 또 뭐 해? (%d자)</span></div></div>
<h3>자주 나오는 오류와 지도</h3>
<table><tr><th>학생 답</th><th>고칠 점</th></tr>
<tr><td class='zh'>常常我和朋友一起…</td><td>常常은 주어 뒤: <span class='zh'>我常常和…</span></td></tr>
<tr><td class='zh'>我和朋友去公园一起散步</td><td>一起는 동사 바로 앞: <span class='zh'>和朋友一起去…</span></td></tr>
<tr><td class='zh'>我散步在公园</td><td>장소는 동사 앞: <span class='zh'>在公园散步 / 去公园散步</span></td></tr>
<tr><td class='zh'>有时候还会 + (빈칸)</td><td>还会 뒤에는 반드시 동사: <span class='zh'>拍照, 去爬山</span></td></tr></table>
<p class='small'><b>숙제</b> — 연습 B 네 문장 낭독·두 번 쓰기, ③ 공식 암기.</p>
""" % (B3, flow([
        ("진단 쓰기", "5", "<span class='say'>\"가장 좋아하는 계절을 중국어로 3분 동안 써 보세요.\"</span> 다 쓰면 한자 수를 세어 표지 기록표 '첫날'에 적게 한다. 대부분 20~30자가 나온다."),
        ("늘리기 시범", "10", "칠판에 <span class='zh'>我去公园。</span> → 질문 4개를 하나씩 던지며 덩어리를 붙인다(아래 판서). <span class='say'>\"4자가 %d자가 됐어요. 새 단어는 하나도 없죠?\"</span>" % B3),
        ("공식·단어 은행", "5", "연습지 1쪽 ③ 공식 확인. 단어 은행을 함께 읽고(병음), 뜻을 묻는다."),
        ("연습 A 어순", "8", "덩어리 순서 맞추기 3문항. 짝과 답 비교 후 한 명씩 읽기. 어순: 언제 → 我常常 → 和 ○ 一起 → 동사."),
        ("연습 B 늘리기", "12", "힌트 단어로 4문항. 오른쪽 칸에 글자 수. <span class='say'>\"24자 넘은 사람 손!\"</span>"),
        ("연습 C 내 문장", "7", "자기 계절에 하는 일을 원고지에. 빨간 칸(24자)까지 오면 성공."),
        ("정리", "3", "가장 긴 문장 두세 개 발표. 기록표 1차시 칸 기록. 숙제 안내."),
    ]), B3), "교안 2"))

    # 2차시
    P.append(tpage("2차시 · ① ⑤ 공짜 블록", "교사용 교안", """
<div class='goal'><b>목표</b> — 문제 문장에서 A를 찾아 ①⑤(공짜 %d자)를 쓰고, ①+③+⑤ = %d자 글을 완성한다.</div>
%s
<div class='board'><div class='bt'>판서 예시 — 문제 안에 답이 있다</div>
당신이 가장 좋아하는 <b>계절</b>을 소개하세요. &nbsp;→ A = <span class='zh'>季节</span>, B = <span class='zh'>春天</span> (내가 고름)<br>
<span class='zh'>%s 我最喜欢的<b>季节</b>是<b>春天</b>。 (10자)</span><br>
<span class='zh'>%s 所以，<b>春天</b>是我最喜欢的<b>季节</b>。 (12자)</span><br>
<span class='say'>→ "문제만 보고도 22자! 지난 시간 ③ 문장(24자)을 가운데 넣으면 벌써 46자예요."</span></div>
<h3>자주 나오는 오류와 지도</h3>
<table><tr><th>학생 답</th><th>고칠 점</th></tr>
<tr><td class='zh'>我最喜欢季节是春天。</td><td>的 빠짐: <span class='zh'>我最喜欢<b>的</b>季节</span></td></tr>
<tr><td class='zh'>所以，我最喜欢的春天是季节。</td><td>⑤는 B가 앞: <span class='zh'>所以，春天是我最喜欢的季节。</span></td></tr>
<tr><td>A를 한국어 그대로 찾지 못함</td><td>A 단어 은행(季节·菜·运动·地方·节日·水果·颜色)을 표로 외우게 한다</td></tr></table>
<p class='small'><b>숙제</b> — ①③⑤ 고정 부분 암기. 연습 C(음식) 마무리.</p>
""" % (B15, B3 + B15, flow([
        ("숙제 확인·받아쓰기", "5", "③ 공식 받아쓰기: <span class='zh'>___，我常常和___一起___，有时候还会___。</span>"),
        ("공짜 블록 설명", "8", "문제 문장에 밑줄 긋기 → A 찾기 (판서). ①과 ⑤가 같은 색인 이유: <span class='say'>\"A와 B 자리만 바꾸면 끝.\"</span>"),
        ("연습 A", "12", "6개 주제로 ①⑤ 쓰기. 첫 줄은 함께. 과일·색깔은 ①⑤만 연습하는 용도."),
        ("연습 B", "13", "계절 글 ①→③→⑤ 순서로 원고지에. 빨간 칸(40자)을 넘기면 성공. 대부분 46자 안팎."),
        ("연습 C", "8", "음식 주제(A = 菜)로 같은 작업. 끝나지 않으면 숙제."),
        ("정리", "4", "<span class='say'>\"첫날 몇 자였죠? 오늘은?\"</span> 기록표 2차시 칸 기록."),
    ]), blk(1), blk(5)), "교안 3"))

    # 3차시
    P.append(tpage("3차시 · ② 이유 + ④ 느낌 → 80자 돌파", "교사용 교안", """
<div class='goal'><b>목표</b> — ②(약 %d자)와 ④(약 %d자)를 더해 5블록 %d자 글을 처음으로 완성한다.</div>
%s
<div class='board'><div class='bt'>판서 예시 — 두 블록 공식</div><div class='zh'>
%s 因为 <b>B</b> + 특징1，而且 + 특징2，我非常喜欢它。<br>
&nbsp;&nbsp;&nbsp;因为春天不冷也不热，而且花很漂亮，我非常喜欢它。 <span class='small'>(%d자)</span><br>
%s <b>동작</b>的时候，我觉得 + 느낌，心情也特别好。<br>
&nbsp;&nbsp;&nbsp;散步的时候，我觉得很放松，心情也特别好。 <span class='small'>(%d자)</span></div>
<span class='say'>④의 동작은 ③에서 쓴 동작을 그대로 가져온다 → 새로 생각할 것이 없다.</span></div>
<h3>자주 나오는 오류와 지도</h3>
<table><tr><th>학생 답</th><th>고칠 점</th></tr>
<tr><td class='zh'>因为春天漂亮…</td><td>형용사 앞 很: <span class='zh'>花很漂亮</span> (특징 은행 그대로 쓰게)</td></tr>
<tr><td class='zh'>我非常喜欢他。</td><td>사물은 它(tā). 사람이 아니면 他 ✗</td></tr>
<tr><td class='zh'>的时候散步，…</td><td>동작이 的时候 앞: <span class='zh'>散步的时候</span></td></tr>
<tr><td>②를 한 가지 특징으로만 씀</td><td>而且 + 두 번째 특징까지 써야 글자 수가 확보됨</td></tr></table>
<p class='small'><b>숙제</b> — 계절 글 세 번 낭독, 5블록 고정 부분 암기. <b>심화</b>(빠른 학생): ③ 뒤에 <span class='zh'>春天的时候，公园里有很多花，非常漂亮。</span> 같은 묘사 한 문장 추가.</p>
""" % (B2, B4, TOTAL, flow([
        ("받아쓰기", "5", "①③⑤ 공식 받아쓰기."),
        ("② 이유", "12", "판서 → 특징 은행 함께 읽기 → 연습 A 4문항. <span class='say'>\"좋은 점 두 개, 而且로 연결!\"</span>"),
        ("④ 느낌", "8", "③의 동작을 가져와 的时候 앞에 놓기 → 느낌 은행 → 연습 B 4문항."),
        ("5블록 완성", "18", "연습지 2쪽 표에 블록별로 쓰고 자 수 → 원고지에 이어 쓰기. 빨간 칸(80자) 통과 확인."),
        ("정리", "7", "80자 넘은 학생 박수. 전원 기록표 기록. 아직 못 넘은 학생은 어느 블록이 빠졌는지 함께 확인."),
    ]), blk(2), hz(WS3_WHY[0][1]), blk(4), hz(WS3_FEEL[0][1])), "교안 4"))

    # 4차시
    P.append(tpage("4차시 · 주제 바꿔 끼우기 + 12분 실전", "교사용 교안", """
<div class='goal'><b>목표</b> — 처음 보는 주제로 메모 2분 + 쓰기 10분 안에 80자 이상을 쓴다.</div>
%s
<div class='board'><div class='bt'>판서 예시 — 계절 → 장소, 바뀌는 곳은 단어뿐</div><div class='zh'>
我最喜欢的<b>季节</b>是<b>春天</b>。 → 我最喜欢的<b>地方</b>是<b>咖啡馆</b>。<br>
因为<b>春天不冷也不热</b>，而且<b>花很漂亮</b>… → 因为<b>咖啡馆很安静</b>，而且<b>咖啡很好喝</b>…<br>
…一起<b>去公园散步</b>，有时候还会<b>拍照</b>。 → …一起<b>去咖啡馆聊天</b>，有时候还会<b>看书</b>。</div></div>
<h3>짝 채점 방법</h3>
<p>교환 → 한자 수 세기(연필로 10자마다 점) → 체크리스트 8개 표시 → 글쓴이에게 돌려주며 고칠 곳 한 가지만 말하기.
교사는 공통 오류 2~3개만 칠판에 모아 마지막에 짚습니다.</p>
<div class='box warn'><b>시험 형식에 따라 연습 방법을 나눕니다.</b> IBT(컴퓨터)는 병음으로 입력해 한자를 고르므로, 4차시 숙제를 중국어 입력기로 타이핑해 보게 합니다(ü는 v). PBT(종이)는 원고지 손글씨 그대로 연습합니다. 학생별 접수 형식을 미리 확인하세요.</div>
<p class='small'><b>숙제</b> — 실전 2를 집에서 타이머 12분으로. 다음 단원 예고: '경험 쓰기'(去年…，我…了).</p>
""" % flow([
        ("받아쓰기", "5", "5블록 고정 부분 전체 받아쓰기 (보지 않고)."),
        ("바꿔 끼우기 시범", "8", "계절 답안을 장소 답안으로 바꾸며 바뀐 단어에만 동그라미 (판서)."),
        ("실전 1", "14", "주제 선택 → 메모 2분(단어만) → 원고지 10분. 교사가 시간을 큰 소리로 알림: <span class='say'>\"5분 남았어요, ④까지 왔나요?\"</span>"),
        ("짝 채점", "10", "아래 방법대로 짝과 교환해 채점."),
        ("피드백·정리", "13", "공통 오류 피드백 → 잘 쓴 글 한 편 낭독 → 성장 기록표(첫날 vs 오늘) 비교 → 실전 2 숙제 안내."),
    ]), "교안 5"))

    # 정답·모범답안
    a1 = "".join("<tr><td class='c'>%d</td><td class='zh'>%s</td><td class='c'>%d</td></tr>" % (i + 1, a, hz(a)) for i, (_, a) in enumerate(ORDER))
    a2 = "".join("<tr><td class='c'>%d</td><td class='zh'>%s</td><td class='c'>%d</td></tr>" % (i + 1, a, hz(a)) for i, (_, _, a) in enumerate(EXPAND))
    a3 = "".join("<tr><td class='c'>%d</td><td class='zh'>%s</td><td class='c'>%d</td></tr>" % (i + 1, a, hz(a)) for i, (_, a) in enumerate(WS3_WHY))
    a4 = "".join("<tr><td class='c'>%d</td><td class='zh'>%s</td><td class='c'>%d</td></tr>" % (i + 1, a, hz(a)) for i, (_, a) in enumerate(WS3_FEEL))
    hd = "<tr><th class='c' style='width:8mm'>번</th><th>예시 답</th><th class='c' style='width:12mm'>자</th></tr>"
    P.append(tpage("정답 예시 — 연습 문제", "교사용 교안", """
<p class='small'>②④는 학생이 고른 특징·느낌에 따라 답이 달라집니다. 아래는 예시입니다. 글자 수는 한자만 센 수입니다.</p>
<h3>1차시 연습 A — 어순</h3><table class='tight'>%s%s</table>
<h3>1차시 연습 B — 문장 늘리기</h3><table class='tight'>%s%s</table>
<h3>2차시 연습 A — ① ⑤</h3>
<table class='tight'><tr><th>A</th><th>① 예시</th><th>⑤ 예시</th></tr>
<tr><td class='zh'>菜</td><td class='zh'>我最喜欢的菜是饺子。</td><td class='zh'>所以，饺子是我最喜欢的菜。</td></tr>
<tr><td class='zh'>运动</td><td class='zh'>我最喜欢的运动是跑步。</td><td class='zh'>所以，跑步是我最喜欢的运动。</td></tr>
<tr><td class='zh'>地方</td><td class='zh'>我最喜欢的地方是咖啡馆。</td><td class='zh'>所以，咖啡馆是我最喜欢的地方。</td></tr>
<tr><td class='zh'>水果</td><td class='zh'>我最喜欢的水果是苹果。</td><td class='zh'>所以，苹果是我最喜欢的水果。</td></tr>
<tr><td class='zh'>颜色</td><td class='zh'>我最喜欢的颜色是蓝色。</td><td class='zh'>所以，蓝色是我最喜欢的颜色。</td></tr></table>
<h3>3차시 연습 A — ② 이유</h3><table class='tight'>%s%s</table>
<h3>3차시 연습 B — ④ 느낌</h3><table class='tight'>%s%s</table>
""" % (hd, a1, hd, a2, hd, a3, hd, a4), "교안 6"))

    mrows = ""
    for t, ss in MODELS:
        mrows += "<tr><td>%s</td><td class='zh'>%s</td><td class='c'><b>%d</b></td></tr>" % (
            t, "".join("<span style='background:var(--b)' class='%s'>%s</span>" % (BLOCKS[i][2], s) for i, s in enumerate(ss)),
            sum(hz(s) for s in ss))
    P.append(tpage("5블록 모범답안 — 주제별", "교사용 교안", """
<p>모두 같은 5블록 공식에 단어만 바꾼 답안입니다. 블록 색은 학생 자료와 같습니다. 3차시 연습 C와 4차시 실전의 채점 기준으로 씁니다.</p>
<table><tr><th style='width:26mm'>주제</th><th>답안 (%s %s %s %s %s)</th><th class='c' style='width:12mm'>자</th></tr>%s</table>
<h2><span class='tag'>간이 채점표</span>짝 채점·교사 확인용</h2>
<table><tr><th>항목</th><th>기준</th><th class='c'>점</th></tr>
<tr><td>분량</td><td>한자 80자 이상 2 · 60~79자 1 · 59자 이하 0</td><td class='c'>/2</td></tr>
<tr><td>주제</td><td>①에 문제의 A가 있고 ⑤로 마무리 2 · 둘 중 하나 1</td><td class='c'>/2</td></tr>
<tr><td>구조</td><td>5블록 모두 있음 2 · 3~4블록 1</td><td class='c'>/2</td></tr>
<tr><td>문법</td><td>체크리스트 오류 0~1개 2 · 2~3개 1 · 4개 이상 0</td><td class='c'>/2</td></tr>
<tr><td>시간</td><td>12분 안에 완성 2 · 15분 안에 1</td><td class='c'>/2</td></tr></table>
<p class='small'>HSK 3.0 4급 쓰기의 공식 채점 기준과, 글자 수에 문장부호가 들어가는지는 2026년 12월 5일 현재 공개되지 않았습니다.
이 채점표는 수업용 기준이며, 공식 기준이 발표되면 분량·항목을 맞춰 고칩니다.</p>
""" % (blk(1), blk(2), blk(3), blk(4), blk(5), mrows), "교안 7"))
    return doc("HSK 4급 쓰기 70번 교사용 교안", "".join(P))


def main():
    out = {"student.html": student(), "teacher.html": teacher()}
    for fn, html in out.items():
        with open(os.path.join(HERE, fn), "w", encoding="utf-8") as f:
            f.write(html)
        print("wrote", fn)
    # PDF는 render.js (Node Playwright)로 만듭니다.


if __name__ == "__main__":
    main()
