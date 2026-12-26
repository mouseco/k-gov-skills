# -*- coding: utf-8 -*-
"""발표 HTML 검증(Playwright, Python): 장마다 스크린샷 + 콘솔 오류 + 스테이지 밖 요소 + 실제 렌더 폰트

사용:
  python verify_deck.py <deck.html> --out <qa폴더> [--offline] [--wait 3.5]
         [--viewports 1600x900,1366x768,1920x1080,2560x1440,844x390]

- 장 이동: window.__go(n)이 있으면 사용, 없으면 ArrowRight 키.
  장 개수: .slide 또는 .page 요소 수(없으면 --count).
- --offline: 네트워크 차단(외부 요청 목록을 보고). three.js CDN을 쓰는 덱은 3D 장이 안내 문구로 바뀌는지 확인용.
- 결과: <out>/slide-NN.png, <out>/sheet.png(첫 뷰포트 격자), <out>/report.json
  격자 이미지는 Read 도구로 열어 눈으로 확인한다. 자동 점검이 통과해도 겹침·잘림은 이미지로 본다.
"""
import argparse, json, os, sys

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("deck"); ap.add_argument("--out", required=True)
    ap.add_argument("--offline", action="store_true"); ap.add_argument("--wait", type=float, default=3.5)
    ap.add_argument("--count", type=int, default=0)
    ap.add_argument("--viewports", default="1600x900")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    from browser import launch
    os.makedirs(a.out, exist_ok=True)
    import re, pathlib
    deck = a.deck
    m = re.match(r"^/([a-zA-Z])/(.*)$", deck)  # Git Bash 형식 /c/Users/... → C:/Users/...
    if m and os.name == "nt":
        deck = f"{m.group(1).upper()}:/{m.group(2)}"
    url = pathlib.Path(os.path.abspath(deck)).as_uri()
    report = {"deck": a.deck, "viewports": {}}
    shots = []
    with sync_playwright() as p:
        b = launch(p)
        for vi, vp in enumerate(a.viewports.split(",")):
            w, h = map(int, vp.lower().split("x"))
            ctx = b.new_context(viewport={"width": w, "height": h}, offline=a.offline, device_scale_factor=1)
            pg = ctx.new_page()
            errors, remote = [], []
            pg.on("pageerror", lambda e: errors.append(str(e)))
            pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            pg.on("request", lambda r: remote.append(r.url) if r.url.startswith("http") else None)
            pg.goto(url); pg.wait_for_timeout(1500)
            n = a.count or pg.evaluate("document.querySelectorAll('.slide,.page').length") or 1
            has_go = pg.evaluate("typeof window.__go==='function'")
            slides = []
            for i in range(n):
                if i:
                    if has_go: pg.evaluate(f"window.__go({i})")
                    else: pg.keyboard.press("ArrowRight")
                pg.wait_for_timeout(int(a.wait * 1000))
                bad = pg.evaluate("""()=>{
                  const st=document.querySelector('#stage,.deck-stage')||document.body;const sr=st.getBoundingClientRect();
                  const act=document.querySelector('.slide.active,.page.on,.slide.visible')||st;const out=[];
                  for(const el of act.querySelectorAll('h1,h2,h3,h4,p,li,b,span,div')){if(!el.offsetParent||el.children.length>3||!(el.textContent||'').trim())continue;
                    const r=el.getBoundingClientRect();if(!r.width||!r.height)continue;
                    if(r.right>sr.right+2||r.bottom>sr.bottom+2||r.left<sr.left-2||r.top<sr.top-2)out.push({t:(el.textContent||'').trim().slice(0,40),issue:'outside stage'});
                    if(el.scrollWidth>el.clientWidth+2&&getComputedStyle(el).overflow!=='visible')out.push({t:(el.textContent||'').trim().slice(0,40),issue:'overflow'});}
                  return out.slice(0,12);}""")
                fonts = pg.evaluate("[...new Set([...document.querySelectorAll('h1,h2,p')].slice(0,40).map(e=>getComputedStyle(e).fontFamily.split(',')[0]))]")
                name = f"slide-{i+1:02d}" + ("" if vi == 0 else f"-{w}x{h}") + ".png"
                pg.screenshot(path=os.path.join(a.out, name))
                if vi == 0: shots.append(os.path.join(a.out, name))
                slides.append({"slide": i + 1, "bad": bad, "fonts": fonts})
            report["viewports"][vp] = {"slides": slides, "errors": errors, "remote": sorted(set(remote))[:30],
                                       "fonts_loaded": pg.evaluate("document.fonts.check('700 20px Pretendard')")}
            ctx.close()
        b.close()
    try:
        from PIL import Image
        ims = [Image.open(s) for s in shots]
        if ims:
            tw, th = 480, int(480 * ims[0].height / ims[0].width); cols = 3; rows = (len(ims) + cols - 1) // cols
            sheet = Image.new("RGB", (tw * cols, th * rows), "white")
            for k, im in enumerate(ims):
                sheet.paste(im.resize((tw, th)), ((k % cols) * tw, (k // cols) * th))
            sheet.save(os.path.join(a.out, "sheet.png"))
    except ImportError:
        pass
    json.dump(report, open(os.path.join(a.out, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot_err = sum(len(v["errors"]) for v in report["viewports"].values())
    tot_bad = sum(len(s["bad"]) for v in report["viewports"].values() for s in v["slides"])
    print(f"완료: 오류 {tot_err}건, 경계 의심 {tot_bad}건 → {os.path.join(a.out, 'report.json')}")

if __name__ == "__main__":
    main()
