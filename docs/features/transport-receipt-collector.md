# 교통비 증빙 수집 가이드

출장·여비·교통비 정산에 필요한 교통 영수증을 PDF/PNG/JSON 산출물로 정리하는 스킬입니다.

현재 지원 provider는 **하이패스, SRT, KTX/Korail** 3종입니다.

## 이 기능으로 할 수 있는 일

- 하이패스 사용내역 조회 및 영수증 PDF/PNG 저장
- SRT 이용내역 조회 및 영수증 PNG 저장
- 직접 로그인해 띄운 KTX/Korail 영수증 화면을 PNG로 저장
- 월별 폴더와 일관된 파일명으로 증빙 정리
- 하이패스·SRT headless 수집
- 실패 항목과 실패 사유 요약

## 먼저 알아둘 점

- 하이패스는 `KGOV_HIPASS_ID`, `KGOV_HIPASS_PW`로 자동 로그인합니다.
- SRT는 로컬 SRT 계정 환경변수를 사용합니다.
- KTX/Korail은 직접 로그인한 뒤 영수증 화면을 저장합니다. 구입이력 자동 조회는 공개 저장소만으로 실행되지 않습니다.
- 추가 본인확인, CAPTCHA, 인증서 조작, 2차 인증 자동 통과는 공개 스킬 범위 밖입니다.
- 계정 비밀번호, 인증번호, 카드번호 원문, 승차권 토큰은 저장소나 로그에 남기지 않습니다.

## 입력

- provider: `hipass`, `korail`, `srt`
- 시작일과 종료일
- 저장 폴더
- 선택 항목: row index 또는 전체 저장 확장
- 선택 옵션: `--headless`, `--auth-mode session`, `--list-only`, `--no-render-local`

## 출력

- 하이패스: PDF + PNG
- SRT: PNG
- KTX/Korail: PNG
- 성공·실패 요약
- 실패한 항목의 사유

예시 출력 구조:

```text
outputs/receipts/2026-05/
  2026-05-03_hipass_서울TG-동대구TG_12800.pdf
  2026-05-03_hipass_서울TG-동대구TG_12800.png
  2026-04-21_korail_오송-동대구_24800.png
```

## 기본 흐름

1. provider와 기간을 확인합니다.
2. provider별 인증 정보를 읽습니다.
3. 추가 본인확인이 나오면 자동화를 중단합니다.
4. 사용내역 또는 승차권 구입이력을 조회합니다.
5. 대상 건의 영수증 데이터를 조회합니다.
6. 제출 가능한 PNG/PDF 산출물을 저장합니다.
7. 저장된 파일과 실패 항목을 요약합니다.

## 하이패스

하이패스는 ID/비밀번호 자동 로그인을 기본값으로 합니다.

- 기본적으로 `KGOV_ENV_FILE` 또는 사용자 홈 아래의 환경파일(`$HOME/.openclaw/.env`)을 로드합니다.
- `KGOV_HIPASS_ID`, `KGOV_HIPASS_PW`를 읽습니다.
- 로그인 후 사용내역 조회 화면에 접근합니다.
- 날짜 범위를 적용해 조회합니다.
- 대상 건의 영수증 출력 화면 또는 팝업을 엽니다.
- PDF와 PNG를 저장합니다.

```powershell
node skills\transport-receipt-collector\scripts\collect_transport_receipts.cjs collect --provider hipass --start-date 2026-05-01 --end-date 2026-05-31 --row-index 1 --headless --output-dir outputs\receipts\2026-05
```

## SRT

SRT는 자동 로그인 후 이용내역 조회와 영수증 화면 캡처를 지원합니다.

```powershell
node skills\transport-receipt-collector\scripts\collect_transport_receipts.cjs collect-latest --provider srt --start-date 2026-02-09 --end-date 2026-05-09 --row-index 1 --output-dir outputs\receipts\2026-05
```

## KTX/Korail

공개 저장소만으로 되는 방법은 두 가지입니다. 둘 다 로그인과 본인확인은 사용자가 직접 합니다.

**방법 1. 코레일톡이나 코레일 홈페이지에서 직접 저장한 이미지 쓰기.** 가장 간단하며, 저장한 PNG/JPG를 `trip-expense-hwp`에 바로 넣을 수 있습니다.

**방법 2. 로그인한 Chrome 화면을 PNG로 저장하기.**

```powershell
# 1) 출력된 명령을 실행해 전용 Chrome을 연다
node skills\transport-receipt-collector\scripts\collect_transport_receipts.cjs chrome-command --provider korail --debugging-port 9222
# 2) 그 창에서 직접 로그인하고 구입이력에서 영수증을 띄운다
# 3) 영수증이 보이는 상태에서 저장한다
node skills\transport-receipt-collector\scripts\collect_transport_receipts.cjs capture-current --provider korail --cdp-url http://127.0.0.1:9222 --output-dir outputs\receipts\2026-05 --base-name 2026-05-09_korail_outbound
```

여러 탭이 열려 있으면 '영수증'이 적힌 탭을 고릅니다. 결과의 `captureMode`가 `viewport-fallback`이면 영수증 영역을 찾지 못한 것이므로 PNG를 열어 보고 `--crop x,y,w,h`로 다시 저장합니다. 저장한 PNG의 날짜·구간·금액은 항상 눈으로 확인합니다.

**자동 조회(`collect-latest --provider korail`)는 공개 저장소만으로 실행되지 않습니다.** 로그인과 구입이력 조회를 맡는 `ktx_booking.py`가 여기에 없기 때문입니다. `PatchedKorail` 클래스를 제공하는 자신의 파일이 있을 때만 `KGOV_KTX_BOOKING_HELPER`에 경로를 지정하거나, 별도 connector를 `KGOV_KORAIL_CONNECTOR`로 지정합니다.

## 결과 확인 포인트

- PDF/PNG가 같은 거래를 가리키는가
- 파일명에 날짜, provider, 구간, 금액이 들어갔는가
- 조회 기간이 사용자가 요청한 기간과 맞는가
- 실패 항목의 사유가 남아 있는가
- 계정정보, 카드번호 원문, 승차권 토큰이 로그에 남지 않았는가

## 주의할 점

- ID/PW 환경변수가 없으면 로컬 환경변수에 먼저 설정합니다.
- 자동 로그인 실패나 세션 만료가 발생할 수 있습니다.
- 조회 결과가 없으면 기간, 날짜 기준, 카드/승차권 조건을 다시 확인합니다.
- 하이패스 PNG 저장이 실패하면 PDF 첫 페이지를 PNG로 렌더링합니다.
- 코레일 홈페이지 화면이 바뀌면 자동 영역 찾기가 어긋날 수 있습니다. 저장한 PNG를 확인하고 필요하면 `--crop`을 씁니다.

## 관련 파일

```text
skills/transport-receipt-collector/
  SKILL.md
  references/hipass.md
  references/korail-srt.md
  scripts/collect_transport_receipts.cjs
docs/features/transport-receipt-collector.md
```
