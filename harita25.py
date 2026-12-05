"""2,5D rota haritası (Yusuf 05.12: "en fazla 2,5D, Blender yok").
Seri: "Dünyanın öbür ucuna en ucuz nasıl gidilir". Gerçek kıyı çizgileri (Natural Earth 50m, kamu malı),
eğik (perspektif) harita düzlemi + kabartma gölgesi + ayrı hızda kayan bulut katmanı + parlayan rota yayları.
Çıktı: sessiz 1080x1920 mp4 (ozel_reels'te "yerel:<ad>" videosu olarak kullanılır; yazılar/kartlar ozel_cam'den gelir).

Kullanım: python harita25.py <plan.json> <cikti.mp4>
plan.json: {"sure": 5.0, "noktalar": {"IST": [28.75, 41.26, "İstanbul"], ...},
            "yollar": [{"rota": ["IST","TYO"], "t0": 0.3, "t1": 2.4, "stil": "soluk"|"turuncu", "ucak": true}],
            "pinler": [{"kod": "ALA", "t": 1.9, "etiket": "16 saat mola"}],
            "ulkeler": ["TUR","KAZ","JPN"], "kamera": [[t, lon, lat, olcek], ...], "merkez_y": 560}"""
import json, math, sys, subprocess, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KOK = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
TUR = (254, 140, 1)
LAT0 = 40.0
S_DOKU = 26.0                       # doku çözünürlüğü: piksel / derece
LON_MIN, LON_MAX, LAT_MIN, LAT_MAX = -15.0, 180.0, -78.0, 88.0
COSL = math.cos(math.radians(LAT0))

def BR(s):
    f = ImageFont.truetype(str(KOK / "sablon/font/BricolageGrotesque.ttf"), s)
    f.set_variation_by_axes([96, 800, 100]); return f   # gezio_kimlik.BR ile aynı

def proj(lon, lat):                 # dokuda piksel
    return ((lon - LON_MIN) * COSL * S_DOKU, (LAT_MAX - lat) * S_DOKU)

DW, DH = [int(round(v)) for v in proj(LON_MAX, LAT_MIN)]

def halkalar(geom):
    t, c = geom["type"], geom["coordinates"]
    if t == "Polygon": return [c]
    if t == "MultiPolygon": return c
    return []

def doku(ulkeler):
    """Düz harita dokusu (bir kez): okyanus, kabartmalı kara, vurgulu ülkeler, ızgara."""
    yol = KOK / "sablon/harita"
    kara = json.load(open(yol / "ne_50m_land.geojson"))
    ulke = json.load(open(yol / "ne_50m_admin_0_countries.geojson"))
    # okyanus: dikey hafif degrade
    y = np.linspace(0, 1, DH)[:, None]
    ok = np.zeros((DH, DW, 3), np.float32)
    ok[..., 0] = 7 + 8 * y; ok[..., 1] = 16 + 14 * y; ok[..., 2] = 34 + 22 * y
    im = Image.fromarray(ok.clip(0, 255).astype(np.uint8)).convert("RGBA")
    # ızgara (enlem/boylam) — çok soluk
    g = ImageDraw.Draw(im)
    for lon in range(-10, 171, 10):
        x, _ = proj(lon, 0); g.line([(x, 0), (x, DH)], fill=(60, 90, 140, 28), width=1)
    for lat in range(0, 71, 10):
        _, yy = proj(0, lat); g.line([(0, yy), (DW, yy)], fill=(60, 90, 140, 28), width=1)
    maske = Image.new("L", (DW, DH), 0); md = ImageDraw.Draw(maske)
    for ft in kara["features"]:
        for poly in halkalar(ft["geometry"]):
            for k, ring in enumerate(poly):
                pts = [proj(a, b) for a, b in ring]
                if len(pts) > 2: md.polygon(pts, fill=0 if k else 255)
    vur = Image.new("L", (DW, DH), 0); vd = ImageDraw.Draw(vur)
    sinir = Image.new("RGBA", (DW, DH), (0, 0, 0, 0)); sd = ImageDraw.Draw(sinir)
    for ft in ulke["features"]:
        kod = ft["properties"].get("ADM0_A3")
        for poly in halkalar(ft["geometry"]):
            for k, ring in enumerate(poly):
                pts = [proj(a, b) for a, b in ring]
                if len(pts) < 3: continue
                sd.line(pts + [pts[0]], fill=(120, 150, 200, 40), width=1)
                if kod in ulkeler and not k: vd.polygon(pts, fill=255)
    # 2,5D kabartma: karanın altında aşağı kaymış koyu gövde + gölge
    golge = Image.new("RGBA", (DW, DH), (0, 0, 0, 0))
    golge.putalpha(maske.filter(ImageFilter.GaussianBlur(9)).point(lambda v: v * 0.75))
    im.alpha_composite(golge, (0, 14))
    govde = Image.new("RGBA", (DW, DH), (22, 32, 52, 255)); govde.putalpha(maske)
    im.alpha_composite(govde, (0, 7))
    ust = np.zeros((DH, DW, 4), np.uint8)
    ust[..., 0] = 40 + (12 * y).astype(np.uint8)[:, :1]; ust[..., 1] = 56 + (10 * y).astype(np.uint8)[:, :1]
    ust[..., 2] = 84 + (8 * y).astype(np.uint8)[:, :1]; ust[..., 3] = 255
    ustim = Image.fromarray(ust, "RGBA"); ustim.putalpha(maske)
    im.alpha_composite(ustim)
    # vurgulu ülkeler: biraz daha açık + ince turuncu kenar ışığı
    v = Image.new("RGBA", (DW, DH), (78, 100, 138, 255)); v.putalpha(vur.point(lambda a: a * 0.85))
    im.alpha_composite(v)
    kenar = vur.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.2)).point(lambda a: min(255, a * 3))
    kk = Image.new("RGBA", (DW, DH), TUR + (255,)); kk.putalpha(kenar.point(lambda a: a * 0.55))
    im.alpha_composite(sinir); im.alpha_composite(kk)
    # kıyı ışığı
    kiyi = maske.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.0))
    ki = Image.new("RGBA", (DW, DH), (150, 185, 235, 255)); ki.putalpha(kiyi.point(lambda a: min(255, a * 1.4) * 0.5))
    im.alpha_composite(ki)
    return im

def bulut_dokusu(seed=7):
    rng = np.random.default_rng(seed)
    b = Image.new("L", (2400, 4200), 0); d = ImageDraw.Draw(b)
    for _ in range(70):
        x, y = rng.uniform(0, 2400), rng.uniform(0, 4200); r = rng.uniform(60, 220)
        d.ellipse((x - r * 1.8, y - r * 0.6, x + r * 1.8, y + r * 0.6), fill=int(rng.uniform(40, 110)))
    return b.filter(ImageFilter.GaussianBlur(45))

def kamera_at(kam, t):
    """[[t, lon, lat, olcek], ...] arasında yumuşak geçiş."""
    if t <= kam[0][0]: return kam[0][1:]
    for a, b in zip(kam, kam[1:]):
        if t <= b[0]:
            u = (t - a[0]) / max(1e-6, b[0] - a[0]); u = u * u * (3 - 2 * u)
            return [a[i] + (b[i] - a[i]) * u for i in (1, 2, 3)]
    return kam[-1][1:]

def persp_katsayi(src, dst):
    """PIL PERSPECTIVE katsayıları (çıktı → girdi) ve ileri dönüşüm matrisi."""
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A += [[x, y, 1, 0, 0, 0, -X * x, -X * y], [0, 0, 0, x, y, 1, -Y * x, -Y * y]]; B += [X, Y]
    c = np.linalg.solve(np.array(A, float), np.array(B, float))
    M = np.array([[c[0], c[1], c[2]], [c[3], c[4], c[5]], [c[6], c[7], 1.0]])
    return tuple(c), np.linalg.inv(M)

def ileri(Minv, x, y):
    v = Minv @ np.array([x, y, 1.0]); return v[0] / v[2], v[1] / v[2]

def bezier(p0, p1, kavis, n=120):
    """İki nokta arası uçuş yayı (kuzeye kavisli), ekran düzlemi öncesi düz harita koordinatında."""
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    cx, cy = mx - dy / L * kavis * L, my + dx / L * kavis * L * (-1 if dx > 0 else 1)
    cy = min(cy, my - abs(kavis) * L)   # hep yukarı (kuzey) kavis
    ts = np.linspace(0, 1, n)
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1) for t in ts]

def ucak_ikon(boy):
    u = Image.new("RGBA", (boy * 4, boy * 4), (0, 0, 0, 0)); d = ImageDraw.Draw(u); s = boy * 4 / 100
    P = lambda pts: [(x * s, y * s) for x, y in pts]
    d.polygon(P([(50, 8), (55, 20), (55, 40), (92, 60), (92, 68), (55, 56), (54, 80), (66, 90), (66, 95), (50, 90), (34, 95), (34, 90), (46, 80), (45, 56), (8, 68), (8, 60), (45, 40), (45, 20)]), fill=(255, 255, 255, 255))
    return u.resize((boy, boy), Image.LANCZOS)

def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3

def kare(t, P, DOKU, BULUT, UCAK):
    lon, lat, olcek = kamera_at(P["kamera"], t)
    cx, cy = proj(lon, lat)
    # görüş: düz dokudan geniş bir dikdörtgen; perspektifle eğilir (üst uzak, alt yakın)
    gw = W / olcek; gh = H / olcek
    my = P.get("merkez_y", 560) / H
    x0, y0 = cx - gw / 2, cy - gh * my
    src = [(x0 + gw * 0.10, y0), (x0 + gw * 0.90, y0), (x0 + gw * 1.06, y0 + gh), (x0 - gw * 0.06, y0 + gh)]
    dst = [(0, 0), (W, 0), (W, H), (0, H)]
    coef, Minv = persp_katsayi(src, dst)
    fr = DOKU.transform((W, H), Image.PERSPECTIVE, coef, Image.BICUBIC, fillcolor=(7, 16, 34, 255))
    # bulutlar: harita kaymasından daha hızlı kayar (parallax), üstte daha soluk
    bx = int((cx * 1.6 + t * 22) % 1200); by = int((cy * 1.6) % 2100)
    bl = BULUT.crop((bx, by, bx + 1200, by + 2100)).resize((W, H))
    bk = Image.new("RGBA", (W, H), (210, 225, 245, 255)); bk.putalpha(bl.point(lambda v: v * 0.35))
    d = ImageDraw.Draw(fr)
    def ekran(kod):
        lo, la = P["noktalar"][kod][:2]; return ileri(Minv, *proj(lo, la))
    for yol in P["yollar"]:
        u = ease((t - yol["t0"]) / max(0.01, yol["t1"] - yol["t0"]))
        if u <= 0: continue
        a, b = [proj(*P["noktalar"][k][:2]) for k in yol["rota"]]
        pts = [ileri(Minv, x, y) for x, y in bezier(a, b, yol.get("kavis", 0.18))]
        n = max(2, int(len(pts) * u)); seg = pts[:n]
        if yol.get("stil") == "soluk":
            for i in range(0, n - 1, 4):
                d.line([seg[i], seg[min(i + 2, n - 1)]], fill=(235, 240, 250, 200), width=6)
        else:
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.line(seg, fill=TUR + (210,), width=26, joint="curve")
            fr.alpha_composite(gl.filter(ImageFilter.GaussianBlur(14)))
            d.line(seg, fill=TUR + (255,), width=9, joint="curve")
            d.line(seg, fill=(255, 226, 180, 255), width=3, joint="curve")
        if yol.get("ucak", True) and u < 1:
            (xa, ya), (xb, yb) = seg[-2], seg[-1]
            ang = -math.degrees(math.atan2(yb - ya, xb - xa)) - 90
            uk = UCAK.rotate(ang, Image.BICUBIC, expand=True)
            fr.alpha_composite(uk, (int(xb - uk.width / 2), int(yb - uk.height / 2)))
        if yol.get("etiket") and u >= 1:
            e = ease((t - yol["t1"]) / 0.4); m = pts[len(pts) // 2]
            satir1, satir2 = yol["etiket"]
            f1, f2 = BR(40), BR(58)
            w = max(d.textlength(satir1, font=f1), d.textlength(satir2, font=f2)) + 56
            ex = min(max(m[0], w / 2 + 30), W - w / 2 - 30); ey = m[1] + yol.get("etiket_dy", -150) + 12 * (1 - e)
            renk = TUR if yol.get("stil") != "soluk" else (235, 240, 250)
            kut = Image.new("RGBA", (W, H), (0, 0, 0, 0)); kd = ImageDraw.Draw(kut)
            kd.rounded_rectangle((ex - w / 2, ey, ex + w / 2, ey + 124), 26, fill=(8, 14, 28, int(225 * e)), outline=renk + (int(255 * e),), width=3)
            kd.text((ex, ey + 36), satir1, font=f1, fill=(225, 232, 245, int(255 * e)), anchor="mm")
            kd.text((ex, ey + 88), satir2, font=f2, fill=renk + (int(255 * e),), anchor="mm")
            fr.alpha_composite(kut)
    fr.alpha_composite(bk)
    # şehir noktaları + adlar (hep görünen uçlar ve zamanla açılan pinler)
    for kod, (lo, la, ad) in P["noktalar"].items():
        pin = next((p for p in P.get("pinler", []) if p["kod"] == kod), None)
        t0 = pin["t"] if pin else 0
        u = ease((t - t0) / 0.45)
        if u <= 0: continue
        x, y = ekran(kod)
        nab = (t - t0) % 1.6 / 1.6
        r2 = 14 + 34 * nab
        d.ellipse((x - r2, y - r2, x + r2, y + r2), outline=TUR + (int(150 * (1 - nab) * u),), width=3)
        r = 13 * u
        d.ellipse((x - r - 5, y - r - 5, x + r + 5, y + r + 5), fill=(255, 255, 255, int(255 * u)))
        d.ellipse((x - r, y - r, x + r, y + r), fill=TUR + (int(255 * u),))
        f = BR(50); yaz = ad
        tw = d.textlength(yaz, font=f)
        lx = min(max(x, tw / 2 + 60), W - tw / 2 - 60); ly = y - 52 - 10 * (1 - u)
        d.text((lx + 2, ly + 3), yaz, font=f, fill=(0, 0, 0, int(160 * u)), anchor="ms")
        d.text((lx, ly), yaz, font=f, fill=(255, 255, 255, int(255 * u)), anchor="ms")
        if pin and pin.get("etiket"):
            f2 = BR(34); e = pin["etiket"]; ew = d.textlength(e, font=f2) + 40
            ex = min(max(x, ew / 2 + 30), W - ew / 2 - 30); ey = y + 44
            d.rounded_rectangle((ex - ew / 2, ey, ex + ew / 2, ey + 54), 27, fill=TUR + (int(235 * u),))
            d.text((ex, ey + 28), e, font=f2, fill=(255, 255, 255, int(255 * u)), anchor="mm")
    if VIN_G[0] is not None: fr.alpha_composite(VIN_G[0])   # kararma yazılardan ÖNCE (çubuklar/fark parlak kalsın)
    # üst başlık (kanca) — 0. sn'de hazır, sahneye göre değişir
    for b in P.get("basliklar", []):
        if b["t0"] <= t < b.get("t1", 99):
            y = P.get('baslik_y', 330)
            for j, sat in enumerate(b["satirlar"]):
                f = BR(b.get("boy", 92)); renk = TUR if j == len(b["satirlar"]) - 1 and len(b["satirlar"]) > 1 else (255, 255, 255)
                while d.textlength(sat, font=f) > W - 140: f = BR(f.size - 4)
                d.text((W / 2 + 3, y + 4), sat, font=f, fill=(0, 0, 0, 150), anchor="mm")
                d.text((W / 2, y), sat, font=f, fill=renk + (255,), anchor="mm"); y += int(f.size * 1.08)
    # alt kıyas: iki çubuk + fark
    K = P.get("kiyas")
    if K and t >= K["t0"]:
        y0 = K.get('y', 1260); maxw = W - 200
        for j, (ad, fiyat, deger, renk) in enumerate(K["satirlar"]):
            u = ease((t - K["t0"] - 0.35 * j) / 0.8)
            if u <= 0: continue
            yy = y0 + j * K.get('ara', 150)
            d.text((100, yy), ad, font=BR(40), fill=(225, 232, 245, int(255 * u)), anchor="ls")
            bw = maxw * deger / K["max"] * u
            d.rounded_rectangle((100, yy + 18, 100 + max(bw, 30), yy + 78), 30, fill=tuple(renk) + (int(255 * u),))
            d.text((100 + max(bw, 30) - 22, yy + 48), fiyat, font=BR(44), fill=(10, 16, 30, int(255 * u)) if renk[0] > 200 else (255, 255, 255, int(255 * u)), anchor="rm")
        if K.get("fark") and K.get("fark_goster", True) and t >= K["t0"] + 1.3:
            u = ease((t - K["t0"] - 1.3) / 0.5); f = BR(int(96 * (0.8 + 0.2 * u)))
            d.text((W / 2, y0 + 360), K["fark"], font=f, fill=TUR + (int(255 * u),), anchor="mm")
            if K.get("fark_alt"): d.text((W / 2, y0 + 440), K["fark_alt"], font=BR(40), fill=(225, 232, 245, int(230 * u)), anchor="mm")
    return fr

VIN_G = [None]
def vinyet():
    y = np.linspace(-1, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    a = np.clip((x ** 2 * 0.35 + y ** 2 * 0.25) * 255 * 0.9, 0, 200)
    a = a + np.clip((y - 0.05) * 160, 0, 120)          # alt kısım kart için koyulaşır
    v = np.zeros((H, W, 4), np.uint8); v[..., 0] = 3; v[..., 1] = 8; v[..., 2] = 18; v[..., 3] = np.clip(a, 0, 230)
    return Image.fromarray(v, "RGBA")

def main(plan, cikti):
    P = json.load(open(plan, encoding="utf-8"))
    DOKU = doku(set(P.get("ulkeler", []))); BULUT = bulut_dokusu(); UCAK = ucak_ikon(64); VIN_G[0] = vinyet()
    n = int(P["sure"] * FPS)
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", str(cikti)], stdin=subprocess.PIPE)
    for i in range(n):
        fr = kare(i / FPS, P, DOKU, BULUT, UCAK)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    print("harita:", cikti, n, "kare")

if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "--kare":
        P = json.load(open(sys.argv[1], encoding="utf-8")); DOKU = doku(set(P.get("ulkeler", []))); VIN_G[0] = vinyet()
        for t in [float(x) for x in sys.argv[4].split(",")]:
            fr = kare(t, P, DOKU, bulut_dokusu(), ucak_ikon(64)); fr.convert("RGB").save(f"{sys.argv[2]}_{t:05.2f}.jpg", quality=88)
    else:
        main(sys.argv[1], sys.argv[2])
