#!/usr/bin/env python3
"""ALIO 숫자로 '공공기관 번호표' 비교 카드 페이지(HTML 한 장)를 만든다.

  python build_card.py --output card.html
  python build_card.py --output card.html --org 한국장학재단 --org 근로복지공단

만든 파일은 인터넷 없이 열리고, 화면에서 기관·항목을 바꾸고 그림으로 저장할 수 있다.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import sys
from decimal import Decimal
from pathlib import Path

import alio_compare as alio

ASSETS = Path(__file__).resolve().parents[1] / "assets"
# step은 줄을 나누는 칸의 너비(원래 단위)다.
METRICS = [
    {"id": "20601-GI0208", "label": "신입 초임", "title": "신입사원 초임, 우리는 몇 번?", "source": "신입사원 초임 합계", "unit": "천원", "step": 1000},
    {"id": "20601-GI0101", "label": "평균보수", "title": "직원 평균보수, 우리는 몇 번?", "source": "일반정규직 1인당 평균 보수액", "unit": "천원", "step": 3000},
    {"id": "21401-GI0103", "label": "남성 육아휴직", "title": "남성 육아휴직 사용률, 몇 번?", "source": "남성 육아휴직 사용률", "unit": "%", "step": 4},
]


def number(text: str | None) -> float | int | None:
    if text is None:
        return None
    value = Decimal(text)
    return int(value) if value == value.to_integral_value() else float(value)


def build_data(tables: list[dict], orgs: list[str], checked: str) -> dict:
    years = {alio.pick_year(table, None) for table in tables}
    if len(years) != 1:
        raise alio.AlioError(f"항목마다 최근 연도가 다릅니다: {sorted(years)}")
    year = years.pop()
    old = min(int(y) for y in tables[0]["rows"][0]["values"])
    metrics = []
    for metric, table in zip(METRICS, tables):
        if table["unit"] != metric["unit"]:
            raise alio.AlioError(f"{metric['source']}의 단위가 {metric['unit']}에서 {table['unit']}(으)로 바뀌었습니다.")
        metrics.append({**{k: metric[k] for k in ("id", "label", "title", "source", "step")}, "money": metric["unit"] == "천원",
                        "rows": [[r["name"], r["type"], number(r["values"][str(old)]), number(r["values"][str(year)])] for r in table["rows"]]})
    defaults = [alio.pick_org(tables[0]["rows"], name)["name"] for name in orgs]
    return {"year": year, "oldYear": old, "checked": checked, "defaults": (defaults + [""])[:2], "metrics": metrics}


def build_html(data: dict) -> str:
    html = (ASSETS / "card.html").read_text(encoding="utf-8")
    for mark, name in (("__FONT_SIGN__", "card-sign.woff2"), ("__FONT_BODY__", "card-body.woff2")):
        html = html.replace(mark, base64.b64encode((ASSETS / name).read_bytes()).decode())
    return html.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--org", action="append", help="처음 보여 줄 기관. 두 곳까지")
    parser.add_argument("--refresh", action="store_true", help="오늘 받은 자료를 무시하고 다시 받는다")
    args = parser.parse_args()
    orgs = args.org or ["한국철도공사", "인천국제공항공사"]
    try:
        if len(orgs) > 2:
            raise alio.AlioError("--org는 두 곳까지 쓸 수 있습니다.")
        tables = [alio.cached(f"table-{m['id']}", args.refresh, lambda m=m: alio.load_table(m["id"])) for m in METRICS]
        args.output.write_text(build_html(build_data(tables, orgs, dt.date.today().isoformat())), encoding="utf-8")
    except (alio.AlioError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"만듦: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
