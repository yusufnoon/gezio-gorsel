"""Gezio Eczanesi reçetesi (Yusuf 12.12: "Gezio eczanesi fikrine bayıldım").
ozel.json "duzen": "cam" içinde sahne tipi "recete" (ozel_cam.TIP'e kayıtlı):
  {"tip": "recete", "video": i, "sure": 6.2, "no": "001",
   "sikayet": "Aşk acısı", "ilac": "Prag", "ilac_alt": "Çekya", "doz": "3 gece",
   "fiyat": "3.233 TL'den", "fiyat_alt": "tek yön · 21 Şubat · aktarmasız",
   "not": "Eski sevgiliyi unutmak", "not_etiket": "YAN ETKİSİ", "damga": "ONAYLANDI"}
Kâğıt reklam güvenli alanında (y 330–1215). Satırlar sırayla "yazılır", sonda damga basılır."""
from PIL import Image, ImageDraw, ImageFilter
import gezio_kimlik as G
from gezi_yazili import Yaz
from reels import W, H

TURUNCU = (254, 140, 1)
MUREKKEP = (24, 36, 74)        # koyu lacivert mürekkep
GRI = (120, 126, 140)
KAGIT = (251, 248, 241)
KIRMIZI = (214, 64, 52)
X0, X1, Y0, Y1 = 110, 970, 335, 1212
AC = -1.6   # kâğıdın hafif eğikliği (derece)

def el(s): return G.F("CaveatBrush-Regular.ttf", s)

def _kagit_katman(ciz):
    """Kâğıt koordinatlarında (0..w, 0..h) çizer, eğip tam ekran katmana yerleştirir."""
    w, h = X1 - X0, Y1 - Y0
    k = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ciz(k, 40, 40, w, h)
    k = k.rotate(AC, resample=Image.BICUBIC, expand=False)
    tam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tam.alpha_composite(k, (X0 - 40, Y0 - 40))
    bb = tam.getbbox()
    return (tam.crop(bb), bb[0], bb[1]) if bb else (None, 0, 0)

def _oge(ciz, t0, sure=0.35, kayma=10, t1=None):
    img, x, y = _kagit_katman(ciz)
    return Yaz(img, x, y, t0, sure=sure, kayma=kayma, t1=t1) if img else None

def recete(s):
    og = []
    w, h = X1 - X0, Y1 - Y0
    def zemin(k, ox, oy, w, h):
        # gölge
        g = Image.new("RGBA", k.size, (0, 0, 0, 0)); ImageDraw.Draw(g).rounded_rectangle((ox + 6, oy + 14, ox + w + 6, oy + h + 14), 18, fill=(0, 0, 0, 120))
        k.alpha_composite(g.filter(ImageFilter.GaussianBlur(16)))
        d = ImageDraw.Draw(k)
        d.rounded_rectangle((ox, oy, ox + w, oy + h), 18, fill=KAGIT + (255,))
        # başlık: artı işareti + GEZİO ECZANESİ
        cx, cy = ox + 70, oy + 72
        d.rounded_rectangle((cx - 34, cy - 34, cx + 34, cy + 34), 14, fill=TURUNCU + (255,))
        d.rectangle((cx - 7, cy - 22, cx + 7, cy + 22), fill=(255, 255, 255, 255)); d.rectangle((cx - 22, cy - 7, cx + 22, cy + 7), fill=(255, 255, 255, 255))
        d.text((ox + 122, cy - 14), "GEZİO REÇETESİ", font=G.BR(46), fill=MUREKKEP + (255,), anchor="lm")
        d.text((ox + 124, cy + 26), "Uçak bileti reçetesi", font=G.IM(24), fill=GRI + (255,), anchor="lm")
        d.text((ox + w - 34, cy - 14), f"No: {s.get('no', '001')}", font=G.IM(24), fill=GRI + (255,), anchor="rm")
        d.line((ox + 34, oy + 140, ox + w - 34, oy + 140), fill=(210, 204, 190, 255), width=3)
        # alan etiketleri ve noktalı çizgiler
        for i, (et, yy) in enumerate(SATIRLAR):
            if i == 4: et = s.get('not_etiket', et)
            d.text((ox + 40, oy + yy), et, font=G.IB(24), fill=GRI + (255,), anchor="lm")
            for x in range(ox + 40, ox + w - 40, 14): d.line((x, oy + yy + 74, x + 6, oy + yy + 74), fill=(214, 208, 196, 255), width=2)
        # imza
        d.text((ox + w - 60, oy + h - 46), "Gezio ekibi", font=el(46), fill=MUREKKEP + (230,), anchor="rm")
    og.append(_oge(zemin, 0.0, 0.45, 60))
    t = s.get("ilk", 0.6); ara = s.get("ara", 0.55)
    degerler = [
        (s["sikayet"], None, KIRMIZI, 80),
        (s["ilac"], s.get("ilac_alt"), MUREKKEP, 90),
        (s["doz"], None, MUREKKEP, 74),
        (s["fiyat"], s.get("fiyat_alt"), TURUNCU, 84),
        (s["not"], None, MUREKKEP, 62),
    ]
    for i, (v, alt, renk, boy) in enumerate(degerler):
        yy = SATIRLAR[i][1]
        def yaz(k, ox, oy, w, h, v=v, alt=alt, renk=renk, boy=boy, yy=yy):
            d = ImageDraw.Draw(k); f = el(boy)
            while d.textlength(v, font=f) > (w - 120 - (d.textlength(alt, font=G.IM(27)) + 30 if alt else 0)): f = el(f.size - 2)
            d.text((ox + 44, oy + yy + 44), v, font=f, fill=renk + (255,), anchor="lm")
            if alt:
                x2 = ox + 44 + d.textlength(v, font=f) + 22
                d.text((x2, oy + yy + 50), alt, font=G.IM(27), fill=GRI + (255,), anchor="lm")
        og.append(_oge(yaz, t + i * ara, 0.35, 0))
    if s.get("damga"):
        def damga(k, ox, oy, w, h):
            f = G.BC7(52); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); tw = d0.textlength(s["damga"], font=f)
            im = Image.new("RGBA", (int(tw + 76), 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
            d.rounded_rectangle((6, 6, im.width - 6, 104), 18, outline=TURUNCU + (235,), width=7)
            d.text((im.width / 2, 57), s["damga"], font=f, fill=TURUNCU + (235,), anchor="mm")
            im = im.rotate(9, resample=Image.BICUBIC, expand=True)
            k.alpha_composite(im, (int(ox + 36), int(oy + h - im.height + 14)))
        img, x, y = _kagit_katman(damga)
        if img: og.append(Damga(img, x, y, s.get("damga_t", t + 5 * ara + 0.3)))
    return [o for o in og if o]

# (etiket, kâğıt içi y)
SATIRLAR = [("ŞİKÂYET", 168), ("İLAÇ", 298), ("DOZ", 428), ("FİYAT", 548), ("YAN ETKİSİ", 678)]


class Damga:
    """Damga vuruluyor gibi (Yusuf 12.12): büyükten hızla küçülüp kâğıda çarpar (0,18 sn), hafif geri seker, kenarında
    kısa bir mürekkep halkası belirip söner. Ses efekti videoya sonradan eklenir (damga_ses)."""
    VURUS = 0.18
    def __init__(self, img, x, y, t0):
        self.img, self.x, self.y, self.t0 = img, x, y, t0
        self.cx, self.cy = x + img.width / 2, y + img.height / 2
    def ciz(self, kare, t):
        u = t - self.t0
        if u < 0: return
        if u < self.VURUS:
            p = u / self.VURUS; olcek = 2.3 - 1.36 * p * p; alfa = min(1, p * 2.2)
        elif u < self.VURUS + 0.14:
            q = (u - self.VURUS) / 0.14; olcek = 0.94 + 0.06 * (1 - (1 - q) ** 2); alfa = 1
        else:
            olcek, alfa = 1.0, 1
        im = self.img
        if abs(olcek - 1) > 0.004:
            im = im.resize((max(1, int(im.width * olcek)), max(1, int(im.height * olcek))), Image.BICUBIC)
        if alfa < 1:
            im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alfa)))
        kare.alpha_composite(im, (int(self.cx - im.width / 2), int(self.cy - im.height / 2)))
        # çarpma anında mürekkep halkası
        h = u - self.VURUS
        if 0 <= h < 0.3:
            r = 1 + h * 1.4; a = int(150 * (1 - h / 0.3))
            w2, h2 = int(self.img.width * r), int(self.img.height * r)
            hal = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
            ImageDraw.Draw(hal).rounded_rectangle((4, 4, w2 - 4, h2 - 4), 26, outline=TURUNCU + (a,), width=5)
            kare.alpha_composite(hal, (int(self.cx - w2 / 2), int(self.cy - h2 / 2)))
