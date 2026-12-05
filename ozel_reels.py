"""Gezio özel Reels'leri (fırsat postundan bağımsız), Yusuf 30.11:
  tur "tahmin": yavaş, içine çeken video + sakin müzik. Kanca ("Gözlerini kapat…") → yerin 2–3 yavaş görüntüsü →
               "Buraya gidiş-dönüş kaç TL sence?" + ipucu → "Tahminini yoruma yaz, cevap profilimizde". Fiyat videoda YOK.
  tur "kaydet": kaydedilip gönderilecek liste ("Kışın vizesiz gidebileceğin 5 şehir"): kapak → her madde bir sahne → kapanış.
Girdi: docs/<kimlik>/ozel.json  (alanlar aşağıda, sahneler()'de). Videolar Pixabay ID'siyle (PIXABAY_KEY) indirilir.
Çıktı: docs/<kimlik>/ozel_reel.mp4 + ozel_reel.json  ·  Kullanım: python ozel_reels.py <kimlik> [--kare 1.0,5.5]"""
import sys, json, os, subprocess, pathlib, urllib.request
from PIL import Image
from reels import KOK, W, H, FPS, ease
from gezi_yazili import blok, etiket, Yaz, ortadan, alttan, baslik_f, metin_f, etiket_f, golge2, SOLUK, ALTIN, BEYAZ, cizgi

LACI = (2, 10, 26)
UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel)"}
GECIS = {"tahmin": 0.9, "kaydet": 0.35}

def video_indir(vid, hedef, yavas=1.0, kx=None):
    """Pixabay video ID → 1080x1920, 30 fps, 16 sn (yavas > 1 ise ağır çekim).
    kx: yatay videoda dikey kesitin yeri (0 = sol, 0,5 = orta, 1 = sağ); ozel.json "kirp": {"<id>": 0.35}."""
    if hedef.exists(): return hedef
    if str(vid).startswith("yerel:"):   # 05.12: repoda hazır üretilmiş video (ör. harita25.py rota haritası) — olduğu gibi kullanılır
        import shutil; shutil.copy(KOK / "sablon" / "yerel" / (str(vid)[6:] + ".mp4"), hedef); return hedef
    key = os.environ["PIXABAY_KEY"]
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?key={key}&id={int(vid)}", headers=UA), timeout=30))
    v = (d.get("hits") or [{}])[0].get("videos", {})
    sec = next((v[k] for k in ("large", "medium") if v.get(k, {}).get("url") and 1080 <= min(v[k].get("width", 0), v[k].get("height", 0)) <= 2160), None) \
        or next((v[k] for k in ("medium", "large", "small") if v.get(k, {}).get("url")), None)
    ham = hedef.with_suffix(".ham.mp4")
    with urllib.request.urlopen(urllib.request.Request(sec["url"], headers=UA), timeout=120) as r, open(ham, "wb") as f:
        while True:
            c = r.read(1 << 20)
            if not c: break
            f.write(c)
    vf = f"setpts={yavas}*PTS," if yavas != 1 else ""
    if yavas > 1.3: vf += f"fps={FPS},tblend=all_mode=average:all_opacity=0.35,"   # ağır çekimde kare tekrarı yumuşasın
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ham), "-t", "16", "-an", "-vf",
                    f"{vf}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}" + (f":(iw-{W})*{float(kx):.3f}:0" if kx is not None else "") + f",fps={FPS}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(hedef)], check=True)
    ham.unlink(missing_ok=True)
    return hedef

class Kaynak:
    """Videoyu sırayla okur; sahne boyunca hafif, yavaş yakınlaşma (z0 → z1)."""
    def __init__(self, yol, sure, z=(1.0, 1.06)):
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(yol), "-t", f"{sure + 0.5:.2f}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.sure, self.z, self.son = sure, z, None
    def kare(self, t):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.son = Image.frombytes("RGB", (W, H), b)
        im = self.son or Image.new("RGB", (W, H), LACI)
        z = self.z[0] + (self.z[1] - self.z[0]) * ease(min(1, t / self.sure))
        if z > 1.001:
            cw, ch = W / z, H / z; x, y = (W - cw) / 2, (H - ch) / 2
            im = im.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.BILINEAR)
        return im
    def kapat(self):
        try: self.p.kill()
        except Exception: pass

class Sahne:
    def __init__(self, sure, video, ogeler=(), karart=0, z=(1.0, 1.06)):
        self.sure, self.video, self.ogeler, self.karart, self.z = sure, video, list(ogeler), karart, z

def ortada(img, y, t0, sure=1.0, kayma=10):
    return Yaz(img, (W - img.width) // 2, y, t0, sure=sure, kayma=kayma)

def sahneler(S, gk):
    if S.get("duzen") == "cam":
        import ozel_cam
        return ozel_cam.sahneler(S, gk, Sahne)
    tur = S["tur"]; V = lambda i: gk / f"v_{S['videolar'][i]}.mp4"
    out = []
    if tur == "tahmin":
        # alanlar: sehir, ulke, kanca, kanca_alt?, anlar[2] (2. ve 3. görüntü için kısa cümle, boş olabilir), soru, ipucu, videolar[4]
        # kanca satır satır belirir ("Gözlerini kapat." → 1,3 sn sonra "Kar yağıyor…"): yavaş, içine çeken giriş
        k = [(blok(c.strip(), baslik_f(84), hiza="orta", gen=W - 140, satir_ara=1.15), 0.5 + 1.3 * j, 10 if j else 0)
             for j, c in enumerate(str(S["kanca"]).split("\n")) if c.strip()]
        if S.get("kanca_alt"): k.append((blok(S["kanca_alt"], metin_f(46), SOLUK, hiza="orta", gen=W - 160), 0.5 + 1.3 * len(k), 14))
        og = ortadan(k, 760)
        for o in og: o.sure, o.kayma = 1.2, 8
        out.append(Sahne(4.6, V(0), og, karart=40, z=(1.0, 1.07)))
        an = S.get("anlar") or ["", ""]
        e = etiket(f"{S['sehir']}  ·  {S['ulke']}", ALTIN, 30)
        og = [ortada(e, 820, 0.6)]
        if an[0]: og.append(ortada(blok(an[0], baslik_f(64), hiza="orta", gen=W - 160), 880, 1.0))
        out.append(Sahne(4.0, V(1), og, karart=30, z=(1.02, 1.08)))
        og = [ortada(blok(an[1], baslik_f(64), hiza="orta", gen=W - 160), 840, 0.7)] if len(an) > 1 and an[1] else []
        out.append(Sahne(3.8, V(2), og, karart=30, z=(1.0, 1.06)))
        og = ortadan([(blok(S["soru"], baslik_f(90), hiza="orta", gen=W - 120, satir_ara=1.1), 0.5, 0),
                      (blok(S.get("ipucu", ""), metin_f(44), ALTIN, hiza="orta", gen=W - 160), 2.0, 22)], 700)
        for o in og: o.sure, o.kayma = 1.0, 8
        out.append(Sahne(5.2, V(3), og, karart=70, z=(1.0, 1.05)))
        logo = Image.open(KOK / "sablon/logo/gezio_bilet_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((380, 200))
        og = [ortada(logo, 520, 0.3, 0.8)]
        og += ortadan([(blok("Tahminini yoruma yaz.", baslik_f(92), hiza="orta", gen=W - 120), 0.5, 0),
                       (cizgi(), 1.0, 10),
                       (blok(S.get("cevap", "Cevap profilimizde 👀").replace(" 👀", ""), metin_f(48), BEYAZ, hiza="orta", gen=W - 160), 1.2, 4),
                       (blok("Bunu birlikte gideceğin kişiye gönder.", metin_f(40), ALTIN, hiza="orta", gen=W - 160), 1.8, 26),
                       (blok("@geziobilet   ·   @geziotatil", etiket_f(32), SOLUK, aralik=2), 2.2, 22)], 760)
        out.append(Sahne(4.4, V(3), og, karart=165, z=(1.05, 1.08)))
    else:
        # alanlar: baslik, alt, maddeler[{ad, ulke, bilgi, not}], videolar[kapak + her madde], kapanis_soru
        M = S["maddeler"]; n = len(M)
        og = alttan([(etiket(S.get("ust", "KAYDET · LAZIM OLACAK"), ALTIN), 0.0, 0),
                     (blok(S["baslik"], baslik_f(96), satir_ara=1.08), 0.05, 6),
                     (blok(S.get("alt", ""), metin_f(46), SOLUK), 0.6, 12)])
        for o in og[:2]: o.sure, o.kayma = 0.18, 8
        out.append(Sahne(3.2, V(0), og, karart=40, z=(1.0, 1.08)))
        for i, m in enumerate(M):
            spec = [(etiket(f"{i + 1:02d} / {n:02d}", ALTIN), 0.0, 0), (blok(m["ad"], baslik_f(110)), 0.05, 0),
                    (blok(m["bilgi"], etiket_f(40), ALTIN), 0.25, 4)]
            if m.get("not"): spec.append((blok(m["not"], metin_f(44), SOLUK), 0.45, 10))
            out.append(Sahne(2.8, V(i + 1), alttan(spec), karart=20, z=(1.02, 1.09)))
        logo = Image.open(KOK / "sablon/logo/gezio_bilet_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((380, 200))
        og = [ortada(logo, 470, 0.05, 0.5)]
        og += ortadan([(blok(S.get("kapanis_soru", "Hangisine gidersin? Yoruma yaz."), baslik_f(84), hiza="orta", gen=W - 120, satir_ara=1.1), 0.2, 0),
                       (cizgi(), 0.6, 10),
                       (blok("Bunu birlikte gideceğin kişiye gönder.", metin_f(44), BEYAZ, hiza="orta", gen=W - 160), 0.8, 6),
                       (blok("Ucuz bilet çıkınca ilk biz paylaşırız: takip et.", metin_f(40), ALTIN, hiza="orta", gen=W - 160), 1.2, 6),
                       (blok("@geziobilet   ·   @geziotatil", etiket_f(32), SOLUK, aralik=2), 1.5, 22)], 700)
        out.append(Sahne(4.0, V(n), og, karart=165, z=(1.05, 1.08)))
    return out

def gx(s, X):
    """Bir sahneye giriş geçişi: sahnenin kendi "gecis" değeri varsa o, yoksa genel X."""
    g = getattr(s, "gecis", None)
    return X if g is None else float(g)

def toplam_sure(sc_list, X):
    return sum(s.sure for s in sc_list) - sum(gx(s, X) for s in sc_list[1:])

def kareler(sc_list, golge, X):
    """Sahneler geçiş süresi kadar üst üste biner (yumuşak geçiş; sahneye özel "gecis" ile sert kesme). Her karede etkin 1–2 sahne çizilip karıştırılır."""
    bas, t = [], 0.0
    for i, s in enumerate(sc_list): bas.append(t); t += s.sure - (gx(sc_list[i + 1], X) if i < len(sc_list) - 1 else 0)
    toplam = t; kay = {}
    for fi in range(int(round(toplam * FPS))):
        T = fi / FPS; katman = []
        for i, s in enumerate(sc_list):
            if bas[i] <= T < bas[i] + s.sure:
                if i not in kay: kay[i] = Kaynak(s.video, s.sure, s.z)
                lt = T - bas[i]; im = kay[i].kare(lt).convert("RGBA"); im.alpha_composite(golge)
                if s.karart: im.alpha_composite(Image.new("RGBA", (W, H), LACI + (s.karart,)))
                for o in s.ogeler: o.ciz(im, lt)
                Xi = gx(s, X)
                a = 1.0 if i == 0 or Xi <= 0 or lt >= Xi else ease(lt / Xi)
                katman.append((im.convert("RGB"), a))
            elif i in kay and T >= bas[i] + s.sure: kay.pop(i).kapat()
        kare = katman[0][0]
        for im, a in katman[1:]: kare = Image.blend(kare, im, a)
        yield T, kare
    for k in kay.values(): k.kapat()

def kapak_yap(S, gk, klasor):
    """05.12 Yusuf (sabit kural 14): BÜTÜN kapaklar tek dil — hook'lu V8 kapak. Kancası olan içerikte kapak başlığı
    = videonun kancası (beyaz satır + turuncu vurgu); takvimli kaydet/plan içeriğinde plan_kapak (KAYDET etiketli cam kart)."""
    from kapak import kapak_ciz, kare_al
    v = gk / f"v_{S['videolar'][0]}.mp4"
    sah = S.get("sahneler") or []
    if any(x.get("tip") == "takvim" for x in sah) and any(x.get("tip") == "kanca" for x in sah):
        import plan_kapak
        return plan_kapak.ciz(kare_al(v, 0.15), S, klasor / "kapak.jpg")
    k = next((x for x in sah if x.get("tip") == "kanca"), None)
    hook = None
    if k and (k.get("satirlar") or k.get("vurgu")):
        hook = " ".join(k.get("satirlar") or []) + ("\n" + k["vurgu"].rstrip(".") if k.get("vurgu") else "")
    if S.get("kapak_hook"): hook = S["kapak_hook"]   # 05.12: satır kırılımı elle ("…\n…")
    if S["tur"] == "tahmin":
        kapak_ciz(v, klasor / "kapak.jpg", (S.get("kapak_ust") or "Tahmin et"), hook or S.get("kapak_baslik") or S["sehir"], S.get("kapak_alt", "Gidiş-dönüş kaç TL sence?"), logo=S.get("hesap", "bilet"))
    else:
        kapak_ciz(v, klasor / "kapak.jpg", (S.get("kapak_ust") or "Kaydet · lazım olacak"), hook or S.get("kapak_baslik", S["baslik"]), S.get("kapak_alt", ""), logo=S.get("hesap", "bilet"))

def main(kimlik, anlar=None):
    klasor = KOK / "docs" / kimlik
    S = json.load(open(klasor / "ozel.json", encoding="utf-8"))
    gk = pathlib.Path("/tmp/ozel_v"); gk.mkdir(exist_ok=True)
    yavas = S.get("yavas") or (1.35 if S["tur"] == "tahmin" else 1.0)   # 02.12: ozel.json "yavas" (ör. 1.8 = ağır akış)
    for vid in dict.fromkeys(S["videolar"]): video_indir(vid, gk / f"v_{vid}.mp4", yavas, (S.get("kirp") or {}).get(str(vid)))
    kapak_yap(S, gk, klasor)
    if anlar == "kapak": print("kapak hazır"); return
    sc = sahneler(S, gk); X = S.get("gecis", GECIS[S["tur"]])
    golge = golge2() if S.get("alt_golge", True) else Image.new("RGBA", (W, H), (0, 0, 0, 0))   # 03.12: yazı üstteyse alt karartma kapatılabilir
    toplam = toplam_sure(sc, X)
    if anlar:
        for T, kare in kareler(sc, golge, X):
            for a in anlar:
                if abs(T - a) < 0.5 / FPS: kare.save(klasor / f"_kare_{a:05.2f}.png")
        print("kareler hazır", round(toplam, 1)); return
    goruntu, gecici = klasor / "_oz_v.mp4", klasor / "_oz_tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
    for _, kare in kareler(sc, golge, X): ff.stdin.write(kare.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    m = S.get("muzik"); parca = None
    if not m and S.get("muzik_tur"):   # Yusuf 04.12: katalogdan türe göre (dj / piyano / lounge / akustik / noel / bölgesel)
        import gezio_kimlik as G
        sec = G.muzik_sec(S["muzik_tur"], klasor.name, senkron=False)
        if sec: parca = KOK / "sablon" / sec["muzik"]
    for kl in (() if parca else ("sablon/muzik_sakin", "sablon/muzik", *sorted(str(p.relative_to(KOK)) for p in (KOK / "sablon/muzik_bolge").glob("*")))):
        if m and (KOK / kl / m).exists(): parca = KOK / kl / m; break
    if not parca: raise SystemExit(f"müzik bulunamadı: {m}")
    giris = 1.5 if S["tur"] == "tahmin" else 0.4
    filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d={giris},afade=t=out:st={max(0, toplam - 2.5):.2f}:d=2.5,volume=0.9[a]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-stream_loop", "-1", "-i", str(parca), "-filter_complex", filtre,
                        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    goruntu.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (müzik)")
    gecici.replace(klasor / "ozel_reel.mp4")
    json.dump({"tur": S["tur"], "tarz": S["tur"], "muzik": parca.name, "sure": round(toplam, 1)}, open(klasor / "ozel_reel.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Özel Reels ({S['tur']}) -> docs/{kimlik}/ozel_reel.mp4 ({toplam:.1f} sn, {parca.name})")

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], "kapak" if "--kapak" in a else [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None)
