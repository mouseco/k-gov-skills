---
name: html-deck
description: 인터넷 없이 열리는 한 파일짜리 인터랙티브 HTML 발표자료를 만들거나 고칠 때 사용한다. 기관 발표·강의 덱·모션 그래픽 장표·차트·서랍·편집 모드·'템플릿 HTML + JSON만 수정' 데이터 템플릿을 다루고, 빌드·화면 검증 스크립트로 오프라인 동작과 겹침을 확인한다.
license: MIT
metadata:
  category: documents
  locale: ko-KR
  phase: v1
---

# html-deck: 인터랙티브 HTML 발표 제작

PPT 대신 브라우저에서 바로 열리는 **한 파일 HTML 발표자료**를 만든다. 글꼴·이미지·라이브러리를 모두 파일 안에 넣어 망분리 PC에서도 인터넷 없이 열린다.

다른 발표 스킬이 지정되면 그 스킬을 쓴다.

## 0. 먼저 고를 것

1. **모드**
   - **맞춤 제작**: 자료를 바탕으로 장마다 다른 연출을 직접 짓는다. 4파일 빌드를 쓴다(3절).
   - **데이터 전용 템플릿**: 고정 엔진 + JSON만 수정한다. 같은 틀로 반복 생산하거나 받은 템플릿을 채울 때 쓴다(4절). 판단표는 `references/data-contract.md` 끝에 있다.
2. **프로필**
   - **기관 발표**: 1600×900. 기관 색·서체·CI가 있으면 그것이 우선한다. 예시 팔레트는 `references/motion-style.md` 3절.
   - **중립**: 1920×1080. 주제에 맞춰 색과 서체를 정하고, 흔한 AI 디자인(크림 배경+테라코타, 남색+형광 한 점, 보라 그라디언트)은 피한다.
   - **강의·유튜브**: 1920×1080, 채널 브랜드 우선. 덱을 녹화해 영상으로 쓴다. 장을 짓기 전에 `references/lecture-deck.md`를 읽는다.
3. **공개 범위**: 로컬 파일만인지, 링크로 공유할지 정한다. 기관 CI·실명·내부 수치가 있으면 공유 전에 사용자에게 묻는다.

## 1. 자료 파악

- 사용자가 지정한 폴더만 나열하고 역할별로 나눈다: 원본 PPT, 참고 HTML, 디자인 참고 이미지, 기관 자산, 프롬프트 메모.
- 이미지 장표도 내용을 본다. 참고 HTML은 base64를 지운 사본으로 구조를 읽는다.
  - 정규식 `data:[a-z0-9/+\-]+;base64,[A-Za-z0-9+/=]+`
- 받은 템플릿에 편집 계약 주석(`PRESENTATION_EDIT_CONTRACT` 등)이나 동봉 프롬프트가 있으면 4절을 따르고, 그 프롬프트가 이 문서보다 우선한다.
- 원본은 보존하고 결과는 별도 파일로 만든다.

## 2. 구성

- 기관 발표 흐름 예: 표지 → 목차 → 개요 → 사업 → 성과 → 계획 → 비전 → 맺음말. 원본 22~44장 → 15~18장.
- 한 장 = 한 메시지 + 주인공 움직임 하나. 화면 글은 짧게, 근거·전제·표는 서랍이나 하단 시트로 보낸다.
- **수치 정직성**
  - 자료끼리 충돌하면 출처·기준일·단위를 대조하고, 풀리지 않은 값은 "확인 대상"으로 둔다.
  - 지어낸 숫자는 화면과 서랍에 "예시 데이터"라고 쓴다.
  - 통계·논문·링크·효과를 날조하지 않는다. 출처는 실제로 확인한 https만 쓴다.
- 발표자 이름, 자료에 없는 연락처는 넣지 않는다.

## 3. 맞춤 제작 빌드

- 작업 폴더에 `src/k.css`(토큰·컴포넌트·장별 스타일), `src/k_body.html`(SVG 심볼·`<section class="slide">`·푸터·와이프·편집 바), `src/k.js`(엔진·데이터·장별 효과)를 둔다.
- 처음부터 쓰지 말고 `examples/motion-showcase/`의 세 파일을 복사해 시작한다. 엔진·장 전환 와이프·단어 등장·타이핑 칩·진행 트랙·편집 모드·three.js 장면이 들어 있다.
- 빌드: `python <SKILL>/scripts/build_deck.py --src src --title "제목" --out . [--lib <SKILL>/assets/lib/three-lite.js] [--asset NAME=경로]`
  - Pretendard(SIL OFL 1.1)를 문서 글자 + KS X 1001 한글 2,350자로 서브셋해 내장하고 라이선스 주석을 붙인다. 글꼴은 사용자 PC에 설치된 것을 쓴다(이 스킬은 글꼴 파일을 포함하지 않는다).
  - 다른 글꼴을 내장할 때는 그 글꼴의 라이선스가 **임베딩·재배포**를 허용하는지 먼저 확인한다.
  - 이미지는 `{{IMG:경로}}` 또는 `--asset`으로 넣는다.
  - 차트가 필요하면 Chart.js(MIT) 공식 배포본 `chart.umd.js`를 받아 `assets/lib/`에 두고 `--chartjs`, 또는 `--lib 경로`로 넣는다.
  - 오프라인 three.js는 `--lib <SKILL>/assets/lib/three-lite.js`(r186 축소판, MIT, `window.THREE`)를 쓴다. 들어 있는 클래스 목록은 `three-lite.entry.js`.
    - 새 장에서 `THREE.X`를 쓰면 빌드 전에 `grep -o 'THREE\.[A-Za-z0-9_]*' src/k.js | sort -u`로 entry에 다 있는지 본다. 빠지면 "is not a constructor" 오류로 그 장부터 멈춘다.
  - 출력: 로컬판 `<제목>.html`(전부 내장), 업로드판 `publish/index.html`(문서 틀 태그 없음, 이미지 상대경로, 저장 버튼 제거).
- 수정 요청이 와도 src만 고치고 다시 빌드한다.
- 필수 CSS: 전역 `word-break:keep-all`, `button,input,svg text{font-family:'Pretendard'}`(`all:unset`은 글꼴을 되돌린다).
- **모션 스타일 파일 먼저.** 장을 짓기 전에 `references/motion-style.md` 틀로 색·글꼴·곡선·스프링·길이 값을 숫자로 정하고, 모든 장이 그 값만 쓴다. 형용사 대신 감쇠비·초·px·hex로 적는다.
- 움직임마다 **한 줄 브리프**(오브젝트 → 변화, 트리거·길이·끝 상태)를 먼저 쓴다. 수정 요청도 이 형식으로 되받아 확인한다.
- 효과 선택은 `references/effects-catalog.md`를 본다.

## 4. 데이터 전용 템플릿

`references/data-contract.md`를 따른다.
- JSON 밖은 한 바이트도 바꾸지 않는다. JSON은 파서로 고친다. 문자열 안의 꺾쇠(`<`)는 `<`로 쓴다.
- 결과는 `scripts/check_contract.py 원본 결과`로 대조한다(바이트 대조, JSON 구조, maxChars, 계약 schema).
- 새 템플릿을 만들 때는 계약 주석(story·schema·maxChars), `validateData`, UI 문구 JSON화, 안전한 공식, 서랍 탭(내역/출처와 전제), 동봉 프롬프트까지 갖춘다.
- 외부 템플릿은 그 배포 조건(재배포 금지·출처 고지)을 지킨다.

## 4-1. 자주 오는 수정 요청

글자 키우기, 장 추가·삭제·순서 바꾸기, 편집 모드 켜기·끄기, 마우스 오버 설명, 하단 시트(주변 어둡게), 클릭·Enter마다 요소 등장(스텝 빌드), '발표 시작하기' 자동 발표.
- 장 구조를 바꾸면 목차·진행 트랙·쪽 번호를 다시 만든다.
- "조사해서 추가해줘"는 실제 출처를 확인해 기준일과 함께 적는다. 확인하지 못하면 "확인 대상"으로 둔다.

## 4-2. 모션그래픽 영상

- HTML/Canvas/three.js로 타임라인 애니메이션을 만들고 `window.__renderFrame(t초)`를 노출한다(결정적 렌더). `?t=초`로 특정 순간을 정지 화면으로 띄울 수 있게 한다.
- 렌더 전 `python <SKILL>/scripts/check_motion.py motion.html [--loop 초]`로 결정성·이음매·빈 프레임·콘솔 오류를 검사한다.
- 녹화: `python <SKILL>/scripts/record_motion.py motion.html --out film.mp4 --sec 15 [--size 1080x1920]`. 음악은 기본으로 넣지 않는다.
- 덱에 넣을 때는 영상 전용 장에서 `muted playsinline autoplay`로 재생한다.
- AI 생성 영상·이미지는 마지막 장 등에 고지한다.

## 5. 검증 (매 빌드)

1. `python <SKILL>/scripts/verify_deck.py <deck.html> --out qa --viewports 1600x900,1366x768,1920x1080 [--offline]`
   - `qa/sheet.png`를 열어 겹침·잘림·넘침을 눈으로 본다. 자동 경고만 믿지 않는다.
2. `report.json`에서 콘솔 오류 0건, 외부 요청(오프라인 덱이면 0), `fonts_loaded`를 확인한다.
3. 상호작용(탭·서랍·시트·호버·자동 발표·편집 모드)을 실제로 눌러 캡처한다.
4. 편집 저장 왕복: 문구를 바꿔 저장한 HTML을 네트워크 차단 상태로 다시 연다. 시험 문구는 최종본에 남기지 않는다.
5. 검사하지 못한 항목은 "검증됨"이라고 쓰지 않는다.

필요 도구: Python 3.10+, `playwright`(Chromium이 없으면 설치된 Chrome·Edge 사용), 선택 `fontTools`(글꼴 서브셋), `ffmpeg`(영상 녹화).

## 6. 전달

- 로컬판을 사용자 폴더에 저장한다(같은 이름 덮어쓰기는 요청이 있을 때만).
- 답변은 개조식으로: 바꾼 것 / 판단한 것 / 확인해 달라는 것 / 검증 범위와 못 한 것.

## 파일 안내

| 경로 | 내용 |
|---|---|
| `references/data-contract.md` | 데이터 전용 템플릿 모드(채우기 / 만들기) |
| `references/effects-catalog.md` | 기본 장치·데이터 장치·모션 그래픽·UI 마이크로 모션 목록 |
| `references/lecture-deck.md` | 강의·유튜브 덱: 글자·여백 기준, 브랜드 추출, 녹화 워크플로, 전환·효과음·자막 |
| `references/motion-style.md` | 모션 스타일 파일 틀, 한 줄 브리프 형식, 결정적 렌더 규칙 |
| `references/external-sources.md` | 외부 참고 자료와 쓰는 법·주의 |
| `examples/motion-showcase/` | 작동하는 엔진 예시(11장, three.js 장 포함, 가상 기관) |
| `assets/lib/three-lite.js` | three.js r186 축소판(MIT 라이선스 주석 포함) |
| `scripts/` | 빌드·화면 검증·계약 대조·모션 검사·MP4 녹화 |
