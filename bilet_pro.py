"""Bilet Reels (profesyonel sürüm): ucuzluğu vurgulayan, kalkış panosu (split-flap) temalı 9:16 video.
Sahneler: 1) kalkış panosu harf harf dönerek şehir/tarih/fiyatı yazar + "…yarı fiyatına."  2) fiyat: normal fiyat
çizilir, gerçek fiyat iner, indirim  3) bu fiyattan uygun tarihler (biniş kartı)  4) şehirden hızlı kesitler  5) kaydet + WhatsApp.
Ses izi boş: trend müzik Instagram'dan eklenir. Medya: sablon/is (+ gezi/plan.json videoları) ya da --foto <klasör>.
Çıktı: docs/<kimlik>/bilet_reel_pro.mp4
Kullanım: python bilet_pro.py <kimlik> [--foto klasör] [--kare s1,s2]"""
import sys, json, math, random, re, datetime, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFilter
from reels import KOK, W, H, FPS, SOL, ease, buyuk
from gezi_reels import VideoKaynak, FotoKaynak, fotograflar, LACI, ucak
from gezi_yazili import (blok, etiket, Yaz, alttan, ortadan, Sayac2, baslik_f, metin_f, kalin_f, etiket_f, golge2,
                         BEYAZ, SOLUK, ALTIN, cizgi)

AYLAR = ["OCAK", "ŞUBAT", "MART", "NİSAN", "MAYIS", "HAZİRAN", "TEMMUZ", "AĞUSTOS", "EYLÜL", "EKİM", "KASIM", "ARALIK"]
KISA = {"Oca": 1, "Şub": 2, "Mar": 3, "Nis": 4, "May": 5, "Haz": 6, "Tem": 7, "Ağu": 8, "Eyl": 9, "Eki": 10, "Kas": 11, "Ara": 12}
AY_AD = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
HARFLER = "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ0123456789"
PANO, HUCRE, YAZI_P = (14, 18, 28), (24, 29, 42), (240, 236, 226)
SABIT_UCAK = KOK / "sablon" / "video" / "ucak_bulut.mp4"   # Pixabay, telifsiz
MUZIK = KOK / "sablon" / "muzik"                           # Yusuf'un seçtiği telifsiz parçalar (mp3/m4a)

def muzik_sec(kimlik):
    """Kimliğe göre sabit ama dönüşümlü bir parça seçer (aynı posta hep aynı müzik)."""
    parcalar = sorted([p for p in MUZIK.glob("*") if p.suffix.lower() in (".mp3", ".m4a", ".wav", ".aac")]) if MUZIK.exists() else []
    if not parcalar: return None
    return parcalar[sum(map(ord, kimlik)) % len(parcalar)]

def tarz_sec(kimlik, V):
    """İki Reels tarzı sırayla denenir (Yusuf 30.11): "merak" = bilgi/merak kancası, fiyat sonra;
    "fiyat" = postlardaki gibi ilk karede fiyat etiketi. Aynı post hep aynı tarzı alır; elle "reels_bilet.tarz" ile seçilebilir."""
    R = V.get("reels_bilet") or {}
    if R.get("tarz") in ("merak", "fiyat"): return R["tarz"]
    kendi = KOK / "docs" / kimlik / "bilet_reel_pro.json"
    try:
        t = json.load(open(kendi, encoding="utf-8")).get("tarz")
        if t: return t
    except (OSError, ValueError): pass
    onceki = []
    for j in (KOK / "docs").glob("*/bilet_reel_pro.json"):
        try: t = json.load(open(j, encoding="utf-8")).get("tarz")
        except (OSError, ValueError): t = None
        if t: onceki.append((j.stat().st_mtime, t))
    son = max(onceki)[1] if onceki else "merak"   # ilk otomatik Reels "fiyat" (Stockholm elle "merak" atılıyor)
    return "fiyat" if son == "merak" else "merak"

def say(x):
    try: return float(str(x).replace(".", "").replace(",", "."))
    except ValueError: return 0.0

def tl(v): return f"{v:,.0f}".replace(",", ".") + " TL"

def tarih_coz(s, yil):
    m = re.match(r"(\d{1,2})\s+(\w{3})", str(s))
    if not m or m.group(2) not in KISA: return None
    ay = KISA[m.group(2)]; y = yil + (1 if ay < datetime.date.today().month - 1 else 0)
    try: return datetime.date(y, ay, int(m.group(1)))
    except ValueError: return None

# ---------------- kalkış panosu ----------------
class Pano:
    """Satır satır split-flap pano. satirlar: [(etiket, metin, renk)]; her hücre rastgele harflerden geçip yerine oturur."""
    def __init__(self, satirlar, y0, t0=0.2, en_fazla=10):
        self.satirlar, self.y0, self.t0 = satirlar, y0, t0
        n = self.n = max(len(m) for _, m, _ in satirlar)
        self.hg = min(92, (W - 2 * 70) // max(n, 7)); self.hy = int(self.hg * 1.36); self.ara = 7
        self.f = kalin_f(int(self.hy * 0.62)); self.lf = etiket_f(28)
        self.rnd = random.Random(7); self.onbellek = {}
    def hucre(self, ch, renk):
        k = (ch, renk)
        if k in self.onbellek: return self.onbellek[k]
        g, h = self.hg - self.ara, self.hy
        img = Image.new("RGBA", (g, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, g - 1, h - 1), radius=8, fill=HUCRE + (255,))
        d.rounded_rectangle((0, 0, g - 1, h // 2), radius=8, fill=(30, 36, 51, 255))
        if ch.strip():
            l, u, r, a = d.textbbox((0, 0), ch, font=self.f)
            d.text(((g - (r - l)) / 2 - l, (h - (a - u)) / 2 - u), ch, font=self.f, fill=renk)
        d.line([(0, h // 2), (g, h // 2)], fill=(8, 10, 16, 255), width=3)
        self.onbellek[k] = img; return img
    def ciz(self, kare, t):
        y = self.y0; d = ImageDraw.Draw(kare)
        for si, (lab, metin, renk) in enumerate(self.satirlar):
            gor = min(1, max(0, (t - self.t0 - si * 0.25) / 0.3))
            if gor <= 0: y += self.hy + 92; continue
            x0 = (W - self.n * self.hg) // 2   # tüm satırlar aynı soldan başlar (pano düzeni)
            d.text((x0 + 4, y - 44), buyuk(lab), font=self.lf, fill=SOLUK + (int(200 * gor),))
            for ci, ch in enumerate(metin):
                otur = self.t0 + si * 0.35 + 0.35 + ci * 0.055
                if ch == " ": goster = " "
                elif t >= otur: goster = ch
                else:
                    r = random.Random(hash((si, ci, int(t * 20))))
                    goster = r.choice(HARFLER)
                img = self.hucre(goster, renk if t >= otur else YAZI_P)
                if gor < 1: img = img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * gor)))
                kare.alpha_composite(img, (x0 + ci * self.hg, y))
            y += self.hy + 92

class CizilenFiyat:
    """Normal fiyat yazılır, üstüne çizgi çekilir, sonra soluklaşır."""
    def __init__(self, metin, x, y, t0, t_cizgi):
        self.img = blok(metin, kalin_f(88), (205, 210, 222)); self.x, self.y, self.t0, self.tc = x, y, t0, t_cizgi
    def ciz(self, kare, t):
        if t < self.t0: return
        a = min(1, (t - self.t0) / 0.3); sol = 1 - 0.55 * ease((t - self.tc - 0.4) / 0.5)
        img = self.img.copy(); img.putalpha(img.getchannel("A").point(lambda v: int(v * a * sol)))
        kare.alpha_composite(img, (self.x, self.y))
        p = ease((t - self.tc) / 0.35)
        if p > 0:
            d = ImageDraw.Draw(kare); y = self.y + self.img.height // 2 + 4
            d.line([(self.x + 36, y), (self.x + 36 + (self.img.width - 72) * p, y)], fill=(235, 87, 87), width=8)

def bilet_karti(tarih, gun, fiyat, gen=640):
    """Biniş kartı koçanı görünümünde tarih kartı."""
    yuk = 168; img = Image.new("RGBA", (gen + 40, yuk + 40), (0, 0, 0, 0))
    g = Image.new("RGBA", img.size, (0, 0, 0, 0)); ImageDraw.Draw(g).rounded_rectangle((22, 26, 22 + gen, 26 + yuk), 18, fill=(0, 0, 0, 140))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img); d.rounded_rectangle((20, 20, 20 + gen, 20 + yuk), 18, fill=(248, 246, 240, 255))
    kes = 20 + int(gen * 0.64)
    for yy in range(34, 20 + yuk - 10, 16): d.line([(kes, yy), (kes, yy + 8)], fill=(190, 186, 176), width=2)
    for cy in (20, 20 + yuk): d.ellipse((kes - 14, cy - 14, kes + 14, cy + 14), fill=(0, 0, 0, 0))
    d.text((48, 40), tarih, font=kalin_f(58), fill=(22, 26, 38))
    d.text((50, 114), gun, font=metin_f(34), fill=(110, 114, 126))
    f = kalin_f(46); l, u, r, a = d.textbbox((0, 0), fiyat, font=f)
    d.text((kes + (20 + gen - kes - (r - l)) / 2 - l, 20 + (yuk - (a - u)) / 2 - u), fiyat, font=f, fill=(20, 120, 80))
    return img

# ---------------- sahneler ----------------
class Sahne:
    def __init__(self, sure, kaynak, ogeler=(), karart=0, bulanik=False, sonra=None):
        self.sure, self.kaynak, self.ogeler, self.karart, self.bulanik, self.sonra = sure, kaynak, list(ogeler), karart, bulanik, sonra

def sahneler(V, fotolar, plan, gk, tarz="merak"):
    P = {s["ad"]: s for s in (plan or {}).get("sahneler", [])}
    def kaynak(ad, foto, yon=1, z=(1.0, 1.12)):
        v = P.get(ad, {}).get("video")
        if v and (gk / v).exists(): return ("video", gk / v)
        if ad == "bilet" and SABIT_UCAK.exists(): return ("video", SABIT_UCAK)   # otomatik üretimde güvenli genel uçak görüntüsü
        return ("foto", fotolar.get(foto, fotolar["bilet"]), yon, z)
    sehir, kalkis = V.get("varis", ""), V.get("kalkis", "")
    fs, ns = say(V.get("fiyat")), say(V.get("normal"))
    ind = round((1 - fs / ns) * 100) if ns > fs > 0 else 0
    yil = int(V["kimlik"].split("-")[2]) if V.get("kimlik", "").count("-") >= 3 else datetime.date.today().year
    tarihler = [(x.get("tarih"), x.get("fiyat")) for x in (V.get("tarihler") or [])][:4]
    ilk = tarih_coz(tarihler[0][0], yil) if tarihler else None
    yon = "gidiş-dönüş" if "dönüş" in str(V.get("yon", "")).lower() else "tek yön"
    S = []

    R = V.get("reels_bilet") or {}
    Yk = [y for y in (V.get("yerler") or []) if y.get("ad")]
    alt = [x for x in [V.get("havayolu", ""), "direkt uçuş" if "direkt" in str(V.get("ucus", "")).lower() or V.get("aktarma") == "aktarmasız" else V.get("aktarma", "")] if x]
    if tarz == "fiyat":
        return fiyat_once(V, R, Yk, S, kaynak, fotolar, sehir, kalkis, fs, ns, ind, yon, alt, tarihler, yil)

    # 0) KANCA (ilk 2,4 sn): şehrin hareketli görüntüsü + posta özel çarpıcı cümle, ilk karede ekranda
    k1 = str(R.get("kanca") or (f"{sehir}: {Yk[0]['ad']}" if Yk else sehir)).strip()
    k2 = str(R.get("kanca_alt") or (" ".join(str(Yk[0].get("not", "")).split()) if Yk else "")).strip()
    m = re.search(r"(\d[\d.]*\s*TL\??)", k1)
    parca = [(k1[:m.start()].strip(), "ust"), (m.group(1), "fiyat"), (k1[m.end():].strip(), "alt")] if m else [(k1, "tek")]
    spec = []
    for metin_, tur in parca:
        if not metin_: continue
        if tur == "fiyat": spec.append((blok(metin_, kalin_f(170), ALTIN, hiza="orta", gen=W - 60), 0.0, -18))
        elif tur == "tek": spec.append((blok(metin_, baslik_f(100 if len(metin_) <= 30 else 84), hiza="orta", gen=W - 100, satir_ara=1.06), 0.0, 0))
        else: spec.append((blok(metin_, baslik_f(92), hiza="orta", gen=W - 100, satir_ara=1.05), 0.0, -10))
    if k2: spec.append((blok(k2, metin_f(52), ALTIN, hiza="orta", gen=W - 120), 0.6, 8))
    kanca_og = ortadan(spec, 760)
    for o in kanca_og: o.sure, o.kayma = 0.16, 12
    S.append(Sahne(2.8, kaynak("kanca", "yer0" if "yer0" in fotolar else "bilet", 1, (1.0, 1.2)), kanca_og))

    # 0b) BİLGİ: 3 yer kesiti (merakı büyütür; fiyat henüz yok)
    Y3 = Yk[:3]; cumleler = R.get("yerler") or []
    for i, y in enumerate(Y3):
        spec_y = [(etiket(f"{i + 1:02d} · {sehir}", ALTIN), 0.0, 0), (blok(y["ad"], baslik_f(96)), 0.05, 0)]
        c = cumleler[i] if i < len(cumleler) and cumleler[i] else " ".join(str(y.get("not", "")).split())
        if c: spec_y.append((blok(str(c), metin_f(44), SOLUK), 0.25, 6))
        S.append(Sahne(1.8, kaynak(f"yer{i}", f"yer{i}", 1 if i % 2 else -1, (1.04, 1.14)), alttan(spec_y)))

    # 1) Kalkış panosu: fiyat TEK kez burada açılır (Yusuf 30.11: fiyat iki kez gösterilmesin, "çok uygun" ifadesi olmasın).
    #    Pano oturunca altında normal fiyat (çizili) + indirim hapı + havayolu/aktarma belirir; ayrı fiyat sahnesi yok.
    kanca2 = "yarı fiyatına." if ind >= 45 else (f"%{ind} daha ucuz." if ind else "")
    ust = [Yaz(etiket(f"{kalkis} — {sehir}  ·  {yon}", ALTIN), 0, 250, 0.0),
           Yaz(blok("Peki bilet ne kadar?", baslik_f(92), hiza="orta", gen=W - 80), 0, 300, 0.1)]
    if kanca2: ust.append(Yaz(blok(kanca2, baslik_f(92), ALTIN, hiza="orta", gen=W - 80), 0, 400, 2.3))
    for o in ust: o.x = (W - o.img.width) // 2
    satirlar = [("Nereye", buyuk(sehir), YAZI_P)]
    if ilk: satirlar.append(("Tarih", f"{ilk.day:02d} {AYLAR[ilk.month - 1]}"[:10], YAZI_P))
    satirlar.append(("Fiyat", tl(fs), ALTIN))
    pano = Pano(satirlar, 760, 0.25)
    alt_og, y = [], 760 + len(satirlar) * (pano.hy + 92) - 20
    if ns > fs:
        e = blok("Normalde", metin_f(36), SOLUK); alt_og.append(Yaz(e, (W - e.width) // 2, y, 2.4))
        c = CizilenFiyat(tl(ns), 0, y + 36, 2.5, 2.9); c.img = blok(tl(ns), kalin_f(60), (205, 210, 222)); c.x = (W - c.img.width) // 2
        alt_og.append(c); y += 36 + c.img.height
    if alt:
        a_ = blok("  ·  ".join(alt), metin_f(38), SOLUK, hiza="orta", gen=W - 120); alt_og.append(Yaz(a_, (W - a_.width) // 2, y + 10, 2.8))
    S.append(Sahne(4.8, kaynak("pano", "bilet"), ust + [pano] + alt_og, karart=175, bulanik=True))

    son_sahneler(S, kaynak, tarihler, yil)
    return S

def son_sahneler(S, kaynak, tarihler, yil):
    """Tarihler (biniş kartları) + kapanış: iki tarzda da aynı."""
    # 3) Tarihler
    if len(tarihler) >= 2:
        og = [Yaz(etiket("Bu fiyattan uygun tarihler", ALTIN), 0, 380, 0.0),
              Yaz(blok(f"{len(tarihler)} farklı gün, aynı fiyat.", baslik_f(76), hiza="orta", gen=W - 100), 0, 430, 0.1)]
        for o in og: o.x = (W - o.img.width) // 2
        for i, (tr, fy) in enumerate(tarihler):
            d = tarih_coz(tr, yil)
            kart = bilet_karti(f"{d.day} {AY_AD[d.month - 1]}" if d else str(tr), GUNLER[d.weekday()] if d else "", tl(say(fy)) if fy else "")
            og.append(Yaz(kart, (W - kart.width) // 2, 640 + i * 200, 0.4 + i * 0.18, kayma=40))
        S.append(Sahne(3.8, kaynak("tarihler", "kapanis"), og, karart=150, bulanik=True))

    # 5) Kapanış
    logo = Image.open(KOK / "sablon/logo/gezio_bilet_yatay_koyu_zemin.png").convert("RGBA"); logo.thumbnail((440, 240))
    og = [Yaz(logo, (W - logo.width) // 2, 400, 0.05)]
    og += ortadan([(blok("Bunu birlikte gideceğin kişiye gönder.", baslik_f(86), hiza="orta", gen=880, satir_ara=1.12), 0.2, 0),
                   (cizgi(), 0.6, 10),
                   (blok("Bilet linki WhatsApp kanalımızda, bağlantı profilde.", metin_f(42), SOLUK, hiza="orta", gen=860), 0.7, 6),
                   (blok("Takip et, sıradaki fırsatı kaçırma.", metin_f(42), ALTIN, hiza="orta", gen=860), 1.0, 4),
                   (blok("@geziobilet   ·   @geziotatil", etiket_f(32), SOLUK, aralik=2), 1.3, 20)], 640)
    S.append(Sahne(3.8, kaynak("kapanis", "kapanis"), og, karart=160))

def fiyat_once(V, R, Yk, S, kaynak, fotolar, sehir, kalkis, fs, ns, ind, yon, alt, tarihler, yil):
    """"fiyat" tarzı: postlardaki fiyat etiketi ilk karede (rota + büyük fiyat), normal fiyat çizilir, indirim hapı;
    sonra 3 yer kesiti, tarihler, kapanış. Pano ve sayaç yok: fiyat zaten baştan ekranda."""
    og = [Yaz(etiket(f"{kalkis} — {sehir}  ·  {yon}", ALTIN), 0, 560, 0.0, sure=0.16, kayma=0),
          Yaz(blok(sehir, baslik_f(130 if len(sehir) <= 10 else 104), hiza="orta", gen=W - 80), 0, 620, 0.0, sure=0.16, kayma=0),
          Yaz(blok(tl(fs), kalin_f(200 if fs < 10000 else 160), ALTIN, hiza="orta", gen=W - 60), 0, 800, 0.0, sure=0.16, kayma=0)]
    for o in og: o.x = (W - o.img.width) // 2
    y = 1050
    if ns > fs:
        e = blok("Normalde", metin_f(40), SOLUK); og.append(Yaz(e, (W - e.width) // 2, y, 0.35))
        c = CizilenFiyat(tl(ns), 0, y + 40, 0.4, 0.8); c.x = (W - c.img.width) // 2; og.append(c); y += 200
    if ind:
        hap = blok(f"%{ind} daha ucuz", etiket_f(50), (20, 22, 30))
        zemin = Image.new("RGBA", (hap.width - 30, 80), (0, 0, 0, 0))
        ImageDraw.Draw(zemin).rounded_rectangle((0, 0, zemin.width - 1, 79), 40, fill=(120, 220, 160, 255))
        og += [Yaz(zemin, (W - zemin.width) // 2, y + 20, 1.3, kayma=12), Yaz(hap, (W - hap.width) // 2, y - 8, 1.3, kayma=12)]
        y += 120
    if alt:
        a = blok("  ·  ".join(alt), metin_f(42), SOLUK, hiza="orta", gen=W - 100); og.append(Yaz(a, (W - a.width) // 2, y + 10, 1.6))
    S.append(Sahne(3.6, kaynak("kanca", "yer0" if "yer0" in fotolar else "bilet", 1, (1.0, 1.15)), og, karart=120))
    # Fiyatın karşılığı: oraya gidince ne var (3 yer kesiti, merak tarzıyla aynı görünüm)
    cumleler = R.get("yerler") or []
    for i, y_ in enumerate(Yk[:3]):
        spec_y = [(etiket(f"{tl(fs)} ile · {i + 1:02d}" if i == 0 else f"{i + 1:02d} · {sehir}", ALTIN), 0.0, 0), (blok(y_["ad"], baslik_f(96)), 0.05, 0)]
        c = cumleler[i] if i < len(cumleler) and cumleler[i] else " ".join(str(y_.get("not", "")).split())
        if c: spec_y.append((blok(str(c), metin_f(44), SOLUK), 0.25, 6))
        S.append(Sahne(1.9, kaynak(f"yer{i}", f"yer{i}", 1 if i % 2 else -1, (1.04, 1.14)), alttan(spec_y)))
    son_sahneler(S, kaynak, tarihler, yil)
    return S

GECIS = 0.22

def kare_uret(S, golge):
    onceki = None
    for sc in S:
        kar = Image.new("RGBA", (W, H), LACI + (sc.karart,)) if sc.karart else None
        k = sc.kaynak
        src = VideoKaynak(k[1], sc.sure) if k[0] == "video" else FotoKaynak(*k[1:])
        son = None
        for fi in range(int(round(sc.sure * FPS))):
            t = fi / FPS; p = t / sc.sure
            arka = src.kare(p)
            if sc.bulanik: arka = arka.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR)
            kare = arka.convert("RGBA")
            if not sc.bulanik: kare.alpha_composite(golge)
            if kar: kare.alpha_composite(kar)
            for o in sc.ogeler: o.ciz(kare, t)
            rgb = kare.convert("RGB")
            if onceki is not None and t < GECIS: rgb = Image.blend(onceki, rgb, ease(t / GECIS))
            son = rgb; yield t, rgb, sc
        src.kapat(); onceki = son

def videolari_hazirla(V, gk):
    """Onay hazırlığının seçtiği Pixabay video ID'lerini indirir (1080x1920, 12 sn) ve plan.json yazar."""
    import os, urllib.request
    secim = (V.get("reels_bilet") or {}).get("videolar") or {}
    key = os.environ.get("PIXABAY_KEY", "")
    if not secim or not key: return None
    gk.mkdir(parents=True, exist_ok=True)
    plan = {"sahneler": []}
    for ad, vid in secim.items():
        try:
            UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel)"}   # 30.11: Pixabay tarayıcı kimliği olmadan 403 veriyor
            d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?key={key}&id={int(vid)}", headers=UA), timeout=30))
            v = (d.get("hits") or [{}])[0].get("videos", {})
            sec = next((v[k] for k in ("medium", "large") if v.get(k, {}).get("url") and 1080 <= v[k].get("height", 0) <= 1440), None) \
                or next((v[k] for k in ("large", "medium", "small") if v.get(k, {}).get("url")), None)
            if not sec: print("video yok:", ad, vid); continue
            ham, hedef = gk / f"_ham_{ad}.mp4", gk / f"v_{ad}.mp4"
            with urllib.request.urlopen(urllib.request.Request(sec["url"], headers=UA), timeout=120) as r_, open(ham, "wb") as f_:
                f_.write(r_.read())
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.3", "-i", str(ham), "-t", "12", "-an",
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", str(hedef)], check=True)
            ham.unlink(missing_ok=True)
            plan["sahneler"].append({"ad": ad, "video": hedef.name}); print("video:", ad, vid)
        except Exception as e:
            print("video alınamadı:", ad, vid, str(e)[:120])
    json.dump(plan, open(gk / "plan.json", "w", encoding="utf-8"), ensure_ascii=False)
    return plan

def main(kimlik, foto_klasoru=None, anlar=None):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8"))
    if V.get("tip") == "ozet" or not V.get("fiyat") or not V.get("varis"):
        print("Özet ya da eksik veri: bilet Reels'i üretilmedi"); return
    # Yusuf 30.11: her fırsata Reels üretme (emek ve kota israfı). Sadece günün Reels'i seçilen (hazırlık "reels_uret": true
    # yazar ya da Yusuf Ofis'te "Bunun Reels'ini hazırla"/"Günün Reels'i yap" der) postun Reels'i üretilir.
    if not (V.get("reels_uret") or V.get("reels") is True or (V.get("reels_bilet") or {}).get("tarz") or "--zorla" in sys.argv):
        print("Günün Reels'i seçilmedi: bilet Reels'i üretilmedi (puan ve kanca Ofis'te öneri olarak durur)"); return
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else KOK / "sablon" / "is"
    gk = fk / "gezi"
    plan = videolari_hazirla(V, gk) if not foto_klasoru else None
    if plan is None and (gk / "plan.json").exists(): plan = json.load(open(gk / "plan.json", encoding="utf-8"))
    fotolar = fotograflar(fk); golge = golge2()
    tarz = tarz_sec(kimlik, V)
    S = sahneler(V, fotolar, plan, gk, tarz); toplam = sum(s.sure for s in S)
    if anlar:
        bas, hedef = 0, {}
        for sc in S:
            for a in anlar:
                if bas <= a < bas + sc.sure: hedef[(id(sc), round((a - bas) * FPS))] = a
            bas += sc.sure
        for t, rgb, sc in kare_uret(S, golge):
            a = hedef.get((id(sc), round(t * FPS)))
            if a is not None: rgb.save(klasor / f"_kare_{a:05.2f}.png")
        print("kareler hazır, toplam", round(toplam, 1), "sn"); return
    goruntu, gecici = klasor / "_pro_v.mp4", klasor / "_pro_tmp.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(goruntu)], stdin=subprocess.PIPE)
    for _, rgb, _ in kare_uret(S, golge): ff.stdin.write(rgb.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    parca = muzik_sec(kimlik)
    if parca:   # müzik: baştan, yumuşak giriş ve çıkış
        filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.4,afade=t=out:st={max(0, toplam - 1.5):.2f}:d=1.5,volume=0.9[a]"
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-stream_loop", "-1", "-i", str(parca),
                            "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                            "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(gecici)])
    else:       # müzik yoksa sessiz ses izi (elle paylaşımda Instagram'dan müzik eklenir)
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(goruntu), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", str(gecici)])
    goruntu.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ffmpeg hatası (ses izi)")
    gecici.replace(klasor / "bilet_reel_pro.mp4")
    json.dump({"muzik": parca.name if parca else None, "sure": round(toplam, 1), "tarz": tarz}, open(klasor / "bilet_reel_pro.json", "w", encoding="utf-8"), ensure_ascii=False)
    try:   # Reels kapağı (kapak.py): kancanın videosundan bir kare, yoksa postun fotoğrafı
        from kapak import kapak_ciz
        P = {s_["ad"]: s_ for s_ in (plan or {}).get("sahneler", [])}
        v = next((gk / P[a]["video"] for a in ("kanca", "yer0") if a in P and (gk / P[a]["video"]).exists()), None)
        yon_ = "gidiş-dönüş" if "dönüş" in str(V.get("yon", "")).lower() else "tek yön"
        kapak_ciz(v or fotolar.get("yer0", fotolar["bilet"]), klasor / "kapak.jpg", f"{V.get('kalkis', '')} → {V['varis']}", V["varis"], f"{tl(say(V['fiyat']))}'den · {yon_}")
    except Exception as e: print("kapak üretilemedi:", e)
    print(f"Bilet reels (pro, {tarz}) -> docs/{kimlik}/bilet_reel_pro.mp4 ({toplam:.1f} sn, {len(S)} sahne)")

if __name__ == "__main__":
    a = sys.argv[1:]
    anlar = [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None
    if "--tarz" in a:   # deneme için: python bilet_pro.py <kimlik> --tarz fiyat --kare 0.5,2
        _ts = a[a.index("--tarz") + 1]; tarz_sec = lambda k, V: _ts
    main(a[0], a[a.index("--foto") + 1] if "--foto" in a else None, anlar)
