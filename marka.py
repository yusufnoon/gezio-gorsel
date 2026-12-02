"""Gezio kapak çerçevesi — bütün Reels kapakları için TEK ölçü (Yusuf 02.12: "cam çerçeve aynı boyda değil, logo yerleşimi
aynı değil, Instagram'da birinde büyük birinde küçük, logo sıkışmış; hepsi aynı olsun").
Profil ızgarası Reels kapağını 3:4 kırpar (1080x1920'de y ≈ 240–1680); her şey bu alanın içinde, aynı yerde durur:
  logo (genişlik 220, görünür kısmı y ≈ 268–340) · 40 px boşluk · cam kart KART · altında "Kiminle gidersin? Gönder" hapı.
Fırsat Reels'i (cam_reels.bilet_cam), özel/tatil Reels kapakları (kapak.kapak_ciz) bu sabitleri kullanır; değiştirmek
gerekirse sadece burası değişir."""
W, H = 1080, 1920
LOGO_GEN = 220
LOGO_Y = 248
KART = (170, 380, 740, 1210)          # x, y, genişlik, yükseklik → kart y 380–1590
GON_DY = 26                           # kartın altından "Gönder" hapına boşluk (hap y ≈ 1616–1672)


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
