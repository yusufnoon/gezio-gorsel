"""HTML animasyonunu kare kare çeker (sayfanın saatini ilerletip JPEG alır) ve MP4 yapar.
Kullanım: python film_cek.py <html> <çıktı.mp4> <süre> [kareler: virgüllü saniyeler → sadece önizleme]"""
import sys, subprocess, pathlib, tempfile
from playwright.sync_api import sync_playwright
html = pathlib.Path(sys.argv[1]).resolve(); cikti = sys.argv[2]; sure = float(sys.argv[3])
onizle = sys.argv[4] if len(sys.argv) > 4 else None
FPS = 30
with sync_playwright() as p:
    b = p.chromium.launch(args=["--allow-file-access-from-files"])
    pg = b.new_page(viewport={"width": 1080, "height": 1920})
    pg.goto(html.as_uri()); pg.wait_for_timeout(800)
    if onizle:
        for t in [float(x) for x in onizle.split(",")]:
            pg.evaluate(f"render({t})"); pg.screenshot(path=f"{cikti}_{t:05.2f}.jpg", type="jpeg", quality=85)
        b.close(); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", cikti], stdin=subprocess.PIPE)
    n = int(sure * FPS)
    for i in range(n):
        pg.evaluate(f"render({i / FPS})")
        ff.stdin.write(pg.screenshot(type="jpeg", quality=90))
    ff.stdin.close(); ff.wait(); b.close()
    print("yazıldı", cikti, n, "kare")
