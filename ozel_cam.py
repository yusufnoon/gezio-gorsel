"""Özel Reels, cam marka dili (Yusuf 01.12: "hooklu, birbirine atacak tarzda, amatör durmasın").
ozel.json "duzen": "cam" olunca ozel_reels.py sahneleri buradan alır.
Sahne türleri (ozel.json "sahneler" listesi, sırayla):
  {"tip": "kanca", "video": i, "ust": "KAYDET · 2027 TAKVİMİ", "satirlar": ["Patronuna", "şimdiden söyle:"], "vurgu": "20–21 Mayıs.", "hap": "KURBAN + 2 GÜN İZİN = 9 GÜN"}
      ilk karede yazı hazır (0. sn), vurgu 0,35 sn'de gelir.
  {"tip": "takvim", "video": i, "baslik": "MAYIS 2027", "gunler": [{"no": 15, "gun": "CMT", "tur": "arife|bayram|izin|hafta"}],
   "alt": "2 gün izin = 9 gün tatil.", "alt2": "Uzakdoğu için tam süre."}   günler sırayla yanar.
  {"tip": "kart", "video": i, "sira": "01 / 03", "ad": "Hong Kong", "satir": "İstanbul ⇄ Hong Kong · 15–21 Mayıs",
   "fiyat": "33.568", "fiyat_not": "TL'den · gidiş-dönüş", "haplar": [["1 AKTARMA", "cerceve"], ["VİZESİZ", "yesil"]]}
  {"tip": "kapanis", "video": i, "buyuk": "Kaydet.", "satir": "Tatil arkadaşına at, izinleri birlikte alın.", "not": "Fiyatlar 1 Aralık itibarıyla…"}
Her sahnede isteğe bağlı "sure" (sn) ve "karart" (0–255)."""
from PIL import Image, ImageDraw
import karusel_reels as K
from cam_bilet import f, olc, yaz, cam_kart, BEYAZ, ALTIN, YESIL
from gezi_yazili import Yaz, blok, baslik_f, metin_f, etiket_f, etiket
from reels import W, H

TURUNCU = (254, 140, 1)
SOLUK = (226, 230, 238)

def kes(ciz):
    """Tam ekran saydam katmana çiz → kırp → (img, x, y)."""
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ciz(k); bb = k.getbbox()
    return (k.crop(bb), bb[0], bb[1]) if bb else (None, 0, 0)

def oge(ciz, t0, sure=0.5, kayma=14):
    img, x, y = kes(ciz)
    return Yaz(img, x, y, t0, sure=sure, kayma=kayma) if img else None

def ortala(img, y, t0, sure=0.5, kayma=14):
    return Yaz(img, (W - img.width) // 2, y, t0, sure=sure, kayma=kayma)

def hap_img(metin, tur, boy=30):
    if tur == "yesil": return K.hap(metin, "N", boy, YESIL, px=18, py=7)
    if tur == "altin": return K.hap(metin, "N", boy, ALTIN + (255,), renk=(20, 20, 30), px=18, py=7)
    return K.hap(metin, "N", boy, (255, 255, 255, 28), px=18, py=7, cerceve=(255, 255, 255, 235))

# ---------------- sahneler ----------------
def kanca(s):
    og = []
    if s.get("ust"): og.append(ortala(etiket(s["ust"], ALTIN, 32), 430, -1, 0.3))
    y = s.get("y", 520); zam = s.get("satir_t") or [-1] * 9
    for j, sat in enumerate(s.get("satirlar", [])):
        b = blok(sat, baslik_f(s.get("boy", 96)), hiza="orta", gen=W - 160, satir_ara=1.05)
        t0 = zam[j] if j < len(zam) else -1
        og.append(ortala(b, y, t0, 0.3 if t0 < 0 else 0.9, 0 if t0 < 0 else 10)); y += b.height - 34      # -1: 0. sn'de hazır
    if s.get("vurgu"):
        fn = f("k7", 230)
        og.append(oge(lambda k: yaz(k, (W / 2, y + 10), s["vurgu"], fn, hiza="orta"), 0.35, 0.45, 26))
        y += 290
    if s.get("hap"):
        h = hap_img(s["hap"], "altin", 34)
        og.append(ortala(h, y + 20, 1.1, 0.45, 10))
    return [o for o in og if o]

RENK = {"arife": (255, 255, 255, 40), "bayram": ALTIN + (255,), "izin": TURUNCU + (255,), "hafta": (255, 255, 255, 70)}
ETIKET = {"arife": "ARİFE", "bayram": "BAYRAM", "izin": "İZİN", "hafta": "H.SONU"}

def takvim(s):
    G = s["gunler"]; n = len(G)
    x0, y0, w, h = 70, 560, 940, 470
    og = [oge(lambda k: cam_kart(k, x0, y0, w, h), -1, 0.3)]
    og.append(oge(lambda k: yaz(k, (W / 2, y0 + 44), s.get("baslik", ""), f("k6", 44), ALTIN, ar=6, hiza="orta"), 0.1, 0.4, 6))
    hucre, ara = 92, 8; gx = (W - (n * hucre + (n - 1) * ara)) // 2; gy = y0 + 140
    for i, g in enumerate(G):
        x = gx + i * (hucre + ara); tur = g.get("tur", "hafta")
        def ciz(k, x=x, g=g, tur=tur):
            d = ImageDraw.Draw(k)
            dolu = tur in ("bayram", "izin")
            d.rounded_rectangle((x, gy, x + hucre, gy + 200), 22, fill=RENK[tur] if dolu else (255, 255, 255, 24),
                                outline=(255, 255, 255, 230) if not dolu else None, width=2)
            yr = (20, 20, 30) if tur == "bayram" else BEYAZ
            yaz(k, (x + hucre / 2, gy + 16), g["gun"], f("k6", 27), yr, ar=2, hiza="orta", golge=False)
            yaz(k, (x + hucre / 2, gy + 56), str(g["no"]), f("k7", 74), yr, hiza="orta", golge=not dolu)
            yaz(k, (x + hucre / 2, gy + 152), ETIKET[tur], f("k6", 21 if tur != "bayram" else 19), yr, ar=1, hiza="orta", golge=False)
        og.append(oge(ciz, 0.35 + i * 0.17, 0.35, 18))
    t_son = 0.35 + n * 0.17
    # 9 gün çizgisi
    def kol(k):
        d = ImageDraw.Draw(k); yy = gy + 240
        d.line([(gx + 10, yy), (gx + n * hucre + (n - 1) * ara - 10, yy)], fill=(255, 255, 255, 200), width=3)
        for xx in (gx + 10, gx + n * hucre + (n - 1) * ara - 10): d.ellipse((xx - 7, yy - 7, xx + 7, yy + 7), fill=BEYAZ + (255,))
        yaz(k, (W / 2, yy + 22), f"{n} GÜN", f("k7", 40), BEYAZ, ar=4, hiza="orta")
    og.append(oge(kol, t_son + 0.05, 0.4, 0))
    if s.get("alt"):
        b = blok(s["alt"], baslik_f(80), hiza="orta", gen=W - 140); og.append(ortala(b, y0 + h + 60, t_son + 0.4, 0.5, 12))
        if s.get("alt2"):
            og.append(ortala(blok(s["alt2"], metin_f(44), SOLUK, hiza="orta", gen=W - 180), y0 + h + 60 + b.height - 10, t_son + 0.9, 0.5, 10))
    return [o for o in og if o]

def kart(s):
    x0, y0, w, h = 70, 860, 860, 600
    og = [oge(lambda k: cam_kart(k, x0, y0, w, h, kesikler=(330,)), -1, 0.25, 0)]
    px = x0 + 56
    og.append(oge(lambda k: yaz(k, (px, y0 + 44), s.get("sira", ""), f("k6", 34), ALTIN, ar=5), 0.0, 0.3, 6))
    ad = K.buyuk(s["ad"]) if hasattr(K, "buyuk") else s["ad"].upper()
    fn_ad = f("k7", 128)
    while olc(ImageDraw.Draw(Image.new("L", (1, 1))), ad, fn_ad, 2) > w - 112 and fn_ad.size > 70: fn_ad = f("k7", fn_ad.size - 6)
    og.append(oge(lambda k: yaz(k, (px, y0 + 90), ad, fn_ad, BEYAZ, ar=2), 0.08, 0.4, 16))
    og.append(oge(lambda k: yaz(k, (px, y0 + 250), s.get("satir", ""), f("b6", 36), SOLUK), 0.3, 0.4, 8))
    def fiyat(k):
        g = yaz(k, (px, y0 + 360), s["fiyat"], f("k7", 120), BEYAZ)
        yaz(k, (px + g + 18, y0 + 428), s.get("fiyat_not", "TL'den"), f("b6", 34), ALTIN)
    og.append(oge(fiyat, 0.5, 0.45, 18))
    x = px
    for j, (m, tur) in enumerate(s.get("haplar", [])):
        hp = hap_img(m, tur, 28); og.append(Yaz(hp, x, y0 + 505, 0.85 + 0.12 * j, sure=0.35, kayma=8)); x += hp.width + 14
    return [o for o in og if o]

def yer(s):
    """Tatil "Burası Türkiye" sahnesi: 0. sn'de "<X> değil." (büyük), 0,8 sn'de cam şeritte yerin adı + il.
    {"tip": "yer", "video": i, "sira": "01 / 05", "degil": "Maldivler değil.", "ad": "Salda Gölü", "il": "Burdur"}"""
    og = []
    if s.get("sira"): og.append(oge(lambda k: yaz(k, (W / 2, 640), s["sira"], f("k6", 34), ALTIN, ar=5, hiza="orta"), -1, 0.3, 0))
    b = blok(s["degil"], baslik_f(112), hiza="orta", gen=W - 120, satir_ara=1.02)
    og.append(ortala(b, 710, -1, 0.3, 0))                                   # ilk karede hazır
    y0 = 710 + b.height + 40; x0, w, h = 110, W - 220, 250
    og.append(oge(lambda k: cam_kart(k, x0, y0, w, h), 0.75, 0.3, 0))
    ad = s["ad"].upper() if not hasattr(K, "buyuk") else K.buyuk(s["ad"])
    fn = f("k7", 96)
    while olc(ImageDraw.Draw(Image.new("L", (1, 1))), ad, fn, 2) > w - 80 and fn.size > 56: fn = f("k7", fn.size - 4)
    og.append(oge(lambda k: yaz(k, (W / 2, y0 + 40), ad, fn, BEYAZ, ar=2, hiza="orta"), 0.85, 0.35, 14))
    og.append(oge(lambda k: yaz(k, (W / 2, y0 + 168), s.get("il", ""), f("b6", 40), ALTIN, hiza="orta"), 1.05, 0.35, 8))
    return [o for o in og if o]

def kapanis(s):
    og = []
    tatil = s.get("hesap") == "tatil"
    lg = K.logo("tatil" if tatil else "bilet", 300); og.append(ortala(lg, 470, 0.0, 0.4, 0))
    y = 640
    b = blok(s.get("buyuk", "Kaydet."), baslik_f(112), hiza="orta", gen=W - 140, satir_ara=1.05); og.append(ortala(b, y, 0.15, 0.45, 12)); y += b.height + 30
    b = blok(s.get("satir", ""), metin_f(50), ALTIN, hiza="orta", gen=W - 200); og.append(ortala(b, y, 0.5, 0.45, 10)); y += b.height + 70
    alt = s.get("alt") or s.get("satir2") or ("Türkiye'nin en güzel yerleri ve kampanyalı oteller: takip et." if tatil else "Ucuz bilet çıkınca ilk biz paylaşırız: takip et.")
    b = blok(alt, metin_f(40), BEYAZ, hiza="orta", gen=W - 200); og.append(ortala(b, y, 0.9, 0.45, 8)); y += b.height + 40
    og.append(ortala(blok("@geziotatil   ·   @geziobilet" if tatil else "@geziobilet   ·   @geziotatil", etiket_f(32), SOLUK, aralik=2), y, 1.1, 0.4, 6)); y += 110
    if s.get("not"): og.append(ortala(blok(s["not"], metin_f(28), (200, 206, 218), hiza="orta", gen=W - 240), y, 1.3, 0.4, 4))
    return og


def an(s):
    """Tahmin: yavaş, içine çeken görüntü + tek kısa cümle (alt-orta)."""
    og = []
    if s.get("metin"):
        og.append(ortala(blok(s["metin"], baslik_f(s.get("boy", 74)), hiza="orta", gen=W - 180, satir_ara=1.08), s.get("y", 1080), s.get("t0", 0.6), 0.9, 10))
    return og

def soru(s):
    b = blok(s["soru"], baslik_f(s.get("boy", 112)), hiza="orta", gen=W - 140, satir_ara=1.05)
    og = [ortala(b, 640, 0.4, 0.8, 10)]
    y = 640 + b.height + 10
    if s.get("ipucu"):
        og.append(ortala(hap_img(s["ipucu"], "cerceve", 32), y, 1.6, 0.6, 8)); y += 90
    if s.get("alt"):
        og.append(ortala(blok(s["alt"], metin_f(44), SOLUK, hiza="orta", gen=W - 200), y, 2.3, 0.6, 8))
    return og

def ikitarih(s):
    """"Aynı oda, iki tarih" (Yusuf + ChatGPT 02.12): başlık + cam kartta iki satır (gün · tarih → fiyat).
    {"tip": "ikitarih", "video": i, "baslik": "Aynı bungalov",
     "satirlar": [{"gun": "Cuma", "tarih": "15 Ocak", "fiyat": "10.000 TL"},
                  {"gun": "Pazar", "tarih": "17 Ocak", "fiyat": "8.000 TL", "gizli": true, "acilis": 0.5}],
     "tarih_goster": false, "ozellik": "Isıtmalı özel havuz · 2 kişi · kahvaltı dahil", "ozellik_t": 0.3,
     "kosul": "2 kişi · 1 gece · vergiler dahil", "alt": "Pazar girelim mi? Gönder.", "kaynak": "Etstur · 02.12'de görüldü",
     "temsili": "Temsili görüntü"}
    gizli: fiyat yerinde "?" kutusu; acilis verilirse o anda kutu söner, fiyat belirir (acilis yoksa hep gizli).
    Kart ve başlık ilk karede hazır (sahneler arası geçişte yerinde durur)."""
    og = []
    tg = s.get("tarih_goster", False)
    y = s.get("y", 500)
    if s.get("baslik"):
        b = blok(s["baslik"], baslik_f(s.get("boy", 104)), hiza="orta", gen=W - 140, satir_ara=1.02)
        og.append(ortala(b, y, -1, 0.3, 0)); y += b.height + 30
    S = s["satirlar"]; satir_h = 230 if tg else 200
    x0, w = 80, W - 160; h = 70 + satir_h * len(S); y0 = y
    og.append(Yaz(*kes(lambda k: cam_kart(k, x0, y0, w, h)), -1, sure=0.3, kayma=0))
    px, sx = x0 + 60, x0 + w - 60
    for j, r in enumerate(S):
        ry = y0 + 45 + j * satir_h
        if j:
            og.append(Yaz(*kes(lambda k, ry=ry: ImageDraw.Draw(k).line([(px, ry - 12), (sx, ry - 12)], fill=(255, 255, 255, 90), width=2)), -1, sure=0.3, kayma=0))
        def sol(k, r=r, ry=ry):
            yaz(k, (px, ry + 18), r["gun"].upper(), f("k7", 70), ALTIN if j == 0 else BEYAZ, ar=2)
            if tg and r.get("tarih"): yaz(k, (px, ry + 112), r["tarih"], f("b6", 40), SOLUK)
        og.append(Yaz(*kes(sol), -1, sure=0.3, kayma=0))
        fiyat_y = ry + (12 if not tg else 30)
        if r.get("gizli"):
            def kutu(k, ry=fiyat_y):
                d = ImageDraw.Draw(k); bx1 = sx; bx0 = sx - 330
                d.rounded_rectangle((bx0, ry, bx1, ry + 120), 26, fill=(255, 255, 255, 30), outline=(255, 255, 255, 235), width=3)
                yaz(k, ((bx0 + bx1) / 2, ry + 4), "?", f("k7", 104), BEYAZ, hiza="orta")
            t1 = r.get("acilis")
            img, x, yy = kes(kutu); og.append(Yaz(img, x, yy, -1, sure=0.3, kayma=0, t1=t1))
            if t1 is not None:
                img, x, yy = kes(lambda k, r=r, ry=fiyat_y: yaz(k, (sx, ry), r["fiyat"], f("k7", 116), BEYAZ, hiza="sag"))
                og.append(Yaz(img, x, yy, t1 + 0.2, sure=0.45, kayma=18))
        else:
            img, x, yy = kes(lambda k, r=r, ry=fiyat_y: yaz(k, (sx, ry), r["fiyat"], f("k7", 116), BEYAZ, hiza="sag"))
            og.append(Yaz(img, x, yy, -1, sure=0.3, kayma=0))
    y = y0 + h + 50
    if s.get("ozellik"):
        b = blok(s["ozellik"], metin_f(46), BEYAZ, hiza="orta", gen=W - 160)
        og.append(ortala(b, y, s.get("ozellik_t", 0.3), 0.5, 10)); y += b.height + 10
    if s.get("kosul"):
        b = blok(s["kosul"], etiket_f(44), ALTIN, hiza="orta", gen=W - 160)
        og.append(ortala(b, y, s.get("kosul_t", -1), 0.4, 0)); y += b.height + 40
    if s.get("alt"):
        b = blok(s["alt"], baslik_f(70), hiza="orta", gen=W - 160)
        og.append(ortala(b, y, s.get("alt_t", 0.6), 0.5, 10)); y += b.height + 30
    if s.get("hesap"):
        og.append(ortala(blok("@geziotatil   ·   @geziobilet" if s["hesap"] == "tatil" else "@geziobilet   ·   @geziotatil", etiket_f(32), SOLUK, aralik=2), y, s.get("alt_t", 0.6) + 0.3, 0.4, 6))
    if s.get("kaynak"):
        og.append(ortala(blok(s["kaynak"], metin_f(28), (200, 206, 218), hiza="orta", gen=W - 240), H - 210, -1, 0.3, 0))
    if s.get("temsili"):
        og.append(Yaz(*kes(lambda k: yaz(k, (W - 60, H - 120), s["temsili"], f("b6", 26), (230, 232, 238), hiza="sag")), -1, sure=0.3, kayma=0))
    return [o for o in og if o]

TIP = {"ikitarih": (ikitarih, 3.0, 120), "an": (an, 3.8, 40), "soru": (soru, 5.0, 120), "kanca": (kanca, 3.4, 70), "takvim": (takvim, 4.6, 120), "kart": (kart, 3.3, 30), "kapanis": (kapanis, 4.2, 170), "yer": (yer, 2.7, 45)}

def sahneler(S, gk, Sahne):
    out = []
    for s in S["sahneler"]:
        fn, sure, kar = TIP[s["tip"]]
        v = gk / f"v_{S['videolar'][s.get('video', 0)]}.mp4"
        out.append(Sahne(s.get("sure", sure), v, fn(s), karart=s.get("karart", kar), z=(1.0, 1.07)))
    return out
