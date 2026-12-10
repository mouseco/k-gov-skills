#!/usr/bin/env python3
"""Lightweight validation for deep-research-pro markdown reports."""
from __future__ import annotations

from evidence import inspect
import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_HEADINGS = [
    "핵심 요약",
    "출처",
    "조사 방법",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("report", nargs="?")
    parser.add_argument("--gaps",type=Path,help="List unresolved questions from the evidence ledger")
    parser.add_argument("--min-sources", type=int, default=1)
    parser.add_argument(
        "--require-pdf-evidence",
        action="store_true",
        help="Require evidence that at least one PDF or attachment body was inspected.",
    )
    parser.add_argument(
        "--require-analysis-depth",
        action="store_true",
        help="Check analysis sections for the selected mode.",
    )
    parser.add_argument('--mode', choices=['explore','decision'], default='explore')
    args = parser.parse_args()

    if not args.report and not args.gaps: parser.error('specify report or --gaps ledger.json')
    ledger=args.gaps or Path(args.report).with_name('ledger.json')
    try:
        refs, urls, gaps, questions = inspect(ledger)
    except (KeyError, ValueError, OSError, TypeError, AttributeError) as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False)); return 2
    if args.gaps:
        print(json.dumps(gaps,ensure_ascii=False,indent=2)); return 0
    path = Path(args.report)
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    missing = [h for h in REQUIRED_HEADINGS if h not in text]
    cited=set(re.findall(r'\[(S[1-9]\d*)\]',text))
    needed={r for q in questions for r in q['evidence']}
    cited_urls={refs[r]['url'].split('#')[0] for r in cited if r in refs}
    source_count=min(len(urls), len(cited_urls))
    single_source_flag = any(k in text for k in ['단일 출처','추가 확인 필요','한계'])
    pdf_evidence=any(refs[r].get('type')=='pdf' and re.search(r'(?:p\.|쪽|page)\s*\d|\d+\s*쪽',refs[r]['locator'],re.I) for r in cited if r in refs)
    if args.mode == 'explore':
        analysis_depth = (any(q.get('role')=='explanation' and q['evidence'] and set(q['evidence'])<=cited for q in questions)
                          and any(q.get('role')=='qualification' and ((q['evidence'] and set(q['evidence'])<=cited) or (q.get('stop_reason') and q['stop_reason'] in text)) for q in questions))
    else:
        analysis_depth = all(k in text for k in ['공통으로 확인된 점','결정 포인트','엇갈리거나 조심할 점'])

    ok = not missing and source_count >= args.min_sources and single_source_flag
    ok = ok and bool(cited) and cited <= refs.keys() and needed <= cited and all(q.get('stop_reason','').strip() for q in gaps)
    if args.require_pdf_evidence:
        ok = ok and pdf_evidence
    if args.require_analysis_depth:
        ok = ok and analysis_depth
    result = {
        "ok": ok,
        "report": str(path),
        "missing_headings": missing,
        "source_count_estimate": source_count,
        "has_limit_or_single_source_flag": single_source_flag,
        "has_pdf_evidence": pdf_evidence,
        "require_pdf_evidence": args.require_pdf_evidence,
        "has_analysis_depth": analysis_depth,
        "require_analysis_depth": args.require_analysis_depth,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
