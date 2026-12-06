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
    # 05.12: Reels kapağı (9:16) için aynı videodan dikey kare (yazısız)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1.0", "-i", str(ham), "-frames:v", "1", "-vf",
                    f"scale={W}:1920:force_original_aspect_ratio=increase,crop={W}:1920:(iw-{W})*{kx:.3f}:(ih-1920)/2",
                    str(hedef.with_suffix(".dikey.jpg"))])
    ham.unlink(missing_ok=True)
    return hedef

def reels_kapagi(V, arka, cikti):
    """05.12: @geziotatil gezi Reels'inin kapağı = karuseldeki kapakla aynı V8 kart (9:16, fırsat Reels'iyle aynı yerler)."""
    a = K.kapla(arka.convert("RGB"), W, 1920, 1.0)
    a = a.crop(((a.width - W) // 2, (a.height - 1920) // 2, (a.width - W) // 2 + W, (a.height - 1920) // 2 + 1920))
    Y = yerlesim(1920)
    im = G.cam_canli(G.karart(a, alt0=Y["kart"][1] + 170), Y.get("kart_cam", Y["kart"]), ton=0.44).convert("RGBA")
    im.alpha_composite(katman(V, 1920)); im.convert("RGB").save(cikti, quality=92); return cikti

def kareler_oku(yol, adet):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(yol), "-frames:v", str(adet),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    son = None
    for _ in range(adet):
        b = p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: son = Image.frombytes("RGB", (W, H), b)
        yield son
    p.kill()

# ---------------- sabit katman (0. karede hazır) — 05.12 V8 DİLİ (Yusuf: "kapak hâlâ eski tasarım") ----------------
# Fırsat Reels'inin ilk ekranıyla aynı aile: üstte logo, iki satır kanca (beyaz + turuncu, Bricolage), canlı cam kart
# (arka bulanık + lacivert ton), kartın köşesinde yan duran turuncu KAMPANYA etiketi, turuncu büyük fiyat, haplar, kesik çizgi, tarih.
import gezio_kimlik as G
def yerlesim(Hh):
    """Kanvas yüksekliğine göre yerleşim: 1350 (karusel 1. öğe) / 1920 (Reels kapağı, fırsat V8 ile aynı yerler)."""
    if Hh >= 1900: return {"logo_y": 250, "logo_gen": 170, "kart": (140, 830, 940, 1300), "bolge_y": 1403,   # 06.12 Yusuf: kart B boyutu (%10, üst-ortadan), fırsat kartıyla aynı
                           "olcek": 1.10, "kart_cam": (100, 830, 980, 1347)}
    return {"logo_y": 64, "logo_gen": 190, "kart": (80, 470, 1000, 940), "bolge_y": 990}
KART = yerlesim(H)["kart"]

def katman(V, Hh=H):
    Y = yerlesim(Hh); box = Y["kart"]; P = G.kampanya_verisi(V)
    k = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
    G.logo_ortala(k, "tatil", Y["logo_y"], Y["logo_gen"])
    G.kanca_iki(k, d, [s.strip() for s in str(V.get("baslik") or V.get("etiket") or "").split("\n") if s.strip()],
                box[1] - 108, boy=86 if Hh >= 1900 else 80)
    if Y.get("olcek"):
        s_ = Y["olcek"]; cx_ = (box[0] + box[2]) / 2
        kk = Image.new("RGBA", (W, Hh), (0, 0, 0, 0)); G.kampanya_karti(kk, ImageDraw.Draw(kk), box, P)
        k.alpha_composite(kk.transform((W, Hh), Image.AFFINE, (1 / s_, 0, cx_ - cx_ / s_, 0, 1 / s_, box[1] - box[1] / s_), resample=Image.BICUBIC))
        k.alpha_composite(G.rozet_katman((W, Hh), Y["kart_cam"], "KAMPANYA"))
    else:
        G.kampanya_karti(k, d, box, P)
        k.alpha_composite(G.rozet_katman((W, Hh), box, "KAMPANYA"))
    O = (V.get("oteller") or [])[:6]
    bolge = list(dict.fromkeys((o.get("bolge") or o.get("yer") or "").strip() for o in O if (o.get("bolge") or o.get("yer"))))
    if bolge: G.bolge_haplari(k, d, bolge, Y["bolge_y"])
    return k

def kaydir_hapi(adet):
    """'6 oteli gör' + ok: beyaz hap (pull-up hissi)."""
    fn = G.BR(38); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    metin = f"{adet} OTELİ GÖR"; tw = d0.textlength(metin, font=fn)
    w, h = int(tw) + 34 + 70, 74
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill=(255, 255, 255, 245))
    d.text((30, h / 2 + 1), metin, font=fn, fill=(2, 16, 40, 255), anchor="lm")
    ox = 30 + tw + 22; oy = h / 2
    d.line([(ox, oy), (ox + 30, oy)], fill=(2, 16, 40, 255), width=6)
    d.polygon([(ox + 40, oy), (ox + 24, oy - 13), (ox + 24, oy + 13)], fill=(2, 16, 40, 255))
    return im

def isik(t):
    """Cam kart üstünde yavaş, çapraz ışık geçişi (3,6 sn'de bir, 1,4 sn sürer)."""
    x0, y0, x1, y1 = KART; w, h = x1 - x0, y1 - y0
    p = (t % 3.6) / 1.4
    if p > 1: return None
    m = Image.new("L", (w, h), 0); d = ImageDraw.Draw(m)
    cx = -200 + (w + 400) * K.ease(p)
    d.polygon([(cx - 60, 0), (cx + 30, 0), (cx - 110, h), (cx - 200, h)], fill=46)
    m = m.filter(ImageFilter.GaussianBlur(28))
    km = Image.new("L", (w, h), 0); ImageDraw.Draw(km).rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=255)
    from PIL import ImageChops
    m = ImageChops.multiply(m, km)
    im = Image.new("RGBA", (w, h), (255, 255, 255, 0)); im.putalpha(m)
    return im

def golge():
    return K.dikey_golge([(0, .55), (.14, .12), (.36, .05), (.62, .28), (1, .72)], gen=W, yuk=H)

def zemin(arka, Hh=H):
    """V8 zemin: üst/alt karartma + kartın arkasında canlı cam (her karede, video kartın arkasından akar)."""
    Y = yerlesim(Hh)
    return G.cam_canli(G.karart(arka, alt0=Y["kart"][1] + 170), Y.get("kart_cam", Y["kart"]), ton=0.44).convert("RGBA")

def kare(arka, sabit, hap_, gl, t, adet):
    im = zemin(arka); im.alpha_composite(sabit)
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
        kare(a, sabit, hap_, gl, 0.0, adet).save(kl / "_kapak_deneme.jpg", quality=90)
        reels_kapagi(V, Image.open(arka_foto), kl / "_kapak_deneme_dikey.jpg"); print("deneme kare"); return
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
    # 05.12: müzik sabit gitar değil, kural 13'e göre katalogdan (tema/bölge): veri "kapak_muzik" (dosya) verilirse o; yoksa muzik_tur / tema
    parca = None
    if V.get("kapak_muzik"):
        parca = next((KOK / d / V["kapak_muzik"] for d in ("sablon/muzik_sakin", "sablon/muzik") if (KOK / d / V["kapak_muzik"]).exists()), None)
    if not parca:
        from otel_reels import tema_muzik
        sec = G.muzik_sec(tema_muzik(V), kimlik + "-kapak", senkron=False) or G.muzik_sec("akustik", kimlik + "-kapak", senkron=False)
        parca = (KOK / "sablon" / sec["muzik"]) if sec else KOK / "sablon/muzik_sakin/s02-acoustic-guitar.mp3"
    if not parca.exists(): raise SystemExit(f"müzik yok: {parca}")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-i", str(parca), "-filter_complex",
                        f"[1:a]atrim=0:{SURE},asetpts=PTS-STARTPTS,afade=t=in:d=0.3,afade=t=out:st={SURE - 1.2}:d=1.2,volume=0.85[a]",
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{SURE}", "-movflags", "+faststart", str(gecici)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (müzik)")
    gecici.replace(kl / "kapak_video.mp4")
    dk = v.with_suffix(".dikey.jpg")
    try:   # 05.12: gezi Reels'i gidecekse kapağı da aynı V8 kart olsun (otel_reels'in eski çerçeve kapağının yerine)
        from PIL import ImageStat
        ak = Image.open(dk) if dk.exists() else None
        if ak is None or ImageStat.Stat(ak.convert("L")).mean[0] < 25: ak = hepsi[min(len(hepsi) - 1, FPS)]   # siyah açılış karesi olmasın
        reels_kapagi(V, ak, kl / "kapak.jpg")
    except Exception as e: print("Reels kapağı (V8) üretilemedi:", e)
    json.dump({"video": kv["id"], "muzik": parca.name, "sure": SURE}, open(kl / "kapak_video.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"kapak videosu -> docs/{kimlik}/kapak_video.mp4 ({parca.name})")

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[a.index("--arka") + 1] if "--arka" in a else None)
