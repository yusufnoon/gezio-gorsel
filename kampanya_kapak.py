"""@geziotatil kampanya karuselinin HAREKETLİ + MÜZİKLİ 1. slaytı (Yusuf 02.12).
Bilet Reels'indeki cam dil: gerçek bölge videosu ağır akar, üstünde şeffaf cam kart, ölçülü gölge, büyük fiyat.
Her şey 0. karede hazır (Instagram karuselde ilk kareyi küçük resim yapar); hareket: video, cam üstünde yavaş ışık geçişi,
"kaydır" okunun hafif itmesi. Son 0,8 sn ilk kareye karışır (döngü dikişsiz).
Girdi: docs/<kimlik>/veri.json (tip "kampanya").  Video: veri "kapak_video": {"id": 376276, "kirp": 0.62, "yavas": 1.7}
       yoksa reels_gezi.videolar.kanca.  Müzik: veri "kapak_muzik" (varsayılan s02-acoustic-guitar.mp3).
Çıktı: docs/<kimlik>/kapak_video.mp4 (1080x1350, ~9 sn, AAC) + 1.jpg (aynı tasarımın ilk karesi: FB/Threads/Ofis için).
Kullanım: python kampanya_kapak.py <kimlik> [--arka foto.jpg] [--kare]   (--arka: yerel deneme, video indirmeden)"""
import sys, json, os, math, subprocess, pathlib, urllib.request
from PIL import Image, ImageDraw, ImageFilter
import karusel_reels as K
from cam_bilet import f, olc, yaz, cam_kart, ayrac, BEYAZ, ALTIN, TURUNCU

KOK = pathlib.Path(__file__).parent
W, H, FPS, SURE, DONGU = 1080, 1350, 30, 9.0, 0.8
SOLUK = (226, 230, 238)
UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel)"}

def sayi(s): return int("".join(c for c in str(s) if c.isdigit()) or 0)

def video_indir(vid, hedef, yavas=1.7, kx=0.5):
    """Pixabay video → 1080x1350, 30 fps, SURE+1 sn, ağır çekim (yavas kat)."""
    key = os.environ["PIXABAY_KEY"]
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?key={key}&id={int(vid)}", headers=UA), timeout=30))
    v = (d.get("hits") or [{}])[0].get("videos", {})
    sec = next((v[k] for k in ("large", "medium") if v.get(k, {}).get("url") and min(v[k].get("width", 0), v[k].get("height", 0)) >= 1080), None) \
        or next(v[k] for k in ("medium", "large", "small") if v.get(k, {}).get("url"))
    ham = hedef.with_suffix(".ham.mp4")
    with urllib.request.urlopen(urllib.request.Request(sec["url"], headers=UA), timeout=180) as r, open(ham, "wb") as fh:
        while (c := r.read(1 << 20)): fh.write(c)
    # minterpolate yok (yapay görünür): kare tekrarı + hafif karışım ile yumuşak ağır çekim
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ham), "-an", "-vf",
                    f"setpts={yavas}*PTS,fps={FPS},tblend=all_mode=average:all_opacity=0.35,"
                    f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:(iw-{W})*{kx:.3f}:(ih-{H})/2",
                    "-t", f"{SURE + 1:.1f}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(hedef)], check=True)
    ham.unlink(missing_ok=True)
    return hedef

def kareler_oku(yol, adet):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(yol), "-frames:v", str(adet),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    son = None
    for _ in range(adet):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: son = Image.frombytes("RGB", (W, H), b)
        yield son
    p.kill()

# ---------------- sabit katman (0. karede hazır) ----------------
KART = (70, 430, W - 140, 650)          # x, y, w, h

def katman(V):
    O = (V.get("oteller") or [])[:6]
    ucuz = min(O, key=lambda x: sayi(x["fiyat"])) if O else {"fiyat": ""}
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # ölçülü gölge: yalnızca kartın arkasında, videoya dokunmadan
    x0, y0, w, h = KART
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((x0 + 10, y0 + 24, x0 + w - 10, y0 + h + 30), 50, fill=(0, 6, 20, 120))
    k.alpha_composite(g.filter(ImageFilter.GaussianBlur(34)))
    lg = K.logo("tatil", 300); k.alpha_composite(lg, ((W - lg.width) // 2, 34))
    cam_kart(k, x0, y0, w, h, kesikler=(318,))
    px = x0 + 58
    yaz(k, (px, y0 + 50), K.buyuk(V.get("ust") or "KAMPANYALI OTELLER"), f("k6", 32), ALTIN, ar=5)
    satir = [K.buyuk(s) for s in str(V.get("baslik") or "").split("\n") if s.strip()]
    fn = f("k7", 104)
    while fn.size > 64 and max(olc(ImageDraw.Draw(k), s, fn, 1) for s in satir) > w - 116: fn = f("k7", fn.size - 4)
    yy = y0 + 100
    for s in satir: yaz(k, (px, yy), s, fn, BEYAZ, ar=1); yy += int(fn.size * 0.98)
    ayrac(k, x0 + 40, x0 + w - 40, y0 + 318, kesik=True)
    # fiyat bloğu
    yaz(k, (px, y0 + 352), "EN UYGUN OTEL", f("k6", 28), SOLUK, ar=4)
    fy = y0 + 392
    gen = yaz(k, (px - 4, fy), ucuz["fiyat"], f("k7", 156), ALTIN)
    yaz(k, (px + gen + 16, fy + 44), "TL'den", f("k7", 46), BEYAZ)
    yaz(k, (px + gen + 16, fy + 100), V.get("birim") or "2 kişi · 1 gece", f("b6", 32), SOLUK)
    # tarih + bölgeler
    tarih = str(V.get("tarih") or "").split(" · ")[0]
    yaz(k, (px, y0 + 578), tarih, f("k6", 38), BEYAZ, ar=1)
    if V.get("kaynak"):
        yaz(k, (x0 + w - 58, y0 + 582), f"{V['kaynak']} fiyatı", f("b6", 30), SOLUK, hiza="sag")
    # kampanya hapı (fiyatın sağ üstü; eski fiyat / yüzde YOK)
    hp = K.hap("KAMPANYALI", "N", 28, TURUNCU + (255,), px=18, py=7)
    k.alpha_composite(hp, (x0 + w - 58 - hp.width, y0 + 352))
    # bölgeler kartın altında: tekrarsız, cam haplar
    bolge = list(dict.fromkeys((o.get("bolge") or o.get("yer") or "").strip() for o in O if (o.get("bolge") or o.get("yer"))))
    haplar = [K.hap(b, "N", 30, (255, 255, 255, 34), px=20, py=8, cerceve=(255, 255, 255, 220)) for b in bolge]
    ara = 14; tg = sum(h_.width for h_ in haplar) + ara * (len(haplar) - 1)
    hx, hy = (W - tg) // 2, y0 + h + 40
    for h_ in haplar: k.alpha_composite(h_, (hx, hy)); hx += h_.width + ara
    return k

def kaydir_hapi(adet):
    """'6 oteli gör' + ok: beyaz hap (pull-up hissi)."""
    fn = f("k7", 38); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    metin = f"{adet} OTELİ GÖR"; tw = olc(d0, metin, fn, 2)
    w, h = int(tw) + 34 + 70, 74
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(255, 255, 255, 245))
    yaz(im, (30, 14), metin, fn, (2, 16, 40), ar=2, golge=False)
    ox = 30 + tw + 22; oy = h / 2
    d.line([(ox, oy), (ox + 30, oy)], fill=(2, 16, 40, 255), width=6)
    d.polygon([(ox + 40, oy), (ox + 24, oy - 13), (ox + 24, oy + 13)], fill=(2, 16, 40, 255))
    return im

def isik(t):
    """Cam kart üstünde yavaş, çapraz ışık geçişi (3,6 sn'de bir, 1,4 sn sürer)."""
    x0, y0, w, h = KART
    p = (t % 3.6) / 1.4
    if p > 1: return None
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    cx = -200 + (w + 400) * K.ease(p)
    d.polygon([(cx - 60, 0), (cx + 30, 0), (cx - 110, h), (cx - 200, h)], fill=46)
    m = m.filter(ImageFilter.GaussianBlur(28))
    km = Image.new("L", (w, h), 0); ImageDraw.Draw(km).rounded_rectangle((0, 0, w - 1, h - 1), 46, fill=255)
    from PIL import ImageChops
    m = ImageChops.multiply(m, km)
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0)); im.putalpha(m)
    return im

def golge():
    return K.dikey_golge([(0, .55), (.14, .12), (.36, .05), (.62, .28), (1, .72)], gen=W, yuk=H)

def kare(arka, sabit, hap_, gl, t, adet):
    im = arka.convert("RGBA"); im.alpha_composite(gl); im.alpha_composite(sabit)
    i = isik(t)
    if i is not None: im.alpha_composite(i, KART[:2])
    itis = 10 * max(0.0, math.sin(t * 2 * math.pi / 1.6)) ** 2
    im.alpha_composite(hap_, ((W - hap_.width) // 2 + int(itis), H - 128))
    return im.convert("RGB")

def main(kimlik, arka_foto=None, sadece_kare=False):
    kl = KOK / "docs" / kimlik
    V = json.load(open(kl / "veri.json", encoding="utf-8"))
    if V.get("tip") != "kampanya": print("kampanya postu değil, kapak videosu yok"); return
    adet = len((V.get("oteller") or [])[:6])
    sabit, hap_, gl = katman(V), kaydir_hapi(adet), golge()
    if arka_foto:
        a = Image.open(arka_foto).convert("RGB"); a = K.kapla(a, W, H, 1.0)
        a = a.crop(((a.width - W) // 2, (a.height - H) // 2, (a.width - W) // 2 + W, (a.height - H) // 2 + H))
        kare(a, sabit, hap_, gl, 0.0, adet).save(kl / "_kapak_deneme.jpg", quality=90); print("deneme kare"); return
    kv = V.get("kapak_video") or {"id": ((V.get("reels_gezi") or {}).get("videolar") or {}).get("kanca")}
    if not kv.get("id"): raise SystemExit("kapak videosu yok (veri kapak_video.id)")
    gk = pathlib.Path("/tmp/kapak_v"); gk.mkdir(exist_ok=True)
    v = video_indir(kv["id"], gk / f"k_{kv['id']}.mp4", float(kv.get("yavas", 1.7)), float(kv.get("kirp", 0.5)))
    n, nd = int(SURE * FPS), int(DONGU * FPS)
    hepsi = list(kareler_oku(v, n))
    ilk = hepsi[:nd]
    gor, gecici = kl / "_kv.mp4", kl / "_kv2.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(gor)], stdin=subprocess.PIPE)
    for i, a in enumerate(hepsi):
        j = i - (n - nd)
        if j >= 0: a = Image.blend(a, ilk[j], K.ease(j / nd))      # son 0,8 sn ilk karelere karışır: döngü dikişsiz
        im = kare(a, sabit, hap_, gl, i / FPS, adet)
        if i == 0: im.save(kl / "1.jpg", quality=92)
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    m = V.get("kapak_muzik") or "s02-acoustic-guitar.mp3"
    parca = next((KOK / d / m for d in ("sablon/muzik_sakin", "sablon/muzik") if (KOK / d / m).exists()), None)
    if not parca: raise SystemExit(f"müzik yok: {m}")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-i", str(parca), "-filter_complex",
                        f"[1:a]atrim=0:{SURE},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={SURE - 1.2}:d=1.2,volume=0.85[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{SURE}", "-movflags", "+faststart", str(gecici)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (müzik)")
    gecici.replace(kl / "kapak_video.mp4")
    json.dump({"video": kv["id"], "muzik": parca.name, "sure": SURE}, open(kl / "kapak_video.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"kapak videosu -> docs/{kimlik}/kapak_video.mp4 ({parca.name})")

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[a.index("--arka") + 1] if "--arka" in a else None)
