"""Kısa fırsat Reels'i — yeni işleniş (Yusuf 02.12 22:05: "dediğin gibi gelsin", ama CAM İÇİNDE).
- 8–10 sn. Cam bilet kartı 0. saniyede TAM dolu: sayaç, kayan kart, perde, uçan uçak yok; kart baştan sona sabit.
- Kartın arkasında şehrin gerçek çekimleri akar: 5–8 kesit (~1,1–1,8 sn), Pixabay videoları.
  Etiketinde/adresinde varış şehri geçmeyen, 1080p altı ya da "ai generated" etiketli video KULLANILMAZ (yanlış şehir asla).
- Tek kapak ölçüsü (marka.py): logo, kart, "Kiminle gidersin? Gönder" hapı. Bütün sayfaya ölçülü karartma (marka.karartma).
- Müzik ilk kareden, parçanın hareketli yerinden. Son kesit ilk kesite sert kesmeyle bağlanır (döngü).
Çıktı: docs/<kimlik>/bilet_reel_pro.mp4 (paylas.py bunu atar; eski uzun Reels bilet_reel_uzun.mp4 olarak saklanır),
kapak.jpg (ilk kare), bilet_reel_pro.json (tarz "kisa"), _kisa_kesitler.jpg (hangi video, kontrol için).
Kullanım: python kisa_reels.py <kimlik> [--sehir "Nuremberg"] [--video 123,456] [--sure 9]"""
import sys, json, re, subprocess, pathlib, urllib.request, urllib.parse, os, shutil
from PIL import Image, ImageDraw
import karusel_reels as K
import cam_reels as C
import marka

W, H, FPS = K.W, K.H, K.FPS
KOK = K.KOK
UA = K.UA
YASAK = ("ai generated", "ai-generated", "generated", "artificial intelligence", "midjourney", "render", "3d", "animation", "cgi")


def katla(x):
    return str(x).lower().translate(str.maketrans("çğıöşüâîûéèäëïôàá", "cgiosuaiueeaeioaa"))


def anahtarlar(V, sehir):
    a = {katla(V.get("varis", ""))}
    for s in [sehir, V.get("video_sehir")] + list(V.get("video_anahtar") or []):
        if s: a.add(katla(s))
    return {x for x in a if len(x) > 2}


def pixabay(params):
    key = os.environ.get("PIXABAY_KEY", "")
    if not key: return []
    q = urllib.parse.urlencode({"key": key, "per_page": 50, "safesearch": "true", **params})
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?{q}", headers=UA), timeout=30)).get("hits") or []
    except Exception as e:
        print("pixabay arama hatası:", params, str(e)[:100]); return []


def uygun(hit, anah):
    metin = katla(hit.get("tags", "")) + " " + katla(hit.get("pageURL", ""))
    if any(y in katla(hit.get("tags", "")) for y in YASAK): return None, "yapay/render etiketi"
    if not any(a in metin for a in anah): return None, "şehir adı yok"
    v = hit.get("videos", {})
    sec = None
    for k in ("large", "medium"):
        x = v.get(k) or {}
        if x.get("url") and min(x.get("height", 0), x.get("width", 0)) >= 1080: sec = x; break
    if not sec: return None, "HD değil"
    if hit.get("duration", 0) < 3: return None, "çok kısa"
    return sec, ""


GUZEL = ("old town", "oldtown", "castle", "christmas", "market", "church", "cathedral", "historic", "skyline", "sunset", "night",
         "temple", "beach", "bridge", "square", "palace", "street", "harbor", "harbour", "landmark", "panorama")


def videolari_bul(V, sehir, zorla_ids, adet=8, haric=(), ara=()):
    anah = anahtarlar(V, sehir)
    haric = {int(x) for x in haric}
    hits = []
    for vid in zorla_ids:
        hits += pixabay({"id": vid})
    if V.get("reels_video"): hits += pixabay({"id": V["reels_video"]})
    aramalar = [sehir or V.get("varis", "")]
    for y in (V.get("yerler") or [])[:4]:
        ad = re.sub(r"[^\w\s]", " ", K._ascii(y.get("ad", ""))).strip()
        if ad: aramalar.append(f"{sehir or V.get('varis', '')} {ad}")
    aramalar = list(ara) + aramalar
    if zorla_ids: aramalar = []   # ID verildiyse sadece onlar, verilen sırayla (ilk ID = ilk kare)
    for q in aramalar:
        hits += pixabay({"q": q})
    secilen, gorulen, red = [], set(), {}
    # önce kullanıcının verdiği / onaylı video, sonra dikey, sonra en çok indirilen
    zor = {int(x) for x in zorla_ids} | ({int(V["reels_video"])} if V.get("reels_video") else set())
    # sıra: verilen ID → turistik/simge etiketi olan → dikey → çok indirilen
    sira_ = {int(x): i for i, x in enumerate(zorla_ids)}
    hits.sort(key=lambda h: (sira_.get(h.get("id"), 999), h.get("id") not in zor, not any(g in katla(h.get("tags", "")) for g in GUZEL),
                             not (h.get("videos", {}).get("large", {}).get("height", 0) > h.get("videos", {}).get("large", {}).get("width", 1)), -h.get("downloads", 0)))
    for h in hits:
        if h.get("id") in gorulen or h.get("id") in haric: continue
        gorulen.add(h.get("id"))
        sec, neden = uygun(h, anah)
        if not sec: red[h.get("id")] = neden; continue
        secilen.append((h, sec))
        if len(secilen) >= adet: break
    print(f"aranan: {sorted(anah)} · uygun video {len(secilen)} · elenen {len(red)}")
    return secilen


def kesit_cikar(h, sec, hedef, sure):
    ham = hedef.with_suffix(".mp4")
    ham.write_bytes(urllib.request.urlopen(urllib.request.Request(sec["url"], headers=UA), timeout=180).read())
    bas = max(0.3, min(h.get("duration", 6) * 0.3, h.get("duration", 6) - sure - 0.3))
    hedef.mkdir(parents=True, exist_ok=True)
    for f_ in hedef.glob("*.jpg"): f_.unlink()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{bas:.2f}", "-i", str(ham), "-t", f"{sure + 0.1:.2f}",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},{C.FF_TON}", "-q:v", "3",
                    str(hedef / "%04d.jpg")], check=True)
    ham.unlink(missing_ok=True)
    return sorted(hedef.glob("*.jpg"))


def on_katman(V, klasor, ilk_kare):
    """Cam bilet ilk ekranının oturmuş hali (bütün öğeler yerinde) şeffaf katman olarak."""
    S0 = C.bilet_cam(V, {"bilet": ilk_kare}, klasor)   # klasor: geçici iş klasörü (docs'a _vid yazılmasın)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for kat in S0.katmanlar:
        ov.alpha_composite(kat[0], kat[1]) if isinstance(kat, tuple) else ov.alpha_composite(kat)
    K.yazilar(ov, S0.ogeler, S0.sure, 0.0)   # sahne sonundaki hal: fiyat, rozet, etiket, hap yerinde
    x, y, w, h = marka.KART
    maske = Image.new("L", (w, h), 0); ImageDraw.Draw(maske).rounded_rectangle((0, 0, w - 1, h - 1), 46, fill=255)
    return ov, C.Parilti(maske, (x, y), 0.9, 0.85)


def muzik(V, kimlik):
    p = K.muzik_sec(V, kimlik)
    ulke = K._ascii(V.get("ulke") or "")
    if p and K.bolge_bul(V) == "asya" and ulke and ulke not in p.stem:   # Filipinler'e Japon koto gitmesin
        t = sorted((KOK / "sablon" / "muzik_bolge" / "tropik").glob("*.mp3"))
        if t: p = t[sum(map(ord, kimlik)) % len(t)]
    return p


def main(kimlik, sehir="", zorla_ids=(), hedef_sure=9.0, haric=(), ara=()):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    V["normal"] = ""   # eski fiyat / yüzde hiçbir yerde yok (Yusuf 01.12)
    if V.get("tip") in ("ozet", "kampanya") or not V.get("fiyat"):
        raise SystemExit("Bilet fırsatı değil")
    is_ = KOK / "sablon" / "is_kisa" / kimlik
    if is_.exists(): shutil.rmtree(is_)
    is_.mkdir(parents=True)
    # tarihler kartta takvim sırasıyla (2 · 5 · 9 NİSAN); başlık fiyatı yine en ucuz tarihin fiyatı
    try:
        import datetime
        AY = {"oca": 1, "şub": 2, "sub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6, "tem": 7, "ağu": 8, "agu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12}
        def sira(t):
            m = re.match(r"\s*(\d+)\D.*?([A-Za-zçğıöşüÇĞİÖŞÜ]{3})", str(t.get("tarih", "")))
            return (AY.get(m.group(2).lower(), 13), int(m.group(1))) if m else (99, 99)
        if V.get("tarihler"): V["tarihler"] = sorted(V["tarihler"], key=sira)
    except Exception as e: print("tarih sıralanamadı:", e)
    vids = videolari_bul(V, sehir, zorla_ids, haric=haric, ara=ara)
    if len(vids) < 3: raise SystemExit(f"Yeterli doğru şehir videosu yok ({len(vids)}). --video ile ID verilebilir.")
    n = min(8, len(vids)); L = max(1.1, min(2.4, hedef_sure / n)); n = min(n, max(3, int(round(hedef_sure / L))))
    kesitler = []
    for i, (h, sec) in enumerate(vids[:n]):
        try:
            kr = kesit_cikar(h, sec, is_ / f"k{i}", L)
            if len(kr) >= int(L * FPS) - 2:
                isik = sum(Image.open(kr[0]).convert("L").resize((27, 48)).getdata()) / (27 * 48 * 255)
                kesitler.append({"id": h["id"], "tags": h.get("tags", ""), "kareler": kr, "isik": isik})
        except Exception as e:
            print("kesit alınamadı:", h.get("id"), str(e)[:100])
    if len(kesitler) < 3: raise SystemExit("Kesit çıkarılamadı")
    ilk = Image.open(kesitler[0]["kareler"][0]).convert("RGB")
    ov, parilti = on_katman(V, is_, ilk)
    kpk = int(round(L * FPS)); toplam_kare = kpk * len(kesitler); toplam = toplam_kare / FPS
    gor = klasor / "_kisa_v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(gor)], stdin=subprocess.PIPE)
    kapak = None
    for fi in range(toplam_kare):
        ks = kesitler[fi // kpk]; kr = ks["kareler"]
        arka = Image.open(kr[min(len(kr) - 1, fi % kpk)]).convert("RGB")
        k = marka.karartma(arka, V.get("karartma"), ks["isik"]).convert("RGBA")
        k.alpha_composite(ov)
        parilti.ciz(k, fi / FPS)
        img = k.convert("RGB")
        if fi == 0: kapak = img
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = muzik(V, kimlik)
    gecici = klasor / "_kisa_tmp.mp4"
    if parca:
        ofs = C.muzik_baslangici(parca)
        filtre = (f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,"
                  f"afade=t=out:st={max(0, toplam - 0.35):.2f}:d=0.35,volume=0.9[a]")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-ss", f"{ofs:.2f}", "-stream_loop", "-1", "-i", str(parca),
                            "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                            "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    else:
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", str(gecici)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses)")
    eski_json = klasor / "bilet_reel_pro.json"
    try: eski_tarz = json.load(open(eski_json)).get("tarz")
    except Exception: eski_tarz = None
    if (klasor / "bilet_reel_pro.mp4").exists() and eski_tarz != "kisa":
        shutil.copy(klasor / "bilet_reel_pro.mp4", klasor / "bilet_reel_uzun.mp4")
    gecici.replace(klasor / "bilet_reel_pro.mp4")
    kapak.save(klasor / "kapak.jpg", quality=92)
    # kontrol kolajı: her kesitin ortasından bir kare + Pixabay ID ve etiketleri
    kol = Image.new("RGB", (len(kesitler) * 270, 560), (10, 14, 24)); d = ImageDraw.Draw(kol)
    for i, ks in enumerate(kesitler):
        im = Image.open(ks["kareler"][len(ks["kareler"]) // 2]).convert("RGB").resize((270, 480))
        kol.paste(im, (i * 270, 0)); d.text((i * 270 + 6, 486), str(ks["id"]), fill=(255, 200, 80))
        d.text((i * 270 + 6, 506), K._ascii(ks["tags"])[:40], fill=(220, 220, 220))
        d.text((i * 270 + 6, 526), K._ascii(ks["tags"])[40:80], fill=(220, 220, 220))
    kol.save(klasor / "_kisa_kesitler.jpg", quality=85)
    json.dump({"muzik": parca.name if parca else None, "sure": round(toplam, 1), "tarz": "kisa", "kesit": len(kesitler),
               "kesit_sn": round(L, 2), "videolar": [ks["id"] for ks in kesitler], "bolge": K.bolge_bul(V)},
              open(eski_json, "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(is_, ignore_errors=True)
    print(f"Kısa Reels -> docs/{kimlik}/bilet_reel_pro.mp4 ({toplam:.1f} sn, {len(kesitler)} kesit × {L:.2f} sn, müzik {parca.name if parca else '-'})")


if __name__ == "__main__":
    a = sys.argv[1:]
    al = lambda k, v=None: a[a.index(k) + 1] if k in a else v
    liste = lambda k: [x.strip() for x in (al(k, "") or "").split(",") if x.strip()]
    main(a[0], al("--sehir", ""), liste("--video"), float(al("--sure", 9)), liste("--haric"), liste("--ara"))
