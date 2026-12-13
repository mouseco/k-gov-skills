# -*- coding: utf-8 -*-
"""데이터 전용 템플릿 검사: JSON 한 곳만 바뀌었는지 바이트 단위로 대조한다.

사용:  python check_contract.py <원본 템플릿.html> <결과.html> [--id presentation-data]

확인 항목
  1. 두 파일에서 <script ... id="presentation-data" ...> 본문을 찾는다(속성 순서 무관).
  2. 그 본문만 같은 표식으로 가린 뒤 나머지 바이트가 완전히 같은지 비교한다.
  3. 결과 JSON이 파싱되는지, 원본과 키 구조·배열 길이·자료형이 같은지 확인한다.
  4. 문자열 안의 '<'가 \\u003c로 이스케이프됐는지 확인한다(</script> 조기 종료 방지).
  5. PRESENTATION_EDIT_CONTRACT 주석이 있으면 maxChars 한도를 대략 점검한다(점 경로 기준).
종료 코드: 0 통과, 1 실패.
"""
import argparse, io, json, re, sys

def region(html, sid):
    m = re.search(r'(<script\b[^>]*\bid=["\']%s["\'][^>]*>)(.*?)(</script>)' % re.escape(sid), html, re.S)
    if not m:
        raise SystemExit(f"script#{sid}를 찾지 못했습니다")
    return m.start(2), m.end(2), m.group(2)

def shape(x):
    if isinstance(x, dict):
        return {k: shape(v) for k, v in x.items()}
    if isinstance(x, list):
        return [len(x)] + ([shape(x[0])] if x else [])
    return type(x).__name__

def walk(x, path=""):
    if isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, f"{path}.{k}" if path else k)
    elif isinstance(x, list):
        for v in x:
            yield from walk(v, path)
    else:
        yield path, x

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("orig"); ap.add_argument("result"); ap.add_argument("--id", default="presentation-data")
    a = ap.parse_args()
    o = io.open(a.orig, encoding="utf-8").read(); r = io.open(a.result, encoding="utf-8").read()
    os_, oe, oj = region(o, a.id); rs, re_, rj = region(r, a.id)
    ok = True
    if o[:os_] + "\0JSON\0" + o[oe:] != r[:rs] + "\0JSON\0" + r[re_:]:
        ok = False
        a1, b1 = o[:os_] + "\0" + o[oe:], r[:rs] + "\0" + r[re_:]
        i = next((k for k in range(min(len(a1), len(b1))) if a1[k] != b1[k]), min(len(a1), len(b1)))
        print(f"실패: JSON 밖이 바뀌었습니다(첫 차이 위치 {i}). 원본: {a1[i:i+80]!r} / 결과: {b1[i:i+80]!r}")
    else:
        print("통과: JSON 밖 바이트가 원본과 같습니다")
    try:
        od, rd = json.loads(oj), json.loads(rj)
        print("통과: 결과 JSON 파싱")
    except Exception as e:
        print("실패: JSON 파싱 오류", e); return 1
    if shape(od) != shape(rd):
        print("주의: 키 구조·배열 길이·자료형이 원본과 다릅니다(템플릿이 허용한 범위인지 계약을 확인)")
    else:
        print("통과: 키 구조·배열 길이·자료형 동일")
    if "<" in rj:
        ok = False; print("실패: JSON 본문에 '<'가 그대로 있습니다. \\u003c로 이스케이프하세요")
    m = re.search(r"PRESENTATION_EDIT_CONTRACT\s*(\{.*?\})\s*END_PRESENTATION_EDIT_CONTRACT", o, re.S)
    if m:
        try:
            contract = json.loads(m.group(1))
        except Exception:
            contract = {}
        limits = contract.get("maxChars", {})
        sch = contract.get("schema")
        if isinstance(sch, dict) and sch.get("type") == "object":  # house·timer처럼 표준 JSON Schema로 쓴 계약
            try:
                import jsonschema
                errs = sorted(jsonschema.Draft7Validator(sch).iter_errors(rd), key=lambda e: list(e.path))
                if errs:
                    ok = False
                    print("실패: 계약 schema 위반")
                    for e in errs[:15]:
                        print("  ", "/".join(map(str, e.path)) or "(root)", "-", e.message[:120])
                else:
                    print("통과: 계약 schema(JSON Schema) 검사")
            except ImportError:
                print("주의: jsonschema 모듈이 없어 schema 검사를 건너뜀 (pip install jsonschema)")
        def norm(p):  # entries→entry, cards→card, pages→page: 계약의 단수형 키와 JSON 경로를 맞춘다
            out = []
            for seg in p.split("."):
                if seg.endswith("ies"): seg = seg[:-3] + "y"
                elif seg.endswith("s") and len(seg) > 2: seg = seg[:-1]
                out.append(seg)
            return ".".join(out)
        import fnmatch
        # 계약 키 형식: "p1.card.label", "slides[].num", "scene*.head*", "ui.*" 모두 지원
        pats = [(norm(k.replace("[]", "")), n) for k, n in limits.items() if isinstance(n, int)]
        over = []
        for path, v in walk(rd):
            if not isinstance(v, str):
                continue
            np_ = norm(path)
            n = next((n for k, n in pats if fnmatch.fnmatchcase(np_, k)), None)
            if n is not None and len(v) > n:
                over.append((path, len(v), n, v[:30]))
        if over:
            print("주의: 글자 수 한도 초과 의심(엔진 검증으로 최종 확인):")
            for p in over[:20]:
                print("  ", p)
        else:
            print("통과: 계약의 maxChars 대략 점검")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
