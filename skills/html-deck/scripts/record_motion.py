# -*- coding: utf-8 -*-
"""HTML 모션그래픽 → MP4 녹화 (결정적 렌더 모션그래픽 영상 제작용)

사용:
  python record_motion.py <motion.html> --out film.mp4 [--sec 15] [--fps 30] [--size 1920x1080]
                          [--poster poster.jpg] [--audio music.mp3]

동작 방식(자동 선택)
  1) 결정적 렌더: 페이지에 window.__renderFrame(t초) 함수가 있으면 t=0,1/fps,... 마다 호출하고 캡처한다.
     → 프레임 누락이 없다. 무거운 three.js·셰이더 장면은 이 방식으로 만든다.
       (애니메이션은 performance.now() 대신 인자로 받은 t로 그리게 작성)
  2) 실시간 녹화: 함수가 없으면 Playwright 동영상 녹화로 --sec초를 담고 ffmpeg로 MP4(H.264)로 바꾼다.
- 쇼츠: --size 1080x1920
- 음악 없음이 기본이다. --audio를 주면 길이에 맞춰 자르고 끝 1초 페이드아웃한다.
  저작권이 확인된 음원만 쓴다.
- --poster: 마지막 프레임을 JPG로 저장한다(슬라이드에 넣을 때 video poster용).
슬라이드에 넣을 때: <video src="film.mp4" muted playsinline autoplay preload="auto" poster="poster.jpg">
  전체화면 장에서 재생하고, 끝나면 다음 장으로 넘기거나 마지막 프레임에 멈춘다.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile, pathlib


def ffmpeg_bin():
    f = shutil.which("ffmpeg")
    if f:
        return f
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("ffmpeg가 없습니다. 설치하거나 pip install imageio-ffmpeg")


def to_url(p):
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    if m and os.name == "nt":
        p = f"{m.group(1).upper()}:/{m.group(2)}"
    return pathlib.Path(os.path.abspath(p)).as_uri()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("html"); ap.add_argument("--out", required=True)
    ap.add_argument("--sec", type=float, default=15); ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--size", default="1920x1080"); ap.add_argument("--poster"); ap.add_argument("--audio")
    a = ap.parse_args()
    w, h = map(int, a.size.lower().split("x"))
    ff = ffmpeg_bin()
    from playwright.sync_api import sync_playwright
    from browser import launch
    tmp = tempfile.mkdtemp(prefix="motion_")
    raw = None
    try:
        with sync_playwright() as p:
            b = launch(p, args=["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"])
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.goto(to_url(a.html)); pg.wait_for_timeout(1200)
            if pg.evaluate("typeof window.__renderFrame==='function'"):
                n = int(round(a.sec * a.fps))
                for i in range(n):
                    pg.evaluate(f"window.__renderFrame({i / a.fps})")
                    pg.screenshot(path=os.path.join(tmp, f"f{i:05d}.png"))
                ctx.close(); b.close()
                cmd = [ff, "-y", "-framerate", str(a.fps), "-i", os.path.join(tmp, "f%05d.png")]
                print(f"결정적 렌더: {n}프레임")
            else:
                ctx.close()
                ctx = b.new_context(viewport={"width": w, "height": h}, record_video_dir=tmp, record_video_size={"width": w, "height": h})
                pg = ctx.new_page(); pg.goto(to_url(a.html)); pg.wait_for_timeout(int(a.sec * 1000) + 600)
                vid = pg.video.path(); ctx.close(); b.close()
                raw = vid
                cmd = [ff, "-y", "-ss", "0.6", "-i", raw, "-t", str(a.sec), "-r", str(a.fps)]
                print("실시간 녹화(프레임 누락 가능). 무거운 장면은 window.__renderFrame(t)를 구현하세요.")
        if a.audio:
            cmd += ["-i", a.audio, "-map", "0:v", "-map", "1:a", "-af", f"afade=t=out:st={max(0, a.sec - 1)}:d=1", "-shortest", "-c:a", "aac", "-b:a", "160k"]
        cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18", "-movflags", "+faststart", a.out]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if a.poster:
            subprocess.run([ff, "-y", "-sseof", "-0.1", "-i", a.out, "-frames:v", "1", "-q:v", "3", a.poster], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        print(a.out, os.path.getsize(a.out) // 1024, "KB")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
