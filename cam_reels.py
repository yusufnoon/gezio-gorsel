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
        im, x, y = self.on[s]; k.alpha_composite(im, (x, y))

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
def bilet_cam(V, fotolar, klasor):
    B = bilgiler(V); sure = 5.0
    arka = video_ya_da_foto(V, fotolar, klasor, sure)
    shade = K.dikey_golge([(0, .6), (.14, .2), (.42, 0), (.72, .12), (1, .8)])
    x, y, w, h = 170, 370, 740, 1220          # profil ızgarasının 3:4 alanı: y 240–1680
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
        yaz(k, (x + w / 2, y + 814), B["tarih"], sigdir(B["tarih"], "k7", 82, w - 90, 1), BEYAZ, ar=1, hiza="orta")
        yaz(k, (x + w / 2, y + h - 52), f"FIRSAT NO. {B['no']:03d}", f("b6", 20), (255, 255, 255, 170), ar=5, hiza="orta", golge=False)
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
    fs, ns = K.say(B["fiyat"]), K.say(B["normal"])
    py = y + 920
    if ns > fs:
        s_ = f"~{B['normal']} TL"
        nk = katman(lambda k: yaz(k, (x + w / 2 - olc(ImageDraw.Draw(k), s_, f("k6", 46)) / 2, py), s_, f("k6", 46), (255, 255, 255, 205)))
        og.append(Sabit(nk, 0.25, 0.35))
        cz = katman(lambda k: ImageDraw.Draw(k).line([(nk[1] - 6, nk[2] + nk[0].height // 2 + 2), (nk[1] + nk[0].width + 6, nk[2] + nk[0].height // 2 + 2)], fill=KIRMIZI + (255,), width=5))
        og.append(Silme(cz, 1.25, 0.4)); py += 58
    og.append(Sayac(x + w / 2, py, ns if ns > fs else 0, fs, 0.3, 1.75, 140, 58))
    og.append(Parilti(maske, (x, y), 1.85, 0.85))
    return K.Sahne("bilet", sure, arka, [shade], og)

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
