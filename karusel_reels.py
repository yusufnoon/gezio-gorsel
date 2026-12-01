"""Karusel Reels'i (Yusuf 01.12): Ofis'e düşen her bilet fırsatı, karuselle aynı tasarımda 9:16 Reels'e dönüşür.
Sıra: 1) bilet: rota + fiyat sayarak oturur (son hali Reels kapağı)  2) gezilecek yerler (6-7, her biri ayrı sahne)
3) oteller (en fazla 5)  4) kapanış: WhatsApp kanalı + "Bunu birlikte gideceğin kişiye gönder".
Kış bölgesinde arkada hafif kar yağar, sıcak/tatil bölgesinde güneş açar (veri "efekt": kar|gunes|yok ile elle seçilir).
Geçişler yavaş, her sahne okunacak kadar uzun. Müzik varış bölgesine göre: sablon/muzik_bolge/<bölge>/ (yoksa sablon/muzik).
Fotoğraflar: sablon/is/{bilet,otel,kapanis,yer0..6}.jpg (uret.py indirir) ya da --foto <klasör>.
Çıktı: docs/<kimlik>/bilet_reel_pro.mp4 (+ .json, tarz "karusel") ve kapak.jpg (ilk ekranın son hali).
Kullanım: python karusel_reels.py <kimlik> [--foto klasör] [--kare 0.5,3,...] [--efekt kar|gunes|yok]"""
import sys, json, math, random, re, subprocess, pathlib, functools, urllib.request, wave
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageFont

KOK = pathlib.Path(__file__).parent
W, H, FPS = 1080, 1920, 30
SOL = 64
LACI = (2, 16, 40)
TURUNCU, ALTIN, TEAL, YESIL, BEYAZ = (254, 140, 1), (255, 181, 77), (14, 110, 107), (25, 179, 107), (255, 255, 255)
GECIS = 0.8                       # sahneler arası yumuşak geçiş (Yusuf: hızlı geçiş olmasın)
SURE = {"bilet": 6.4, "yer": 3.4, "otel": 6.8, "kapanis": 5.4}
UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel)"}
FONT = KOK / "sablon" / "font"

@functools.lru_cache(None)
def F(tur, boy):
    ad = {"B": "baloo-2-800.ttf", "M": "nunito-800.ttf", "N": "nunito-900-italic.ttf", "I": "InterDisplay-Bold.otf"}[tur]
    return ImageFont.truetype(str(FONT / ad), boy)

def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3
def buyuk(s): return str(s).replace("i", "İ").replace("ı", "I").upper()
def say(x):
    try: return float(str(x).replace(".", "").replace(",", "."))
    except ValueError: return 0.0
def tlf(v): return f"{v:,.0f}".replace(",", ".")

# ---------------- metin çizimi ----------------
def yazi(s, font, renk=BEYAZ, aralik=0, golge=True):
    """Tek satır, sıkı kırpılmış RGBA metin (okunsun diye yumuşak gölgeli)."""
    s = str(s); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    if aralik:
        gen = sum(d0.textlength(c, font=font) + aralik for c in s) - aralik
    else:
        gen = d0.textlength(s, font=font)
    asc, desc = font.getmetrics(); pad = 24
    img = Image.new("RGBA", (int(gen) + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
    def ciz(d, renk_):
        if aralik:
            x = pad
            for c in s: d.text((x, pad), c, font=font, fill=renk_); x += d.textlength(c, font=font) + aralik
        else: d.text((pad, pad), s, font=font, fill=renk_)
    if golge:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0)); ciz(ImageDraw.Draw(g), (0, 8, 24, 150))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(7)), (0, 3))
    ciz(ImageDraw.Draw(img), renk)
    return img, pad

class Metin:
    """Satır(lar) + parçalı renk: parcalar = [(metin, renk)]; gen aşılırsa kelime kaydırır, gerekirse küçülür."""
    def __init__(self, parcalar, tur, boy, gen=W - 2 * SOL, satir=1.05, en_az=None, aralik=0, opak=255, golge=True, hiza="sol"):
        if isinstance(parcalar, str): parcalar = [(parcalar, BEYAZ)]
        en_az = en_az or int(boy * 0.72)
        parcalar = [p if len(p) == 3 else (p[0], p[1], tur) for p in parcalar]
        while True:
            f = F(tur, boy); satirlar = self._sar(parcalar, boy, gen, aralik)
            if len(satirlar) <= (3 if boy > 60 else 4) or boy <= en_az:
                if all(self._gen(s, boy, aralik) <= gen for s in satirlar) or boy <= en_az: break
            boy -= 4
        asc, desc = f.getmetrics(); lh = int(boy * satir)
        tgen = max(self._gen(s, boy, aralik) for s in satirlar)
        self.img = Image.new("RGBA", (int(tgen) + 48, lh * (len(satirlar) - 1) + asc + desc + 48), (0, 0, 0, 0))
        for i, s in enumerate(satirlar):
            sg = self._gen(s, boy, aralik)
            x = 24 + ((tgen - sg) / 2 if hiza == "orta" else 0)
            for parca, renk, pt in s:
                pf = self._pf(pt, boy)
                im, pad = yazi(parca, pf, renk + ((opak,) if len(renk) == 3 else ()), aralik, golge)
                bx, by = int(x) - pad, i * lh + 24 - pad + (int(boy * 0.08) if pt == "I" and tur != "I" else 0)
                self._yapistir(im, bx, by)
                x += ImageDraw.Draw(Image.new("L", (1, 1))).textlength(parca, font=pf) + (aralik * len(parca) if aralik else 0)
        self.pad = 24; self.boy = boy
    def _yapistir(self, im, x, y):
        sx, sy = max(0, -x), max(0, -y)
        im = im.crop((sx, sy, im.width, im.height)); x, y = max(0, x), max(0, y)
        im = im.crop((0, 0, min(im.width, self.img.width - x), min(im.height, self.img.height - y)))
        if im.width > 0 and im.height > 0: self.img.alpha_composite(im, (x, y))
    @staticmethod
    def _pf(pt, boy): return F(pt, int(boy * 0.8)) if pt == "I" else F(pt, boy)
    @classmethod
    def _gen(cls, satir, boy, aralik):
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        return sum(d.textlength(p, font=cls._pf(pt, boy)) + (aralik * len(p) if aralik else 0) for p, _, pt in satir)
    @classmethod
    def _sar(cls, parcalar, f, gen, aralik):
        satirlar, cur = [], []
        def ekle(kelime, renk, pt):
            nonlocal cur
            deneme = cur + [(kelime, renk, pt)]
            if cur and cls._gen(cls._birles(deneme), f, aralik) > gen:
                satirlar.append(cls._birles(cur)); cur = [(kelime.lstrip(), renk, pt)]
            else: cur = deneme
        for metin, renk, pt in parcalar:
            for si, satir_ in enumerate(str(metin).split("\n")):
                if si > 0: satirlar.append(cls._birles(cur)); cur = []
                for wi, k in enumerate(re.split(r"(?<= )", satir_)):
                    if k: ekle(k, renk, pt)
        if cur: satirlar.append(cls._birles(cur))
        return [s for s in satirlar if s] or [[("", BEYAZ, "M")]]
    @staticmethod
    def _birles(parcalar):
        out = []
        for m, r, pt in parcalar:
            if out and out[-1][1] == r and out[-1][2] == pt: out[-1] = (out[-1][0] + m, r, pt)
            else: out.append((m, r, pt))
        return out

def hap(metin, tur, boy, zemin, renk=BEYAZ, px=24, py=10, aralik=0, cerceve=None):
    f = F(tur, boy); d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    gen = d0.textlength(metin, font=f) + (aralik * len(metin) if aralik else 0)
    l, u, r, a = d0.textbbox((0, 0), metin, font=f)
    h = (a - u) + 2 * py + 4; w = int(gen) + 2 * px
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=zemin, outline=cerceve, width=2 if cerceve else 0)
    x = px
    if aralik:
        for c in metin: d.text((x, py - u + 2), c, font=f, fill=renk); x += d.textlength(c, font=f) + aralik
    else: d.text((px, py - u + 2), metin, font=f, fill=renk)
    return img

def kutu(w, h, r=28, dolgu=(255, 255, 255, 26), cerceve=(255, 255, 255, 46)):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=dolgu, outline=cerceve, width=2)
    return img

def yuvarlat(img, r):
    m = Image.new("L", img.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=r, fill=255)
    out = img.convert("RGBA"); out.putalpha(m); return out

def golgeli(img, r=30, bulanik=22, koyu=150, kay=14):
    """Kartın altına yumuşak gölge (kart + gölge tek RGBA)."""
    pad = bulanik * 2
    g = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(g).rounded_rectangle((pad, pad + kay, pad + img.width, pad + img.height + kay), radius=r, fill=(0, 4, 14, koyu))
    g = g.filter(ImageFilter.GaussianBlur(bulanik)); g.alpha_composite(img, (pad, pad)); return g, pad

@functools.lru_cache(None)
def logo(tur, gen=373):
    im = Image.open(KOK / "sablon" / "logo" / f"gezio_{tur}_yatay_koyu_zemin.png").convert("RGBA")
    im = im.resize((gen, int(im.height * gen / im.width)), Image.LANCZOS)
    g = Image.new("RGBA", (im.width + 40, im.height + 40), (0, 0, 0, 0)); a = im.getchannel("A")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 110)); sh.putalpha(a.point(lambda v: v * 110 // 255))
    g.alpha_composite(sh, (20, 24)); g = g.filter(ImageFilter.GaussianBlur(7)); g.alpha_composite(im, (20, 20)); return g

def bayrak(kod, gen=60, yuk=40, klasor=None):
    if not kod: return None
    yol = (klasor or KOK / "sablon" / "is") / f"_bayrak_{kod}.png"
    try:
        if not yol.exists():
            yol.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://flagcdn.com/w160/{kod}.png", headers=UA), timeout=20).read())
        im = Image.open(yol).convert("RGB")
        r = max(gen / im.width, yuk / im.height); im = im.resize((int(im.width * r + 1), int(im.height * r + 1)), Image.LANCZOS)
        im = im.crop(((im.width - gen) // 2, (im.height - yuk) // 2, (im.width - gen) // 2 + gen, (im.height - yuk) // 2 + yuk))
        return yuvarlat(im, 6)
    except Exception as e:
        print("bayrak alınamadı:", kod, str(e)[:80]); return None

# ---------------- canlandırılan öğeler ----------------
class Oge:
    def __init__(self, img, x, y, t0=None, sure=0.5, kayma=26):
        self.img, self.x, self.y, self.t0, self.sure, self.kayma = img, int(x), int(y), t0, sure, kayma
    def ciz(self, kare, t):
        if self.t0 is None: kare.alpha_composite(self.img, (self.x, self.y)); return
        p = ease((t - self.t0) / self.sure)
        if p <= 0: return
        img = self.img
        if p < 1:
            img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * p)))
        y = self.y + int(self.kayma * (1 - p))
        if y < 0 or self.x < 0:
            sx, sy = max(0, -self.x), max(0, -y); img = img.crop((sx, sy, img.width, img.height))
            kare.alpha_composite(img, (max(0, self.x), max(0, y)))
        else: kare.alpha_composite(img, (self.x, y))

class FiyatSayac:
    """Fiyat sayarak oturur: normal fiyattan aşağı (indirim hissi) ya da normal yoksa 0'dan yukarı. Ekin (TL'den) yeri sayıyla kayar."""
    def __init__(self, x, y, bas, son, t0, t1, boy, ek_img, ek_dy):
        self.x, self.y, self.bas, self.son, self.t0, self.t1 = x, y, bas, son, t0, t1
        self.boy, self.ek, self.ek_dy, self.on = boy, ek_img, ek_dy, {}
    def deger(self, t):
        p = ease((t - self.t0) / (self.t1 - self.t0)) if t > self.t0 else 0.0
        v = self.bas + (self.son - self.bas) * p
        return self.son if p >= 1 else round(v)
    def metin_img(self, v):
        s = tlf(v)
        if s not in self.on: self.on[s] = yazi(s, F("B", self.boy), BEYAZ, aralik=-3)
        return self.on[s]
    def ciz(self, kare, t):
        im, pad = self.metin_img(self.deger(t))
        kare.alpha_composite(im, (self.x - pad, self.y - pad))
        gen = im.width - 2 * pad
        kare.alpha_composite(self.ek, (self.x + gen + 14, self.y + self.ek_dy))
    def son_gen(self):
        im, pad = self.metin_img(self.son); return im.width - 2 * pad

class Cizgi:
    """Normal fiyatın üstüne kırmızı çizgi çekilir."""
    def __init__(self, x0, x1, y, t0, sure=0.35): self.x0, self.x1, self.y, self.t0, self.sure = x0, x1, y, t0, sure
    def ciz(self, kare, t):
        p = ease((t - self.t0) / self.sure)
        if p > 0: ImageDraw.Draw(kare).line([(self.x0, self.y), (self.x0 + (self.x1 - self.x0) * p, self.y)], fill=(235, 87, 87, 255), width=6)

# ---------------- iklim efektleri ----------------
KAR_ULKE = {"FİNLANDİYA", "İSVEÇ", "NORVEÇ", "DANİMARKA", "İZLANDA", "ESTONYA", "LETONYA", "LİTVANYA", "POLONYA", "ALMANYA",
            "AVUSTURYA", "İSVİÇRE", "ÇEKYA", "ÇEK CUMHURİYETİ", "SLOVAKYA", "MACARİSTAN", "HOLLANDA", "BELÇİKA", "LÜKSEMBURG",
            "FRANSA", "İNGİLTERE", "BİRLEŞİK KRALLIK", "İRLANDA", "İSKOÇYA", "ROMANYA", "BULGARİSTAN", "SIRBİSTAN", "BOSNA-HERSEK",
            "BOSNA HERSEK", "KOSOVA", "KARADAĞ", "KUZEY MAKEDONYA", "SLOVENYA", "HIRVATİSTAN", "GÜRCİSTAN", "AZERBAYCAN", "ERMENİSTAN",
            "RUSYA", "UKRAYNA", "MOLDOVA", "BELARUS", "KANADA", "GÜNEY KORE", "ÇİN", "KAZAKİSTAN", "ÖZBEKİSTAN", "KIRGIZİSTAN", "MOĞOLİSTAN"}
GUNES_ULKE = {"TAYLAND", "ENDONEZYA", "MALEZYA", "SİNGAPUR", "VİETNAM", "FİLİPİNLER", "MALDİVLER", "SRİ LANKA", "HİNDİSTAN",
              "BAE", "BİRLEŞİK ARAP EMİRLİKLERİ", "KATAR", "UMMAN", "BAHREYN", "SUUDİ ARABİSTAN", "MISIR", "ÜRDÜN", "FAS", "TUNUS",
              "MEKSİKA", "KÜBA", "DOMİNİK CUMHURİYETİ", "JAMAİKA", "TANZANYA", "KENYA", "MAURİTİUS", "SEYŞELLER", "BREZİLYA",
              "KOLOMBİYA", "KOSTA RİKA", "PANAMA", "KAMBOÇYA", "LAOS", "MYANMAR", "BANGLADEŞ", "NEPAL", "ZANZİBAR", "CAPE VERDE",
              "GÜNEY AFRİKA", "AVUSTRALYA", "YENİ ZELANDA", "ARJANTİN", "ŞİLİ", "PERU", "EKVADOR", "MADAGASKAR", "ETİYOPYA"}
AKDENIZ = {"YUNANİSTAN", "İSPANYA", "İTALYA", "PORTEKİZ", "KIBRIS", "KKTC", "MALTA", "TÜRKİYE", "ARNAVUTLUK", "İSRAİL", "LÜBNAN", "HIRVATİSTAN", "KARADAĞ"}

AY_ADLARI = ["oca", "şub", "mar", "nis", "may", "haz", "tem", "ağu", "eyl", "eki", "kas", "ara"]
def ucus_ayi(V):
    m = re.search(r"\d{4}-(\d{2})-\d{2}$", str(V.get("kimlik", "")))
    if m: return int(m.group(1))
    metin = " ".join([str(V.get("ucus", ""))] + [str(t.get("tarih", "")) for t in (V.get("tarihler") or [])]).lower()
    m = re.search(r"\d{1,2}\s+(" + "|".join(AY_ADLARI) + ")", metin)
    return AY_ADLARI.index(m.group(1)) + 1 if m else None

def efekt_sec(V):
    e = str(V.get("efekt") or "").lower()
    if e in ("kar", "gunes", "güneş", "yok"): return {"güneş": "gunes"}.get(e, e)
    ulke, ay = buyuk(V.get("ulke", "")).strip(), ucus_ayi(V)
    kis = ay in (11, 12, 1, 2, 3) if ay else False
    yaz = ay in (5, 6, 7, 8, 9, 10) if ay else False
    if ulke in GUNES_ULKE: return "gunes"
    if ulke in KAR_ULKE and kis: return "kar"
    if (ulke in AKDENIZ or ulke in KAR_ULKE) and yaz: return "gunes"
    return "yok"

class Kar:
    """Arkada hafif kar: üç derinlikte yumuşak taneler, hep aynı tohum (her render aynı)."""
    def __init__(self):
        r = random.Random(11); self.taneler = []
        self.sprite = {}
        for boy in range(2, 15):
            s = boy * 4 + 6; im = Image.new("L", (s, s), 0)
            ImageDraw.Draw(im).ellipse((s / 2 - boy, s / 2 - boy, s / 2 + boy, s / 2 + boy), fill=255)
            self.sprite[boy] = im.filter(ImageFilter.GaussianBlur(max(1, boy * 0.45)))
        for _ in range(95):
            kat = r.choices([0, 1, 2], [55, 30, 10])[0]
            boy = [r.randint(2, 4), r.randint(4, 7), r.randint(9, 14)][kat]
            self.taneler.append(dict(x=r.uniform(0, W), y=r.uniform(0, H), boy=boy, hiz=[55, 95, 150][kat] * r.uniform(0.8, 1.2),
                                     sal=r.uniform(12, 40), f=r.uniform(0.3, 0.8), faz=r.uniform(0, 6.28), a=[150, 200, 120][kat]))
        self.beyaz = Image.new("RGB", (70, 70), (255, 255, 255))
    def uygula(self, rgb, T, t_sahne):
        for k in self.taneler:
            y = (k["y"] + k["hiz"] * T) % (H + 80) - 40
            x = (k["x"] + k["sal"] * math.sin(T * k["f"] + k["faz"])) % W
            m = self.sprite[k["boy"]]
            if k["a"] < 255: m = m.point(lambda v, a=k["a"]: v * a // 255)
            rgb.paste(self.beyaz.crop((0, 0, m.width, m.height)), (int(x - m.width / 2), int(y - m.height / 2)), m)
        return rgb

class Gunes:
    """Sıcak bölge: sağ üstten güneş ışığı açılır (her sahnenin başında hafifçe parlar), ışık hüzmeleri ve yükselen sıcak zerreler."""
    def __init__(self):
        import numpy as np
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype("float32")
        cx, cy = W * 0.86 / 4, H * 0.06 / 4
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / (1250 / 4)
        isik = np.clip(1 - d, 0, 1) ** 1.8
        aci = np.arctan2(yy - cy, xx - cx)
        def huzme(faz):
            h = (0.5 + 0.5 * np.cos(aci * 9 + faz)) ** 6 * np.clip(1 - d * 0.9, 0, 1) ** 1.2
            g = np.clip(isik * 0.85 + h * 0.35, 0, 1)
            arr = np.stack([g * 255, g * 196, g * 118], -1).astype("uint8")
            return Image.fromarray(arr, "RGB").resize((W, H), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
        self.A, self.B = huzme(0.0), huzme(1.6)
        self.siyah = Image.new("RGB", (W, H), (0, 0, 0))
        r = random.Random(5)
        self.zerre = [dict(x=r.uniform(0, W), y=r.uniform(0, H), boy=r.randint(2, 6), hiz=r.uniform(18, 45), f=r.uniform(0.2, 0.6),
                           faz=r.uniform(0, 6.28)) for _ in range(28)]
        self.sprite = {}
        for boy in range(2, 7):
            s = boy * 6; im = Image.new("L", (s, s), 0); ImageDraw.Draw(im).ellipse((s / 2 - boy, s / 2 - boy, s / 2 + boy, s / 2 + boy), fill=150)
            self.sprite[boy] = im.filter(ImageFilter.GaussianBlur(boy * 0.7))
        self.sicak = Image.new("RGB", (40, 40), (255, 214, 150))
    def uygula(self, rgb, T, t_sahne):
        acil = 0.45 + 0.55 * ease(t_sahne / 1.6)          # "güneş açar gibi": sahne başında ışık yükselir
        s = max(0.0, min(1.0, acil * (0.62 + 0.06 * math.sin(T * 1.3))))
        g = Image.blend(self.A, self.B, 0.5 + 0.5 * math.sin(T * 0.6))
        rgb = ImageChops.screen(rgb, Image.blend(self.siyah, g, s))
        for z in self.zerre:
            y = (z["y"] - z["hiz"] * T) % (H + 40) - 20
            x = (z["x"] + 18 * math.sin(T * z["f"] + z["faz"])) % W
            m = self.sprite[z["boy"]]; rgb.paste(self.sicak.crop((0, 0, m.width, m.height)), (int(x), int(y)), m)
        return rgb

# ---------------- bölgeye göre müzik ----------------
BOLGE = {
    "asya": {"TAYLAND", "ENDONEZYA", "MALEZYA", "SİNGAPUR", "VİETNAM", "FİLİPİNLER", "JAPONYA", "GÜNEY KORE", "ÇİN", "TAYVAN",
             "HİNDİSTAN", "SRİ LANKA", "MALDİVLER", "KAMBOÇYA", "NEPAL", "HONG KONG"},
    "kuzey": {"FİNLANDİYA", "İSVEÇ", "NORVEÇ", "DANİMARKA", "İZLANDA", "ESTONYA", "LETONYA", "LİTVANYA"},
    "orta_avrupa": {"ALMANYA", "AVUSTURYA", "İSVİÇRE", "ÇEKYA", "MACARİSTAN", "POLONYA", "HOLLANDA", "BELÇİKA", "İNGİLTERE",
                    "BİRLEŞİK KRALLIK", "İRLANDA", "FRANSA", "LÜKSEMBURG", "SLOVAKYA", "SLOVENYA"},
    "akdeniz": {"İTALYA", "İSPANYA", "PORTEKİZ", "YUNANİSTAN", "MALTA", "KIBRIS", "HIRVATİSTAN", "KARADAĞ", "ARNAVUTLUK"},
    "orta_dogu": {"BAE", "BİRLEŞİK ARAP EMİRLİKLERİ", "KATAR", "UMMAN", "MISIR", "ÜRDÜN", "FAS", "TUNUS", "SUUDİ ARABİSTAN",
                  "AZERBAYCAN", "ÖZBEKİSTAN", "LÜBNAN"},
    "tropik": {"MEKSİKA", "KÜBA", "DOMİNİK CUMHURİYETİ", "BREZİLYA", "KOLOMBİYA", "TANZANYA", "KENYA", "MAURİTİUS", "SEYŞELLER",
               "ZANZİBAR", "KOSTA RİKA", "JAMAİKA"},
}
def bolge_bul(V):
    if V.get("muzik_bolge"): return V["muzik_bolge"]
    u = buyuk(V.get("ulke", "")).strip()
    return next((b for b, s in BOLGE.items() if u in s), "genel")

# Bölge klasörü (sablon/muzik_bolge/<bölge>/) henüz boşsa mevcut kütüphaneden bölgeye en yakın parçalar
YEDEK_MUZIK = {   # 01.12: Yusuf "hafif hareketli, heyecan veren" istedi; bölgesel parçalar gelene kadar en yakın hareketliler
    "asya": ["muzik/02-chill-upbeat-summer.mp3", "muzik/03-lofi-upbeat-clouds.mp3"],
    "kuzey": ["muzik/05-upbeat-folk.mp3", "muzik/08-upbeat-indie-rock.mp3"],
    "orta_avrupa": ["muzik/05-upbeat-folk.mp3", "muzik/04-sunny-travel-diary.mp3"],
    "akdeniz": ["muzik/04-sunny-travel-diary.mp3", "muzik/07-happy-upbeat.mp3"],
    "orta_dogu": ["muzik/06-atlasaudio-travel.mp3", "muzik/01-atlasaudio-travel-video.mp3"],
    "tropik": ["muzik/02-chill-upbeat-summer.mp3", "muzik/07-happy-upbeat.mp3"],
}

def muzik_sec(V, kimlik):
    sec = V.get("muzik")
    if sec:
        for p in (KOK / "sablon").rglob(sec):
            return p
    b = bolge_bul(V)
    yedek = [KOK / "sablon" / x for x in YEDEK_MUZIK.get(b, []) if (KOK / "sablon" / x).exists()]
    if yedek and not any((KOK / "sablon" / "muzik_bolge" / b).glob("*.mp3")):
        return yedek[sum(map(ord, kimlik)) % len(yedek)]
    for klasor in ([KOK / "sablon" / "muzik_bolge" / b] if b != "genel" else []) + [KOK / "sablon" / "muzik"]:
        parcalar = sorted(p for p in klasor.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav")) if klasor.exists() else []
        if parcalar:
            # ülke adı dosya adında geçiyorsa (ör. japonya-koto) onu tercih et; başka ülkeye ait parçaları ele
            ulke = _ascii(V.get("ulke") or "")
            uyan = [p for p in parcalar if ulke and ulke in p.stem]
            ULKELER = ("endonezya", "japonya", "yunanistan", "italya", "ispanya", "tayland", "fas", "misir")
            genel = [p for p in parcalar if not any(u in p.stem for u in ULKELER)]
            havuz = uyan or genel or parcalar
            return havuz[sum(map(ord, kimlik)) % len(havuz)]
    return None

def _ascii(t):
    t = str(t).lower()
    for a, b in zip("çğıöşüâî", "cgiosuai"): t = t.replace(a, b)
    return re.sub(r"[^a-z]", "", t)

# ---------------- arka planlar ----------------
def kapla(foto, w, h, pay=1.10):
    r = max(w * pay / foto.width, h * pay / foto.height)
    return foto.resize((int(foto.width * r + 1), int(foto.height * r + 1)), Image.LANCZOS)

def kenburns(bf, p, w, h, z0=1.0, z1=1.08, yon=1):
    """bf: kapla() ile w×h'yi pay kadar aşan foto. p: 0..1. Yavaş yakınlaşma + hafif yana kayma."""
    z = z0 + (z1 - z0) * p
    kw, kh = bf.width / (1.10 * z), bf.height / (1.10 * z)
    oran = w / h
    if kw / kh > oran: kw = kh * oran
    else: kh = kw / oran
    sx, sy = bf.width - kw, bf.height - kh
    x = sx * (0.5 + 0.4 * (p - 0.5) * yon); y = sy * 0.5
    return bf.crop((int(x), int(y), int(x + kw), int(y + kh))).resize((w, h), Image.BILINEAR)

def dikey_golge(duraklar, gen=W, yuk=H):
    """duraklar: [(y_oran, alfa)] → lacivert karartma katmanı."""
    g = Image.new("L", (1, yuk))
    for y in range(yuk):
        o = y / yuk
        for (o0, a0), (o1, a1) in zip(duraklar, duraklar[1:]):
            if o0 <= o <= o1:
                a = a0 + (a1 - a0) * ((o - o0) / max(1e-6, o1 - o0)); g.putpixel((0, y), int(255 * a)); break
    k = Image.new("RGBA", (gen, yuk), LACI + (0,)); k.putalpha(g.resize((gen, yuk))); return k

# ---------------- sahneler ----------------
class Sahne:
    def __init__(self, ad, sure, arka, katmanlar=(), ogeler=(), efekt=True):
        self.ad, self.sure, self.arka, self.katmanlar, self.ogeler, self.efekt = ad, sure, arka, list(katmanlar), list(ogeler), efekt
    def kare(self, t, T, efekt, cikis=0.0):
        rgb = self.arka(min(1.0, t / self.sure))
        if efekt and self.efekt: rgb = efekt.uygula(rgb, T, t)
        k = rgb.convert("RGBA")
        for kat in self.katmanlar: k.alpha_composite(kat[0], kat[1]) if isinstance(kat, tuple) else k.alpha_composite(kat)
        yazilar(k, self.ogeler, t, cikis)
        return k.convert("RGB")

def ust_bar(logo_tur, kick, kick_zemin, t0=None):
    lg = logo(logo_tur); og = [Oge(lg, SOL - 20, 150 - 20, t0)]
    if kick:
        k = hap(kick, "N", 34, kick_zemin, px=28, py=10)
        og.append(Oge(k, W - SOL - k.width, 150 + (lg.height - 40 - k.height) // 2, t0))
    return og

class OgePop(Oge):
    """Büyüyerek yerine oturur (hafif taşma): vize rozeti, indirim hapı, sıra numarası."""
    def ciz(self, kare, t):
        p = (t - self.t0) / self.sure
        if p <= 0: return
        if p >= 1: kare.alpha_composite(self.img, (self.x, self.y)); return
        c = 1.9; q = p - 1; s = 1 + (c + 1) * q ** 3 + c * q ** 2      # geri sekme
        s = 0.35 + 0.65 * s
        w, h = max(1, int(self.img.width * s)), max(1, int(self.img.height * s))
        img = self.img.resize((w, h), Image.BILINEAR)
        a = min(1.0, p * 2.5); img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
        x, y = self.x + (self.img.width - w) // 2, self.y + (self.img.height - h) // 2
        if x >= 0 and y >= 0: kare.alpha_composite(img, (x, y))

class OgeKay(Oge):
    """Yandan kayarak gelir (yön: +1 sağdan, -1 soldan)."""
    def __init__(self, img, x, y, t0, sure=0.55, mesafe=70, yon=1):
        super().__init__(img, x, y, t0, sure, 0); self.mesafe, self.yon = mesafe, yon
    def ciz(self, kare, t):
        p = ease((t - self.t0) / self.sure)
        if p <= 0: return
        img = self.img
        if p < 1: img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * p)))
        x = self.x + int(self.mesafe * self.yon * (1 - p))
        if x < 0: img = img.crop((-x, 0, img.width, img.height)); x = 0
        kare.alpha_composite(img, (x, self.y))

def bilgi_kutusu(etiket, satirlar, gen, altin_son=False, boy=27):
    """Karuseldeki .chip: başlık (FİYATLAR, UÇUŞ, BAGAJ, VİZE) + 1–4 satır."""
    ic = Image.new("RGBA", (gen - 44, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(ic); y = 0
    d.text((0, 0), etiket, font=F("M", int(boy * 0.78)), fill=(255, 255, 255, 180), spacing=0); y = int(boy * 1.2)
    for i, s_ in enumerate([x for x in satirlar if x][:4]):
        renk = ALTIN if (altin_son and i == len(satirlar) - 1) else BEYAZ
        parca = []
        for j, pc in enumerate(str(s_).split("→")):   # ok işareti Nunito'da yok: Inter ile
            if j: parca.append(("→", renk, "I"))
            if pc: parca.append((pc, renk))
        m = Metin(parca or [("", renk)], "M", boy, gen=gen - 44, golge=False, en_az=int(boy * 0.8), satir=1.25).img
        ic.alpha_composite(m.crop((24, 0, min(m.width, ic.width + 24), m.height)), (0, y - 24))
        y += m.height - 48 + 4
    return ic.crop((0, 0, ic.width, y + 4))

def kutu_izgara(kutular, gen=W - 2 * SOL, ara=14, sutun=2, boy=27):
    """Bilgi kutuları (iki ya da tek sütun); satırdaki kutular aynı boyda. Dönüş: [(img, x, y)], toplam yükseklik."""
    kol = (gen - ara) // 2 if sutun == 2 else gen; out = []; y = 0
    ic = [bilgi_kutusu(e, s_, kol, a, boy) for e, s_, a in kutular]
    for r in range(0, len(ic), sutun):
        cift = ic[r:r + sutun]; tek = len(cift) == 1
        h = max(c.height for c in cift) + 32
        for j, c in enumerate(cift):
            w = gen if tek else kol
            k = kutu(w, h, 24, (255, 255, 255, 31), (255, 255, 255, 46)); k.alpha_composite(c, (22, 16))
            out.append((k, j * (kol + ara), y))
        y += h + ara
    return out, y - ara

def kanca_metni(V, ind):
    """İlk saniyenin cümlesi. Hazırlık "kanca" yazdıysa o; yoksa veriden: indirim varsa indirim, yoksa soru (fiyat sayarak cevaplar)."""
    if V.get("kanca"): return [(str(V["kanca"]), BEYAZ)]
    ya = V.get("varisYa") or (V.get("varis", "") + "'ya")
    yon = "gidiş-dönüş" if "dönüş" in str(V.get("yon", "")).lower() else "tek yön"
    if ind >= 45: return [(f"{ya} ", BEYAZ), ("yarı fiyatına.", ALTIN)]
    if ind >= 15: return [(f"{ya} ", BEYAZ), ("fiyat düştü.", ALTIN)]   # ilk ekranda yüzde yok (Yusuf 01.12)
    return [(f"{ya} {yon} ", BEYAZ), ("kaça?", ALTIN)]

def bilgi_kutulari(V):
    TL = [t for t in (V.get("tarihler") or []) if t.get("tarih")]
    kutular = []
    fy = [f"Skyscanner'da {V['sky']} TL" if V.get("sky") else "", f"Aviasales'te {V['avia']} TL" if V.get("avia") else ""]
    if any(fy): kutular.append(("FİYATLAR", fy, False))
    if len(TL) > 1:
        ucus = [f"{t['tarih']} · {t.get('fiyat') or V.get('fiyat')} TL" for t in TL[:3]] + ([f"+{len(TL) - 3} tarih daha"] if len(TL) > 3 else [])
        kutular.append(("UÇUŞ TARİHLERİ", ucus, False))
    else:
        u = [x_ for x_ in str(V.get("ucus", "")).split("\n") if x_][:2]
        if V.get("donus"): u.append(f"Dönüş: {V['donus']}")
        if u: kutular.append(("UÇUŞ", u, bool(V.get("donus"))))
    if V.get("bagaj"): kutular.append(("BAGAJ", str(V["bagaj"]).split("\n")[:3], False))
    if V.get("vize"): kutular.append(("VİZE", str(V["vize"]).split("\n")[:3], False))
    return kutular

def video_arka(V, fk, sure, ton=None):
    """İlk ekranın arkası için gerçek video (Yusuf 01.12): K JSON "reels_video" (Pixabay video ID). Kareler diske JPEG
    olarak açılır (döngü sonu ve kapak 0. kareyi tekrar okuyabilsin). Yoksa/inemezse None → fotoğraf."""
    import os
    vid = V.get("reels_video") or ((V.get("reels_bilet") or {}).get("videolar") or {}).get("kanca")
    key = os.environ.get("PIXABAY_KEY", "")
    hedef = fk / "_vid"; hazir = sorted(hedef.glob("*.jpg")) if hedef.exists() else []
    if hazir and (hedef / "id.txt").exists() and (hedef / "id.txt").read_text().strip() == f"{vid}|{bool(ton)}": return hazir
    if not vid or not key: return None
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?key={key}&id={int(vid)}", headers=UA), timeout=30))
        hit = (d.get("hits") or [{}])[0]; v = hit.get("videos", {})
        # Yusuf 01.12: "asla yanlış şehir seçilmemeli" → videonun etiketlerinde/adresinde varış şehri geçmeli, yoksa fotoğraf kullanılır
        katla = lambda x: str(x).lower().translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
        genel = {"city", "skyline", "night", "aerial", "view", "old", "town", "beach", "sunset", "drone", "travel", "winter", "summer",
                 "the", "of", "and", "street", "landmark", "panorama", "cityscape", "downtown", "center", "harbor", "harbour"}
        anahtar = {katla(V.get("varis", ""))} | {w for w in re.findall(r"[a-z]+", katla(V.get("video_sehir") or (V.get("foto") or {}).get("bilet", ""))) if w not in genel and len(w) > 2}
        anahtar |= {katla(x) for x in (V.get("video_anahtar") or [])}
        metin = katla(hit.get("tags", "")) + " " + katla(hit.get("pageURL", ""))
        if not any(a_ and a_ in metin for a_ in anahtar):
            print("video şehirle eşleşmedi, fotoğraf kullanılacak:", vid, hit.get("tags"), "| aranan:", anahtar); return None
        if max(v.get("large", {}).get("height", 0), v.get("medium", {}).get("height", 0)) < 1080:
            print("video HD değil, fotoğraf kullanılacak:", vid); return None
        sec = next((v[k] for k in ("large", "medium") if v.get(k, {}).get("url") and v[k].get("height", 0) >= 1080), None) \
            or next((v[k] for k in ("large", "medium", "small") if v.get(k, {}).get("url")), None)
        if not sec: return None
        ham = fk / "_vid_ham.mp4"
        ham.write_bytes(urllib.request.urlopen(urllib.request.Request(sec["url"], headers=UA), timeout=120).read())
        hedef.mkdir(parents=True, exist_ok=True)
        for f_ in hedef.glob("*.jpg"): f_.unlink()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "0.3", "-i", str(ham), "-t", f"{sure + 0.2:.2f}",
                        "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}" + (f",{ton}" if ton else ""), "-q:v", "3",
                        str(hedef / "%04d.jpg")], check=True)
        ham.unlink(missing_ok=True); (hedef / "id.txt").write_text(f"{vid}|{bool(ton)}")
        k = sorted(hedef.glob("*.jpg")); print("ilk ekran videosu:", vid, len(k), "kare"); return k or None
    except Exception as e:
        print("video alınamadı:", vid, str(e)[:120]); return None

def bilet_sahnesi(V, fotolar, klasor, kutulu=True):
    bf = kapla(fotolar["bilet"], W, H)
    sure_ = SURE["bilet"] if kutulu else 4.8
    vk = video_arka(V, klasor, sure_ + 1.0)
    if vk:
        arka = lambda p, vk=vk: Image.open(vk[min(len(vk) - 1, int(p * sure_ * FPS))]).convert("RGB")
    else:
        arka = lambda p: kenburns(bf, p, W, H, 1.0, 1.07)
    shade = dikey_golge([(0, .55), (.11, 0), (.22, .12), (.36, .78), (.52, .94), (1, 1)])
    og = ust_bar("bilet", None, None)
    kick = hap(buyuk(str(V.get("rozet") or "FIRSAT")), "N", 34, TURUNCU, px=28, py=10)
    lgh = logo("bilet").height - 40
    og.append(OgePop(kick, W - SOL - kick.width, 150 + (lgh - kick.height) // 2, 0.5, 0.55))
    fs, ns = say(V.get("fiyat")), say(V.get("normal"))
    ind = round((1 - fs / ns) * 100) if ns > fs > 0 else 0
    TL = [t for t in (V.get("tarihler") or []) if t.get("tarih")]
    vz = str(V.get("vize", "")).lower()
    vizesiz = "KİMLİKLE" if "kimlik" in vz else (("VİZESİZ" if (V.get("vizesiz") is True or re.search(r"vizesiz|gerekmez|gerekmiyor|vize yok", vz))
              else ("KAPIDA VİZE" if re.search(r"kapıda|varışta", vz) else ("E-VİZE" if re.search(r"e-vize|evize|elektronik", vz) else ""))) if V.get("vizesiz") is not False else "")
    # parçalar
    kanca = Metin(kanca_metni(V, ind), "B", 96, satir=1.0)
    ulke = Image.new("RGBA", (W - 2 * SOL, 60), (0, 0, 0, 0)); x = 0
    b = bayrak(V.get("bayrak"), klasor=klasor)
    if b: ulke.alpha_composite(b, (0, 10)); x = 76
    u_img, pad = yazi(buyuk(V.get("ulke", "")), F("M", 30), BEYAZ, aralik=6)
    ulke.alpha_composite(u_img.crop((pad - 2, pad - 6, u_img.width - pad + 2, pad + 44)), (x, 12)); x += u_img.width - 2 * pad + 20
    vz_hap = hap(vizesiz, "N", 30, YESIL, px=18, py=7) if vizesiz else None
    rota_p = [(f"{V.get('kalkis', '')} ", BEYAZ), ("→ ", ALTIN, "I"), (V.get("varis", ""), BEYAZ)]
    rota = Metin(rota_p, "B", 84, satir=1.0, gen=5000)
    if rota.img.width - 48 > W - 2 * SOL:
        boy = int(84 * (W - 2 * SOL) / (rota.img.width - 48)); rota = Metin(rota_p, "B", max(boy, 60), satir=1.0, gen=5000)
    aktarma = str(V.get("aktarma", "")).split("·")[0].strip()
    meta = Metin(" · ".join(x_ for x_ in [V.get("yon", ""), aktarma, V.get("havayolu", "")] if x_), "M", 32, opak=235)
    pboy = 180 if fs < 100000 else 156
    ek = Metin([("TL'den", BEYAZ)], "N", 50).img
    if len(TL) > 1: ek = Metin([("TL'den\n", BEYAZ), ("başlayan fiyatlarla", ALTIN)], "N", 32, satir=1.05).img
    # bilgi kutuları (karuseldeki gibi): FİYATLAR · UÇUŞ · BAGAJ · VİZE — "iki" düzeninde ikinci ekranda
    kutular = bilgi_kutulari(V) if kutulu else []
    izgara, izg_h = kutu_izgara(kutular) if kutular else ([], 0)
    normal_h = 60 if ns > fs else 0
    blok_h = (kanca.img.height - 48 + 26) + 74 + (rota.img.height - 48) + (meta.img.height - 48 + 18) + normal_h + int(pboy * 0.82) + 34 + izg_h
    y = (1620 if kutulu else 1560) - blok_h
    # karartma yazı bloğunun başladığı yerden başlar: üstteki video/fotoğraf mümkün olduğunca açık kalsın
    o = y / H
    shade = dikey_golge([(0, .5), (.09, 0), (max(.12, o - .14), .06), (o + .02, .70), (min(.97, o + .16), .9), (1, .96)])
    # ilk kare boş olmasın: kanca ve fiyat sayacı 0. saniyeden ekranda, gerisi sırayla hareketli gelir
    og.append(KancaOge(kanca.img, SOL - 24, y - 24))
    y += kanca.img.height - 48 + 26
    og.append(OgeKay(ulke, SOL, y, 0.35, 0.5, 60, -1))
    if vz_hap: og.append(OgePop(vz_hap, SOL + x, y + (60 - vz_hap.height) // 2, 1.05, 0.55))
    y += 74
    og.append(OgeKay(rota.img, SOL - 24, y - 24, 0.2, 0.5, 80, -1)); y += rota.img.height - 48
    og.append(Oge(meta.img, SOL - 24, y - 24 + 4, 0.55, 0.45, 16)); y += meta.img.height - 48 + 18
    if ns > fs:
        n1 = Metin("Normalde aynı rota", "M", 30, opak=225).img
        n2 = Metin(f"~{tlf(ns)} TL", "B", 40, opak=225).img
        x2 = SOL + n1.width - 48 + 14
        og += [Oge(n1, SOL - 24, y - 24 + 8, 1.75, 0.4, 10), Oge(n2, x2 - 24, y - 24, 1.8, 0.4, 10),
               Cizgi(x2 - 4, x2 + n2.width - 48 + 4, y + 26, 2.2)]
        if ind >= 10:
            hp = hap(f"%{ind} daha ucuz", "N", 30, TURUNCU, px=18, py=7)
            og.append(OgePop(hp, x2 + n2.width - 48 + 18, y - 2, 2.45, 0.55))
        y += normal_h
    bas = ns if ns > fs else 0
    og.append(FiyatSayac(SOL, y - int(pboy * 0.18), bas, fs, 0.1, 1.75, pboy, ek, int(pboy * 0.40) - (10 if len(TL) > 1 else 0)))
    y += int(pboy * 0.82) + 34
    for i, (img, dx, dy) in enumerate(izgara):
        og.append(Oge(img, SOL + dx, y + dy, 2.0 + i * 0.22, 0.5, 34))
    return Sahne("bilet", sure_, arka, [shade], og)

AY_TAM = {"Oca": "Ocak", "Şub": "Şubat", "Mar": "Mart", "Nis": "Nisan", "May": "Mayıs", "Haz": "Haziran", "Tem": "Temmuz",
          "Ağu": "Ağustos", "Eyl": "Eylül", "Eki": "Ekim", "Kas": "Kasım", "Ara": "Aralık"}
def tarih_satiri(V):
    """İlk ekrandaki tarih: çok tarihse "12, 14, 19 Aralık", tek tarihse "17 Ocak", dönüş varsa "· dönüş 24 Ocak"."""
    TL = [str(t.get("tarih", "")).strip() for t in (V.get("tarihler") or []) if t.get("tarih")]
    if len(TL) > 1:
        m = [re.match(r"^(\d{1,2})\s+(\w{3})$", t) for t in TL]
        if all(m) and len({x.group(2) for x in m}) == 1:
            return ", ".join(x.group(1) for x in m[:5]) + " " + AY_TAM.get(m[0].group(2), m[0].group(2))
        return " · ".join(TL[:4])
    ilk = str(V.get("ucus", "")).split("\n")[0].split("·")[0].split(",")[0].strip()
    if not ilk and TL: ilk = TL[0]
    # tek yön biletin önerilen dönüşü ilk ekranda yazılmaz (TEK YÖN hapıyla çelişmesin); ikinci ekrandaki UÇUŞ kutusunda var
    d = str(V.get("donus", "")).split("·")[0].strip() if "dönüş" in str(V.get("yon", "")).lower() else ""
    return ilk + (f"  ·  dönüş {d}" if d else "")

def bilet_sahnesi_b(V, fotolar, klasor):
    """B düzeni (Yusuf 01.12 seçimi): ilk ekranda az yazı. Kanca · büyük bayrak + ülke + vize · rota · büyük TEK YÖN / AKTARMASIZ ·
    fiyat (sayarak) · tarih. Yüzde hapı yok. Bilgi kutuları sonraki ekranda (bilgi_sahnesi)."""
    sure_ = 5.0
    bf = kapla(fotolar["bilet"], W, H)
    vk = video_arka(V, klasor, sure_ + 1.0)
    arka = (lambda p, vk=vk: Image.open(vk[min(len(vk) - 1, int(p * sure_ * FPS))]).convert("RGB")) if vk else (lambda p: kenburns(bf, p, W, H, 1.0, 1.07))
    og = ust_bar("bilet", None, None)
    kick = hap(buyuk(str(V.get("rozet") or "FIRSAT")), "N", 34, TURUNCU, px=28, py=10)
    lgh = logo("bilet").height - 40
    og.append(OgePop(kick, W - SOL - kick.width, 150 + (lgh - kick.height) // 2, 0.5, 0.55))
    fs, ns = say(V.get("fiyat")), say(V.get("normal"))
    ind = round((1 - fs / ns) * 100) if ns > fs > 0 else 0
    TL = [t for t in (V.get("tarihler") or []) if t.get("tarih")]
    vz = str(V.get("vize", "")).lower()
    vizesiz = "KİMLİKLE" if "kimlik" in vz else (("VİZESİZ" if (V.get("vizesiz") is True or re.search(r"vizesiz|gerekmez|gerekmiyor|vize yok", vz))
              else ("KAPIDA VİZE" if re.search(r"kapıda|varışta", vz) else ("E-VİZE" if re.search(r"e-vize|evize|elektronik", vz) else ""))) if V.get("vizesiz") is not False else "")
    kanca = Metin(kanca_metni(V, ind), "B", 96, satir=1.0)
    # büyük bayrak + ülke adı (merak uyandıran kısım)
    b = bayrak(V.get("bayrak"), 132, 88, klasor=klasor)
    u_img, pad = yazi(buyuk(V.get("ulke", "")), F("M", 44), BEYAZ, aralik=7)
    u_img = u_img.crop((pad - 4, pad - 8, u_img.width - pad + 4, pad + 62))
    vz_hap = hap(vizesiz, "N", 36, YESIL, px=22, py=9) if vizesiz else None
    rota_p = [(f"{V.get('kalkis', '')} ", BEYAZ), ("→ ", ALTIN, "I"), (V.get("varis", ""), BEYAZ)]
    rota = Metin(rota_p, "B", 88, satir=1.0, gen=5000)
    if rota.img.width - 48 > W - 2 * SOL:
        boy = int(88 * (W - 2 * SOL) / (rota.img.width - 48)); rota = Metin(rota_p, "B", max(boy, 60), satir=1.0, gen=5000)
    # yön ve aktarma: büyük haplar (Yusuf: çok önemli)
    gd = "dönüş" in str(V.get("yon", "")).lower()
    akt = str(V.get("aktarma", "")).split("·")[0].strip() or ("aktarmasız" if "direkt" in str(V.get("ucus", "")).lower() else "")
    h1 = hap("GİDİŞ-DÖNÜŞ" if gd else "TEK YÖN", "N", 38, (255, 255, 255, 255), LACI, px=24, py=10)
    h2 = hap(buyuk(akt), "N", 38, YESIL if "aktarmasız" in akt.lower() or "direkt" in akt.lower() else TEAL, px=24, py=10) if akt else None
    hy = Metin(str(V.get("havayolu", "")), "M", 32, opak=225) if V.get("havayolu") else None
    pboy = 180 if fs < 100000 else 156
    ek = Metin([("TL'den", BEYAZ)], "N", 50).img
    tarih = Metin([("TARİH  ", ALTIN), (tarih_satiri(V), BEYAZ)], "M", 42, gen=W - 2 * SOL) if tarih_satiri(V) else None
    normal_h = 58 if ns > fs else 0
    blok_h = (kanca.img.height - 48 + 30) + 100 + (rota.img.height - 48 + 14) + 76 + (hy.img.height - 48 + 14 if hy else 0) \
        + normal_h + int(pboy * 0.82) + 26 + (tarih.img.height - 48 if tarih else 0)
    y = 1600 - blok_h
    o = y / H
    shade = dikey_golge([(0, .5), (.09, 0), (max(.12, o - .14), .06), (o + .02, .70), (min(.97, o + .16), .9), (1, .96)])
    og.append(KancaOge(kanca.img, SOL - 24, y - 24)); y += kanca.img.height - 48 + 30
    x = SOL
    if b: og.append(OgePop(b, SOL, y + 6, 0.3, 0.55)); x += b.width + 22
    og.append(OgeKay(u_img, x, y + 6 + (88 - u_img.height) // 2, 0.4, 0.5, 50, -1)); x += u_img.width + 18
    if vz_hap: og.append(OgePop(vz_hap, x, y + 6 + (88 - vz_hap.height) // 2, 0.95, 0.55))
    y += 100
    og.append(OgeKay(rota.img, SOL - 24, y - 24, 0.2, 0.5, 80, -1)); y += rota.img.height - 48 + 14
    og.append(OgePop(h1, SOL, y, 0.6, 0.5))
    if h2: og.append(OgePop(h2, SOL + h1.width + 14, y, 0.75, 0.5))
    y += 76
    if hy: og.append(Oge(hy.img, SOL - 24, y - 24, 0.9, 0.4, 10)); y += hy.img.height - 48 + 14
    if ns > fs:   # normal fiyat çizilir; yüzde hapı yok (Yusuf 01.12)
        n1 = Metin("Normalde aynı rota", "M", 30, opak=225).img
        n2 = Metin(f"~{tlf(ns)} TL", "B", 40, opak=225).img
        x2 = SOL + n1.width - 48 + 14
        og += [Oge(n1, SOL - 24, y - 24 + 8, 1.75, 0.4, 10), Oge(n2, x2 - 24, y - 24, 1.8, 0.4, 10),
               Cizgi(x2 - 4, x2 + n2.width - 48 + 4, y + 26, 2.2)]
        y += normal_h
    og.append(FiyatSayac(SOL, y - int(pboy * 0.18), ns if ns > fs else 0, fs, 0.1, 1.75, pboy, ek, int(pboy * 0.40)))
    y += int(pboy * 0.82) + 26
    if tarih: og.append(Oge(tarih.img, SOL - 24, y - 24, 1.9, 0.5, 20))
    return Sahne("bilet", sure_, arka, [shade], og)

def bilgi_sahnesi(V, fotolar):
    """"iki" düzeni: uçuş bilgileri ikinci ekranda, büyük ve tek sütun (ilk ekran sadece kanca + rota + fiyat)."""
    kutular = bilgi_kutulari(V)
    if not kutular: return None
    bul = kapla(fotolar["bilet"], W, H, 1.0).resize((W // 12, H // 12), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
    zemin = Image.blend(bul, Image.new("RGB", (W, H), LACI), 0.72)
    og = ust_bar("bilet", "Uçuş bilgileri", TURUNCU, 0.0)
    rota = Metin([(f"{V.get('kalkis', '')} ", BEYAZ), ("→ ", ALTIN, "I"), (V.get("varis", ""), BEYAZ)], "B", 80, satir=1.0)
    og.append(OgeKay(rota.img, SOL - 24, 300 - 24, 0.1, 0.5, 60, -1))
    izgara, h = kutu_izgara(kutular, sutun=1, boy=36, ara=18)
    y0 = max(440, (440 + 1600 - h) // 2)
    for i, (img, dx, dy) in enumerate(izgara):
        og.append(Oge(img, SOL + dx, y0 + dy, 0.35 + i * 0.3, 0.5, 34))
    return Sahne("bilgi", 4.6, lambda p: zemin.copy(), [], og)

class DonguSahne(Sahne):
    """Son sahne: ilk ekranın ilk karesine yumuşakça döner; Instagram videoyu başa sardığında dikiş görünmez (tekrar izlenme)."""
    def __init__(self, ilk, sure=1.1): super().__init__("dongu", sure, None); self.ilk = ilk
    def kare(self, t, T, efekt, cikis=0.0): return self.ilk.kare(0.0, T, efekt, cikis)

class KancaOge(Oge):
    """Kanca: ilk karede tam görünür, 0,6 sn'de hafifçe küçülerek oturur (dikkat çeker, ilk kare boş kalmaz)."""
    def __init__(self, img, x, y): super().__init__(img, x, y, None)
    def ciz(self, kare, t):
        if t >= 0.6: kare.alpha_composite(self.img, (self.x, self.y)); return
        s = 1.06 - 0.06 * ease(t / 0.6)
        w, h = int(self.img.width * s), int(self.img.height * s)
        kare.alpha_composite(self.img.resize((w, h), Image.BILINEAR), (self.x, max(0, self.y - (h - self.img.height) // 2)))

def yer_sahneleri(V, fotolar, adet):
    """Gezilecek yerler TEK sahnede (Yusuf 01.12): yukarıdan aşağı 1, 2, 3… sırayla gelen rota listesi (karuseldeki rota sayfası gibi)."""
    Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:adet]
    Y = [(i, y) for i, y in enumerate(Y) if f"yer{i}" in fotolar]
    if not Y: return []
    n = len(Y)
    varisDa = V.get("varisDa") or (V.get("varis", "") + "'da")
    baslik = Metin([(f"{varisDa} ", BEYAZ), (f"{n} durak", ALTIN)], "B", 92, satir=1.0)
    ust, alt = 430, 1640
    sat_h = min(205, (alt - ust) // n); im_h = sat_h - 24; im_w = min(340, int(im_h * 1.72))
    cap = 62; cx = SOL + cap // 2
    ix = SOL + cap + 26; tx = ix + im_w + 28; tgen = W - SOL - tx
    ilk = fotolar[f"yer{Y[0][0]}"]
    bul = kapla(ilk, W, H, 1.0).resize((W // 12, H // 12), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
    zemin = Image.blend(bul, Image.new("RGB", (W, H), LACI), 0.78)
    arka = lambda p: zemin.copy()
    og = ust_bar("tatil", "Gezilecek yerler", TEAL, 0.0)
    og.append(Oge(baslik.img, SOL - 24, 268 - 24, 0.1, 0.5, 20))
    adim, bas = 0.85, 0.55
    # kesik turuncu çizgi: numaralar geldikçe aşağı uzar
    y0, y1 = ust + sat_h // 2, ust + (n - 1) * sat_h + sat_h // 2
    og.append(RotaCizgi(cx, y0, y1, [bas + k * adim for k in range(n)]))
    for k, (i, y) in enumerate(Y):
        ry = ust + k * sat_h; t0 = bas + k * adim
        thumb = yuvarlat(_kirp(fotolar[f"yer{i}"], im_w, im_h), 22)
        thumb, gp = golgeli(thumb, 22, 14, 140, 8)
        rz = Image.new("RGBA", (cap + 16, cap + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(rz)
        d.ellipse((0, 0, cap + 15, cap + 15), fill=LACI + (255,)); d.ellipse((8, 8, cap + 7, cap + 7), fill=TURUNCU + (255,))
        f = F("N", 32); l, u, r, a = d.textbbox((0, 0), str(k + 1), font=f)
        d.text(((cap + 16 - (r - l)) / 2 - l, (cap + 16 - (a - u)) / 2 - u - 1), str(k + 1), font=f, fill=BEYAZ)
        ad = Metin(y["ad"], "B", 50 if sat_h > 170 else 44, gen=tgen + 48, en_az=32, satir=1.0)
        if ad.img.height - 48 > 110: ad = Metin(y["ad"], "B", 36, gen=tgen + 48, en_az=28, satir=1.0)
        not_ = Metin(str(y.get("not", "")).replace("\n", " "), "M", 28, gen=tgen + 48, opak=225, satir=1.2, en_az=20)
        th = (ad.img.height - 48) + 8 + (not_.img.height - 48)
        ty = ry + (sat_h - th) // 2 - 4
        og.append(OgePop(rz, cx - (cap + 16) // 2, ry + sat_h // 2 - (cap + 16) // 2, t0, 0.5))
        og.append(OgeKay(thumb, ix - gp, ry + (sat_h - im_h) // 2 - gp, t0 + 0.08, 0.55, 90, 1))
        og.append(OgeKay(ad.img, tx - 24, ty - 24, t0 + 0.18, 0.55, 70, 1))
        og.append(Oge(not_.img, tx - 24, ty + ad.img.height - 48 + 8 - 24, t0 + 0.32, 0.5, 12))
    sure = bas + n * adim + 2.6
    return [Sahne("yerler", sure, arka, [], og)]

def _kirp(foto, w, h):
    r = max(w / foto.width, h / foto.height); im = foto.resize((int(foto.width * r + 1), int(foto.height * r + 1)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))

class RotaCizgi:
    """Numaraları bağlayan kesik turuncu çizgi; her numara gelince bir sonraki durağa kadar uzar."""
    def __init__(self, x, y0, y1, zamanlar): self.x, self.y0, self.y1, self.z = x, y0, y1, zamanlar
    def ciz(self, kare, t):
        n = len(self.z)
        if n < 2 or t < self.z[0]: return
        adim = (self.y1 - self.y0) / (n - 1); son = self.y0
        for k in range(1, n):
            p = ease((t - self.z[k - 1] - 0.1) / max(0.1, self.z[k] - self.z[k - 1]))
            if p <= 0: break
            son = self.y0 + adim * (k - 1) + adim * p
        d = ImageDraw.Draw(kare); y = self.y0
        while y < son:
            d.line([(self.x, y), (self.x, min(son, y + 12))], fill=TURUNCU + (190,), width=5); y += 22

def yazilar(k, ogeler, t, cikis):
    """Öğeleri çizer; geçişte giden sahnenin yazıları (cikis 0→1) önce söner, iki sahnenin yazısı üst üste binmez."""
    if cikis <= 0:
        for o in ogeler: o.ciz(k, t)
        return
    if cikis >= 1: return
    kat = Image.new("RGBA", k.size, (0, 0, 0, 0))
    for o in ogeler: o.ciz(kat, t)
    kat.putalpha(kat.getchannel("A").point(lambda v: int(v * (1 - cikis))))
    k.alpha_composite(kat)

class KartSahne(Sahne):
    """Bulanık arka + ortada yuvarlak köşeli, yavaş yakınlaşan fotoğraf kartı (efekt kartın arkasında kalır)."""
    def __init__(self, ad, sure, arka, kart, xy, maske, golge, og_on, og_arka):
        super().__init__(ad, sure, arka, [], og_on + og_arka)
        self.kart, self.xy, self.maske, self.golge = kart, xy, maske, golge
    def kare(self, t, T, efekt, cikis=0.0):
        p = min(1.0, t / self.sure)
        rgb = self.arka(p)
        if efekt: rgb = efekt.uygula(rgb, T, t)
        k = rgb.convert("RGBA")
        k.alpha_composite(self.golge[0], (self.golge[1], self.golge[2]))
        k.paste(self.kart(p), self.xy, self.maske)
        yazilar(k, self.ogeler, t, cikis)
        return k.convert("RGB")

def otel_sahnesi(V, fotolar, adet=5):
    O = V.get("otel") or {}
    L = (O.get("liste") or [])[:adet]
    if not L: return None
    foto = fotolar.get("otel") or fotolar["bilet"]
    bf = kapla(foto, W, 900)
    shade = dikey_golge([(0, .5), (.08, 0), (.22, .25), (.40, 1), (1, 1)])
    def arka(p):
        k = Image.new("RGB", (W, H), LACI); k.paste(kenburns(bf, p, W, 900, 1.0, 1.06), (0, 0)); return k
    og = ust_bar("tatil", "Nerede kalınır?", TEAL)
    y = 560
    if O.get("bolge"):
        og.append(Oge(Metin(buyuk(O["bolge"]), "M", 28, aralik=5).img, SOL - 24, y - 24, 0.1)); y += 50
    varisDa = V.get("varisDa") or (V.get("varis", "") + "'da")
    bas = Metin([(f"{varisDa} ", BEYAZ), ("konaklama", ALTIN)], "B", 88, satir=1.0)
    og.append(Oge(bas.img, SOL - 24, y - 24, 0.15)); y += bas.img.height - 48 + 6
    meta_p = [(" · ".join(x for x in [O.get("tarihler", ""), f"{O.get('gece', 1)} gece", f"{O.get('kisi', 2)} kişi"] if x) + " · gecelik ", BEYAZ)]
    if O.get("enUcuz"): meta_p.append((f"{O['enUcuz']} TL'den", ALTIN))
    mt = Metin(meta_p, "M", 32, opak=235)
    og.append(Oge(mt.img, SOL - 24, y - 24, 0.25)); y += mt.img.height - 48 + 30
    satir_h = 150 if len(L) > 3 else 176; ara = 14
    for i, x in enumerate(L):
        kt = kutu(W - 2 * SOL, satir_h, 28)
        fi = Metin(str(x.get("fiyat", "")), "B", 60, golge=False).img
        ek = Metin("TL / gece", "N", 22, golge=False, opak=230).img
        sag_w = max(fi.width, ek.width) - 48
        if x.get("eski"):
            es = Metin(str(x["eski"]), "M", 24, golge=False, opak=170).img
            kt.alpha_composite(es, (kt.width - 26 - (es.width - 48) - 24, 16 - 24 + 6))
            ImageDraw.Draw(kt).line([(kt.width - 26 - (es.width - 48), 16 + 22), (kt.width - 26, 16 + 22)], fill=(235, 87, 87, 255), width=4)
        kt.alpha_composite(fi, (kt.width - 26 - (fi.width - 48) - 24, satir_h // 2 - 46 - 24 + 8))
        kt.alpha_composite(ek, (kt.width - 26 - (ek.width - 48) - 24, satir_h // 2 + 22 - 24 + 4))
        ad_w = kt.width - 60 - sag_w - 40
        ad = Metin(x.get("ad", ""), "B", 44 if satir_h > 160 else 40, gen=ad_w, golge=False, en_az=30)
        ad_img = ad.img
        if ad_img.height - 48 > 60: ad = Metin(x.get("ad", ""), "B", 34, gen=ad_w, golge=False, en_az=26); ad_img = ad.img
        etiketler = Image.new("RGBA", (ad_w, 40), (0, 0, 0, 0)); ex = 0
        if x.get("puan"):
            pp = hap(str(x["puan"]), "M", 22, (255, 255, 255, 255), LACI, px=12, py=6); etiketler.alpha_composite(pp, (0, 0)); ex = pp.width + 8
        if x.get("kampanya"):
            kp = hap(str(x["kampanya"]), "N", 22, TURUNCU, px=12, py=6)
            if ex + kp.width <= ad_w: etiketler.alpha_composite(kp, (ex, 0))
        not_ = Metin(str(x.get("not", "")), "M", 22, gen=ad_w, golge=False, opak=215, en_az=20).img
        icerik_h = (ad_img.height - 48) + 8 + 36 + 6 + (not_.height - 48 if satir_h > 140 else 0)
        yy = (satir_h - icerik_h) // 2
        kt.alpha_composite(ad_img.crop((0, 0, min(ad_img.width, kt.width), ad_img.height)), (30 - 24, yy - 24 + 2)); yy += ad_img.height - 48 + 8
        kt.alpha_composite(etiketler, (30, yy)); yy += 42
        if satir_h > 140: kt.alpha_composite(not_.crop((0, 0, min(not_.width, ad_w + 48), not_.height)), (30 - 24, yy - 24))
        og.append(Oge(kt, SOL, y, 0.55 + i * 0.38, 0.5, 30)); y += satir_h + ara
    return Sahne("otel", SURE["otel"], arka, [shade], og)

def whatsapp_kart(V):
    w = W - 2 * SOL; TLk = [t for t in (V.get("tarihler") or []) if t.get("tarih")][:3]
    if not TLk: TLk = [{"tarih": str(V.get("ucus", "")).split("\n")[0].split(",")[0].split("·")[0].strip(), "fiyat": V.get("fiyat")}]
    satirlar = [(f"{t['tarih']} · {t.get('fiyat') or V.get('fiyat')} TL", "aviasales.tpo.mx/xk29fa") for t in TLk]
    O = V.get("otel") or {}
    if O.get("enUcuz"): satirlar.append((f"{len(O.get('liste') or []) or 3} otel · gecelik {O['enUcuz']} TL'den", "booking.com/hotel/7q"))
    h = 150 + 70 + 56 * len(satirlar) + 40
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=(11, 20, 26, 242))
    d.ellipse((26, 22, 88, 84), fill=TURUNCU); f = F("B", 40); l, u, r, a = d.textbbox((0, 0), "G", font=f)
    d.text((57 - (r - l) / 2 - l, 53 - (a - u) / 2 - u), "G", font=f, fill=BEYAZ)
    d.text((106, 26), "Gezio Fırsatlar", font=F("M", 30), fill=(233, 237, 239)); d.text((106, 62), "WhatsApp kanalı", font=F("M", 22), fill=(134, 150, 160))
    d.line([(26, 108), (w - 26, 108)], fill=(255, 255, 255, 22), width=1)
    bx, by, bw = 26, 128, w - 52; bh = h - by - 26
    d.rounded_rectangle((bx, by, bx + bw, by + bh), 22, fill=(31, 44, 52, 255))
    d.text((bx + 24, by + 18), buyuk(f"{V.get('varisYa') or V.get('varis', '')} {V.get('fiyat', '')} TL'DEN!"), font=F("M", 28), fill=(233, 237, 239))
    d.text((bx + 24, by + 58), f"{V.get('kalkis', '')} – {V.get('varis', '')} · {V.get('yon', '')}", font=F("M", 22), fill=(134, 150, 160))
    yy = by + 104
    for sol, link in satirlar:
        d.text((bx + 24, yy), sol, font=F("M", 26), fill=(233, 237, 239))
        lk = Image.new("RGBA", (300, 40), (0, 0, 0, 0)); ImageDraw.Draw(lk).text((0, 4), link, font=F("M", 22), fill=(83, 189, 235))
        lk = lk.filter(ImageFilter.GaussianBlur(4)); img.alpha_composite(lk, (bx + bw - 24 - 260, yy)); yy += 56
    img = img.rotate(1.2, resample=Image.BICUBIC, expand=True)
    g, pad = golgeli(img, r=34, bulanik=26, koyu=160, kay=24)
    return g, pad

def kapanis_sahnesi(V, fotolar):
    bf = kapla(fotolar.get("kapanis") or fotolar["bilet"], W, H)
    arka = lambda p: kenburns(bf, p, W, H, 1.04, 1.0, -1)
    shade = dikey_golge([(0, .6), (.12, .25), (.30, .55), (.50, .85), (1, .97)])
    og = ust_bar("bilet", None, None)
    wa, pad = whatsapp_kart(V)
    og.append(Oge(wa, SOL - pad, 300 - pad, 0.15, 0.6, 40))
    y = 300 + wa.height - 2 * pad + 60
    gon = Metin([("Bunu birlikte gideceğin kişiye ", BEYAZ), ("gönder.", ALTIN)], "B", 84, satir=1.0)
    og.append(Oge(gon.img, SOL - 24, y - 24, 0.6, 0.6, 30)); y += gon.img.height - 48 + 18
    alt = Metin("Bilet ve otel linkleri WhatsApp kanalımızda, bağlantı profilde.", "M", 34, opak=230, satir=1.2)
    og.append(Oge(alt.img, SOL - 24, y - 24, 0.9, 0.5, 20)); y += alt.img.height - 48 + 30
    tk = kutu(W - 2 * SOL, 110, 28, TURUNCU + (255,), None)
    m = Metin("Daha fazla fırsat için takip et!", "B", 46, golge=False).img
    tk.alpha_composite(m, (32 - 24, (110 - (m.height - 48)) // 2 - 24 - 2))
    og.append(Oge(tk, SOL, y, 1.2, 0.5, 20)); y += 110 + 20
    gw = (W - 2 * SOL - 16) // 2
    for j, (h_, zem) in enumerate([("@geziobilet", (255, 255, 255, 34)), ("@geziotatil", TEAL + (150,))]):
        c = kutu(gw, 86, 24, zem); m = Metin(h_, "B", 40, golge=False).img
        c.alpha_composite(m, ((gw - (m.width - 48)) // 2 - 24, (86 - (m.height - 48)) // 2 - 24 - 2))
        og.append(Oge(c, SOL + j * (gw + 16), y, 1.45 + j * 0.1, 0.5, 16))
    return Sahne("kapanis", SURE["kapanis"], arka, [shade], og)

# ---------------- akış ----------------
def fotograflar(fk, n_yer=7):
    F_ = {}
    for ad in ["bilet", "otel", "kapanis"] + [f"yer{i}" for i in range(n_yer)]:
        p = fk / f"{ad}.jpg"
        if p.exists():
            try: F_[ad] = Image.open(p).convert("RGB")
            except Exception: pass
    goruldu = {}
    for ad in [f"yer{i}" for i in range(n_yer)]:   # aynı fotoğraf iki yere konduysa (Bali 30.11) ikincisi atılır
        if ad in F_:
            iz = F_[ad].resize((16, 16)).tobytes()
            if iz in goruldu: print("aynı fotoğraf:", goruldu[iz], ad, "→", ad, "atlandı"); F_.pop(ad)
            else: goruldu[iz] = ad
    if "bilet" not in F_:
        y = next((F_[k] for k in sorted(F_) if k.startswith("yer")), None)
        if y is None: raise SystemExit("Fotoğraf yok, Reels üretilmedi")
        F_["bilet"] = y
    return F_

def sahneler(V, fotolar, klasor):
    if str(V.get("reels_ilk") or "cam") == "cam":   # Yusuf 01.12 02:19: cam bilet ilk ekranı + önem sıralı bilgiler + göz kırpan yerler
        import cam_reels as C
        fotolar = {k_: C.renk_tonu(v_) for k_, v_ in fotolar.items()}
        S = [C.bilet_cam(V, fotolar, klasor)]
        g = C.UcakCamiSahne(V, fotolar, int(V.get("reels_yer_adet") or 6))   # 01.12 10:55: uçak camı (bilgiler ikonlarda)
        if g.Y: S.append(g)
        if (V.get("otel") or {}).get("liste"): S.append(C.OtelCamSahne(V, fotolar, 5))
        S.append(kapanis_sahnesi(V, fotolar))
        if V.get("reels_dongu", True) is not False: S.append(DonguSahne(S[0]))
        return S
    iki = str(V.get("reels_duzen") or "iki") != "tek"      # Yusuf 01.12: B düzeni (bilgiler ikinci ekranda) varsayılan
    S = [bilet_sahnesi_b(V, fotolar, klasor) if iki else bilet_sahnesi(V, fotolar, klasor)]
    if iki:
        b = bilgi_sahnesi(V, fotolar)
        if b: S.append(b)
    S += yer_sahneleri(V, fotolar, int(V.get("reels_yer_adet") or 6))
    o = otel_sahnesi(V, fotolar, 5)
    if o: S.append(o)
    S.append(kapanis_sahnesi(V, fotolar))
    if V.get("reels_dongu", True) is not False: S.append(DonguSahne(S[0]))
    return S

def zaman_cizelgesi(S):
    bas, t = [], 0.0
    for i, s in enumerate(S):
        bas.append(t); t += s.sure - (GECIS if i < len(S) - 1 else 0)
    return bas, t

def kareler(S, efekt):
    bas, toplam = zaman_cizelgesi(S)
    n = int(round(toplam * FPS))
    for fi in range(n):
        T = fi / FPS
        aktif = [i for i, b in enumerate(bas) if b <= T < b + S[i].sure]
        if not aktif: aktif = [len(S) - 1]
        i = aktif[-1]
        img = S[i].kare(T - bas[i], T, efekt)
        if len(aktif) > 1:
            a = (T - bas[i]) / GECIS
            j = aktif[0]; once = S[j].kare(T - bas[j], T, efekt, min(1.0, a / 0.45))
            img = Image.blend(once, img, a * a * (3 - 2 * a))
        yield T, img

def main(kimlik, foto_klasoru=None, anlar=None, efekt_zorla=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    V["normal"] = ""   # Yusuf 01.12 18:52: eski fiyat ve indirim yüzdesi hiçbir yerde yok (rozet + etiket)
    if V.get("tip") in ("ozet", "kampanya") or not V.get("fiyat") or not V.get("varis"):
        print("Özet/kampanya ya da eksik veri: karusel Reels'i üretilmedi"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    fotolar = fotograflar(fk)
    S = sahneler(V, fotolar, fk)
    ef_ad = efekt_zorla or efekt_sec(V)
    efekt = Kar() if ef_ad == "kar" else (Gunes() if ef_ad == "gunes" else None)
    bas, toplam = zaman_cizelgesi(S)
    print(f"{len(S)} sahne, {toplam:.1f} sn, efekt: {ef_ad}, bölge: {bolge_bul(V)}")
    # Kapak: ilk ekranın oturmuş hali (fiyat yerinde)
    kapak = S[0].kare(S[0].sure - 0.05, 0.0, efekt)
    if anlar:
        hedef = {int(round(a * FPS)): a for a in anlar}
        for T, img in kareler(S, efekt):
            a = hedef.get(int(round(T * FPS)))
            if a is not None: img.save(klasor / f"_kare_{a:05.2f}.jpg", quality=88)
        kapak.save(klasor / "_kapak_deneme.jpg", quality=90); print("kareler hazır"); return
    goruntu, gecici = klasor / "_kr_v.mp4", klasor / "_kr_tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
    for _, img in kareler(S, efekt): ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = muzik_sec(V, kimlik)
    ding = None
    if parca and str(V.get("reels_ilk") or "cam") == "cam" and V.get("ses_logosu", True) is not False:
        try:
            import cam_reels as C; ding = C.ses_logosu()
        except Exception as e: print("ses logosu yok:", e)
    olaylar = []
    for s_, b_ in zip(S, bas):
        for t_, tur in getattr(s_, "olaylar", []): olaylar.append((b_ + t_, tur))
    if parca and ding and olaylar:   # ses tasarımı: ding + daktilo + uçak; müzik fiyat oturunca hareketli yerinden girer
        import cam_reels as C, numpy as np
        iz = C.ses_izi(olaylar, toplam); sfx = klasor / "_sfx.wav"
        with wave.open(str(sfx), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(C.SR); w_.writeframes((iz * 30000).astype("<i2").tobytes())
        giris = getattr(S[0], "muzik_giris", 1.75); ofs = C.muzik_baslangici(parca)
        # sesi numpy'da kur (ffmpeg adelay/loop zaman damgası bozuyordu → 01.12 sessiz video): müzik + efektler → tek wav
        uz = toplam - giris + 0.5
        raw = subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{ofs:.2f}", "-i", str(parca), "-t", f"{uz:.2f}",
                              "-ac", "1", "-ar", str(C.SR), "-f", "s16le", "-"], capture_output=True).stdout
        mz = np.frombuffer(raw, dtype="<i2").astype(float) / 32768 * 0.8
        n = int(C.SR * toplam); ses = np.zeros(n); a0 = int(C.SR * giris)
        mz = mz[:max(0, n - a0)]
        if len(mz):
            fi = min(len(mz), int(C.SR * 0.12)); mz[:fi] *= np.linspace(0, 1, fi)
            fo = min(len(mz), int(C.SR * 1.8)); mz[-fo:] *= np.linspace(1, 0, fo)
            ses[a0:a0 + len(mz)] += mz
        ses[:len(iz)] += iz[:n]
        ses = np.clip(ses, -1, 1)
        with wave.open(str(sfx), "wb") as w_:
            w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(C.SR); w_.writeframes((ses * 30000).astype("<i2").tobytes())
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-i", str(sfx), "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", "-movflags", "+faststart", str(gecici)])
        sfx.unlink(missing_ok=True)
    elif parca and ding:   # Gezio ses logosu başta, müzik altından yükselerek girer
        filtre = (f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,volume=0.85,afade=t=in:st=0.4:d=1.2,afade=t=out:st={max(0, toplam - 2):.2f}:d=2[m];"
                  f"[2:a]aresample=44100,aformat=channel_layouts=stereo,volume=1.0[d];[m][d]amix=inputs=2:duration=first:normalize=0[a]")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-stream_loop", "-1", "-i", str(parca), "-i", str(ding),
                            "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                            "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    elif parca:
        filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.5,afade=t=out:st={max(0, toplam - 2):.2f}:d=2,volume=0.9[a]"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-stream_loop", "-1", "-i", str(parca),
                            "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                            "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    else:
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", str(gecici)])
    goruntu.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses)")
    gecici.replace(klasor / "bilet_reel_pro.mp4")
    kapak.save(klasor / "kapak.jpg", quality=92)
    json.dump({"muzik": parca.name if parca else None, "sure": round(toplam, 1), "tarz": "karusel", "efekt": ef_ad,
               "bolge": bolge_bul(V), "sahne": len(S)}, open(klasor / "bilet_reel_pro.json", "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Karusel Reels -> docs/{kimlik}/bilet_reel_pro.mp4 ({toplam:.1f} sn, {len(S)} sahne, müzik {parca.name if parca else '-'})")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar, a[a.index("--efekt") + 1] if "--efekt" in a else None)
