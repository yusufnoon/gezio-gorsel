"""İki yolcu, iki biniş kartı (Yusuf 09.12: "Aynı rotada iki yolcu: biri bizimle bulup almış, biri klasik girip almış").
ozel.json "duzen": "cam" içinde sahne tipi "binis" (ozel_cam.TIP'e kayıtlı):
  {"tip": "binis", "video": i, "sure": 12.8,
   "kanca": ["İkisi de New York'a uçtu.", "Biri 6.900 TL fazla ödedi."], "kanca_bitis": 9.4,
   "kanca2": ["Uçakta aynı yemeği yediler.", "Hesap farklı geldi."], "kanca2_t": 9.6,
   "ortak": {"kod1": "IST", "sehir1": "İstanbul", "kod2": "JFK", "sehir2": "New York", "havayolu": "AIR SERBIA",
             "aktarma": "BELGRAD", "sinif": "EKONOMİ"},
   "kartlar": [{"etiket": "KLASİK YOLCU", "tur": "klasik", "tarih": "21 MAYIS", "fiyat": "19.850", "not": "Tarihini seçti, ilk çıkan bileti aldı.",
                "not_t": 2.4, "acilis": 3.0},
               {"etiket": "GEZIO TAKİPÇİSİ", "tur": "gezio", "tarih": "25 MAYIS", "fiyat": "12.950", "not": "Ayın en ucuz gününü buldu.",
                "not_t": 5.6, "acilis": 6.2, "damga": "6.900 TL CEBİNDE", "damga_t": 8.4}],
   "kaynak": "Skyscanner · 09.12'de kontrol edildi"}
Yerleşim reklam güvenli alanında (y 270–1248): kanca üstte, kartlar 480–830 ve 860–1210. Fiyatlar "?" kutusuyla kapalı başlar."""
from PIL import Image, ImageDraw, ImageFilter
import gezio_kimlik as G
from gezi_yazili import Yaz
from reels import W, H

ALTIN = G.ALTIN if hasattr(G, "ALTIN") else (254, 140, 1)
TURUNCU = (254, 140, 1)
KIRMIZI = (255, 112, 102)
BEYAZ = (255, 255, 255)

def _kes(ciz):
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ciz(k); bb = k.getbbox()
    return (k.crop(bb), bb[0], bb[1]) if bb else (None, 0, 0)

def _oge(ciz, t0, sure=0.45, kayma=14, t1=None):
    img, x, y = _kes(ciz)
    return Yaz(img, x, y, t0, sure=sure, kayma=kayma, t1=t1) if img else None

def _kanca(satirlar, t0, t1=None, y=300, boy=76):
    def ciz(k):
        d = ImageDraw.Draw(k); f = G.BR(boy)
        while max(d.textlength(s, font=f) for s in satirlar) > 900: f = G.BR(f.size - 2)
        G.golgeli(k, (W / 2, y), satirlar[0], f, anchor="mm", g=210, bl=12)
        if len(satirlar) > 1: G.golgeli(k, (W / 2, y + f.size * 1.18), satirlar[1], f, TURUNCU, anchor="mm", g=210, bl=12)
    return _oge(ciz, t0, 0.3 if t0 < 0 else 0.5, 0 if t0 < 0 else 12, t1)

def _ucak(d, cx, cy, boy, renk):
    """Yatay uçak simgesi (sağa bakan)."""
    s = boy / 40
    pts = [(-18, -2), (10, -2), (18, 0), (10, 2), (-18, 2)]
    d.polygon([(cx + x * s, cy + y * s) for x, y in pts], fill=renk)
    d.polygon([(cx + x * s, cy + y * s) for x, y in [(-2, -2), (6, -2), (-6, -16), (-10, -16)]], fill=renk)
    d.polygon([(cx + x * s, cy + y * s) for x, y in [(-2, 2), (6, 2), (-6, 16), (-10, 16)]], fill=renk)
    d.polygon([(cx + x * s, cy + y * s) for x, y in [(-16, -2), (-12, -2), (-17, -9), (-20, -9)]], fill=renk)
    d.polygon([(cx + x * s, cy + y * s) for x, y in [(-16, 2), (-12, 2), (-17, 9), (-20, 9)]], fill=renk)

def _kesik(d, p0, p1, renk, uz=12, bos=10, w=2):
    (x0, y0), (x1, y1) = p0, p1
    L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5; n = 0.0
    while n < L:
        a, b = n / L, min(n + uz, L) / L
        d.line((x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b), fill=renk, width=w); n += uz + bos

def binis(s):
    og = []; O = s["ortak"]
    og.append(_kanca(s["kanca"], -1, s.get("kanca_bitis")))
    if s.get("kanca2"): og.append(_kanca(s["kanca2"], s.get("kanca2_t", 9.6)))
    X0, X1, KOC = 90, 990, 250          # kart kenarları, koçan genişliği
    for j, K in enumerate(s["kartlar"]):
        y0 = s.get("y", 470) + j * 385; y1 = y0 + 362; xs = X1 - KOC
        renk = TURUNCU if K.get("tur") == "gezio" else KIRMIZI
        def zemin(k, y0=y0, y1=y1, xs=xs, K=K):
            G.cam_zemin(k, (X0, y0, X1, y1), r=40)
            d = ImageDraw.Draw(k)
            if K.get("tur") == "gezio":      # Gezio kartı: ince turuncu çerçeve
                d.rounded_rectangle((X0, y0, X1, y1), 40, outline=TURUNCU + (230,), width=4)
            # etiket hapı + havayolu
            et = K["etiket"]; fe = G.IB(26); w = d.textlength(et, font=fe) + 40
            if K.get("tur") == "gezio": d.rounded_rectangle((X0 + 36, y0 + 26, X0 + 36 + w, y0 + 72), 23, fill=TURUNCU + (255,))
            else: d.rounded_rectangle((X0 + 36, y0 + 26, X0 + 36 + w, y0 + 72), 23, outline=(255, 255, 255, 220), width=3)
            d.text((X0 + 36 + w / 2, y0 + 50), et, font=fe, fill=(20, 22, 32) if K.get("tur") == "gezio" else BEYAZ, anchor="mm")
            d.text((xs - 30, y0 + 50), O["havayolu"], font=G.IS(26), fill=(255, 255, 255, 200), anchor="rm")
            # kodlar
            fk = G.BC7(84)
            G.golgeli(k, (X0 + 36, y0 + 120), O["kod1"], fk, anchor="lm", g=170)
            G.golgeli(k, (xs - 30, y0 + 120), O["kod2"], fk, anchor="rm", g=170)
            k1 = X0 + 36 + d.textlength(O["kod1"], font=fk); k2 = xs - 30 - d.textlength(O["kod2"], font=fk)
            _kesik(d, (k1 + 24, y0 + 122), (k2 - 24, y0 + 122), (255, 255, 255, 120), 8, 8, 2)
            _ucak(d, (k1 + k2) / 2, y0 + 122, 46, BEYAZ + (255,))
            d.text((X0 + 38, y0 + 170), O["sehir1"], font=G.IM(24), fill=(255, 255, 255, 190), anchor="lm")
            d.text((xs - 30, y0 + 170), O["sehir2"], font=G.IM(24), fill=(255, 255, 255, 190), anchor="rm")
            # ayrıntılar
            _kesik(d, (X0 + 36, y0 + 262), (xs - 30, y0 + 262), (255, 255, 255, 90))
            cols = [("TARİH", K["tarih"])] + [tuple(c) for c in O.get("kolonlar", [["AKTARMA", O.get("aktarma", "")], ["SINIF", O.get("sinif", "")]])]
            gen = xs - 30 - (X0 + 36); kx = O.get("kolon_x", [0, 0.36, 0.80])
            for c, (et2, v) in enumerate(cols):
                cx = X0 + 36 + gen * kx[c]
                d.text((cx, y0 + 290), et2, font=G.IM(21), fill=(255, 255, 255, 160), anchor="lm")
                d.text((cx, y0 + 327), v, font=G.IB(29), fill=(renk if c == 0 else BEYAZ) + (255,), anchor="lm")
            # koçan ayracı + çentikler
            _kesik(d, (xs, y0 + 22), (xs, y1 - 22), (255, 255, 255, 150), 10, 9, 3)
            d.text((xs + KOC / 2, y0 + 62), "ÖDEDİĞİ", font=G.IB(24), fill=(255, 255, 255, 190), anchor="mm")
        og.append(_oge(zemin, -1, 0.3, 0))
        cx = xs + KOC / 2
        # kapalı fiyat kutusu
        def kutu(k, y0=y0, cx=cx):
            d = ImageDraw.Draw(k)
            d.rounded_rectangle((cx - 90, y0 + 112, cx + 90, y0 + 256), 26, fill=(255, 255, 255, 26), outline=(255, 255, 255, 230), width=3)
            d.text((cx, y0 + 182), "?", font=G.BC7(104), fill=BEYAZ + (255,), anchor="mm")
        og.append(_oge(kutu, -1, 0.3, 0, t1=K.get("acilis")))
        if K.get("acilis") is not None:
            def fiyat(k, y0=y0, cx=cx, K=K, renk=renk):
                d = ImageDraw.Draw(k); f = G.BC7(84)
                while d.textlength(K["fiyat"], font=f) > KOC - 34: f = G.BC7(f.size - 2)
                G.golgeli(k, (cx, y0 + 172), K["fiyat"], f, renk, anchor="mm", g=200, bl=10)
                d.text((cx, y0 + 248), "TL", font=G.BC7(46), fill=renk + (255,), anchor="mm")
            og.append(_oge(fiyat, K["acilis"] + 0.15, 0.45, 18))
        if K.get("not"):
            def notu(k, y0=y0, K=K, renk=renk):
                f = G.IS(30); d = ImageDraw.Draw(k); t = K["not"]
                tw = d.textlength(t, font=f); x = X0 + 36
                d.rounded_rectangle((x - 6, y0 + 218 - 26, x + tw + 22, y0 + 218 + 24), 24, fill=(8, 12, 26, 215))
                d.text((x + 8, y0 + 219), t, font=f, fill=BEYAZ + (255,), anchor="lm")
            og.append(_oge(notu, K.get("not_t", 2.4), 0.4, 8, t1=(K["damga_t"] - 0.25) if K.get("damga") else None))
        if K.get("damga"):
            def damga(k, y0=y0, K=K):
                f = G.BC7(56); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw = d0.textlength(K["damga"], font=f)
                im = Image.new("RGBA", (int(tw + 90), 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
                d.rounded_rectangle((8, 8, im.width - 8, 132), 22, fill=(20, 12, 4, 170), outline=TURUNCU + (255,), width=7)
                d.text((im.width / 2, 72), K["damga"], font=f, fill=TURUNCU + (255,), anchor="mm")
                im = im.rotate(7, resample=Image.BICUBIC, expand=True)
                k.alpha_composite(im, (int(X0 + 30), int(y0 + 214 - im.height / 2)))
            og.append(_oge(damga, K.get("damga_t", 8.4), 0.3, -30))
    if s.get("kaynak"):
        og.append(_oge(lambda k: ImageDraw.Draw(k).text((W / 2, 1256), s["kaynak"], font=G.IM(24), fill=(225, 230, 240, 200), anchor="mm"), -1, 0.3, 0))
    return [o for o in og if o]
