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
import json, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
# numpy/cv2 yalnız katman()/bindir() içinde (pillow'la çalışan üreticiler de bu modülü kullanabilsin)

KOK = pathlib.Path(__file__).resolve().parent
S_ = KOK / 'sablon'
W, H = 1080, 1920
BEYAZ, ALTIN, TURUNCU, YESIL, LACI_K, WHATSAPP = (255, 255, 255), (255, 196, 110), (254, 140, 1), (25, 179, 107), (14, 22, 40), (37, 211, 102)
GUVENLI = (90, 230, 940, 1480)
# 03.12 21:45 Yusuf: bildirimler hep aynı yerde, içeriğin ALTINDA (yer adı / kart / yazılar üstte kalır, bildirim onların altında).
# Bütün üreticiler bu değeri kullanır; sahne içeriği BILDIRIM_UST'ün üstünde bitmelidir (çakışma yok).
# 04.12 00:30 Yusuf: "hâlâ biraz yukarıda, Reels'te kullanılabilir alanın alt sınırına kadar çek": kutu 1444–1556 (IG yazı/hesap
# katmanı ~1600'den başlar). Takip bildirimi her videoda ZORUNLU DEĞİL: yalnız mantıklı videolarda, uygun sahnede (ozel_cam: sahnede "takip": true).
BILDIRIM_Y = 1450   # 04.12 15:30 Yusuf onayı: Instagram açıklama satırının hemen üstü (1585 kullanıcı adına çarpıyordu)
BILDIRIM_UST = BILDIRIM_Y - 70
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
def bildirim(ikon, s1, s2, vurgu=None, y=None):
    """Gezio bildirimi: yarı saydam koyu cam kutu, ikon dairesi, iki satır. Takip ve gönder aynı aileden."""
    y = BILDIRIM_Y if y is None else y
    def f(im, d):
        Y = y
        f1, f2 = IS(32), IM(32); w = max(d.textlength(s1, font=f1), d.textlength(s2, font=f2)) + 140; x0 = W / 2 - w / 2
        tk = vurgu is not None   # 04.12 15:30: eski (küçük) boyut; takipte sadece zil dairesi turuncu
        d.rounded_rectangle((x0, Y - 52, W / 2 + w / 2, Y + 52), 26, fill=(8, 12, 24, 185), outline=(255, 255, 255, 70), width=2)
        d.ellipse((x0 + 20, Y - 28, x0 + 76, Y + 28), fill=(254, 140, 1, 230) if tk else (255, 255, 255, 45))
        im.alpha_composite(ikon(30, (255, 255, 255, 250)), (int(x0 + 33), Y - 15))
        d.text((x0 + 96, Y - 17), s1, font=f1, fill=(255, 255, 255, 250), anchor='lm')
        d.text((x0 + 96, Y + 19), s2, font=f2, fill=vurgu or (255, 255, 255, 230), anchor='lm')
    return katman(f) if not PIL_MOD else pil_katman(f)
def bildirim_takip(metin=TAKIP_METNI, y=None): return bildirim(zil_ikon, metin[0], metin[1], (255, 205, 150, 235), y)
def bildirim_gonder(metin=GONDER_METNI, y=None): return bildirim(gonder_ikon, metin[0], metin[1], None, y)
def bildirim_pil(tur='takip', y=None):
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

def yer_adi(ad, x=64, y=318):   # 04.12 15:30: küçük, hapsız, Instagram geri tuşunun altında
    def f(im, d):
        fn = IS(40)
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
        pin_ikon(sd, x, y + 2, 28, (0, 0, 0, 150), (0, 0, 0, 0)); sd.text((x + 44, y + 2), ad, font=fn, fill=(0, 0, 0, 150), anchor='lm')
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); pin_ikon(d, x, y, 28)
        golgeli(im, (x + 42, y - 2), ad, fn, anchor='lm', g=150)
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


# ---------------- fırsat kartı (V8 cam kart) — fırsat, özel, kaydet… her yerde aynı kart ----------------
SEHIR = {   # ad → (ülke, bayrak, IATA); içerikte "ulke" / "bayrak" / "rota" verilirse onlar kullanılır
    "Budapeşte": ("Macaristan", "hu", "BUD"), "Prag": ("Çekya", "cz", "PRG"), "Atina": ("Yunanistan", "gr", "ATH"),
    "Saraybosna": ("Bosna-Hersek", "ba", "SJJ"), "Tiran": ("Arnavutluk", "al", "TIA"), "Üsküp": ("K. Makedonya", "mk", "SKP"),
    "Hong Kong": ("Hong Kong", "hk", "HKG"), "Phuket": ("Tayland", "th", "HKT"), "Seul": ("Güney Kore", "kr", "ICN"),
    "Nantes": ("Fransa", "fr", "NTE"), "Manila": ("Filipinler", "ph", "MNL"), "Bali": ("Endonezya", "id", "DPS"),
    "Kuala Lumpur": ("Malezya", "my", "KUL")}

def buyuk(s): return s.replace("i", "İ").replace("ı", "I").upper()

def bayrak(kod, boy=60):
    """Yuvarlak bayrak (beyaz halkasız). sablon/bayrak/<kod>.png, yoksa flagcdn'den indirilir."""
    import urllib.request
    yol = S_ / 'bayrak' / f'{kod}.png'
    if not yol.exists():
        yol.parent.mkdir(exist_ok=True)
        yol.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://flagcdn.com/w160/{kod}.png", headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())
    fl = Image.open(yol).convert('RGBA'); r = max(boy / fl.width, boy / fl.height)
    fl = fl.resize((int(fl.width * r + 1), int(fl.height * r + 1)), Image.LANCZOS)
    fl = fl.crop(((fl.width - boy) // 2, (fl.height - boy) // 2, (fl.width - boy) // 2 + boy, (fl.height - boy) // 2 + boy))
    m = Image.new('L', (boy, boy), 0); ImageDraw.Draw(m).ellipse((0, 0, boy - 1, boy - 1), fill=255); fl.putalpha(m); return fl

def hap(d, cx, cy, s, f, dolgu=None, cizgi=None, yazi=BEYAZ, px=24, h=58):
    w = d.textlength(s, font=f) + 2 * px
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 2, fill=dolgu, outline=cizgi, width=3 if cizgi else 0)
    d.text((cx, cy + 1), s, font=f, fill=yazi, anchor='mm'); return w

def hap_img(metin, tur="altin", boy=32):
    """Modern hap (Inter Bold, düz): altin = turuncu dolgu koyu yazı · yesil · cerceve."""
    f = IB(boy); w = int(ImageDraw.Draw(Image.new('L', (1, 1))).textlength(metin, font=f) + boy * 1.6); h = int(boy * 1.9)
    im = Image.new('RGBA', (w + 4, h + 4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    dolgu = {"altin": ALTIN + (255,), "yesil": YESIL + (255,)}.get(tur); yazi = (20, 22, 32) if tur == "altin" else BEYAZ
    d.rounded_rectangle((2, 2, w + 1, h + 1), h / 2, fill=dolgu or (10, 16, 30, 120), outline=None if dolgu else (255, 255, 255, 235), width=3)
    d.text((w / 2 + 2, h / 2 + 3), metin, font=f, fill=yazi, anchor='mm'); return im

def cam_zemin(im, box, r=44):
    """Cam kart zemini (PIL): koyu yarı saydam dolgu + üstte hafif ışık + ince beyaz çerçeve, yumuşak gölge."""
    x0, y0, x1, y1 = box
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((x0, y0 + 14, x1, y1 + 14), r, fill=(0, 4, 16, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    k = Image.new('RGBA', im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(k)
    q.rounded_rectangle(box, r, fill=(12, 18, 34, 150))
    q.rounded_rectangle((x0 + 2, y0 + 2, x1 - 2, y0 + (y1 - y0) * 0.42), r, fill=(255, 255, 255, 14))
    q.rounded_rectangle(box, r, outline=(255, 255, 255, 120), width=2)
    im.alpha_composite(k)

def firsat_karti(im, d, box, P):
    """V8 fırsat kartının içeriği. P: sehir, ulke, bayrak, rota, yon, aktarma, direkt, fiyat, den, tarih, vize, vize_iyi,
    (ortalama, ortalama_etiket). Zemin ayrı çizilir (cam_zemin ya da V8'de canlı bulanık cam)."""
    x0, y0, x1, y1 = box
    if P.get('bayrak'):
        halka = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(halka).ellipse((x0 + 37, y0 + 35, x0 + 103, y0 + 101), fill=(255, 255, 255, 230))
        im.alpha_composite(halka); im.alpha_composite(bayrak(P['bayrak']), (x0 + 40, y0 + 38))
    sx = x0 + (114 if P.get('bayrak') else 42)
    sf = BC7(72)
    while d.textlength(P['sehir'], font=sf) > (x1 - x0) * 0.59: sf = BC7(sf.size - 2)
    golgeli(im, (sx, y0 + 68), P['sehir'], sf, anchor='lm')
    if P.get('ulke'):
        uw = d.textlength(P['ulke'], font=IS(29))
        d.text((x1 - 40, y0 + 70), P['ulke'], font=IS(29), fill=(255, 255, 255, 215), anchor='rm')
        pin_ikon(d, x1 - 40 - uw - 32, y0 + 78, 23, (255, 255, 255, 215), (40, 48, 66, 255))
    if P.get('ortalama'):
        a = P['ortalama_etiket'] + ' '; fa, fb = IM(28), IS(30); ga = d.textlength(a, font=fa); b = P['ortalama']; gb = d.textlength(b, font=fb)
        d.text((x0 + 42, y0 + 128), a, font=fa, fill=(255, 255, 255, 170), anchor='lm')
        d.text((x0 + 42 + ga, y0 + 128), b, font=fb, fill=(255, 255, 255, 200), anchor='lm')
        d.line((x0 + 40 + ga, y0 + 130, x0 + 44 + ga + gb, y0 + 130), fill=(255, 255, 255, 220), width=3)
    pf = BC7(176); tl = P.get('birim') or ("TL'den" if P.get('den') else 'TL'); tf = BC7(52 if P.get('den') or P.get('birim') else 64)   # 04.12: kampanya Reels'i "birim": "€'dan" / "
    sag = max(d.textlength(P['yon'], font=IB(29)), d.textlength(P['aktarma'], font=IB(29)), d.textlength(P.get('rota', ''), font=IB(40)) - 48) + 48
    sinir = min(520, (x1 - x0) - 80 - sag - 36)       # fiyat sağdaki haplara değmesin
    while d.textlength(P['fiyat'], font=pf) + 10 + d.textlength(tl, font=tf) > sinir: pf = BC7(pf.size - 4)
    golgeli(im, (x0 + 40, y0 + 212), P['fiyat'], pf, ALTIN, anchor='lm', g=190)
    d.text((x0 + 50 + d.textlength(P['fiyat'], font=pf), y0 + 246), tl, font=tf, fill=ALTIN + (255,), anchor='lm')
    if P.get('rota'): d.text((x1 - 40, y0 + 160), P['rota'], font=IB(40), fill=(255, 255, 255, 255), anchor='rm')
    w1 = d.textlength(P['yon'], font=IB(29)) + 48; hap(d, x1 - 40 - w1 / 2, y0 + 222, P['yon'], IB(29), cizgi=(255, 255, 255, 235), h=52)
    w2 = d.textlength(P['aktarma'], font=IB(29)) + 48
    if P.get('direkt'): hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), dolgu=YESIL + (255,), h=52)
    else: hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), cizgi=(255, 214, 150, 235), yazi=(255, 214, 150), h=52)
    q = x0 + 36
    while q < x1 - 36: d.line((q, y0 + 346, q + 13, y0 + 346), fill=(255, 255, 255, 110), width=2); q += 26
    tf2 = BC7(64)
    while d.textlength(P['tarih'], font=tf2) > 470: tf2 = BC7(tf2.size - 2)
    golgeli(im, (x0 + 40, y0 + 405), P['tarih'], tf2, anchor='lm')
    d.text((x1 - 40, y0 + 405), P['vize'], font=IB(34), fill=(150, 240, 190, 255) if P.get('vize_iyi', True) else (255, 214, 150, 255), anchor='rm')

def kart_verisi(s):
    """Eski özel kart alanlarından (ad, satir, fiyat_not, haplar) V8 kart verisine çevirir; yeni alanlar verilmişse onlar geçer."""
    ad = s.get('ad', ''); u, b, iata = SEHIR.get(ad, ("", "", ""))
    satir = s.get('satir', ''); tarih = satir.split('·')[-1].strip() if '·' in satir else ''
    haplar = [m for m, _ in s.get('haplar', [])]
    akt = next((m for m in haplar if 'AKTARMA' in m), 'AKTARMASIZ')
    vize = [m for m in haplar if m != akt]
    vz = (vize[0] if vize else 'Vizesiz')
    vz_ad = {'VİZESİZ': 'Vizesiz', 'SCHENGEN': 'Schengen vizesi'}.get(vz, vz[:1] + vz[1:].lower().replace('i̇', 'i'))
    fn = s.get('fiyat_not', '')
    return {"sehir": buyuk(s.get('sehir', ad)), "ulke": s.get('ulke', u), "bayrak": s.get('bayrak', b),
            "rota": s.get('rota', f"IST → {iata}" if iata else ''), "yon": s.get('yon', 'GİDİŞ-DÖNÜŞ' if 'dönüş' in fn else 'TEK YÖN'),
            "aktarma": s.get('aktarma', akt), "direkt": s.get('direkt', akt == 'AKTARMASIZ'), "fiyat": s['fiyat'],
            "den": s.get('den', "den" in fn), "tarih": s.get('tarih', buyuk(tarih)), "vize": s.get('vize', vz_ad),
            "vize_iyi": s.get('vize_iyi', vz_ad == 'Vizesiz'), "birim": s.get('birim')}

# ---- MÜZİK KATALOĞU (Yusuf 04.12: bölgeye ve havaya göre müzik; bütün içerikler)
# sablon/muzik_katalog.json: her parça {dosya, turler, kaynak, lisans, bpm, beat, vurus, video_sn}
# Türler: dj (gece hayatı/metropol/parti) · lounge (sahil, ada, şık ama yumuşak) · tropik · piyano (sakin, huzur, kar, doğa)
#         akustik (kasaba, kırsal, sıcak) · ambient · noel (Aralık Noel pazarları) · gezi (genel hareketli)
#         bölgesel: akdeniz · orta_dogu · asya · kuzey · orta_avrupa · dunya
MUZIK_TURLERI = ('dj', 'lounge', 'tropik', 'piyano', 'akustik', 'ambient', 'noel', 'gezi', 'akdeniz', 'orta_dogu', 'asya', 'kuzey', 'orta_avrupa', 'dunya')

def muzik_katalogu():
    try: return json.load(open(S_ / 'muzik_katalog.json', encoding='utf-8'))
    except (OSError, ValueError): return []

def son_muzikler(adet=8, haric_kimlik=None):
    """docs/*/ altındaki Reels json'larından en son kullanılan parça adları (yeniden eskiye)."""
    kayit = []
    for j in list((KOK / 'docs').glob('*/bilet_reel_pro.json')) + list((KOK / 'docs').glob('*/ozel_reel.json')) + list((KOK / 'docs').glob('*/gezi_reel_pro.json')):
        if haric_kimlik and j.parent.name == haric_kimlik: continue
        try: m = json.load(open(j, encoding='utf-8')).get('muzik')
        except (OSError, ValueError): m = None
        if m: kayit.append((j.stat().st_mtime, m))
    kayit.sort(reverse=True)
    return [m for _, m in kayit[:adet]]

def muzik_sec(tur, kimlik='', senkron=True, tekrar_yok=8):
    """Türe uygun parça seçer: son `tekrar_yok` Reels'te çalan parça tekrar seçilmez; kimliğe göre sabit (aynı içerik hep aynı parça).
    senkron=True → V8 gibi vuruşa oturan akışlar için yalnız beat 0,40–0,62 sn olanlar (video ~19–30 sn).
    Dönüş: {"muzik": "<sablon'a göre yol>", "beat": .., "muzik_vurus": .., "tur": ..} ya da None."""
    import hashlib
    turler = [tur] if isinstance(tur, str) else list(tur)
    K = muzik_katalogu()
    aday = [e for e in K if set(e.get('turler', [])) & set(turler) and (S_ / e['dosya']).exists()]
    if senkron: aday = [e for e in aday if 0.40 <= float(e.get('beat', 0)) <= 0.62]
    if not aday: return None
    son = set(son_muzikler(tekrar_yok, haric_kimlik=kimlik))
    taze = [e for e in aday if pathlib.Path(e['dosya']).name not in son] or aday
    taze.sort(key=lambda e: e['dosya'])
    e = taze[int(hashlib.md5((kimlik or 'x').encode()).hexdigest(), 16) % len(taze)]
    return {'muzik': e['dosya'], 'beat': e['beat'], 'muzik_vurus': e['vurus'], 'tur': turler[0]}
dan"
    sag = max(d.textlength(P['yon'], font=IB(29)), d.textlength(P['aktarma'], font=IB(29)), d.textlength(P.get('rota', ''), font=IB(40)) - 48) + 48
    sinir = min(520, (x1 - x0) - 80 - sag - 36)       # fiyat sağdaki haplara değmesin
    while d.textlength(P['fiyat'], font=pf) + 10 + d.textlength(tl, font=tf) > sinir: pf = BC7(pf.size - 4)
    golgeli(im, (x0 + 40, y0 + 212), P['fiyat'], pf, ALTIN, anchor='lm', g=190)
    d.text((x0 + 50 + d.textlength(P['fiyat'], font=pf), y0 + 246), tl, font=tf, fill=ALTIN + (255,), anchor='lm')
    if P.get('rota'): d.text((x1 - 40, y0 + 160), P['rota'], font=IB(40), fill=(255, 255, 255, 255), anchor='rm')
    w1 = d.textlength(P['yon'], font=IB(29)) + 48; hap(d, x1 - 40 - w1 / 2, y0 + 222, P['yon'], IB(29), cizgi=(255, 255, 255, 235), h=52)
    w2 = d.textlength(P['aktarma'], font=IB(29)) + 48
    if P.get('direkt'): hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), dolgu=YESIL + (255,), h=52)
    else: hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), cizgi=(255, 214, 150, 235), yazi=(255, 214, 150), h=52)
    q = x0 + 36
    while q < x1 - 36: d.line((q, y0 + 346, q + 13, y0 + 346), fill=(255, 255, 255, 110), width=2); q += 26
    tf2 = BC7(64)
    while d.textlength(P['tarih'], font=tf2) > 470: tf2 = BC7(tf2.size - 2)
    golgeli(im, (x0 + 40, y0 + 405), P['tarih'], tf2, anchor='lm')
    d.text((x1 - 40, y0 + 405), P['vize'], font=IB(34), fill=(150, 240, 190, 255) if P.get('vize_iyi', True) else (255, 214, 150, 255), anchor='rm')

def kart_verisi(s):
    """Eski özel kart alanlarından (ad, satir, fiyat_not, haplar) V8 kart verisine çevirir; yeni alanlar verilmişse onlar geçer."""
    ad = s.get('ad', ''); u, b, iata = SEHIR.get(ad, ("", "", ""))
    satir = s.get('satir', ''); tarih = satir.split('·')[-1].strip() if '·' in satir else ''
    haplar = [m for m, _ in s.get('haplar', [])]
    akt = next((m for m in haplar if 'AKTARMA' in m), 'AKTARMASIZ')
    vize = [m for m in haplar if m != akt]
    vz = (vize[0] if vize else 'Vizesiz')
    vz_ad = {'VİZESİZ': 'Vizesiz', 'SCHENGEN': 'Schengen vizesi'}.get(vz, vz[:1] + vz[1:].lower().replace('i̇', 'i'))
    fn = s.get('fiyat_not', '')
    return {"sehir": buyuk(s.get('sehir', ad)), "ulke": s.get('ulke', u), "bayrak": s.get('bayrak', b),
            "rota": s.get('rota', f"IST → {iata}" if iata else ''), "yon": s.get('yon', 'GİDİŞ-DÖNÜŞ' if 'dönüş' in fn else 'TEK YÖN'),
            "aktarma": s.get('aktarma', akt), "direkt": s.get('direkt', akt == 'AKTARMASIZ'), "fiyat": s['fiyat'],
            "den": s.get('den', "den" in fn), "tarih": s.get('tarih', buyuk(tarih)), "vize": s.get('vize', vz_ad),
            "vize_iyi": s.get('vize_iyi', vz_ad == 'Vizesiz')}

# ---- MÜZİK KATALOĞU (Yusuf 04.12: bölgeye ve havaya göre müzik; bütün içerikler)
# sablon/muzik_katalog.json: her parça {dosya, turler, kaynak, lisans, bpm, beat, vurus, video_sn}
# Türler: dj (gece hayatı/metropol/parti) · lounge (sahil, ada, şık ama yumuşak) · tropik · piyano (sakin, huzur, kar, doğa)
#         akustik (kasaba, kırsal, sıcak) · ambient · noel (Aralık Noel pazarları) · gezi (genel hareketli)
#         bölgesel: akdeniz · orta_dogu · asya · kuzey · orta_avrupa · dunya
MUZIK_TURLERI = ('dj', 'lounge', 'tropik', 'piyano', 'akustik', 'ambient', 'noel', 'gezi', 'akdeniz', 'orta_dogu', 'asya', 'kuzey', 'orta_avrupa', 'dunya')

def muzik_katalogu():
    try: return json.load(open(S_ / 'muzik_katalog.json', encoding='utf-8'))
    except (OSError, ValueError): return []

def son_muzikler(adet=8, haric_kimlik=None):
    """docs/*/ altındaki Reels json'larından en son kullanılan parça adları (yeniden eskiye)."""
    kayit = []
    for j in list((KOK / 'docs').glob('*/bilet_reel_pro.json')) + list((KOK / 'docs').glob('*/ozel_reel.json')) + list((KOK / 'docs').glob('*/gezi_reel_pro.json')):
        if haric_kimlik and j.parent.name == haric_kimlik: continue
        try: m = json.load(open(j, encoding='utf-8')).get('muzik')
        except (OSError, ValueError): m = None
        if m: kayit.append((j.stat().st_mtime, m))
    kayit.sort(reverse=True)
    return [m for _, m in kayit[:adet]]

def muzik_sec(tur, kimlik='', senkron=True, tekrar_yok=8):
    """Türe uygun parça seçer: son `tekrar_yok` Reels'te çalan parça tekrar seçilmez; kimliğe göre sabit (aynı içerik hep aynı parça).
    senkron=True → V8 gibi vuruşa oturan akışlar için yalnız beat 0,40–0,62 sn olanlar (video ~19–30 sn).
    Dönüş: {"muzik": "<sablon'a göre yol>", "beat": .., "muzik_vurus": .., "tur": ..} ya da None."""
    import hashlib
    turler = [tur] if isinstance(tur, str) else list(tur)
    K = muzik_katalogu()
    aday = [e for e in K if set(e.get('turler', [])) & set(turler) and (S_ / e['dosya']).exists()]
    if senkron: aday = [e for e in aday if 0.40 <= float(e.get('beat', 0)) <= 0.62]
    if not aday: return None
    son = set(son_muzikler(tekrar_yok, haric_kimlik=kimlik))
    taze = [e for e in aday if pathlib.Path(e['dosya']).name not in son] or aday
    taze.sort(key=lambda e: e['dosya'])
    e = taze[int(hashlib.md5((kimlik or 'x').encode()).hexdigest(), 16) % len(taze)]
    return {'muzik': e['dosya'], 'beat': e['beat'], 'muzik_vurus': e['vurus'], 'tur': turler[0]}
