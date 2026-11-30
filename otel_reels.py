"""Gezi Reels'i (otomatik) — @geziotatil'in kendi postları için (kampanya otelleri, sezon/tema postları).
Yusuf 30.11: gezi Reels'i otomatiğe bağlanır ve @geziotatil'in kendi postlarıyla tetiklenir (bilet Reels'iyle çakışmaz).
Format (Yusuf 30.11, "en güzelini seç, neden orası"): 1) kanca: kampanyanın en etkileyici otelinin farkı, fiyatsız
2) neden orası: 2–3 kısa sahne  3) fiyat (eski çizili, % indirim)  4) "Listede N otel daha" (hepsi postta)
5) kapanış: "Bunu birlikte gideceğin kişiye gönder." + WhatsApp + takip.
Yavaş, sakin akış; müzik kütüphanedeki sakin parçalardan. Medya: sablon/is fotoğrafları (postun kendi bölge fotoğrafları);
veri.json "reels_gezi.videolar" {"kanca": id, "yer0": id, ...} verilirse o Pixabay videoları kullanılır.
Kampanya avcısı veri.json'a "reels_gezi" yazar: {"yildiz": otel sırası (0'dan), "kanca", "kanca_alt", "sebepler": [2–3],
"videolar": {"kanca": id, "sebep0": id, "sebep1": id, "sebep2": id, "fiyat": id, "kapanis": id}} (Pixabay video ID). Yoksa:
en yüksek puanlı otel, postun başlığı ve otelin etiketleri; görüntü olarak bölge fotoğrafları.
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

def yildiz_sec(V, O):
    """Reels'in odaklanacağı otel: kampanya avcısı reels_gezi.yildiz ile seçer; yoksa en yüksek puanlı, eşitse en çok indirimli."""
    R = V.get("reels_gezi") or {}
    y = R.get("yildiz")
    if isinstance(y, int) and 0 <= y < len(O): return y
    ham = V.get("oteller") or []
    def puan(i):
        try: return float(str(ham[i].get("puan", "0")).replace(",", "."))
        except (ValueError, IndexError): return 0.0
    return max(range(len(O)), key=lambda i: (puan(i), say(O[i].get("indirim") or 0)))

def sahneler(V, fotolar, plan, gk):
    """Yusuf 30.11: listeyi saymak yerine kampanyanın EN GÜZEL otelini öne çıkaran, kancalı Reels.
    1) kanca (fiyatsız, o otelin farkı)  2) neden orası: 2–3 kısa sahne  3) fiyat  4) "listede N otel daha"  5) kapanış."""
    P = {s["ad"]: s for s in (plan or {}).get("sahneler", [])}
    def kaynak(ad, foto, yon=1, z=(1.0, 1.10)):
        v = P.get(ad, {}).get("video")
        if v and (gk / v).exists(): return ("video", gk / v)
        return ("foto", fotolar.get(foto, fotolar["bilet"]), yon, z)
    R = V.get("reels_gezi") or {}
    O = ogeler(V); n = len(O)
    yi = yildiz_sec(V, O); Y = O[yi]; ham = (V.get("oteller") or [{}] * n)[yi] if V.get("oteller") else {}
    yer_kisa = str(ham.get("bolge") or Y["etiket"]).split(",")[0].strip()
    S = []
    # 1) Kanca: fiyat YOK; o otelin farkı (avcı yazar), yoksa postun teması
    k1 = " ".join(str(R.get("kanca") or V.get("baslik") or "").split())
    k2 = " ".join(str(R.get("kanca_alt") or f"{Y['ad']} · {yer_kisa}").split())
    spec = [(blok(k1, baslik_f(100 if len(k1) <= 30 else 84), hiza="orta", gen=W - 100, satir_ara=1.08), 0.0, 0)]
    if k2: spec.append((blok(k2, metin_f(48), ALTIN, hiza="orta", gen=W - 120), 0.7, 10))
    og = ortadan(spec, 700)
    for o in og[:1]: o.sure, o.kayma = 0.16, 10
    S.append(Sahne(3.0, kaynak("kanca", Y["foto"], 1, (1.0, 1.15)), og))
    # 2) Neden orası (2–3 sahne)
    seb = [str(s).strip() for s in (R.get("sebepler") or []) if str(s).strip()][:3]
    if not seb:
        seb = [x for x in list(ham.get("etiketler") or []) + [ham.get("pansiyon", ""), (f"Misafir puanı {ham['puan']}" if ham.get("puan") else "")] if x][:3]
    for i, c in enumerate(seb):
        spec = [(etiket(f"{Y['ad']}  ·  {yer_kisa}", ALTIN), 0.0, 0), (blok(c, baslik_f(80), satir_ara=1.1), 0.12, 4)]
        S.append(Sahne(2.3, kaynak(f"sebep{i}", Y["foto"], -1 if i % 2 == 0 else 1, (1.04, 1.13)), alttan(spec)))
    # 3) Fiyat
    og = []
    ust = blok(str(V.get("tarih") or V.get("birim") or ""), etiket_f(34), ALTIN); og.append(Yaz(ust, (W - ust.width) // 2, 520, 0.0))
    ad = blok(Y["ad"], baslik_f(88), hiza="orta", gen=W - 100, satir_ara=1.06); og.append(Yaz(ad, (W - ad.width) // 2, 580, 0.1))
    y = 600 + ad.height
    if Y.get("fiyat"):
        fy = blok(tl(Y["fiyat"]), kalin_f(180), ALTIN); og.append(Yaz(fy, (W - fy.width) // 2, y, 0.5, kayma=16)); y += fy.height - 20
        if Y.get("eski", 0) > Y["fiyat"]:
            e = blok("Normalde", metin_f(38), SOLUK); og.append(Yaz(e, (W - e.width) // 2, y, 0.9))
            c = CizilenFiyat(tl(Y["eski"]), 0, y + 36, 0.9, 1.3); c.img = blok(tl(Y["eski"]), kalin_f(64), (205, 210, 222))
            c.x = (W - c.img.width) // 2; og.append(c); y += 36 + c.img.height
        if Y.get("indirim"):
            hap = blok(f"%{Y['indirim']} indirim", etiket_f(44), (20, 22, 30))
            z = Image.new("RGBA", (hap.width - 30, 72), (0, 0, 0, 0))
            ImageDraw.Draw(z).rounded_rectangle((0, 0, z.width - 1, 71), 36, fill=(120, 220, 160, 255))
            og += [Yaz(z, (W - z.width) // 2, y + 24, 1.6, kayma=10), Yaz(hap, (W - hap.width) // 2, y + 2, 1.6, kayma=10)]; y += 110
    alt = " · ".join(x for x in [V.get("birim", ""), ham.get("pansiyon", "")] if x)
    if alt: a = blok(alt, metin_f(40), SOLUK, hiza="orta", gen=W - 100); og.append(Yaz(a, (W - a.width) // 2, y + 10, 1.8))
    S.append(Sahne(3.6, kaynak("fiyat", Y["foto"], 1, (1.06, 1.12)), og, karart=150, bulanik=True))
    # 4) Listede N otel daha
    digerleri = [o for j, o in enumerate(O) if j != yi]
    if digerleri:
        og = [Yaz(blok(f"Listede {len(digerleri)} otel daha", baslik_f(78), hiza="orta", gen=W - 100), 0, 470, 0.0)]
        og[0].x = (W - og[0].img.width) // 2
        y = 640
        for j, o in enumerate(digerleri[:5]):
            sat = blok(f"{o['ad']}", metin_f(42), hiza="sol", gen=W - 360)
            yerl = blok(str(o["etiket"]).split(",")[0], metin_f(32), SOLUK)
            og += [Yaz(sat, 110, y, 0.2 + j * 0.15, kayma=14), Yaz(yerl, 110, y + sat.height - 22, 0.25 + j * 0.15, kayma=14)]
            if o.get("fiyat"):
                f_ = blok(tl(o["fiyat"]), kalin_f(46), ALTIN); og.append(Yaz(f_, W - 110 - f_.width, y, 0.2 + j * 0.15, kayma=14))
            y += sat.height + yerl.height - 10
        son = blok("Hepsi postta · linkler WhatsApp kanalımızda", metin_f(36), SOLUK, hiza="orta", gen=W - 120)
        og.append(Yaz(son, (W - son.width) // 2, y + 30, 1.2))
        S.append(Sahne(3.4, kaynak("liste", "otel"), og, karart=175, bulanik=True))
    # 5) Kapanış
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
    try:
        from kapak import kapak_ciz
        O = ogeler(V); Y = O[yildiz_sec(V, O)]
        P = {s_["ad"]: s_ for s_ in (plan or {}).get("sahneler", [])}
        v = gk / P["kanca"]["video"] if "kanca" in P and (gk / P["kanca"]["video"]).exists() else None
        fiyatlar = [o["fiyat"] for o in O if o.get("fiyat")]
        kapak_ciz(v or fotolar.get(Y["foto"], fotolar["bilet"]), klasor / "kapak.jpg", V.get("ust") or V.get("etiket") or "",
                  " ".join(str(V.get("baslik") or "").split()), (f"{V.get('birim', '')}, {tl(min(fiyatlar))}'den" if fiyatlar else ""), "tatil")
    except Exception as e: print("kapak üretilemedi:", e)
    print(f"Gezi Reels'i -> docs/{kimlik}/gezi_reel_pro.mp4 ({toplam:.1f} sn, {len(S)} sahne, {parca.name})")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar)
