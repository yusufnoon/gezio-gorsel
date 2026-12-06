"""KAR HARİTASI — @geziotatil kampanya Reels'i, Fırsat Tasarımı kartı OLMADAN (Yusuf 06.12 13:34: "1 harika, 1'den yapalım").
Fikir: "Bu hafta sonu kayak kaç TL?" — 2,5D Türkiye haritası (eğik düzlem + kalınlık gölgesi + yağan kar), kamera doğuya iner,
kayak bölgeleri pahalıdan ucuza tek tek yanar, fiyatlar cam satırlarda birikir; en sonda en ucuz bölge büyür.
Marka dili (Gezio kimliği): Bricolage kanca beyaz + turuncu, turuncu fiyat, cam satırlar, takip bildirimi, ortak son sayfa, zil.
Harita: Natural Earth 50m (kamu malı, sablon/harita). Kullanım: python kar_haritasi.py <plan.json> [--kare 1,5,12]
Çıktı: docs/<kimlik>/kar_haritasi.mp4 + kar_haritasi.json (+ kapak_kar.jpg)."""
import json, math, sys, subprocess, pathlib, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import gezio_kimlik as G

KOK = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
TUR = G.TURUNCU
# --- harita bölgesi (Türkiye + komşuların kenarı), yüksek çözünürlük
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = 24.0, 47.5, 33.5, 44.0
S = 200.0
COSL = math.cos(math.radians(39.0))
def proj(lon, lat): return ((lon - LON_MIN) * COSL * S, (LAT_MAX - lat) * S)
DW, DH = [int(round(v)) for v in proj(LON_MAX, LAT_MIN)]

def halkalar(geom):
    t, c = geom["type"], geom["coordinates"]
    return [c] if t == "Polygon" else c if t == "MultiPolygon" else []

def maske_ciz(feats, iso=None):
    m = Image.new("L", (DW, DH), 0); d = ImageDraw.Draw(m)
    for ft in feats:
        if iso and ft["properties"].get("ADM0_A3") not in iso and ft["properties"].get("ISO_A3") not in iso: continue
        for poly in halkalar(ft["geometry"]):
            for k, ring in enumerate(poly):
                pts = [proj(a, b) for a, b in ring]
                if len(pts) > 2: d.polygon(pts, fill=0 if k else 255)
    return m

def gurultu(seed, olcekler=((6, 0.5), (18, 0.3), (60, 0.2))):
    rng = np.random.default_rng(seed); out = np.zeros((DH, DW), np.float32)
    for k, a in olcekler:
        sm = rng.random((max(2, DH // k), max(2, DW // k))).astype(np.float32)
        out += a * np.asarray(Image.fromarray((sm * 255).astype(np.uint8)).resize((DW, DH), Image.BICUBIC), np.float32) / 255
    return out

def doku():
    yol = KOK / "sablon/harita"
    kara = json.load(open(yol / "ne_50m_land.geojson")); ulke = json.load(open(yol / "ne_50m_admin_0_countries.geojson"))
    km = np.asarray(maske_ciz(kara["features"]), np.float32) / 255
    tm_img = maske_ciz(ulke["features"], {"TUR"}); tm = np.asarray(tm_img, np.float32) / 255
    y = np.linspace(0, 1, DH)[:, None, None]
    deniz = np.concatenate([6 + 6 * y, 14 + 12 * y, 32 + 20 * y], 2) * np.ones((1, DW, 1))
    n = gurultu(3)[..., None]
    komsu = np.array([30, 40, 58], np.float32) + 14 * n
    # Türkiye: kar örtüsü + tepe gölgelendirmesi (yumuşak dağ sırtları, kuzeybatıdan ışık)
    h = gurultu(5, ((170, 0.6), (70, 0.3), (28, 0.1)))
    h = np.asarray(Image.fromarray((h / h.max() * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    gy, gx = np.gradient(h * 60)
    sh = np.clip(0.70 + (-gx * 0.9 - gy * 0.9), 0, 1.15)[..., None]
    kar = np.array([226, 236, 248], np.float32) * (0.70 + 0.36 * sh) - np.array([30, 18, 0], np.float32) * (1 - np.clip(sh, 0, 1))
    img = deniz * (1 - km[..., None]) + komsu * km[..., None]
    # kalınlık (2,5D): Türkiye maskesi aşağı kaydırılmış koyu levha
    kal = np.asarray(tm_img.transform((DW, DH), Image.AFFINE, (1, 0, 0, 0, 1, -16)).filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    img = img * (1 - kal) + np.array([60, 78, 108], np.float32) * kal
    golge = np.asarray(tm_img.transform((DW, DH), Image.AFFINE, (1, 0, -10, 0, 1, -30)).filter(ImageFilter.GaussianBlur(18)), np.float32)[..., None] / 255
    img = img * (1 - golge * 0.45)
    img = img * (1 - tm[..., None]) + np.clip(kar, 0, 255) * tm[..., None]
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    # Türkiye kıyı/sınır çizgisi: ince parlak kenar
    kenar = tm_img.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    beyaz = Image.new("RGBA", (DW, DH), (255, 255, 255, 255)); beyaz.putalpha(kenar.point(lambda v: min(255, v * 2) * 0.85))
    out.alpha_composite(beyaz)
    return out

def kamera_at(kam, t):
    if t <= kam[0][0]: return kam[0][1:]
    for a, b in zip(kam, kam[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = u * u * (3 - 2 * u)
            return [a[i] + (b[i] - a[i]) * u for i in (1, 2, 3)]
    return kam[-1][1:]

def persp(src, dst):
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]; B += [X, Y]
    c = np.linalg.solve(np.array(A, float), np.array(B, float))
    M = np.array([[c[0], c[1], c[2]], [c[3], c[4], c[5]], [c[6], c[7], 1.0]])
    return tuple(c), np.linalg.inv(M)

def harita_kare(DOKU, kam, merkez_y):
    lon, lat, olcek = kam
    cx, cy = proj(lon, lat); gw, gh = W / olcek, H / olcek
    x0, y0 = cx - gw / 2, cy - gh * merkez_y
    src = [(x0 + gw * 0.12, y0), (x0 + gw * 0.88, y0), (x0 + gw * 1.08, y0 + gh), (x0 - gw * 0.08, y0 + gh)]
    coef, Minv = persp(src, [(0, 0), (W, 0), (W, H), (0, H)])
    fr = DOKU.transform((W, H), Image.PERSPECTIVE, coef, Image.BICUBIC, fillcolor=(6, 14, 32, 255))
    def ekran(lo, la):
        v = Minv @ np.array([*proj(lo, la), 1.0]); return v[0] / v[2], v[1] / v[2]
    return fr, ekran

def vinyet(alt_guc):
    y = np.linspace(-1, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    a = np.clip((x ** 2 * 0.30 + y ** 2 * 0.20) * 230, 0, 190)
    a = np.maximum(a, np.clip(1 - (np.linspace(0, H, H)[:, None] / 420), 0, 1) ** 1.4 * 150)   # üstte logo/kanca için
    a = a + np.clip((y - 0.0) * 260 * alt_guc, 0, 190)
    v = np.zeros((H, W, 4), np.uint8); v[..., 2] = 18; v[..., 1] = 8; v[..., 0] = 3; v[..., 3] = np.clip(a, 0, 225)
    return Image.fromarray(v, "RGBA")

# ---- kar taneleri (iki katman, parallax)
random.seed(11)
KAR = [(random.uniform(0, W), random.uniform(0, H), random.choice((2, 2, 3, 3, 4, 5)), random.uniform(40, 120), random.uniform(0, 6.28), random.random() < 0.35) for _ in range(230)]
def kar_ciz(im, t, yogun=1.0):
    d = ImageDraw.Draw(im)
    for i, (x, y, r, v, f, on) in enumerate(KAR):
        if i > 150 * yogun + 40: break
        yy = (y + t * v * (1.6 if on else 1)) % (H + 40) - 20
        xx = (x + math.sin(t * 0.9 + f) * 22) % W
        rr = r * (1.5 if on else 1)
        d.ellipse((xx - rr, yy - rr, xx + rr, yy + rr), fill=(255, 255, 255, 230 if on else 150))

def tl(s): return f"{int(s):,}".replace(",", ".")

def cam_satirlar(fr, kutular, r=28, ton=0.5):
    """Birden çok cam kutu, tek bulanıklıkla (kare başına bir kez)."""
    if not kutular: return fr
    base = fr.convert("RGB"); sm = base.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BICUBIC)
    sm = Image.blend(sm, Image.new("RGB", (W, H), (10, 22, 40)), ton)
    m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m); e = Image.new("L", (W, H), 0); ed = ImageDraw.Draw(e)
    for (b, a) in kutular:
        md.rounded_rectangle(b, r, fill=int(255 * a)); ed.rounded_rectangle(b, r, outline=int(130 * a), width=2)
    out = Image.composite(sm, base, m); out = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), out, e)
    return out.convert("RGBA")

def main(plan_yolu, kare_list=None):
    P = json.load(open(plan_yolu, encoding="utf-8")); K = P["kimlik"]
    klasor = KOK / "docs" / K; klasor.mkdir(parents=True, exist_ok=True)
    DOKU = doku()
    B = P["bolgeler"]                      # pahalıdan ucuza sırayla
    T = P["zaman"]; t_son = T["son"]; SURE = T["bitis"]
    kam = [[0, 36.0, 39.3, 0.34], [0.9, 38.6, 39.3, 0.62], [T["zoom0"], 38.9, 39.3, 0.68], [T["zoom1"], 40.95, 40.0, 1.15],
           [T["kazanan"], 41.0, 40.0, 1.22], [T["kazanan"] + 1.4, B[-1]["lon"], B[-1]["lat"], 1.7], [SURE, B[-1]["lon"], B[-1]["lat"], 1.85]]
    VIN = vinyet(0.9); VIN2 = vinyet(1.6); KOYU = Image.new("RGBA", (W, H), (4, 10, 24, 120))
    G.PIL_MOD = True; TK = G.bildirim_takip(); G.PIL_MOD = False
    son_np = G.son_sayfa(serit=P.get("serit", "Otel linkleri WhatsApp kanalımızda"))
    SON = Image.fromarray(np.clip(son_np, 0, 255).astype(np.uint8), "RGBA")
    LOGO = G.pil_katman(lambda im, d: G.logo_ortala(im, "tatil", 250, 170))
    def UYARI_(im, d):   # 06.12 Yusuf: videonun altında sabit not
        if P.get("uyari"): G.golgeli(im, (W / 2, 1528), P["uyari"], G.IM(26), (255, 255, 255, 200), anchor="mm", g=170, bl=5)
    UYARI = G.pil_katman(UYARI_)
    # --- kapak/hook katmanı
    def HOOK(im, d):
        G.kanca_iki(im, d, P["kanca"], 500, boy=96)
        hp = P["hap"]; f = G.IB(34); w = d.textlength(hp, font=f) + 80; box = (W / 2 - w / 2, 650, W / 2 + w / 2, 724)
        d.rounded_rectangle(box, 37, fill=(10, 18, 34, 200), outline=(255, 255, 255, 110), width=2)
        d.text((W / 2, 688), hp, font=f, fill=(255, 255, 255, 245), anchor="mm")
        im.alpha_composite(G.rozet_katman((W, H), (box[0] - 50, box[1] - 34, box[2], box[3]), "KAMPANYA"))
    HK = G.pil_katman(HOOK)
    def BASLIK(im, d): G.kanca_iki(im, d, P["baslik2"], 420, boy=66)
    BK = G.pil_katman(BASLIK)
    RX0, RX1, RY0, RH, RG = 100, 980, 990, 108, 10
    def satir_ic(o, kazan, u_fiyat=1.0, gizli=False):
        im = Image.new("RGBA", (RX1 - RX0, RH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if gizli:
            d.text((32, RH / 2 - 16), o["bolge"], font=G.IS(26), fill=(255, 255, 255, 190), anchor="lm")
            d.text((32, RH / 2 + 20), "En ucuzu hangisi?", font=G.BC6(40), fill=(255, 255, 255, 250), anchor="lm")
            d.text((RX1 - RX0 - 34, RH / 2 + 4), "?", font=G.BC7(76), fill=G.ALTIN + (255,), anchor="rm")
            return im
        ust_ = f"{o['bolge']} · {o['not']}"; d.text((32, RH / 2 - 18), ust_, font=G.IS(26), fill=(255, 255, 255, 200), anchor="lm")
        if kazan:
            x_ = 32 + d.textlength(ust_, font=G.IS(26)) + 14; w_ = d.textlength("EN UCUZ", font=G.IB(22)) + 26
            d.rounded_rectangle((x_, RH / 2 - 34, x_ + w_, RH / 2 - 2), 16, fill=TUR + (255,))
            d.text((x_ + w_ / 2, RH / 2 - 18), "EN UCUZ", font=G.IB(22), fill=(255, 255, 255, 255), anchor="mm")
        ad = o["otel"]; fa = G.BC6(42)
        while d.textlength(ad, font=fa) > 520: fa = G.BC6(fa.size - 2)
        d.text((32, RH / 2 + 20), ad, font=fa, fill=(255, 255, 255, 255), anchor="lm")
        fiy = o.get("_goster", o["fiyat"]); fs = G.BC7(70 if kazan else 62)
        tw = d.textlength(" TL", font=G.BC7(40))
        d.text((RX1 - RX0 - 30, RH / 2 + 6), " TL", font=G.BC7(40), fill=G.ALTIN + (255,), anchor="rm")
        d.text((RX1 - RX0 - 30 - tw, RH / 2 + 4), tl(fiy), font=fs, fill=G.ALTIN + (255,), anchor="rm")
        return im

    n = int(SURE * FPS); kareler = range(n) if kare_list is None else [int(x * FPS) for x in kare_list]
    p = None
    if kare_list is None:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", str(klasor / "_kar_sessiz.mp4")], stdin=subprocess.PIPE)
    kapak = None
    for i in kareler:
        t = i / FPS
        cam_ = kamera_at(kam, t); merkez = 0.36 + 0.14 * (1 - G.ease((t - T["zoom0"]) / (T["zoom1"] - T["zoom0"])))
        fr, ekran = harita_kare(DOKU, cam_, merkez)
        fr.alpha_composite(VIN if t < T["kazanan"] else Image.blend(VIN, VIN2, min(1, (t - T["kazanan"]) / 1.0)))
        if t > T["kazanan"]: k_ = KOYU.copy(); k_.putalpha(int(120 * min(1, (t - T["kazanan"]) / 0.8))); fr.alpha_composite(k_)
        kar_ciz(fr, t, 1.0 if t < T["kazanan"] else 1.6)
        d = ImageDraw.Draw(fr)
        # --- pinler
        for k, o in enumerate(B):
            ti = T["satir"][k]
            on_ = t < T["zoom0"]                        # kapakta: hepsi "?" nokta, nabız
            u = 1.0 if on_ else G.ease((t - ti) / 0.45)
            if not on_ and t >= T["zoom0"] and t < ti: u = 0.35   # sırası gelmemiş: soluk nokta
            x, y = ekran(o["lon"], o["lat"])
            if t > T["kazanan"] + 0.6: continue
            if t > T["kazanan"]: u *= max(0, 1 - (t - T["kazanan"]) / 0.6)
            if u <= 0.01: continue
            nab = (t * 0.8 + k * 0.3) % 1.4 / 1.4; r2 = 12 + 34 * nab
            d.ellipse((x - r2, y - r2, x + r2, y + r2), outline=TUR + (int(160 * (1 - nab) * u),), width=3)
            r = 11 if on_ or u < 0.5 else 13 * u
            d.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5), fill=(255, 255, 255, int(255 * min(1, u + 0.3))))
            d.ellipse((x - r, y - r, x + r, y + r), fill=TUR + (int(255 * min(1, u + 0.3)),))
            if not on_ and t >= ti and t < T["kazanan"] + 0.3:
                f = G.BR(46); ad = o["pin"]; tw = d.textlength(ad, font=f)
                lx = min(max(x + o.get("dx", 0), tw / 2 + 70), W - tw / 2 - 70)
                ly = (y + 62 + 10 * (1 - u)) if o.get("asagi") else (y - 34 - 10 * (1 - u))
                if o.get("yan"): G.golgeli(fr, (x + 30, y + 14), ad, f, (255, 255, 255, int(255 * u)), anchor="lm", g=int(170 * u), bl=6)
                else: G.golgeli(fr, (lx, ly), ad, f, (255, 255, 255, int(255 * u)), anchor="ms", g=int(170 * u), bl=6)
        # --- üst yazılar
        if t < T["zoom0"] + 0.5:
            a = 1 - G.ease((t - T["zoom0"]) / 0.5) if t > T["zoom0"] else 1
            hk = HK if a >= 1 else Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), HK, a)
            fr.alpha_composite(hk)
        if t < t_son - 0.3: fr.alpha_composite(LOGO)
        if T["zoom0"] + 0.6 < t < T["kazanan"] + 0.6:
            a = min(G.ease((t - T["zoom0"] - 0.6) / 0.5), 1 - G.ease((t - T["kazanan"]) / 0.6))
            fr.alpha_composite(Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 0)), BK, a))
        # --- cam satırlar
        kut, ic = [], []
        for k, o in enumerate(B):
            ti = T["satir"][k]
            if t < ti or t > T["kazanan"] + 0.8: continue
            a = G.ease((t - ti) / 0.4)
            if t > T["kazanan"]: a *= 1 - G.ease((t - T["kazanan"]) / 0.6)
            kazan = k == len(B) - 1; gizli = kazan and t < T["acilis"]
            if kazan and not gizli:   # fiyat bir önceki satırdan sayarak iner
                v = G.ease((t - T["acilis"]) / 0.8); o["_goster"] = round(B[-2]["fiyat"] + (o["fiyat"] - B[-2]["fiyat"]) * v)
            y0 = RY0 + k * (RH + RG) + (1 - a) * 40
            kut.append(((RX0, y0, RX1, y0 + RH), a)); ic.append((satir_ic(o, kazan, gizli=gizli), y0, a, kazan and not gizli))
        if kut:
            fr = cam_satirlar(fr, kut)
            d = ImageDraw.Draw(fr)
            for im_, y0, a, vurgu in ic:
                if vurgu:
                    ol = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(ol).rounded_rectangle((RX0, y0, RX1, y0 + RH), 28, outline=TUR + (int(255 * a),), width=4)
                    fr.alpha_composite(ol)
                im_a = im_.copy(); im_a.putalpha(im_.getchannel("A").point(lambda v: v * a))
                fr.alpha_composite(im_a, (RX0, int(y0)))
        # --- kazanan sahnesi
        if T["kazanan"] + 0.5 < t < t_son:
            a = min(G.ease((t - T["kazanan"] - 0.5) / 0.5), 1 - G.ease((t - t_son + 0.4) / 0.4))
            Z = P["kazanan"]
            def KZ(im, d):
                G.kanca_iki(im, d, Z["ust"], 700, boy=92)
                fs = G.BC7(230); fw = d.textlength(tl(B[-1]["fiyat"]), font=fs); tw = d.textlength(" TL", font=G.BC7(90))
                x0 = W / 2 - (fw + tw) / 2
                G.golgeli(im, (x0, 880), tl(B[-1]["fiyat"]), fs, G.ALTIN, anchor="lm", g=200, bl=12)
                G.golgeli(im, (x0 + fw, 916), " TL", G.BC7(90), G.ALTIN, anchor="lm", g=180)
                d.text((W / 2, 1040), Z["otel"], font=G.IS(40), fill=(255, 255, 255, 250), anchor="mm")
                d.text((W / 2, 1092), Z["alt"], font=G.IM(32), fill=(255, 255, 255, 215), anchor="mm")
                hp = Z["yerel"]; f = G.IB(34); w = d.textlength(hp, font=f) + 80
                d.rounded_rectangle((W / 2 - w / 2, 1170, W / 2 + w / 2, 1244), 37, fill=(10, 18, 34, 205), outline=(255, 255, 255, 110), width=2)
                d.text((W / 2, 1208), hp, font=f, fill=(255, 255, 255, 245), anchor="mm")
            kz = G.pil_katman(KZ); kz.putalpha(kz.getchannel("A").point(lambda v: v * a))
            fr.alpha_composite(kz, (0, int((1 - a) * 30)))
            # takip bildirimi (liste/kaydet: son madde civarı)
            tg = T["takip"]
            if tg < t < t_son - 0.2:
                b = min(G.giris(t, tg, 0.35), 1 - G.giris(t, t_son - 0.5, 0.3))
                tk = Image.fromarray(np.clip(TK, 0, 255).astype(np.uint8), "RGBA") if isinstance(TK, np.ndarray) else TK
                tk = tk.copy(); tk.putalpha(tk.getchannel("A").point(lambda v: v * b))
                fr.alpha_composite(tk, (0, int((1 - b) * 50)))
        # --- son sayfa
        if t >= t_son - 0.1:
            a = G.ease((t - t_son + 0.1) / 0.45)
            kar_ = Image.new("RGBA", (W, H), (4, 10, 22, int(205 * a))); fr.alpha_composite(kar_)
            s_ = SON.copy(); s_.putalpha(SON.getchannel("A").point(lambda v: v * a)); fr.alpha_composite(s_)
        fr.alpha_composite(UYARI)
        rgb = fr.convert("RGB")
        if i == int(1.0 * FPS): kapak = rgb
        if p: p.stdin.write(rgb.tobytes())
        else: rgb.save(klasor / f"_kar_{t:05.2f}.jpg", quality=88)
    if p:
        p.stdin.close(); p.wait()
        if kapak: kapak.save(klasor / "kapak_kar.jpg", quality=92)
        ses(P, klasor, SURE)

def ses(P, klasor, SURE):
    T = P["zaman"]; S_ = KOK / "sablon"
    m = G.muzik_sec("piyano", P["kimlik"] + "-kar", senkron=False) or {"muzik": "muzik_katalog/piyano/piyano-mx168.mp3"}
    olay = [("ses/gezio_ding.wav", 0.0, 0.9)] + [("ses/px_ding.wav", ti, 0.55) for ti in T["satir"][:-1]] + \
           [("ses/px_vuus.wav", T["zoom0"] + 0.1, 0.6), ("ses/px_tik3.wav", T["satir"][-1], 0.5), ("ses/px_kasa.wav", T["acilis"] + 0.75, 0.75),
            ("ses/px_vuus.wav", T["kazanan"] + 0.2, 0.5)]
    girdi = ["-i", str(klasor / "_kar_sessiz.mp4"), "-i", str(S_ / m["muzik"])]
    fl = [f"[1:a]atrim=0:{SURE},afade=t=in:st=0:d=0.6,afade=t=out:st={SURE - 1.4}:d=1.4,volume=0.75[m]"]
    for j, (f, t0, v) in enumerate(olay):
        girdi += ["-i", str(S_ / f)]; fl.append(f"[{j + 2}:a]adelay={int(t0 * 1000)}|{int(t0 * 1000)},volume={v}[e{j}]")
    fl.append("[m]" + "".join(f"[e{j}]" for j in range(len(olay))) + f"amix=inputs={len(olay) + 1}:normalize=0,atrim=0:{SURE}[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(klasor / "kar_haritasi.mp4")], check=True)
    (klasor / "_kar_sessiz.mp4").unlink(missing_ok=True)
    json.dump({"tur": "kar_haritasi", "sure": SURE, "muzik": pathlib.Path(m["muzik"]).name, "plan": P}, open(klasor / "kar_haritasi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("kar haritası:", klasor / "kar_haritasi.mp4")

if __name__ == "__main__":
    kl = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 and sys.argv[2] == "--kare" else None
    main(sys.argv[1], kl)
