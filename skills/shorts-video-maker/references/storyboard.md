# storyboard.json 형식

`scripts/make_video.py`가 읽는 대본 파일입니다. 이미지 경로는 storyboard.json이 있는 폴더 기준 상대경로나 절대경로로 씁니다.

## 최상위 필드

| 필드 | 기본값 | 설명 |
|---|---|---|
| `title` | — | 영상 제목 (화면에는 안 나옴, 기록용) |
| `theme` | `dark` | `dark` · `light` · `kb` · `navy` · `pastel` · `mint` |
| `theme_overrides` | — | 색 일부만 바꿀 때. 예: `{"accent": "#00A86B"}`. 키: `bg`(2색 배열), `text`, `sub`, `accent`, `card`, `muted`, `accent_text` |
| `brand` | — | 왼쪽 위 작은 라벨 (채널명, 시리즈명). 짧게, 8자 안팎 |
| `source` | — | 모든 장면 하단에 넣을 출처. 장면마다 다르면 장면의 `source`를 쓰기 |
| `voice` | `{"engine":"auto"}` | 아래 "음성" 참고 |
| `bgm` | — | 배경음악 파일 경로 (사용자가 준 파일, 또는 저작권 문제 없는 파일만) |
| `bgm_volume` | `0.12` | 배경음악 크기. 0.08~0.15 권장 |
| `motion` | `true` | 사진 배경 장면에 천천히 확대/축소 효과 |
| `thumbnail_scene` | `1` | `thumbnail.png`로 쓸 장면 번호 (사진·캐릭터가 있는 장면이 더 눈길을 끌면 그 번호) |
| `scenes` | — | 장면 배열 (필수) |

### 음성 (`voice`)

```json
{"engine": "auto", "name": "ko-KR-SunHiNeural", "rate": "+8%", "voices": {"en": "en-US-AnaNeural"}}
```

- `engine`: `auto`(edge → gTTS 순서로 시도), `edge`, `gtts`, `none`(무음+자막)
- `name`: edge-tts 목소리. 한국어: `ko-KR-SunHiNeural`(여성, 밝음), `ko-KR-InJoonNeural`(남성, 차분), `ko-KR-HyunsuMultilingualNeural`(남성). 영어: `en-US-AriaNeural`, `en-US-GuyNeural` 등
- `rate`: edge 말하기 속도. 쇼츠는 `+5%`~`+15%`가 자연스러움
- `pitch`: 음높이. 예: `+8Hz` (아이용으로 살짝 밝게)
- `voices`: 다른 언어 구간에 쓸 목소리. 기본 `en`: `en-US-AnaNeural`(아이 목소리), 어른 목소리는 `en-US-AriaNeural`(여)·`en-US-GuyNeural`(남)
- `lang`, `gtts_speed`: 기본 언어 코드와 gTTS 재생 속도 배수 (gTTS 한국어는 느려서 1.25배 기본)

### 다른 언어 섞기: `<en>...</en>`

내레이션 안에서 `<en>apple</en>`처럼 감싼 부분은 영어 목소리가 읽는다. 한국어 목소리가 영어 단어를 읽으면 한국식 발음이 되므로, 영어 단어·문장을 정확히 들려줘야 하는 영상(영어 학습, 외국 브랜드명 등)에는 꼭 쓴다. 자막에는 태그 없이 `apple`로 나온다. `ja`, `zh`도 같은 방식.

```json
{"narration": "사과는 영어로 <en>Apple</en>! 따라 해 볼까요? <en>Apple!</en>"}
```

## 장면 공통 필드

| 필드 | 설명 |
|---|---|
| `type` | `title` · `bullets` · `stat` · `compare` · `image` · `quote` · `text` · `outro` |
| `narration` | 읽어줄 문장이자 자막. `**강조**`로 감싸면 자막에서 강조색 |
| `tts_text` | 발음만 따로 지정할 때 (자막은 `narration` 그대로). 예: 자막 `PER 8.2배`, 발음 `퍼 팔 점 이 배` |
| `headline` | 장면 상단 큰 제목. `**강조**` 지원. 한 줄 14자 안팎이 보기 좋음 |
| `source` | 이 장면 하단 출처 |
| `disclaimer` | 하단 중앙 작은 글씨 (고지사항 등) |
| `bg` | 배경 사진 경로. 위(제목 영역)·아래만 어둡게 깔리고 가운데는 밝게 남으며, 글자는 흰색 |
| `dim` | 사진 전체를 더 어둡게 (0~1, 기본 0.25). 글자가 많은 마지막 장면·연락처 장면은 0.5 안팎 |
| `min_duration` | 이 장면 최소 길이(초) |
| `captions` | `false`면 이 장면 자막 숨김 |

장면 길이는 내레이션 음성 길이 + 앞뒤 여백(0.25초/0.45초)으로 자동 결정됩니다.

자막 타이밍: edge-tts를 쓰면 단어별 실제 발음 시점에 맞춘다(`report.json`의 `caption_timing: word-level`). `tts_text`로 발음을 바꿔 자막과 글자가 크게 다르면 그 장면만 글자 수 비례로 나눈다(`proportional`). 그래도 대부분 자연스럽지만, 긴 숫자 발음을 `tts_text`로 바꾼 장면은 내레이션을 짧게 끊어 쓰면 싱크가 더 정확해진다.

## 장면 종류별 필드

**title** — 첫 장면(훅). `kicker`(제목 위 작은 문구), `headline`, `sub`
```json
{"type":"title","kicker":"30초 요약","headline":"아침 **5분**이 하루를 바꾼다","sub":"과학이 말하는 루틴 3가지","narration":"..."}
```

**bullets** — 번호 카드 2~4개. 항목당 한 줄(16자 안팎)이 가장 깔끔
```json
{"type":"bullets","headline":"바로 따라 하는 3가지","bullets":["**물 한 잔**","햇빛 2분","할 일 3개 적기"],"narration":"..."}
```

**stat** — 큰 숫자 하나. `value`(6자 이하일 때 가장 큼), `label`, `trend`(`up`: 빨강 / `down`: 파랑, 한국 증시 관례). `kb` 테마에서는 `+`/`-` 부호로 자동 판단
```json
{"type":"stat","headline":"3분기 영업이익","value":"+32%","label":"전년 대비 **역대 최대**","source":"출처: 회사 공시(2026.10.30)","narration":"..."}
```

**compare** — 좌우 비교. 오른쪽이 강조색
```json
{"type":"compare","headline":"이렇게 바꿔보세요","left":{"title":"BEFORE","items":["알람 끄고 SNS"]},"right":{"title":"AFTER","items":["물 한 잔"]},"narration":"..."}
```

**image** — 사진 장면. `image`, `image_mode`(`card`: 가운데 둥근 카드 / `full`: 화면 전체 배경), `text`(사진 아래 설명)
```json
{"type":"image","headline":"현장 사진","image":"photos/site.jpg","image_mode":"card","text":"2026년 11월 준공","narration":"..."}
```

**quote** — 인용문. `quote`, `by`

**text** — 짧은 본문. `body` (최대 8줄)

**outro** — 마지막 장면. `headline`, `sub`, `cta`(버튼 모양 문구)
```json
{"type":"outro","headline":"내일부터 **딱 5분**","sub":"도움이 됐다면 저장","cta":"팔로우하고 더 보기","narration":"..."}
```

## 화면 배치 (1080×1920)

- 위쪽 0~14px: 진행 막대 (영상 전체 진행률)
- 170px: 브랜드 라벨 / 장면 번호
- 330px~: 제목 → 본문(카드, 숫자, 사진)
- 1330px 부근: 자막 (가로 860px 안, 오른쪽 버튼 영역 피함)
- 1560px: 고지사항, 1752px: 출처
- 맨 아래 ~170px는 쇼츠·릴스 앱 UI가 덮으므로 중요한 내용을 두지 않음

## 글자에 관해

- 이모지는 화면에서 자동으로 빠집니다(폰트가 그리지 못해 네모로 나오기 때문). 강조는 `**...**`로.
- 너무 긴 제목·항목은 정해진 줄 수에서 잘리고 `report.json`의 `warnings`에 기록됩니다. 경고가 있으면 문구를 줄여서 다시 만드세요.
