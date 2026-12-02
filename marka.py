"""Gezio kapak çerçevesi — bütün Reels kapakları için TEK ölçü (Yusuf 02.12: "cam çerçeve aynı boyda değil, logo yerleşimi
aynı değil, Instagram'da birinde büyük birinde küçük, logo sıkışmış; hepsi aynı olsun").
Profil ızgarası Reels kapağını 3:4 kırpar (1080x1920'de y ≈ 240–1680); her şey bu alanın içinde, aynı yerde durur:
  logo (genişlik 220, görünür kısmı y ≈ 268–340) · 40 px boşluk · cam kart KART · altında "Kiminle gidersin? Gönder" hapı.
Fırsat Reels'i (cam_reels.bilet_cam), özel/tatil Reels kapakları (kapak.kapak_ciz) bu sabitleri kullanır; değiştirmek
gerekirse sadece burası değişir."""
W, H = 1080, 1920
# Yusuf 02.12 22:18: ızgarada logo ve alttaki "Kiminle gidersin?" kenara sıkışıyordu → üstte ve altta ~50 px nefes payı.
# 3:4 kırpım y 240–1680: logo görünür ≈ 290–352 · 34 boşluk · kart 386–1548 · hap ≈ 1570–1630 · alt pay 50.
LOGO_GEN = 190
LOGO_Y = 273
KART = (170, 386, 740, 1162)          # x, y, genişlik, yükseklik → kart y 386–1548
GON_DY = 26                           # kartın altından "Gönder" hapına boşluk (hap y ≈ 1570–1630)
KARARTMA = "vinyet"                    # tüm sayfaya katman: "duz" | "vinyet" | "sis" (veri.json "karartma" ile değişir)


def logo(hesap="bilet"):
    import karusel_reels as K
    return K.logo("tatil" if hesap == "tatil" else "bilet", LOGO_GEN)


def logo_xy(lg):
    return (W // 2 - lg.width // 2, LOGO_Y)


def gon_ciz(k, yy=None, s1="Kiminle gidersin?  ", s2="Gönder"):
    """Kartın altındaki ince çerçeveli çağrı. yy verilmezse KART'ın altına."""
    from PIL import Image, ImageDraw
    from cam_bilet import f, olc, yaz, ucak_beyaz, BEYAZ
    if yy is None: yy = KART[1] + KART[3] + GON_DY
    d = ImageDraw.Draw(k); f1, f2 = f("k6", 42), f("k7", 42); g1 = olc(d, s1, f1); g2 = olc(d, s2, f2) + 46
    x0 = W / 2 - (g1 + g2) / 2
    yaz(k, (x0, yy), s1, f1, BEYAZ)
    kat = Image.new("RGBA", k.size, (0, 0, 0, 0))
    ImageDraw.Draw(kat).rounded_rectangle((x0 + g1 - 12, yy - 4, x0 + g1 + g2 + 6, yy + 56), 30, outline=(255, 255, 255, 230), width=2)
    k.alpha_composite(kat)
    yaz(k, (x0 + g1 + 8, yy), s2, f2, BEYAZ, golge=False)
    u = ucak_beyaz(30); k.alpha_composite(u.rotate(30, expand=True), (int(x0 + g1 + g2 - 40), yy + 8))


def karartma(img, mod=None, isik=None):
    """Yusuf 02.12 22:18: kartın altına gölge DEĞİL, bütün sayfaya genel bir katman. Görüntünün parlaklığına göre
    %22–45 lacivert örtü; üst ve alt kenar logo ve "Gönder" okunsun diye biraz daha koyu.
    mod "vinyet": köşeler ek koyu; "sis": kartın çevresinde yumuşak açık bir sis halesi. numpy'siz (kapak.py da kullanır)."""
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    mod = mod or KARARTMA
    img = img.convert("RGB")
    if isik is None: isik = sum(img.resize((27, 48)).convert("L").getdata()) / (27 * 48 * 255)
    a = max(0.22, min(0.45, 0.24 + (isik - 0.35) * 0.8))
    if mod == "vinyet": a = max(0.16, a - 0.06)
    m = Image.new("L", (W, H), int(255 * a))
    kenar = Image.new("L", (1, H))
    for yy in range(H): kenar.putpixel((0, yy), int(255 * min(1.0, a + 0.30 * max(0.0, 1 - min(yy, H - yy) / 520))))
    m = ImageChops.lighter(m, kenar.resize((W, H)))
    if mod == "vinyet":
        r = Image.radial_gradient("L").resize((W, int(H * 1.05))).crop((0, int(H * 0.025), W, int(H * 0.025) + H))
        m = ImageChops.lighter(m, r.point(lambda v: int(min(255, max(0, v - 70) * 1.25))))
    lac = Image.new("RGB", (W, H), (2, 8, 20))
    out = Image.composite(lac, img, m)
    if mod == "sis":
        x, y, w, h = KART
        hm = Image.new("L", (W // 4, H // 4), 0); d = ImageDraw.Draw(hm)
        d.rounded_rectangle(((x - 90) // 4, (y - 90) // 4, (x + w + 90) // 4, (y + h + 90) // 4), 34, fill=105)
        d.rounded_rectangle((x // 4, y // 4, (x + w) // 4, (y + h) // 4), 12, fill=0)
        hm = hm.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
        out = Image.composite(Image.new("RGB", (W, H), (214, 226, 240)), out, hm)
    return out
