# -*- coding: utf-8 -*-
"""html-deck 빌드: src/k.css + k_body.html + k.js → 한 파일 HTML 두 벌

사용:
  python build_deck.py --src <src폴더> --title "발표 제목" --out <출력폴더>
         [--three] [--chartjs] [--lib 파일.js ...] [--asset NAME=경로 ...] [--weights 400,500,700,800,900]

출력:
  <out>/<title>.html          로컬판: 폰트·이미지 base64 내장, 편집 저장 버튼 유지
  <out>/publish/index.html    업로드판(Artifact): <!DOCTYPE>/<html>/<head>/<body> 없음,
                              이미지는 publish/assets/로 복사해 상대경로, window.__NO_SAVE=true

치환 규칙:
  - k_body.html·k.css·k.js 안의 {{IMG:상대경로}} → 로컬판 data URI / 업로드판 assets/파일명
  - --asset NAME=경로  → <script>window.NAME='…'</script>를 k.js 앞에 넣음(로컬판 data URI, 업로드판 상대경로)
  - --chartjs: assets/lib/chart.umd.js(사용자가 Chart.js 공식 배포본을 받아 둔 파일, MIT)를 인라인. 없으면 --lib 경로로 직접 넣어도 된다
  - --three:   three.js r128 UMD를 cdnjs에서 로드(인터넷 필요. 업로드판 CSP 허용 호스트)
폰트: Pretendard를 문서 전체 문자 + KS X 1001 한글 2,350자 + ASCII + 기호로 서브셋해 woff로 내장.
      fontTools가 없으면 원본 TTF/OTF를 그대로 내장(용량 큼, 경고 출력).
"""
import argparse, base64, io, mimetypes, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
THREE = '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>'
WEIGHT_NAMES = {100: "Thin", 200: "ExtraLight", 300: "Light", 400: "Regular", 500: "Medium",
                600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}
OFL = "<!-- Pretendard: SIL Open Font License 1.1, Copyright (c) 2021 Kil Hyung-jin. 서브셋 내장본 -->"


def font_dirs():
    c = []
    if os.environ.get("LOCALAPPDATA"):
        c.append(os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "Windows", "Fonts"))
    c += [r"C:\Windows\Fonts", os.path.expanduser("~/.local/share/fonts/Pretendard"),
          os.path.expanduser("~/.local/share/fonts"), "/usr/share/fonts/truetype/pretendard"]
    return [d for d in c if os.path.isdir(d)]


def find_font(name):
    for d in font_dirs():
        for ext in (".ttf", ".otf"):
            p = os.path.join(d, f"Pretendard-{name}{ext}")
            if os.path.exists(p):
                return p
    return None


def ksx1001():
    out = []
    for hi in range(0xB0, 0xC9):
        for lo in range(0xA1, 0xFF):
            try:
                out.append(bytes([hi, lo]).decode("euc-kr"))
            except UnicodeDecodeError:
                pass
    return "".join(out)


def font_css(text, weights):
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        have_ft = True
    except ImportError:
        have_ft = False
        print("경고: fontTools 없음 → 원본 폰트를 통째로 내장합니다(굵기당 수 MB).", file=sys.stderr)
    faces = []
    for w in weights:
        src = find_font(WEIGHT_NAMES[w])
        if not src:
            print(f"경고: Pretendard {w}({WEIGHT_NAMES[w]})를 찾지 못해 건너뜀", file=sys.stderr)
            continue
        if have_ft:
            f = TTFont(src)
            opt = subset.Options()
            opt.flavor = "woff"
            opt.layout_features = ["*"]
            sub = subset.Subsetter(opt)
            sub.populate(text=text)
            sub.subset(f)
            buf = io.BytesIO()
            f.flavor = "woff"
            f.save(buf)
            data, fmt, mime = buf.getvalue(), "woff", "font/woff"
        else:
            data = open(src, "rb").read()
            fmt, mime = ("opentype", "font/otf") if src.endswith(".otf") else ("truetype", "font/ttf")
        b64 = base64.b64encode(data).decode()
        faces.append(f"@font-face{{font-family:'Pretendard';font-weight:{w};font-style:normal;"
                     f"font-display:block;src:url(data:{mime};base64,{b64}) format('{fmt}')}}")
        print(f"  Pretendard {w}: {len(data)//1024} KB")
    return "\n".join(faces)


def chartjs_inline():
    p = os.path.join(SKILL, "assets", "lib", "chart.umd.js")
    if not os.path.exists(p):
        raise SystemExit("assets/lib/chart.umd.js가 없습니다. Chart.js(MIT) 공식 배포본 chart.umd.js를 받아 두거나 --lib 경로로 넣으세요")
    return "<script>" + open(p, encoding="utf-8").read() + "</script>\n"

def data_uri(path):
    mime = mimetypes.guess_type(path)[0] or "application/octet-stream"
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--three", action="store_true")
    ap.add_argument("--chartjs", action="store_true")
    ap.add_argument("--asset", action="append", default=[], help="NAME=경로 (src 기준 상대경로 가능)")
    ap.add_argument("--lib", action="append", default=[], help="인라인할 로컬 JS 파일(오프라인용, 예: assets/lib/three-lite.js)")
    ap.add_argument("--weights", default="400,500,600,700,800,900")
    a = ap.parse_args()

    rd = lambda n: io.open(os.path.join(a.src, n), encoding="utf-8").read()
    css, body, js = rd("k.css"), rd("k_body.html"), rd("k.js")
    weights = [int(x) for x in a.weights.split(",") if x.strip()]

    text = set(body + js + css + a.title) | set(ksx1001()) | {chr(c) for c in range(0x20, 0x7F)}
    text |= set("·—–‘’“”…•→←↑↓※○●◆■□▲△▶▷★☆✓✔✕×%°℃₩")
    fonts = font_css("".join(sorted(c for c in text if c.isprintable())), weights)

    pub = os.path.join(a.out, "publish")
    os.makedirs(os.path.join(pub, "assets"), exist_ok=True)

    def resolve(rel):
        p = rel if os.path.isabs(rel) else os.path.join(a.src, rel)
        if not os.path.exists(p):
            raise SystemExit(f"자산 없음: {p}")
        return p

    def subst(s, local):
        def rep(m):
            p = resolve(m.group(1))
            if local:
                return data_uri(p)
            shutil.copy(p, os.path.join(pub, "assets", os.path.basename(p)))
            return "assets/" + os.path.basename(p)
        return re.sub(r"\{\{IMG:([^}]+)\}\}", rep, s)

    def page(local):
        pre = []
        for spec in a.asset:
            name, rel = spec.split("=", 1)
            p = resolve(rel)
            if local:
                val = data_uri(p)
            else:
                shutil.copy(p, os.path.join(pub, "assets", os.path.basename(p)))
                val = "assets/" + os.path.basename(p)
            pre.append(f"<script>window.{name}='{val}';</script>")
        if not local:
            pre.append("<script>window.__NO_SAVE=true;</script>")
        libs = (chartjs_inline() if a.chartjs else "") + (THREE if a.three else "")
        for lp in a.lib:
            src = io.open(resolve(lp), encoding="utf-8").read().replace("</script", "<\\/script")
            libs += "<script>\n" + src + "\n</script>"
        style = f"<style>\n{fonts}\n{subst(css, local)}\n</style>"
        inner = f"{subst(body, local)}\n{''.join(pre)}\n<script>\n{subst(js, local)}\n</script>"
        if local:
            return ("<!DOCTYPE html>\n<html lang=\"ko\">\n<head>\n<meta charset=\"UTF-8\">\n"
                    "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
                    f"<title>{a.title}</title>\n{OFL}\n{style}\n{libs}\n</head>\n<body>\n{inner}\n</body>\n</html>\n")
        return f"<title>{a.title}</title>\n{OFL}\n{style}\n{libs}\n{inner}\n"

    local_path = os.path.join(a.out, f"{a.title}.html")
    io.open(local_path, "w", encoding="utf-8", newline="\n").write(page(True))
    io.open(os.path.join(pub, "index.html"), "w", encoding="utf-8", newline="\n").write(page(False))
    for p in (local_path, os.path.join(pub, "index.html")):
        print(p, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
