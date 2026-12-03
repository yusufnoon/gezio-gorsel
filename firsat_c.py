"""Fırsat Reels'i — C düzeni (Yusuf 03.12): amaç ilk 2–3 saniyede merak + izlemeye devam + takip.
1) BİLET (~3,3 sn): sade cam kart 0. saniyede tam (şehir, el yazısı kanca, rota, haplar, tarih, büyük fiyat), arkada şehrin
   gerçek HD kesitleri akar. Kartın altında takip çağrısı ("Her gün bir ucuz bilet…" + "Fırsatlar için takip et").
   2. saniyeden sonra "Gidince gezeceğin yerler ↓" (devam ettirir).
2) KABİN CAMI (~1,3 sn × 4–6 yer): geniş uçak camında yerlerin HD videoları "pat pat" (video yoksa o yerin fotoğrafı),
   yer adı camın içinde; camın altında tek satır otel fiyatı (8+ puanlı otellerde gecelik en ucuz) ve aktarma bilgisi.
3) KAPANIŞ (~2,4 sn): "Buraya kiminle gidersin?" + [Gönder | Takip et] sticker + WhatsApp kanalı; sonra başa döner.
Yer videosu ancak etiketinde yer adından bir kelime geçiyorsa kullanılır (yanlış yer adıyla görüntü olmasın); şehir kesitleri
kisa_reels'teki kurallarla (etikette şehir adı, 1080p, yapay zekâ etiketi yok).
Çıktı: docs/<kimlik>/bilet_reel_pro.mp4 (tarz "kisa", duzen "C"), kapak.jpg, _kisa_kesitler.jpg (kontrol).
Kullanım: python firsat_c.py <kimlik> [--sehir Manila] [--video id,id] [--haric id,id] [--ara "q1,q2"] [--kanca "…"]"""
import sys, json, re, subprocess, pathlib, shutil, urllib.request, urllib.parse, os, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import karusel_reels as K
import cam_reels as C
import kisa_reels as KR
import marka
from cam_bilet import f, olc, yaz, sigdir, cam_kart, ayrac, ucak_beyaz, BEYAZ, ALTIN, YESIL
from kapak_tasarim import bilgiler, bayrak_daire

W, H, FPS = K.W, K.H, K.FPS
KOK = K.KOK
TURUNCU, SOLUK, LACI = (254, 140, 1), (226, 230, 238), (2, 16, 40)
AY_LOC = {"oca": "Ocak'ta", "şub": "Şubat'ta", "sub": "Şubat'ta", "mar": "Mart'ta", "nis": "Nisan'da", "may": "Mayıs'ta",
          "haz": "Haziran'da", "tem": "Temmuz'da", "ağu": "Ağustos'ta", "agu": "Ağustos'ta", "eyl": "Eylül'de", "eki": "Ekim'de",
          "kas": "Kasım'da", "ara": "Aralık'ta"}
P1, KESIT, P3, GEC = 3.3, 1.3, 2.4, 0.3


def el(boy): return ImageFont.truetype(str(KOK / "sablon/font/CaveatBrush-Regular.ttf"), boy)


def el_yaz(k, cx, y, s, boy, renk=BEYAZ, aci=3, gen=None):
    """El yazısı satır: hafif eğik, yumuşak gölgeli, ortalı."""
    fn = el(boy); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    while gen and d0.textlength(s, font=fn) > gen and boy > 30: boy -= 4; fn = el(boy)
    g = int(d0.textlength(s, font=fn)) + 40; t = Image.new("RGBA", (g, int(boy * 1.5)), (0, 0, 0, 0))
    sh = Image.new("RGBA", t.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((20, 6), s, font=fn, fill=(0, 8, 22, 170))
    t.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5))); ImageDraw.Draw(t).text((20, 2), s, font=fn, fill=renk + (255,))
    t = t.rotate(aci, Image.BICUBIC, expand=True); k.alpha_composite(t, (int(cx - t.width / 2), int(y)))
    return t.height


def hap(k, cx, y, s, tur):
    fn = f("k6", 30); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); g = int(olc(d0, s, fn, 1)) + 40; h = 54
    im = Image.new("RGBA", (g + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if tur == "yesil": d.rounded_rectangle((2, 2, g, h), h // 2, fill=YESIL + (240,))
    elif tur == "yesil_c": d.rounded_rectangle((2, 2, g, h), h // 2, fill=(25, 179, 107, 40), outline=(150, 240, 185, 255), width=3)
    else: d.rounded_rectangle((2, 2, g, h), h // 2, fill=(255, 255, 255, 30), outline=(255, 255, 255, 235), width=3)
    yaz(im, (g / 2 + 2, 10), s, fn, (150, 240, 185) if tur == "yesil_c" else BEYAZ, ar=1, hiza="orta", golge=False)
    k.alpha_composite(im, (int(cx - im.width / 2), int(y))); return im.width


def haplar_ciz(k, cx, y, liste):
    gen = []
    for s, tur in liste:
        t = Image.new("RGBA", (W, 80), (0, 0, 0, 0)); gen.append(hap(t, W // 2, 0, s, tur))
    top = sum(gen) + 16 * (len(gen) - 1); x = cx - top / 2
    for (s, tur), g in zip(liste, gen): hap(k, x + g / 2, y, s, tur); x += g + 16


def kanca_metni(V, B):
    if V.get("kanca_c"): return str(V["kanca_c"])
    m = re.match(r"\s*\d+\D.*?([A-Za-zçğıöşüÇĞİÖŞÜ]{3})", str(((V.get("tarihler") or [{}])[0]).get("tarih", "")) or str(V.get("ucus", "")))
    ay = AY_LOC.get(m.group(1).lower(), "") if m else ""
    ya = V.get("varisYa") or (V.get("varis", "") + "'a")
    ek = " direkt!" if B["direkt"] else (", vizesiz!" if B["vize"] in ("VİZESİZ", "KİMLİKLE") else "!")
    return (f"{ay} {ya}" if ay else ya) + ek


def bilet_katmani(V):
    """Sade cam kart + takip çağrısı (0. saniyede tam). Döner: (ana katman, 'devam' katmanı)."""
    B = bilgiler(V); k = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lg = marka.logo("bilet"); k.alpha_composite(lg, (W // 2 - lg.width // 2, 190))
    x, y, w, h = 110, 300, 860, 1000
    cam_kart(k, x, y, w, h, kesikler=(222, 505))
    cx = x + w / 2
    # şehir + bayrak
    bd = bayrak_daire(B["bayrak"], 66); sf = sigdir(K.buyuk(B["varis"]), "k7", 80, w - 200, 2)
    g = olc(ImageDraw.Draw(k), K.buyuk(B["varis"]), sf, 2); tx = cx - (g + ((bd.width + 20) if bd else 0)) / 2
    if bd: k.alpha_composite(bd, (int(tx), y + 30)); tx += bd.width + 20
    yaz(k, (tx, y + 30), K.buyuk(B["varis"]), sf, BEYAZ, ar=2)
    el_yaz(k, cx, y + 106, kanca_metni(V, B), 60, (255, 196, 110), aci=2, gen=w - 90)
    ayrac(k, x + 40, x + w - 40, y + 222)
    # rota kodları
    kf = f("k7", 120); ry = y + 236
    yaz(k, (x + 50, ry), B["k1"], kf, BEYAZ); yaz(k, (x + w - 50, ry), B["k2"], kf, BEYAZ, hiza="sag")
    d = ImageDraw.Draw(k); ly = ry + 70; l0, l1 = x + 260, x + w - 260
    for xx in range(int(l0), int(l1), 16): d.line([(xx, ly), (xx + 8, ly)], fill=(255, 255, 255, 200), width=3)
    u = ucak_beyaz(40); k.alpha_composite(u, (int(cx - u.width / 2), int(ly - u.height / 2)))
    kal = B["kalkis"] + (" SAW" if "sabiha" in str(V.get("ucus", "")).lower() else "")
    yaz(k, (x + 54, ry + 134), kal, f("b5", 30), SOLUK); yaz(k, (x + w - 54, ry + 134), B["varis"], f("b5", 30), SOLUK, hiza="sag")
    # haplar
    hl = [(B["yon"], "c"), ("DİREKT", "yesil") if B["direkt"] else (B["akt"] or "AKTARMALI", "c")]
    if B["vize"]: hl.append((B["vize"], "yesil_c" if B["vize"] in ("VİZESİZ", "KİMLİKLE", "KAPIDA VİZE") else "c"))
    haplar_ciz(k, cx, y + 424, hl)
    ayrac(k, x + 56, x + w - 56, y + 505, kesik=True)
    # tarih + fiyat
    tk = C.tarih_kisa(V); yaz(k, (cx, y + 524), tk, sigdir(tk, "k7", 76, w - 90, 1), BEYAZ, ar=1, hiza="orta")
    fs = K.tlf(K.say(B["fiyat"])); boy = 200; d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    while boy > 120 and olc(d0, fs, f("k7", boy)) + olc(d0, "TL", f("k7", int(boy * .38))) + 14 > w - 80: boy -= 4
    g1, g2 = olc(d0, fs, f("k7", boy)), olc(d0, "TL", f("k7", int(boy * .38))); x0 = cx - (g1 + g2 + 14) / 2
    yaz(k, (x0, y + 606), fs, f("k7", boy), ALTIN); yaz(k, (x0 + g1 + 14, y + 606 + boy * 0.55), "TL", f("k7", int(boy * .38)), ALTIN)
    rz, et = C.rozet_etiket(V)
    rk = K.hap(rz, "N", 36, TURUNCU, px=28, py=8); k.alpha_composite(rk, (int(cx - rk.width / 2), y + 822))
    if et: yaz(k, (cx, y + 886), et, sigdir(et, "b6", 36, w - 80), BEYAZ, hiza="orta")
    saat = re.search(r"(\d{1,2}:\d{2})", str(V.get("ucus", "")))
    alt = " · ".join(x_ for x_ in [str(V.get("havayolu", "")).strip(), f"kalkış {saat.group(1)}" if saat else ""] if x_)
    if alt: yaz(k, (cx, y + 938), alt, sigdir(alt, "b5", 28, w - 100), (210, 216, 228), hiza="orta")
    # takip çağrısı (Yusuf 03.12: ilk sayfada)
    el_yaz(k, W / 2, 1318, "Her gün bir ucuz bilet paylaşıyoruz.", 62, BEYAZ, aci=2, gen=W - 160)
    fn = f("k7", 42); s = "+  Fırsatlar için takip et"; g = int(olc(d0, s, fn)) + 70; py = 1418
    pil = Image.new("RGBA", (g + 30, 110), (0, 0, 0, 0)); dp = ImageDraw.Draw(pil)
    gl = Image.new("RGBA", pil.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle((18, 22, g + 12, 96), 37, fill=(0, 6, 20, 150))
    pil.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
    dp.rounded_rectangle((15, 15, g + 15, 91), 38, fill=(255, 255, 255, 250), outline=(255, 196, 110, 255), width=4)
    yaz(pil, (15 + g / 2, 27), s, fn, LACI, hiza="orta", golge=False)
    k.alpha_composite(pil, (int(W / 2 - pil.width / 2), py))
    dv = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hh = el_yaz(dv, W / 2 - 30, 1530, "Gidince gezeceğin yerler", 58, (255, 196, 110), aci=2)
    fn_ = el(58); gw = ImageDraw.Draw(dv).textlength("Gidince gezeceğin yerler", font=fn_)
    ax, ay = W / 2 - 30 + gw / 2 + 34, 1530 + hh / 2   # aşağı ok (el yazısı fontunda ok yok, elle çizilir)
    da = ImageDraw.Draw(dv); c_ = (255, 196, 110, 255)
    da.line([(ax, ay - 26), (ax, ay + 22)], fill=c_, width=6); da.line([(ax - 16, ay + 6), (ax, ay + 24), (ax + 16, ay + 6)], fill=c_, width=6, joint="curve")
    return k, dv


def kabin_zemin():
    """Uçak kabini duvarı + geniş cam çerçevesi (cam içi saydam, oraya video konur)."""
    z = Image.new("RGB", (W, H)); d = ImageDraw.Draw(z)
    for yy in range(H):
        t = yy / H; c = tuple(int(a + (b - a) * t) for a, b in zip((44, 48, 58), (16, 18, 24))); d.line([(0, yy), (W, yy)], fill=c)
    for yy in (120, 1700, 1790): d.line([(0, yy), (W, yy)], fill=(60, 64, 74), width=2)
    z = z.filter(ImageFilter.GaussianBlur(1)).convert("RGBA")
    x, y, w, h, r = 80, 300, 920, 1080, 380
    bez = Image.new("L", (W, H), 0); ImageDraw.Draw(bez).rounded_rectangle((x - 40, y - 40, x + w + 40, y + h + 40), r + 40, fill=255)
    gr = Image.new("RGBA", (W, H)); dg = ImageDraw.Draw(gr)
    for yy in range(y - 40, y + h + 41):
        t = (yy - y + 40) / (h + 80); v = int(205 - 70 * t); dg.line([(0, yy), (W, yy)], fill=(v, v + 2, v + 6, 255))
    gr.putalpha(bez); sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle((x - 46, y - 30, x + w + 46, y + h + 56), r + 46, fill=(0, 0, 0, 160))
    z.alpha_composite(sh.filter(ImageFilter.GaussianBlur(26))); z.alpha_composite(gr)
    ic = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(ic).rounded_rectangle((x - 8, y - 8, x + w + 8, y + h + 8), r + 8, fill=(20, 22, 28, 255))
    z.alpha_composite(ic)
    maske = Image.new("L", (w, h), 0); ImageDraw.Draw(maske).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    parlak = Image.new("RGBA", (w, h), (255, 255, 255, 0)); dpl = ImageDraw.Draw(parlak)
    for i in range(160): dpl.line([(i * 2 - 300, 0), (i * 2 + 200, h)], fill=(255, 255, 255, int(16 * math.sin(math.pi * i / 160))), width=2)
    parlak.putalpha(Image.composite(parlak.getchannel("A"), Image.new("L", (w, h), 0), maske))
    perde = Image.new("RGBA", (w, h), (0, 0, 0, 0)); dpr = ImageDraw.Draw(perde)
    for yy in range(0, 96): v = int(232 - yy * 0.5); dpr.line([(0, yy), (w, yy)], fill=(v, v, v + 4, 255))
    dpr.line([(0, 96), (w, 96)], fill=(150, 152, 158, 255), width=4)
    dpr.rounded_rectangle((w / 2 - 70, 70, w / 2 + 70, 92), 10, fill=(170, 172, 178, 255))
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(gl).rectangle((0, 96, w, 130), fill=(0, 0, 0, 120))
    perde.alpha_composite(gl.filter(ImageFilter.GaussianBlur(10)))
    perde.putalpha(Image.composite(perde.getchannel("A"), Image.new("L", (w, h), 0), maske))
    parlak.alpha_composite(perde)
    ust = Image.new("RGBA", (w, h), (0, 0, 0, 0)); du = ImageDraw.Draw(ust)
    for yy in range(h):   # alt kısım: yer adı okunsun diye kararır
        a = int(200 * max(0, (yy - h * 0.55) / (h * 0.45)) ** 1.4); du.line([(0, yy), (w, yy)], fill=(2, 10, 26, a))
    ust.putalpha(Image.composite(ust.getchannel("A"), Image.new("L", (w, h), 0), maske))
    return z, (x, y, w, h), maske, parlak, ust


TR_EN = {"kilisesi": "church", "parki": "park", "korfezi": "bay", "sarayi": "palace", "evi": "house", "kalesi": "castle",
         "koprusu": "bridge", "camii": "mosque", "kulesi": "tower", "meydani": "square", "muzesi": "museum", "golu": "lake",
         "carsisi": "bazaar", "mahallesi": "", "tapinagi": "temple", "plaji": "beach", "adasi": "island", "selalesi": "waterfall",
         "dagi": "mountain", "caddesi": "street", "bahcesi": "garden", "pazari": "market", "katedrali": "cathedral", "kopru": "bridge"}
SANAT = ("painting", "illustration", "drawing", "tin", "box", "souvenir", "toy", "model", "map", "poster", "postcard", "vector",
         "cartoon", "clipart", "sketch", "watercolor")


def yer_medyasi(V, sehir, haric_ids, is_):
    """Her yer için sırayla: (1) etiketinde yerin adı geçen HD video, (2) hazırlıkta seçilmiş onaylı fotoğraf (veri.json),
    (3) etiketinde yer ya da şehir adı geçen gerçek fotoğraf (resim/çizim/hediyelik değil). Aynı görüntü iki yere KONMAZ;
    uygun görüntü yoksa o yer atlanır (yanlış görüntüye yer adı yazılmasın)."""
    anah_sehir = KR.anahtarlar(V, sehir); sonuc = []; kullanilan = set(haric_ids)
    genel = {"city", "park", "church", "palace", "market", "tower", "bridge", "street", "museum", "temple", "castle", "square",
             "district", "house", "old", "town", "global", "bay", "fort", "garden", "lake", "beach", "island"}
    sehir_q = sehir or K._ascii(V.get("varis", ""))
    for i, yer in enumerate([y for y in (V.get("yerler") or []) if y.get("ad")][:6]):
        kel_ham = re.findall(r"[a-z]+", KR.katla(yer["ad"]).replace("ß", "ss"))
        q_kel = [TR_EN.get(t, t) for t in kel_ham]; q = " ".join(x for x in q_kel if x) + f" {sehir_q}"
        kel = [t for t in kel_ham if len(t) >= 4 and t not in TR_EN and t not in genel and t not in anah_sehir]   # şehir adı yer kanıtı sayılmaz
        sec = None
        if kel:
            for h in KR.pixabay({"q": q}):
                if h.get("id") in kullanilan: continue
                tg = KR.katla(h.get("tags", "")) + " " + KR.katla(h.get("pageURL", ""))
                if not any(t in tg for t in kel): continue
                v, neden = KR.uygun(h, set(kel))
                if v: sec = ("video", h, v); break
        if not sec and str(yer.get("foto", "")).startswith("http"):   # hazırlığın seçtiği onaylı fotoğraf
            try:
                b = urllib.request.urlopen(urllib.request.Request(yer["foto"], headers=K.UA), timeout=40).read()
                if len(b) > 60000: sec = ("onayli", {"id": f"onayli{i}"}, b)
            except Exception as e: print("onaylı foto inmedi:", yer["ad"], str(e)[:60])
        if not sec:
            try:
                key = os.environ.get("PIXABAY_KEY", "")
                u = "https://pixabay.com/api/?" + urllib.parse.urlencode({"key": key, "q": q, "image_type": "photo", "per_page": 20, "safesearch": "true", "order": "popular"})
                for h in json.load(urllib.request.urlopen(urllib.request.Request(u, headers=K.UA), timeout=30)).get("hits", []):
                    tg = KR.katla(h.get("tags", ""))
                    if h.get("id") in kullanilan or h.get("imageWidth", 0) < 1600: continue
                    if any(y_ in tg for y_ in KR.YASAK + SANAT): continue
                    if not any(t in tg for t in kel + list(anah_sehir)): continue
                    sec = ("foto", h, h["largeImageURL"]); break
            except Exception as e: print("foto arama hatası:", q, str(e)[:80])
        if not sec: print("yer için uygun görüntü yok, atlandı:", yer["ad"]); continue
        kullanilan.add(sec[1]["id"]); hedef = is_ / f"y{i}"
        try:
            if sec[0] == "video":
                kr = KR.kesit_cikar(sec[1], sec[2], hedef, KESIT)
                sonuc.append({"ad": yer["ad"], "not": " ".join(str(yer.get("not", "")).split()), "tur": "video", "id": sec[1]["id"], "kareler": kr})
            else:
                hedef.mkdir(parents=True, exist_ok=True); p = hedef / "foto.jpg"
                p.write_bytes(sec[2] if sec[0] == "onayli" else urllib.request.urlopen(urllib.request.Request(sec[2], headers=K.UA), timeout=60).read())
                sonuc.append({"ad": yer["ad"], "not": " ".join(str(yer.get("not", "")).split()), "tur": sec[0], "id": sec[1]["id"],
                              "foto": C.renk_tonu(Image.open(p).convert("RGB"))})
        except Exception as e: print("yer görüntüsü alınamadı:", yer["ad"], str(e)[:80])
    print("yerler:", [(s["ad"], s["tur"], s["id"]) for s in sonuc])
    return sonuc


def otel_satiri(V):
    L = (V.get("otel") or {}).get("liste") or []
    def num(x):
        try: return float(str(x).replace(".", "").replace(",", "."))
        except Exception: return None
    iyi = [num(o.get("fiyat")) for o in L if (num(o.get("puan")) or 0) >= 8 and num(o.get("fiyat"))]
    tum = [num(o.get("fiyat")) for o in L if num(o.get("fiyat"))]
    if iyi: return f"8+ puanlı otellerde gecelik {K.tlf(min(iyi))} TL'den"
    if tum: return f"Otellerde gecelik {K.tlf(min(tum))} TL'den"
    return ""


def main(kimlik, sehir="", zorla=(), haric=(), ara=(), kanca=""):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8")); V["normal"] = ""
    if kanca: V["kanca_c"] = kanca
    if V.get("tip") in ("ozet", "kampanya") or not V.get("fiyat"): raise SystemExit("Bilet fırsatı değil")
    try:   # kartta tarihler takvim sırasıyla
        AY = {"oca": 1, "şub": 2, "sub": 2, "mar": 3, "nis": 4, "may": 5, "haz": 6, "tem": 7, "ağu": 8, "agu": 8, "eyl": 9, "eki": 10, "kas": 11, "ara": 12}
        def sira(t):
            m = re.match(r"\s*(\d+)\D.*?([A-Za-zçğıöşüÇĞİÖŞÜ]{3})", str(t.get("tarih", "")))
            return (AY.get(m.group(2).lower(), 13), int(m.group(1))) if m else (99, 99)
        if V.get("tarihler"): V["tarihler"] = sorted(V["tarihler"], key=sira)
    except Exception: pass
    is_ = KOK / "sablon" / "is_kisa" / kimlik
    if is_.exists(): shutil.rmtree(is_)
    is_.mkdir(parents=True)
    # 1) şehir kesitleri (bilet sayfası)
    n1 = max(3, round(P1 / 1.1))
    vids = KR.videolari_bul(V, sehir, list(zorla), adet=n1, haric=haric, ara=ara)
    if not vids: raise SystemExit("Şehir videosu yok")
    L1 = P1 / len(vids); sehir_k = []
    for i, (h, sec) in enumerate(vids):
        try:
            kr = KR.kesit_cikar(h, sec, is_ / f"s{i}", L1 + GEC)
            isik = sum(Image.open(kr[0]).convert("L").resize((27, 48)).getdata()) / (27 * 48 * 255)
            sehir_k.append({"id": h["id"], "tags": h.get("tags", ""), "kareler": kr, "isik": isik})
        except Exception as e: print("kesit alınamadı:", h.get("id"), str(e)[:80])
    if not sehir_k: raise SystemExit("Kesit çıkarılamadı")
    L1 = P1 / len(sehir_k)
    # 2) yerler
    kullanilan = {k["id"] for k in sehir_k} | {int(x) for x in haric}
    yerler = yer_medyasi(V, sehir, kullanilan, is_)
    bk, devam = bilet_katmani(V)
    kz, (wx, wy, ww, wh), maske, parlak, ust = kabin_zemin()
    otel = otel_satiri(V)
    B = bilgiler(V); akt = "" if B["direkt"] else (str(V.get("aktarma", "")).split("·")[0].strip())
    mk = re.search(r"aktarma\s*\(([^)]+)\)", str(V.get("ucus", "")))
    if akt and mk: akt += f" · {mk.group(1).split(',')[0].strip()}"
    kabin_ust = kz.copy()
    el_yaz(kabin_ust, W / 2, 150, f"{V.get('varisDa') or V.get('varis', '')} gezeceğin yerler", 72, BEYAZ, aci=2, gen=W - 120)
    if otel:
        fn = f("k6", 42); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); g = int(olc(d0, otel, fn)) + 80
        pk = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cam_kart(pk, int(W / 2 - g / 2), 1440, g, 84, r=42)
        yaz(pk, (W / 2, 1458), otel, fn, BEYAZ, hiza="orta"); kabin_ust.alpha_composite(pk)
    if akt: yaz(kabin_ust, (W / 2, 1550), akt, sigdir(akt, "b6", 34, W - 160), SOLUK, hiza="orta")
    yer_yazi = []
    for n, y in enumerate(yerler):
        t = Image.new("RGBA", (ww, wh), (0, 0, 0, 0))
        yaz(t, (70, wh - 300), f"{n + 1:02d} / {len(yerler):02d}", f("k6", 40), ALTIN, ar=3)
        yaz(t, (70, wh - 250), K.buyuk(y["ad"]), sigdir(K.buyuk(y["ad"]), "k7", 92, ww - 140), BEYAZ)
        if y["not"]: yaz(t, (72, wh - 140), y["not"], sigdir(y["not"], "b6", 38, ww - 150), (255, 255, 255, 235))
        yer_yazi.append(t)
    # 3) kapanış katmanı
    kp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lg = K.logo("bilet", 340); kp.alpha_composite(lg, (W // 2 - lg.width // 2, 300))
    el_yaz(kp, W / 2, 560, "Buraya kiminle gidersin?", 120, BEYAZ, aci=3, gen=W - 120)
    yaz(kp, (W / 2, 1180), "Bilet ve otel linkleri WhatsApp kanalımızda", f("b6", 40), SOLUK, hiza="orta")
    yaz(kp, (W / 2, 1250), "@geziobilet   ·   @geziotatil", f("k6", 40), ALTIN, ar=2, hiza="orta")
    import ozel_cam
    stik = ozel_cam.eylem_hapi("Arkadaşına gönder", "Takip et")
    # zaman çizelgesi
    n2 = len(yerler); T1, T2 = P1, P1 + n2 * KESIT; toplam = T2 + P3
    son_kare = None
    def arka_kabin(t2):
        i = min(n2 - 1, int(t2 // KESIT)); y = yerler[i]; p = (t2 - i * KESIT) / KESIT
        if y["tur"] == "video":
            kr = y["kareler"]; img = Image.open(kr[min(len(kr) - 1, int(p * KESIT * FPS))]).convert("RGB")
            img = img.resize((W, H)) if img.size != (W, H) else img
        else: img = K.kenburns(K.kapla(y["foto"], W, H), p, W, H, 1.0, 1.06)
        sx = (W - ww) // 2; sy = (H - wh) // 2; cam = img.crop((sx, sy, sx + ww, sy + wh)).convert("RGBA")
        cam.alpha_composite(parlak); cam.alpha_composite(ust); cam.alpha_composite(yer_yazi[i])
        k = kabin_ust.copy(); k.paste(cam, (wx, wy), maske); return k
    def bilet_kare(t):
        i = min(len(sehir_k) - 1, int(t // L1)); ks = sehir_k[i]; kr = ks["kareler"]
        img = Image.open(kr[min(len(kr) - 1, int((t - i * L1) * FPS))]).convert("RGB")
        k = marka.karartma(img, V.get("karartma"), ks["isik"]).convert("RGBA"); k.alpha_composite(bk)
        if t >= 2.0:
            a = min(1.0, (t - 2.0) / 0.35); dy = int(10 * math.sin(max(0, t - 2.0) * 6))
            dv = devam if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), devam, a)
            k.alpha_composite(dv, (0, dy)) if dy >= 0 else k.alpha_composite(dv.crop((0, -dy, W, H)), (0, 0))
        return k
    kp_zemin = None
    def kapanis_kare(t3):
        nonlocal kp_zemin
        if kp_zemin is None:
            z = (son_kare or kz).convert("RGB").filter(ImageFilter.GaussianBlur(22))
            kp_zemin = Image.blend(z, Image.new("RGB", (W, H), LACI), 0.55).convert("RGBA"); kp_zemin.alpha_composite(kp)
        k = kp_zemin.copy()
        lt = t3 - 0.25
        if lt > 0:
            o = 0.6 + 0.48 * K.ease(lt / 0.22) if lt < 0.22 else (1.08 - 0.08 * K.ease((lt - 0.22) / 0.2) if lt < 0.42 else 1.0)
            im = stik.resize((int(stik.width * o), int(stik.height * o)), Image.BICUBIC)
            k.alpha_composite(im, (int(W / 2 - im.width / 2), int(980 - im.height / 2)))
        return k
    ilk = bilet_kare(0.0).convert("RGB")
    gor = klasor / "_c_v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(gor)], stdin=subprocess.PIPE)
    nkare = int(round(toplam * FPS))
    for fi in range(nkare):
        t = fi / FPS
        if t < T1:
            img = bilet_kare(t)
            if n2 and t > T1 - GEC: img = Image.blend(img, arka_kabin(0.0), (t - (T1 - GEC)) / GEC)
        elif t < T2:
            img = arka_kabin(t - T1); son_kare = img
            if t > T2 - GEC: img = Image.blend(img, kapanis_kare(0.0), (t - (T2 - GEC)) / GEC)
        else:
            img = kapanis_kare(t - T2)
            if t > toplam - 0.35: img = Image.blend(img.convert("RGB"), ilk, (t - (toplam - 0.35)) / 0.35)   # döngü
        ff.stdin.write(img.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = KR.muzik(V, kimlik); gecici = klasor / "_c_tmp.mp4"
    ofs = C.muzik_baslangici(parca) if parca else 0
    filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,afade=t=out:st={max(0, toplam - 0.4):.2f}:d=0.4,volume=0.9[a]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-ss", f"{ofs:.2f}", "-stream_loop", "-1", "-i", str(parca),
                        "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses)")
    bj = klasor / "bilet_reel_pro.json"
    try: eski = json.load(open(bj)).get("tarz")
    except Exception: eski = None
    if (klasor / "bilet_reel_pro.mp4").exists() and eski == "karusel": shutil.copy(klasor / "bilet_reel_pro.mp4", klasor / "bilet_reel_uzun.mp4")
    gecici.replace(klasor / "bilet_reel_pro.mp4"); ilk.save(klasor / "kapak.jpg", quality=92)
    # kontrol kolajı
    parcalar = [(Image.open(s["kareler"][len(s["kareler"]) // 2]).convert("RGB"), f"sehir {s['id']}", K._ascii(s["tags"])[:38]) for s in sehir_k]
    parcalar += [((Image.open(y["kareler"][len(y["kareler"]) // 2]).convert("RGB") if y["tur"] == "video" else y["foto"]), f"{y['tur']} {y['id']}", K._ascii(y["ad"])[:38]) for y in yerler]
    kol = Image.new("RGB", (len(parcalar) * 240, 470), (10, 14, 24)); dk = ImageDraw.Draw(kol)
    for i, (im, a, b) in enumerate(parcalar):
        kol.paste(K.kapla(im, 240, 420) if im.size != (W, H) else im.resize((240, 420)), (i * 240, 0))
        dk.text((i * 240 + 6, 426), a, fill=(255, 200, 80)); dk.text((i * 240 + 6, 446), b, fill=(230, 230, 230))
    kol.save(klasor / "_kisa_kesitler.jpg", quality=85)
    json.dump({"muzik": parca.name if parca else None, "sure": round(toplam, 1), "tarz": "kisa", "duzen": "C",
               "sehir_videolari": [s["id"] for s in sehir_k], "yerler": [[y["ad"], y["tur"], y["id"]] for y in yerler],
               "kanca": kanca_metni(V, B), "bolge": K.bolge_bul(V)}, open(bj, "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(is_, ignore_errors=True)
    print(f"C düzeni -> docs/{kimlik}/bilet_reel_pro.mp4 ({toplam:.1f} sn, {len(sehir_k)} şehir kesiti, {n2} yer, müzik {parca.name if parca else '-'})")


if __name__ == "__main__":
    a = sys.argv[1:]
    al = lambda k, v=None: a[a.index(k) + 1] if k in a else v
    liste = lambda k: [x.strip() for x in (al(k, "") or "").split(",") if x.strip()]
    main(a[0], al("--sehir", ""), liste("--video"), liste("--haric"), liste("--ara"), al("--kanca", ""))
