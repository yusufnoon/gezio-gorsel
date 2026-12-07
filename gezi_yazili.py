"""Gezi Reels, yazılı (müziksiz) premium sürüm: editoryal tipografi (Lora italik başlık + Inter Display metin),
cümle cümle yumuşak geçen yazılar, gerçek videolar / yavaş yakınlaşan fotoğraflar. Müzik Instagram'dan eklenir.
Metinler: veri.json "reels_metin" (Claude yazar); yoksa "seslendirme" ve yer notlarından türetilir.
Medya: sablon/is (fotoğraflar) + sablon/is/gezi/plan.json (videolar; gezi_hazirlik.py) ya da --foto <klasör>.
Çıktı: docs/<kimlik>/gezi_reel_yazili.mp4
Kullanım: python gezi_yazili.py <kimlik> [--foto klasör] [--kare s1,s2,...]"""
import sys, json, math, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
from reels import KOK, W, H, FPS, SOL, ease, buyuk
from gezi_reels import (VideoKaynak, FotoKaynak, video_karesi, fotograflar, tarihler, ucak, geri_sek, LACI)

F = KOK / "sablon" / "font"
BEYAZ, SOLUK, ALTIN = (255, 255, 255), (226, 230, 238), (246, 196, 120)
SAG_BOS = 150          # sağdaki Reels düğmeleri
ALT_Y = 1470           # yazı bloğunun alt sınırı (altta açıklama alanı)

def yazi_tipi(ad, boy, var=None):
    f = ImageFont.truetype(str(F / ad), boy)
    if var:
        try: f.set_variation_by_name(var)
        except Exception: pass
    return f

def baslik_f(boy): return yazi_tipi("Lora-Italic-Variable.ttf", boy, "SemiBold Italic")
def metin_f(boy): return yazi_tipi("InterDisplay-Medium.otf", boy)
def etiket_f(boy): return yazi_tipi("InterDisplay-SemiBold.otf", boy)
def kalin_f(boy): return yazi_tipi("InterDisplay-Bold.otf", boy)

def satirla(metin, f, gen, d):
    # 07.12: metindeki "\n" elle satır kırar (tek kalan kelimeyi önlemek için); yoksa eskisi gibi.
    satirlar = []
    for parca in str(metin).split("\n"):
        s = ""
        for k in parca.split():
            aday = (s + " " + k).strip()
            if d.textlength(aday, font=f) <= gen or not s: s = aday
            else: satirlar.append(s); s = k
        if s: satirlar.append(s)
    return satirlar

def blok(metin, f, renk=BEYAZ, gen=W - SOL - SAG_BOS, hiza="sol", aralik=0, satir_ara=1.18, golge=True):
    """Çok satırlı yazı görseli; yumuşak gölgeli (kalın kontur yok)."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    def uz(s): return d0.textlength(s, font=f) + aralik * max(0, len(s) - 1)
    satirlar = satirla(metin, f, gen, d0) if not aralik else [metin]
    asc, desc = f.getmetrics(); sh = int((asc + desc) * satir_ara)
    gen_g = int(max(uz(s) for s in satirlar)) + 80; yuk = sh * len(satirlar) + 60
    img = Image.new("RGBA", (gen_g, yuk), (0, 0, 0, 0))
    def ciz(d, renk_, dx=0, dy=0):
        for i, s in enumerate(satirlar):
            x = 40 + (0 if hiza == "sol" else (gen_g - 80 - uz(s)) / 2) + dx; y = 30 + i * sh + dy
            if aralik:
                for ch in s: d.text((x, y), ch, font=f, fill=renk_); x += d0.textlength(ch, font=f) + aralik
            else: d.text((x, y), s, font=f, fill=renk_)
    if golge:
        g = Image.new("RGBA", img.size, (0, 0, 0, 0)); ciz(ImageDraw.Draw(g), (0, 0, 0, 190), 0, 3)
        g = g.filter(ImageFilter.GaussianBlur(12)); img = Image.alpha_composite(Image.alpha_composite(img, g), g)
    ciz(ImageDraw.Draw(img), renk)
    return img

def etiket(metin, renk=SOLUK, boy=34): return blok(buyuk(metin), etiket_f(boy), renk, aralik=6)

def cizgi(gen=70, renk=ALTIN, kal=4):
    img = Image.new("RGBA", (gen + 80, kal + 60), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle((40, 30, 40 + gen, 30 + kal), fill=renk); return img

class Yaz:
    """Yumuşak beliren (fade + hafif yukarı kayma) öğe; isteğe bağlı kayboluş."""
    def __init__(self, img, x, y, t0, sure=0.55, kayma=22, t1=None):
        self.img, self.x, self.y, self.t0, self.sure, self.kayma, self.t1 = img, x, y, t0, sure, kayma, t1
        self.alfa = img.getchannel("A")
    def ciz(self, kare, t):
        p = ease((t - self.t0) / self.sure)
        if self.t1 is not None: p = min(p, 1 - ease((t - self.t1) / 0.35))
        if p <= 0: return
        img = self.img
        if p < 1: img = img.copy(); img.putalpha(self.alfa.point(lambda v: int(v * p)))
        kare.alpha_composite(img, (int(self.x), int(self.y + (1 - p) * self.kayma)))

def alttan(spec, alt=ALT_Y, x=SOL - 40):
    """spec: [(img, t0, boşluk_üstte)] yukarıdan aşağı; blok alttan hizalanır."""
    y = alt; out = []
    for img, t0, b in reversed(spec):
        y -= img.height - 30; out.append(Yaz(img, x, y, t0)); y -= b
    return list(reversed(out))

def ortadan(spec, y0):
    out, y = [], y0
    for img, t0, b in spec:
        y += b; out.append(Yaz(img, (W - img.width) // 2, y, t0)); y += img.height - 30
    return out

class Sayac2:
    """Fiyat normalden gerçeğe doğru sayarak iner (Inter Display Bold)."""
    def __init__(self, x, y, t0, sure, bas, son, boy=150):
        self.x, self.y, self.t0, self.sure, self.bas, self.son, self.boy, self.c = x, y, t0, sure, bas, son, boy, {}
    def ciz(self, kare, t):
        if t < self.t0: return
        p = ease((t - self.t0) / self.sure)
        v = int(self.son) if p >= 1 else int(round((self.bas + (self.son - self.bas) * p) / 10) * 10)
        img = self.c.get(v) or self.c.setdefault(v, blok(f"{v:,.0f}".replace(",", ".") + " TL", kalin_f(self.boy)))
        a = min(1, (t - self.t0) / 0.3)
        if a < 1: img = img.copy(); img.putalpha(img.getchannel("A").point(lambda q: int(q * a)))
        kare.alpha_composite(img, (int(self.x), int(self.y)))

def ustu_cizili2(metin, boy=40):
    img = blok(metin, metin_f(boy), (200, 206, 218)); d = ImageDraw.Draw(img); y = img.height // 2 + 1
    d.line([(40, y), (img.width - 40, y)], fill=(200, 206, 218), width=3); return img

def ince_cubuk(kare, sira, adet, p):
    k = Image.new("RGBA", (W, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(k)
    x0, x1, y, b = SOL, W - SOL, 112, 10; g = (x1 - x0 - b * (adet - 1)) / adet
    for i in range(adet):
        a = x0 + i * (g + b); d.rectangle((a, y, a + g, y + 3), fill=(255, 255, 255, 80))
        dol = 1 if i < sira else (p if i == sira else 0)
        if dol: d.rectangle((a, y, a + g * dol, y + 3), fill=(255, 255, 255, 235))
    kare.alpha_composite(k)

def polaroid2(foto, ad, n, gen=300):
    ic = gen - 30; kare = ImageOps.fit(foto, (ic, ic), Image.LANCZOS); yuk = gen + 64
    img = Image.new("RGBA", (gen, yuk), (250, 248, 243, 255)); img.paste(kare, (15, 15))
    d = ImageDraw.Draw(img); f = baslik_f(32)
    while d.textlength(ad, font=f) > gen - 24 and f.size > 18: f = baslik_f(f.size - 2)
    l, u, r, a = d.textbbox((0, 0), ad, font=f)
    d.text(((gen - (r - l)) / 2 - l, ic + 15 + (yuk - ic - 15 - (a - u)) / 2 - u - 2), ad, font=f, fill=(34, 38, 52))
    no = f"{n:02d}"; fn = etiket_f(22); d.text((24, 24), no, font=fn, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0, 120))
    tam = Image.new("RGBA", (gen + 60, yuk + 60), (0, 0, 0, 0)); g = Image.new("RGBA", tam.size, (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle((34, 40, 34 + gen, 40 + yuk), fill=(0, 0, 0, 150))
    tam.alpha_composite(g.filter(ImageFilter.GaussianBlur(12))); tam.alpha_composite(img, (30, 30)); return tam

def kolaj2(kaynaklar, Y, arka):
    yer = [(275, 600, -6), (805, 590, 5), (540, 960, -2), (275, 1320, 4), (805, 1310, -5)]
    kart = []
    for i, y in enumerate(Y[:5]):
        cx, cy, aci = yer[i]
        kart.append((polaroid2(kaynaklar.get(f"yer{i}", kaynaklar["bilet"]), y["ad"], i + 1).rotate(aci, Image.BICUBIC, expand=True), cx, cy, 0.3 + i * 0.22))
    kart.sort(key=lambda k: -k[2])
    def ciz(kare, t):
        kare.alpha_composite(arka)
        for img, cx, cy, t0 in kart:
            p = (t - t0) / 0.5
            if p <= 0: continue
            z = 1.18 - 0.18 * geri_sek(p)
            im = img if abs(z - 1) < 0.005 else img.resize((int(img.width * z), int(img.height * z)), Image.BILINEAR)
            if p < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * min(1, p * 1.6))))
            kare.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2 - 30 * (1 - ease(p)))))
    return ciz

# ---------------- metinler ----------------
def metinler(V):
    R = V.get("reels_metin") or {}
    S = V.get("seslendirme") or {}
    Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:5]
    ya = V.get("varisYa", "")
    m = {"kanca": R.get("kanca") or {"baslik": f"{ya} gitmek ister misin?", "alt": "Bu kış, normalden çok daha uygun."},
         "yerler": R.get("yerler") or [" ".join(str(y.get("not", "")).split()) for y in Y],
         "kolaj": R.get("kolaj") or {"baslik": "Hangisi senin favorin?", "alt": "Numarasını yorumlara bırak."},
         "kapanis": R.get("kapanis") or {"baslik": "Bunu birlikte gideceğin kişiye gönder.", "alt": "Bilet ve otel linkleri WhatsApp kanalımızda."}}
    return m, Y

# ---------------- sahneler ----------------
class Sahne3:
    def __init__(self, sure, kaynak, ogeler=(), karart=0, ozel=None, cubuk=None, sonra=None):
        self.sure, self.kaynak, self.ogeler, self.karart, self.ozel, self.cubuk, self.sonra = sure, kaynak, list(ogeler), karart, ozel, cubuk, sonra

def sahneler(V, fotolar, plan, gk):
    M, Y = metinler(V); n = len(Y); sehir = V.get("varis", "")
    P = {s["ad"]: s for s in (plan or {}).get("sahneler", [])}
    def kaynak(ad, foto, yon=1, z=(1.0, 1.10)):
        v = P.get(ad, {}).get("video")
        return ("video", gk / v) if v and (gk / v).exists() else ("foto", fotolar.get(foto, fotolar["bilet"]), yon, z)
    S = []
    ulke = str(V.get("ulke", "")).strip()

    # 1) Kanca
    k = M["kanca"]
    S.append(Sahne3(3.2, kaynak("kanca", "yer0", 1, (1.0, 1.14)), alttan([
        (etiket(f"{sehir}" + (f"  ·  {ulke}" if ulke else ""), ALTIN), 0.0, 0),
        (blok(k["baslik"], baslik_f(96), satir_ara=1.12), 0.15, 6),
        (blok(k.get("alt", ""), metin_f(46), SOLUK), 0.9, 10)] if k.get("alt") else [
        (etiket(sehir, ALTIN), 0.0, 0), (blok(k["baslik"], baslik_f(96), satir_ara=1.12), 0.15, 6)])))

    # 2) Bilet
    try: fs = float(str(V.get("fiyat", "")).replace(".", "")); ns = float(str(V.get("normal", "")).replace(".", ""))
    except ValueError: fs = ns = 0
    yon = "gidiş-dönüş" if "dönüş" in str(V.get("yon", "")).lower() else "tek yön"
    ust = etiket(f"{V.get('kalkis', '')} — {sehir}", ALTIN)
    fiyat_yer = blok(f"{V.get('fiyat', '')} TL", kalin_f(150))
    alt1 = blok(" · ".join(x for x in [tarihler(V), yon, V.get("havayolu", "")] if x), metin_f(42), SOLUK)
    spec = [(ust, 0.0, 0), (fiyat_yer, 0.1, 0), (alt1, 1.0, 4)]
    if ns > fs > 0:
        spec.append((ustu_cizili2(f"Normalde {V['normal']} TL"), 1.25, 2))
        spec.append((blok(f"%{round((1 - fs / ns) * 100)} daha uygun", etiket_f(40), ALTIN), 1.5, 0))
    og = alttan(spec)
    if ns > fs > 0: og[1] = Sayac2(og[1].x, og[1].y, 0.1, 1.0, ns, fs)
    S.append(Sahne3(3.6, kaynak("bilet", "kapanis", -1), og, karart=60))

    # 3) Yerler
    for i, y in enumerate(Y):
        cumle = M["yerler"][i] if i < len(M["yerler"]) else ""
        sure = max(2.9, min(3.7, 1.8 + 0.032 * len(cumle)))
        spec = [(etiket(f"{i + 1:02d} / {n:02d}", ALTIN), 0.05, 0), (blok(y["ad"], baslik_f(100), satir_ara=1.1), 0.15, 0)]
        if cumle: spec.append((blok(cumle, metin_f(46), SOLUK, satir_ara=1.25), 0.6, 8))
        S.append(Sahne3(sure, kaynak(f"yer{i}", f"yer{i}", -1 if i % 2 == 0 else 1), alttan(spec), cubuk=(i, n)))

    # 4) Kolaj
    kay = dict(fotolar)
    for i in range(n):
        v = P.get(f"yer{i}", {}).get("video")
        if v and (gk / v).exists():
            kk = video_karesi(gk / v)
            if kk: kay[f"yer{i}"] = kk
    arka = fotolar["bilet"].resize((W // 6, H // 6)).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR).crop((0, 0, W, H)).convert("RGBA")
    arka.alpha_composite(Image.new("RGBA", (W, H), LACI + (165,)))
    kl = M["kolaj"]
    S.append(Sahne3(4.0, None, ortadan([(blok(kl["baslik"], baslik_f(74), hiza="orta", gen=W - 100), 0.0, 0),
                                       (blok(kl.get("alt", ""), metin_f(42), ALTIN, hiza="orta"), 0.2, 0)], 150),
                    ozel=kolaj2(kay, Y, arka)))

    # 5) Kapanış
    kp = M["kapanis"]
    logo = Image.open(KOK / "sablon/logo/gezio_tatil_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((440, 240))
    u = ucak(110)
    og = [Yaz(logo, (W - logo.width) // 2, 420, 0.05)]
    og += ortadan([(blok(kp["baslik"], baslik_f(88), hiza="orta", gen=860, satir_ara=1.12), 0.25, 0),
                   (cizgi(), 0.8, 10),
                   (blok(kp.get("alt", ""), metin_f(42), SOLUK, hiza="orta", gen=860), 0.9, 6),
                   (blok("@geziotatil   ·   @geziobilet", etiket_f(32), SOLUK, aralik=2), 1.2, 20)], 700)
    def ucak_ciz(kare, t):
        p = ease((t - 1.0) / 0.6)
        if p <= 0: return
        im = u.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * p * 0.9)))
        kare.alpha_composite(im, (int((W - u.width) / 2 + 24 * (1 - p)), int(1440 + math.sin(t * 3.5) * 8 - 24 * (1 - p))))
    S.append(Sahne3(3.5, kaynak("kapanis", "otel", 1), og, karart=150, sonra=ucak_ciz))
    return S

GECIS = 0.35

def golge2():
    """Üstte hafif, altta (yazı bloğu) belirgin karartma: yazı her zeminde okunsun."""
    g = Image.new("L", (1, H))
    for y in range(H):
        a = int(140 * max(0, 1 - y / 420))
        if y > 760: a = max(a, int(215 * min(1, (y - 760) / 620) ** 1.2))
        g.putpixel((0, y), a)
    k = Image.new("RGBA", (W, H), LACI + (0,)); k.putalpha(g.resize((W, H))); return k

def kare_uret(S, golge):
    onceki = None
    for si, sc in enumerate(S):
        kar = Image.new("RGBA", (W, H), LACI + (sc.karart,)) if sc.karart else None
        k = sc.kaynak
        src = VideoKaynak(k[1], sc.sure) if k and k[0] == "video" else (FotoKaynak(*k[1:]) if k else None)
        son = None
        for fi in range(int(round(sc.sure * FPS))):
            t = fi / FPS; p = t / sc.sure
            kare = src.kare(p).convert("RGBA") if src else Image.new("RGBA", (W, H), LACI + (255,))
            if src: kare.alpha_composite(golge)
            if kar: kare.alpha_composite(kar)
            if sc.ozel: sc.ozel(kare, t)
            if sc.cubuk: ince_cubuk(kare, sc.cubuk[0], sc.cubuk[1], p)
            for o in sc.ogeler: o.ciz(kare, t)
            if sc.sonra: sc.sonra(kare, t)
            rgb = kare.convert("RGB")
            if onceki is not None and t < GECIS: rgb = Image.blend(onceki, rgb, ease(t / GECIS))
            son = rgb; yield si, t, rgb
        if src: src.kapat()
        onceki = son

def main(kimlik, foto_klasoru=None, anlar=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    if V.get("tip") == "ozet" or len([y for y in (V.get("yerler") or []) if y.get("ad")]) < 3:
        print("Gezilecek yer yok (en az 3 gerekir), yazılı reels üretilmedi"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    gk = fk / "gezi"; plan = json.load(open(gk / "plan.json", encoding="utf-8")) if (gk / "plan.json").exists() else None
    fotolar = fotograflar(fk); golge = golge2()
    S = sahneler(V, fotolar, plan, gk); toplam = sum(s.sure for s in S)
    if anlar:
        bas = 0; hedef = {}
        for si, sc in enumerate(S):
            for a in anlar:
                if bas <= a < bas + sc.sure: hedef[(si, round((a - bas) * FPS))] = a
            bas += sc.sure
        for si, t, rgb in kare_uret(S, golge):
            a = hedef.get((si, round(t * FPS)))
            if a is not None: rgb.save(klasor / f"_kare_{a:05.2f}.png")
        print("kareler hazır, toplam", round(toplam, 1), "sn"); return
    goruntu = klasor / "_yazili_v.mp4"; gecici = klasor / "_yazili_tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
    for _, _, rgb in kare_uret(S, golge): ff.stdin.write(rgb.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", str(gecici)])
    goruntu.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses izi)")
    gecici.replace(klasor / "gezi_reel_yazili.mp4")
    print(f"Yazılı gezi reels -> docs/{kimlik}/gezi_reel_yazili.mp4 ({toplam:.1f} sn, {len(S)} sahne)")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar)
