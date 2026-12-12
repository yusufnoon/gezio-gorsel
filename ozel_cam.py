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
from PIL import Image, ImageDraw, ImageFilter
import karusel_reels as K
from cam_bilet import f, olc, yaz, cam_kart, BEYAZ, ALTIN, YESIL
from gezi_yazili import Yaz, blok, baslik_f, metin_f, etiket_f, etiket
from reels import W, H
import gezio_kimlik as G
import gezio_kimlik as GK   # takvim() içinde G yerel değişkenle gölgeleniyor

# 03.12 20:10 Yusuf: iki hesapta bütün içeriklerde aynı dil — başlıklar Bricolage (beyaz + turuncu), Gezio bildirimleri,
# iki logo; içerik aynı kalır. Lora italik ve el yazısı (Caveat) artık kullanılmaz.
def baslik_f(boy): return G.BR(max(30, int(boy * 0.8)))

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
    """03.12 21:45: modern hap (Inter Bold, düz) — gezio_kimlik.hap_img."""
    return G.hap_img(metin, tur if tur in ("altin", "yesil") else "cerceve", boy)

# ---------------- sahneler ----------------
def kanca(s):
    og = []
    if s.get("ust"): og.append(ortala(etiket(s["ust"], ALTIN, 32), 430, -1, 0.3))
    y = s.get("y", 520); zam = s.get("satir_t") or [-1] * 9
    if s.get("ust_buyuk"):   # 05.12 Yusuf: başta büyükçe "Yılbaşında" gibi bağlam kelimesi
        fu = G.BR(s.get("ust_boy", 170)); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        while d0.textlength(s["ust_buyuk"], font=fu) > W - 140 and fu.size > 80: fu = G.BR(fu.size - 6)
        uy = y - int(fu.size * 1.05)
        og.append(oge(lambda k: G.golgeli(k, (W / 2, uy + fu.size * 0.5), s["ust_buyuk"], fu, TURUNCU, anchor="mm", g=210, bl=12), -1, 0.3, 0))
    for j, sat in enumerate(s.get("satirlar", [])):
        son = len(s.get("satirlar", [])) > 1 and j == len(s["satirlar"]) - 1
        b = blok(sat, baslik_f(s.get("boy", 96)), ALTIN if son else BEYAZ, hiza="orta", gen=W - 160, satir_ara=1.05)
        t0 = zam[j] if j < len(zam) else -1
        og.append(ortala(b, y, t0, 0.3 if t0 < 0 else 0.9, 0 if t0 < 0 else 10)); y += b.height - 34      # -1: 0. sn'de hazır
    if s.get("vurgu"):     # 03.12 21:45: vurgu da marka başlığıyla (Bricolage), ekrana sığar
        d0 = ImageDraw.Draw(Image.new("L", (1, 1))); fn = G.BR(190)
        while d0.textlength(s["vurgu"], font=fn) > W - 160 and fn.size > 80: fn = G.BR(fn.size - 6)
        vy = y + 6
        og.append(oge(lambda k: G.golgeli(k, (W / 2, vy + fn.size * 0.55), s["vurgu"], fn, anchor="mm", g=210, bl=12), 0.35, 0.45, 26))
        y += int(fn.size * 1.25)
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
    ara = 8; hucre = 92 if n >= 7 else min(190, int((900 - (n - 1) * ara) / n))   # 04.12: az günde geniş hücre (ay adı sığsın)
    gx = (W - (n * hucre + (n - 1) * ara)) // 2; gy = y0 + 140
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
            yaz(k, (x + hucre / 2, gy + 152), g.get("etiket") or ETIKET[tur], f("k6", 21 if tur != "bayram" else 19), yr, ar=1, hiza="orta", golge=False)
        og.append(oge(ciz, 0.35 + i * 0.17, 0.35, 18))
    t_son = 0.35 + n * 0.17
    # 9 gün çizgisi
    def kol(k):
        d = ImageDraw.Draw(k); yy = gy + 240
        d.line([(gx + 10, yy), (gx + n * hucre + (n - 1) * ara - 10, yy)], fill=(255, 255, 255, 200), width=3)
        for xx in (gx + 10, gx + n * hucre + (n - 1) * ara - 10): d.ellipse((xx - 7, yy - 7, xx + 7, yy + 7), fill=BEYAZ + (255,))
        yaz(k, (W / 2, yy + 22), f"{n} GÜN", f("k7", 40), BEYAZ, ar=4, hiza="orta")
    if s.get("cizgi", True): og.append(oge(kol, t_son + 0.05, 0.4, 0))
    # 04.12 Yusuf: "Tarihler gelsin, orada yaz" — işaretler: kartın üstünde, işaret edilen günlerin tam üstünde turuncu not + ok.
    # "isaret": [{"gunler": [8], "yazi": "Yarım gün izin"}, {"gunler": [12], "yazi": "İzin al"}]  (gün numaraları)
    for j, m in enumerate(s.get("isaret", [])):
        idx = [i for i, g in enumerate(G) if g["no"] in m.get("gunler", [])]
        if not idx: continue
        cx = gx + (idx[0] + idx[-1] + 1) * (hucre + ara) / 2 - ara / 2
        def ciz_isaret(k, cx=cx, m=m, j=j):
            d = ImageDraw.Draw(k); fn = GK.BR(46); tw = d.textlength(m["yazi"], font=fn)
            sat = j % 2; yb = y0 - 96 - sat * 78                      # yan yana iki işaret üst üste binmesin diye iki sıra
            x1 = max(70, min(W - 70 - tw - 44, cx - tw / 2 - 22))
            d.rounded_rectangle((x1, yb, x1 + tw + 44, yb + 70), 35, fill=TURUNCU + (255,))
            d.text((x1 + 22 + tw / 2, yb + 35), m["yazi"], font=fn, fill=(20, 20, 30, 255), anchor="mm")
            d.line([(cx, yb + 70), (cx, y0 - 16)], fill=TURUNCU + (255,), width=5)          # ok kartın üst kenarında biter (başlığı kesmez)
            d.polygon([(cx - 13, y0 - 18), (cx + 13, y0 - 18), (cx, y0 - 2)], fill=TURUNCU + (255,))
        og.append(oge(ciz_isaret, t_son + 0.25 + j * 0.55, 0.4, 14))
    if s.get("alt"):
        b = blok(s["alt"], baslik_f(80), hiza="orta", gen=W - 140); og.append(ortala(b, y0 + h + 60, t_son + 0.4, 0.5, 12))
        if s.get("alt2"):   # (isaretlerden sonra gelir)
            og.append(ortala(blok(s["alt2"], metin_f(44), SOLUK, hiza="orta", gen=W - 180), y0 + h + 60 + b.height - 10, t_son + 0.9, 0.5, 10))
    return [o for o in og if o]

def kart(s):
    """03.12 21:45 Yusuf: eski bilet kartı yerine V8 fırsat kartı (bayrak + ŞEHİR, ülke, fiyat, rota, yön/aktarma, tarih, vize).
    Eski alanlar (ad, satir, fiyat_not, haplar) otomatik çevrilir; isterse ulke/bayrak/rota/tarih/vize açıkça verilir."""
    P = G.kart_verisi(s); box = (140, 830, 940, 1300)
    og = []
    if s.get("sira"):
        og.append(oge(lambda k: G.golgeli(k, (W / 2, box[1] - 70), s["sira"], G.BC6(40), ALTIN, anchor="mm", g=170), -1, 0.3, 0))
    if s.get("baslik"):
        og.append(oge(lambda k: G.kanca(k, ImageDraw.Draw(k), s["baslik"] if isinstance(s["baslik"], list) else [s["baslik"]], y=box[1] - 250), -1, 0.3, 0))
    def ciz(k):
        d = ImageDraw.Draw(k); G.cam_zemin(k, box); G.firsat_karti(k, d, box, P)
    # 05.12 19:19 Yusuf: içeriklerde de kart "B boyutu" (%10 büyük; fırsat Reels'iyle aynı) — kartın üst-ortasından büyür
    OL = float(s.get("kart_olcek", 1.10))
    def buyut(o):
        if not o or OL == 1.0: return o
        o.img = o.img.resize((round(o.img.width * OL), round(o.img.height * OL)), Image.LANCZOS)
        o.alfa = o.img.getchannel("A")
        o.x = round(W / 2 - (W / 2 - o.x) * OL); o.y = round(box[1] + (o.y - box[1]) * OL); return o
    og.append(buyut(oge(ciz, 0.0, 0.4, 24)))
    if s.get("kontrol"):
        og.append(buyut(oge(lambda k: G.kontrol_hapi(k, ImageDraw.Draw(k), s["kontrol"], box[3] + 52), 0.5, 0.35, 8)))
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

def el_f(boy):
    """03.12 20:10: el yazısı yerine marka başlığı (Bricolage) — bütün içeriklerde aynı dil."""
    return G.BR(max(30, int(boy * 0.62)))

def el_blok(metin, boy, renk=BEYAZ, gen=W - 150, aci=4):
    """Elle yazılmış not gibi: beyaz, yumuşak gölge, hafif eğik (aci derece, + = sağa doğru yükselir)."""
    return blok(metin, el_f(boy), renk, hiza="orta", gen=gen, satir_ara=1.05)   # eğiklik yok (marka dili)

def elyazi(s):
    """İkiz yer sahnesi (Burası Türkiye #2 düzeni): ekranın ÜSTÜNDE eğik el yazısı, 0. sn'de hazır; isteğe bağlı alt satır
    (alt_t sn'de). "pop": true → büyük satır sticker gibi hafif büyüyerek oturur (Türkiye'yi gösterdiğimiz an).
    {"tip": "elyazi", "video": i, "satir": "Burası Bolivya.", "alt": "Bir de Türkiye'dekine bak.", "alt_t": 0.7, "alt_renk": "altin", "gecis": 0.12}"""
    og = []; aci = s.get("aci", 4)
    if s.get("ust_golge", 120):   # beyaz el yazısı açık renkli görüntüde (tuz gölü, kar) de okunsun: üstte yumuşak karartma
        g = Image.new("L", (1, 760)); a0 = s.get("ust_golge", 120)
        g.putdata([int(a0 * (1 - (y / 759)) ** 1.6) for y in range(760)])
        gi = Image.new("RGBA", (W, 760), (2, 10, 26, 0)); gi.putalpha(g.resize((W, 760)))
        og.append(Yaz(gi, 0, 0, -1, 0.3, 0))
    b = el_blok(s["satir"], s.get("boy", 150), aci=aci)
    y = s.get("y", 250)
    if s.get("pop"): og.append(Pop(b, W / 2, y + b.height / 2, 0.0, aci=0, patlama=False))
    else: og.append(ortala(b, y, -1, 0.3, 0))
    if s.get("alt"):
        a = el_blok(s["alt"], s.get("alt_boy", 82), ALTIN if s.get("alt_renk") == "altin" else BEYAZ, aci=aci)
        og.append(ortala(a, y + b.height - 70, s.get("alt_t", 0.6), 0.4, 10))
    return og

class Pop:
    """Sticker gibi beliren öğe: 0,6 → 1,08 → 1 ölçek, hafif eğik; isteğe bağlı kısa patlama çizgileri."""
    def __init__(self, img, cx, cy, t0, aci=-2.5, patlama=True):
        self.img, self.cx, self.cy, self.t0, self.patlama = img.rotate(aci, Image.BICUBIC, expand=True), cx, cy, t0, patlama
    def ciz(self, kare, t):
        lt = t - self.t0
        if lt <= 0: return
        if lt < 0.22: o = 0.6 + 0.48 * K.ease(lt / 0.22)
        elif lt < 0.42: o = 1.08 - 0.08 * K.ease((lt - 0.22) / 0.2)
        else: o = 1.0
        a = min(1.0, lt / 0.12)
        im = self.img if abs(o - 1) < 1e-3 else self.img.resize((max(1, int(self.img.width * o)), max(1, int(self.img.height * o))), Image.BICUBIC)
        if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        kare.alpha_composite(im, (int(self.cx - im.width / 2), int(self.cy - im.height / 2)))
        if self.patlama and 0.15 < lt < 0.75:
            p = (lt - 0.15) / 0.6; d = ImageDraw.Draw(kare); w2, h2 = self.img.width / 2, self.img.height / 2
            for kx, ky in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                for j, (dx, dy) in enumerate(((0.0, 1.0), (0.7, 0.7), (1.0, 0.0))):
                    bx, by = self.cx + kx * (w2 - 10), self.cy + ky * (h2 - 6)
                    r0, r1 = 14 + 40 * p, 34 + 52 * p
                    al = int(235 * (1 - p))
                    d.line([(bx + kx * dx * r0, by + ky * dy * r0), (bx + kx * dx * r1, by + ky * dy * r1)], fill=(255, 196, 110, al), width=6)

def ucak_ikon(boy, renk):
    im = Image.new("RGBA", (boy, boy), (0, 0, 0, 0)); d = ImageDraw.Draw(im); b = boy
    d.polygon([(0.06 * b, 0.46 * b), (0.94 * b, 0.10 * b), (0.62 * b, 0.92 * b), (0.46 * b, 0.58 * b)], fill=renk)
    d.polygon([(0.46 * b, 0.58 * b), (0.94 * b, 0.10 * b), (0.52 * b, 0.62 * b)], fill=renk[:3] + (150,))
    return im

def balon_ikon(boy, renk):
    im = Image.new("RGBA", (boy, boy), (0, 0, 0, 0)); d = ImageDraw.Draw(im); b = boy
    d.rounded_rectangle((0.06 * b, 0.10 * b, 0.94 * b, 0.74 * b), int(0.22 * b), fill=renk)
    d.polygon([(0.24 * b, 0.66 * b), (0.22 * b, 0.94 * b), (0.48 * b, 0.70 * b)], fill=renk)
    for i in range(3):
        cx = (0.32 + 0.18 * i) * b; d.ellipse((cx - 0.055 * b, 0.42 * b - 0.055 * b, cx + 0.055 * b, 0.42 * b + 0.055 * b), fill=(255, 255, 255, 255))
    return im

def eylem_hapi(sol="Arkadaşına gönder", sag="Yorumlara yaz"):
    """Tek beyaz sticker: [uçak  Arkadaşına gönder | balon  Yorumlara yaz] (Yusuf 02.12: ikisi tek çerçevede, yan yana)."""
    LACIV = (2, 16, 40, 255); fn = f("k7", 46); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ik = 50; ara = 18; pad = 38; boy_h = 128
    w1 = ik + ara + olc(d0, sol, fn); w2 = ik + ara + olc(d0, sag, fn)
    w = int(pad + w1 + 2 * pad + 4 + w2 + pad)
    im = Image.new("RGBA", (w + 40, boy_h + 50), (0, 0, 0, 0))
    g = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((24, 34, 20 + w - 4, 20 + boy_h + 14), boy_h // 2, fill=(0, 6, 20, 150))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + boy_h), boy_h // 2, fill=(255, 255, 255, 250), outline=(255, 196, 110, 255), width=5)
    x = 20 + pad; cy = 20 + boy_h / 2
    im.alpha_composite(ucak_ikon(ik, LACIV), (int(x), int(cy - ik / 2))); x += ik + ara
    yaz(im, (x, cy - 31), sol, fn, LACIV[:3], golge=False); x += olc(d0, sol, fn) + pad
    d.line([(x, cy - 34), (x, cy + 34)], fill=(2, 16, 40, 60), width=3); x += 4 + pad
    im.alpha_composite(balon_ikon(ik, (254, 140, 1, 255)), (int(x), int(cy - ik / 2))); x += ik + ara
    yaz(im, (x, cy - 31), sag, fn, LACIV[:3], golge=False)
    return im

def kapanis(s):
    """Kapanış — marka dili (03.12 20:10): üstte iki logo yan yana, ortada büyük başlık (beyaz, Bricolage) + kısa satır (turuncu),
    altta Gezio gönder bildirimi (yarı saydam koyu kutu, aşağıdan gelir); WhatsApp şeridi (whatsapp: true ise). İçerik ozel.json'dan.
    {"tip": "kapanis", "buyuk": "Tahminini yaz.", "satir": "Cevap sabit yorumda.", "not": …, "whatsapp": false}"""
    og = []
    logo = G.pil_katman(lambda im, d: G.iki_logo(im, d, cy=520))
    og.append(Yaz(*G.kirp(logo), 0.0, 0.5, 0))
    y = 700
    b = blok(s.get("buyuk", "Kaydet."), baslik_f(118), hiza="orta", gen=W - 160, satir_ara=1.05); og.append(ortala(b, y, 0.15, 0.5, 12)); y += b.height + 10
    if s.get("satir"):
        b = blok(s["satir"], baslik_f(80), ALTIN, hiza="orta", gen=W - 180, satir_ara=1.05); og.append(ortala(b, y, 0.4, 0.5, 10)); y += b.height + 10
    if s.get("whatsapp"):
        ser = G.pil_katman(lambda im, d: (d.rounded_rectangle((W / 2 - 340, 1200, W / 2 + 340, 1264), 32, fill=G.WHATSAPP + (240,)),
                                          d.text((W / 2, 1233), "Bilet ve otel linkleri WhatsApp kanalımızda", font=G.IS(33), fill=(255, 255, 255, 255), anchor="mm")))
        og.append(Yaz(*G.kirp(ser), 0.6, 0.4, 8))
    if s.get("not"): og.append(ortala(blok(s["not"], metin_f(28), (200, 206, 218), hiza="orta", gen=W - 240), max(y + 20, 1180), 1.3, 0.4, 4))
    img, x, yy = G.bildirim_pil("gonder"); og.append(Yaz(img, x, yy, s.get("hap_t", 0.85), sure=0.35, kayma=50))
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

class Anlik(Yaz):
    """Anında görünen/kaybolan öğe (sayaç kareleri için; geçişte hayalet bırakmaz)."""
    def ciz(self, kare, t):
        if self.t0 <= t < (self.t1 if self.t1 is not None else 1e9): kare.alpha_composite(self.img, (int(self.x), int(self.y)))

def liste(s):
    """05.12 (Yusuf: "artılar sahne geçmeden alt alta eklensin, para da artsın"):
    {"tip": "liste", "baslik": ["Aynı paraya:"], "kalemler": [["+ 2 kişi Tokyo", "15–23 Mart", 71810], ...],
     "ilk_t": 0.6, "ara": 1.5, "toplam_etiket": "Toplam"}"""
    og = []; y = s.get("y", 470)
    for j, sat in enumerate(s.get("baslik", [])):
        b = blok(sat, baslik_f(s.get("boy", 96)), ALTIN if j else BEYAZ, hiza="orta", gen=W - 160, satir_ara=1.05)
        og.append(ortala(b, y, -1, 0.3, 0)); y += b.height - 30
    y += 30; t = s.get("ilk_t", 0.6); ara = s.get("ara", 1.5); toplam = 0; adim = []
    fa, fb, ft = G.BR(62), G.IS(34), G.BR(64)
    for ad, alt, tutar in s["kalemler"]:
        tt_ = f"{tutar:,.0f} TL".replace(",", ".")
        def ciz(k, ad=ad, alt=alt, tt_=tt_, yy=y):
            d = ImageDraw.Draw(k)
            G.golgeli(k, (110, yy + 34), ad, fa, BEYAZ, anchor="lm", g=190, bl=8)
            d.text((112, yy + 88), alt, font=fb, fill=(225, 232, 245, 230), anchor="lm")
            G.golgeli(k, (W - 110, yy + 34), tt_, ft, ALTIN, anchor="rm", g=190, bl=8)
            d.line((110, yy + 124, W - 110, yy + 124), fill=(255, 255, 255, 70), width=2)
        og.append(oge(ciz, t, 0.45, 30)); adim.append((t, toplam, toplam + tutar)); toplam += tutar
        y += 140; t += ara
    # toplam satırı: her kalemde 0,6 sn'de sayarak artar
    ty = y + 30; et = s.get("toplam_etiket", "Toplam")
    def sayi_img(v):
        k = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
        G.golgeli(k, (110, 70), et, G.BR(58), BEYAZ, anchor="lm", g=200, bl=10)
        G.golgeli(k, (W - 110, 70), f"{v:,.0f} TL".replace(",", "."), G.BR(96), TURUNCU, anchor="rm", g=220, bl=12)
        return k
    son = None
    for (t0, a, b) in adim:
        n = 10
        for i in range(n + 1):
            v = round(a + (b - a) * (i / n) ** 0.7)
            ts = t0 + 0.2 + i * 0.06
            if son: son.t1 = ts
            son = Anlik(sayi_img(v), 0, ty, ts, 0.01, 0); og.append(son)
    return [o for o in og if o]

import binis_kart   # 09.12: iki yolcu, iki biniş kartı
import recete_kart  # 12.12: Gezio Eczanesi reçetesi
TIP = {"recete": (recete_kart.recete, 6.2, 60), "binis": (binis_kart.binis, 12.8, 70), "ikitarih": (ikitarih, 3.0, 120), "an": (an, 3.8, 40), "soru": (soru, 5.0, 120), "kanca": (kanca, 3.4, 70), "takvim": (takvim, 4.6, 120), "kart": (kart, 3.3, 30), "kapanis": (kapanis, 4.2, 95), "yer": (yer, 2.7, 45), "elyazi": (elyazi, 2.5, 30), "liste": (liste, 6.0, 110)}

def sahneler(S, gk, Sahne):
    out = []
    for s in S["sahneler"]:
        fn, sure, kar = TIP[s["tip"]]
        v = gk / f"v_{S['videolar'][s.get('video', 0)]}.mp4"
        og = fn(s)
        # 04.12 Yusuf: takip bildirimi her videoda şart değil; garip videoda/garip yerde çıkmasın. Yalnız ozel.json'da
        # "takip": true işaretli sahnede çıkar (mantıklı video, uygun an: ör. listenin son maddesi; tahmin/merak anında değil).
        if s.get("takip") and s["tip"] != "kapanis":
            img, x, yy = G.bildirim_pil("takip"); sr = s.get("sure", sure)   # hep altta, içeriğin altında (G.BILDIRIM_Y)
            og = list(og) + [Yaz(img, x, yy, 0.35, sure=0.35, kayma=50, t1=max(0.9, sr - 0.6))]
        sc = Sahne(s.get("sure", sure), v, og, karart=s.get("karart", kar), z=tuple(s.get("z", (1.0, 1.07))))
        sc.gecis = s.get("gecis")   # bu sahneye geçiş süresi (sn); 0,1 civarı = sert kesme (ortaya çıkış anı)
        out.append(sc)
    return out
