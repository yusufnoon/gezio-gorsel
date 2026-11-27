"""Gezio Reels üretici (v2): tam ekran 9:16 (1080x1920), ~13 sn, müzik ritmine göre kesmeler.
Sahneler: 1) şehir + fiyat  2) tarih / normal fiyat / dönüş  3) nerede kalınır  4) gezilecek 3 yer  5) kanal çağrısı
Fotoğraflar: sablon/is/{bilet,otel,kapanis,yer0..4}.jpg (uret.py indirir) ya da --foto <klasör>.
Müzik telifsizdir; burada üretilir (120 BPM, sade ritim + akor).
Kullanım: python reels.py <kimlik> [--foto klasör]"""
import sys, json, math, wave, struct, random, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

KOK = pathlib.Path(__file__).parent
W, H, FPS = 1080, 1920, 30
TURUNCU = (254, 140, 1)
YESIL = (25, 179, 107)
SOL = 80                      # sol kenar boşluğu
SAG = 160                     # sağdaki Reels düğmeleri için boşluk
ALT = 1500                    # yazıların inebileceği en alt nokta (altta açıklama yazısı var)
FB = str(KOK / "sablon/font/baloo-2-800.ttf")
FN = str(KOK / "sablon/font/nunito-800.ttf")

def yaziTipi(yol, boy): return ImageFont.truetype(yol, boy)
def ease(p): p = max(0.0, min(1.0, p)); return 1 - (1 - p) ** 3
def buyuk(s): return str(s).replace("i", "İ").replace("ı", "I").upper()

# ---------------- arka plan ----------------
def kapla(foto, olcek=1.12):
    """Fotoğrafı 9:16'yı tamamen kaplayacak (ve hareket payı kalacak) şekilde ölçekle."""
    o = max(W * olcek / foto.width, H * olcek / foto.height)
    return foto.resize((math.ceil(foto.width * o), math.ceil(foto.height * o)), Image.LANCZOS)

def golge_katmani():
    g = Image.new("L", (1, H))
    for y in range(H):
        a = 0
        if y < 330: a = int(120 * (1 - y / 330))                       # üstte hafif karartma
        if y > 760: a = max(a, int(225 * min(1, (y - 760) / 900)))       # altta yazı alanı
        g.putpixel((0, y), a)
    g = g.resize((W, H))
    katman = Image.new("RGBA", (W, H), (2, 10, 26, 0)); katman.putalpha(g)
    return katman

def arka_kare(bf, p, yon):
    """Ken Burns: sahne boyunca hafif yakınlaşma + yana kayma. p: 0..1"""
    z = 1.0 + 0.07 * p
    kw, kh = W / z, H / z
    sx, sy = bf.width - kw, bf.height - kh
    x = sx * (0.5 + 0.4 * (p - 0.5) * yon); y = sy * 0.5
    return bf.crop((int(x), int(y), int(x + kw), int(y + kh))).resize((W, H), Image.BILINEAR)

# ---------------- yazı öğeleri ----------------
class Oge:
    """Ekrana belirli bir anda kayarak giren tek bir parça (yazı, rozet, logo)."""
    def __init__(self, img, x, y, t0, kayma=70):
        self.img, self.x, self.y, self.t0, self.kayma = img, x, y, t0, kayma
        self.alfa = img.getchannel("A")

    def ciz(self, kare, t):
        p = ease((t - self.t0) / 0.38)
        if p <= 0: return
        img = self.img
        if p < 1:
            img = self.img.copy(); img.putalpha(self.alfa.point(lambda v: int(v * p)))
        kare.alpha_composite(img, (int(self.x), int(self.y + (1 - p) * self.kayma)))

def _ciz(d, metin, f, x, y, renk, aralik):
    if not aralik: d.text((x, y), metin, font=f, fill=renk); return
    for ch in metin:
        d.text((x, y), ch, font=f, fill=renk); x += d.textlength(ch, font=f) + aralik

def yazi(metin, yol, boy, renk=(255, 255, 255), en_fazla=W - SOL - SAG, golge=True, aralik=0):
    f = yaziTipi(yol, boy)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    while d0.textlength(metin, font=f) + aralik * len(metin) > en_fazla and f.size > 20:
        f = yaziTipi(yol, f.size - 4)
    sol, ust, sag, alt = d0.textbbox((0, 0), metin, font=f)
    gen = int(sag - sol + aralik * len(metin)) + 60; yuk = int(alt - ust) + 60
    img = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0))
    if golge:
        g = Image.new("RGBA", (gen, yuk), (0, 0, 0, 0))
        _ciz(ImageDraw.Draw(g), metin, f, 30 - sol, 30 - ust + 4, (0, 0, 0, 170), aralik)
        img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(9)))
    _ciz(ImageDraw.Draw(img), metin, f, 30 - sol, 30 - ust, renk, aralik)
    return img

def hap(metin, renk_zemin, renk_yazi=(255, 255, 255), boy=40):
    f = yaziTipi(FN, boy)
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    l, u, r, a = d0.textbbox((0, 0), metin, font=f)
    gen, yuk = int(r - l) + 56, int(a - u) + 30
    img = Image.new("RGBA", (gen + 60, yuk + 60), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 30, 30 + gen, 30 + yuk), radius=yuk // 2, fill=renk_zemin)
    d.text((30 + 28 - l, 30 + 15 - u), metin, font=f, fill=renk_yazi)
    return img

def ust_ust(spec, alt_y):
    """Öğeleri alttan yukarı diz: spec = [(img, t0, ek_boşluk)] (yukarıdan aşağı sırayla)."""
    y = alt_y; sonuc = []
    for img, t0, bosluk in reversed(spec):
        y -= img.height
        sonuc.append(Oge(img, SOL - 30, y, t0))
        y -= bosluk
    return list(reversed(sonuc))

# ---------------- sahneler ----------------
def tarih_yazisi(V):
    u = str(V.get("ucus", "")).split("\n")[0]
    return u.split(",")[0].strip() if u else ""

def sahneler(V, fotolar):
    S = []
    vz = str(V.get("vize", "")).lower()
    vize = "KİMLİKLE" if "kimlik" in vz else "VİZESİZ" if any(k in vz for k in ("vizesiz", "gerekmez", "gerekmiyor")) else ("KAPIDA VİZE" if "kapıda" in vz else ("E-VİZE" if "e-vize" in vz else ""))
    yon = str(V.get("yon", "Tek yön"))

    # 1) Kanca: şehir + fiyat
    hapler = [hap(buyuk(yon), (255, 255, 255, 60))]
    if vize: hapler.append(hap(vize, YESIL + (255,)))
    satir = Image.new("RGBA", (sum(h.width for h in hapler) - 40 * (len(hapler) - 1), max(h.height for h in hapler)), (0, 0, 0, 0))
    x = 0
    for h in hapler: satir.alpha_composite(h, (x, 0)); x += h.width - 40
    S.append(("bilet", 2.5, ust_ust([
        (yazi(buyuk(V.get("kalkis", "")) + "'DAN", FN, 46, aralik=6), 0.05, 0),
        (yazi(buyuk(V.get("varis", "")), FB, 210), 0.12, -40),
        (yazi(f"{V.get('fiyat','')} TL", FB, 170, TURUNCU), 0.35, -30),
        (satir, 0.6, -30),
    ], ALT)))

    # 2) Uçuş ve normal fiyat
    TL = V.get("tarihler") or []
    if len(TL) > 1:
        oge = [(yazi(f"{len(TL)} FARKLI TARİH", FB, 110), 0.05, 0)]
        oge.append((yazi("   ".join(t.get("tarih", "") + (f" {t['fiyat']}" if t.get("fiyat") else "") for t in TL[:2]), FN, 50, (255, 210, 150)), 0.15, -10))
        if len(TL) > 2:
            oge.append((yazi("   ".join(t.get("tarih", "") + (f" {t['fiyat']}" if t.get("fiyat") else "") for t in TL[2:4]), FN, 50, (255, 210, 150)), 0.2, -14))
    else:
        oge = [(yazi(tarih_yazisi(V) or "Tarihler kanalda", FB, 110), 0.05, 0)]
    alt = " · ".join(x for x in [V.get("havayolu", ""), V.get("aktarma", "")] if x)
    if alt: oge.append((yazi(alt, FN, 46), 0.2, -10))
    if V.get("normal"):
        try:
            n = float(str(V["normal"]).replace(".", "")); f = float(str(V["fiyat"]).replace(".", ""))
            yuzde = round((1 - f / n) * 100)
        except Exception: yuzde = 0
        oge.append((yazi(f"Normalde ~{V['normal']} TL", FN, 52, (215, 222, 235)), 0.45, 10))
        if yuzde > 0: oge.append((hap(f"%{yuzde} DAHA UCUZ", TURUNCU + (255,), boy=56), 0.7, -20))
    if V.get("donus") and len(TL) <= 1:
        oge.append((yazi(f"Dönüş: {V['donus']}", FN, 52, (255, 210, 150)), 0.9, 0))
    S.append((next((k for k in ("yer4", "yer3", "otel") if k in fotolar), "bilet"), 2.5, ust_ust(oge, ALT)))

    # 3) Konaklama
    O = V.get("otel") or {}
    if O.get("enUcuz"):
        bolge = str(O.get("bolge", ""))
        if bolge.isupper(): bolge = " ".join(w[:1] + w[1:].replace("I", "ı").replace("İ", "i").lower() for w in bolge.split())
        S.append(("otel", 2.5, ust_ust([
            (yazi("NEREDE KALINIR?", FN, 44, TURUNCU, aralik=4), 0.05, 0),
            (yazi(f"Gecelik {O['enUcuz']} TL'den", FB, 112), 0.15, -20),
            (yazi(bolge, FN, 48), 0.4, -14),
            (yazi(f"{O.get('tarihler','')} · {O.get('gece', 1)} gece · 2 kişi", FN, 40, (215, 222, 235)), 0.55, -14),
        ], ALT)))

    # 4) Gezilecek 3 yer (hızlı kesmeler)
    Y = (V.get("yerler") or [])[:3]
    for i, y in enumerate(Y):
        S.append((f"yer{i}" if f"yer{i}" in fotolar else "bilet", 1.0, ust_ust([
            (yazi(f"{buyuk(V.get('varisDa','') or V.get('varis',''))} GEZİLECEK  {i+1}/{len(Y)}", FN, 38, TURUNCU, aralik=3), 0.0, 0),
            (yazi(y.get("ad", ""), FB, 120), 0.04, -20),
            (yazi(str(y.get("not", "")).replace("\n", " "), FN, 44), 0.12, -14),
        ], ALT)))

    # 5) Kanal çağrısı
    logo = Image.open(KOK / "sablon/logo/gezio_bilet_yatay_koyu_zemin.png").convert("RGBA")
    logo.thumbnail((620, 400))
    son = [Oge(logo, (W - logo.width) // 2, 520, 0.05, kayma=40)]
    satirlar = [(yazi("Bilet + otel linkleri", FB, 96), 0.25), (yazi("WhatsApp kanalımızda", FB, 96, TURUNCU), 0.4),
                (yazi("Profildeki linkten katıl", FN, 48), 0.65), (hap("@geziobilet  ·  @geziotatil", (255, 255, 255, 50), boy=42), 0.85)]
    y0 = 900
    for img, t0 in satirlar:
        son.append(Oge(img, (W - img.width) // 2, y0, t0)); y0 += img.height - 30
    S.append(("kapanis", 2.5, son))
    return S

# ---------------- müzik ----------------
def muzik(yol, sure, bpm=120):
    sr = 44100; vurus = 60 / bpm; n = int(sr * sure)
    akor = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [261.63, 329.63, 392.0], [196.0, 246.94, 293.66]]
    rnd = random.Random(7); gurultu = [rnd.uniform(-1, 1) for _ in range(4096)]
    veri = bytearray()
    for i in range(n):
        t = i / sr; v = t % vurus; a = akor[int(t / (vurus * 4)) % 4]
        ped = sum(math.sin(2 * math.pi * f * t) * 0.55 + 0.18 * math.sin(4 * math.pi * f * t) for f in a)
        kick = math.sin(2 * math.pi * (55 + 90 * math.exp(-v * 28)) * v) * math.exp(-v * 9) * 1.7
        hat = gurultu[i % 4096] * math.exp(-((t + vurus / 2) % vurus) * 60) * 0.35
        bas = math.sin(2 * math.pi * a[0] / 2 * t) * 0.6 * math.exp(-v * 3)
        genel = min(1, t / 0.4, (sure - t) / 0.8)
        s = max(-1, min(1, (ped * 0.06 + kick * 0.32 + hat * 0.22 + bas * 0.18) * genel))
        veri += struct.pack("<hh", int(s * 30000), int(s * 30000))
    with wave.open(str(yol), "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(veri))

# ---------------- ana akış ----------------
def main(kimlik, foto_klasoru=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    if V.get("tip") == "ozet":
        print("Özet postları için Reels üretilmiyor"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    fotolar = {}
    for ad in ["bilet", "otel", "kapanis"] + [f"yer{i}" for i in range(5)]:
        p = fk / f"{ad}.jpg"
        if p.exists():
            try: fotolar[ad] = kapla(Image.open(p).convert("RGB"))
            except Exception: pass
    if "bilet" not in fotolar:
        raise SystemExit("Fotoğraf yok, Reels üretilmedi")
    for ad in ["otel", "kapanis"]: fotolar.setdefault(ad, fotolar["bilet"])
    S = sahneler(V, fotolar)
    toplam = sum(s[1] for s in S)
    golge = golge_katmani(); karart = Image.new("RGBA", (W, H), (2, 10, 26, 120))
    ses = klasor / "_muzik.wav"; muzik(ses, toplam)
    cikti = klasor / "reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(ses), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(cikti)], stdin=subprocess.PIPE)
    for si, (foto, sure, ogeler) in enumerate(S):
        bf = fotolar.get(foto, fotolar["bilet"]); yon = 1 if si % 2 == 0 else -1
        for k in range(int(round(sure * FPS))):
            t = k / FPS
            kare = arka_kare(bf, t / sure, yon)
            if t < 0.18:   # sahne başında kısa "vuruş" yakınlaşması
                z = 1 + 0.05 * (1 - t / 0.18); bw, bh = int(W * z), int(H * z)
                kare = kare.resize((bw, bh), Image.BILINEAR).crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
            kare = kare.convert("RGBA"); kare.alpha_composite(golge)
            if si == len(S) - 1: kare.alpha_composite(karart)
            for o in ogeler: o.ciz(kare, t)
            ff.stdin.write(kare.convert("RGB").tobytes())
    ff.stdin.close(); ff.wait(); ses.unlink()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    print(f"Reels üretildi -> docs/{kimlik}/reel.mp4 ({toplam:.1f} sn, {len(S)} sahne)")

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None)
