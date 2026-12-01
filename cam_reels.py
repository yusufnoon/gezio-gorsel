"""Cam bilet Reels sahneleri (Yusuf 01.12 02:19: "ilk sayfa bu olsun", hepsini deneyelim).
- bilet_cam: ilk ekran = cam bilet (1 numaralı tasarım), hareketli: uçak kodlar arasında uçar, aktarma çerçevesi çizilir,
  vize rozeti büyüyerek gelir, normal fiyata çizgi çekilir, fiyat sayarak iner, fiyat oturunca camdan ışık geçer.
  Köşede "FIRSAT NO. 014" (tarihsiz). Bilet profil ızgarasının 3:4 alanında (y 240–1680) kalır.
- bilgi_cam: ikinci ekran, bilet alırken önem sırasıyla: uçuş (saat, aktarma, dönüş) → bagaj → vize → nereden alınır.
- yerler_goz: gezilecek yerler tam ekran, göz kırpar gibi kapanıp açılarak (merak: sıradaki yer neresi?).
- renk_tonu: bütün arka planlara ortak ton (sıcak ışık, lacivert gölge). ses: Gezio ses logosu (anons "ding-dong" + uçak).
"""
import math, json, re, wave, struct, random, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import karusel_reels as K
from kapak_tasarim import bilgiler, bayrak_daire
from cam_bilet import f, olc, yaz, sigdir, cam_kart, ayrac, ucak_beyaz, logo_img, BEYAZ, ALTIN, YESIL
from cam_bilet2 import cerceveli, KIRMIZI, SOLUK

W, H, FPS = K.W, K.H, K.FPS
KOK = K.KOK

# ---------------- ortak renk tonu ----------------
def _lut():
    r, g, b = [], [], []
    for v in range(256):
        x = v / 255
        s = x + 0.10 * math.sin((x - 0.5) * math.pi) * (1 - abs(2 * x - 1)) * 1.6   # hafif S eğrisi (kontrast)
        sh, hi = max(0, 1 - x / 0.45), max(0, (x - 0.55) / 0.45)                        # gölge / ışık ağırlığı
        r.append(int(max(0, min(1, s + 0.045 * hi - 0.02 * sh)) * 255))
        g.append(int(max(0, min(1, s + 0.015 * hi - 0.005 * sh)) * 255))
        b.append(int(max(0, min(1, s - 0.035 * hi + 0.05 * sh)) * 255))
    return r + g + b
LUT = _lut()
def renk_tonu(img): return img.convert("RGB").point(LUT)
FF_TON = "curves=r='0/0 0.25/0.22 0.75/0.80 1/1':g='0/0 0.25/0.235 0.75/0.77 1/0.99':b='0/0.03 0.25/0.27 0.75/0.72 1/0.95',eq=saturation=1.08"

# ---------------- fırsat numarası ----------------
NO_DOSYA = KOK / "docs" / "firsat_no.json"
def firsat_no(kimlik, kaydet=True):
    try: M = json.load(open(NO_DOSYA, encoding="utf-8"))
    except (OSError, ValueError): M = {}
    if kimlik in M: return M[kimlik]
    n = max(M.values(), default=0) + 1
    if kaydet and not kimlik.startswith(("TEST", "_")):
        M[kimlik] = n; json.dump(M, open(NO_DOSYA, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return n

# ---------------- ses logosu ----------------
SES = KOK / "sablon" / "ses"
def ses_logosu():
    """Havalimanı anonsu gibi iki tonlu "ding-dong" + kısa uçak geçişi. Bir kez üretilir (sablon/ses/gezio_ding.wav)."""
    yol = SES / "gezio_ding.wav"
    if yol.exists(): return yol
    SES.mkdir(parents=True, exist_ok=True)
    sr, sure = 44100, 2.2; n = int(sr * sure); out = [0.0] * n
    def can(t0, fr, guc):
        for i in range(int(sr * 1.6)):
            j = int(sr * t0) + i
            if j >= n: break
            t = i / sr; env = (min(1, t / 0.006)) * math.exp(-t * 2.6)
            out[j] += guc * env * (math.sin(2 * math.pi * fr * t) + 0.35 * math.sin(2 * math.pi * fr * 2.01 * t) + 0.12 * math.sin(2 * math.pi * fr * 3.02 * t))
    can(0.00, 659.3, 0.30); can(0.42, 523.3, 0.30)                       # mi → do (klasik anons)
    r = random.Random(4); onceki = 0.0
    for i in range(int(sr * 1.3)):                                        # uçak: süzülen hışırtı
        j = int(sr * 0.75) + i
        if j >= n: break
        t = i / 1.3 / sr; a = 0.02 + 0.10 * t * (1 - t) * 4 * 0.5
        onceki = onceki * (0.985 - 0.03 * t) + r.uniform(-1, 1) * 0.08
        out[j] += a * onceki * 3
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, v)) * 30000)) for v in out))
    return yol

# ---------------- yardımcı: katman → kırpılmış öğe ----------------
def katman(ciz):
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ciz(k); bb = k.getbbox()
    if not bb: return None
    return k.crop(bb), bb[0], bb[1]

class Sabit:
    def __init__(self, kat, t0=None, sure=0.4):
        self.img, self.x, self.y = kat; self.t0, self.sure = t0, sure
    def ciz(self, k, t):
        if self.t0 is None: k.alpha_composite(self.img, (self.x, self.y)); return
        p = K.ease((t - self.t0) / self.sure)
        if p <= 0: return
        im = self.img
        if p < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * p)))
        k.alpha_composite(im, (self.x, self.y))

class Silme:
    """Soldan sağa açılan öğe (çerçeve çizilir, çizgi çekilir)."""
    def __init__(self, kat, t0, sure=0.45): self.img, self.x, self.y = kat; self.t0, self.sure = t0, sure
    def ciz(self, k, t):
        p = K.ease((t - self.t0) / self.sure)
        if p <= 0: return
        w = max(1, int(self.img.width * p)); k.alpha_composite(self.img.crop((0, 0, w, self.img.height)), (self.x, self.y))

class Pop(Sabit):
    def ciz(self, k, t):
        p = (t - self.t0) / self.sure
        if p <= 0: return
        if p >= 1: k.alpha_composite(self.img, (self.x, self.y)); return
        c = 1.9; q = p - 1; s = 0.4 + 0.6 * (1 + (c + 1) * q ** 3 + c * q ** 2)
        im = self.img.resize((max(1, int(self.img.width * s)), max(1, int(self.img.height * s))), Image.BILINEAR)
        a = min(1, p * 2.5); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
        k.alpha_composite(im, (self.x + (self.img.width - im.width) // 2, self.y + (self.img.height - im.height) // 2))

class Ucak:
    """Uçuş çizgisi: çizgi uçağın arkasından uzar, uçak soldaki noktadan ortaya süzülür."""
    def __init__(self, x0, x1, y, t0=0.1, sure=1.0, boy=42):
        self.x0, self.x1, self.y, self.t0, self.sure = x0, x1, y, t0, sure; self.u = ucak_beyaz(boy)
    def ciz(self, k, t):
        d = ImageDraw.Draw(k); cx = (self.x0 + self.x1) / 2
        for xx in (self.x0, self.x1): d.ellipse((xx - 7, self.y - 7, xx + 7, self.y + 7), outline=BEYAZ + (255,), width=3)
        p = K.ease((t - self.t0) / self.sure); ux = self.x0 + 10 + (cx - self.x0 - 10) * p
        d.line([(self.x0 + 9, self.y), (ux - 28, self.y)], fill=BEYAZ + (255,), width=3)
        if p >= 1: d.line([(cx + 30, self.y), (self.x1 - 9, self.y)], fill=BEYAZ + (255,), width=3)
        else:
            for xx in range(int(cx + 30), int(self.x1 - 9), 14): d.line([(xx, self.y), (xx + 6, self.y)], fill=(255, 255, 255, 120), width=2)
        k.alpha_composite(self.u, (int(ux - self.u.width / 2), int(self.y - self.u.height / 2)))

class Sayac:
    def __init__(self, cx, y, bas, son, t0, t1, boy, tl_boy):
        self.cx, self.y, self.bas, self.son, self.t0, self.t1, self.boy, self.tb = cx, y, bas, son, t0, t1, boy, tl_boy; self.on = {}
    def ciz(self, k, t):
        p = K.ease((t - self.t0) / (self.t1 - self.t0)) if t > self.t0 else 0
        v = self.son if p >= 1 else round(self.bas + (self.son - self.bas) * p)
        s = K.tlf(v)
        if s not in self.on:
            def c(kk):
                d = ImageDraw.Draw(kk); pf, tf = f("k7", self.boy), f("k7", self.tb)
                g, g2 = olc(d, s, pf), olc(d, "TL", tf); x0 = self.cx - (g + g2 + 14) / 2
                yaz(kk, (x0, self.y - self.boy * 0.12), s, pf, ALTIN); yaz(kk, (x0 + g + 14, self.y + self.boy * 0.42), "TL", tf, ALTIN)
            self.on[s] = katman(c)
        im, x, y = self.on[s]
        if t > self.t1 and t < self.t1 + 0.4:   # oturunca bir kez hafifçe büyüyüp yerine döner
            sc = 1 + 0.08 * math.sin(math.pi * (t - self.t1) / 0.4)
            im2 = im.resize((int(im.width * sc), int(im.height * sc)), Image.BILINEAR)
            k.alpha_composite(im2, (int(x - (im2.width - im.width) / 2), int(y - (im2.height - im.height) / 2))); return
        k.alpha_composite(im, (x, y))

class Parilti:
    """Fiyat oturunca cam biletin üstünden çapraz bir ışık geçer (kart maskesiyle sınırlı)."""
    def __init__(self, maske, xy, t0, sure=0.8):
        self.m, self.xy, self.t0, self.sure = maske, xy, t0, sure
        w, h = maske.size; self.bant = Image.new("L", (w + h, h), 0); d = ImageDraw.Draw(self.bant)
        for i in range(120): d.line([(i + h * 0.0, 0), (i, h)], fill=int(70 * math.sin(math.pi * i / 120)), width=1)
        self.bant = self.bant.filter(ImageFilter.GaussianBlur(10))
    def ciz(self, k, t):
        p = (t - self.t0) / self.sure
        if not 0 < p < 1: return
        w, h = self.m.size; off = int(-200 + (w + 400) * p)
        a = Image.new("L", (w, h), 0); a.paste(self.bant.transform((w, h), Image.AFFINE, (1, -0.45, -off, 0, 1, 0)), (0, 0))
        a = ImageChops.multiply(a, self.m)
        ly = Image.new("RGBA", (w, h), (255, 255, 255, 0)); ly.putalpha(a); k.alpha_composite(ly, self.xy)

# ---------------- arka plan (video ya da foto) ----------------
def video_ya_da_foto(V, fotolar, klasor, sure, ad="bilet"):
    vk = K.video_arka(V, klasor, sure + 1.0, ton=FF_TON) if ad == "bilet" else None
    if vk:
        return lambda p, vk=vk: Image.open(vk[min(len(vk) - 1, int(p * sure * FPS))]).convert("RGB")
    bf = K.kapla(fotolar.get(ad) or fotolar["bilet"], W, H)
    return lambda p: K.kenburns(bf, p, W, H, 1.0, 1.07)

# ---------------- 1) ilk ekran: cam bilet ----------------
def golgele(arka, x, y, w, h):
    """Yusuf 01.12 19:42: cam çerçeveye dokunma; sadece arkadaki videoyu, kartın arkasında yumuşak bir gölgeyle
    hafifçe karart. Görüntü ne kadar açıksa o kadar (en fazla ~%45), koyu görüntüde neredeyse hiç. Bulanıklık yok."""
    import numpy as np
    yy, xx = np.mgrid[0:H, 0:W].astype("float32")
    cx, cy = x + w / 2, y + h / 2
    dx = np.maximum(0, np.abs(xx - cx) - w / 2 + 60) / 260; dy = np.maximum(0, np.abs(yy - cy) - h / 2 + 60) / 260
    maske = np.clip(1 - np.sqrt(dx ** 2 + dy ** 2), 0, 1); maske = maske * maske * (3 - 2 * maske)   # kartın arkası 1, dışa doğru söner
    alt = np.clip((yy - (y + 470)) / 160, 0, 1); alt = alt * alt * (3 - 2 * alt) * maske   # yazıların yoğun olduğu alt yarı
    def f_(p):
        img = arka(p)
        k = img.crop((x, y, x + w, y + h)).resize((24, 40)).convert("L")
        isik = sum(k.getdata()) / (24 * 40 * 255)
        parlak = sorted(k.crop((0, 18, 24, 40)).getdata())[-60] / 255          # alt yarıdaki parlak lekeler (beyaz tekne, kar)
        a = max(0.18, min(0.42, 0.22 + (isik - 0.35) * 0.8))
        a2 = max(0.0, min(0.22, (parlak - 0.55) * 0.6))
        arr = np.asarray(img, dtype="float32") * (1 - a * maske - a2 * alt)[..., None]
        return Image.fromarray(np.clip(arr, 0, 255).astype("uint8"), "RGB")
    return f_

def rozet_etiket(V):
    """Yusuf 01.12 18:52: eski fiyat ve yüzde yok. Rozet: FIRSAT (yedekte UYGUN FİYAT); etiket: "Önümüzdeki 3 ayın en uygun fiyatı" vb."""
    rz = str(V.get("rozet") or ("UYGUN FİYAT" if str(V.get("yedek", "")).lower() in ("1", "true", "evet") else "FIRSAT"))
    et = str(V.get("etiket") or "").strip()
    if et.lower() in ("fiyat düştü!", "fiyat düştü", "fırsat", "firsat"): et = ""   # eski kanca etiketleri
    return K.buyuk(rz), et

def bilet_cam(V, fotolar, klasor):
    B = bilgiler(V); sure = 5.0
    x, y, w, h = 170, 340, 740, 1262          # profil ızgarasının 3:4 alanı: y 240–1680
    arka = golgele(video_ya_da_foto(V, fotolar, klasor, sure), x, y, w, h)
    shade = K.dikey_golge([(0, .6), (.14, .2), (.42, 0), (.72, .12), (1, .8)])
    og = []
    lg = logo_img(250); og.append(Sabit((lg, W // 2 - lg.width // 2, 232)))
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cam_kart(cam, x, y, w, h, kesikler=(150, 760)); bb = cam.getbbox()
    og.append(Sabit((cam.crop(bb), bb[0], bb[1])))
    maske = Image.new("L", (w, h), 0); ImageDraw.Draw(maske).rounded_rectangle((0, 0, w - 1, h - 1), 46, fill=255)
    def ust(k):
        bd = bayrak_daire(B["bayrak"], 74); sf = sigdir(K.buyuk(B["varis"]), "k7", 72, w - 220, 2)
        g = olc(ImageDraw.Draw(k), K.buyuk(B["varis"]), sf, 2); tx = x + (w - g - ((bd.width + 22) if bd else 0)) / 2
        if bd: k.alpha_composite(bd, (int(tx), y + 36)); tx += bd.width + 22
        yaz(k, (tx, y + 40), K.buyuk(B["varis"]), sf, BEYAZ, ar=2)
        ayrac(k, x + 40, x + w - 40, y + 150)
        ry = y + 172
        yaz(k, (x + 46, ry), "NEREDEN", f("b6", 22), SOLUK, ar=3); yaz(k, (x + w - 46, ry), "NEREYE", f("b6", 22), SOLUK, ar=3, hiza="sag")
        kf = f("k7", 124); yaz(k, (x + 42, ry + 22), B["k1"], kf, BEYAZ); yaz(k, (x + w - 42, ry + 22), B["k2"], kf, BEYAZ, hiza="sag")
        yaz(k, (x + 46, ry + 168), K.buyuk(B["kalkis"]), sigdir(K.buyuk(B["kalkis"]), "b6", 26, 220, 3), SOLUK, ar=3)
        yaz(k, (x + w - 46, ry + 168), K.buyuk(B["varis"]), sigdir(K.buyuk(B["varis"]), "b6", 26, 220, 3), SOLUK, ar=3, hiza="sag")
        ayrac(k, x + 40, x + w - 40, y + 400)
        yaz(k, (x + w / 2, y + 418), B["yon"], sigdir(B["yon"], "k7", 136, w - 100), BEYAZ, hiza="orta")
        ayrac(k, x + 56, x + w - 56, y + 760, kesik=True)
        yaz(k, (x + w / 2, y + 786), "TARİH", f("b6", 22), SOLUK, ar=4, hiza="orta")
        tk = tarih_kisa(V); yaz(k, (x + w / 2, y + 814), tk, sigdir(tk, "k7", 82, w - 90, 1), BEYAZ, ar=1, hiza="orta")
        yaz(k, (x + w / 2, y + h - 40), f"FIRSAT NO. {B['no']:03d}", f("b6", 20), (255, 255, 255, 170), ar=5, hiza="orta", golge=False)
    B["no"] = firsat_no(V.get("kimlik", ""), kaydet=not str(V.get("kimlik", "")).startswith("TEST"))
    og.append(Sabit(katman(ust)))
    og.append(Ucak(x + w / 2 - 110, x + w / 2 + 110, y + 172 + 92, 0.15, 1.0))
    akt = "DİREKT UÇUŞ" if B["direkt"] else B["akt"]
    ak = katman(lambda k: cerceveli(k, x + w / 2, y + 578, akt, f("k6", 48), (150, 240, 185) if B["direkt"] else BEYAZ))
    og.append(Silme(ak, 0.55, 0.5))
    if B["vize"]:
        yesil = B["vize"] in ("VİZESİZ", "KİMLİKLE", "KAPIDA VİZE")
        vz = katman(lambda k: cerceveli(k, x + w / 2, y + 578 + 72, B["vize"], f("b6", 28), BEYAZ, px=20, py=8, kalin=0,
                                         dolgu=(YESIL + (235,)) if yesil else (255, 255, 255, 46)))
        og.append(Pop(vz, 1.05, 0.5))
    fs = K.say(B["fiyat"])
    rz, et = rozet_etiket(V)
    # rozet (FIRSAT) fiyatın üstünde, fiyat büyük, etiket altında (eski fiyat / yüzde yok)
    rk = K.hap(rz, "N", 40, K.TURUNCU, px=30, py=9)
    og.append(Pop((rk, int(x + w / 2 - rk.width / 2), y + 914), 1.6, 0.45))
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); s0 = K.tlf(fs)
    boy = 200
    while boy > 120 and olc(d0, s0, f("k7", boy)) + olc(d0, "TL", f("k7", int(boy * 0.36))) + 14 > w - 70: boy -= 4
    og.append(Sayac(x + w / 2, y + 975, 0, fs, 0.3, 1.55, boy, int(boy * 0.36)))
    if et:
        ef = sigdir(et, "k7", 40, w - 70)
        og.append(Sabit(katman(lambda k: yaz(k, (x + w / 2, y + 975 + int(boy * 0.86)), et, ef, ALTIN, hiza="orta")), 1.85, 0.4))
    og.append(Parilti(maske, (x, y), 1.85, 0.85))
    def gon(k):   # fiyattan sonra: gönderilme Instagram'ın en güçlü sinyali
        s1, s2 = "Kiminle gidersin?  ", "Gönder ➤"
        d = ImageDraw.Draw(k); f1, f2 = f("k6", 42), f("k7", 42); g1 = olc(d, s1, f1); g2 = olc(d, "Gönder", f2) + 46
        x0 = W / 2 - (g1 + g2) / 2; yy = y + h + 26
        yaz(k, (x0, yy), s1, f1, BEYAZ)
        kat = Image.new("RGBA", k.size, (0, 0, 0, 0)); ImageDraw.Draw(kat).rounded_rectangle((x0 + g1 - 12, yy - 4, x0 + g1 + g2 + 6, yy + 56), 30, outline=(255, 255, 255, 230), width=2); k.alpha_composite(kat)
        yaz(k, (x0 + g1 + 8, yy), "Gönder", f2, BEYAZ, golge=False)
        u = ucak_beyaz(30); k.alpha_composite(u.rotate(30, expand=True), (int(x0 + g1 + g2 - 40), yy + 8))
    og.append(Sabit(katman(gon), 2.15, 0.4))
    sahne = K.Sahne("bilet", sure, arka, [shade], og)
    sahne.olaylar = [(0.0, "ding"), (0.08, "yazi"), (0.3, "yazi"), (0.15, "vuus"), (0.5, "yazi"), (0.62, "tik"), (0.85, "yazi"),
                     (1.05, "tik"), (1.55, "oturma"), (1.6, "tik"), (2.15, "tik")]
    sahne.muzik_giris = 1.6
    return sahne

# ---------------- 2) bilgiler: önem sırasıyla ----------------
def bilgi_cam(V, fotolar, klasor=None):
    """Bilet alırken bakılan sıra: 1 uçuş (ne zaman, kaç saat/aktarma, dönüş) 2 bagaj (ek ücret) 3 vize 4 nereden alınır (fiyatlar)."""
    B = bilgiler(V)
    TL = [t for t in (V.get("tarihler") or []) if t.get("tarih")]
    satirlar = []
    if len(TL) > 1: ucus = [f"{t['tarih']} · {t.get('fiyat') or V.get('fiyat')} TL" for t in TL[:4]]
    else: ucus = [x for x in str(V.get("ucus", "")).replace("→", "–").split("\n") if x][:2]
    akt_d = str(V.get("aktarma", ""))
    if "·" in akt_d: ucus.append(akt_d.split("·", 1)[1].strip())
    if V.get("donus") and "dönüş" not in str(V.get("yon", "")).lower(): ucus.append(f"Dönüş önerisi: {V['donus']}")
    satirlar.append(("UÇUŞ", ucus))
    if V.get("bagaj"): satirlar.append(("BAGAJ", str(V["bagaj"]).split("\n")[:2]))
    if V.get("vize"): satirlar.append(("VİZE", [" ".join(str(V["vize"]).split("\n"))]))
    fy = [x for x in [f"Skyscanner'da {V['sky']} TL" if V.get("sky") else "", f"Aviasales'te {V['avia']} TL" if V.get("avia") else ""] if x]
    satirlar.append(("NEREDEN ALINIR", (fy or []) + ["Linkler WhatsApp kanalımızda, bağlantı profilde"]))
    vk = sorted((klasor / "_vid").glob("*.jpg")) if klasor and (klasor / "_vid").exists() else []
    kaynak = Image.open(vk[-1]).convert("RGB") if vk else K.kapla(fotolar["bilet"], W, H, 1.0)   # ilk ekranın videosundan devam
    bf = kaynak.resize((W // 12, H // 12), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BILINEAR)
    zemin = Image.blend(bf, Image.new("RGB", (W, H), K.LACI), 0.55)
    og = []
    lg = logo_img(250); og.append(Sabit((lg, W // 2 - lg.width // 2, 232)))
    og.append(Sabit(katman(lambda k: yaz(k, (W / 2, 360), "UÇUŞ BİLGİLERİ", f("k7", 76), BEYAZ, ar=3, hiza="orta")), 0.05, 0.4))
    rota = f"{B['k1']}  —  {B['k2']}   ·   {B['yon']}   ·   {'DİREKT' if B['direkt'] else B['akt']}"
    og.append(Sabit(katman(lambda k: yaz(k, (W / 2, 450), rota, sigdir(rota, "b6", 30, 900, 3), SOLUK, ar=3, hiza="orta")), 0.15, 0.4))
    y = 540
    for i, (et, sat) in enumerate(satirlar):
        hh = 74 + 54 * len(sat)
        def c(k, y=y, et=et, sat=sat, hh=hh):
            cam_kart(k, 90, y, W - 180, hh, r=30)
            yaz(k, (130, y + 26), et, f("b6", 24), ALTIN, ar=4)
            for j, s_ in enumerate(sat): yaz(k, (130, y + 62 + j * 54), s_, sigdir(s_, "k6", 44, W - 280), BEYAZ)
        og.append(Sabit(katman(c), 0.35 + i * 0.32, 0.45)); y += hh + 26
    return K.Sahne("bilgi", 5.2, lambda p: zemin.copy(), [], og)

# ---------------- 3) gezilecek yerler: göz kırpması ----------------
class GozSahne(K.Sahne):
    """Her yer tam ekran; bir sonrakine geçerken göz kapanıp açılır (merak: sıradaki yer neresi?)."""
    def __init__(self, V, fotolar, adet=6, kalis=1.75):
        Y = [(i, y) for i, y in enumerate([y for y in (V.get("yerler") or []) if y.get("ad")][:adet]) if f"yer{i}" in fotolar]
        self.Y = Y; self.kalis = kalis
        super().__init__("yerler", max(1, len(Y)) * kalis + 0.2, None)
        self.bf = [K.kapla(fotolar[f"yer{i}"], W, H) for i, _ in Y]
        varisDa = V.get("varisDa") or (V.get("varis", "") + "'da")
        self.logo = logo_img(250)
        self.ust = katman(lambda k: yaz(k, (W / 2, 346), f"{K.buyuk(varisDa)} GEZİLECEK YERLER", sigdir(f"{K.buyuk(varisDa)} GEZİLECEK YERLER", "b6", 30, 900, 5), BEYAZ, ar=5, hiza="orta"))
        self.yazilar = []
        for n, (i, y) in enumerate(Y):
            def c(k, n=n, y=y):
                yaz(k, (80, 1290), f"{n + 1:02d} / {len(Y):02d}", f("k6", 40), ALTIN, ar=3)
                yaz(k, (80, 1340), K.buyuk(y["ad"]), sigdir(K.buyuk(y["ad"]), "k7", 120, W - 160), BEYAZ)
                yaz(k, (84, 1480), " ".join(str(y.get("not", "")).split()), sigdir(" ".join(str(y.get("not", "")).split()), "b6", 40, W - 170), (255, 255, 255, 230))
            self.yazilar.append(katman(c))
        self.golge = K.dikey_golge([(0, .55), (.2, .05), (.55, .05), (.75, .75), (1, .9)])
    def kare(self, t, T, efekt, cikis=0.0):
        n = min(len(self.Y) - 1, int(t // self.kalis)); tl = t - n * self.kalis
        img = K.kenburns(self.bf[n], min(1, tl / self.kalis), W, H, 1.03, 1.12, 1 if n % 2 else -1)
        ac = min(1, tl / 0.42) if n > 0 else 1.0                       # göz açılır (ilk yer yumuşak geçişle gelir)
        kap = min(1, (self.kalis - tl) / 0.22) if n < len(self.Y) - 1 else 1.0   # göz kapanır
        o = min(ac, kap); o = o * o * (3 - 2 * o)
        if o < 0.98: img = img.filter(ImageFilter.GaussianBlur((1 - o) * 16))
        if efekt: img = efekt.uygula(img, T, tl)
        k = img.convert("RGBA"); k.alpha_composite(self.golge)
        if o < 1:   # göz kapakları: yukarıdan ve aşağıdan kavisli karanlık
            m = Image.new("L", (W, H), 255); d = ImageDraw.Draw(m); ry = H * 0.80 * o
            d.rectangle((0, 0, W, H), fill=255); d.ellipse((-W * 0.35, H / 2 - ry, W * 1.35, H / 2 + ry), fill=0)
            m = m.filter(ImageFilter.GaussianBlur(40)); kapak = Image.new("RGBA", (W, H), (2, 6, 16, 255)); kapak.putalpha(m)
            k.alpha_composite(kapak)
        a = K.ease((tl - 0.18) / 0.35) if n > 0 else K.ease((tl - 0.3) / 0.4)
        a = min(a, kap)
        if cikis: a *= max(0, 1 - cikis)
        k.alpha_composite(self.logo, (W // 2 - self.logo.width // 2, 232))
        im, x, y = self.ust; k.alpha_composite(im, (x, y))
        if a > 0:
            im, x, y = self.yazilar[n]
            if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            k.alpha_composite(im, (x, y + int(24 * (1 - a))))
        return k.convert("RGB")

# =====================================================================================
# 01.12 10:55 — Uçak camı sahnesi, cam otel sayfası, ses tasarımı (Yusuf onayladı)
# =====================================================================================
import numpy as np

def tarih_kisa(V):
    """Çok tarih: "12 · 14 · 19 ARALIK"; tek tarih: "17 OCAK"."""
    return K.buyuk(K.tarih_satiri(V)).replace(", ", " · ")

def ust_serit(B, y=212):
    """Logo altında her sahnede sabit duran satır: fiyat · tek yön (+ aktarmasızsa AKTARMASIZ)."""
    def c(k):
        d = ImageDraw.Draw(k); s1 = f"{B['fiyat']} TL"; s2 = f"  ·  {B['yon']}"
        f1, f2 = f("k7", 54), f("k6", 44)
        g1, g2 = olc(d, s1, f1), olc(d, s2, f2, 1)
        hp = K.hap("AKTARMASIZ", "N", 26, YESIL, px=14, py=5) if B["direkt"] else None
        top = g1 + g2 + ((hp.width + 16) if hp else 0); x = W / 2 - top / 2
        yaz(k, (x, y), s1, f1, ALTIN); yaz(k, (x + g1, y + 8), s2, f2, BEYAZ, ar=1)
        if hp: k.alpha_composite(hp, (int(x + g1 + g2 + 16), y + 14))
    return katman(c)

def _dikey(w, h, ust, alt):
    a = np.linspace(0, 1, h)[:, None, None]; u = np.array(ust, float)[None, None, :]; l = np.array(alt, float)[None, None, :]
    return Image.fromarray(np.repeat((u + (l - u) * a), w, axis=1).astype("uint8"), "RGB")

def _rr_maske(w, h, r, kutu):
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle(kutu, r, fill=255); return m

# ---- uçak camı çizimi (bir kez) ----
OX, OY, OW, OH, OR = 190, 360, 700, 930, 280         # camın iç açıklığı (01.12 11:15: büyük cam, ince çerçeve)
def ucak_cami_katmanlari():
    """Döner: duvar (RGB), çerçeve (RGBA, ortası boş), açıklık maskesi (L, tam kare), cam yansıması (RGBA)."""
    duvar = _dikey(W, H, (58, 78, 102), (16, 28, 48)).convert("RGBA")
    hale = Image.new("L", (W, H), 0); ImageDraw.Draw(hale).rounded_rectangle((OX - 120, OY - 120, OX + OW + 120, OY + OH + 120), OR + 100, fill=100)
    hale = hale.filter(ImageFilter.GaussianBlur(70)); duvar.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", (W, H), (235, 242, 250)).split(), hale)))
    duvar = duvar.convert("RGB")
    cer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for pay, r_ek, ust, alt in [(64, 60, (214, 222, 232), (120, 136, 155)),     # dış kasa (ince)
                                (44, 40, (150, 164, 182), (236, 241, 246)),     # iç sırt (ışık alttan)
                                (22, 20, (238, 242, 246), (168, 182, 198)),     # iç dudak
                                (8, 7, (96, 112, 132), (60, 74, 94))]:          # açıklığın gölgeli kenarı
        m = _rr_maske(W, H, OR + r_ek, (OX - pay, OY - pay, OX + OW + pay, OY + OH + pay)).filter(ImageFilter.GaussianBlur(2.2))
        g = _dikey(W, H, ust, alt).convert("RGBA"); g.putalpha(m); cer.alpha_composite(g)
    acik = _rr_maske(W, H, OR, (OX, OY, OX + OW, OY + OH))
    cer.putalpha(ImageChops.subtract(cer.getchannel("A"), acik))
    # kasa gölgesi duvara
    sh = _rr_maske(W, H, OR + 60, (OX - 64, OY - 50, OX + OW + 64, OY + OH + 90)).filter(ImageFilter.GaussianBlur(26))
    golge = Image.new("RGBA", (W, H), (4, 10, 22, 0)); golge.putalpha(sh.point(lambda v: v * 120 // 255))
    alt_kat = Image.new("RGBA", (W, H), (0, 0, 0, 0)); alt_kat.alpha_composite(golge); alt_kat.alpha_composite(cer)
    yans = Image.new("L", (OW, OH), 0); d = ImageDraw.Draw(yans)
    d.polygon([(OW * 0.05, 0), (OW * 0.42, 0), (OW * 0.05, OH * 0.55), (0, OH * 0.55)], fill=34)
    yans = yans.filter(ImageFilter.GaussianBlur(30)); ycam = Image.new("RGBA", (OW, OH), (255, 255, 255, 0)); ycam.putalpha(yans)
    return duvar, alt_kat, acik, ycam

def perde(b):
    """Perde (b: 0 tam açık … 1 tam kapalı). Açıkken üstte ince bir kısmı görünür (gerçek uçak camındaki gibi)."""
    h = int(26 + (OH + 30) * b)
    p = _dikey(OW + 40, h, (188, 199, 212), (150, 164, 180)).convert("RGBA"); d = ImageDraw.Draw(p)
    for yy in range(14, h - 24, 22): d.line([(0, yy), (OW + 40, yy)], fill=(255, 255, 255, 26), width=2)
    d.rectangle((0, h - 24, OW + 40, h), fill=(118, 132, 150, 255)); d.line([(0, h - 24), (OW + 40, h - 24)], fill=(230, 236, 242, 255), width=3)
    d.rounded_rectangle(((OW + 40) / 2 - 60, h - 20, (OW + 40) / 2 + 60, h - 6), 7, fill=(92, 106, 124, 255))
    return p

# ---- ikonlar (zeminin tersi renkte, ince çizgi) ----
KREM_IK = (240, 236, 226)
def ikon(tur, boyut=58, r=KREM_IK):
    s = 58; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = 4; c = r + (255,)
    if tur == "takvim":
        d.rounded_rectangle((5, 10, s - 5, s - 5), 8, outline=c, width=w); d.line([(5, 22), (s - 5, 22)], fill=c, width=w)
        d.line([(18, 4), (18, 15)], fill=c, width=w); d.line([(s - 18, 4), (s - 18, 15)], fill=c, width=w)
        for x in (17, 29, 41):
            for y in (31, 43): d.rectangle((x - 2, y - 2, x + 2, y + 2), fill=c)
    elif tur == "bavul":
        d.rounded_rectangle((8, 16, s - 8, s - 6), 8, outline=c, width=w); d.rounded_rectangle((20, 6, s - 20, 17), 4, outline=c, width=w)
        d.line([(22, 24), (22, s - 14)], fill=c, width=w); d.line([(s - 22, 24), (s - 22, s - 14)], fill=c, width=w)
    elif tur == "pasaport":
        d.rounded_rectangle((10, 4, s - 10, s - 4), 6, outline=c, width=w); d.ellipse((s / 2 - 11, 15, s / 2 + 11, 37), outline=c, width=3)
        d.line([(s / 2 - 11, 26), (s / 2 + 11, 26)], fill=c, width=2); d.line([(20, s - 14), (s - 20, s - 14)], fill=c, width=w)
    elif tur == "saat":
        d.ellipse((5, 5, s - 5, s - 5), outline=c, width=w); d.line([(s / 2, s / 2), (s / 2, 15)], fill=c, width=w); d.line([(s / 2, s / 2), (s / 2 + 12, s / 2 + 6)], fill=c, width=w)
    return im if boyut == s else im.resize((boyut, boyut), Image.LANCZOS)

def bagaj_kisa(V):
    b = str(V.get("bagaj", "")).lower(); kg = re.findall(r"(\d+)\s*kg", b)
    if re.search(r"valiz dahil|bagaj dahil|\d+\s*kg valiz|bagaj hakkı", b) and kg: return f"Valiz {kg[-1]} kg"
    if kg: return f"Kabin {kg[0]} kg"
    return (str(V.get("bagaj", "")).split("\n")[0][:16]) or "–"

def ucus_kisa(V, B):
    m = re.search(r"\b(\d{1,2}:\d{2})\b", str(V.get("ucus", "")))
    if m: return f"Kalkış {m.group(1)}"
    return "Direkt" if B["direkt"] else tr_baslik(B["akt"])

def tr_baslik(s):
    """Türkçe büyük/küçük harf: KAPIDA VİZE → Kapıda Vize, ARALIK → Aralık."""
    k = str(s).replace("I", "ı").replace("İ", "i").lower()
    return " ".join((w[0].replace("i", "İ").replace("ı", "I").upper() + w[1:]) if w else w for w in k.split(" "))

def ikon_satiri(V, B, y=1556):
    vz = tr_baslik(B["vize"]) if B["vize"] else "–"
    ogeler = [("takvim", "TARİH", tr_baslik(tarih_kisa(V))), ("bavul", "BAGAJ", bagaj_kisa(V)),
              ("pasaport", "VİZE", vz), ("saat", "UÇUŞ", ucus_kisa(V, B))]
    def c(k):
        kol = (W - 120) / 4
        for i, (ik, et, de) in enumerate(ogeler):
            cx = 60 + kol * i + kol / 2
            im = ikon(ik, 40); k.alpha_composite(im, (int(cx - im.width / 2), y))
            yaz(k, (cx, y + 48), et, f("b6", 16), (240, 236, 226, 170), ar=3, hiza="orta", golge=False)
            yaz(k, (cx, y + 70), de, sigdir(de, "k6", 26, kol - 20), KREM_IK, hiza="orta", golge=False)
        ImageDraw.Draw(k).line([(120, y - 22), (W - 120, y - 22)], fill=(240, 236, 226, 50), width=2)
    return katman(c)

class UcakCamiSahne(K.Sahne):
    """Gezilecek yerler uçak camından: perde iner, kalkar, her seferinde yeni yer. Üstte logo + fiyat şeridi, altta ikonlar."""
    def __init__(self, V, fotolar, adet=6, kalis=1.9):
        B = bilgiler(V)
        self.Y = [(i, y) for i, y in enumerate([y for y in (V.get("yerler") or []) if y.get("ad")][:adet]) if f"yer{i}" in fotolar]
        self.kalis = kalis
        super().__init__("yerler", max(1, len(self.Y)) * kalis + 0.15, None)
        self.duvar, self.cerceve, self.acik, self.yans = ucak_cami_katmanlari()
        self.foto = [K.kapla(fotolar[f"yer{i}"], OW, OH, 1.12) for i, _ in self.Y]
        lg = logo_img(220); self.logo = (lg, W // 2 - lg.width // 2, 92)
        self.serit = ust_serit(B); self.ikonlar = ikon_satiri(V, B)
        self.adlar = []
        for n, (i, y) in enumerate(self.Y):
            def c(k, n=n, y=y):
                yaz(k, (W / 2, OY + OH + 100), f"{n + 1:02d} / {len(self.Y):02d}", f("b6", 26), ALTIN, ar=5, hiza="orta")
                ad = K.buyuk(y["ad"]); yaz(k, (W / 2, OY + OH + 130), ad, sigdir(ad, "k7", 72, W - 140, 1), BEYAZ, ar=1, hiza="orta")
            self.adlar.append(katman(c))
        self.olaylar = []
        for n in range(len(self.Y)):
            self.olaylar += [(n * kalis + (0.12 if n == 0 else 0.0), "perde"), (n * kalis + 0.4, "tik")]
            if n < len(self.Y) - 1: self.olaylar.append(((n + 1) * kalis - 0.32, "perde"))
    def b_degeri(self, n, tl):
        acil = 0.12 if n == 0 else 0.0
        if tl < acil: return 1.0
        if tl < acil + 0.42: return 1 - K.ease((tl - acil) / 0.42)
        if n < len(self.Y) - 1 and tl > self.kalis - 0.32: p = (tl - (self.kalis - 0.32)) / 0.32; return p * p * (3 - 2 * p)
        return 0.0
    def kare(self, t, T, efekt, cikis=0.0):
        n = min(len(self.Y) - 1, int(t // self.kalis)); tl = t - n * self.kalis
        k = self.duvar.copy()
        foto = K.kenburns(self.foto[n], min(1, tl / self.kalis), OW, OH, 1.0, 1.08, 1 if n % 2 else -1)
        if efekt and isinstance(efekt, K.Kar): foto = efekt.uygula(foto, T, tl)   # kar camın dışında yağar
        k.paste(foto, (OX, OY), self.acik.crop((OX, OY, OX + OW, OY + OH)))
        k = k.convert("RGBA")
        b = self.b_degeri(n, tl); p = perde(max(0.0, min(1.0, b)))
        kat = Image.new("RGBA", (OW + 40, OH), (0, 0, 0, 0)); kat.alpha_composite(p.crop((0, max(0, p.height - OH), OW + 40, p.height)), (0, 0))
        m = self.acik.crop((OX - 20, OY, OX + OW + 20, OY + OH)); kat.putalpha(ImageChops.multiply(kat.getchannel("A"), m))
        k.alpha_composite(kat, (OX - 20, OY)); k.alpha_composite(self.yans, (OX, OY))
        k.alpha_composite(self.cerceve)
        a = 1 - cikis if cikis else 1.0
        for im, x, y in (self.logo, self.serit, self.ikonlar):
            if a < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
            k.alpha_composite(im, (x, y))
        ga = K.ease((tl - 0.3) / 0.35) * (1 - (self.b_degeri(n, tl) if tl > self.kalis / 2 else 0)) * a
        if ga > 0:
            im, x, y = self.adlar[n]
            if ga < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * ga)))
            k.alpha_composite(im, (x, y + int(16 * (1 - ga))))
        return k.convert("RGB")

class OtelCamSahne(K.Sahne):
    """Nerede kalınır: otel fotoğrafı üstünde cam kart, oteller daktiloyla yazılır gibi tek tek gelir."""
    def __init__(self, V, fotolar, adet=5):
        B = bilgiler(V); O = V.get("otel") or {}; self.L = (O.get("liste") or [])[:adet]
        super().__init__("otel", 4.2 + 0.32 * len(self.L), None)
        bf = K.kapla(fotolar.get("otel") or fotolar["bilet"], W, H, 1.06)
        self.bf = Image.blend(bf, Image.new("RGB", bf.size, K.LACI), 0.42)
        lg = logo_img(220); self.sabit = [(lg, W // 2 - lg.width // 2, 92), ust_serit(B)]
        self.sabit.append(katman(lambda k: yaz(k, (W / 2, 330), "NEREDE KALINIR?", f("k7", 78), BEYAZ, ar=2, hiza="orta")))
        alt = " · ".join(x for x in [K.buyuk(V.get("varis", "")), K.buyuk(O.get("tarihler", "")), f"{O.get('gece', 1)} GECE", f"{O.get('kisi', 2)} KİŞİ"] if x)
        self.sabit.append(katman(lambda k: yaz(k, (W / 2, 428), alt, sigdir(alt, "b6", 26, 880, 4), SOLUK, ar=4, hiza="orta")))
        sh = 116; self.kart_y = 500; kh = 40 + sh * len(self.L) + 70
        self.kart = katman(lambda k: cam_kart(k, 80, self.kart_y, W - 160, kh, r=36))
        self.satirlar = []
        for i, o in enumerate(self.L):
            def c(k, i=i, o=o):
                y = self.kart_y + 30 + i * sh
                if i: ImageDraw.Draw(k).line([(120, y - 4), (W - 120, y - 4)], fill=(255, 255, 255, 50), width=2)
                ad = str(o.get("ad", "")); yaz(k, (120, y + 12), ad, sigdir(ad, "k6", 42, 560), BEYAZ)
                x = 120
                for et, dol in [(o.get("puan"), (255, 255, 255, 60)), (o.get("kampanya"), K.TURUNCU + (230,))]:
                    if et:
                        hp = K.hap(str(et), "M", 20, dol, px=12, py=4); k.alpha_composite(hp, (x, y + 66)); x += hp.width + 8
                fy = f"{o.get('fiyat', '')} TL"; yaz(k, (W - 120, y + 14), fy, f("k7", 50), ALTIN, hiza="sag")
                yaz(k, (W - 120, y + 70), "gecelik", f("b5", 22), SOLUK, hiza="sag")
            self.satirlar.append(katman(c))
        self.dip = katman(lambda k: yaz(k, (W / 2, self.kart_y + kh - 50), "Otel linkleri WhatsApp kanalımızda", f("b6", 24), SOLUK, ar=2, hiza="orta"))
        ty = self.kart_y + kh + 60   # sayfanın alt yarısı: takip çağrısı (Yusuf 01.12)
        def tk(k):
            cam_kart(k, 80, ty, W - 160, 330, r=36)
            yaz(k, (W / 2, ty + 40), "TAKİP ETMEYİ UNUTMA", f("k7", 64), BEYAZ, ar=2, hiza="orta")
            yaz(k, (W / 2, ty + 120), "Uygun biletleri ve otelleri ilk sen gör", f("b6", 30), SOLUK, ar=1, hiza="orta")
            gw = 330
            for j, h_ in enumerate(["@geziobilet", "@geziotatil"]):
                x0 = W / 2 - gw - 10 + j * (gw + 20); kat = Image.new("RGBA", k.size, (0, 0, 0, 0))
                ImageDraw.Draw(kat).rounded_rectangle((x0, ty + 196, x0 + gw, ty + 274), 39, outline=(255, 255, 255, 230), width=2); k.alpha_composite(kat)
                yaz(k, (x0 + gw / 2, ty + 210), h_, f("k7", 42), ALTIN if j == 0 else BEYAZ, hiza="orta", golge=False)
        self.takip = katman(tk); self.takip_t = 0.9 + len(self.L) * 0.32
        self.sure = max(self.sure, self.takip_t + 2.2)
        self.olaylar = [(0.45 + i * 0.32, "tik") for i in range(len(self.L))] + [(self.takip_t, "yazi")]
    def kare(self, t, T, efekt, cikis=0.0):
        img = K.kenburns(self.bf, min(1, t / self.sure), W, H, 1.0, 1.06)
        if efekt: img = efekt.uygula(img, T, t)
        k = img.convert("RGBA"); a = 1 - cikis
        def koy(im, x, y, al):
            if al <= 0: return
            if al < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
            k.alpha_composite(im, (x, y))
        for im, x, y in self.sabit: koy(im, x, y, a)
        koy(*self.kart, K.ease(t / 0.35) * a)
        for i, (im, x, y) in enumerate(self.satirlar): koy(im, x, y, K.ease((t - 0.45 - i * 0.32) / 0.3) * a)
        koy(*self.dip, K.ease((t - 0.6 - len(self.L) * 0.32) / 0.4) * a)
        im, x, y = self.takip; al = K.ease((t - self.takip_t) / 0.45) * a
        if al > 0:
            if al < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * al)))
            k.alpha_composite(im, (x, y + int(30 * (1 - al))))
        return k.convert("RGB")

# ---------------- ses tasarımı ----------------
SR = 44100
def _gurultu(n, tohum): return np.random.default_rng(tohum).uniform(-1, 1, n)
def _yuksek_gecir(x, a=0.85):
    y = np.empty_like(x); p = 0.0; px = 0.0
    for i, v in enumerate(x): p = a * (p + v - px); px = v; y[i] = p
    return y
def _alcak(x, a):
    y = np.empty_like(x); p = 0.0
    for i, v in enumerate(x): p += a * (v - p); y[i] = p
    return y
def ses_tik(tohum=0):
    n = int(SR * 0.035); x = _yuksek_gecir(_gurultu(n, tohum)) * np.exp(-np.arange(n) / (SR * 0.004))
    t = np.arange(n) / SR; x += 0.35 * np.sin(2 * np.pi * (1900 + 300 * (tohum % 3)) * t) * np.exp(-t / 0.006)
    return 0.32 * x
def ses_vuus(sure=1.0, tohum=1):
    n = int(SR * sure); x = _alcak(_gurultu(n, tohum), 0.08); t = np.linspace(0, 1, n)
    return 0.55 * x * np.sin(np.pi * t) ** 1.5
def ses_cizik():
    n = int(SR * 0.22); x = _yuksek_gecir(_gurultu(n, 7), 0.6); t = np.linspace(0, 1, n)
    return 0.18 * x * np.sin(np.pi * t)
def ses_oturma():
    n = int(SR * 0.35); t = np.arange(n) / SR
    x = 0.55 * np.sin(2 * np.pi * 95 * t) * np.exp(-t / 0.08) + 0.25 * np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.05)
    tk = ses_tik(5); x[:len(tk)] += tk
    return x
def ses_perde(tohum=3):
    n = int(SR * 0.34); x = _alcak(_gurultu(n, tohum), 0.25); t = np.linspace(0, 1, n)
    x = x * np.sin(np.pi * t) ** 0.8 * 0.5
    for i in range(6): j = int(n * (0.1 + i * 0.13)); x[j:j + 200] += ses_tik(i)[:len(x[j:j + 200])] * 0.4
    return x

def ses_izi(olaylar, toplam):
    """olaylar: [(saniye, tür)] → mono numpy dizi. Ding ses_logosu()'ndan okunur."""
    n = int(SR * (toplam + 1)); iz = np.zeros(n)
    def wav(ad):
        p = KOK / "sablon" / "ses" / ad
        if not p.exists(): return None
        with wave.open(str(p)) as w: return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(float) / 32768
    ding = wav("px_ding.wav")
    if ding is None: ding = wav(ses_logosu().name)
    tikler = [x for x in (wav(f"px_tik{i}.wav") for i in range(8)) if x is not None]
    gercek = {"vuus": wav("px_vuus.wav"), "perde": wav("px_perde.wav"), "kasa": wav("px_kasa.wav")}
    tik = lambda k: tikler[k % len(tikler)] * 0.8 if tikler else ses_tik(k)
    tohum = 0
    for t0, tur in olaylar:
        tohum += 1
        if tur == "oturma":   # fiyat oturunca: tok vuruş + kasa zili
            s = ses_oturma() * 0.7
            if gercek["kasa"] is not None:
                a = int(SR * t0); k = gercek["kasa"] * 0.55; iz[a:a + len(k)] += k[:max(0, n - a)]
        else:
            s = {"ding": ding * 0.9, "tik": tik(tohum),
                 "vuus": gercek["vuus"] * 0.6 if gercek["vuus"] is not None else ses_vuus(1.0, tohum),
                 "cizik": ses_cizik(),
                 "perde": gercek["perde"] * 0.7 if gercek["perde"] is not None else ses_perde(tohum)}.get(tur)
        if tur == "yazi":   # daktilo: satır gelirken 3–4 hızlı tık
            for j in range(4):
                s_ = tik(tohum * 7 + j); a = int(SR * (t0 + j * 0.065)); iz[a:a + len(s_)] += s_[:max(0, n - a)]
            continue
        if s is None: continue
        a = int(SR * t0); iz[a:a + len(s)] += s[:max(0, n - a)]
    return np.clip(iz[:int(SR * toplam)], -1, 1)

def muzik_baslangici(parca):
    """Parçanın hareketli kısmının başladığı yer (müzik fiyat oturunca bu noktadan girer)."""
    import subprocess
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(parca), "-t", "40", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, dtype="<i2").astype(float); p = 4000
        rms = np.array([np.sqrt(np.mean(x[i:i + p] ** 2)) for i in range(0, len(x) - p, p)])
        if not len(rms): return 0.0
        esik = np.percentile(rms, 70) * 0.85
        i = int(np.argmax(rms >= esik)); return max(0.0, i * 0.5 - 0.2)
    except Exception: return 0.0
