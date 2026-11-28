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

def sahneler(V, fotolar):
    S = []
    sehir = V.get("varis", "")
    Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:5]
    n = len(Y)

    # 1) Kanca: en etkileyici yer (listenin ilki) + soru, ilk karede ekranda
    kanca_foto = "yer0" if "yer0" in fotolar else "bilet"
    S.append(Sahne(2.4, kanca_foto, ust_ust([
        (yazi("Buraya gitmek", FB, 132), 0.0, 0),
        (yazi("ister misin?", FB, 132, TURUNCU), 0.12, -44),
        (yazi(f"{Y[0]['ad']} · {sehir}", FN, 50, KREM), 0.45, -18),
    ], ALT), yon=1, z=(1.0, 1.16)))

    # 2) Bilet: fiyat normalden aşağı sayarak iner
    try:
        fiyat_s = float(str(V.get("fiyat", "")).replace(".", "")); normal_s = float(str(V.get("normal", "")).replace(".", ""))
    except ValueError:
        fiyat_s = normal_s = 0
    fiyat_img = yazi(f"{V.get('fiyat', '')} TL", FB, 180, TURUNCU)
    fiyat_oge = [(yazi(f"{V.get('kalkis', '')} – {sehir}", FN, 54), 0.05, 0),
                 (fiyat_img, 0.15, -36)]
    alt = " · ".join(x for x in [str(V.get("yon", "")), tarihler(V)] if x)
    if alt: fiyat_oge.append((yazi(alt, FN, 50), 0.9, -24))
    if normal_s > fiyat_s > 0:
        fiyat_oge.append((ustu_cizili(f"Normalde ~{V['normal']} TL"), 1.15, -6))
        yuzde = round((1 - fiyat_s / normal_s) * 100)
        if yuzde > 0: fiyat_oge.append((hap(f"%{yuzde} DAHA UCUZ", YESIL + (255,), boy=50), 1.4, -10))
    ogeler = ust_ust([(hap("BİLET", TURUNCU + (255,), boy=40), 0.0, 0)] + fiyat_oge, ALT)
    if normal_s > fiyat_s > 0:   # fiyat yazısı yerine sayaç
        sabit = ogeler[2]; ogeler[2] = Sayac(sabit.x, sabit.y, 0.15, 0.95, normal_s, fiyat_s)
    S.append(Sahne(3.2, "kapanis" if "kapanis" in fotolar else "bilet", ogeler, yon=-1, karart=90))

    # 3) Yerler: yavaş, tek tek
    for i, y in enumerate(Y):
        nt = " ".join(str(y.get("not", "")).split())
        bas = [(hap("GİDERSEN ŞUNLARI KAÇIRMA", LACI + (200,), boy=36), 0.05, 0)] if i == 0 else []
        oge = ust_ust(bas + [(rozet(i + 1), 0.15, 0 if not bas else -6), (yazi(y["ad"], FB, 124), 0.3, -16)]
                      + ([(yazi(nt, FN, 50, KREM), 0.55, -14)] if nt else [])
                      + [(eklendi_hap(), 1.6, 4)], ALT)
        S.append(Sahne(YER_SURE, f"yer{i}", oge, yon=-1 if i % 2 == 0 else 1, cubuk=(i, n)))

    # 4) Polaroid kolajı
    arka = fotolar["bilet"].resize((W // 6, H // 6)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR).crop((0, 0, W, H)).convert("RGBA")
    arka.alpha_composite(Image.new("RGBA", (W, H), LACI + (150,)))
    baslik = ortala([(yazi("Hangisi senin favorin?", FB, 96), 0.0, 0),
                     (yazi("Numarasını yorumlara yaz", FN, 50, TURUNCU), 0.15, -6)], 150)
    S.append(Sahne(4.0, None, baslik, ozel=kolaj_cizici(fotolar, Y, arka)))

    # 5) Gönder çağrısı
    logo = Image.open(KOK / "sablon/logo/gezio_tatil_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((560, 300))
    u = ucak(150)
    cagri = [Oge(logo, (W - logo.width) // 2, 330, 0.05, kayma=40)]
    cagri += ortala([(yazi("Bunu birlikte", FB, 104), 0.35, 0),
                     (yazi("gideceğin kişiye", FB, 104, TURUNCU), 0.5, -20),
                     (yazi("gönder", FB, 104, TURUNCU), 0.65, -20),
                     (yazi("Bilet + otel linkleri WhatsApp kanalımızda", FN, 44), 1.2, 40),
                     (hap("@geziotatil  ·  @geziobilet", (255, 255, 255, 50), boy=40), 1.45, 0)], 620)
    def ucak_ciz(kare, t):
        p = ease((t - 0.9) / 0.5)
        if p <= 0: return
        dy = math.sin(t * 4) * 10; im = u.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * p)))
        kare.alpha_composite(im, (int((W - u.width) / 2 + 30 * (1 - p)), int(1240 + dy - 30 * (1 - p))))
    S.append(Sahne(3.3, "otel" if "otel" in fotolar else "bilet", cagri, karart=150, ozel=None, cubuk=None))
    S[-1].sonra = ucak_ciz
    return S

# ---------------- müzik ----------------
def muzik(yol, sure, bpm=96):
    """Yumuşak, neşeli telifsiz fon: ped + hafif ritim + çan sesi arpej (sekizlik)."""
    sr = 44100; vurus = 60 / bpm; sekiz = vurus / 2; n = int(sr * sure)
    akor = [[261.63, 329.63, 392.0], [220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]]
    rnd = random.Random(11); gurultu = [rnd.uniform(-1, 1) for _ in range(4096)]
    tablo = [math.sin(2 * math.pi * i / 4096) for i in range(4096)]
    sn = lambda f, t: tablo[int(f * t * 4096) % 4096]
    veri = bytearray()
    for i in range(n):
        t = i / sr; v = t % vurus; a = akor[int(t / (vurus * 4)) % 4]
        ped = sum(sn(f, t) for f in a) * 0.5
        k = int(t / sekiz); e = t - k * sekiz
        nota = a[(0, 1, 2, 1)[k % 4]] * 2
        can = (sn(nota, t) + 0.35 * sn(nota * 2.01, t)) * math.exp(-e * 7)
        kick = sn(50 + 60 * math.exp(-v * 25), v) * math.exp(-v * 10) if int(t / vurus) % 2 == 0 else 0
        hat = gurultu[i % 4096] * math.exp(-((t + vurus / 2) % vurus) * 70) * 0.25
        bas = sn(a[0] / 2, t) * 0.55 * math.exp(-v * 2.5)
        genel = min(1, t / 0.6, (sure - t) / 1.2)
        s = max(-1, min(1, (ped * 0.05 + can * 0.16 + kick * 0.2 + hat * 0.12 + bas * 0.16) * genel))
        veri += struct.pack("<hh", int(s * 30000), int(s * 30000))
    with wave.open(str(yol), "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(veri))

# ---------------- ana akış ----------------
def kare_uret(S, fotolar, golge):
    """Her kareyi sırayla verir. Yer sahneleri arasında GECIS saniyelik yumuşak geçiş yapılır."""
    onceki = None
    for si, sc in enumerate(S):
        karart = Image.new("RGBA", (W, H), LACI + (sc.karart,)) if sc.karart else None
        son = None
        for k in range(int(round(sc.sure * FPS))):
            t = k / FPS; p = t / sc.sure
            if sc.foto:
                kare = yavas_kare(fotolar.get(sc.foto, fotolar["bilet"]), p, sc.yon, *sc.z).convert("RGBA")
                kare.alpha_composite(golge)
            else:
                kare = Image.new("RGBA", (W, H), LACI + (255,))
            if karart: kare.alpha_composite(karart)
            if sc.ozel: sc.ozel(kare, t)
            if sc.cubuk: ilerleme_cubugu(kare, sc.cubuk[0], sc.cubuk[1], p)
            for o in sc.ogeler: o.ciz(kare, t)
            if getattr(sc, "sonra", None): sc.sonra(kare, t)
            rgb = kare.convert("RGB")
            if onceki is not None and t < GECIS:
                rgb = Image.blend(onceki, rgb, ease(t / GECIS))
            son = rgb
            yield si, t, rgb
        onceki = son

def fotograflar(foto_klasoru):
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    fotolar = {}
    for ad in ["bilet", "otel", "kapanis"] + [f"yer{i}" for i in range(5)]:
        p = fk / f"{ad}.jpg"
        if p.exists():
            try: fotolar[ad] = kapla(Image.open(p).convert("RGB"), 1.14)
            except Exception: pass
    if "bilet" not in fotolar: raise SystemExit("Fotoğraf yok, gezi reels üretilmedi")
    return fotolar

def main(kimlik, foto_klasoru=None, anlar=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    if V.get("tip") == "ozet" or len([y for y in (V.get("yerler") or []) if y.get("ad")]) < 3:
        print("Gezilecek yer yok (en az 3 gerekir), gezi reels üretilmedi"); return
    fotolar = fotograflar(foto_klasoru)
    S = sahneler(V, fotolar); toplam = sum(s.sure for s in S)
    golge = golge_katmani()
    if anlar:   # sadece belirli anların karelerini PNG olarak kaydet (deneme)
        bas = 0; hedef = {}
        for si, sc in enumerate(S):
            for a in anlar:
                if bas <= a < bas + sc.sure: hedef[(si, round((a - bas) * FPS))] = a
            bas += sc.sure
        for si, t, rgb in kare_uret(S, fotolar, golge):
            a = hedef.get((si, round(t * FPS)))
            if a is not None: rgb.save(klasor / f"_kare_{a:05.2f}.png"); print("kare", a)
        return
    ses = klasor / "_gezi_muzik.wav"; muzik(ses, toplam)
    gecici = klasor / "_gezi_reel_tmp.mp4"; cikti = klasor / "gezi_reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(ses), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(gecici)], stdin=subprocess.PIPE)
    for _, _, rgb in kare_uret(S, fotolar, golge):
        ff.stdin.write(rgb.tobytes())
    ff.stdin.close(); ff.wait(); ses.unlink()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    gecici.replace(cikti)
    print(f"Gezi reels üretildi -> docs/{kimlik}/gezi_reel.mp4 ({toplam:.1f} sn, {len(S)} sahne)")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar)
