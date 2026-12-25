#!/usr/bin/env python3
"""ALIO 통계에서 공시 항목 하나를 골라 전체 공공기관의 최근 6년 숫자를 받고 순위를 매긴다.

  python alio_compare.py items 평균보수
  python alio_compare.py compare 20601-GI0101 --org 한국장학재단
  python alio_compare.py compare 20601-GI0101 --type 준정부기관 --top 10 --csv out.csv

표준 라이브러리만 쓴다. 받은 자료는 하루 동안 ~/.cache/k-gov-skills/alio 에 두고 다시 쓴다.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

BASE = "https://www.alio.go.kr/statisticsSearch"
PAGE_URL = f"{BASE}/singleStatisticsSearch.do"
PAGE_SIZE = 100  # 서버가 한 번에 주는 최대 건수
CACHE_DIR = Path.home() / ".cache" / "k-gov-skills" / "alio"


class AlioError(RuntimeError):
    pass


def fetch(url: str, tries: int = 3) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            if attempt == tries - 1:
                raise AlioError(f"알리오에 연결하지 못했습니다: {exc}") from exc
            time.sleep(1 + attempt)
    raise AssertionError


def fetch_data(path: str, **params: Any) -> Any:
    url = f"{BASE}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    try:
        payload = json.loads(fetch(url))
    except json.JSONDecodeError as exc:
        raise AlioError("알리오 응답이 JSON이 아닙니다. 점검 중이거나 주소가 바뀌었을 수 있습니다.") from exc
    if payload.get("status") != "success":
        raise AlioError(f"알리오 오류: {payload.get('message') or payload.get('status')}")
    return payload.get("data")


def cached(name: str, refresh: bool, load) -> Any:
    """오늘 받은 자료가 있으면 그대로 쓴다."""
    path = CACHE_DIR / f"{name}.json"
    today = dt.date.today().isoformat()
    if not refresh:
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if saved["fetched"] == today:
                return saved["data"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
    data = load()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps({"fetched": today, "data": data}, ensure_ascii=False), encoding="utf-8")
    temp.replace(path)
    return data


def load_items() -> list[dict[str, str]]:
    """숫자가 붙는 맨 아래 항목만 '분류 > 항목' 경로와 함께 돌려준다."""
    nodes = fetch_data("findItemTreeList.json") or []
    by_id = {node["id"]: node for node in nodes}
    parents = {node["pId"] for node in nodes}
    items = []
    for node in nodes:
        if node["id"] in parents or not node.get("itmsNo"):
            continue
        names, current = [], node
        while current:
            names.insert(0, " ".join(current["name"].split()))
            current = by_id.get(current["pId"])
        items.append({"id": f"{node['reportFormNo']}-{node['itmsNo']}", "path": " > ".join(names)})
    if not items:
        raise AlioError("공시 항목 목록이 비어 있습니다.")
    return items


def load_latest_year() -> int:
    match = re.search(r'GB_alioYear\s*=\s*"(\d{4})"', fetch(PAGE_URL))
    if not match:
        raise AlioError("알리오 기준 연도를 찾지 못했습니다. 연도를 추측하지 않고 멈춥니다.")
    return int(match.group(1))


def load_rows(item_id: str) -> list[dict[str, Any]]:
    form, item = item_id.split("-", 1)
    rows: dict[str, dict[str, Any]] = {}
    page, pages, total = 1, 1, 0
    while page <= pages:
        data = fetch_data("findSingleItemSearchList.json", pageNo=page, countPerPage=PAGE_SIZE,
                          reportFormNo=form, itemNo=item)
        pages, total = data["page"]["totalPage"], data["page"]["totalCount"]
        for row in data["result"] or []:
            before = rows.setdefault(row["apbaId"], row)
            if any(before.get(f"yy{n}") != row.get(f"yy{n}") for n in range(6)):
                raise AlioError(f"이 항목은 한 기관에 값이 여러 줄이라({row['apbaNa']} 등) 순위를 매길 수 없습니다. "
                                "기관별 공시 원문에서 확인하세요.")
        page += 1
    if len(rows) != total:
        raise AlioError(f"전체 {total}곳 중 {len(rows)}곳만 받았습니다. --refresh로 다시 시도하세요.")
    return list(rows.values())


def load_table(item_id: str) -> dict[str, Any]:
    latest = load_latest_year()
    raw = load_rows(item_id)
    if not raw:
        raise AlioError("이 항목에는 공시된 숫자가 없습니다.")
    units = {row["itmsUnitNm"] for row in raw}
    if len(units) != 1:
        raise AlioError(f"기관마다 단위가 달라 비교할 수 없습니다: {', '.join(map(str, units))}")
    return {
        "latest_year": latest,
        "unit": units.pop() or "",
        "rows": [{
            "id": row["apbaId"],
            "name": row["apbaNa"],
            "type": row["apbaTypeNm"],
            "ministry": row["jidtDptmNa"],
            "affiliated": row.get("subFlag") == "Y",
            # yy0이 알리오 기준 연도이고 숫자가 커질수록 한 해씩 이전이다.
            "values": {str(latest - n): number_text(row.get(f"yy{n}")) for n in range(6)},
        } for row in raw],
    }


def number_text(value: Any) -> str | None:
    """'-'와 빈칸은 값 없음으로 둔다. 원문 숫자는 바꾸지 않는다."""
    text = str(value if value is not None else "").replace(",", "").strip()
    try:
        return text if Decimal(text).is_finite() else None
    except InvalidOperation:
        return None


def squash(text: str) -> str:
    return re.sub(r"[\s·.,()\[\]]+", "", text).lower()


def search_items(items: list[dict[str, str]], query: str) -> list[dict[str, str]]:
    words = [squash(word) for word in query.split()]
    return [item for item in items if all(word in squash(item["path"]) for word in words)]


def pick_item(items: list[dict[str, str]], query: str) -> dict[str, str]:
    for item in items:
        if item["id"].lower() == query.strip().lower():
            return item
    found = search_items(items, query)
    if len(found) == 1:
        return found[0]
    if not found:
        raise AlioError(f"'{query}'에 맞는 항목이 없습니다. items 명령으로 찾아보세요.")
    listing = "\n".join(f"  {item['id']}  {item['path']}" for item in found[:15])
    more = f"\n  … 외 {len(found) - 15}개" if len(found) > 15 else ""
    raise AlioError(f"항목이 {len(found)}개 맞습니다. 번호로 하나를 고르세요.\n{listing}{more}")


def pick_org(rows: list[dict[str, Any]], query: str) -> dict[str, Any]:
    exact = [row for row in rows if squash(row["name"]) == squash(query)]
    found = exact or [row for row in rows if squash(query) in squash(row["name"])]
    if len(found) == 1:
        return found[0]
    if not found:
        raise AlioError(f"이 항목의 비교 대상에 '{query}'이(가) 없습니다. 정식 기관명과 --type·--ministry 조건을 확인하세요.")
    raise AlioError(f"'{query}'에 맞는 기관이 여러 곳입니다: " + ", ".join(row["name"] for row in found[:15]))


def pick_year(table: dict[str, Any], wanted: int | None) -> int:
    latest = table["latest_year"]
    if wanted is not None:
        if not latest - 5 <= wanted <= latest:
            raise AlioError(f"연도는 {latest - 5}~{latest} 중에서 고르세요.")
        return wanted
    # 기준 연도 칸은 예산이거나 아직 비어 있을 수 있어 그 전 해부터 본다.
    for year in range(latest - 1, latest - 6, -1):
        if any(Decimal(row["values"][str(year)] or 0) for row in table["rows"]):
            return year
    return latest - 1


def compare(table: dict[str, Any], item: dict[str, str], args: argparse.Namespace) -> dict[str, Any]:
    year = pick_year(table, args.year)
    rows = table["rows"]
    if args.type:
        rows = [row for row in rows if squash(args.type) in squash(row["type"])]
    if args.ministry:
        rows = [row for row in rows if squash(args.ministry) in squash(row["ministry"] or "")]
    if not rows:
        raise AlioError("조건에 맞는 기관이 없습니다.")
    chosen = [pick_org(rows, name)["id"] for name in args.org or []]

    def value(row: dict[str, Any]) -> Decimal | None:
        text = row["values"][str(year)]
        return None if text is None else Decimal(text)

    zero = sum(value(row) == 0 for row in rows)
    ranked = [row for row in rows if value(row) is not None and not (args.exclude_zero and value(row) == 0)]
    ranked.sort(key=lambda row: (value(row) if args.asc else -value(row), row["name"]))
    ranks: dict[str, int] = {}
    previous = None
    for index, row in enumerate(ranked, 1):
        if previous is not None and value(row) == value(previous):
            ranks[row["id"]] = ranks[previous["id"]]  # 같은 값은 같은 순위
        else:
            ranks[row["id"]] = index
        previous = row

    def output(row: dict[str, Any]) -> dict[str, Any]:
        return {"rank": ranks.get(row["id"]), **row, "value": row["values"][str(year)]}

    latest = table["latest_year"]
    notes = [f"{latest}년 값은 항목에 따라 예산이거나 아직 공시 전(0)이라 확정치가 아닐 수 있습니다."]
    if zero:
        action = "순위에서 뺐습니다" if args.exclude_zero else "순위에 넣었습니다(--exclude-zero로 제외)"
        notes.append(f"0으로 나온 {zero}곳은 {action}. 0에는 실제 0과 '해당 없음'이 섞여 있을 수 있습니다.")
    return {
        "item": item, "year": year, "unit": table["unit"],
        "order": "asc" if args.asc else "desc",
        "filters": {"type": args.type, "ministry": args.ministry, "exclude_zero": args.exclude_zero},
        "institutions": len(rows), "ranked": len(ranked), "zero": zero,
        "median": str(statistics.median(value(row) for row in ranked)) if ranked else None,
        "selected": [output(row) for row in rows if row["id"] in chosen],
        "rows": [output(row) for row in ranked] + [output(row) for row in rows if row["id"] not in ranks],
        "notes": notes, "source": PAGE_URL, "checked": dt.date.today().isoformat(),
    }


def show(text: str | None) -> str:
    return "-" if text is None else f"{Decimal(text):,f}"


def render(result: dict[str, Any], top: int) -> str:
    unit = result["unit"]
    lines = [
        result["item"]["path"],
        f"{result['year']}년 · {'낮은' if result['order'] == 'asc' else '높은'} 순 · "
        f"{result['ranked']}곳 순위 · 중앙값 {show(result['median'])}{unit}",
        "",
    ]
    for row in result["selected"]:
        rank = f"{result['ranked']}곳 중 {row['rank']}위" if row["rank"] else "순위 없음"
        lines += [f"[{row['name']}] {show(row['value'])}{unit} · {rank}",
                  "  " + " → ".join(f"{year} {show(v)}" for year, v in sorted(row["values"].items())), ""]
    for row in result["rows"][:top]:
        lines.append(f"{row['rank'] or '-':>4}  {row['name']}  {show(row['value'])}{unit}  ({row['type']})")
    lines += [""] + [f"※ {note}" for note in result["notes"]]
    lines.append(f"출처: ALIO 항목별 통계 {result['source']} (확인일 {result['checked']}, 항목 {result['item']['id']})")
    return "\n".join(lines)


def write_csv(result: dict[str, Any], path: Path) -> None:
    years = sorted(result["rows"][0]["values"])
    with path.open("w", encoding="utf-8-sig", newline="") as handle:  # 엑셀에서 한글이 깨지지 않게
        writer = csv.writer(handle)
        writer.writerow([f"{result['year']}년 순위", "기관명", "기관유형", "주무부처", "부설기관", *[f"{y}년({result['unit']})" for y in years]])
        for row in result["rows"]:
            writer.writerow([row["rank"] or "", row["name"], row["type"], row["ministry"],
                             "Y" if row["affiliated"] else "", *[row["values"][y] or "" for y in years]])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    items = sub.add_parser("items", help="공시 항목 찾기")
    items.add_argument("query", nargs="*", help="낱말을 여러 개 쓰면 모두 들어간 항목만 찾는다")
    comp = sub.add_parser("compare", help="전체 기관 숫자와 순위")
    comp.add_argument("item", help="항목 번호(예: 20601-GI0101) 또는 하나로 좁혀지는 검색어")
    comp.add_argument("--org", action="append", help="순위를 볼 기관. 여러 번 쓸 수 있다")
    comp.add_argument("--year", type=int, help="기본값은 값이 있는 가장 최근의 지난해")
    comp.add_argument("--type", help="기관유형. 예: 준정부기관, 공기업, 기타공공기관")
    comp.add_argument("--ministry", help="주무부처")
    comp.add_argument("--asc", action="store_true", help="낮은 값이 1위")
    comp.add_argument("--exclude-zero", action="store_true", help="0인 기관을 순위에서 뺀다")
    comp.add_argument("--top", type=int, default=10, help="글로 보여 줄 기관 수")
    comp.add_argument("--csv", type=Path, help="전체 기관 표를 CSV로 저장")
    for command in (items, comp):
        command.add_argument("--json", action="store_true", help="JSON으로 출력")
        command.add_argument("--refresh", action="store_true", help="오늘 받은 자료를 무시하고 다시 받는다")
    return parser


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args()
    try:
        items = cached("items", args.refresh, load_items)
        if args.command == "items":
            found = search_items(items, " ".join(args.query))
            if args.json:
                print(json.dumps(found, ensure_ascii=False, indent=2))
            else:
                print("\n".join(f"{item['id']}  {item['path']}" for item in found) or "맞는 항목이 없습니다.")
            return 0
        item = pick_item(items, args.item)
        table = cached(f"table-{item['id']}", args.refresh, lambda: load_table(item["id"]))
        result = compare(table, item, args)
        if args.csv:
            write_csv(result, args.csv)
        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result, max(args.top, 0)))
        if args.csv:
            print(f"CSV 저장: {args.csv}", file=sys.stderr)
        return 0
    except (AlioError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
