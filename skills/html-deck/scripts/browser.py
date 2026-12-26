# -*- coding: utf-8 -*-
"""검사·녹화에 쓸 브라우저를 연다.

Playwright용 Chromium이 없거나 버전이 맞지 않으면 PC에 설치된 Chrome, Edge 순서로 대신 연다.
"""
import sys


def launch(playwright, **options):
    try:
        return playwright.chromium.launch(**options)
    except Exception as exc:
        if "Executable doesn't exist" not in str(exc):
            raise  # 브라우저가 없는 문제가 아니면 숨기지 않는다
    for channel in ("chrome", "msedge"):
        try:
            browser = playwright.chromium.launch(channel=channel, **options)
        except Exception:
            continue
        print(f"Playwright용 Chromium이 없어 설치된 {channel}로 실행합니다.", file=sys.stderr)
        return browser
    raise SystemExit("사용할 브라우저가 없습니다. python -m playwright install chromium 을 실행하거나 Chrome을 설치하세요.")
