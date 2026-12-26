# -*- coding: utf-8 -*-
"""모션 HTML 기계 검사 (사람이 보기 전에 통과시킨다)

사용:
  python check_motion.py <motion.html> [--loop 14] [--size 1920x1080] [--samples 24] [--out qa_motion]

전제: 페이지가 window.__renderFrame(t초) (또는 window.renderAt(t)) 를 노출한다.
검사
  1) 결정성   같은 t를 두 번(사이에 다른 t를 끼워) 렌더해 픽셀이 같아야 한다.
              다르면 Math.random·시계·이전 프레임 상태를 쓰고 있다.
  2) 이음매   --loop 를 주면 t=0 과 t=loop 가 같아야 한다(무한 반복 영상).
  3) 빈 프레임 샘플 프레임 중 한 색으로만 찬 화면이 있으면 경고.
  4) 콘솔 오류 pageerror·console.error 0건.
결과: 통과/실패 표, 실패 프레임은 --out 폴더에 PNG로 저장. 하나라도 실패하면 종료코드 1.
"""
import argparse, io, os, pathlib, re, sys


def to_url(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    if m and os.name == "nt":
        p = f"{m.group(1).upper()}:/{m.group(2)}"
    return pathlib.Path(os.path.abspath(p)).as_uri()


def diff_ratio(a, b):
    from PIL import Image, ImageChops
    ia, ib = Image.open(io.BytesIO(a)).convert("RGB"), Image.open(io.BytesIO(b)).convert("RGB")
    d = ImageChops.difference(ia, ib).convert("L").point([0] * 9 + [255] * 247)
    return sum(d.histogram()[255:]) / (ia.width * ia.height)


def is_blank(png):
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("L").resize((64, 36))
    lo, hi = im.getextrema()  # type: ignore[misc]
    return int(hi) - int(lo) < 6


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("html")
    ap.add_argument("--loop", type=float, help="루프 길이(초). 주면 0초=끝 프레임 이음매 검사")
    ap.add_argument("--size", default="1920x1080")
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--sec", type=float, default=10, help="--loop 없을 때 샘플 범위")
    ap.add_argument("--tol", type=float, default=0.0005, help="허용 픽셀 차 비율")
    ap.add_argument("--out", default="qa_motion")
    a = ap.parse_args()
    w, h = map(int, a.size.lower().split("x"))
    span = a.loop or a.sec
    os.makedirs(a.out, exist_ok=True)
    from playwright.sync_api import sync_playwright
    from browser import launch
    errs, rows, fail = [], [], False
    with sync_playwright() as p:
        b = launch(p, args=["--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg.on("pageerror", lambda e: errs.append(str(e)))
        def on_console(m):
            if m.type == "error":
                errs.append(m.text)
        pg.on("console", on_console)
        pg.goto(to_url(a.html))
        pg.evaluate("document.fonts && document.fonts.ready")
        pg.wait_for_timeout(800)
        fn = pg.evaluate("typeof window.__renderFrame==='function'?'__renderFrame':(typeof window.renderAt==='function'?'renderAt':'')")
        if not fn:
            raise SystemExit("window.__renderFrame(t) 또는 window.renderAt(t)가 없습니다. 결정적 렌더 함수를 노출하세요.")

        def shot(t):
            pg.evaluate(f"window.{fn}({t})")
            pg.wait_for_timeout(30)
            return pg.screenshot()

        # 1) 결정성
        t0 = round(span * 0.37, 3)
        s1 = shot(t0); shot(round(span * 0.81, 3)); s2 = shot(t0)
        r = diff_ratio(s1, s2); ok = r <= a.tol
        rows.append(("결정성", f"t={t0}s 두 번 렌더 차이 {r:.4%}", ok))
        if not ok:
            open(os.path.join(a.out, "determinism_a.png"), "wb").write(s1)
            open(os.path.join(a.out, "determinism_b.png"), "wb").write(s2)
        # 2) 이음매
        if a.loop:
            f0, f1 = shot(0), shot(a.loop)
            r = diff_ratio(f0, f1); ok2 = r <= a.tol
            rows.append(("이음매", f"0s vs {a.loop}s 차이 {r:.4%}", ok2))
            if not ok2:
                open(os.path.join(a.out, "seam_0.png"), "wb").write(f0)
                open(os.path.join(a.out, "seam_end.png"), "wb").write(f1)
            ok = ok and ok2
        # 3) 빈 프레임
        blanks = []
        for i in range(a.samples):
            t = round(span * i / a.samples, 3)
            png = shot(t)
            if is_blank(png):
                blanks.append(t)
                open(os.path.join(a.out, f"blank_{t}.png"), "wb").write(png)
        rows.append(("빈 프레임", f"{len(blanks)}/{a.samples}" + (f" (t={blanks[:5]})" if blanks else ""), not blanks))
        b.close()
    rows.append(("콘솔 오류", f"{len(errs)}건" + (f": {errs[0][:120]}" if errs else ""), not errs))
    for name, msg, ok in rows:
        print(f"{'통과' if ok else '실패'}  {name}: {msg}")
        fail |= not ok
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
