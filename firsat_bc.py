"""Fırsat Reels'i — iki aday düzen (03.12; Yusuf + ChatGPT + Claude fikirleri, Viral Skor'a sorulacak):
B "birlesik" (~14 sn): 1) tam ekran AYDINLIK şehir, üstte el yazısı kanca, altta küçük cam şerit (rota, haplar, tarih, büyük fiyat)
   + tek satır takip çağrısı · 2) yerler TAM EKRAN, 1,2 sn'de bir, isimler küçük · 3) "Uçak tamam. Peki otel?" + 8+ puanlı otellerde
   gecelik X TL'den + @geziotatil · 4) "Bu rota kiminle güzel olur?" + [Arkadaşına gönder | Takip et] + WhatsApp; başa döner.
C "dogal" (~10 sn): afiş yok. Şehir ve yerler tam ekran akar; üstte el yazısı kanca, altta sabit küçük yazı (rota · tarih · fiyat);
   son 1,6 sn küçük çağrı. Seyahat videosu gibi, kart yok.
Görüntü kuralı: yer adı ancak etiketinde o yerin adı geçen videoya/fotoğrafa yazılır; çizim/hediyelik/yapay zekâ yok; aynı görüntü
iki kez yok; bulunamayan yer atlanır.
Çıktı: docs/<kimlik>/aday_<birlesik|dogal>.mp4 (+ _aday_kesitler.jpg). Paylaşılan Reels'e (bilet_reel_pro.mp4) dokunmaz;
--yayin ile seçilen aday bilet_reel_pro.mp4 olur.
Kullanım: python firsat_bc.py <kimlik> <birlesik|dogal> [--sehir Manila] [--video id,id] [--haric id,id] [--kanca "…"] [--yayin]"""
import sys, json, re, subprocess, pathlib, shutil, math
from PIL import Image, ImageDraw, ImageFilter
import karusel_reels as K
import cam_reels as C
import kisa_reels as KR
import firsat_c as FC
from cam_bilet import f, olc, yaz, sigdir, cam_kart, ucak_beyaz, BEYAZ, ALTIN, YESIL
from kapak_tasarim import bilgiler, bayrak_daire

W, H, FPS = K.W, K.H, K.FPS
KOK = K.KOK
TURUNCU, SOLUK, LACI = (254, 140, 1), (226, 230, 238), (2, 16, 40)


def gradyan(ust_yuk=560, ust_a=150, alt_yuk=980, alt_a=215):
    """Şehir aydınlık kalsın: genel karartma yok; sadece üstte ve altta yazı okunsun diye yumuşak geçiş."""
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for y in range(ust_yuk): d.line([(0, y), (W, y)], fill=(2, 10, 26, int(ust_a * (1 - y / ust_yuk) ** 1.6)))
    for y in range(alt_yuk): d.line([(0, H - y), (W, H - y)], fill=(2, 10, 26, int(alt_a * (1 - y / alt_yuk) ** 1.4)))
    return g


def kanca_sec(V, B, tur):
    if V.get("kanca_c"): return str(V["kanca_c"])
    ya = V.get("varisYa") or (V.get("varis", "") + "'a")
    m = re.match(r"\s*\d+\D.*?([A-Za-zçğıöşüÇĞİÖŞÜ]{3})", str(((V.get("tarihler") or [{}])[0]).get("tarih", "")) or str(V.get("ucus", "")))
    ay = FC.AY_LOC.get(m.group(1).lower(), "") if m else ""
    fs = K.tlf(K.say(B["fiyat"]))
    if tur == "fiyat": return f"{fs} TL'ye {ya} uçuyorsun."
    return (f"{ay} manzaran bu olabilir." if ay else "Manzaran bu olabilir.")


def bilgi_seridi(V, B, k, y0=1150):
    """Altta küçük cam şerit. Satır 1: bayrak + IST ✈ MNL (sol), haplar (sağ). Satır 2: tarih (sol), büyük fiyat (sağ).
    Satır 3: FIRSAT rozeti (sol), etiket (sağ)."""
    x, w, h = 60, W - 120, 340
    cam_kart(k, x, y0, w, h, r=40)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    bd = bayrak_daire(B["bayrak"], 50); tx = x + 34
    if bd: k.alpha_composite(bd, (tx, y0 + 26)); tx += bd.width + 16
    kf = f("k7", 60); yaz(k, (tx, y0 + 20), B["k1"], kf, BEYAZ, ar=1); tx += olc(d0, B["k1"], kf, 1) + 14
    u = ucak_beyaz(34); k.alpha_composite(u, (int(tx), y0 + 44)); tx += u.width + 14
    yaz(k, (tx, y0 + 20), B["k2"], kf, BEYAZ, ar=1); tx += olc(d0, B["k2"], kf, 1) + 22
    hl = [(B["yon"], "c"), ("DİREKT", "yesil") if B["direkt"] else (B["akt"] or "AKTARMALI", "c")]
    if B["vize"]: hl.append((B["vize"], "yesil_c" if B["vize"] in ("VİZESİZ", "KİMLİKLE", "KAPIDA VİZE") else "c"))
    t = Image.new("RGBA", (W, 80), (0, 0, 0, 0)); FC.haplar_ciz(t, W // 2, 0, hl); hp = t.crop(t.getbbox())
    yer = x + w - 30 - tx
    if hp.width > yer: hp = hp.resize((int(yer), int(hp.height * yer / hp.width)), Image.LANCZOS)
    k.alpha_composite(hp, (int(x + w - 30 - hp.width), y0 + 30 + (54 - hp.height) // 2))
    tk = C.tarih_kisa(V)
    yaz(k, (x + 36, y0 + 122), "TARİH", f("b6", 24), SOLUK, ar=3)
    yaz(k, (x + 36, y0 + 152), tk, sigdir(tk, "k7", 56, 400), BEYAZ, ar=1)
    fs = K.tlf(K.say(B["fiyat"])); boy = 140
    while boy > 90 and olc(d0, fs, f("k7", boy)) + olc(d0, "TL", f("k7", int(boy * .38))) + 12 > w - 480: boy -= 4
    g1, g2 = olc(d0, fs, f("k7", boy)), olc(d0, "TL", f("k7", int(boy * .38))); xr = x + w - 36
    yaz(k, (xr - g2, y0 + 110 + boy * 0.55), "TL", f("k7", int(boy * .38)), ALTIN)
    yaz(k, (xr - g2 - 12 - g1, y0 + 110), fs, f("k7", boy), ALTIN)
    rz, et = C.rozet_etiket(V)
    rk = K.hap(rz, "N", 28, TURUNCU, px=20, py=6); k.alpha_composite(rk, (x + 34, y0 + 262))
    if et: yaz(k, (xr, y0 + 276), et, sigdir(et, "b6", 30, w - 280), (235, 238, 245), hiza="sag")


def takip_satiri(k, y):
    """Tek satır takip çağrısı (Yusuf: ilk sayfada; görüntüyü kesmesin)."""
    fn = f("k7", 38); s = "+ Takip et"; d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    yazi = "Her gün bir ucuz bilet  ·  "; fy = f("k6", 38)
    g1 = olc(d0, yazi, fy); g2 = olc(d0, s, fn) + 44; x0 = W / 2 - (g1 + g2) / 2
    yaz(k, (x0, y), yazi, fy, BEYAZ)
    kat = Image.new("RGBA", k.size, (0, 0, 0, 0))
    ImageDraw.Draw(kat).rounded_rectangle((x0 + g1 - 4, y - 6, x0 + g1 + g2, y + 52), 29, fill=(255, 255, 255, 245))
    k.alpha_composite(kat); yaz(k, (x0 + g1 + 18, y), s, fn, LACI, golge=False)


def kesit_kare(ks, t):
    kr = ks["kareler"]; return Image.open(kr[min(len(kr) - 1, int(t * FPS))]).convert("RGB")


def yer_kare(y, p, sure):
    if y["tur"] == "video": return Image.open(y["kareler"][min(len(y["kareler"]) - 1, int(p * sure * FPS))]).convert("RGB")
    return K.kenburns(K.kapla(y["foto"], W, H), p, W, H, 1.0, 1.06)


def main(kimlik, duzen, sehir="", zorla=(), haric=(), kanca="", yayin=False):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8")); V["normal"] = ""
    if kanca: V["kanca_c"] = kanca
    for y in V.get("yerler") or []: y.pop("foto", None)   # hazırlığın fotoğrafları doğrulanamıyor (Nürnberg'de çizim çıktı)
    try:
        AY = {"oca": 1, "şub": 2, "sub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6, "tem": 7, "ağu": 8, "agu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12}
        def sira(t):
            m = re.match(r"\s*(\d+)\D.*?([A-Za-zçğıöşüÇĞİÖŞÜ]{3})", str(t.get("tarih", "")))
            return (AY.get(m.group(2).lower(), 13), int(m.group(1))) if m else (99, 99)
        if V.get("tarihler"): V["tarihler"] = sorted(V["tarihler"], key=sira)
    except Exception: pass
    B = bilgiler(V)
    is_ = KOK / "sablon" / "is_kisa" / f"{kimlik}-{duzen}"
    if is_.exists(): shutil.rmtree(is_)
    is_.mkdir(parents=True)
    KS = 1.1 if duzen == "birlesik" else 1.25          # şehir kesiti
    KY = 1.2 if duzen == "birlesik" else 1.25          # yer kesiti
    n_sehir = 3 if duzen == "birlesik" else 2
    vids = KR.videolari_bul(V, sehir, list(zorla), adet=n_sehir + 2, haric=haric)
    sehir_k = []
    for i, (h, sec) in enumerate(vids):
        if len(sehir_k) >= n_sehir: break
        try:
            kr = KR.kesit_cikar(h, sec, is_ / f"s{i}", KS + 0.4)
            sehir_k.append({"id": h["id"], "tags": h.get("tags", ""), "kareler": kr})
        except Exception as e: print("kesit alınamadı:", h.get("id"), str(e)[:80])
    if not sehir_k: raise SystemExit("Şehir videosu yok")
    yerler = FC.yer_medyasi(V, sehir, {k["id"] for k in sehir_k} | {int(x) for x in haric}, is_)[:4]
    gr = gradyan()
    # sahne listesi: (başlangıç, süre, kare(t_yerel) fonksiyonu)
    S = []
    if duzen == "birlesik":
        ust = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ust.alpha_composite(gr)
        lg = K.logo("bilet", 170); ust.alpha_composite(lg, (W // 2 - lg.width // 2, 200))
        FC.el_yaz(ust, W / 2, 300, kanca_sec(V, B, "fiyat"), 96, BEYAZ, aci=3, gen=W - 120)
        bilgi_seridi(V, B, ust); takip_satiri(ust, 1520)
        P1 = KS * len(sehir_k)
        S.append((P1, lambda t: _kom(kesit_kare(sehir_k[min(len(sehir_k) - 1, int(t // KS))], t % KS), ust)))
        if yerler:
            n = len(yerler)
            yk = []
            for j, y in enumerate(yerler):
                o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o.alpha_composite(gradyan(420, 120, 760, 200))
                FC.el_yaz(o, W / 2, 210, f"{V.get('varisDa') or V.get('varis', '')} seni bekleyenler", 64, BEYAZ, aci=2, gen=W - 160)
                yaz(o, (70, 1440), f"{j + 1:02d} / {n:02d}", f("k6", 34), ALTIN, ar=3)
                yaz(o, (70, 1482), y["ad"], sigdir(y["ad"], "k6", 66, W - 140), BEYAZ)
                if y["not"]: yaz(o, (72, 1566), y["not"], sigdir(y["not"], "b5", 34, W - 150), (240, 242, 248))
                yk.append(o)
            S.append((KY * n, lambda t: _kom(yer_kare(yerler[min(n - 1, int(t // KY))], (t % KY) / KY, KY), yk[min(n - 1, int(t // KY))])))
        otel = FC.otel_satiri(V)
        if otel:
            m_ = re.search(r"([\d.]+) TL", otel); fiyat_o = m_.group(1) if m_ else ""
            o3 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o3.alpha_composite(gradyan(0, 0, 1300, 225))
            FC.el_yaz(o3, W / 2, 820, "Uçak tamam. Peki otel?", 104, BEYAZ, aci=3, gen=W - 120)
            o3b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fy = f("k7", 150); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); g1 = olc(d0, fiyat_o, fy); g2 = olc(d0, "TL'den", f("k7", 60))
            x0 = W / 2 - (g1 + g2 + 14) / 2
            yaz(o3b, (x0, 1010), fiyat_o, fy, ALTIN); yaz(o3b, (x0 + g1 + 14, 1080), "TL'den", f("k7", 60), ALTIN)
            yaz(o3b, (W / 2, 1180), "8+ puanlı oteller  ·  gecelik" if "8+" in otel else "Otellerde gecelik", f("b6", 40), BEYAZ, hiza="orta")
            yaz(o3b, (W / 2, 1270), "Konaklama rehberi: @geziotatil", f("k6", 42), (150, 240, 185), hiza="orta")
            arka_o = (yerler[-1] if yerler else None)
            def otel_k(t, a=arka_o):
                img = yer_kare(a, 1.0, KY) if a else kesit_kare(sehir_k[-1], KS)
                k = _kom(img, o3)
                if t > 0.45: k.alpha_composite(_sol(o3b, min(1, (t - 0.45) / 0.3)))
                return k
            S.append((2.6, otel_k))
        o4 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o4.alpha_composite(gradyan(0, 0, 1500, 230))
        FC.el_yaz(o4, W / 2, 760, "Bu rota kiminle güzel olur?", 108, BEYAZ, aci=3, gen=W - 110)
        yaz(o4, (W / 2, 1240), "Her gün yeni rotalar, yeni fırsatlar.", f("k6", 44), BEYAZ, hiza="orta")
        yaz(o4, (W / 2, 1310), "Bilet linki WhatsApp kanalımızda", f("b6", 38), SOLUK, hiza="orta")
        yaz(o4, (W / 2, 1380), "@geziobilet   ·   @geziotatil", f("k6", 38), ALTIN, ar=2, hiza="orta")
        import ozel_cam
        stik = ozel_cam.eylem_hapi("Arkadaşına gönder", "Takip et")
        def kapanis(t):
            k = _kom(kesit_kare(sehir_k[0], min(KS, t * 0.4)), o4)
            lt = t - 0.3
            if lt > 0:
                s_ = 0.6 + 0.48 * K.ease(lt / 0.22) if lt < 0.22 else (1.08 - 0.08 * K.ease((lt - 0.22) / 0.2) if lt < 0.42 else 1.0)
                im = stik.resize((int(stik.width * s_), int(stik.height * s_)), Image.BICUBIC)
                k.alpha_composite(im, (int(W / 2 - im.width / 2), int(1080 - im.height / 2)))
            return k
        S.append((2.8, kapanis))
    else:   # doğal
        alt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); alt.alpha_composite(gradyan(520, 140, 760, 210))
        FC.el_yaz(alt, W / 2, 250, kanca_sec(V, B, "hayal"), 104, BEYAZ, aci=3, gen=W - 120)
        kal = B["kalkis"] + (" (SAW)" if "sabiha" in str(V.get("ucus", "")).lower() else "")
        tr = lambda x: str(x).replace("I", "ı").replace("İ", "i").lower()
        s1 = f"{kal} → {B['varis']}"; s2 = " · ".join(x for x in [tr(B["yon"]), "direkt" if B["direkt"] else tr(B["akt"] or ""), tr(B["vize"] or "")] if x)
        yaz(alt, (70, 1330), s1, sigdir(s1, "k6", 54, W - 140), BEYAZ)
        s2 = ("T" + s2[1:]) if s2.startswith("t") else (("G" + s2[1:]) if s2.startswith("g") else s2)
        yaz(alt, (70, 1398), s2, sigdir(s2, "b6", 36, W - 140), (235, 238, 245))
        tk = C.tarih_kisa(V); fs = K.tlf(K.say(B["fiyat"]))
        yaz(alt, (70, 1452), tk, sigdir(tk, "k6", 46, 520), BEYAZ, ar=1)
        fy = f("k7", 118); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); g1 = olc(d0, fs, fy)
        yaz(alt, (W - 70 - olc(d0, "TL'den", f("k7", 46)) - 10 - g1, 1410), fs, fy, ALTIN)
        yaz(alt, (W - 70, 1468), "TL'den", f("k7", 46), ALTIN, hiza="sag")
        yerler_y = []
        for j, y in enumerate(yerler):
            o = Image.new("RGBA", (W, H), (0, 0, 0, 0)); yaz(o, (70, 1250), y["ad"], sigdir(y["ad"], "b6", 40, W - 140), (255, 255, 255, 235))
            yerler_y.append(o)
        akis = [("s", s) for s in sehir_k] + [("y", y, o) for y, o in zip(yerler, yerler_y)]
        def akis_k(t):
            i = min(len(akis) - 1, int(t // KY)); a = akis[i]; tl = t - i * KY
            img = kesit_kare(a[1], tl) if a[0] == "s" else yer_kare(a[1], tl / KY, KY)
            k = _kom(img, alt)
            if a[0] == "y": k.alpha_composite(a[2])
            return k
        S.append((KY * len(akis), akis_k))
        son = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        import ozel_cam
        stik = ozel_cam.eylem_hapi("Arkadaşına gönder", "Takip et")
        son.alpha_composite(stik.resize((int(stik.width * .8), int(stik.height * .8))), (int(W / 2 - stik.width * .4), 1530))
        S.append((1.6, lambda t: _kom(_kom(kesit_kare(sehir_k[0], min(KS, t)), alt), son) if True else None))
    # render
    toplam = sum(s[0] for s in S); ilk = None
    gor = klasor / f"_{duzen}_v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(gor)], stdin=subprocess.PIPE)
    bas = []; t0 = 0
    for s in S: bas.append(t0); t0 += s[0]
    for fi in range(int(round(toplam * FPS))):
        t = fi / FPS; i = max(j for j, b in enumerate(bas) if b <= t + 1e-6)
        img = S[i][1](t - bas[i]).convert("RGB")
        if i + 1 < len(S) and t > bas[i] + S[i][0] - 0.2:   # sahneler arası kısa yumuşak geçiş
            img = Image.blend(img, S[i + 1][1](0.0).convert("RGB"), (t - (bas[i] + S[i][0] - 0.2)) / 0.2)
        if fi == 0: ilk = img
        if t > toplam - 0.3: img = Image.blend(img, ilk, (t - (toplam - 0.3)) / 0.3)   # döngü
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = KR.muzik(V, kimlik); ofs = C.muzik_baslangici(parca) if parca else 0
    cik = klasor / f"aday_{duzen}.mp4"
    filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,afade=t=out:st={max(0, toplam - 0.4):.2f}:d=0.4,volume=0.9[a]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-ss", f"{ofs:.2f}", "-stream_loop", "-1", "-i", str(parca),
                        "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(cik)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses)")
    ilk.save(klasor / f"aday_{duzen}_kapak.jpg", quality=90)
    bilgi = {"duzen": duzen, "sure": round(toplam, 1), "muzik": parca.name if parca else None, "sehir_videolari": [s["id"] for s in sehir_k],
             "yerler": [[y["ad"], y["tur"], y["id"]] for y in yerler], "kanca": kanca_sec(V, B, "fiyat" if duzen == "birlesik" else "hayal")}
    json.dump(bilgi, open(klasor / f"aday_{duzen}.json", "w", encoding="utf-8"), ensure_ascii=False)
    parcalar = [(kesit_kare(s, 0.5), f"sehir {s['id']}") for s in sehir_k] + [(yer_kare(y, 0.5, KY), f"{y['tur']} {y['id']} {K._ascii(y['ad'])[:22]}") for y in yerler]
    kol = Image.new("RGB", (len(parcalar) * 240, 450), (10, 14, 24)); dk = ImageDraw.Draw(kol)
    for i, (im, a) in enumerate(parcalar): kol.paste(im.resize((240, 426)), (i * 240, 0)); dk.text((i * 240 + 6, 430), a, fill=(255, 200, 80))
    kol.save(klasor / "_aday_kesitler.jpg", quality=85)
    if yayin:
        shutil.copy(cik, klasor / "bilet_reel_pro.mp4"); shutil.copy(klasor / f"aday_{duzen}_kapak.jpg", klasor / "kapak.jpg")
        json.dump({"muzik": bilgi["muzik"], "sure": bilgi["sure"], "tarz": "kisa", "duzen": duzen, **{k_: bilgi[k_] for k_ in ("sehir_videolari", "yerler", "kanca")}},
                  open(klasor / "bilet_reel_pro.json", "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(is_, ignore_errors=True)
    print(f"{duzen} -> docs/{kimlik}/aday_{duzen}.mp4 ({toplam:.1f} sn, {len(sehir_k)} şehir, {len(yerler)} yer) {bilgi['yerler']}")


def _kom(img, kat):
    k = img.convert("RGBA") if img.mode != "RGBA" else img.copy(); k.alpha_composite(kat); return k


def _sol(kat, a):
    if a >= 1: return kat
    k = kat.copy(); k.putalpha(kat.getchannel("A").point(lambda v: int(v * a))); return k


if __name__ == "__main__":
    a = sys.argv[1:]
    al = lambda k, v=None: a[a.index(k) + 1] if k in a else v
    liste = lambda k: [x.strip() for x in (al(k, "") or "").split(",") if x.strip()]
    main(a[0], a[1], al("--sehir", ""), liste("--video"), liste("--haric"), al("--kanca", ""), "--yayin" in a)
