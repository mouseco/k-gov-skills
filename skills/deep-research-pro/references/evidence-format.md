# 조사 원장
`report.md`와 같은 디렉터리에 `ledger.json`을 둔다. 다음은 형식만 보여 주는 가상 예시다. `extracts/`에는 읽은 원문의 해당 부분을 UTF-8로 보관한다. PDF는 쪽수, 규정은 조문, 표는 통계표 번호·셀을 locator에 적는다. 출처의 type은 실제 원문 형식을 적는다.

```json
{"sources":[{"id":"S1","url":"https://example.org/rule","type":"hwp","locator":"제6조","extract":"extracts/rule.txt","quote":"위원회를 둔다."}],"questions":[{"question":"규정상 설치 근거는?","status":"answered","evidence":["S1"]},{"question":"실제 개최 실적은?","status":"open","evidence":[],"next":"공개 회의록과 사업 결과 공시 확인"}]}
```
보고서의 해당 주장 바로 뒤에 `[S1]`을 기재한다. 원문 발췌와 주장 사이의 의미 관계, 원출처의 독립성, 문서의 진위는 사람이 확인할 사항이다. 중간에는 `--gaps ledger.json`, 최종에는 `validate_report.py report.md`를 실행한다. 미해결 질문이 남으면 재조사하거나 `stop_reason`과 보고서의 한계에 사유를 명시한다. 자료 접근 실패는 확인된 출처로 등록하지 않는다. `--require-analysis-depth`는 항목 표시만 검사하며 분석의 질을 인증하지 않는다.

새 단서에서 나온 질문은 기존 질문을 덮어쓰지 않고 추가한다. 예: `{"question":"다른 조건에서도 유지되는가?","status":"open","evidence":[],"discovered_from":["S1"],"why":"원문의 한 실험 조건에서만 순위가 뒤집혔다.","next":"동일 조건의 독립 측정 확인"}`. `discovered_from`은 질문을 낳은 자료, `evidence`는 답을 뒷받침하는 자료다.
