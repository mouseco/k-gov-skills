#!/usr/bin/env python3
"""외부 서비스를 쓰는 스킬이 지금도 실제로 되는지 확인한다.

  python scripts/check_live.py
  python scripts/check_live.py --only kosis --json
  python scripts/check_live.py --require-all     인증키가 없어 건너뛴 것도 실패로 본다

단위시험은 모의 응답을 쓰므로 외부 서비스가 바뀌거나 멈춘 것을 잡지 못한다.
이 점검은 조회만 하고, 예약·결제·로그인은 하지 않는다. 표준 라이브러리만 쓴다.
종료 코드: 0 모두 정상, 1 실패 있음
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]
KEY_VARIABLES = ("DATA_GO_KR_API_KEY", "KSKILL_KOSIS_API_KEY", "OPEN_ASSEMBLY_API_KEY", "LAW_OC")


class Skip(Exception):
    pass


@dataclass
class Check:
    name: str
    label: str
    run: Callable[[int], str]


def redact(text: str) -> str:
    for name in KEY_VARIABLES:
        value = (os.environ.get(name) or "").strip()
        if len(value) >= 3:
            text = text.replace(value, "<REDACTED>")
    return re.sub(r"(?i)((?:serviceKey|apiKey|OC|KEY)=)[^&\s\"']+", r"\1<REDACTED>", text)


def need(name: str) -> None:
    if not (os.environ.get(name) or "").strip():
        raise Skip(f"{name} 없음")


def execute(command: list[str], timeout: int) -> str:
    # 출력을 파일로 받는다. 시간 초과 때 하위 프로세스가 파이프를 붙잡아 멈추는 일을 막는다.
    env = {**os.environ, "PYTHONUTF8": "1"}
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err, cwd=ROOT, env=env)
        try:
            code = process.wait(timeout)
        except subprocess.TimeoutExpired:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
            process.kill()
            process.wait()
            raise RuntimeError(f"{timeout}초 안에 끝나지 않음") from None
        out.seek(0)
        err.seek(0)
        stdout = out.read().decode("utf-8", errors="replace")
        stderr = err.read().decode("utf-8", errors="replace")
    if code:
        raise RuntimeError(" ".join((stderr.strip() or stdout.strip() or "내용 없음").split())[-300:])
    return stdout


def skill(path: str, *args: str) -> list[str]:
    return [sys.executable, "-X", "utf8", str(ROOT / "skills" / path), *args]


def expect(condition: object, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def g2b(timeout: int) -> str:
    need("DATA_GO_KR_API_KEY")
    # 14일은 서버 한도(7일)를 넘으므로 나눠 조회하는 기능까지 확인한다.
    data = json.loads(execute(skill("g2b-bid-search/scripts/run_g2b_bid_search.py", "search",
                                    "--query", "인공지능", "--days", "14", "--limit", "1"), timeout))
    expect(data.get("complete"), "기간 전체를 조회하지 못함")
    expect(data.get("matched") and data.get("results"), "14일 치 '인공지능' 공고가 0건")
    return f"14일 공고 {data['matched']}건"


def public_data(timeout: int) -> str:
    need("DATA_GO_KR_API_KEY")
    data = json.loads(execute(skill("public-data-finder/scripts/run_public_data_finder.py", "search",
                                    "--query", "장학금", "--limit", "1"), timeout))
    matched, total = data.get("match_count"), data.get("total_count")
    expect(isinstance(matched, int) and isinstance(total, int), "건수 항목이 없음")
    expect(0 < matched < total and data.get("results"), f"검색 건수가 이상함({matched}/{total})")
    expect(data["endpoint"]["source"] == "oas", "최신 목록 주소를 찾지 못해 예전 주소를 씀")
    return f"검색 {matched}건"


def kosis(timeout: int) -> str:
    need("KSKILL_KOSIS_API_KEY")
    data = json.loads(execute(skill("kosis-stats/scripts/run_kosis_stats.py", "search", "--query", "1인 가구",
                                    "--result-count", "1", "--direct", "--json"), timeout))
    expect(isinstance(data, list) and data and data[0].get("TBL_ID"), "통계표가 0건")
    return "통계표 검색 정상"


def assembly(timeout: int) -> str:
    need("OPEN_ASSEMBLY_API_KEY")
    data = json.loads(execute(skill("national-assembly-tracker/scripts/run_national_assembly_tracker.py", "bills",
                                    "--query", "인공지능", "--limit", "1", "--json"), timeout))
    expect(data.get("total_count") and data.get("results"), "의안이 0건")
    return f"의안 {data['total_count']}건"


def alio(timeout: int) -> str:
    text = execute(skill("alio/scripts/alio_compare.py", "compare", "20601-GI0101",
                         "--org", "한국장학재단", "--top", "1", "--refresh"), timeout)
    found = re.search(r"(\d+)곳 순위", text)
    expect(found and int(found.group(1)) >= 300, "순위에 든 기관이 300곳보다 적음")
    expect(re.search(r"\[한국장학재단\] [1-9][\d,]*천원", text), "기관 값을 읽지 못함")
    return f"{found.group(1)}개 기관"


def law_command() -> list[str]:
    custom = (os.environ.get("KGOV_LAW_COMMAND") or "").strip()
    if custom:
        return [custom]
    need("LAW_OC")
    found = shutil.which("korean-law")
    if not found:
        raise Skip("korean-law 명령 없음")
    return [found]


def law(timeout: int) -> str:
    command = law_command()
    text = execute([*command, "search_law", "--query", "관세법", "--display", "1"], timeout)
    mst = re.search(r"MST:\s*(\d+)", text)
    expect(mst, "법령 번호를 찾지 못함")
    article = execute([*command, "get_law_text", "--mst", mst.group(1), "--jo", "제38조"], timeout)
    expect("신고납부" in article, "관세법 제38조 본문을 읽지 못함")
    return "법령·조문 조회 정상"


def documented_node(document: str) -> int:
    found = re.search(r"Node\.js (\d+)", (ROOT / document).read_text(encoding="utf-8"))
    expect(found, f"{document}에 Node.js 버전 안내가 없음")
    return int(found.group(1))


def node_versions(timeout: int) -> str:
    seen = []
    for package, document in (("kordoc", "skills/read-hwp/SKILL.md"),
                              ("korean-law-mcp", "skills/korean-law-search/SKILL.md")):
        with urllib.request.urlopen(f"https://registry.npmjs.org/{package}/latest", timeout=timeout) as response:
            data = json.load(response)
        required = re.search(r"\d+", (data.get("engines") or {}).get("node", ""))
        guide = documented_node(document)
        expect(not required or int(required.group()) <= guide,
               f"{package} {data.get('version')}은 Node {required and required.group()} 이상인데 안내는 {guide}")
        seen.append(f"{package} {data.get('version')}")
    return ", ".join(seen)


CHECKS = [
    Check("g2b", "나라장터", g2b),
    Check("public-data", "공공데이터", public_data),
    Check("kosis", "KOSIS", kosis),
    Check("assembly", "국회 의안", assembly),
    Check("alio", "알리오", alio),
    Check("law", "법령", law),
    Check("node", "Node 버전 안내", node_versions),
]


def run_check(check: Check, timeout: int, retry_wait: float) -> dict[str, str]:
    result = {"name": check.name, "label": check.label}
    for attempt in range(2):
        try:
            return {**result, "status": "ok", "detail": check.run(timeout)}
        except Skip as exc:
            return {**result, "status": "skip", "detail": str(exc)}
        except Exception as exc:  # 한 서비스의 오류가 나머지 점검을 막지 않게 한다
            detail = redact(f"{exc}" or type(exc).__name__)
            if attempt == 0:
                time.sleep(retry_wait)  # 잠깐 끊긴 것은 실패로 알리지 않는다
    return {**result, "status": "fail", "detail": detail}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="외부 서비스를 쓰는 스킬을 실제로 조회해 확인한다.")
    parser.add_argument("--only", action="append", choices=[check.name for check in CHECKS])
    parser.add_argument("--timeout", type=int, default=60, help="조회 하나의 제한 시간(초)")
    parser.add_argument("--retry-wait", type=float, default=20, help="실패 뒤 다시 시도하기까지 쉬는 시간(초)")
    parser.add_argument("--require-all", action="store_true", help="건너뛴 점검도 실패로 본다")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    checks = [check for check in CHECKS if not args.only or check.name in args.only]
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda check: run_check(check, args.timeout, args.retry_wait), checks))
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for item in results:
            print(f"[{ {'ok': '정상', 'skip': '건너뜀', 'fail': '실패'}[item['status']] }] {item['label']}: {item['detail']}")
    bad = {"fail", "skip"} if args.require_all else {"fail"}
    return 1 if any(item["status"] in bad for item in results) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
