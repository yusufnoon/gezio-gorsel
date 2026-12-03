"""GEZİO D FORMATI — prototip (Yusuf 03.12). Mevcut üretime dokunmaz; çıktı docs/<kimlik>/d_format.mp4.
Akış (~22,5 sn, kesmeler müziğin vuruşlarına oturtulur):
 1) Bilet fırsatı 0–4,5: Modern Kart (sade): kanca (el yazısı, her fırsata özel), şehir, büyük fiyat, tek yön/gidiş-dönüş,
    aktarmasız, tarih, havayolu·vize. Kartın altında sabit: "Ucuz rotaları biz buluruz, sen takip etmeyi unutma!"
 2) Geçiş 4,5–6: "Oraya gittiğinde seni ne bekliyor?" — uçak camı büyüyerek ilk yere açılır (Fırsattan Hayale geçişi).
 3) Yerler 6–13,5: 5 yer × 1,5 sn tam ekran; isim sol altta sade (ince çizgi + isim). Altta sabit:
    "Beraber gitmek istediğin arkadaşına gönder" (gönder ikonu).
 4) 13,5–15: "Peki burada konaklama ne kadar?"
 5) 15–20: iki otel kartı — Ekonomik seçim (7,5+ puanlı en ucuz) ve Kaliteli seçim (8,5+ puanlı en uygun). Gerçek ad, puan,
    gecelik fiyat; tarih ve kişi sayısı. Otelin kendi fotoğrafı lisanssız olduğu için arka plan bölge görüntüsü ("Bölge görüntüsü").
 6) 20–22,5: Kapanış (minimal): yorum çağrısı + WhatsApp kanalı. Başa döner.
Görüntüler plan dosyasından (sablon/d_plan/<kimlik>.json): Pexels (ücretsiz, ticari kullanım serbest, atıf gerekmez) ve Pixabay.
Kullanım: python d_format.py <kimlik>"""
import sys, json, re, os, subprocess, pathlib, shutil, urllib.request, urllib.parse, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import karusel_reels as K
import cam_reels as C
import kisa_reels as KR
import firsat_c as FC
from cam_bilet import f, olc, yaz, sigdir, ucak_beyaz, BEYAZ, ALTIN, YESIL
from kapak_tasarim import bilgiler, bayrak_daire
import ozel_cam

W, H, FPS = K.W, K.H, K.FPS
KOK = K.KOK
LACI, SOLUK, TURUNCU = (2, 16, 40), (226, 230, 238), (254, 140, 1)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
TON = "eq=saturation=1.08:contrast=1.04"
ZAMAN = [("bilet", 4.5), ("gecis", 1.5), ("yerler", 7.5), ("konak", 1.5), ("otel", 5.0), ("kapanis", 2.5)]


def inter(boy, kalin="SemiBold"): return ImageFont.truetype(str(KOK / f"sablon/font/InterDisplay-{kalin}.otf"), boy)


# ------------------------------------------------------------------ görüntü indirme
def pexels_indir(vid, hedef):
    for ad in ["hd_1080_1920", "uhd_2160_3840", "uhd_1440_2560", "hd_1920_1080", "uhd_3840_2160", "uhd_2560_1440", "hd_1366_720", "hd_1280_720"]:
        for fps in (30, 25, 24, 60, 50, 29):
            u = f"https://videos.pexels.com/video-files/{vid}/{vid}-{ad}_{fps}fps.mp4"
            try:
                r = urllib.request.urlopen(urllib.request.Request(u, headers=UA, method="HEAD"), timeout=20)
                if r.status == 200:
                    hedef.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=240).read())
                    print(f"pexels {vid}: {ad}_{fps}fps"); return True
            except Exception:
                pass
    print("pexels indirilemedi:", vid); return False


def pixabay_indir(vid, hedef):
    hits = KR.pixabay({"id": vid})
    if not hits: return False
    v = hits[0].get("videos", {}); s = (v.get("large") or {}).get("url") or (v.get("medium") or {}).get("url")
    if not s: return False
    hedef.write_bytes(urllib.request.urlopen(urllib.request.Request(s, headers=K.UA), timeout=240).read()); return True


def url_indir(u, hedef):
    try:
        hedef.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=240).read()); return True
    except Exception as e:
        print("indirilemedi:", u, str(e)[:80]); return False


def kesit(kaynak, vid, is_, ad, sure, bas=None, url=None):
    ham = is_ / f"{ad}.mp4"
    ok = url_indir(url, ham) if url else (pexels_indir(vid, ham) if kaynak == "pexels" else pixabay_indir(vid, ham))
    if not ok: return None
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ham)], capture_output=True, text=True).stdout or 6)
    b = bas if bas is not None else max(0.2, min(dur * 0.3, dur - sure - 0.2))
    kl = is_ / ad; kl.mkdir(exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{b:.2f}", "-i", str(ham), "-t", f"{sure + 0.2:.2f}",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},{TON}", "-q:v", "3",
                    str(kl / "%04d.jpg")], check=True)
    ham.unlink(missing_ok=True)
    return sorted(kl.glob("*.jpg"))


def kare(kr, t):
    return Image.open(kr[min(len(kr) - 1, max(0, int(t * FPS)))]).convert("RGB")


# ------------------------------------------------------------------ müzik vuruşları
def vuruslar(parca, ofs, sure):
    """Basit vuruş bulucu (numpy): enerji artışlarının tepe noktaları (saniye, videonun 0'ına göre)."""
    try:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{ofs:.2f}", "-i", str(parca), "-t", f"{sure + 1:.2f}", "-ac", "1", "-ar", "11025",
                              "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, dtype="<i2").astype(float); hop = 256
        e = np.array([np.sum(x[i:i + 1024] ** 2) for i in range(0, len(x) - 1024, hop)])
        e = np.log1p(e); d = np.maximum(0, np.diff(e)); d = np.convolve(d, np.ones(3) / 3, "same")
        esik = np.percentile(d, 85); t = []
        for i in range(1, len(d) - 1):
            if d[i] > esik and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
                s = i * hop / 11025
                if not t or s - t[-1] > 0.25: t.append(s)
        return t
    except Exception:
        return []


def oturt(hedef, vur, pay=0.25):
    if not vur: return hedef
    en = min(vur, key=lambda v: abs(v - hedef)); return en if abs(en - hedef) <= pay else hedef


# ------------------------------------------------------------------ katmanlar
def gradyan(ust_yuk, ust_a, alt_yuk, alt_a):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    for y in range(ust_yuk): d.line([(0, y), (W, y)], fill=(2, 10, 26, int(ust_a * (1 - y / ust_yuk) ** 1.6)))
    for y in range(alt_yuk): d.line([(0, H - y), (W, H - y)], fill=(2, 10, 26, int(alt_a * (1 - y / alt_yuk) ** 1.4)))
    return g


def koyu_kart(k, x, y, w, h, r=44, a=165):
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle((x + 6, y + 14, x + w + 6, y + h + 18), r, fill=(0, 4, 14, 120))
    k.alpha_composite(gl.filter(ImageFilter.GaussianBlur(18)))
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dc = ImageDraw.Draw(c)
    dc.rounded_rectangle((x, y, x + w, y + h), r, fill=(10, 18, 34, a), outline=(255, 255, 255, 70), width=2)
    k.alpha_composite(c)


def hap(k, x, y, s, tur, boy=30):
    fn = f("k6", boy); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); g = int(olc(d0, s, fn, 1)) + 36; h = int(boy * 1.75)
    d = ImageDraw.Draw(k)
    if tur == "yesil": d.rounded_rectangle((x, y, x + g, y + h), h // 2, fill=YESIL + (245,))
    else: d.rounded_rectangle((x, y, x + g, y + h), h // 2, fill=(255, 255, 255, 25), outline=(255, 255, 255, 230), width=3)
    yaz(k, (x + g / 2, y + (h - boy * 1.18) / 2), s, fn, BEYAZ, ar=1, hiza="orta", golge=False)
    return g


def bilet_katmani(V, B, kanca):
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); k.alpha_composite(gradyan(520, 150, 1100, 205))
    lg = K.logo("bilet", 210); k.alpha_composite(lg, (W // 2 - lg.width // 2, 190))
    FC.el_yaz(k, W / 2, 845, kanca, 84, (255, 196, 110), aci=3, gen=W - 120)
    x, y, w, h = 80, 990, W - 160, 520
    koyu_kart(k, x, y, w, h)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    bd = bayrak_daire(B["bayrak"], 56); tx = x + 44
    if bd: k.alpha_composite(bd, (tx, y + 42)); tx += bd.width + 18
    sh = K.buyuk(B["varis"]); yaz(k, (tx, y + 40), sh, sigdir(sh, "k7", 62, w - 400, 2), BEYAZ, ar=2)
    rota = f"{B['k1']}  {B['k2']}"; rf = f("k6", 40); gr = olc(d0, rota, rf)
    xr = x + w - 44 - gr - 50
    yaz(k, (xr, y + 52), B["k1"], rf, BEYAZ); u = ucak_beyaz(30); k.alpha_composite(u, (int(xr + olc(d0, B["k1"], rf) + 10), y + 62))
    yaz(k, (x + w - 44, y + 52), B["k2"], rf, BEYAZ, hiza="sag")
    fs = K.tlf(K.say(B["fiyat"])); boy = 190
    while boy > 120 and olc(d0, fs, f("k7", boy)) + olc(d0, "TL", f("k7", int(boy * .34))) > w - 400: boy -= 4
    g1 = olc(d0, fs, f("k7", boy))
    yaz(k, (x + 40, y + 120), fs, f("k7", boy), ALTIN); yaz(k, (x + 52 + g1, y + 120 + boy * 0.6), "TL", f("k7", int(boy * .34)), ALTIN)
    hy = y + 150; hx = x + w - 44
    for s, tur in [(B["yon"], "c"), ("AKTARMASIZ" if B["direkt"] else (B["akt"] or "AKTARMALI"), "yesil" if B["direkt"] else "c")]:
        t = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); gw = hap(t, 0, 0, s, tur, 34)
        k.alpha_composite(t.crop((0, 0, gw + 2, 64)), (int(hx - gw), hy)); hy += 80
    ImageDraw.Draw(k).line([(x + 40, y + 360), (x + w - 40, y + 360)], fill=(255, 255, 255, 60), width=2)
    tk = C.tarih_kisa(V); yaz(k, (x + 44, y + 392), tk, sigdir(tk, "k7", 60, 480), BEYAZ, ar=1)
    yaz(k, (x + w - 44, y + 388), str(V.get("havayolu", "")), f("b6", 34), (236, 240, 246), hiza="sag")
    vz = B["vize"].capitalize().replace("Vi̇zesi̇z", "Vizesiz") if B["vize"] else ""
    if B["vize"] == "VİZESİZ": vz = "Vizesiz"
    if vz: yaz(k, (x + w - 44, y + 436), vz, f("b6", 32), (150, 240, 185) if B["vize"] in ("VİZESİZ", "KİMLİKLE") else SOLUK, hiza="sag")
    yaz(k, (W / 2, 1560), "Ucuz rotaları biz buluruz, sen takip etmeyi unutma!", f("k6", 42), BEYAZ, hiza="orta")
    return k


def gonder_hapi():
    fn = f("k7", 40); s = "Beraber gitmek istediğin arkadaşına gönder"; d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ik = 44; g = int(olc(d0, s, fn)) + ik + 18 + 70; h = 96
    im = Image.new("RGBA", (g + 40, h + 40), (0, 0, 0, 0))
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle((24, 30, g + 16, h + 26), h // 2, fill=(0, 6, 20, 140))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(12)))
    ImageDraw.Draw(im).rounded_rectangle((20, 20, 20 + g, 20 + h), h // 2, fill=(255, 255, 255, 248))
    im.alpha_composite(ozel_cam.ucak_ikon(ik, LACI + (255,)), (20 + 35, 20 + (h - ik) // 2))
    yaz(im, (20 + 35 + ik + 18, 20 + h / 2 - 25), s, fn, LACI, golge=False)
    if im.width > W - 80: im = im.resize((W - 80, int(im.height * (W - 80) / im.width)), Image.LANCZOS)
    return im


def yer_katmani(ad, gh):
    k = Image.new("RGBA", (W, H), (0, 0, 0, 0)); k.alpha_composite(gradyan(260, 70, 760, 200))
    fn = inter(64, "SemiBold"); y = 1300
    ImageDraw.Draw(k).line([(72, y + 4), (72, y + 84)], fill=(255, 255, 255, 235), width=5)
    yaz(k, (98, y), ad, fn, BEYAZ)
    k.alpha_composite(gh, (W // 2 - gh.width // 2, 1490))
    return k


def otel_sec(V):
    L = (V.get("otel") or {}).get("liste") or []
    def n(x):
        try: return float(str(x).replace(".", "").replace(",", "."))
        except Exception: return None
    L = [o for o in L if n(o.get("fiyat")) and n(o.get("puan"))]
    eko = sorted([o for o in L if n(o["puan"]) >= 7.5], key=lambda o: n(o["fiyat"]))
    kal = sorted([o for o in L if n(o["puan"]) >= 8.5], key=lambda o: n(o["fiyat"]))
    e = eko[0] if eko else None; q = next((o for o in kal if o is not e), None)
    return e, q


def otel_karti(etiket, o, renk):
    w, h = W - 160, 300; k = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    gl = Image.new("RGBA", k.size, (0, 0, 0, 0)); ImageDraw.Draw(gl).rounded_rectangle((36, 44, w + 30, h + 40), 40, fill=(0, 4, 14, 120))
    k.alpha_composite(gl.filter(ImageFilter.GaussianBlur(16)))
    ImageDraw.Draw(k).rounded_rectangle((30, 30, 30 + w, 30 + h), 40, fill=(10, 18, 34, 205), outline=(255, 255, 255, 60), width=2)
    d0 = ImageDraw.Draw(Image.new("L", (1, 1))); fe = f("k6", 30); ge = int(olc(d0, etiket, fe)) + 40
    ImageDraw.Draw(k).rounded_rectangle((70, 66, 70 + ge, 66 + 52), 26, fill=renk + (255,))
    yaz(k, (70 + ge / 2, 74), etiket, fe, LACI if renk != YESIL else BEYAZ, hiza="orta", golge=False)
    ad = o["ad"]; yaz(k, (70, 140), ad, sigdir(ad, "k6", 50, w - 120), BEYAZ)
    kmp = " · Kampanyalı" if o.get("kampanya") else ""
    cx, cy, R = 86, 232, 16   # yıldız (yazı tipinde ★ yok, elle çizilir)
    pts = [(cx + (R if i % 2 == 0 else R * 0.45) * math.sin(math.pi * i / 5), cy - (R if i % 2 == 0 else R * 0.45) * math.cos(math.pi * i / 5)) for i in range(10)]
    ImageDraw.Draw(k).polygon(pts, fill=(255, 214, 120, 255))
    yaz(k, (112, 212), f"{o['puan']}{kmp}", f("b6", 34), (255, 214, 120))
    fs = f"{o['fiyat']} TL"; yaz(k, (30 + w - 40, 128), fs, f("k7", 92), ALTIN, hiza="sag")
    yaz(k, (30 + w - 40, 232), "gecelik", f("b6", 32), SOLUK, hiza="sag")
    return k


def main(kimlik):
    klasor = KOK / "docs" / kimlik
    V = json.load(open(klasor / "veri.json", encoding="utf-8")); V["normal"] = ""
    P = json.load(open(KOK / "sablon" / "d_plan" / f"{kimlik}.json", encoding="utf-8"))
    B = bilgiler(V)
    is_ = KOK / "sablon" / "is_kisa" / f"{kimlik}-D"
    if is_.exists(): shutil.rmtree(is_)
    is_.mkdir(parents=True)
    # müzik ve vuruşlar → zaman çizelgesi
    parca = (KOK / "sablon" / P["muzik"]) if P.get("muzik") else KR.muzik(V, kimlik)
    ofs = float(P.get("muzik_bas", C.muzik_baslangici(parca)))
    toplam0 = sum(s for _, s in ZAMAN)
    vur = vuruslar(parca, ofs, toplam0)
    sinir = [0.0]
    for _, s in ZAMAN: sinir.append(sinir[-1] + s)
    sinir = [0.0] + [oturt(t, vur) for t in sinir[1:-1]] + [sinir[-1]]
    yer_bas, yer_son = sinir[2], sinir[3]
    n = len(P["yerler"]); kes = [yer_bas + (yer_son - yer_bas) * i / n for i in range(n + 1)]
    kes = [kes[0]] + [oturt(t, vur, 0.2) for t in kes[1:-1]] + [kes[-1]]
    print("vuruş sayısı:", len(vur), "sınırlar:", [round(x, 2) for x in sinir], "yer kesmeleri:", [round(x, 2) for x in kes])
    # görüntüler
    bv = P["bilet_video"]; b_kr = kesit(bv["kaynak"], bv["id"], is_, "bilet", sinir[1] + 0.3, bv.get("bas"), bv.get("url"))
    yerler = []
    for i, y in enumerate(P["yerler"]):
        kr = kesit(y["kaynak"], y["id"], is_, f"y{i}", (kes[i + 1] - kes[i]) + 0.3, y.get("bas"), y.get("url"))
        if kr: yerler.append({"ad": y["ad"], "kr": kr, "id": y["id"], "kaynak": y["kaynak"], "s": kes[i], "e": kes[i + 1]})
    ov = P["otel_video"]; o_kr = kesit(ov["kaynak"], ov["id"], is_, "otel", sinir[5] - sinir[3] + 0.3, ov.get("bas"), ov.get("url"))
    kv = P.get("kapanis_video", bv); k_kr = kesit(kv["kaynak"], kv["id"], is_, "kap", sinir[6] - sinir[5] + 0.3, kv.get("bas"), kv.get("url")) if kv is not bv else b_kr
    if not b_kr or not yerler or not o_kr: raise SystemExit("Görüntü indirilemedi")
    if len(yerler) < n:   # eksik yer varsa süreyi kalanlara böl
        for j, y in enumerate(yerler): y["s"] = yer_bas + (yer_son - yer_bas) * j / len(yerler); y["e"] = yer_bas + (yer_son - yer_bas) * (j + 1) / len(yerler)
    # katmanlar
    kanca = P.get("kanca") or FC.kanca_metni(V, B)
    bk = bilet_katmani(V, B, kanca)
    gh = gonder_hapi(); yk = [yer_katmani(y["ad"], gh) for y in yerler]
    konak = Image.new("RGBA", (W, H), (0, 0, 0, 0)); konak.alpha_composite(gradyan(0, 0, 1400, 170))
    FC.el_yaz(konak, W / 2, 820, P.get("konak_soru", "Peki burada konaklama ne kadar?"), 104, BEYAZ, aci=3, gen=W - 110)
    eko, kal = otel_sec(V); ot = (V.get("otel") or {})
    otel_ust = Image.new("RGBA", (W, H), (0, 0, 0, 0)); otel_ust.alpha_composite(gradyan(520, 160, 1300, 215))
    yaz(otel_ust, (W / 2, 400), f"{ot.get('tarihler', '')}  ·  {ot.get('gece', 1)} gece  ·  {ot.get('kisi', 2)} kişi", f("k6", 44), BEYAZ, hiza="orta")
    yaz(otel_ust, (W / 2, 462), str(ot.get("bolge", "")).title().replace("·", "·"), f("b6", 34), SOLUK, hiza="orta")
    yaz(otel_ust, (60, 1830), "Bölge görüntüsü", f("b5", 26), (255, 255, 255, 150))
    kartlar = [x for x in [otel_karti("Ekonomik seçim", eko, (255, 214, 120)) if eko else None,
                           otel_karti("Kaliteli seçim", kal, YESIL) if kal else None] if x]
    kapan = Image.new("RGBA", (W, H), (6, 12, 26, 205))
    lg = K.logo("bilet", 300); kapan.alpha_composite(lg, (W // 2 - lg.width // 2, 360))
    FC.el_yaz(kapan, W / 2, 640, "Hangi şehre ucuz bilet bulmamızı istersin?", 92, BEYAZ, aci=2, gen=W - 120)
    yaz(kapan, (W / 2, 900), "Yorumlara yaz!", f("k7", 76), ALTIN, hiza="orta")
    yaz(kapan, (W / 2, 1180), "Uçuş ve otel linkleri için", f("b6", 38), SOLUK, hiza="orta")
    yaz(kapan, (W / 2, 1232), "bio'daki WhatsApp kanalımıza göz at.", f("b6", 38), SOLUK, hiza="orta")
    yaz(kapan, (W / 2, 1360), "@geziobilet   ·   @geziotatil", f("k6", 38), (255, 214, 120), ar=2, hiza="orta")
    pencere_m = Image.new("L", (W, H), 0)
    def pencere(prog):
        """Uçak camı: ortada küçük camdan tam ekrana açılır."""
        s = 0.56 + 0.44 * K.ease(prog); cw, ch = int(W * s * 0.86 + W * 0.14 * prog), int(H * s * 0.62 + H * 0.38 * prog)
        r = int(min(cw, ch) * 0.46 * (1 - prog) + 2)
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rounded_rectangle((W // 2 - cw // 2, H // 2 - ch // 2 - 40, W // 2 + cw // 2, H // 2 + ch // 2 - 40), r, fill=255)
        return m
    T = sinir; toplam = T[-1]
    def cerceve(t):
        if t < T[1]:
            img = K.kenburns(kare(b_kr, t), t / T[1], W, H, 1.0, 1.04) if False else kare(b_kr, t)
            k = img.convert("RGBA"); k.alpha_composite(bk); return k
        if t < T[2]:
            p_ = (t - T[1]) / (T[2] - T[1]); zemin = Image.new("RGBA", (W, H), (14, 18, 28, 255))
            ic = kare(yerler[0]["kr"], 0).convert("RGBA"); acil = max(0.0, (p_ - 0.55) / 0.45)
            m = pencere(acil); zemin.paste(ic, (0, 0), m)
            if acil < 1:
                c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
                bb = m.getbbox()
                if bb: cd.rounded_rectangle((bb[0] - 18, bb[1] - 18, bb[2] + 18, bb[3] + 18), int(min(bb[2] - bb[0], bb[3] - bb[1]) * 0.46 * (1 - acil)) + 20, outline=(200, 204, 212, int(255 * (1 - acil))), width=22)
                zemin.alpha_composite(c)
                a = 1 - acil; tx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                FC.el_yaz(tx, W / 2, H // 2 - 130, "Oraya gittiğinde", 100, BEYAZ, aci=2)
                FC.el_yaz(tx, W / 2, H // 2 - 10, "seni ne bekliyor?", 100, BEYAZ, aci=2)
                if a < 1: tx.putalpha(tx.getchannel("A").point(lambda v: int(v * a)))
                zemin.alpha_composite(tx)
            return zemin
        if t < T[3]:
            j = max(i for i, y in enumerate(yerler) if y["s"] <= t + 1e-6); y = yerler[j]
            k = kare(y["kr"], t - y["s"]).convert("RGBA"); k.alpha_composite(yk[j]); return k
        if t < T[5]:
            k = kare(o_kr, t - T[3]).convert("RGBA")
            if t < T[4]: k.alpha_composite(konak); return k
            k.alpha_composite(otel_ust); lt = t - T[4]
            for i, kt in enumerate(kartlar):
                a = min(1, max(0, (lt - 0.15 - i * 0.6) / 0.35))
                if a <= 0: continue
                dy = int(60 * (1 - K.ease(a))); kk = kt if a >= 1 else kt.copy()
                if a < 1: kk.putalpha(kt.getchannel("A").point(lambda v: int(v * a)))
                k.alpha_composite(kk, (W // 2 - kt.width // 2, 640 + i * 380 + dy))
            return k
        k = kare(k_kr, t - T[5]).convert("RGBA"); k = k.filter(ImageFilter.GaussianBlur(6)); k.alpha_composite(kapan); return k
    gor = klasor / "_d_v.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(gor)], stdin=subprocess.PIPE)
    ilk = None; nk = int(round(toplam * FPS))
    gec = {T[3]: 0.25, T[4]: 0.25, T[5]: 0.3}   # yumuşak geçişler (yerler arası kesmeler sert, vuruşta)
    for fi in range(nk):
        t = fi / FPS; img = cerceve(t).convert("RGB")
        for tb, gs in gec.items():
            if tb - gs < t < tb: img = Image.blend(img, cerceve(tb + 0.001).convert("RGB"), (t - (tb - gs)) / gs)
        if fi == 0: ilk = img
        if t > toplam - 0.3: img = Image.blend(img, ilk, (t - (toplam - 0.3)) / 0.3)
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    cik = klasor / "d_format.mp4"
    filtre = f"[1:a]atrim=0:{toplam:.2f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,afade=t=out:st={max(0, toplam - 0.5):.2f}:d=0.5,volume=0.9[a]"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(gor), "-ss", f"{ofs:.2f}", "-stream_loop", "-1", "-i", str(parca),
                        "-filter_complex", filtre, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                        "-t", f"{toplam:.2f}", "-movflags", "+faststart", str(cik)])
    gor.unlink(missing_ok=True)
    if r.returncode: raise SystemExit("ses hatası")
    ilk.save(klasor / "d_format_kapak.jpg", quality=90)
    par = [(kare(b_kr, 1.0), "bilet")] + [(kare(y["kr"], 0.5), y["ad"]) for y in yerler] + [(kare(o_kr, 1.0), "otel bölge")]
    kol = Image.new("RGB", (len(par) * 240, 450), (10, 14, 24)); dk = ImageDraw.Draw(kol)
    for i, (im, a) in enumerate(par): kol.paste(im.resize((240, 426)), (i * 240, 0)); dk.text((i * 240 + 6, 430), K._ascii(a)[:30], fill=(255, 200, 80))
    kol.save(klasor / "_d_kesitler.jpg", quality=85)
    json.dump({"sure": round(toplam, 2), "muzik": parca.name, "sinirlar": [round(x, 2) for x in sinir], "kanca": kanca,
               "yerler": [[y["ad"], y["kaynak"], y["id"]] for y in yerler], "otel": [eko and eko["ad"], kal and kal["ad"]]},
              open(klasor / "d_format.json", "w", encoding="utf-8"), ensure_ascii=False)
    shutil.rmtree(is_, ignore_errors=True)
    print(f"D formatı -> docs/{kimlik}/d_format.mp4 ({toplam:.1f} sn)")


if __name__ == "__main__":
    main(sys.argv[1])
