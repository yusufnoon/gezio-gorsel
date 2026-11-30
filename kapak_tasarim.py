"""Reels ilk ekranı için tasarım denemeleri (Yusuf 01.12: "kalıptan çıkalım, daha tasarımsal, bilet bizim gücümüz").
Üç yön: 1) biniş kartı  2) poster (editoryal tipografi)  3) bagaj etiketi. Hepsi aynı bilgiyi taşır:
varış + ülke/bayrak, fiyat, tarih, tek yön/gidiş-dönüş, aktarma, havayolu (küçük).
Kullanım: python kapak_tasarim.py <kimlik> <arka.jpg> <çıktı_klasörü>"""
import sys, json, re, math, random, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import karusel_reels as K

W, H = 1080, 1920
FONT = pathlib.Path(__file__).parent / "sablon" / "font"
LACI, TURUNCU, ALTIN, KREM, BEYAZ = (2, 16, 40), (254, 140, 1), (255, 181, 77), (247, 242, 232), (255, 255, 255)
KIRMIZI = (214, 64, 52)

def f(ad, boy):
    return ImageFont.truetype(str(FONT / {"anton": "anton.ttf", "mono": "spacemono-700.ttf", "monor": "spacemono-400.ttf",
                                           "arch": "archivoblack.ttf", "serif": "dmserif.ttf", "B": "baloo-2-800.ttf",
                                           "M": "nunito-800.ttf", "N": "nunito-900-italic.ttf", "I": "InterDisplay-Bold.otf"}[ad]), boy)

def bilgiler(V):
    m = re.search(r"([A-Z]{3})-([A-Z]{3})-\d{4}", str(V.get("kimlik", ""))) or re.search(r"([A-Z]{3})-([A-Z]{3})", str(V.get("kimlik", "")))
    p = [m.group(1), m.group(2)] if m else [V.get("kalkis_kod", ""), V.get("varis_kod", "")]
    gd = "dönüş" in str(V.get("yon", "")).lower()
    akt = str(V.get("aktarma", "")).split("·")[0].strip().lower()
    direkt = "aktarmasız" in akt or "direkt" in akt or "direkt" in str(V.get("ucus", "")).lower()
    vz = str(V.get("vize", "")).lower()
    vize = "KİMLİKLE" if "kimlik" in vz else "VİZESİZ" if re.search(r"vizesiz|gerekmez|vize yok", vz) else \
        "KAPIDA VİZE" if re.search(r"kapıda|varışta", vz) else "E-VİZE" if re.search(r"e-vize|elektronik", vz) else \
        "SCHENGEN" if "schengen" in vz else "VİZE GEREKLİ" if vz else ""
    return dict(k1=p[0] if len(p) > 1 else "", k2=p[1] if len(p) > 1 else "", kalkis=V.get("kalkis", ""), varis=V.get("varis", ""),
                ulke=K.buyuk(V.get("ulke", "")), bayrak=V.get("bayrak"), fiyat=V.get("fiyat", ""), normal=V.get("normal", ""),
                yon="GİDİŞ-DÖNÜŞ" if gd else "TEK YÖN", akt="DİREKT" if direkt else K.buyuk(akt or ""), direkt=direkt,
                havayolu=str(V.get("havayolu", "")).upper(), tarih=K.buyuk(K.tarih_satiri(V)), vize=vize)

def yaz(d, xy, s, font, renk, aralik=0, hiza="sol"):
    if aralik:
        gen = sum(d.textlength(c, font=font) + aralik for c in s) - aralik
    else: gen = d.textlength(s, font=font)
    x, y = xy
    if hiza == "orta": x -= gen / 2
    elif hiza == "sag": x -= gen
    if aralik:
        for c in s: d.text((x, y), c, font=font, fill=renk); x += d.textlength(c, font=font) + aralik
    else: d.text((x, y), s, font=font, fill=renk)
    return gen

def sigdir(d, s, ad, boy, gen, en_az=20, aralik=0):
    while boy > en_az:
        fn = f(ad, boy)
        g = sum(d.textlength(c, font=fn) + aralik for c in s) - aralik if aralik else d.textlength(s, font=fn)
        if g <= gen: return fn
        boy -= 2
    return f(ad, en_az)

def ucak(boy, renk):
    """Yandan bakan basit uçak silueti (sağa uçar)."""
    s = boy / 100; im = Image.new("RGBA", (int(110 * s), int(110 * s)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda pts: [(x * s, y * s) for x, y in pts]
    d.polygon(P([(8, 50), (92, 44), (104, 50), (92, 56), (8, 54)]), fill=renk)          # gövde
    d.polygon(P([(44, 48), (70, 48), (40, 12), (32, 12)]), fill=renk)                    # üst kanat
    d.polygon(P([(44, 54), (70, 54), (40, 90), (32, 90)]), fill=renk)                    # alt kanat
    d.polygon(P([(10, 48), (22, 48), (12, 30), (6, 30)]), fill=renk)                     # kuyruk
    d.polygon(P([(10, 54), (22, 54), (12, 70), (6, 70)]), fill=renk)
    return im

def golge(img, r=30, b=34, a=160, dy=26):
    pad = b * 2; g = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    m = img.getchannel("A"); sh = Image.new("RGBA", img.size, (0, 6, 20, a)); sh.putalpha(m.point(lambda v: v * a // 255))
    g.alpha_composite(sh, (pad, pad + dy)); g = g.filter(ImageFilter.GaussianBlur(b)); g.alpha_composite(img, (pad, pad)); return g, pad

def arka_hazirla(foto, karart=0.35, bulanik=0):
    a = K.kapla(foto, W, H, 1.0); x, y = (a.width - W) // 2, (a.height - H) // 2; a = a.crop((x, y, x + W, y + H))
    if bulanik: a = a.filter(ImageFilter.GaussianBlur(bulanik))
    return Image.blend(a, Image.new("RGB", (W, H), LACI), karart).convert("RGBA")

def ust_logo(k, t="bilet"):
    lg = K.logo(t, 300); k.alpha_composite(lg, (64 - 20, 120 - 20))

def bayrak_daire(kod, cap):
    b = K.bayrak(kod, cap * 2, cap * 2) if kod else None
    if not b: return None
    b = b.convert("RGBA").resize((cap, cap), Image.LANCZOS)
    m = Image.new("L", (cap, cap), 0); ImageDraw.Draw(m).ellipse((0, 0, cap - 1, cap - 1), fill=255); b.putalpha(m)
    o = Image.new("RGBA", (cap + 12, cap + 12), (0, 0, 0, 0)); ImageDraw.Draw(o).ellipse((0, 0, cap + 11, cap + 11), fill=BEYAZ + (255,))
    o.alpha_composite(b, (6, 6)); return o

def barkod(gen, yuk, renk=LACI, tohum=3):
    im = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0)); d = ImageDraw.Draw(im); r = random.Random(tohum); x = 0
    while x < gen:
        w = r.choice([2, 2, 3, 4, 6]); d.rectangle((x, 0, x + w - 1, yuk), fill=renk); x += w + r.choice([2, 3, 4, 5])
    return im

def damga(metin, alt, renk=KIRMIZI, aci=-14):
    """Pasaport damgası: çift çerçeve, mürekkep dokusu, eğik."""
    w, h = 400, 210
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((6, 6, w - 7, h - 7), 26, outline=renk + (255,), width=7)
    d.rounded_rectangle((20, 20, w - 21, h - 21), 18, outline=renk + (255,), width=3)
    fn = sigdir(d, metin, "anton", 92, w - 70); yaz(d, (w / 2, 34), metin, fn, renk + (255,), hiza="orta")
    yaz(d, (w / 2, 146), alt, f("mono", 26), renk + (255,), aralik=4, hiza="orta")
    gr = Image.effect_noise((w, h), 70).point(lambda v: 255 if v > 95 else 140)
    im.putalpha(ImageChops.multiply(im.getchannel("A"), gr))
    return im.rotate(aci, resample=Image.BICUBIC, expand=True)

# ---------------- 1) BİNİŞ KARTI ----------------
def binis_karti(V, foto):
    B = bilgiler(V)
    k = arka_hazirla(foto, 0.30)
    alt = K.dikey_golge([(0, .45), (.12, 0), (.55, .25), (1, .85)]); k.alpha_composite(alt)
    ust_logo(k)
    cw, ch = 920, 1290
    kart = Image.new("RGBA", (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(kart)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=KREM + (255,))
    # üst şerit
    d.rounded_rectangle((0, 0, cw - 1, 150), 44, fill=LACI + (255,)); d.rectangle((0, 100, cw - 1, 150), fill=LACI + (255,))
    yaz(d, (54, 42), "BİNİŞ KARTI", f("mono", 30), BEYAZ, aralik=6)
    yaz(d, (54, 86), "GEZIO · FIRSAT BİLETİ", f("monor", 22), (170, 182, 205), aralik=3)
    fn = sigdir(d, B["havayolu"], "mono", 30, 330, aralik=2); yaz(d, (cw - 200, 58), B["havayolu"], fn, ALTIN, aralik=2, hiza="sag")
    # kodlar
    y = 200
    yaz(d, (54, y + 4), "NEREDEN", f("monor", 22), (120, 120, 130), aralik=4)
    yaz(d, (cw - 54, y + 4), "NEREYE", f("monor", 22), (120, 120, 130), aralik=4, hiza="sag")
    kf = f("anton", 210)
    yaz(d, (48, y + 22), B["k1"], kf, LACI)
    yaz(d, (cw - 48, y + 22), B["k2"], kf, LACI, hiza="sag")
    # uçuş yayı + uçak
    cx, cy = cw // 2, y + 170
    for i in range(9):
        x0 = cx - 120 + i * 30; d.line([(x0, cy + 40), (x0 + 16, cy + 40)], fill=(190, 182, 168, 255), width=5)
    u = ucak(120, TURUNCU + (255,)); kart.alpha_composite(u, (cx - u.width // 2, cy - u.height // 2 - 20))
    fc = f("mono", 34)
    yaz(d, (54, y + 300), K.buyuk(B["kalkis"]), sigdir(d, K.buyuk(B["kalkis"]), "mono", 34, 380), (70, 70, 80))
    yaz(d, (cw - 54, y + 300), K.buyuk(B["varis"]), sigdir(d, K.buyuk(B["varis"]), "mono", 34, 380), (70, 70, 80), hiza="sag")
    # alanlar
    y = 580; d.line([(54, y), (cw - 54, y)], fill=(210, 204, 192, 255), width=2)
    alanlar = [("TARİH", B["tarih"], LACI), ("UÇUŞ", B["yon"], LACI), ("AKTARMA", B["akt"], (25, 150, 90) if B["direkt"] else LACI), ("ÜLKE", B["ulke"], LACI)]
    for i, (e, v, r) in enumerate(alanlar):
        x = 54 + (i % 2) * 420; yy = y + 30 + (i // 2) * 130
        yaz(d, (x, yy), e, f("monor", 22), (120, 120, 130), aralik=4)
        yaz(d, (x, yy + 34), v, sigdir(d, v, "mono", 44, 390), r)
    # delikli kesik çizgi + yan çentikler
    py = 905
    for x in range(70, cw - 70, 26): d.line([(x, py), (x + 13, py)], fill=(190, 182, 168, 255), width=4)
    cent = Image.new("L", (cw, ch), 255); ImageDraw.Draw(cent).ellipse((-34, py - 34, 34, py + 34), fill=0); ImageDraw.Draw(cent).ellipse((cw - 34, py - 34, cw + 34, py + 34), fill=0)
    kart.putalpha(ImageChops.multiply(kart.getchannel("A"), cent))
    # koçan: fiyat
    yaz(d, (54, py + 40), "FİYAT", f("monor", 24), (120, 120, 130), aralik=5)
    pf = f("anton", 190); gen = yaz(d, (50, py + 62), f"{B['fiyat']}", pf, TURUNCU)
    yaz(d, (50 + gen + 16, py + 130), "TL'den", f("N", 50), LACI)
    if B["normal"]:
        s_ = f"normalde ~{B['normal']} TL"; g2 = yaz(d, (54, py + 300), s_, f("monor", 28), (120, 120, 130))
        d.line([(54 + d.textlength('normalde ', font=f('monor', 28)), py + 318), (54 + g2, py + 318)], fill=KIRMIZI + (255,), width=4)
    bk = barkod(300, 90, LACI + (255,)); kart.alpha_composite(bk, (cw - 54 - 300, ch - 54 - 90))
    kart = kart.rotate(2.2, resample=Image.BICUBIC, expand=True)
    g, pad = golge(kart); k.alpha_composite(g, ((W - g.width) // 2, 300 - pad))
    # bayrak rozeti ve damga
    bd = bayrak_daire(B["bayrak"], 150)
    if bd: k.alpha_composite(golge(bd, b=16, a=150, dy=10)[0], (W - 80 - bd.width - 32, 228 - 32))
    if B["vize"]:
        dm = damga(B["vize"], B["ulke"][:18]); k.alpha_composite(dm, (W - dm.width - 10, 1500))
    return k.convert("RGB")

# ---------------- 2) POSTER (editoryal) ----------------
def poster(V, foto):
    B = bilgiler(V)
    k = arka_hazirla(foto, 0.18)
    k.alpha_composite(K.dikey_golge([(0, .55), (.14, .05), (.42, .15), (.62, .82), (1, .97)]))
    ust_logo(k); d = ImageDraw.Draw(k)
    # büyük şehir adı: genişliği dolduran Anton, gerekirse iki satır
    ad = K.buyuk(B["varis"]); gen = W - 120
    satirlar = [ad]
    fn = sigdir(d, ad, "anton", 300, gen, 120)
    if fn.size < 190 and len(ad) > 7:
        o = len(ad) // 2; satirlar = [ad[:o], ad[o:]]; fn = min((sigdir(d, s_, "anton", 300, gen, 120) for s_ in satirlar), key=lambda x: x.size)
    y = 600 - (len(satirlar) - 1) * fn.size * 0.45
    # bayrak + ülke küçük, şehir adının üstünde
    bd = bayrak_daire(B["bayrak"], 64)
    if bd: k.alpha_composite(bd, (60, int(y) - 100))
    yaz(d, (60 + (90 if bd else 0), int(y) - 84), B["ulke"] + (f"  ·  {B['vize']}" if B["vize"] else ""), f("mono", 30), BEYAZ, aralik=6)
    for s_ in satirlar:
        yaz(d, (56, y), s_, fn, BEYAZ); y = d.textbbox((56, y), s_, font=fn)[3] + 12
    # ince çizgili ızgara (İsviçre tipografi)
    y = max(y + 50, 1000); L = 60; R = W - 60
    def cizgi(yy): d.line([(L, yy), (R, yy)], fill=(255, 255, 255, 150), width=2)
    cizgi(y)
    yaz(d, (L, y + 22), "ROTA", f("monor", 22), (200, 206, 220), aralik=4); yaz(d, (W // 2 + 10, y + 22), "TARİH", f("monor", 22), (200, 206, 220), aralik=4)
    yaz(d, (L, y + 52), f"{B['k1']} → {B['k2']}".replace("→", "—"), f("mono", 44), BEYAZ)
    yaz(d, (W // 2 + 10, y + 52), B["tarih"], sigdir(d, B["tarih"], "mono", 44, R - W // 2 - 10), BEYAZ)
    y += 140; cizgi(y)
    yaz(d, (L, y + 22), "UÇUŞ", f("monor", 22), (200, 206, 220), aralik=4); yaz(d, (W // 2 + 10, y + 22), "HAVAYOLU", f("monor", 22), (200, 206, 220), aralik=4)
    yaz(d, (L, y + 52), f"{B['yon']} · {B['akt']}", sigdir(d, f"{B['yon']} · {B['akt']}", "mono", 40, W // 2 - L - 20), ALTIN if B["direkt"] else BEYAZ)
    yaz(d, (W // 2 + 10, y + 52), B["havayolu"], sigdir(d, B["havayolu"], "mono", 40, R - W // 2 - 10), BEYAZ)
    y += 140; cizgi(y)
    pf = f("anton", 230); g = yaz(d, (L - 4, y + 18), B["fiyat"], pf, TURUNCU)
    yaz(d, (L + g + 20, y + 110), "TL'DEN", f("mono", 44), BEYAZ, aralik=4)
    if B["normal"]:
        s_ = f"~{B['normal']} TL"; x0 = L + g + 20; yaz(d, (x0, y + 180), "NORMALDE", f("monor", 22), (200, 206, 220), aralik=4)
        g2 = yaz(d, (x0, y + 206), s_, f("mono", 36), (220, 220, 230)); d.line([(x0, y + 230), (x0 + g2, y + 230)], fill=KIRMIZI + (255,), width=5)
    return k.convert("RGB")

# ---------------- 3) BAGAJ ETİKETİ ----------------
def bagaj_etiketi(V, foto):
    B = bilgiler(V)
    k = arka_hazirla(foto, 0.40, bulanik=6)
    ust_logo(k)
    tw, th = 760, 1340
    t = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
    pah = 110
    d.polygon([(pah, 0), (tw - pah, 0), (tw, pah), (tw, th), (0, th), (0, pah)], fill=TURUNCU + (255,))
    # delik ve halka
    d.ellipse((tw // 2 - 42, 50, tw // 2 + 42, 134), fill=(0, 0, 0, 0)); d.ellipse((tw // 2 - 58, 34, tw // 2 + 58, 150), outline=(255, 255, 255, 200), width=10)
    m = Image.new("L", (tw, th), 255); ImageDraw.Draw(m).ellipse((tw // 2 - 42, 50, tw // 2 + 42, 134), fill=0)
    t.putalpha(ImageChops.multiply(t.getchannel("A"), m)); d = ImageDraw.Draw(t)
    yaz(d, (tw // 2, 178), "GEZIO · BAGAJ ETİKETİ", f("mono", 26), LACI, aralik=5, hiza="orta")
    kf = sigdir(d, B["k2"], "anton", 360, tw - 80); yaz(d, (tw // 2, 210), B["k2"], kf, LACI, hiza="orta")
    s_ = f"{K.buyuk(B['varis'])} · {B['ulke']}"; yaz(d, (tw // 2, 640), s_, sigdir(d, s_, "mono", 38, tw - 80, aralik=3), LACI, aralik=3, hiza="orta")
    bk = barkod(tw - 140, 70, LACI + (255,)); t.alpha_composite(bk, (70, 712))
    # beyaz kutular
    y = 818
    for e, v in [("TARİH", B["tarih"]), ("UÇUŞ", f"{B['yon']} · {B['akt']}")]:
        d.rounded_rectangle((50, y, tw - 50, y + 104), 18, fill=(255, 255, 255, 235))
        yaz(d, (78, y + 14), e, f("monor", 22), (110, 110, 120), aralik=4)
        yaz(d, (78, y + 42), v, sigdir(d, v, "mono", 40, tw - 160), LACI); y += 120
    d.rounded_rectangle((50, y + 6, tw - 50, y + 230), 22, fill=LACI + (255,))
    pf = f("anton", 170); g = d.textlength(B["fiyat"], font=pf); g2 = d.textlength(" TL'den", font=f("N", 46))
    x0 = (tw - g - g2) / 2
    yaz(d, (x0, y + 14), B["fiyat"], pf, BEYAZ); yaz(d, (x0 + g + 8, y + 112), " TL'den", f("N", 46), ALTIN)
    yaz(d, (tw // 2, th - 50), f"{K.buyuk(B['kalkis'])} → {B['havayolu']}".replace("→", "·"), f("monor", 22), LACI, aralik=3, hiza="orta")
    t = t.rotate(-4, resample=Image.BICUBIC, expand=True)
    g, pad = golge(t, b=30, a=170, dy=30)
    x, y0 = (W - g.width) // 2, 330 - pad
    # ip
    dd = ImageDraw.Draw(k); dd.line([(W // 2 + 30, 0), (W // 2 + 6, 330 + 80)], fill=(245, 240, 230, 255), width=7)
    k.alpha_composite(g, (x, y0))
    bd = bayrak_daire(B["bayrak"], 130)
    if bd: k.alpha_composite(golge(bd.rotate(8, resample=Image.BICUBIC, expand=True), b=14, a=150, dy=8)[0], (x + g.width - 230, y0 + 120))
    if B["vize"]:
        dm = damga(B["vize"], B["ulke"][:18], BEYAZ, 10); dm = dm.resize((int(dm.width * .78), int(dm.height * .78)), Image.LANCZOS)
        k.alpha_composite(dm, (16, 236))
    return k.convert("RGB")

if __name__ == "__main__":
    kimlik, arka, cikti = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]); cikti.mkdir(parents=True, exist_ok=True)
    V = json.load(open(pathlib.Path(__file__).parent / "docs" / kimlik / "veri.json", encoding="utf-8"))
    foto = Image.open(arka).convert("RGB")
    for ad, fn in [("1_binis", binis_karti), ("2_poster", poster), ("3_etiket", bagaj_etiketi)]:
        fn(V, foto).save(cikti / f"{kimlik}_{ad}.jpg", quality=90)
    print("tamam")
