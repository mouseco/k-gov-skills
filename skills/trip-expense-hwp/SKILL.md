---
name: trip-expense-hwp
description: 출장, 출장서류, 출장증빙, 출장증빙자료, 출장비 정산서, 교통비 영수증, SRT/KTX 영수증을 바탕으로 공개 배포용 출장증빙 HWP 패키지를 작성할 때 사용한다. transport-receipt-collector와 연계해 영수증 PNG/PDF를 모으고, 출장비 정산서 HWP의 텍스트 필드와 영수증 이미지 슬롯을 검증한다.
license: See docs/attribution.md
metadata:
  category: utility
  locale: ko-KR
  phase: v0.1
---

# Trip Expense HWP

## 목적

출장·여비 정산에 필요한 출장증빙 HWP와 영수증 파일 묶음을 만든다. 사용자는 출장일, 출장지, 출장사유, 식비 차감 여부, 교통편을 알려 주고, 스킬은 템플릿 복사, 필드 채우기, 영수증 이미지 연결, 최종 검증 절차를 안내한다.

**함께 쓰는 스킬:** 영수증을 새로 수집하려면 `transport-receipt-collector`가 필요하다. 이미 영수증 이미지가 있으면 이 스킬만으로 된다. 이 스킬은 영수증 수집을 직접 구현하지 않고, KTX/SRT/하이패스 영수증 수집은 `transport-receipt-collector`에 위임한다.

## When to use

- 출장증빙자료 또는 출장비 정산서 HWP를 만들어야 할 때
- KTX/SRT/하이패스 영수증 PNG를 출장서류와 함께 묶어야 할 때
- 출장일자, 출장지, 출장사유, 식비 차감 여부를 정리해 정산용 문서를 준비해야 할 때

## When not to use

- 일반 HWPX 보고서나 공문을 작성하는 경우
- 교통 영수증만 내려받으면 되는 경우
- 본인 또는 기관 권한이 없는 타인의 출장·카드·승차권 정보를 조회하려는 경우
- CAPTCHA, 2차 인증, 결제, 취소, 환불, 계정 변경을 자동화해야 하는 경우

## Linked skills

- `transport-receipt-collector` (영수증 수집 시 필요): KTX/SRT/하이패스 영수증 PDF/PNG 수집
- `read-hwp`: HWP/HWPX 텍스트 확인과 필드 검증
- `hwpx-mouseco` 또는 HWPX 계열 스킬: 템플릿/프로파일 관리 원칙 참고

## 만들기

공개 양식은 `templates/trip_form_public.hwpx`(가상 기관)다. 원본은 고치지 않고 스크립트가 새 파일을 만든다. 경로는 이 스킬 폴더 기준이다.

```bash
# 1) examples/trip.sample.json을 작업 폴더로 복사해 값을 채운다
# 2) 양식을 채운다
uv run --with lxml --with pillow python scripts/fill_trip_hwpx.py --spec <작업폴더>/trip.json --output <작업폴더>/출장증빙.hwpx
# 3) 제출용 HWP로 바꾼다 (Windows와 한컴오피스 필요)
uv run --with olefile python scripts/make_final_hwp.py --spec <작업폴더>/trip.json --hwpx <작업폴더>/출장증빙.hwpx
```

한컴오피스가 없으면 2)의 HWPX까지 만들어 전달하고, HWP 변환은 못 했다고 알린다.

## Required input

최소 입력값:

- 출장일자
- 출장지 또는 출장 지역
- 출장사유
- 출장자명
- 부서명
- 사용카드 뒤 4자리 또는 카드 식별 방식
- 식비 차감 필요 여부와 제공 식사 횟수
- 교통편 또는 영수증 파일

선택 입력값:

- 동행 여부
- 예산 항목
- 관련문서 번호
- 승차권 취소 여부, 취소 금액, 수수료 자비부담 여부
- 회사 차량 이용 여부
- 개인차량 이용 여부

## Default handling

기본값은 업무 흐름을 돕는 일반 항목만 둔다.

- `budget_item`: 국내여비
- `transport_base_origin`: 대구 또는 사용자가 지정한 출발지
- `companion`: ① 해당(  ) ② 해당 없음(  )

## Field model

| 키 | 뜻 | 필수·기본값 |
| --- | --- | --- |
| `kind` | `domestic`(국내출장) 또는 `training`(연수). 최종 파일명에 쓴다 | 필수 |
| `date`, `end_date` | `YYYY-MM-DD`. 하루 출장이면 `end_date` 생략 | `date` 필수 |
| `place`, `traveler`, `department`, `purpose` | 장소, 출장자, 부서, 사유 | 필수 |
| `budget_item` | 예산 항목 | `국내여비` |
| `card_last4` | 사용카드 뒤 4자리 | 빈칸 |
| `companion` | 동행자 해당 여부 | `false` |
| `personal_card_transport`, `personal_card_lodging` | 교통비·숙박비 개인카드 사용 | `false` |
| `personal_vehicle`, `company_vehicle` | 개인차량·회사차량 사용 | `false` |
| `meal_deduction`, `provided_meal_count`, `related_document_no` | 식비차감 필요 여부, 제공 횟수, 관련문서 번호 | `false`, `0`, `-` |
| `ticket_cancelled`, `cancel_amount`, `cancel_fee_self_paid` | 승차권 취소, 금액, 수수료 자비부담 | `false`, `-`, `false` |
| `outbound`, `inbound` | 가는 편·오는 편 영수증 `{"label": "대전 → 서울", "path": "a.png"}` | 없으면 칸을 비움 |

영수증 경로는 JSON 파일 위치 기준이며 PNG와 JPG만 받는다. 모르는 키나 빠진 필수값이 있으면 문서를 만들지 않고 멈춘다. 기본값으로 채운 항목은 사용자에게 알린다. 동행자의 임원·본부장 구분은 한글에서 직접 표시한다.

## Destination station inference

출장지와 실제 영수증이 다를 수 있으므로 영수증 데이터를 우선한다.

기본 추론:

- 세종 -> 오송
- 서울 -> 서울
- 대전 -> 대전
- 부산 -> 부산
- 대구/동대구 -> 동대구

예: 대구에서 세종 출장일 때 일반적으로 `대구 ↔ 오송`, `오송 ↔ 대구` 라벨을 쓴다. 실제 승차권 출발·도착역이 다르면 영수증 출발·도착역을 우선한다.

## Receipt collection

교통 영수증은 **필수 선행 스킬인 `transport-receipt-collector`**를 사용한다. 설치되어 있지 않으면 영수증 자동 수집 단계는 진행하지 않는다.

- KTX/Korail: 코레일톡에서 저장한 영수증 이미지, 또는 직접 로그인해 띄운 화면을 `capture-current --provider korail`로 저장
- SRT: `collect-latest --provider srt`
- 하이패스: `collect --provider hipass`

원칙:

- 가능한 한 PNG를 확보한다.
- PDF는 보조 산출물로 보관한다.
- 새 출장서류를 만들 때는 기존 영수증 재사용을 사용자가 명시하지 않는 한 새로 수집한다.
- 로그인, 2차 인증, CAPTCHA가 필요하면 자동화하지 말고 사용자가 공식 화면에서 처리해야 한다.

권장 파일명:

```text
receipt_1_outbound.png
receipt_2_inbound.png
receipt_3_local_transport.png
```

## 검증

`fill_trip_hwpx.py`는 저장한 파일을 다시 열어 모든 칸의 글, 왕복 영수증이 각자 제 칸에 연결됐는지, 넣은 그림과 원본의 SHA256이 같은지 확인한다. 어긋나면 오류로 끝난다.

마지막으로 최종 파일을 열어 다음을 눈으로 확인한다.

- 한 쪽에 들어가고 글과 영수증이 잘리지 않았는가
- 영수증의 날짜·구간·금액이 출장 정보와 맞는가
- `empty_receipts`에 나온 칸이 정말 영수증이 없는 편인가

## 다른 기관 양식을 쓸 때

이 스크립트는 공개 양식 전용이다. 소속 기관 양식은 HWPX로 저장한 뒤 칸 주소를 확인해 `TEMPLATE`, `CELLS`, `SLOTS`를 맞춘 사본을 만들어 쓴다. 기관 양식은 공개 저장소에 올리지 않는다.

## Packaging

최종 산출물은 같은 폴더에 모은다.

```text
outputs/trip-expense/YYYY-MM/
  YYMMDD_국내출장 정산 신청서(출장자명).hwp
  receipt_1_outbound.png
  receipt_2_inbound.png
  YYMMDD_국내출장 정산 신청서(출장자명).zip
```

최종 HWP 파일명은 `YYMMDD_국내출장 정산 신청서(출장자명).hwp`로 한다. 연수여비는 `YYMMDD_연수여비 정산 신청서(출장자명).hwp`, 여러 날이면 시작일을 쓴다. 예: `261211_국내출장 정산 신청서(홍길동).hwp`.

`make_final_hwp.py`는 한컴 COM으로 진짜 HWP를 저장한다. 확장자만 바꾸지 않는다.

스크립트는 같은 이름 파일을 덮어쓰지 않고, 변환 후 HWP 안의 그림 수가 HWPX보다 적으면 실패로 처리한다. Windows와 한컴오피스가 필요하다.

ZIP은 HWP 이미지 교체와 해시 검증이 끝난 뒤 마지막에 다시 만든다. 수정 전 ZIP을 재사용하지 않는다.

## Email preparation

메일 발송은 외부 action이다. 발송 전 아래를 요약하고 확인한다.

- 최종 HWP 경로
- 첨부 영수증 경로
- ZIP 경로
- 수신자
- 제목
- 첨부 개수

사용자가 이번 메시지에서 특정 수신자에게 보내라고 명확히 지시했고 수신자가 알려져 있으면 보낼 수 있다. 그 외에는 확인을 받는다.

## Done criteria

완료 조건:

- 원본 템플릿을 덮어쓰지 않았다.
- 최종 HWP가 `outputs/trip-expense/YYYY-MM/`에 있다.
- 필요한 영수증 PNG/PDF가 있거나 blocker가 명확하다.
- 주요 필드를 최종 HWP에서 다시 확인했다.
- 채우기 스크립트의 영수증 연결·SHA256 검증이 통과했다.
- ZIP은 마지막 HWP 이미지 교체 후 새로 만들었다.
- 메일 발송은 사용자 승인 범위 안에서 처리했다.

## Failure modes

- HWP 필드 위치를 안전하게 특정하지 못하면 문서를 손상시키기 전에 멈춘다.
- 영수증 수집에 로그인/2FA/CAPTCHA가 필요하면 공식 화면에서 사용자가 처리해야 한다.
- 이미지 삽입이 불안정하면 HWP와 영수증 파일을 패키지로 보존하고, 템플릿 placeholder 보완을 다음 작업으로 남긴다.
