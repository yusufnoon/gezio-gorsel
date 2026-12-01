"""Cam bilet ilk ekranı (Yusuf 01.12 referansı: şehir görüntüsünün üstünde şeffaf, ince beyaz çerçeveli bilet).
Üç yerleşim: A referansa yakın (rota üstte, TEK YÖN ortada, tarih+fiyat altta) · B fiyat büyük · C şehir büyük + koçan.
Bilgiler: nereden-nereye, ülke + bayrak (+vize), tek yön/gidiş-dönüş, direkt/aktarmalı, tarih, fiyat. Havayolu yok.
Kullanım: python cam_bilet.py <kimlik> <arka.jpg> <çıktı_klasörü>"""
import sys, json, re, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import karusel_reels as K
from kapak_tasarim import bilgiler, bayrak_daire

W, H = 1080, 1920
FONT = pathlib.Path(__file__).parent / "sablon" / "font"
BEYAZ, ALTIN, LACI, TURUNCU, YESIL = (255, 255, 255), (255, 196, 110), (2, 16, 40), (254, 140, 1), (25, 179, 107)

def f(ad, boy):
    return ImageFont.truetype(str(FONT / {"k5": "bc-500.ttf", "k6": "bc-600.ttf", "k7": "bc-700.ttf", "b5": "barlow-500.ttf",
                                           "b6": "barlow-600.ttf", "N": "nunito-900-italic.ttf"}[ad]), boy)

def olc(d, s, fn, ar=0): return (sum(d.textlength(c, font=fn) + ar for c in s) - ar) if ar else d.textlength(s, font=fn)

def yaz(k, xy, s, fn, renk=BEYAZ, ar=0, hiza="sol", golge=True):
    """Gölgeli metin (cam üstünde okunsun)."""
    d0 = ImageDraw.Draw(k); g = olc(d0, s, fn, ar); x, y = xy
    if hiza == "orta": x -= g / 2
    elif hiza == "sag": x -= g
    def ciz(d, r):
        xx = x
        if ar:
            for c in s: d.text((xx, y), c, font=fn, fill=r); xx += d.textlength(c, font=fn) + ar
        else: d.text((x, y), s, font=fn, fill=r)
    if golge:
        sh = Image.new("RGBA", k.size, (0, 0, 0, 0)); ciz(ImageDraw.Draw(sh), (0, 8, 24, 190))   # 01.12: açık videoda okunurluk
        k.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)), (0, 2))
    ciz(ImageDraw.Draw(k), renk + ((255,) if len(renk) == 3 else ()))
    return g

def sigdir(s, ad, boy, gen, ar=0, en_az=24):
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    while boy > en_az and olc(d, s, f(ad, boy), ar) > gen: boy -= 2
    return f(ad, boy)

def arka(foto):
    a = K.kapla(foto, W, H, 1.0); x, y = (a.width - W) // 2, (a.height - H) // 2
    a = a.crop((x, y, x + W, y + H)).convert("RGBA")
    a.alpha_composite(K.dikey_golge([(0, .62), (.16, .18), (.45, 0), (.72, .15), (1, .8)]))
    return a

def cam_kart(k, x, y, w, h, kesikler=(), r=46):
    """Şeffaf cam bilet: içi hafif aydınlık, ince beyaz çerçeve (çentikler dahil), hafif parıltı. kesikler: çentik y'leri (kart içi)."""
    m = Image.new("L", (w + 40, h + 40), 0); d = ImageDraw.Draw(m)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), r, fill=255)
    for ky in kesikler:
        d.ellipse((20 - 16, 20 + ky - 16, 20 + 16, 20 + ky + 16), fill=0); d.ellipse((20 + w - 16, 20 + ky - 16, 20 + w + 16, 20 + ky + 16), fill=0)
    ic = Image.new("RGBA", m.size, (255, 255, 255, 0)); ic.putalpha(m.point(lambda v: v * 22 // 255))       # %9 beyaz cam
    ust = K.dikey_golge([(0, .28), (.35, .05), (1, .12)], gen=m.width, yuk=m.height); ust.putalpha(ImageChops.multiply(ust.getchannel("A"), m))
    cerceve = ImageChops.subtract(m.filter(ImageFilter.MaxFilter(5)), m)
    parilti = Image.new("RGBA", m.size, (255, 255, 255, 0)); parilti.putalpha(cerceve.filter(ImageFilter.GaussianBlur(6)).point(lambda v: min(255, v * 2) * 90 // 255))
    cizgi = Image.new("RGBA", m.size, (255, 255, 255, 0)); cizgi.putalpha(cerceve.point(lambda v: v * 235 // 255))
    for kat in (ic, ust, parilti, cizgi): k.alpha_composite(kat, (x - 20, y - 20))

def ayrac(k, x0, x1, y, kesik=False):
    d = ImageDraw.Draw(k)
    if kesik:
        for x in range(int(x0), int(x1), 22): d.line([(x, y), (min(x1, x + 11), y)], fill=(255, 255, 255, 150), width=2)
    else: d.line([(x0, y), (x1, y)], fill=(255, 255, 255, 120), width=2)

def ucus_cizgisi(k, x0, x1, y, boy=46):
    """o — ✈ — o (referanstaki gibi)"""
    d = ImageDraw.Draw(k); cx = (x0 + x1) / 2
    for xx in (x0, x1): d.ellipse((xx - 7, y - 7, xx + 7, y + 7), outline=BEYAZ + (255,), width=3)
    d.line([(x0 + 9, y), (cx - boy * 0.7, y)], fill=BEYAZ + (255,), width=3); d.line([(cx + boy * 0.7, y), (x1 - 9, y)], fill=BEYAZ + (255,), width=3)
    u = ucak_beyaz(boy); k.alpha_composite(u, (int(cx - u.width / 2), int(y - u.height / 2)))

def ucak_beyaz(boy):
    from kapak_tasarim import ucak
    return ucak(boy, BEYAZ + (255,))

def gokyuzu_ucagi(k, x, y):
    """Gökyüzünde küçük uçak ve iz (referanstaki ayrıntı)."""
    iz = Image.new("RGBA", (260, 40), (0, 0, 0, 0)); d = ImageDraw.Draw(iz)
    for i in range(200): d.point((i, 22 - i * 0.04), fill=(255, 255, 255, int(110 * i / 200)))
    iz = iz.filter(ImageFilter.GaussianBlur(1.2)); k.alpha_composite(iz, (x - 230, y - 10))
    u = ucak_beyaz(26); k.alpha_composite(u.rotate(4, expand=True), (x - 6, y))

def logo_img(gen=250):
    return K.logo("bilet", gen)

def vize_hap(B, boy=30):
    if not B["vize"] or B["vize"] in ("SCHENGEN", "VİZE GEREKLİ"): return None
    return K.hap(B["vize"], "N", boy, YESIL, px=18, py=7)

def fiyat_metni(B): return f"{B['fiyat']} TL"

# ---------------- A: referansa en yakın ----------------
def tasarim_a(V, foto):
    B = bilgiler(V); k = arka(foto); gokyuzu_ucagi(k, 300, 150)
    x, y, w, h = 180, 330, 720, 1000
    cam_kart(k, x, y, w, h, kesikler=(230,))
    lg = logo_img(230); k.alpha_composite(lg, (x + 40 - 20, y + 44 - 20))
    bd = bayrak_daire(B["bayrak"], 74)
    if bd: k.alpha_composite(bd, (x + w - 44 - bd.width, y + 40))
    ayrac(k, x + 40, x + w - 40, y + 160)
    yaz(k, (x + 44, y + 182), "NEREDEN", f("b6", 22), (255, 255, 255, 215), ar=3)
    yaz(k, (x + w - 44, y + 182), "NEREYE", f("b6", 22), (255, 255, 255, 215), ar=3, hiza="sag")
    ucus_cizgisi(k, x + w / 2 - 110, x + w / 2 + 110, y + 196, 40)
    yaz(k, (x + 44, y + 214), K.buyuk(B["kalkis"]), sigdir(K.buyuk(B["kalkis"]), "k7", 58, 300), BEYAZ)
    yaz(k, (x + w - 44, y + 214), K.buyuk(B["varis"]), sigdir(K.buyuk(B["varis"]), "k7", 58, 300), BEYAZ, hiza="sag")
    ayrac(k, x + 40, x + w - 40, y + 300)
    yaz(k, (x + w / 2, y + 336), B["yon"], sigdir(B["yon"], "k7", 132, w - 100), BEYAZ, hiza="orta")
    alt = "DİREKT UÇUŞ" if B["direkt"] else B["akt"]
    yaz(k, (x + w / 2, y + 488), alt, f("k6", 54), BEYAZ, ar=2, hiza="orta")
    # alt: ülke + tarih + fiyat
    ul = B["ulke"]; vh = vize_hap(B)
    g = olc(ImageDraw.Draw(k), ul, f("b6", 28), 5)
    tx = x + w / 2 - (g + (vh.width + 14 if vh else 0)) / 2
    yaz(k, (tx, y + 590), ul, f("b6", 28), BEYAZ, ar=5)
    if vh: k.alpha_composite(vh, (int(tx + g + 14), y + 586))
    ayrac(k, x + 40, x + w - 40, y + h - 220)
    yaz(k, (x + 44, y + h - 196), "TARİH", f("b6", 22), (255, 255, 255, 215), ar=3)
    yaz(k, (x + 44, y + h - 166), B["tarih"], sigdir(B["tarih"], "k7", 60, 300), BEYAZ)
    yaz(k, (x + w - 44, y + h - 196), "FİYAT", f("b6", 22), (255, 255, 255, 215), ar=3, hiza="sag")
    yaz(k, (x + w - 44, y + h - 176), fiyat_metni(B), sigdir(fiyat_metni(B), "k7", 96, 360), ALTIN, hiza="sag")
    yaz(k, (x + w - 44, y + h - 70), "'den başlayan", f("b5", 24), (255, 255, 255, 200), hiza="sag")
    return k.convert("RGB")

# ---------------- B: fiyat büyük ----------------
def tasarim_b(V, foto):
    B = bilgiler(V); k = arka(foto); gokyuzu_ucagi(k, 860, 210)
    x, y, w, h = 170, 300, 740, 1040
    cam_kart(k, x, y, w, h, kesikler=(300, h - 200))
    bd = bayrak_daire(B["bayrak"], 64)
    tx = x + 44
    if bd: k.alpha_composite(bd, (tx, y + 40)); tx += bd.width + 18
    g = yaz(k, (tx, y + 58), B["ulke"], sigdir(B["ulke"], "k7", 44, 330, 3), BEYAZ, ar=3)
    vh = vize_hap(B, 28)
    if vh: k.alpha_composite(vh, (x + w - 44 - vh.width, y + 56))
    ayrac(k, x + 40, x + w - 40, y + 150)
    kf = f("k7", 118)
    yaz(k, (x + 44, y + 172), B["k1"], kf, BEYAZ); yaz(k, (x + w - 44, y + 172), B["k2"], kf, BEYAZ, hiza="sag")
    ucus_cizgisi(k, x + w / 2 - 105, x + w / 2 + 105, y + 240, 50)
    yaz(k, (x + 46, y + 318), K.buyuk(B["kalkis"]), f("b6", 26), (255, 255, 255, 220), ar=3)
    yaz(k, (x + w - 46, y + 318), K.buyuk(B["varis"]), f("b6", 26), (255, 255, 255, 220), ar=3, hiza="sag")
    ayrac(k, x + 40, x + w - 40, y + 380)
    pf = sigdir(B["fiyat"], "k7", 250, w - 210)
    d = ImageDraw.Draw(k); g = olc(d, B["fiyat"], pf); g2 = olc(d, "TL", f("k7", 80))
    px = x + (w - g - g2 - 24) / 2
    yaz(k, (px, y + 400), B["fiyat"], pf, BEYAZ); yaz(k, (px + g + 24, y + 520), "TL", f("k7", 80), ALTIN)
    yaz(k, (x + w / 2, y + 680), f"{B['yon']}  ·  {'DİREKT' if B['direkt'] else B['akt']}", f("k6", 56), BEYAZ, ar=2, hiza="orta")
    ayrac(k, x + 60, x + w - 60, y + h - 200, kesik=True)
    yaz(k, (x + w / 2, y + h - 172), "TARİH", f("b6", 22), (255, 255, 255, 215), ar=4, hiza="orta")
    yaz(k, (x + w / 2, y + h - 140), B["tarih"], sigdir(B["tarih"], "k7", 76, w - 100), BEYAZ, hiza="orta")
    lg = logo_img(270); k.alpha_composite(lg, (W // 2 - lg.width // 2, y + h + 40))
    return k.convert("RGB")

# ---------------- C: şehir büyük + koçan ----------------
def tasarim_c(V, foto):
    B = bilgiler(V); k = arka(foto)
    lg = logo_img(260); k.alpha_composite(lg, (W // 2 - lg.width // 2, 150))
    x, y, w, h = 180, 360, 720, 1030
    kes = h - 250
    cam_kart(k, x, y, w, h, kesikler=(kes,))
    yaz(k, (x + 44, y + 44), B["yon"], f("k7", 46), BEYAZ, ar=2)
    akt = "DİREKT" if B["direkt"] else B["akt"]
    yaz(k, (x + w - 44, y + 44), akt, f("k7", 46), (140, 235, 180) if B["direkt"] else BEYAZ, ar=2, hiza="sag")
    ayrac(k, x + 40, x + w - 40, y + 124)
    bd = bayrak_daire(B["bayrak"], 96)
    if bd: k.alpha_composite(bd, (x + w // 2 - bd.width // 2, y + 160))
    sf = sigdir(K.buyuk(B["varis"]), "k7", 210, w - 90)
    yaz(k, (x + w / 2, y + 266), K.buyuk(B["varis"]), sf, BEYAZ, hiza="orta")
    alt = B["ulke"] + (f"  ·  {B['vize']}" if B["vize"] and B["vize"] not in ("VİZE GEREKLİ",) else "")
    yaz(k, (x + w / 2, y + 266 + sf.size + 10), alt, sigdir(alt, "b6", 30, w - 90, 5), BEYAZ, ar=5, hiza="orta")
    yy = y + 266 + sf.size + 90
    ucus_cizgisi(k, x + w / 2 - 100, x + w / 2 + 100, yy - 6, 40)
    yaz(k, (x + 60, yy + 18), K.buyuk(B["kalkis"]), sigdir(K.buyuk(B["kalkis"]), "k6", 38, 280, 2), BEYAZ, ar=2)
    yaz(k, (x + w - 60, yy + 18), K.buyuk(B["varis"]), sigdir(K.buyuk(B["varis"]), "k6", 38, 280, 2), BEYAZ, ar=2, hiza="sag")
    ayrac(k, x + 56, x + w - 56, y + kes, kesik=True)
    yaz(k, (x + 50, y + kes + 40), "TARİH", f("b6", 22), (255, 255, 255, 215), ar=3)
    yaz(k, (x + 50, y + kes + 70), B["tarih"], sigdir(B["tarih"], "k7", 58, 300), BEYAZ)
    yaz(k, (x + w - 50, y + kes + 40), "FİYAT", f("b6", 22), (255, 255, 255, 215), ar=3, hiza="sag")
    yaz(k, (x + w - 50, y + kes + 56), fiyat_metni(B), sigdir(fiyat_metni(B), "k7", 104, 380), ALTIN, hiza="sag")
    return k.convert("RGB")

if __name__ == "__main__":
    kimlik, arka_yol, cikti = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); cikti.mkdir(parents=True, exist_ok=True)
    V = json.load(open(pathlib.Path(__file__).parent / "docs" / kimlik / "veri.json", encoding="utf-8"))
    foto = Image.open(arka_yol).convert("RGB")
    for ad, fn in [("A", tasarim_a), ("B", tasarim_b), ("C", tasarim_c)]:
        fn(V, foto).save(cikti / f"{kimlik}_cam_{ad}.jpg", quality=90)
    print("tamam")
