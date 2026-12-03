"""GEZİO MARKA KİMLİĞİ — ortak parçalar (Yusuf 03.12 19:03: "her iki hesapta fırsat paylaşımları dışındaki içeriklerde de bu
fontumuz ve bu detaylar kullanılsın; takip et, gönder kimliklerimiz kullanılsın").
@geziobilet ve @geziotatil'in BÜTÜN Reels/görsellerinde (fırsat, özel, tatil/kampanya, özet, tahmin, kaydet…) bunlar kullanılır:
  - Başlık/kanca: Bricolage Grotesque 800, iki satır: beyaz + turuncu (ALTIN). Rakamlar Barlow Condensed (bc-700), metin Inter.
  - Turuncu fiyat (ALTIN), cam kart (cam_panel), yarı saydam koyu cam bildirimler (takip, gönder — aynı kutu, aynı giriş/çıkış).
  - Yer adı: konum ikonu + ad (yalnız doğrulanmış yer). Son sayfa: iki logo + yorum çağrısı + WhatsApp şeridi.
  - Ses: Gezio zili (sablon/ses/gezio_ding.wav) ilk karede; müzik vuruşla girer.
  - Güvenli alan (Reels arayüzü): yazılar x 90–940, y 230–1480.
Kullanım (1080x1920 RGBA katman üretir; numpy BGR karelere bindir() ile basılır):
    import gezio_kimlik as G
    L = G.katman(lambda im, d: G.kanca(im, d, ("Pasaportsuz yurt dışı:", "Kıbrıs 952 TL'den!"), y=620))
    TAKIP = G.bildirim_takip(); GONDER = G.bildirim_gonder(); AD = G.yer_adi("Batu Mağaraları"); SON = G.son_sayfa()
    kare = G.bildirim_gir(kare, TAKIP, t, t_gir, t_cik)   # aşağıdan yumuşak giriş/çıkış
Fırsat Reels'inin tam akışı: firsat_v8.py."""
import pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# numpy/cv2 yalnız katman()/bindir() içinde (pillow'la çalışan üreticiler de bu modülü kullanabilsin)

KOK = pathlib.Path(__file__).resolve().parent
S_ = KOK / 'sablon'
W, H = 1080, 1920
BEYAZ, ALTIN, TURUNCU, YESIL, LACI_K, WHATSAPP = (255, 255, 255), (255, 196, 110), (254, 140, 1), (25, 179, 107), (14, 22, 40), (37, 211, 102)
GUVENLI = (90, 230, 940, 1480)
TAKIP_METNI = ('Ucuz rotaları biz buluruz,', 'sen takip etmeyi unutma!')
GONDER_METNI = ('Beraber gitmek istediğin', 'arkadaşına gönder.')
YORUM_METNI = ('Gitmek istediğin şehri', 'yorumlara yaz,', 'en ucuzunu bulup', 'senin için paylaşalım!')

def F(n, s): return ImageFont.truetype(str(S_ / 'font' / n), s)
def BR(s, w=800):
    f = F('BricolageGrotesque.ttf', s); f.set_variation_by_axes([96, w, 100]); return f
BC7 = lambda s: F('bc-700.ttf', s); BC6 = lambda s: F('bc-600.ttf', s)
IB = lambda s: F('InterDisplay-Bold.otf', s); IS = lambda s: F('InterDisplay-SemiBold.otf', s); IM = lambda s: F('InterDisplay-Medium.otf', s)

def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def giris(t, t0, sure=0.35): return ease((t - t0) / sure)
def pil_katman(fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fn(im, ImageDraw.Draw(im)); return im
def katman(fn):
    import numpy as np
    return np.asarray(pil_katman(fn), np.float32)
def kirp(im):
    """PIL katmanı → (kırpılmış img, x, y)"""
    bb = im.getbbox(); return (im.crop(bb), bb[0], bb[1]) if bb else (None, 0, 0)
def bindir(dst, rgba, a=1.0, dx=0, dy=0):
    import numpy as np, cv2
    if a <= 0: return dst
    L = rgba if not (dx or dy) else cv2.warpAffine(rgba, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_LINEAR)
    al = L[..., 3:4] / 255 * a
    return dst * (1 - al) + L[..., [2, 1, 0]] * al
def golgeli(im, xy, s, f, renk=BEYAZ, anchor='la', g=160, bl=8):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + 4), s, font=f, fill=(0, 6, 20, g), anchor=anchor)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(bl)))
    ImageDraw.Draw(im).text(xy, s, font=f, fill=renk + (255,) if len(renk) == 3 else renk, anchor=anchor)

def kanca(im, d, satirlar, y=650, boy=70):
    """İki satır kanca: beyaz + turuncu, Bricolage. y = ilk satırın merkezi."""
    f = BR(boy)
    while max(d.textlength(s, font=f) for s in satirlar) > 940: f = BR(f.size - 2)
    golgeli(im, (W / 2, y), satirlar[0], f, anchor='mm', g=200, bl=10)
    if len(satirlar) > 1: golgeli(im, (W / 2, y + f.size * 1.2), satirlar[1], f, ALTIN, anchor='mm', g=200, bl=10)

def pin_ikon(d, x, y, boy=30, renk=(255, 255, 255, 255), ic=(30, 40, 60, 255)):
    d.ellipse((x, y - boy * 0.8, x + boy, y + boy * 0.2), fill=renk)
    d.polygon([(x + boy * 0.1, y - boy * 0.15), (x + boy * 0.9, y - boy * 0.15), (x + boy / 2, y + boy * 0.65)], fill=renk)
    d.ellipse((x + boy * 0.3, y - boy * 0.5, x + boy * 0.7, y - boy * 0.1), fill=ic)
def gonder_ikon(boy, renk):
    s = boy * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); q = ImageDraw.Draw(im)
    q.polygon([(s * .06, s * .46), (s * .94, s * .08), (s * .58, s * .94), (s * .46, s * .56)], fill=renk)
    q.polygon([(s * .46, s * .56), (s * .94, s * .08), (s * .40, s * .62)], fill=(0, 0, 0, 0))
    return im.resize((boy, boy), Image.LANCZOS)
def zil_ikon(boy, renk):
    s = boy * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); q = ImageDraw.Draw(im)
    q.pieslice((s * .2, s * .12, s * .8, s * .72), 180, 360, fill=renk); q.rectangle((s * .2, s * .42, s * .8, s * .68), fill=renk)
    q.rounded_rectangle((s * .12, s * .64, s * .88, s * .74), s * .04, fill=renk)
    q.ellipse((s * .42, s * .76, s * .58, s * .9), fill=renk); q.ellipse((s * .45, s * .05, s * .55, s * .15), fill=renk)
    return im.resize((boy, boy), Image.LANCZOS)

PIL_MOD = False
def bildirim(ikon, s1, s2, vurgu=None, y=1360):
    """Gezio bildirimi: yarı saydam koyu cam kutu, ikon dairesi, iki satır. Takip ve gönder aynı aileden."""
    def f(im, d):
        f1, f2 = IS(33), IM(33); w = max(d.textlength(s1, font=f1), d.textlength(s2, font=f2)) + 150; x0 = W / 2 - w / 2
        d.rounded_rectangle((x0, y - 56, W / 2 + w / 2, y + 56), 30, fill=(10, 16, 30, 150), outline=(255, 255, 255, 70), width=2)
        d.ellipse((x0 + 24, y - 30, x0 + 84, y + 30), fill=(255, 255, 255, 38))
        im.alpha_composite(ikon(32, (255, 255, 255, 235)), (int(x0 + 38), y - 16))
        d.text((x0 + 108, y - 19), s1, font=f1, fill=(255, 255, 255, 240), anchor='lm')
        d.text((x0 + 108, y + 21), s2, font=f2, fill=vurgu or (255, 255, 255, 215), anchor='lm')
    return katman(f) if not PIL_MOD else pil_katman(f)
def bildirim_takip(metin=TAKIP_METNI, y=1360): return bildirim(zil_ikon, metin[0], metin[1], (255, 205, 150, 235), y)
def bildirim_gonder(metin=GONDER_METNI, y=1360): return bildirim(gonder_ikon, metin[0], metin[1], None, y)
def bildirim_pil(tur='takip', y=1360):
    """Pillow sürümü (kırpılmış img, x, y) — ozel_cam / otel_reels gibi PIL tabanlı üreticiler için."""
    global PIL_MOD
    PIL_MOD = True
    try: im = bildirim_takip(y=y) if tur == 'takip' else bildirim_gonder(y=y)
    finally: PIL_MOD = False
    return kirp(im)
def bildirim_gir(img, L, t, t_in, t_out=None):
    a = giris(t, t_in, 0.35)
    if t_out is not None: a = min(a, 1 - giris(t, t_out, 0.3))
    return bindir(img, L, a, dy=(1 - a) * 50) if a > 0 else img

def yer_adi(ad, x=90, y=1230):
    def f(im, d):
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); pin_ikon(ImageDraw.Draw(sh), x, y + 3, 32, (0, 0, 0, 130), (0, 0, 0, 0))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5))); pin_ikon(d, x, y, 32)
        golgeli(im, (x + 48, y - 6), ad, IS(46), anchor='lm', g=190)
    return katman(f)

def logo_img(tur, gen):
    lg = Image.open(S_ / 'logo' / f'gezio_{tur}_yatay_koyu_zemin.png').convert('RGBA')
    return lg.resize((gen, int(lg.height * gen / lg.width)), Image.LANCZOS)
def iki_logo(im, d, cy=520, gen=200):
    lb, lt = logo_img('bilet', gen), logo_img('tatil', gen); gap = 56; x = W / 2 - (lb.width + lt.width + gap) / 2
    im.alpha_composite(lb, (int(x), int(cy - lb.height / 2))); im.alpha_composite(lt, (int(x + lb.width + gap), int(cy - lt.height / 2)))
    d.line((x + lb.width + gap / 2, cy - 30, x + lb.width + gap / 2, cy + 30), fill=(255, 255, 255, 140), width=2)

def son_sayfa(satirlar=YORUM_METNI, serit='Bilet ve otel linkleri WhatsApp kanalımızda'):
    """Son sayfa: iki logo + yorum çağrısı (ilk iki satır beyaz, son iki satır turuncu) + yeşil WhatsApp şeridi."""
    def f(im, d):
        iki_logo(im, d)
        ys = [790, 872, 990, 1078]
        for i, s in enumerate(satirlar[:4]):
            golgeli(im, (W / 2, ys[i]), s, BR(70 if i < 2 else 80), BEYAZ if i < 2 else ALTIN, anchor='mm', g=190, bl=10)
        if serit:
            w = d.textlength(serit, font=IS(33)) + 70
            d.rounded_rectangle((W / 2 - w / 2, 1200, W / 2 + w / 2, 1264), 32, fill=WHATSAPP + (240,))
            d.text((W / 2, 1233), serit, font=IS(33), fill=(255, 255, 255, 255), anchor='mm')
    return katman(f)

def kontrol_hapi(im, d, metin, cy):
    """"Fiyatlar <gün>'da kontrol edildi" — yeşil onaylı koyu hap (fiyat geçen her içerikte)."""
    fs_ = IS(28); sw = d.textlength(metin, font=fs_) + 92
    d.rounded_rectangle((W / 2 - sw / 2, cy - 26, W / 2 + sw / 2, cy + 26), 26, fill=(10, 16, 30, 190), outline=(255, 255, 255, 80), width=2)
    cx_ = W / 2 - sw / 2 + 34; d.ellipse((cx_ - 13, cy - 13, cx_ + 13, cy + 13), fill=WHATSAPP + (255,))
    d.line([(cx_ - 6, cy + 1), (cx_ - 1, cy + 6), (cx_ + 7, cy - 5)], fill=(255, 255, 255, 255), width=4)
    d.text((W / 2 - sw / 2 + 62, cy + 1), metin, font=fs_, fill=(255, 255, 255, 240), anchor='lm')
