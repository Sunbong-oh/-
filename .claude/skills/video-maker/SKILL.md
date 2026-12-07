---
name: video-maker
description: 사진으로 영상(가족 행사·생신·여행·기념일 영상, 슬라이드쇼 영상)을 만들 때 사용. "영상 만들어줘", "사진으로 영상", "생신 영상", "축하 영상", "배경음악 넣어서 영상" 요청 시 항상 이 스킬을 먼저 읽는다. 순서는 사진 배열 → 스토리보드 → 영상 제작(HyperFrames)이며, 스토리보드를 건너뛰고 바로 렌더링하지 않는다.
---

# 사진 영상 제작 (사진 배열 → 스토리보드 → 영상)

사용자 규칙: **"영상 만들어줘"라고 하면 사진을 먼저 배열하고 스토리보드를 만든 다음 영상을 제작한다.**
스토리보드 없이 바로 렌더링하지 않는다.

## 1단계 · 사진 배열

1. 첨부된 사진을 모두 본다. 파일명 번호(예: 1000133003 → 1000133081)나 EXIF 촬영시각으로 **찍은 순서**를 파악한다. 첨부 순서가 거꾸로일 때가 많으니 확인한다.
2. 사진을 장면 묶음으로 나눈다: 도착·풍경 → 사람(주인공) → 식사·상차림 → 특별한 순간(카드, 선물, 케이크) → 단체사진 → 마무리.
3. 거의 같은 사진 두 장은 "2장 나란히" 장면으로 묶는다. 주인공이 잘 나온 사진과 의미 있는 순간(손편지, 손하트 등)에는 시간을 더 준다.
4. 정방형이 아니거나 회전된 사진은 `ImageOps.exif_transpose`로 바로잡는다.

## 2단계 · 스토리보드 (반드시 먼저 보여준다)

1. 장면 계획을 `plan.json`으로 쓴다(형식은 `scripts/storyboard.py` 맨 위 설명 참고).
   장면마다 번호, 시작–끝 초, 사진, 레이아웃(타이틀 / 액자 왼쪽·오른쪽 / 2장 나란히 / 엔딩), 큰 자막, 작은 자막(손글씨체), 음악 구간, 연출을 적는다.
2. 음악 박자에 장면 전환을 맞춘다. 3/4박 84BPM이면 1마디 = 2.143초이고, 사진 1장 = 2마디(약 4.3초)가 기본이다.
3. 스토리보드 이미지를 만든다:
   `python3 scripts/storyboard.py plan.json storyboard.png NotoSansKR.ttf`
4. 스토리보드 이미지를 SendUserFile로 보내고, 채팅에 장면 순서를 짧은 표로 정리한다.
5. 그다음 바로 3단계로 넘어간다. 사용자가 "스토리보드 보고 확인할게"처럼 검토하겠다고 하면 확인을 받은 뒤 진행한다.

## 3단계 · 영상 제작 (HyperFrames)

환경 준비:
- `npm install hyperframes`, `npx hyperframes telemetry disable`, `HYPERFRAMES_SKIP_SKILLS=1 npx hyperframes init <이름> --example blank --non-interactive --skip-skills --resolution landscape`
- 한글 폰트는 컨테이너에 없다. `https://raw.githubusercontent.com/google/fonts/main/ofl/...`에서 받는다:
  `notosanskr/NotoSansKR%5Bwght%5D.ttf`, `gowunbatang/GowunBatang-Bold.ttf`, `nanumpenscript/NanumPenScript-Regular.ttf`. 이 셋은 `@font-face`로 불러온다.
  (github.com/…/raw 주소는 막혀 있으니 raw.githubusercontent.com을 쓴다.)
- GSAP는 `npm i gsap`로 받아 `assets/gsap.min.js`를 로컬로 참조한다.

사진 준비(`scripts/prep_photos.py` 참고): 액자용 1400px 사진과 1920×1080 흐림·어둡게 처리한 배경을 만든다. 타이틀·엔딩용 전체화면 사진도 따로 만든다.

구성(`scripts/composition_example.py`가 실제 사용한 생성기다. 장면 목록만 바꿔서 재사용한다):
- 장면마다 `<div class="scene clip" data-start data-duration>`를 두고, 0.6초씩 겹쳐 크로스페이드한다. 뒤 장면일수록 z-index를 높인다.
- 타임라인 하나를 `gsap.timeline({paused:true})`로 만들어 `window.__timelines["main"]`에 등록한다. `Math.random()` 대신 시드 고정 LCG를 쓴다.
- 레이아웃: 흐린 배경 + 크림색 테두리 액자(860px, 살짝 기울임, 켄번스 줌) + 반대편 자막(골드 소제목 / 고운바탕 큰 자막 / 골드 선 / 나눔손글씨 부제).
- 타이틀과 엔딩에는 금빛 보케를 띄우고, 마지막 2초는 검게 페이드아웃한다.

세로형(9:16, 1080×1920) 버전:
- `scripts/composition_vertical_example.py 출력.html 가로생성기.py`로 가로 버전의 장면 목록을 그대로 가져와 세로 구성을 만든다.
- 배치: 위쪽에 920px 정방형 액자(top 230), 아래쪽 가운데에 자막(top 1230)과 하단 어둡게 그라데이션. 2장 장면은 700px 액자 두 개를 위아래로 엇갈리게 놓는다.
- 배경은 1080×1920 흐림 이미지(bgv*.jpg), 타이틀은 세로로 자른 전체 화면 사진(1188×2112)을 쓴다.
- 세로형 글자 크기: 큰 자막 92px, 손글씨 부제 96px, 소제목 44px, 타이틀 128px.
- 스토리보드는 레이아웃 이름만 "사진 위 · 자막 아래", "2장 엇갈려 위아래"로 바꿔서 만든다.

모바일 가독성(필수, 가족 영상은 대부분 휴대폰으로 본다):
- 1920×1080 기준 최소 글자 크기: 큰 자막 84px, 손글씨 부제 88px(나눔손글씨는 가늘어서 크게), 골드 소제목 42px 굵게(700), 서명 46px. 이보다 작게 쓰지 않는다.
- 자막 쪽에 어두운 그라데이션(scrim)을 깔고 글씨에 그림자를 넣어 대비를 확보한다. 부제 색은 #ffe2b0.
- 검수할 때 contact-sheet를 휴대폰 화면 크기(가로 약 400px)로 줄여서 봐도 부제가 읽히는지 확인한다.
- 스토리보드 이미지도 휴대폰용으로 만든다: 2열 배치, 본문 34px 이상(storyboard.py 기본값).

배경음악:
- 저작권 문제가 없게 직접 합성한다. `scripts/bgm_waltz.py`는 생일축하 멜로디(저작권 만료) 왈츠 편곡이다(인트로 → 오르골 → 피아노 → 간주 → 풀 편곡 → 엔딩, 39마디 + 4초 여운).
  행사 성격이 다르면 진행·멜로디를 바꾼 독창적인 곡을 같은 방식으로 만든다. 저작권이 살아 있는 곡은 쓰지 않는다.
- `<audio src="assets/bgm.wav" data-start="0" data-duration="..." data-volume="0.85" data-fade-out="2.5">`
- 영상 길이는 음악 길이에 맞춘다.

검수와 렌더링:
- `npx hyperframes lint .`: `nested_structure`와 `track_too_dense` 경고는 렌더링에 영향이 없다.
- `npx hyperframes snapshot --at ...`으로 주요 시점 프레임과 contact-sheet를 직접 보고 글자 깨짐, 얼굴 잘림, 겹침을 확인한다.
- `npx hyperframes render -o out.mp4 -q high -w 4` (90초 기준 약 3~4분)
- 공유용으로 다시 인코딩한다: `ffmpeg -i out.mp4 -c:v libx264 -preset slow -crf 22 -pix_fmt yuv420p -movflags +faststart -c:a aac -b:a 192k 결과.mp4` (약 30MB)
- 오디오 트랙이 있는지 확인한 뒤 SendUserFile로 전달한다.

## 개인정보

가족 사진과 영상은 공개 저장소에 커밋하거나 푸시하지 않는다. 결과물은 파일로만 전달하고, git 제외 목록에 추가한다.
자막에는 아이 이름 같은 실명을 넣지 않고 "손녀", "아버님"처럼 관계로 쓴다.
