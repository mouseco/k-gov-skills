# 데이터 전용 템플릿 모드 (템플릿 HTML + JSON)

같은 디자인으로 주제만 바꿔 반복 생산할 때, 또는 사용자가 "템플릿 HTML + 프롬프트" 형태의 외부 템플릿을 준 때 쓴다. 엔진은 고정하고 내용은 JSON 한 곳에만 둔다. AI가 레이아웃을 깨뜨릴 여지가 사라지는 것이 핵심이다.

## A. 남이 만든 템플릿을 채울 때
1. 파일 안의 `PRESENTATION_EDIT_CONTRACT` 주석과 `script#presentation-data` JSON을 먼저 읽는다. 함께 받은 프롬프트(txt)가 있으면 그것이 최우선 규칙이다. 읽지 못하면 이유를 말하고 멈춘다.
2. 원본을 복사해 결과 파일을 만든다. **JSON 본문 밖은 한 바이트도 바꾸지 않는다.** CSS·JS·HTML 구조·폰트·라이선스 주석·class·id·data-*·style이 모두 대상이다. 레이아웃 검사를 맞추려고 구조를 덧붙이지 않는다.
3. JSON은 파서로 읽어 객체를 고치고 직렬화기로 저장한다(정규식 치환 금지). 문자열의 `<`는 `\u003c`로 이스케이프하고(timer처럼 `</script`→`<\/script`, `<!--`→`<\u0021--`까지 요구하는 계약도 있다), 키 이름·필수 필드·배열 길이·자료형·허용 공식 형태를 지킨다. 함수나 코드 문자열은 넣지 않는다.
4. 큰 base64 폰트는 읽어 들이거나 다시 출력하지 않는다. 파일 복사로 보존한다.
   - Python: `s=open(src,encoding='utf-8').read()` → 정규식으로 JSON 구간 위치만 찾는다 → `s[:a]+json.dumps(obj,ensure_ascii=False,indent=2).replace('<','\\u003c')+s[b:]`
5. `scripts/check_contract.py 원본 결과`로 바이트 대조, JSON 파싱, 구조 동일, `<` 이스케이프, maxChars를 점검한다.
6. 브라우저에서 모든 장, 모든 버튼·레버·서랍·자동 시연·`#static`을 실제로 눌러 본다. 해상도는 1366×768, 1920×1080, 2560×1440, 폰 가로를 확인한다(`verify_deck.py --viewports`). 검사하지 못한 항목은 "검증됨"이라고 쓰지 않는다.

## B. 우리 템플릿을 새로 만들 때
고정 엔진 HTML 하나를 다음 구조로 짓는다(레버 템플릿 구조를 따른다).

```
<style>…디자인 토큰·컴포넌트…</style>
<style id="offline-fonts">@font-face… (Pretendard 내장)</style>
<!-- Pretendard OFL 1.1 고지 -->
<!-- PRESENTATION_EDIT_CONTRACT { "contract":"<이름>-data-only-v1", "editable":{…}, "immutable":"…",
     "schema":{ 장 수, 배열 길이, 허용 공식 }, "maxChars":{ 필드: 최대 글자 수 } } END_PRESENTATION_EDIT_CONTRACT -->
<script type="application/json" id="presentation-data">{ "version":1, "topic":…, "ui":{…}, "pages":[…], … }</script>
<script id="presentation-engine">
/* FIXED ENGINE — 주제 수정은 presentation-data에서만. eval·생성 코드 금지 */
const T=JSON.parse(document.getElementById('presentation-data').textContent);
function validateData(d){ … 길이·개수·유한수·범위·공식 안전성 검사, 실패 시 throw … }
try{validateData(T)}catch(e){ 오류 상자 표시; throw e }
const esc=v=>String(v??'').replace(/[&<>"']/g,…);   // 모든 데이터 출력은 esc()를 거친다
… 템플릿 리터럴로 장 DOM 생성 → show(i)/build()/openDr()/demo()/ov() …
</script>
```

필수 요소
- **UI 문구도 JSON(`ui`)에 둔다.** 버튼 이름, 안내, 오류 제목이 대상이다.
- **글자 수 한도(maxChars)**를 계약과 `validateData` 양쪽에 같은 값으로 둔다. 디자인 칸을 넘치지 않는 값이어야 한다.
- **공식은 안전한 형태만** 허용한다. 예: `product3`(계수×변수 거듭제곱 0/1), `linear`(절편+계수합). 모든 변수의 min/max 조합(2ⁿ 모서리)에서 유한하고 음수가 아닌지 엔진이 검사한다.
- **출처는 https URL만** 받고, 지어낸 인용은 금지한다. 예시 데이터면 화면과 서랍에 "예시 데이터 · 입력에 따른 계산"을 표시한다.
- **서랍**(`#drawer`)은 탭 두 개(내역 / 출처와 전제)로 구성한다. 자세한 전제는 화면이 아니라 서랍에 넣는다.
- **조작**: ←/→/Space, 쪽 목록 O, 자동 시연 D(가상 커서가 `data-demo` 순서로 클릭, 아무 입력에서나 취소), Esc로 닫기, `#static`(애니메이션 없이 완성 상태), `prefers-reduced-motion` 지원.
- **프롬프트 파일**을 같이 만든다. 내용은 "첫 줄에 주제 → JSON만 수정 → 완료 전 검사 목록" 순서다(외부 템플릿에 동봉된 실습 프롬프트가 있으면 그 순서를 따른다).

## 계약 작성 패턴 (공개 무료 템플릿들에서 관찰한 공통점)
- `story`: 화면·동작·소리를 문장으로 설명한다(water·house·timer). AI가 화면을 보지 않고도 맞는 문구를 쓰게 돕는다.
- `schema`: 개수·형식을 간단 표기(lever·water·365)나 **표준 JSON Schema**(house·timer: additionalProperties:false, maxLength 등)로 쓴다.
- `formula`: 계산식을 문장으로 적는다(365). 엔진도 같은 식만 쓴다.
- `placeholders`: `{days}`처럼 엔진이 계산값으로 채우는 자리를 정의하고, 필수 위치를 적는다(365).
- 영문 전용 글꼴 칸은 "한글 불가"를 명시한다(water `num`, 365 `frame.*`).
- 3종 세트로 배포한다: 완성본(바로 보기) + 템플릿(JSON만 수정) + 실습 프롬프트(첫 줄에 주제).

## 어떤 모드를 쓸지
| 상황 | 모드 |
|---|---|
| 기관 자료를 한 번 멋지게 업그레이드, 장마다 다른 연출 | 맞춤 제작(4파일 빌드) |
| 같은 틀로 주제만 바꿔 여러 번, 남에게 템플릿 배포 | 데이터 전용 템플릿 |
| 사용자가 템플릿+프롬프트 묶음을 줌 | 데이터 전용 A절(그 프롬프트가 최우선) |
