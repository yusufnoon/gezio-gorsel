"""Gezi Reels'i (otomatik) — @geziotatil'in kendi postları için (kampanya otelleri, sezon/tema postları).
Yusuf 30.11: gezi Reels'i otomatiğe bağlanır ve @geziotatil'in kendi postlarıyla tetiklenir (bilet Reels'iyle çakışmaz).
Sahneler: 1) kanca: postun teması (ör. "Yeni yılı bir otelde karşıla") + kısa alt satır
2) her otel (en çok 5) ayrı sahne: bölge görüntüsü, otel adı, pansiyon · puan, fiyat (eski fiyat çizili, % indirim)
   otel yoksa gezilecek yerler (ad + not)  3) kapanış: "Bunu birlikte gideceğin kişiye gönder." + WhatsApp + takip.
Yavaş, sakin akış; müzik kütüphanedeki sakin parçalardan. Medya: sablon/is fotoğrafları (postun kendi bölge fotoğrafları);
veri.json "reels_gezi.videolar" {"kanca": id, "yer0": id, ...} verilirse o Pixabay videoları kullanılır.
Metinler (isteğe bağlı) veri.json "reels_gezi": {"kanca", "kanca_alt", "notlar": [...]}.
Çıktı: docs/<kimlik>/gezi_reel_pro.mp4 + gezi_reel_pro.json
Kullanım: python otel_reels.py <kimlik> [--foto klasör] [--kare s1,s2]"""
import sys, json, pathlib, subprocess
from PIL import Image, ImageDraw
from reels import KOK, W, H, FPS
from gezi_reels import fotograflar
from gezi_yazili import blok, etiket, Yaz, alttan, ortadan, baslik_f, metin_f, kalin_f, etiket_f, golge2, SOLUK, ALTIN, cizgi
from bilet_pro import Sahne, kare_uret, CizilenFiyat, videolari_hazirla, say, tl, MUZIK

SAKIN = ("02-", "03-", "04-", "06-")   # chill-upbeat-summer, lofi-upbeat-clouds, sunny-travel-diary, atlasaudio-travel

def muzik_sec(kimlik):
    parcalar = sorted(p for p in MUZIK.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")) if MUZIK.exists() else []
    sakin = [p for p in parcalar if p.name.startswith(SAKIN)] or parcalar
    return sakin[sum(map(ord, kimlik)) % len(sakin)] if sakin else None

def ogeler(V):
    """Sahnelere girecek öğeler: kampanya otelleri, yoksa gezilecek yerler. Her öğe bir bölge fotoğrafına eşlenir."""
    yerler = [y for y in (V.get("yerler") or []) if y.get("ad")]
    adlar = [str(y["ad"]).lower() for y in yerler]
    R = V.get("reels_gezi") or {}
    notlar = R.get("notlar") or []
    out = []
    oteller = [o for o in (V.get("oteller") or []) if o.get("ad")][:5]
    for i, o in enumerate(oteller):
        b = str(o.get("bolge") or o.get("yer", "")).split(",")[0].strip()
        j = adlar.index(b.lower()) if b.lower() in adlar else min(i, max(0, len(yerler) - 1))
        alt = " · ".join(x for x in [o.get("pansiyon"), (f"{o['puan']} puan" if o.get("puan") else "")] if x)
        out.append({"etiket": o.get("yer") or b, "ad": o["ad"], "alt": notlar[i] if i < len(notlar) and notlar[i] else alt,
                    "fiyat": say(o.get("fiyat")), "eski": say(o.get("eski")), "indirim": o.get("indirim"), "foto": f"yer{j}"})
    if not out:
        for i, y in enumerate(yerler[:5]):
            out.append({"etiket": V.get("bolge") or V.get("varis") or "", "ad": y["ad"],
                        "alt": notlar[i] if i < len(notlar) and notlar[i] else " ".join(str(y.get("not", "")).split()), "foto": f"yer{i}"})
    return out

def sahneler(V, fotolar, plan, gk):
    P = {s["ad"]: s for s in (plan or {}).get("sahneler", [])}
    def kaynak(ad, foto, yon=1, z=(1.0, 1.10)):
        v = P.get(ad, {}).get("video")
        if v and (gk / v).exists(): return ("video", gk / v)
        return ("foto", fotolar.get(foto, fotolar["bilet"]), yon, z)
    R = V.get("reels_gezi") or {}
    O = ogeler(V); n = len(O)
    S = []
    # 1) Kanca: temanın kendisi (ilk karede ekranda)
    baslik = " ".join(str(R.get("kanca") or V.get("baslik") or V.get("etiket") or "").split())
    fiyatlar = [o["fiyat"] for o in O if o.get("fiyat")]
    alt = R.get("kanca_alt") or (f"{V.get('birim', '')}, {tl(min(fiyatlar))}'den başlayan fiyatlarla.".lstrip(", ") if fiyatlar else "")
    spec = []
    if V.get("ust"): spec.append((etiket(V["ust"], ALTIN), 0.0, 0))
    spec.append((blok(baslik, baslik_f(104 if len(baslik) <= 28 else 88), satir_ara=1.1), 0.0, 6))
    if alt: spec.append((blok(alt, metin_f(46), SOLUK), 0.7, 10))
    og = alttan(spec)
    for o in og[:2]: o.sure, o.kayma = 0.16, 10
    S.append(Sahne(3.2, kaynak("kanca", O[0]["foto"] if O else "yer0", 1, (1.0, 1.14)), og))
    # 2) Oteller / yerler: yavaş, her biri ayrı
    for i, o in enumerate(O):
        spec = [(etiket(f"{i + 1:02d} / {n:02d}  ·  {o['etiket']}", ALTIN), 0.05, 0), (blok(o["ad"], baslik_f(84), satir_ara=1.08), 0.15, 0)]
        if o.get("alt"): spec.append((blok(o["alt"], metin_f(42), SOLUK), 0.45, 6))
        og = alttan(spec, alt=1230 if o.get("fiyat") else 1470)
        if o.get("fiyat"):
            y = 1270; fy = blok(tl(o["fiyat"]), kalin_f(104), ALTIN); og.append(Yaz(fy, og[0].x, y, 0.7, kayma=14))
            x2 = og[0].x + fy.width + 10; y2 = y + 4
            if o.get("eski", 0) > o["fiyat"]:
                c = CizilenFiyat(tl(o["eski"]), x2, y2, 0.9, 1.2)
                c.img = blok(tl(o["eski"]), kalin_f(50), (205, 210, 222)); og.append(c); y2 += c.img.height - 6
            if o.get("indirim"):   # eski fiyatın ALTINDA, üst üste binmez
                hap = blok(f"%{o['indirim']} indirim", etiket_f(34), (20, 22, 30))
                z = Image.new("RGBA", (hap.width - 24, 54), (0, 0, 0, 0))
                ImageDraw.Draw(z).rounded_rectangle((0, 0, z.width - 1, 53), 27, fill=(120, 220, 160, 255))
                og += [Yaz(z, x2 + 22, y2 + 16, 1.4, kayma=10), Yaz(hap, x2 + 14, y2, 1.4, kayma=10)]
        S.append(Sahne(3.0, kaynak(f"yer{i}", o["foto"], -1 if i % 2 == 0 else 1, (1.03, 1.12)), og))
    # 3) Kapanış
    logo = Image.open(KOK / "sablon/logo/gezio_tatil_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((440, 240))
    og = [Yaz(logo, (W - logo.width) // 2, 400, 0.05)]
    og += ortadan([(blok("Bunu birlikte gideceğin kişiye gönder.", baslik_f(86), hiza="orta", gen=880, satir_ara=1.12), 0.2, 0),
                   (cizgi(), 0.6, 10),
                   (blok("Otel linkleri WhatsApp kanalımızda, bağlantı profilde.", metin_f(42), SOLUK, hiza="orta", gen=860), 0.7, 6),
                   (blok("Takip et, sıradaki fırsatı kaçırma.", metin_f(42), ALTIN, hiza="orta", gen=860), 1.0, 4),
                   (blok("@geziotatil   ·   @geziobilet", etiket_f(32), SOLUK, aralik=2), 1.3, 20)], 640)
    S.append(Sahne(3.8, kaynak("kapanis", "kapanis"), og, karart=160))
    return S

def main(kimlik, foto_klasoru=None, anlar=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    tatil = kimlik.startswith("TATIL-") or V.get("hesap") == "tatil"
    if not tatil or V.get("tip") == "ozet" or V.get("reels") is False:
        print("@geziotatil'in kendi postu değil: gezi Reels'i üretilmedi"); return
    if not ogeler(V) or len(ogeler(V)) < 3:
        print("En az 3 otel/yer gerekir: gezi Reels'i üretilmedi"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    gk = fk / "gezi_otel"
    plan = None
    if not foto_klasoru and (V.get("reels_gezi") or {}).get("videolar"):
        plan = videolari_hazirla({"reels_bilet": {"videolar": V["reels_gezi"]["videolar"]}}, gk)
    fotolar = fotograflar(fk); golge = golge2()
    S = sahneler(V, fotolar, plan, gk); toplam = sum(s.sure for s in S)
    if anlar:
        bas, hedef = 0, {}
        for sc in S:
            for a in anlar:
                if bas <= a < bas + sc.sure: hedef[(id(sc), round((a - bas) * FPS))] = a
            bas += sc.sure
        for t, rgb, sc in kare_uret(S, golge):
            a = hedef.get((id(sc), round(t * FPS)))
            if a is not None: rgb.save(klasor / f"_kare_{a:05.2f}.png")
        print("kareler hazır, toplam", round(toplam, 1), "sn"); return
    goruntu, gecici = klasor / "_gezi_v.mp4", klasor / "_gezi_tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
    for _, rgb, _ in kare_uret(S, golge): ff.stdin.write(rgb.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = muzik_sec(kimlik)
    if not parca: raise SystemExit("Müzik kütüphanesi boş: gezi Reels'i otomatik gidemez")
    filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.6,afade=t=out:st={max(0, toplam - 2):.2f}:d=2,volume=0.85[a]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-stream_loop", "-1", "-i", str(parca),
                        "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    goruntu.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (müzik)")
    gecici.replace(klasor / "gezi_reel_pro.mp4")
    json.dump({"muzik": parca.name, "sure": round(toplam, 1), "tarz": "gezi"}, open(klasor / "gezi_reel_pro.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Gezi Reels'i -> docs/{kimlik}/gezi_reel_pro.mp4 ({toplam:.1f} sn, {len(S)} sahne, {parca.name})")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar)
