"""Gezio "gezi" Reels'i: gezilecek yerler odaklı, yavaş akan, paylaşılmaya uygun 9:16 video (~27 sn).
Sahneler: 1) kanca: listenin ilk (en etkileyici) yeri + "Buraya gitmek ister misin?"
2) bilet: fiyat normalden aşağı sayarak iner  3) her yer ayrı sahne (yavaş yakınlaşma, yumuşak geçiş,
üstte ilerleme çubuğu, "listeye eklendi" işareti)  4) polaroid kolajı: "Hangisi senin favorin?"  5) "Bunu birlikte gideceğin kişiye gönder" + WhatsApp kanalı.
Fotoğraflar: sablon/is/{bilet,otel,kapanis,yer0..4}.jpg (foto_indir.py ya da uret.py indirir) ya da --foto <klasör>.
Çıktı: docs/<kimlik>/gezi_reel.mp4
Kullanım: python gezi_reels.py <kimlik> [--foto klasör] [--kare saniye,saniye,...]  (--kare: sadece o anların PNG'si)"""
import sys, json, math, wave, struct, random, re, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from reels import (KOK, W, H, FPS, TURUNCU, YESIL, SOL, ALT, FB, FN, yaziTipi, ease, buyuk, kapla, golge_katmani,
                   Oge, yazi, hap, ust_ust)

KREM = (255, 236, 205)
GRI = (215, 222, 235)
LACI = (2, 10, 26)
YER_SURE, GECIS = 3.0, 0.5

def geri_sek(p):
    """Hafif taşıp yerine oturan hareket (polaroid düşüşü)."""
    p = max(0.0, min(1.0, p)); c = 1.70158
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

def yavas_kare(bf, p, yon, z0=1.0, z1=1.10):
    """Yavaş Ken Burns: sahne boyunca z0→z1 yakınlaşma ve hafif yana kayma."""
    z = z0 + (z1 - z0) * p
    kw, kh = W / z, H / z
    sx, sy = bf.width - kw, bf.height - kh
    x = sx * (0.5 + 0.35 * (p - 0.5) * yon); y = sy * (0.5 - 0.1 * (p - 0.5))
    return bf.crop((int(x), int(y), int(x + kw), int(y + kh))).resize((W, H), Image.BILINEAR)

# ---------------- küçük çizimler ----------------
def tik(boy=34, renk=(255, 255, 255)):
    img = Image.new("RGBA", (boy, boy), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(boy * .12, boy * .55), (boy * .4, boy * .8), (boy * .88, boy * .22)], fill=renk, width=max(4, boy // 7), joint="curve")
    return img

def eklendi_hap():
    """Yeşil "LİSTEYE EKLENDİ" hapı, solunda tik işareti."""
    f = yaziTipi(FN, 36); metin = "LİSTEYE EKLENDİ"
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, u, r, a = d0.textbbox((0, 0), metin, font=f)
    gen, yuk = int(r - l) + 110, int(a - u) + 30
    img = Image.new("RGBA", (gen + 60, yuk + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 30, 30 + gen, 30 + yuk), radius=yuk // 2, fill=YESIL + (255,))
    img.alpha_composite(tik(int(yuk * .62)), (30 + 26, 30 + int(yuk * .19)))
    d.text((30 + 80 - l, 30 + 15 - u), metin, font=f, fill=(255, 255, 255))
    return img

def rozet(n, cap=104):
    img = Image.new("RGBA", (cap + 40, cap + 40), (0, 0, 0, 0))
    g = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse((20, 26, 20 + cap, 26 + cap), fill=(0, 0, 0, 150))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
    d = ImageDraw.Draw(img); d.ellipse((20, 20, 20 + cap, 20 + cap), fill=TURUNCU + (255,))
    f = yaziTipi(FB, int(cap * .62)); s = str(n)
    l, u, r, a = d.textbbox((0, 0), s, font=f)
    d.text((20 + (cap - (r - l)) / 2 - l, 20 + (cap - (a - u)) / 2 - u), s, font=f, fill=(255, 255, 255))
    return img

def ucak(boy=150, renk=(255, 255, 255)):
    """Instagram'daki "gönder" simgesine benzeyen kağıt uçak (çizgi)."""
    s = boy / 100
    img = Image.new("RGBA", (boy + 20, boy + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    P = lambda x, y: (10 + x * s, 10 + y * s)
    w = max(5, int(boy / 16))
    d.line([P(4, 44), P(96, 6), P(60, 96), P(44, 58), P(4, 44)], fill=renk, width=w, joint="curve")
    d.line([P(44, 58), P(96, 6)], fill=renk, width=w)
    return img

def ustu_cizili(metin, boy=52, renk=GRI):
    img = yazi(metin, FN, boy, renk)
    d = ImageDraw.Draw(img); y = img.height // 2 + 2
    d.line([(26, y), (img.width - 26, y)], fill=(255, 90, 70), width=6)
    return img

def polaroid(foto, ad, n, gen=360):
    """Beyaz çerçeveli kare fotoğraf + altında yer adı + köşede numara."""
    ic = gen - 36
    kare = ImageOps.fit(foto, (ic, ic), Image.LANCZOS)
    yuk = gen + 70
    img = Image.new("RGBA", (gen, yuk), (252, 250, 245, 255))
    img.paste(kare, (18, 18))
    d = ImageDraw.Draw(img); f = yaziTipi(FN, 34)
    while d.textlength(ad, font=f) > gen - 30 and f.size > 18: f = yaziTipi(FN, f.size - 2)
    l, u, r, a = d.textbbox((0, 0), ad, font=f)
    d.text(((gen - (r - l)) / 2 - l, ic + 18 + (yuk - ic - 18 - (a - u)) / 2 - u - 2), ad, font=f, fill=(30, 36, 52))
    tam = Image.new("RGBA", (gen + 60, yuk + 60), (0, 0, 0, 0))
    g = Image.new("RGBA", tam.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle((34, 40, 34 + gen, 40 + yuk), fill=(0, 0, 0, 160))
    tam.alpha_composite(g.filter(ImageFilter.GaussianBlur(12)))
    tam.alpha_composite(img, (30, 30))
    return tam

class Sayac:
    """Fiyatı normal fiyattan gerçek fiyata doğru sayarak indiren yazı."""
    def __init__(self, x, y, t0, sure, bas, son):
        self.x, self.y, self.t0, self.sure, self.bas, self.son = x, y, t0, sure, bas, son
        self.onbellek = {}
    def ciz(self, kare, t):
        if t < self.t0: return
        p = ease((t - self.t0) / self.sure)
        v = int(round((self.bas + (self.son - self.bas) * p) / 10) * 10) if p < 1 else int(self.son)
        img = self.onbellek.get((v, p >= 1))
        if img is None:
            img = self.onbellek[(v, p >= 1)] = yazi(f"{v:,.0f}".replace(",", ".") + " TL", FB, 180, TURUNCU if p >= 1 else (255, 255, 255))
        kare.alpha_composite(img, (int(self.x), int(self.y)))

# ---------------- sahne çizicileri ----------------
class Sahne:
    def __init__(self, sure, foto=None, ogeler=None, yon=1, karart=0, ozel=None, cubuk=None, z=(1.0, 1.10)):
        self.sure, self.foto, self.ogeler, self.yon, self.z = sure, foto, ogeler or [], yon, z
        self.karart, self.ozel, self.cubuk = karart, ozel, cubuk

def ilerleme_cubugu(kare, sira, adet, p):
    """Üstte hikaye tarzı bölümlü çubuk: geçmiş yerler dolu, şu anki doluyor."""
    katman = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
    d = ImageDraw.Draw(katman); x0, x1, y = SOL, W - SOL, 118; bosluk = 14
    gen = (x1 - x0 - bosluk * (adet - 1)) / adet
    for i in range(adet):
        a = x0 + i * (gen + bosluk)
        d.rounded_rectangle((a, y, a + gen, y + 9), radius=5, fill=(255, 255, 255, 90))
        dol = 1 if i < sira else (p if i == sira else 0)
        if dol > 0: d.rounded_rectangle((a, y, a + max(10, gen * dol), y + 9), radius=5, fill=(255, 255, 255, 245))
    kare.alpha_composite(katman)

def kolaj_cizici(fotolar, yerler, arka):
    yerlesim = [(275, 585, -6), (805, 575, 5), (540, 950, -2), (275, 1315, 4), (805, 1305, -5)]
    kartlar = []
    for i, y in enumerate(yerler[:5]):
        cx, cy, aci = yerlesim[i]
        p = polaroid(fotolar.get(f"yer{i}", fotolar["bilet"]), y.get("ad", ""), i + 1, 300).rotate(aci, Image.BICUBIC, expand=True)
        kartlar.append((p, cx, cy, 0.2 + i * 0.22))
    kartlar.sort(key=lambda k: -k[2])   # alttakiler önce çizilir: üstteki kartın yer adı hep görünür
    rozetler = [(rozet(i + 1, 70), yerlesim[i], 0.2 + i * 0.22) for i in range(len(yerler[:5]))]
    def ciz(kare, t):
        kare.alpha_composite(arka)
        for img, cx, cy, t0 in kartlar:
            p = (t - t0) / 0.45
            if p <= 0: continue
            z = 1.25 - 0.25 * geri_sek(p)
            im = img if abs(z - 1) < 0.005 else img.resize((int(img.width * z), int(img.height * z)), Image.BILINEAR)
            if p < 1:
                im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * min(1, p * 1.6))))
            kare.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2 - 40 * (1 - ease(p)))))
        for r, (cx, cy, aci), t0 in rozetler:   # numaralar her kartın üstünde, hiç örtülmesin
            p = (t - t0 - 0.25) / 0.3
            if p <= 0: continue
            im = r if p >= 1 else r.resize((max(1, int(r.width * geri_sek(p))),) * 2, Image.BILINEAR)
            kare.alpha_composite(im, (int(cx - 185 - im.width / 2 + r.width / 2), int(cy - 215 - im.height / 2 + r.height / 2)))
    return ciz

def tarihler(V):
    t = re.findall(r"(\d{1,2} (?:Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık))", str(V.get("ucus", "")))
    if not t and V.get("tarihler"): t = [V["tarihler"][0].get("tarih", "")]
    if len(t) >= 2:
        a, b = t[0].split(), t[1].split()
        return f"{a[0]}–{b[0]} {a[1]}" if a[1] == b[1] else f"{t[0]} – {t[1]}"
    return t[0] if t else ""

def ortala(spec, y0):
    """Ortalanmış satırlar: spec = [(img, t0, boşluk_önce)]"""
    sonuc, y = [], y0
    for img, t0, b in spec:
        y += b; sonuc.append(Oge(img, (W - img.width) // 2, y, t0)); y += img.height - 30
    return sonuc

# ---------------- arka plan kaynakları ----------------
class VideoKaynak:
    """Pixabay videosunu 1080x1920'ye kırpıp kare kare verir; biterse başa sarar."""
    def __init__(self, yol, sure):
        uz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(yol)],
                                  capture_output=True, text=True).stdout.strip() or 0)
        bas = min(1.0, max(0.0, uz - sure - 0.1))
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-ss", f"{bas:.2f}", "-i", str(yol), "-t", f"{sure + 0.5:.2f}",
                                   "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.son = None
    def kare(self, p):
        b = self.p.stdout.read(W * H * 3)
        if len(b) == W * H * 3: self.son = Image.frombytes("RGB", (W, H), b)
        return self.son or Image.new("RGB", (W, H), LACI)
    def kapat(self):
        try: self.p.kill()
        except Exception: pass

class FotoKaynak:
    def __init__(self, bf, yon=1, z=(1.0, 1.12)): self.bf, self.yon, self.z = bf, yon, z
    def kare(self, p): return yavas_kare(self.bf, p, self.yon, *self.z)
    def kapat(self): pass

def video_karesi(yol, oran=0.4):
    """Videonun ortalarından tek kare (polaroid için)."""
    uz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(yol)],
                              capture_output=True, text=True).stdout.strip() or 0)
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{uz * oran:.2f}", "-i", str(yol), "-frames:v", "1",
                        "-vf", "scale=1080:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    h = len(b) // (1080 * 3)
    return Image.frombytes("RGB", (1080, h), b[:1080 * 3 * h]) if h else None

# ---------------- altyazı ----------------
def kelime_temiz(k): return k.strip()

class Altyazi:
    """Seslendirmeyle eş zamanlı, 1-3 kelimelik büyük altyazı; o an söylenen kelime turuncu."""
    def __init__(self, kelimeler, ofset, y=1230):
        self.y, self.parcalar, self.onbellek = y, [], {}
        par = []
        for i, (b, s, k) in enumerate(kelimeler):
            par.append((b + ofset, s + ofset, kelime_temiz(k)))
            son_kelime = i == len(kelimeler) - 1
            ara = (kelimeler[i + 1][0] - s) if not son_kelime else 0
            if len(par) >= 3 or son_kelime or ara > 0.25 or re.search(r"[.,!?]$", k):
                self.parcalar.append(par); par = []
        birlesik = []   # tek kalan kelimeyi (ör. "lira") öncekiyle birleştir
        for par in self.parcalar:
            if birlesik and len(par) == 1 and not re.search(r"[.,!?]$", birlesik[-1][-1][2]) \
                    and len(" ".join(k for _, _, k in birlesik[-1] + par)) <= 24:
                birlesik[-1] = birlesik[-1] + par
            else: birlesik.append(par)
        self.parcalar = birlesik
        self.bas = [p[0][0] for p in self.parcalar]
    def ciz(self, kare, t):
        idx = None
        for i, b in enumerate(self.bas):
            son = self.bas[i + 1] if i + 1 < len(self.bas) else self.parcalar[i][-1][1] + 0.4
            if b <= t < son: idx = i; break
        if idx is None: return
        par = self.parcalar[idx]
        aktif = max([j for j, (b, s, k) in enumerate(par) if b <= t] or [0])
        img = self.onbellek.get((idx, aktif))
        if img is None: img = self.onbellek[(idx, aktif)] = self._ciz(par, aktif)
        p = min(1, (t - self.bas[idx]) / 0.12); z = 0.86 + 0.14 * ease(p)
        im = img if z >= 0.999 else img.resize((int(img.width * z), int(img.height * z)), Image.BILINEAR)
        kare.alpha_composite(im, (int((W - im.width) / 2), int(self.y - im.height / 2)))
    def _ciz(self, par, aktif):
        boy = 104; f = yaziTipi(FB, boy); d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        kel = [k for _, _, k in par]; bos = d0.textlength(" ", font=f)
        while sum(d0.textlength(k, font=f) for k in kel) + bos * (len(kel) - 1) > W - 140 and boy > 50:
            boy -= 6; f = yaziTipi(FB, boy); bos = d0.textlength(" ", font=f)
        gen = int(sum(d0.textlength(k, font=f) for k in kel) + bos * (len(kel) - 1)) + 60
        img = Image.new("RGBA", (gen, int(boy * 1.5) + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(img); x = 30
        for j, k in enumerate(kel):
            d.text((x, 20), k, font=f, fill=TURUNCU if j == aktif else (255, 255, 255), stroke_width=9, stroke_fill=(0, 0, 0))
            x += d0.textlength(k, font=f) + bos
        return img

def sikistir(kelimeler, sure, en_fazla=0.32):
    """Cümle aralarındaki uzun sessizlikleri kısaltır (tempo). Döner: korunan ses aralıkları ve kaydırılmış kelime zamanları."""
    if not kelimeler: return [(0, sure)], []
    kes = []   # (başla, bitir) çıkarılacak aralıklar
    for (b1, s1, _), (b2, s2, _) in zip(kelimeler, kelimeler[1:]):
        if b2 - s1 > en_fazla: kes.append((s1 + en_fazla / 2, b2 - en_fazla / 2))
    son = min(sure, kelimeler[-1][1] + 0.25)
    parcalar, a = [], max(0.0, kelimeler[0][0] - 0.05)
    for k1, k2 in kes: parcalar.append((a, k1)); a = k2
    parcalar.append((a, son))
    def kaydir(t):
        cikan = sum(k2 - k1 for k1, k2 in kes if k2 <= t) + max(0.0, kelimeler[0][0] - 0.05)
        return t - cikan
    return parcalar, [[kaydir(b), kaydir(s), k] for b, s, k in kelimeler]

# ---------------- sahneler ----------------
class Sahne2:
    def __init__(self, sure, kaynak, ogeler=(), altyazi=None, karart=0, ozel=None, cubuk=None, sonra=None, golge=True):
        self.sure, self.kaynak, self.ogeler, self.altyazi = sure, kaynak, list(ogeler), altyazi
        self.karart, self.ozel, self.cubuk, self.sonra, self.golge = karart, ozel, cubuk, sonra, golge

ON, ARKA = 0.12, 0.30
OKUMA = 1.18   # yazılı (sessiz) sürümde altyazı süreleri bu kadar uzar

def sahneler(V, fotolar, plan, gk, ses, sessiz=False):
    """plan: gezi_hazirlik.py çıktısı. Her sahnenin süresi kendi seslendirmesine göre."""
    S, ses_parcalari = [], []
    sehir = V.get("varis", ""); Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:5]; n = len(Y)
    P = {s["ad"]: s for s in plan["sahneler"]}

    def sure_ve_ses(ad, en_az, ek=0.0):
        s = P.get(ad, {}); x = (s.get("ses") or {}).get(ses)
        if not x: return en_az, None
        parcalar, kel = sikistir(x["kelimeler"], x["sure"])
        if sessiz:   # yazılı sürüm: ses yok, okuma payı için zamanlar biraz uzatılır
            kel = [[b * OKUMA, e * OKUMA, k] for b, e, k in kel]
        else:
            ses_parcalari.append((sum(z.sure for z in S) + ON, gk / x["dosya"], parcalar))
        konus = kel[-1][1] if kel else x["sure"]
        return max(en_az, ON + konus + ARKA + ek), Altyazi(kel, ON)

    def kaynak(ad, foto, yon=1, z=(1.0, 1.12)):
        v = P.get(ad, {}).get("video")
        return ("video", gk / v) if v else ("foto", fotolar.get(foto, fotolar["bilet"]), yon, z)

    # 1) Kanca
    sure, alt = sure_ve_ses("kanca", 2.0)
    ulke = str(V.get("ulke", ""))
    ust = hap(f"{buyuk(sehir)}" + (f" · {ulke}" if ulke else ""), LACI + (190,), boy=40)
    S.append(Sahne2(sure, kaynak("kanca", "yer0", 1, (1.0, 1.16)), [Oge(ust, (W - ust.width) // 2, 200, 0.0, kayma=0)], alt))

    # 2) Bilet
    if sessiz: sure, alt = 3.4, None   # yazılı sürümde fiyat bloğu zaten anlatıyor, altyazı tekrar etmesin
    else: sure, alt = sure_ve_ses("bilet", 3.0)
    try:
        fiyat_s = float(str(V.get("fiyat", "")).replace(".", "")); normal_s = float(str(V.get("normal", "")).replace(".", ""))
    except ValueError: fiyat_s = normal_s = 0
    oge = [(hap("BİLET", TURUNCU + (255,), boy=40), 0.0, 0), (yazi(f"{V.get('kalkis', '')} – {sehir}", FN, 54), 0.05, 0),
           (yazi(f"{V.get('fiyat', '')} TL", FB, 180, TURUNCU), 0.15, -36)]
    altb = " · ".join(x for x in [str(V.get("yon", "")), tarihler(V)] if x)
    if altb: oge.append((yazi(altb, FN, 50), 0.9, -24))
    if normal_s > fiyat_s > 0:
        oge.append((ustu_cizili(f"Normalde ~{V['normal']} TL"), 1.15, -6))
        yuzde = round((1 - fiyat_s / normal_s) * 100)
        if yuzde > 0: oge.append((hap(f"%{yuzde} DAHA UCUZ", YESIL + (255,), boy=50), 1.4, -10))
    ogeler = ust_ust(oge, 1060)
    if normal_s > fiyat_s > 0:
        sabit = ogeler[2]; ogeler[2] = Sayac(sabit.x, sabit.y, 0.15, 0.95, normal_s, fiyat_s)
    S.append(Sahne2(sure, kaynak("bilet", "kapanis", -1), ogeler, alt, karart=70))

    # 3) Yerler
    for i, y in enumerate(Y):
        sure, alt = sure_ve_ses(f"yer{i}", 2.4)
        ust = [Oge(rozet(i + 1), SOL - 20, 160, 0.05, kayma=30), Oge(yazi(y["ad"], FB, 100), SOL - 30, 270, 0.12, kayma=30)]
        S.append(Sahne2(sure, kaynak(f"yer{i}", f"yer{i}", -1 if i % 2 == 0 else 1), ust, alt, cubuk=(i, n)))

    # 4) Kolaj (polaroidler videolardan alınan karelerle)
    sure, _ = sure_ve_ses("kolaj", 3.6, ek=0.6)
    kaynaklar = dict(fotolar)
    for i in range(n):
        v = P.get(f"yer{i}", {}).get("video")
        if v:
            k = video_karesi(gk / v)
            if k: kaynaklar[f"yer{i}"] = k
    arka = fotolar["bilet"].resize((W // 6, H // 6)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR).crop((0, 0, W, H)).convert("RGBA")
    arka.alpha_composite(Image.new("RGBA", (W, H), LACI + (150,)))
    baslik = ortala([(yazi("Hangisi senin favorin?", FB, 96), 0.0, 0), (yazi("Numarasını yorumlara yaz", FN, 50, TURUNCU), 0.15, -6)], 150)
    S.append(Sahne2(sure, None, baslik, None, ozel=kolaj_cizici(kaynaklar, Y, arka)))

    # 5) Kapanış
    sure, _ = sure_ve_ses("kapanis", 3.3, ek=0.8)
    logo = Image.open(KOK / "sablon/logo/gezio_tatil_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((560, 300))
    u = ucak(150)
    cagri = [Oge(logo, (W - logo.width) // 2, 330, 0.05, kayma=40)]
    cagri += ortala([(yazi("Bunu birlikte", FB, 104), 0.2, 0), (yazi("gideceğin kişiye", FB, 104, TURUNCU), 0.35, -20),
                     (yazi("gönder", FB, 104, TURUNCU), 0.5, -20),
                     (yazi("Bilet + otel linkleri WhatsApp kanalımızda", FN, 44), 1.6, 40),
                     (hap("@geziotatil  ·  @geziobilet", (255, 255, 255, 50), boy=40), 1.8, 0)], 620)
    def ucak_ciz(kare, t):
        p = ease((t - 0.8) / 0.5)
        if p <= 0: return
        dy = math.sin(t * 4) * 10; im = u.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * p)))
        kare.alpha_composite(im, (int((W - u.width) / 2 + 30 * (1 - p)), int(1240 + dy - 30 * (1 - p))))
    S.append(Sahne2(sure, kaynak("kapanis", "otel", 1), cagri, None, karart=150, sonra=ucak_ciz))
    return S, ses_parcalari

# ---------------- ana akış ----------------
GECIS2 = 0.25

def kare_uret(S, golge):
    onceki = None
    for si, sc in enumerate(S):
        karart = Image.new("RGBA", (W, H), LACI + (sc.karart,)) if sc.karart else None
        k = sc.kaynak
        src = VideoKaynak(k[1], sc.sure) if k and k[0] == "video" else (FotoKaynak(*k[1:]) if k else None)
        son = None
        for fi in range(int(round(sc.sure * FPS))):
            t = fi / FPS; p = t / sc.sure
            kare = src.kare(p).convert("RGBA") if src else Image.new("RGBA", (W, H), LACI + (255,))
            if src and sc.golge: kare.alpha_composite(golge)
            if karart: kare.alpha_composite(karart)
            if sc.ozel: sc.ozel(kare, t)
            if sc.cubuk: ilerleme_cubugu(kare, sc.cubuk[0], sc.cubuk[1], p)
            for o in sc.ogeler: o.ciz(kare, t)
            if sc.altyazi: sc.altyazi.ciz(kare, t)
            if sc.sonra: sc.sonra(kare, t)
            rgb = kare.convert("RGB")
            if onceki is not None and t < GECIS2: rgb = Image.blend(onceki, rgb, ease(t / GECIS2))
            son = rgb
            yield si, t, rgb
        if src: src.kapat()
        onceki = son

def golge2():
    """Üstte isim, ortada-altta altyazı okunsun diye: üst ve alt karartma, orta açık."""
    g = Image.new("L", (1, H))
    for y in range(H):
        a = 0
        if y < 560: a = int(150 * (1 - y / 560))
        if y > 900: a = max(a, int(170 * min(1, (y - 900) / 700)))
        g.putpixel((0, y), a)
    katman = Image.new("RGBA", (W, H), LACI + (0,)); katman.putalpha(g.resize((W, H))); return katman

def fotograflar(fk):
    fotolar = {}
    for ad in ["bilet", "otel", "kapanis"] + [f"yer{i}" for i in range(5)]:
        p = fk / f"{ad}.jpg"
        if p.exists():
            try: fotolar[ad] = kapla(Image.open(p).convert("RGB"), 1.14)
            except Exception: pass
    if "bilet" not in fotolar: raise SystemExit("Fotoğraf yok, gezi reels üretilmedi")
    for ad in ["otel", "kapanis"]: fotolar.setdefault(ad, fotolar["bilet"])
    return fotolar

def main(kimlik, foto_klasoru=None, anlar=None, sesler=None, sessiz=False):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    if V.get("tip") == "ozet" or len([y for y in (V.get("yerler") or []) if y.get("ad")]) < 3:
        print("Gezilecek yer yok (en az 3 gerekir), gezi reels üretilmedi"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    gk = fk / "gezi"; plan = json.load(open(gk / "plan.json", encoding="utf-8"))
    fotolar = fotograflar(fk); golge = golge2()
    for i, ses in enumerate(sesler or plan["sesler"]):
        S, parcalar = sahneler(V, fotolar, plan, gk, ses, sessiz); toplam = sum(s.sure for s in S)
        if anlar:
            bas = 0; hedef = {}
            for si, sc in enumerate(S):
                for a in anlar:
                    if bas <= a < bas + sc.sure: hedef[(si, round((a - bas) * FPS))] = a
                bas += sc.sure
            for si, t, rgb in kare_uret(S, golge):
                a = hedef.get((si, round(t * FPS)))
                if a is not None: rgb.save(klasor / f"_kare_{ses}_{a:05.2f}.png")
            print(ses, "kareler hazır, toplam", round(toplam, 1), "sn"); continue
        ad = "gezi_reel_yazili.mp4" if sessiz else ("gezi_reel.mp4" if i == 0 else f"gezi_reel_{ses}.mp4")
        goruntu = klasor / "_gezi_video.mp4"; gecici = klasor / "_gezi_tmp.mp4"
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
        for _, _, rgb in kare_uret(S, golge): ff.stdin.write(rgb.tobytes())
        ff.stdin.close(); ff.wait()
        if ff.returncode: raise SystemExit("ffmpeg hatası (görüntü)")
        if sessiz:   # sessiz ses izi: müzik Instagram uygulamasından eklenecek
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-shortest",
                                "-movflags", "+faststart", str(gecici)])
            goruntu.unlink(missing_ok=True)
            if r.returncode: raise SystemExit("ffmpeg hatası (yazılı)")
            gecici.replace(klasor / ad); print(f"Gezi reels (yazılı) -> docs/{kimlik}/{ad} ({toplam:.1f} sn, {len(S)} sahne)"); break
        girdiler, filtre = [], []
        for j, (t0, dosya, araliklar) in enumerate(parcalar):
            girdiler += ["-i", str(dosya)]; ms = int(t0 * 1000)
            kesit = "".join(f"[{j}:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[k{j}_{m}];" for m, (a, b) in enumerate(araliklar))
            filtre.append(kesit + "".join(f"[k{j}_{m}]" for m in range(len(araliklar))) +
                          f"concat=n={len(araliklar)}:v=0:a=1,aresample=44100,adelay={ms}|{ms},volume=1.6[a{j}]")
        filtre.append("".join(f"[a{j}]" for j in range(len(parcalar))) + f"amix=inputs={len(parcalar)}:normalize=0,apad[ses]")
        sesdosya = klasor / "_gezi_ses.wav"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + girdiler + ["-filter_complex", ";".join(filtre), "-map", "[ses]",
                            "-t", f"{toplam:.2f}", str(sesdosya)])
        if r.returncode == 0:
            r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-i", str(sesdosya), "-map", "0:v", "-map", "1:a",
                                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-movflags", "+faststart", str(gecici)])
        sesdosya.unlink(missing_ok=True)
        goruntu.unlink(missing_ok=True)
        if r.returncode: raise SystemExit("ffmpeg hatası (ses)")
        gecici.replace(klasor / ad)
        print(f"Gezi reels ({ses}) -> docs/{kimlik}/{ad} ({toplam:.1f} sn, {len(S)} sahne)")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    sesler = a[a.index("--ses") + 1].split(",") if "--ses" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar, sesler, "--yazili" in a)
