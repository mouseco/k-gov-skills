# 출장증빙 HWP 작성 가이드

출장·여비 정산에 필요한 출장증빙 HWP와 교통 영수증 파일을 한 묶음으로 정리하는 스킬입니다.

> **필수 선행 설치:** 이 스킬은 교통 영수증 수집을 `transport-receipt-collector`에 맡깁니다. `trip-expense-hwp`를 쓰려면 먼저 `transport-receipt-collector`를 설치해야 합니다.

## 할 수 있는 일

- 출장비 정산서 HWP 템플릿 복사
- 출장일자, 장소, 출장자, 출장사유, 예산 항목 등 필드 정리
- KTX/SRT/하이패스 영수증 PNG/PDF와 연계
- 가는 편·오는 편 영수증을 각각의 칸에 비율대로 삽입
- 칸별 글과 영수증 연결, 원본 이미지 일치 여부 자동 검증
- 최종 HWP와 영수증 파일을 ZIP으로 패키징

## 먼저 알아둘 점

이 스킬은 출장비 정산서 HWP를 만들 때 필요한 출장 정보와 교통 영수증을 한 번에 정리하도록 돕습니다. 교통 영수증 수집은 `transport-receipt-collector`를 사용합니다.

## 입력값

필수:

- 출장일자
- 출장지 또는 출장 지역
- 출장사유
- 출장자명
- 부서명
- 사용카드 뒤 4자리 또는 카드 식별값
- 식비 차감 필요 여부와 제공 식사 횟수
- 교통편 또는 영수증 파일

선택:

- 동행 여부
- 예산 항목
- 관련문서 번호
- 승차권 취소 여부
- 취소 금액
- 수수료 자비부담 여부

## 만들기

공개 양식은 `templates/trip_form_public.hwpx`(가상 기관)입니다. 원본은 고치지 않고 스크립트가 새 파일을 만듭니다. 경로는 스킬 폴더 기준입니다.

```bash
# 1) examples/trip.sample.json을 작업 폴더로 복사해 값을 채운다
# 2) 양식을 채운다
uv run --with lxml --with pillow python scripts/fill_trip_hwpx.py --spec <작업폴더>/trip.json --output <작업폴더>/출장증빙.hwpx
# 3) 제출용 HWP로 바꾼다 (Windows와 한컴오피스 필요)
uv run --with olefile python scripts/make_final_hwp.py --spec <작업폴더>/trip.json --hwpx <작업폴더>/출장증빙.hwpx
```

한컴오피스가 없으면 2)의 HWPX까지 만들어 사용할 수 있습니다.

입력 항목은 `SKILL.md`의 Field model 표에 있습니다.

## 영수증 수집

교통 영수증은 **필수 선행 스킬인 `transport-receipt-collector`**를 사용합니다. 이 스킬이 설치되어 있지 않으면 KTX/SRT/하이패스 영수증 자동 수집 단계는 진행하지 않습니다.

KTX는 코레일톡에서 저장한 이미지를 쓰거나, 직접 로그인해 띄운 영수증 화면을 저장합니다. 방법은 [교통비 증빙 수집 가이드](transport-receipt-collector.md#ktxkorail)에 있습니다.

SRT와 하이패스는 수집기의 자동 조회를 쓸 수 있습니다.

## 검증

채우기 스크립트가 칸별 글, 영수증이 들어간 칸, 원본 이미지와의 SHA256 일치를 검사하고 어긋나면 오류로 끝납니다. 한 쪽에 들어가는지, 글이나 영수증이 잘리지 않았는지는 최종 파일을 열어 확인합니다.

## 결과물 구조

```text
outputs/trip-expense/YYYY-MM/
  YYMMDD_국내출장 정산 신청서(출장자명).hwp
  receipt_1_outbound.png
  receipt_2_inbound.png
  YYMMDD_국내출장 정산 신청서(출장자명).zip
```

ZIP은 최종 HWP 검증이 끝난 뒤 새로 만듭니다.
