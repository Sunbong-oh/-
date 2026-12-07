---
name: shorts-video-maker
description: 주제나 글, 자료를 받아 AI 음성 내레이션과 자막이 들어간 세로(9:16) 슬라이드 영상(mp4)을 만든다. 대본 작성 → HyperFrames(HTML+GSAP) 장면 애니메이션 → TTS 음성 → 단어 단위 자막 싱크 → 렌더링까지 한 번에 처리한다. "영상 만들어줘", "쇼츠 만들어줘", "릴스", "틱톡 영상", "숏폼", "유튜브 쇼츠", "카드뉴스를 영상으로", "이 글을 영상으로", "내레이션 영상", "슬라이드 영상", "홍보 영상", "설명 영상" 같은 요청이면, 형식을 따로 말하지 않아도 이 스킬을 쓴다. 블로그 글·보고서·뉴스·공지·제품 소개·학습 내용을 짧은 영상으로 바꾸는 요청에도 쓴다. 단, 이미 있는 영상의 편집(자르기·인코딩 변환만)이나 실사 촬영 영상 생성은 범위가 아니다.
---

# 쇼츠 영상 만들기

주제나 원문을 받아 **1080×1920 세로 영상**(유튜브 쇼츠·인스타 릴스·틱톡용)을 만든다. 장면마다 큰 제목과 카드형 본문, AI 음성 내레이션, 음성에 맞춘 자막이 들어간다.

핵심은 **대본(storyboard.json)을 잘 쓰는 것**이다. 대본을 받으면 `scripts/build_hyperframes.py`가 장면을 HyperFrames 프로젝트(HTML+GSAP)로 만들고 렌더링한다. 강조 단어는 내레이션이 그 단어를 말하는 순간 튀어나오고, 카드·숫자·사진이 음성에 맞춰 움직인다. 화면 디자인·음성·자막 타이밍·애니메이션은 스크립트가 처리하므로, 공을 들일 곳은 무엇을 어떤 순서로 말하고 보여줄지다.

렌더러는 두 개다:
- **`scripts/build_hyperframes.py` (기본)** — HyperFrames로 렌더링. 단어 타이밍에 맞춘 모션, 켄 번스 사진, 숫자 카운트업, 카드 슬라이드.
- **`scripts/make_video.py` (예비)** — Pillow+ffmpeg로 정지 화면 슬라이드를 합성. Node 22 이상이나 HyperFrames를 쓸 수 없는 환경에서만 쓴다. 같은 storyboard.json을 그대로 읽는다.

## 준비물

```bash
pip install pillow edge-tts gTTS   # edge-tts: 자연스러운 한국어 음성(기본), gTTS: 예비
ffmpeg -version                    # 없으면 설치 (apt install ffmpeg / brew install ffmpeg)
node --version                     # 22 이상 필요 (HyperFrames)
npm install -g hyperframes         # 선택: 없으면 스크립트가 npx로 정해진 버전을 받아 쓴다
```

- 본고딕(Noto Sans KR) 폰트는 처음 실행할 때 `~/.cache/shorts-video-maker/fonts/`에 자동으로 내려받고, HyperFrames 프로젝트의 `assets/`에 복사해 `@font-face`로 넣는다.
- HyperFrames는 렌더링에 헤드리스 Chrome을 쓴다. 처음 실행할 때 브라우저를 내려받을 수 있다.
- HyperFrames CLI는 기본으로 익명 사용 통계를 보낸다. 끄려면 `npx hyperframes telemetry disable`.

## 작업 순서

### 1. 요청 파악 (질문은 최소로)

주제만 받아도 바로 만들 수 있게 기본값을 정해 두었다. 정말 모르는 것만 묻고, 나머지는 기본값으로 진행하고 결과에서 알려준다.

- **길이**: 기본 30~45초 (장면 5~7개). 쇼츠는 60초를 넘기지 않는다.
- **테마**: 내용에 맞게 고른다 — 일반 정보·팁 `dark`, 깔끔한 설명 `light`, 비즈니스·뉴스 `navy`, 아이·교육·감성 `pastel`, 건강·환경 `mint`, **주식·투자·금융 내용은 `kb`**.
- **목소리**: 기본 `ko-KR-SunHiNeural`(여성). 차분한 톤을 원하면 `ko-KR-InJoonNeural`(남성).
- **사진**: 사용자가 준 사진이 있으면 장면마다 한 장씩 `image_mode: "full"` 또는 `bg`로 화면 전체에 깐다. 천천히 확대·축소되어 정지 사진도 영상처럼 보인다. 가로 사진은 가운데 부분만 세로로 잘리므로, 중요한 피사체가 가장자리에 있는 사진은 `image_mode: "card"`로 통째로 보여준다. 사진 위쪽에 글씨·간판이 있으면 제목과 겹치니 미리보기에서 확인하고, 겹치면 `text_top`으로 제목을 아래로 내리거나, `photo_position`으로 잘리는 위치를 옮기거나, `dim`을 올린다. 홍보 영상의 연락처·전화번호는 `tts_text`에 "공육사, 칠일일, 구공공삼"처럼 끊어 읽게 쓴다.
- 사진이 없으면 사진 없이 타이포그래피 장면만으로 충분히 만들 수 있다. 인터넷에서 아무 이미지나 가져다 쓰지 않는다(저작권).

### 2. 대본 쓰기 → `storyboard.json`

형식은 `references/storyboard.md`에 전부 있다. 처음 쓸 때 한 번 읽는다.

좋은 쇼츠 대본의 원칙과 그 이유:

- **첫 장면(title)은 2~3초 안에 "왜 봐야 하는지"를 말한다.** 쇼츠는 첫 2초에 넘겨버리므로 결론·숫자·질문으로 시작한다. ("아침 5분이 하루를 바꿉니다" O / "안녕하세요, 오늘은 ~에 대해 알아보겠습니다" X)
- **한 장면 = 한 메시지.** 내레이션은 1~3문장. 화면 글자는 내레이션의 요약(키워드)이고, 내레이션을 그대로 옮기지 않는다 — 자막이 이미 내레이션을 보여주므로 화면까지 같으면 정보가 중복된다.
- **분량 감각**: 한국어 내레이션은 초당 약 6~7자. 40초 영상이면 내레이션 전체 250~280자 정도.
- **화면 글자는 짧게.** headline 14자 안팎, bullet 항목 16자 안팎, stat의 value는 6자 이하. 길면 글자가 작아지거나 잘린다.
- **강조는 `**...**`** 로 한두 군데만. 다 강조하면 아무것도 강조되지 않는다.
- **숫자·영어 약어는 `tts_text`로 발음을 잡아준다.** TTS는 "PER 8.2배", "3Q26", "1/3" 같은 표기를 엉뚱하게 읽는다. 자막엔 원래 표기를 두고 `tts_text`에 읽는 대로 쓴다.
- **영어 단어를 제대로 들려줘야 하면 `<en>...</en>`으로 감싼다.** 그 부분만 영어 원어민 목소리가 읽는다. 영어 학습 영상에서 한국어 목소리가 "애플"이라고 읽으면 학습 효과가 없기 때문이다.
- **마지막 장면(outro)은 행동 유도**: 저장·팔로우·댓글 등 한 가지.
- 이모지는 화면에서 자동으로 빠진다(폰트 미지원). 꾸밈은 강조색으로 한다.

### 3. 장면 미리보기 (영상 만들기 전)

```bash
python <skill-dir>/scripts/build_hyperframes.py storyboard.json -o out --frames-only
```

음성 합성, HyperFrames 프로젝트 생성, `hyperframes check`(레이아웃·대비·안전 영역 검사), 장면별 정지 화면 촬영까지 하고 영상 렌더링은 건너뛴다. 1분 안팎이 걸린다.

- `out/frames/scene_XX.png`를 직접 열어 본다. 각 장면이 끝나기 직전 모습이라 모든 요소가 다 나온 상태다. 글자 잘림, 겹침, 사진 속 글씨와 제목이 겹치는지 확인한다.
- `out/report.json`의 `check_ok`와 `check_issues`를 본다. `content_overlap`·`text_box_overflow`·`outside_safe_zone`이 있으면 문구를 줄이거나 `text_top`·`photo_position`·`dim`을 조정해 다시 돌린다. 자막이 사라지는 순간에 잡힌 `contrast` 경고 한두 개는 무시해도 된다.
- 렌더링은 3분 안팎 걸리므로 여기서 고치는 게 훨씬 빠르다.

### 4. 영상 만들기

```bash
python <skill-dir>/scripts/build_hyperframes.py storyboard.json -o out
```

- `--quality draft`: 빠른 저화질 렌더링 (수정 반복 중일 때). 기본은 `looks`
- `--no-tts`: 음성 없이 자막만
- **종료 코드 3**: Node 22 이상이나 HyperFrames를 쓸 수 없다는 뜻이다. 같은 storyboard.json으로 예비 렌더러를 돌리고, 사용자에게 애니메이션 없는 슬라이드 방식으로 만들었다고 알린다:
  `python <skill-dir>/scripts/make_video.py storyboard.json -o out` (미리보기는 `--frames-only`, 빠른 인코딩은 `--preview`)

결과물(`out/`):
- `video.mp4` — 최종 영상 (1080×1920, 30fps, H.264/AAC, 음량 -14 LUFS로 맞춤)
- `captions.srt` — 자막 파일 (플랫폼에 따로 올릴 때)
- `thumbnail.png` — 표지 (`thumbnail_scene` 장면)
- `frames/` — 장면별 정지 화면
- `project/` — HyperFrames 프로젝트 (`index.html`, `compositions/sNN.html`, `assets/`). 장면 하나의 움직임만 손보고 싶으면 이 HTML을 고치고 `npx hyperframes render` 로 다시 렌더링할 수 있다. 단, storyboard.json으로 다시 빌드하면 덮어쓴다.
- `report.json` — 렌더러, 음성 엔진, 자막 타이밍 방식, 장면별 길이, check 결과, 경고

### 5. 확인 후 전달

1. `report.json`의 `renderer`, `tts_engine`, `caption_timing`을 확인한다. `renderer`가 `make_video`(예비)면 애니메이션이 없는 버전임을 알린다. `edge`가 아니라 `gtts`나 `none`이면 사용자에게 알린다 — 네트워크 환경(회사망, 클라우드 등)에 따라 edge-tts가 막힐 수 있고, gTTS는 음질이 다소 기계적이며, `none`이면 무음이다.
2. 영상 중간 프레임 한두 장을 뽑아 자막이 제대로 붙었는지 본다:
   `ffmpeg -ss 10 -i out/video.mp4 -frames:v 1 check.png`
3. 사용자에게 `video.mp4`를 전달하고 함께 알려준다:
   - 영상 길이, 장면 수, 사용한 테마·목소리
   - 업로드용 **제목 1개 + 설명 2~3줄 + 해시태그 5개** 제안
   - 바꿀 수 있는 것 (목소리, 테마, 속도, 특정 장면 문구) — 수정 요청이 오면 storyboard.json만 고쳐서 다시 돌린다.

## 주식·투자 내용일 때

- `theme: "kb"` (KB 노랑 #F2A900, 진회색 #3D3A35, 베이지 #FAF8F3, 본고딕)를 쓴다.
- 실적은 **연도와 분기를 함께** 쓴다("2025년 3분기"). "3분기"만 쓰면 보는 사람이 올해 숫자로 오해한다. 받은 숫자의 기간이 불분명하면 확인해서 밝힌다.
- 증감 숫자는 `stat` 장면으로 보여주면 `kb` 테마가 상승은 빨강, 하락은 파랑으로 자동 표시한다.
- 숫자는 회사 공시 기준으로 쓰고, 해당 장면에 `source`("출처: OO 분기보고서(2026.11.14)" 식)를 넣는다. 확인하지 못한 숫자는 만들어내지 말고, 사용자에게 받거나 "예시"라고 분명히 표시한다.
- 마지막 장면에 `disclaimer`로 고지사항을 넣는다. 예: "본 영상은 정보 제공 목적이며 투자 권유가 아닙니다. 투자 판단의 책임은 투자자 본인에게 있습니다."
- 종목명·수치는 `tts_text`로 발음을 꼭 확인한다 (예: "SK하이닉스" → "에스케이 하이닉스", "+3.2%" → "삼 점 이 퍼센트 상승").

## 문제 해결

- **edge-tts 실패**: 스크립트가 프록시(`HTTPS_PROXY`)와 시스템 인증서(`SSL_CERT_FILE`)를 자동으로 edge-tts에 넘겨주므로 회사망·클라우드에서도 대개 동작한다. 그래도 안 되면 자동으로 gTTS로 넘어간다. 둘 다 안 되면 무음+자막 영상이 나오고 `warnings`에 이유가 남는다.
- **폰트 다운로드 실패**: 시스템 한글 폰트로 대신하고 경고를 남긴다. 본고딕이 꼭 필요하면 `NotoSansKR-400/700/900.ttf`를 `<skill-dir>/assets/fonts/`에 넣는다.
- **HyperFrames 렌더링 실패**: `report.json`의 `warnings`와 출력 끝부분을 본다. 프로젝트는 `out/project/`에 남아 있으므로 `npx hyperframes check out/project --json`으로 원인을 볼 수 있다. Chrome 다운로드가 막힌 환경이면 `make_video.py`로 넘어간다.
- **ffmpeg 오류**: 메시지 끝부분이 출력된다. 대개 이미지 경로 오타이거나 손상된 이미지다.
- **다른 비율이 필요할 때** (가로 16:9 등): 두 스크립트 모두 세로 전용이다. 사용자에게 알린다. 가로 영상이 꼭 필요하면 `hyperframes` 스킬로 직접 만든다.
