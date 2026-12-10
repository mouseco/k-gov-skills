#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fast lookup helper for KOSAF internal rules on ALIO."""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BASE = "https://www.alio.go.kr"
ORG = "한국장학재단"

PINNED = {
    "한국장학재단 정관": {"seq":"19891", "hint":"목적·이사회 권한"},
    "인공지능 및 데이터 기반 행정 활성화에 관한 규칙": {"seq":"49514", "hint":"AI 위원회 제6조·제7조"},
    "정보화 업무 관리규칙": {"seq":"22642", "hint":"정보화전략·SW 과업심의위원회"},
    "내규관리규정": {"seq": "21756", "hint": "내규 제·개정·폐지, 규정심의위원회"},
    "위임전결규칙": {"seq": "20239", "hint": "결재권자·전결권자·이사장 결재 여부"},
    "내규관리규정 시행규칙": {"seq": "21778", "hint": "내규관리 세부 절차"},
    "계약사무규칙": {"seq": "21065", "hint": "계약·입찰·수의계약·재입찰"},
    "감사규정": {"seq": "22788", "hint": "감사 근거·감사기구·감사업무 권한"},
    "감사업무지침": {"seq": "22828", "hint": "감사업무 처리 세부 절차"},
    "문서관리규칙": {"seq": "21218", "hint": "공문·문서·시행·보존·결재 문서 관리"},
    "일상감사 및 사후공람지침": {"seq": "22856", "hint": "일상감사·사후공람 대상 판단"},
}

QUERY_HINTS = [
    ("인공지능|AI|데이터 기반", ["인공지능 및 데이터 기반 행정 활성화에 관한 규칙"]),
    ("정보화|과업심의|SW사업", ["정보화 업무 관리규칙"]),
    ("일상감사|사후공람|감사대상|공람", ["일상감사 및 사후공람지침", "감사규정", "감사업무지침"]),
    ("이사장|전결|결재|공문|문서", ["위임전결규칙", "문서관리규칙", "일상감사 및 사후공람지침"]),
    ("내규|규정|지침|제정|개정|폐지|규정심의", ["내규관리규정", "내규관리규정 시행규칙", "일상감사 및 사후공람지침"]),
    ("계약|입찰|수의계약|재입찰|추정가격|용역", ["계약사무규칙", "일상감사 및 사후공람지침"]),
    ("채용|포상|인사", ["일상감사 및 사후공람지침"]),
    ("예산|결산|예비비|전용|이월|업무추진비|회의비", ["일상감사 및 사후공람지침"]),
]

@dataclass
class FileInfo:
    file_no: str
    file_name: str


def fetch_json(path: str, params: dict[str, str] | None = None) -> dict:
    url = BASE + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def parse_bfiles(bfiles: str | None) -> list[FileInfo]:
    out: list[FileInfo] = []
    if not bfiles:
        return out
    for part in bfiles.split(","):
        if "|" not in part:
            continue
        no, name = part.split("|", 1)
        out.append(FileInfo(no.strip(), name.strip()))
    return out


def year_key(name: str) -> tuple[int, int, int, int]:
    match = re.search(r"(20\d{2})\s*년(?:도)?(?:\s*(\d{1,2})\s*월)?(?:\s*(\d{1,2})\s*일)?", name)
    if not match:
        match = re.search(r"(20\d{2})[.\-/](\d{1,2})[.\-/](\d{1,2})", name)
    return (int(match[1]), int(match[2] or 0), int(match[3] or 0), len(name)) if match else (0, 0, 0, len(name))


def latest_file(files: list[FileInfo]) -> FileInfo | None:
    if not files:
        return None
    return sorted(files, key=lambda f: year_key(f.file_name))[-1]


def detail(seq: str) -> dict:
    data = fetch_json("/occasional/findRuleDtl.json", {"seq": seq}).get("data") or {}
    files = parse_bfiles(data.get("bFiles"))
    latest = latest_file(files)
    return {
        "seq": seq,
        "title": data.get("title"),
        "org": data.get("pname"),
        "retryRvsnYmd": data.get("retryRvsnYmd"),
        "detailUrl": f"{BASE}/occasional/ruleDtl.do?seq={seq}&type=apbaNa&word={urllib.parse.quote(ORG)}&pageNo=1",
        "files": [f.__dict__ for f in files],
        "latestFile": latest.__dict__ if latest else None,
        "downloadUrl": f"{BASE}/download/rulefiledown.json?fileNo={latest.file_no}" if latest else None,
    }


def search_rules(query: str, pages: int = 20) -> list[dict]:
    results: list[dict] = []
    for page in range(1, pages + 1):
        res = fetch_json("/occasional/findRuleList.json", {"type": "apbaNa", "word": ORG, "pageNo": str(page)})
        rows = ((res.get("data") or {}).get("result") or [])
        if not rows:
            break
        for row in rows:
            title = row.get("title", "")
            if not query or query in title or re.search(query, title, re.I):
                results.append({k: row.get(k) for k in ["title", "seq", "idate", "insdRuleDivis", "pname"]})
    return results


def suggest(query: str) -> list[dict]:
    ordered: list[str] = []
    for pattern, titles in QUERY_HINTS:
        if re.search(pattern, query):
            ordered.extend(titles)
    for title in PINNED:
        if query in title or title in query:
            ordered.insert(0, title)
    seen = set()
    out = []
    for title in ordered:
        if title in seen:
            continue
        seen.add(title)
        item = dict(PINNED[title])
        item["title"] = title
        out.append(item)
    return out


def main() -> int:
    p = argparse.ArgumentParser(description="KOSAF ALIO internal-rule fast lookup")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suggest", help="suggest pinned KOSAF rules for a Korean query")
    s.add_argument("query")
    s.add_argument("--json", action="store_true", help="emit JSON only")
    d = sub.add_parser("detail", help="show ALIO rule detail by seq or pinned title")
    d.add_argument("target")
    d.add_argument("--json", action="store_true", help="emit JSON only")
    q = sub.add_parser("search", help="search KOSAF ALIO rule titles")
    q.add_argument("query", nargs="?", default="")
    q.add_argument("--pages", type=int, default=20)
    q.add_argument("--json", action="store_true", help="emit JSON only")
    args = p.parse_args()

    if args.cmd == "suggest":
        data = suggest(args.query)
    elif args.cmd == "detail":
        seq = PINNED.get(args.target, {}).get("seq", args.target)
        data = detail(seq)
    else:
        data = search_rules(args.query, args.pages)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        if isinstance(data, list):
            for x in data:
                print(f"- {x.get('title')} | seq={x.get('seq')} | {x.get('hint') or x.get('idate') or ''}")
        else:
            print(json.dumps(data, ensure_ascii=False, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
