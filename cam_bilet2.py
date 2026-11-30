"""Cam bilet, Yusuf'un 01.12 02:11 düzeltmesiyle. Sabit üst kısım: logo biletin DIŞINDA üstte ortada; biletin en üstünde
bayrak + varış şehri; altında NEREDEN/NEREYE havalimanı kodları (IST ✈ DPS); TEK YÖN vurgusu + aktarma çerçeveli;
vize etiketi. Alt kısım (tarih + fiyat) üç farklı yerleşim: 1 tarih büyük, fiyat altında · 2 tarih rota çizgisinde, fiyat tek
başına koçanda · 3 koçanda tarih | fiyat yan yana. Normal fiyat varsa çizilir, gerçek fiyat yanında.
Kullanım: python cam_bilet2.py <kimlik> <arka.jpg> <çıktı_klasörü>"""
import sys, json, pathlib
from PIL import Image, ImageDraw
import karusel_reels as K
from kapak_tasarim import bilgiler, bayrak_daire
from cam_bilet import f, olc, yaz, sigdir, arka, cam_kart, ayrac, ucus_cizgisi, gokyuzu_ucagi, logo_img, W, H, BEYAZ, ALTIN, YESIL

KIRMIZI = (235, 87, 87)
SOLUK = (255, 255, 255, 210)

def cerceveli(k, cx, y, metin, fn, renk=BEYAZ, px=26, py=10, kalin=3, dolgu=None):
    """Etrafı çizili etiket (aktarma, vize)."""
    d = ImageDraw.Draw(k); g = olc(d, metin, fn, 2); l, u, r, a = d.textbbox((0, 0), metin, font=fn)
    w, h = g + 2 * px, (a - u) + 2 * py
    x = cx - w / 2
    kat = Image.new("RGBA", k.size, (0, 0, 0, 0))   # yarı saydam dolgu üstüne çizilsin diye ayrı katman
    ImageDraw.Draw(kat).rounded_rectangle((x, y, x + w, y + h), radius=h / 2, outline=(renk + (255,)) if kalin else None, width=kalin, fill=dolgu)
    k.alpha_composite(kat)
    yaz(k, (x + px, y + py - u), metin, fn, renk, ar=2, golge=False)
    return h

def ust_kisim(V, foto, x=170, y=330, w=740, h=1080, kesikler=(150,), rota_tarih=False):
    B = bilgiler(V); k = arka(foto); gokyuzu_ucagi(k, 900, 250)
    lg = logo_img(270); k.alpha_composite(lg, (W // 2 - lg.width // 2, 150))
    cam_kart(k, x, y, w, h, kesikler=kesikler)
    # bayrak + varış şehri
    bd = bayrak_daire(B["bayrak"], 74); sf = sigdir(K.buyuk(B["varis"]), "k7", 72, w - 220, 2)
    d = ImageDraw.Draw(k); g = olc(d, K.buyuk(B["varis"]), sf, 2); tw = g + ((bd.width + 22) if bd else 0)
    tx = x + (w - tw) / 2
    if bd: k.alpha_composite(bd, (int(tx), y + 36)); tx += bd.width + 22
    yaz(k, (tx, y + 40), K.buyuk(B["varis"]), sf, BEYAZ, ar=2)
    ayrac(k, x + 40, x + w - 40, y + 150)
    # NEREDEN / NEREYE havalimanı kodları
    ry = y + 172
    yaz(k, (x + 46, ry), "NEREDEN", f("b6", 22), SOLUK, ar=3)
    yaz(k, (x + w - 46, ry), "NEREYE", f("b6", 22), SOLUK, ar=3, hiza="sag")
    kf = f("k7", 124)
    yaz(k, (x + 42, ry + 22), B["k1"], kf, BEYAZ); yaz(k, (x + w - 42, ry + 22), B["k2"], kf, BEYAZ, hiza="sag")
    yaz(k, (x + 46, ry + 168), K.buyuk(B["kalkis"]), sigdir(K.buyuk(B["kalkis"]), "b6", 26, 220, 3), SOLUK, ar=3)
    yaz(k, (x + w - 46, ry + 168), K.buyuk(B["varis"]), sigdir(K.buyuk(B["varis"]), "b6", 26, 220, 3), SOLUK, ar=3, hiza="sag")
    if rota_tarih:   # tarih rota çizgisinin üstünde (Yusuf: "tarih bir üst tarafta yazabilir")
        tf = sigdir(B["tarih"], "k7", 50, 250, 1)
        yaz(k, (x + w / 2, ry + 52), B["tarih"], tf, ALTIN, ar=1, hiza="orta")
        ucus_cizgisi(k, x + w / 2 - 110, x + w / 2 + 110, ry + 128, 40)
    else:
        ucus_cizgisi(k, x + w / 2 - 110, x + w / 2 + 110, ry + 92, 42)
    ayrac(k, x + 40, x + w - 40, y + 400)
    # TEK YÖN vurgusu + aktarma (çerçeveli) + vize
    yaz(k, (x + w / 2, y + 418), B["yon"], sigdir(B["yon"], "k7", 136, w - 100), BEYAZ, hiza="orta")
    akt = "DİREKT UÇUŞ" if B["direkt"] else B["akt"]
    hh = cerceveli(k, x + w / 2, y + 578, akt, f("k6", 48), (150, 240, 185) if B["direkt"] else BEYAZ)
    if B["vize"]:
        yesil = B["vize"] in ("VİZESİZ", "KİMLİKLE", "KAPIDA VİZE")
        cerceveli(k, x + w / 2, y + 578 + hh + 22, B["vize"], f("b6", 28), BEYAZ, px=20, py=8, kalin=0,
                  dolgu=(YESIL + (235,)) if yesil else (255, 255, 255, 46))
    return k, B, (x, y, w, h)

def fiyat_blok(k, B, cx, y, boy=150, hiza="orta", sag_x=None):
    """Normal fiyat (çizili) + gerçek fiyat. Döner: kullanılan yükseklik."""
    d = ImageDraw.Draw(k); yy = y
    if B["normal"]:
        s_ = f"~{B['normal']} TL"; fn = f("k6", 46); g = olc(d, s_, fn)
        x0 = (cx - g / 2) if hiza == "orta" else (sag_x - g)
        yaz(k, (x0, yy), s_, fn, (255, 255, 255, 200))
        l, u, r, a = d.textbbox((x0, yy), s_, font=fn); d.line([(l - 4, (u + a) / 2 + 2), (r + 4, (u + a) / 2 + 2)], fill=KIRMIZI + (255,), width=5)
        yy += 58
    pf = f("k7", boy); tlf = f("k7", int(boy * 0.42)); g = olc(d, B["fiyat"], pf); g2 = olc(d, "TL", tlf)
    x0 = (cx - (g + g2 + 14) / 2) if hiza == "orta" else (sag_x - g - g2 - 14)
    yaz(k, (x0, yy - boy * 0.12), B["fiyat"], pf, ALTIN)
    yaz(k, (x0 + g + 14, yy + boy * 0.42), "TL", tlf, ALTIN)
    return yy + boy * 0.95 - y

# 1) tarih büyük, fiyat altında
def tasarim_1(V, foto):
    k, B, (x, y, w, h) = ust_kisim(V, foto, h=1150, kesikler=(150, 760))
    ayrac(k, x + 56, x + w - 56, y + 760, kesik=True)
    yaz(k, (x + w / 2, y + 786), "TARİH", f("b6", 22), SOLUK, ar=4, hiza="orta")
    yaz(k, (x + w / 2, y + 814), B["tarih"], sigdir(B["tarih"], "k7", 82, w - 90, 1), BEYAZ, ar=1, hiza="orta")
    fiyat_blok(k, B, x + w / 2, y + 920, 140)
    return k.convert("RGB")

# 2) tarih rota çizgisinde, fiyat tek başına koçanda
def tasarim_2(V, foto):
    k, B, (x, y, w, h) = ust_kisim(V, foto, kesikler=(150, 790), rota_tarih=True)
    ayrac(k, x + 56, x + w - 56, y + 790, kesik=True)
    fiyat_blok(k, B, x + w / 2, y + 830, 180)
    return k.convert("RGB")

# 3) koçanda tarih | fiyat yan yana
def tasarim_3(V, foto):
    k, B, (x, y, w, h) = ust_kisim(V, foto, kesikler=(150, 790))
    ayrac(k, x + 56, x + w - 56, y + 790, kesik=True)
    d = ImageDraw.Draw(k); d.line([(x + w * 0.42, y + 820), (x + w * 0.42, y + h - 40)], fill=(255, 255, 255, 110), width=2)
    yaz(k, (x + 46, y + 822), "TARİH", f("b6", 22), SOLUK, ar=3)
    TL = [s_.strip() for s_ in B["tarih"].replace(" ", " ").split(",")]
    if len(TL) > 1:   # çok tarih: alt alta günler, altında ay
        ay = TL[-1].split()[-1] if " " in TL[-1] else ""
        gunler = [s_.split()[0] for s_ in TL]
        yaz(k, (x + 46, y + 850), " · ".join(gunler), sigdir(" · ".join(gunler), "k7", 76, w * 0.42 - 70), BEYAZ)
        yaz(k, (x + 46, y + 940), ay, f("k7", 52), BEYAZ, ar=2)
    else:
        p_ = B["tarih"].split()
        yaz(k, (x + 46, y + 846), p_[0], f("k7", 110), BEYAZ)
        yaz(k, (x + 46, y + 966), " ".join(p_[1:]), sigdir(" ".join(p_[1:]), "k7", 52, w * 0.42 - 70, 2), BEYAZ, ar=2)
    yaz(k, (x + w - 46, y + 822), "FİYAT", f("b6", 22), SOLUK, ar=3, hiza="sag")
    fiyat_blok(k, B, 0, y + 858, 128, hiza="sag", sag_x=x + w - 46)
    return k.convert("RGB")

if __name__ == "__main__":
    kimlik, arka_yol, cikti = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); cikti.mkdir(parents=True, exist_ok=True)
    V = json.load(open(pathlib.Path(__file__).parent / "docs" / kimlik / "veri.json", encoding="utf-8"))
    from PIL import Image as _I
    foto = _I.open(arka_yol).convert("RGB")
    for ad, fn in [("1", tasarim_1), ("2", tasarim_2), ("3", tasarim_3)]:
        fn(V, foto).save(cikti / f"{kimlik}_cam2_{ad}.jpg", quality=90)
    print("tamam")
