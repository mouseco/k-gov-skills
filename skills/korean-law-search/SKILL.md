---
name: korean-law-search
description: Look up Korean statutes, articles, precedents, interpretations, and ordinances with the local korean-law-mcp CLI and a free 법제처 Open API key. Use remote services only as a backup.
license: MIT
metadata:
  category: legal
  locale: ko-KR
  phase: v1
---

# Korean Law Search

## What this skill does

한국 법령/조문/판례/유권해석/자치법규 조회가 필요할 때 **PC에 설치한 `korean-law-mcp`와 무료 법제처 키로 직접 조회**한다. 이 경로는 중간 서버 없이 법제처 Open API에 바로 묻는다. 원격 MCP와 `법망`(`https://api.beopmang.org`)은 예비로만 쓴다.

- 법령명 검색: `search_law`
- 조문 본문 조회: `get_law_text`
- 판례 검색: `search_precedents`
- 유권해석 검색: `search_interpretations`
- 자치법규 검색: `search_ordinance`
- 여러 카테고리가 섞인 검색: `search_all`

이 스킬은 자체 npm/python 패키지를 만들지 않는다. 조회는 로컬 `korean-law-mcp`로 처리하고, 설치할 수 없거나 실패가 반복될 때만 예비 경로를 쓴다.

## When to use

- "산업안전보건법 찾아줘"
- "관세법 제38조 보여줘"
- "부당해고 판례 찾아줘"
- "개인정보보호법 시행령 조문 확인해줘"
- "한국 법령/판례/자치법규 검색해줘"

## When not to use

- 미국/일본/EU 등 비한국 법령 검색
- 실제 법률 자문·소송 전략을 단정적으로 제공해야 하는 경우
- 법령 원문이 아니라 일반 상식 설명만 필요한 경우

## Prerequisites

- 인터넷 연결
- Node.js 20.19+
- `npm install -g korean-law-mcp`
- 무료 법제처 Open API 키: `https://open.law.go.kr` 에서 가입 후 신청하고, `LAW_OC` 환경변수에 넣는다.

```bash
npm install -g korean-law-mcp
export LAW_OC=your-api-key

korean-law list
korean-law help search_law
```

Windows PowerShell에서는 `$env:LAW_OC = "your-api-key"` 로 넣는다. 키 값은 대화나 문서에 적지 않는다.

## Workflow

### 1. 법령명부터 찾기

```bash
korean-law search_law --query "관세법"
```

결과의 `MST`를 다음 단계에 쓴다. MST는 법이 개정될 때마다 바뀌므로 예전 값을 재사용하지 않는다.

### 2. 특정 조문 본문 조회

```bash
korean-law get_law_text --mst <1단계의 MST> --jo "제38조"
```

### 3. 판례·해석례·자치법규 검색

```bash
korean-law search_precedents --query "부당해고"
korean-law search_interpretations --query "개인정보"
korean-law search_ordinance --query "서울특별시 청년 기본 조례"
```

### 4. 애매하면 통합 검색

```bash
korean-law search_all --query "개인정보 보호"
```

## MCP client setup

Claude Desktop / Cursor / Windsurf 같은 MCP 클라이언트에는 아래처럼 연결한다.

```json
{
  "mcpServers": {
    "korean-law": {
      "command": "korean-law-mcp",
      "env": {
        "LAW_OC": "your-api-key"
      }
    }
  }
}
```

## Backup routes

설치가 막혔거나 로컬 조회가 반복해서 실패할 때만 쓴다. 둘 다 외부 개인·단체가 운영하는 서버라 응답하지 않을 수 있다(2026-12-26 확인 때는 원격 MCP 시간 초과, 법망 503). 한 번 실패하면 되풀이하지 말고 로컬 경로를 안내하거나 국가법령정보센터(`https://www.law.go.kr`)에서 원문을 확인한다.

### 1. Remote MCP

키 없이 `url`만 등록한다.

```json
{
  "mcpServers": {
    "korean-law": {
      "url": "https://korean-law-mcp.fly.dev/mcp"
    }
  }
}
```

### 2. 법망 MCP

```json
{
  "mcpServers": {
    "beopmang": {
      "url": "https://api.beopmang.org/mcp"
    }
  }
}
```

### 3. 법망 REST

```bash
curl "https://api.beopmang.org/api/v4/law?action=search&q=관세법"
curl "https://api.beopmang.org/api/v4/tools?action=overview&law_id=001706"
curl "https://api.beopmang.org/api/v4/law?action=get&law_id=001706&article=제750조"
```

## Response policy

- 한국 법령 관련 요청은 **로컬 `korean-law-mcp`와 `LAW_OC`를 먼저 사용**한다.
- 로컬 경로를 쓸 수 없을 때만 원격 MCP, 법망 순서로 한 번씩 시도한다.
- 답에는 정식 법령명, 조문 번호, 시행일을 함께 적는다.
- 약칭(`화관법`)이면 `search_law` / `search_all` 로 정식 법령명을 먼저 확인한다.
- 조문 요청이면 검색 결과의 식별자(`mst`)를 확인한 뒤 `get_law_text` 로 본문을 가져온다.
- 판례는 `search_precedents`, 유권해석은 `search_interpretations`, 자치법규는 `search_ordinance` 를 우선 사용한다.
- `LAW_OC` 가 없으면 발급 주소와 변수 이름을 짧게 안내하고, 임의의 크롤링이나 검색엔진 결과로 조문을 대신하지 않는다.
- 법적 판단이 필요한 경우 `검색 결과 요약`과 `원문 출처`까지만 제공하고 법률 자문처럼 단정하지 않는다.

## Done when

- 맞는 도구로 법령·조문·판례·해석례·자치법규를 조회했다.
- 법령명, 조문 번호, 시행일을 결과에서 확인했다.
- 조회하지 못했다면 어느 경로가 왜 실패했는지와 `LAW_OC` 발급 방법을 안내했다.

## Notes

- upstream: `https://github.com/chrisryugj/korean-law-mcp`
- fallback surface: `https://api.beopmang.org`
- official data source: 법제처 Open API (`https://open.law.go.kr`)
- 이 저장소 안에는 한국 법령 전용 npm package나 python package를 추가하지 않는다.
