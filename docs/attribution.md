# Attribution and Origin Notes

이 문서는 `k-gov-skills` 안에 포함된 외부·파생 스킬의 출처와 수정 범위를 기록한다.

## deep-research-pro

- 성격: 외부 스킬을 Windows/OpenClaw 공공문서 리서치 환경에 맞게 조정한 파생·적응본
- 확인된 설치 출처: ClawHub `deep-research-pro`
- 확인된 설치 버전: `1.0.2`
- 기준 원본 위치: 설치 환경의 OpenClaw/ClawHub 스킬 디렉터리
- k-gov 저장소 반영 성격: 공공기관 보고서 근거조사용 OpenClaw Edition

### 주요 수정 방향

- 특정 사용자·로컬 환경 전용 검색 스크립트와 절대 저장 경로 제거
- 공개 저장소 사용자가 자기 작업 경로에서 쓸 수 있도록 상대 경로 중심으로 재작성
- `web_search`, `web_fetch`, browser/PDF/korean-law 도구 사용 기준 명시
- 공공기관 정책·법령·지침·통계·공식자료 우선순위 보강
- 보고서 산출물 형식과 검증 스크립트 기준 보강

### 라이선스 주의

`deep-research-pro`는 mouseco의 순수 창작 스킬로 표시하지 않는다. 원저작권과 upstream 라이선스 조건은 원 출처에 남아 있으며, 이 저장소의 문서는 OpenClaw 공공문서 업무에 맞춘 적응본임을 명시한다.

## transport-receipt-collector

- 성격: `NomaDamas/k-skill`의 `hipass-receipt` 설계와 구현 흐름을 참고해 공공기관 출장·여비 정산 증빙 수집 목적에 맞게 재구성한 파생·적응본
- 확인된 원본 위치: `NomaDamas/k-skill` 저장소의 `hipass-receipt/`
- 참고 구현 위치: `NomaDamas/k-skill` 저장소의 `packages/hipass-receipt/`
- k-gov 저장소 반영 성격: 하이패스 영수증을 PDF와 PNG 증빙 파일로 정리하는 provider 중심 스킬

### 주요 수정 방향

- 범용 하이패스 영수증 보조에서 출장·여비 정산 증빙 수집으로 목적을 좁힘
- 하이패스 외 코레일·SRT 확장을 위한 provider 구조 추가
- PDF와 PNG 동시 산출 규칙 추가
- ID/PW 자동 로그인은 선택 provider 후보로만 두고, 추가 본인확인 자동 통과는 공개 스킬 범위 밖으로 명시

### 라이선스 주의

원 `hipass-receipt`의 MIT 라이선스와 출처를 존중한다. 이 저장소의 문서는 공공기관 정산 업무에 맞춘 적응본이며, 원 구현의 권리는 원 출처에 있다.

## html-deck

- 성격: mouseco 원저작 스킬. 개인 업무용 원본에서 기관 내부 예시 HTML·외부 무료 템플릿 원본·내부 경로를 빼고 공개용으로 정리
- 포함한 제3자 코드: `assets/lib/three-lite.js` — three.js r186 일부 클래스 묶음(MIT, Copyright 2010-2026 Three.js Authors). 파일 맨 위 라이선스 주석 유지
- 빌드 결과물에 들어가는 글꼴: Pretendard(SIL Open Font License 1.1, Copyright (c) 2021 Kil Hyung-jin). 저장소에는 글꼴 파일을 넣지 않고, 사용자 PC에 설치된 글꼴을 빌드 시 서브셋하며 OFL 고지 주석을 붙인다
- 외부 참고 자료(`references/external-sources.md`)는 링크와 아이디어만 적고 원문 프롬프트·코드를 옮기지 않았다
- Chart.js는 포함하지 않는다. 필요하면 사용자가 공식 배포본(MIT)을 받아 쓴다

## read-hwp

- 성격: `NomaDamas/k-skill` 원본을 공공기관 문서 검토 흐름에 필요해 가져와 일부만 가공한 파생·적응본
- 확인된 원본 위치: `NomaDamas/k-skill` 저장소의 `hwp/`
- k-gov 저장소 반영 이름: `read-hwp`
- k-gov 저장소 반영 성격: ALIO 내부규정, 공공기관 첨부 HWP/HWPX 문서를 Markdown/JSON으로 읽기 위한 보조 스킬

### 주요 수정 방향

- 공개 저장소용 feature 문서 추가
- ALIO 내부규정 ZIP/HWP/HWPX 첨부 확인 흐름과 연결
- `hwpx-mouseco`/로컬 `hwpxskill`의 HWPX 생성 역할과 구분

### 라이선스 주의

원 스킬과 `kordoc` 등 사용 도구의 라이선스와 출처를 존중한다. 이 저장소의 문서는 공공기관 공개문서 읽기·검토 업무에 맞춘 배포용 정리본이다.

## korean-law-search

- 성격: `NomaDamas/k-skill` 원본을 공공기관 법령 근거조사에 필요해 가져와 일부만 가공한 파생·적응본
- 확인된 원본 위치: `NomaDamas/k-skill` 저장소의 `korean-law-search/`
- k-gov 저장소 반영 이름: `korean-law-search`
- k-gov 저장소 반영 성격: 국가법령정보센터/법제처 API 계열, `korean-law-mcp`, 법망 fallback을 활용해 법령·조문·판례·해석례·자치법규를 확인하는 보조 스킬

### 주요 수정 방향

- 공개 저장소용 feature 문서 추가
- 공공기관 보고서 법령 근거조사 흐름에 맞춘 설명 추가
- ALIO 내부규정과 국가법령정보센터 공공기관 규정의 범위 차이 주의사항 명시

### 라이선스 주의

원 스킬, `korean-law-mcp`, 법제처 Open API, 법망 등 사용 도구·서비스의 라이선스와 이용 조건을 존중한다. 이 저장소의 문서는 공공기관 공개 법령 근거조사 업무에 맞춘 배포용 정리본이다.

## kosis-stats

- 성격: `NomaDamas/k-skill` 원본을 공공기관 공식 통계 근거조사에 필요해 가져와 일부 가공한 파생·적응본
- 확인된 원본 위치: `NomaDamas/k-skill` 저장소의 `kosis-stats/`
- 원본 기능 문서: `NomaDamas/k-skill` 저장소의 `docs/features/kosis-stats.md`
- k-gov 저장소 반영 이름: `kosis-stats`
- k-gov 저장소 반영 성격: KOSIS Open API로 한국 공식 통계표를 검색·조회하고, 공공기관 보고서·사업계획·정책근거에 자주 쓰는 지표 프리셋을 함께 제공하는 보조 스킬

### 주요 수정 방향

- 공개 저장소용 feature 문서 추가
- 공공기관·공무원 보고서에서 자주 찾는 인구, 고령화, 청년, 가구, 고용, 물가, 지역경제, 교육, 복지 지표 프리셋 추가
- `references/public-sector-indicator-presets.md`를 추가해 KOSIS 조회 전 지표 후보를 빠르게 좁히도록 보강
- 인증키가 있으면 KOSIS 직접 조회를 먼저 하고, 연결 실패 때만 hosted proxy로 넘어가도록 조회 순서 변경

### 라이선스 주의

원 `kosis-stats`의 MIT 라이선스와 `NomaDamas/k-skill` 출처를 존중한다. 이 저장소의 문서는 공공기관 공식 통계 근거조사 업무에 맞춘 적응본이며, 원 구현의 권리는 원 출처에 있다.

## g2b-bid-search

- 성격: mouseco가 나라장터 입찰공고정보 Open API의 공개 명세를 바탕으로 작성한 조회 전용 스킬과 Python 표준 라이브러리 클라이언트
- 외부 서비스: 공공데이터포털, 조달청 나라장터 입찰공고정보서비스
- 권리 경계: 스킬 문서와 자체 스크립트는 저장소 라이선스를 따르며, API 명세·응답 데이터·서비스명은 각 제공기관의 이용 조건을 따른다.

## public-data-finder

- 성격: mouseco가 공공데이터포털 목록개방현황 Open API의 공개 명세를 바탕으로 작성한 데이터셋 탐색 스킬과 Python 표준 라이브러리 클라이언트
- 외부 서비스: 공공데이터포털 공공데이터활용지원센터 목록개방현황 API
- 권리 경계: 스킬 문서와 자체 스크립트는 저장소 라이선스를 따르며, API 명세·응답 데이터·서비스명은 공공데이터포털 이용 조건을 따른다.

## national-assembly-tracker

- 성격: mouseco가 열린국회정보 Open API의 공개 명세를 바탕으로 작성한 법률안 추적 스킬과 Python 표준 라이브러리 클라이언트
- 외부 서비스: 열린국회정보, 국회 의안정보시스템과 회의록·입법예고 공식 시스템
- 권리 경계: 스킬 문서와 자체 스크립트는 저장소 라이선스를 따르며, API 명세·응답 데이터·서비스명은 국회 공식 서비스의 이용 조건을 따른다.

## trip-expense-hwp

- 성격: mouseco가 공공기관 출장 정산 흐름에 맞춰 작성한 HWP 패키징·검증 스킬
- 연계 자산: `transport-receipt-collector`, `read-hwp`, `rhwp-edit`, 공개 배포용 HWP 샘플
- 권리 경계: 스킬 문서는 저장소 라이선스를 따른다. 연계 스킬·도구는 각자의 라이선스를 따르며, 사용자가 제공하는 기관 양식과 영수증의 공개·이용 권한은 사용자에게 있다.

## alio 카드 글꼴

- `skills/alio/assets/card-sign.woff2`: Do Hyeon을 필요한 글자만 남기고 이름을 바꾼 수정본
- `skills/alio/assets/card-body.woff2`: IBM Plex Sans KR Medium을 필요한 글자만 남기고 이름을 바꾼 수정본
- 라이선스: SIL Open Font License 1.1. 원문은 같은 폴더의 `OFL-*.txt`에 있다.

## mouseco 작성 스킬

아래 스킬은 이 저장소의 공공문서·행정업무 자동화 목적에 맞춰 mouseco가 작성·정리한 스킬이다.

- `official-report-skillset`
- `hwpx-mouseco`
- `gov-meeting-minutes`
- `alio`
- `g2b-bid-search`
- `public-data-finder`
- `national-assembly-tracker`
- `trip-expense-hwp`

단, 각 스킬이 참조하는 공개 프로젝트, 표준, 문서 포맷, 오픈소스 도구, 공공 API와 응답 데이터의 권리는 각 원 출처에 있다.
