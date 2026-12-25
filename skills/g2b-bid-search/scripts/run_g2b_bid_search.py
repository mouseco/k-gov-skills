#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import textwrap
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


BASE_URL = "https://apis.data.go.kr/1230000/ad/BidPublicInfoService"
ENV_NAME = "NARAJANGTEO_SERVICE_KEY"
OPS = {
    "service": ("getBidPblancListInfoServc", "용역"),
    "goods": ("getBidPblancListInfoThng", "물품"),
    "construction": ("getBidPblancListInfoCnstwk", "공사"),
}
# 나라장터는 한 번에 달력 기준 7일까지만 받는다(넘으면 07 입력범위값 초과 에러).
MAX_WINDOW_DAYS = 7


class G2BError(RuntimeError):
    pass


def request_json(url: str, timeout: int = 30) -> Any:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "k-gov-skills-g2b-bid-search/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            body = resp.read().decode(charset, errors="replace")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        raise G2BError(f"HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise G2BError(f"request failed: {exc.reason}") from exc
    try:
        return json.loads(body)
    except json.JSONDecodeError as exc:
        raise G2BError(f"JSON parse failed: {exc}") from exc


def get_service_key(args: argparse.Namespace) -> str:
    if args.service_key:
        return args.service_key.strip()
    value = os.environ.get(ENV_NAME)
    if value:
        return value.strip()
    raise G2BError(f"{ENV_NAME} environment variable is missing")


def parse_day(value: str) -> dt.date:
    try:
        return dt.datetime.strptime(value.replace("-", ""), "%Y%m%d").date()
    except ValueError as exc:
        raise G2BError(f"invalid date: {value} (use YYYY-MM-DD)") from exc


def resolve_period(args: argparse.Namespace) -> tuple[dt.date, dt.date]:
    if args.from_date or args.to_date:
        if not (args.from_date and args.to_date):
            raise G2BError("--from-date and --to-date must be used together")
        start, end = parse_day(args.from_date), parse_day(args.to_date)
        if start > end:
            raise G2BError("--from-date must not be later than --to-date")
        return start, end
    if args.days < 1:
        raise G2BError("--days must be 1 or more")
    end = dt.date.today()
    return end - dt.timedelta(days=args.days - 1), end


def split_windows(start: dt.date, end: dt.date) -> list[tuple[str, str]]:
    """기간을 최근부터 7일 이하로 나눈다. 조회 한도에 걸리면 오래된 구간이 빠진다."""
    windows = []
    while end >= start:
        begin = max(start, end - dt.timedelta(days=MAX_WINDOW_DAYS - 1))
        windows.append((begin.strftime("%Y%m%d0000"), end.strftime("%Y%m%d2359")))
        end = begin - dt.timedelta(days=1)
    return windows


def build_url(op: str, key: str, page: int, rows: int, start: str, end: str, title: str = "") -> str:
    params = {
        "serviceKey": key,
        "pageNo": page,
        "numOfRows": rows,
        "type": "json",
        "inqryDiv": "1",
        "inqryBgnDt": start,
        "inqryEndDt": end,
    }
    if title:
        op += "PPSSrch"
        params["bidNtceNm"] = title
    return f"{BASE_URL}/{op}?{urllib.parse.urlencode(params)}"


def response_parts(payload: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """정상 응답은 response, 오류 응답은 nkoneps...ResponseError 아래에 header가 있다."""
    for value in payload.values() if isinstance(payload, dict) else []:
        if isinstance(value, dict) and isinstance(value.get("header"), dict):
            return value["header"], value.get("body") or {}
    return {}, {}


def redact_url(url: str, key: str) -> str:
    return url.replace(urllib.parse.quote_plus(key), "<REDACTED>").replace(key, "<REDACTED>")


def money(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        return f"{int(float(str(value))):,}원"
    except ValueError:
        return str(value)


def first_nonempty(*values: Any) -> str:
    for value in values:
        if value not in (None, ""):
            return str(value)
    return ""


def attachments(row: dict[str, Any]) -> list[dict[str, str]]:
    docs: list[dict[str, str]] = []
    for idx in range(1, 11):
        url = row.get(f"ntceSpecDocUrl{idx}")
        name = row.get(f"ntceSpecFileNm{idx}")
        if url:
            docs.append({"name": str(name or f"attachment-{idx}"), "url": str(url)})
    return docs


def normalize_row(row: dict[str, Any], kind_key: str, kind_label: str) -> dict[str, Any]:
    budget = first_nonempty(row.get("asignBdgtAmt"), row.get("bdgtAmt"), row.get("presmptPrce"))
    task_hint = " / ".join(
        part
        for part in [
            row.get("pubPrcrmntLrgClsfcNm"),
            row.get("pubPrcrmntMidClsfcNm"),
            row.get("pubPrcrmntClsfcNm"),
            row.get("srvceDivNm"),
            row.get("dtilPrdctClsfcNoNm"),
        ]
        if part
    )
    return {
        "kind": kind_key,
        "kind_label": kind_label,
        "notice_no": row.get("bidNtceNo") or "",
        "notice_order": row.get("bidNtceOrd") or "",
        "title": row.get("bidNtceNm") or "",
        "notice_org": row.get("ntceInsttNm") or "",
        "demand_org": row.get("dminsttNm") or "",
        "posted_at": row.get("bidNtceDt") or "",
        "bid_start": row.get("bidBeginDt") or "",
        "bid_close": row.get("bidClseDt") or "",
        "open_at": row.get("opengDt") or "",
        "budget": budget,
        "budget_text": money(budget),
        "estimated_price": money(row.get("presmptPrce")),
        "bid_method": row.get("bidMethdNm") or "",
        "contract_method": row.get("cntrctCnclsMthdNm") or "",
        "award_method": row.get("sucsfbidMthdNm") or "",
        "task_hint": task_hint,
        "detail_url": row.get("bidNtceDtlUrl") or row.get("bidNtceUrl") or "",
        "attachments": attachments(row),
        "raw": row,
    }


def match_query(item: dict[str, Any], query: str) -> bool:
    if not query:
        return True
    q = query.lower()
    haystack = " ".join(
        str(item.get(key) or "")
        for key in ["title", "notice_org", "demand_org", "task_hint", "bid_method", "contract_method"]
    ).lower()
    haystack += " " + " ".join(att["name"].lower() for att in item.get("attachments", []))
    return q in haystack


def search(args: argparse.Namespace) -> dict[str, Any]:
    key = get_service_key(args)
    start, end = resolve_period(args)
    windows = split_windows(start, end)
    title = args.query if args.scope == "title" else ""
    kind_keys = list(OPS) if args.kind == "all" else [args.kind]
    all_results: list[dict[str, Any]] = []
    calls: list[str] = []
    totals: dict[str, Any] = {}

    if min(args.page, args.max_pages, args.per_page) < 1 or args.limit < 0:
        raise G2BError("invalid page, page size, page budget or display limit")
    if args.page > 1 and len(windows) > 1:
        raise G2BError(f"--page works only within {MAX_WINDOW_DAYS} days; raise --max-pages instead")
    coverage = {}
    for kind_key in kind_keys:
        op, label = OPS[kind_key]
        collected = set()
        pages = 0
        windows_done = 0
        for window_start, window_end in windows:
            if args.dry_run:
                calls.append(redact_url(build_url(op, key, args.page, args.per_page, window_start, window_end, title), key))
                continue
            seen = set()
            first_total = None
            stable = True
            page = args.page
            while pages < args.max_pages:
                url = build_url(op, key, page, args.per_page, window_start, window_end, title)
                calls.append(redact_url(url, key))
                header, body = response_parts(request_json(url, timeout=args.timeout))
                if str(header.get("resultCode")) != "00":
                    message = header.get("resultMsg") or "응답에 결과 코드가 없음"
                    raise G2BError(f"{label} 조회 실패 [{header.get('resultCode') or '?'}] {message}")
                items = body.get("items") or []
                if isinstance(items, dict):
                    items = [items]
                pages += 1
                raw_total = body.get("totalCount")
                total = int(str(raw_total)) if str(raw_total).isdigit() else None
                if page == args.page:
                    first_total = total
                    totals[kind_key] = totals.get(kind_key, 0) + (total or 0)
                stable = stable and total == first_total
                before = len(seen)
                for row in items:
                    identity = (row.get("bidNtceNo"), row.get("bidNtceOrd")) if row.get("bidNtceNo") else json.dumps(row, sort_keys=True)
                    if identity in seen:
                        continue
                    seen.add(identity)
                    if identity in collected:
                        continue
                    collected.add(identity)
                    normalized = normalize_row(row, kind_key, label)
                    # 공고명 검색은 서버가 이미 걸렀으므로 여기서 다시 버리지 않는다.
                    if title or match_query(normalized, args.query):
                        all_results.append(normalized)
                if total is not None and len(seen) >= total:
                    windows_done += stable and args.page == 1 and len(seen) == total
                    break
                if len(seen) == before or not items:
                    break
                page += 1
        coverage[kind_key] = {
            "start_page": args.page,
            "pages": pages,
            "scanned": len(collected),
            "windows": len(windows),
            "windows_complete": windows_done,
            "complete": windows_done == len(windows),
        }

    all_results.sort(key=lambda item: item.get("bid_close") or item.get("posted_at") or "")
    matched = len(all_results)
    if args.limit:
        all_results = all_results[: args.limit]
    return {
        "period": {"from": start.isoformat(), "to": end.isoformat()},
        "kind": args.kind,
        "query": args.query,
        "scope": args.scope,
        "total_counts": totals,
        "coverage": coverage, "complete": all(c['complete'] for c in coverage.values()),
        "scanned": sum(c['scanned'] for c in coverage.values()), "matched": matched, "displayed": len(all_results),
        "results": all_results,
        "request_urls": calls,
        "dry_run": bool(args.dry_run),
    }


def as_text(result: dict[str, Any]) -> str:
    if result.get("dry_run"):
        return "요청 URL:\n" + "\n".join(result["request_urls"])
    lines = [
        f"조회기간: {result['period']['from']} ~ {result['period']['to']}",
        f"검색어: {result['query'] or '-'} / 유형: {result['kind']} / 범위: {'공고명' if result['scope'] == 'title' else '공고명·기관·분류·첨부명'}",
        ('전체 조회' if result['complete'] else '일부 조회') + f" · 확인 {result['scanned']}건 / 일치 {result['matched']}건 / 표시 {result['displayed']}건",
        *(['일부 조회 범위에서 미발견'] if not result['complete'] and not result['matched'] else []),
    ]
    for idx, item in enumerate(result["results"], start=1):
        att = item.get("attachments") or []
        first_att = f"{att[0]['name']} {att[0]['url']}" if att else "-"
        hint = textwrap.shorten(item.get("task_hint") or "-", width=120, placeholder="...")
        lines.extend(
            [
                "",
                f"{idx}. {item.get('title')}",
                f"- 유형: {item.get('kind_label')}",
                f"- 수요기관: {item.get('demand_org') or '-'} / 공고기관: {item.get('notice_org') or '-'}",
                f"- 예산/추정가격: {item.get('budget_text') or item.get('estimated_price') or '-'}",
                f"- 입찰마감: {item.get('bid_close') or '-'} / 개찰: {item.get('open_at') or '-'}",
                f"- 계약/낙찰: {item.get('contract_method') or '-'} / {item.get('award_method') or '-'}",
                f"- 과업 힌트: {hint}",
                f"- 상세: {item.get('detail_url') or '-'}",
                f"- 첨부: {first_att}",
            ]
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Search Korean G2B bid notices")
    parser.add_argument("--timeout", type=int, default=30)
    sub = parser.add_subparsers(dest="command", required=True)

    search_parser = sub.add_parser("search", help="search bid notices")
    search_parser.add_argument("--query", default="", help="keyword to find")
    search_parser.add_argument("--scope", choices=["title", "all"], default="title", help="title: server-side notice-name search; all: scan every notice and also match organizations, categories and attachments")
    search_parser.add_argument("--kind", choices=["service", "goods", "construction", "all"], default="service")
    search_parser.add_argument("--days", type=int, default=7, help="last N days including today; long periods are split automatically")
    search_parser.add_argument("--from-date", help="YYYY-MM-DD")
    search_parser.add_argument("--to-date", help="YYYY-MM-DD")
    search_parser.add_argument("--page", type=int, default=1)
    search_parser.add_argument("--max-pages", type=int, default=10, help="total page budget per kind")
    search_parser.add_argument("--per-page", type=int, default=100)
    search_parser.add_argument("--limit", type=int, default=10)
    search_parser.add_argument("--service-key", help="override service key; prefer NARAJANGTEO_SERVICE_KEY env")
    search_parser.add_argument("--dry-run", action="store_true")
    search_parser.add_argument("--text", action="store_true")
    search_parser.add_argument("--json", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        result = search(args)
    except G2BError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.text:
        print(as_text(result))
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
