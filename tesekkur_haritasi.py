"""TEŞEKKÜR HARİTASI — takipçi kilometre taşı Reels'i (Yusuf 08.12 14:01: "harita başta olmalı; kancadan sonra harita,
ondan sonra ne yaptığımız, sonra takip").
Akış: 1) kanca haritanın üstünde: "5 gün önce 15 kişiydik." + sayaç 15 → 200, pinler yanar
      2) harita: şehir şehir takipçi sayıları (Instagram takipçi demografisi, il bazında toplanır) + yerel not
      3) ne yapıyoruz: bu hafta paylaştığımız 3 gerçek fırsat (paylaşım tarihiyle) cam satırlarda
      4) takip çağrısı: büyük cümle + Gezio takip bildirimi + yorum çağrısı
Güvenli alan: reklam için üst %14 (y ≥ 270) ve alt %35 (y ≤ 1248) boş; sağ buton sütunu (x > 900, y > 1080) boş.
Harita: Natural Earth 50m (kamu malı). Kullanım: python tesekkur_haritasi.py <plan.json> [--kare 1,5,12]
Çıktı: docs/<kimlik>/ozel_reel.mp4 + ozel_reel.json + kapak.jpg"""
import json, math, sys, subprocess, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import gezio_kimlik as G

KOK = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
TUR = G.TURUNCU
UST, ALT = 270, 1248            # reklam güvenli alanı
# harita: Türkiye + komşu kıyılar, ekranda x 70..1010
LON0, LON1, LAT0, LAT1 = 25.4, 45.2, 35.4, 42.6
COSL = math.cos(math.radians(39.0))
S = 940 / ((LON1 - LON0) * COSL)
MW, MH = W, int((LAT1 - LAT0) * S) + 40
def proj(lon, lat): return (70 + (lon - LON0) * COSL * S, 20 + (LAT1 - lat) * S)

def halkalar(geom):
    t, c = geom["type"], geom["coordinates"]
    return [c] if t == "Polygon" else c if t == "MultiPolygon" else []

def maske(feats, iso=None, olcek=2):
    m = Image.new("L", (MW * olcek, MH * olcek), 0); d = ImageDraw.Draw(m)
    for ft in feats:
        if iso and ft["properties"].get("ADM0_A3") not in iso and ft["properties"].get("ISO_A3") not in iso: continue
        for poly in halkalar(ft["geometry"]):
            for k, ring in enumerate(poly):
                pts = [(x * olcek, y * olcek) for x, y in (proj(a, b) for a, b in ring)]
                if len(pts) > 2: d.polygon(pts, fill=0 if k else 255)
    return m.resize((MW, MH), Image.LANCZOS)

def harita_katmani():
    yol = KOK / "sablon/harita"
    kara = json.load(open(yol / "ne_50m_land.geojson")); ulke = json.load(open(yol / "ne_50m_admin_0_countries.geojson"))
    km = maske(kara["features"]); tm = maske(ulke["features"], {"TUR"})
    out = Image.new("RGBA", (MW, MH), (0, 0, 0, 0))
    yy = np.linspace(0, 1, MH)[:, None]; xx = np.linspace(0, 1, MW)[None, :]
    kenar_ = np.clip(np.minimum(np.minimum(yy, 1 - yy) / 0.22, np.minimum(xx, 1 - xx) / 0.08), 0, 1) ** 1.5   # komşular kenarda kaybolur
    komsu = Image.new("RGBA", (MW, MH), (40, 56, 86, 150))
    komsu.putalpha(Image.fromarray((np.asarray(km, np.float32) * 0.5 * kenar_).astype(np.uint8))); out.alpha_composite(komsu)
    # 2,5D: kalınlık + gölge
    gol = Image.new("RGBA", (MW, MH), (0, 0, 0, 255)); gol.putalpha(tm.transform((MW, MH), Image.AFFINE, (1, 0, -6, 0, 1, -26)).filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 0.55))
    out.alpha_composite(gol)
    kal = Image.new("RGBA", (MW, MH), (24, 40, 74, 255)); kal.putalpha(tm.transform((MW, MH), Image.AFFINE, (1, 0, 0, 0, 1, -12)))
    out.alpha_composite(kal)
    # yüzey: hafif dikey degrade lacivert
    y = np.linspace(0, 1, MH)[:, None]
    yuz = np.zeros((MH, MW, 4), np.uint8)
    yuz[..., 0] = (52 + 18 * (1 - y)).astype(np.uint8); yuz[..., 1] = (82 + 22 * (1 - y)).astype(np.uint8); yuz[..., 2] = (138 + 26 * (1 - y)).astype(np.uint8)
    yuz[..., 3] = np.asarray(tm)
    out.alpha_composite(Image.fromarray(yuz, "RGBA"))
    kenar = tm.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    b = Image.new("RGBA", (MW, MH), (170, 205, 255, 255)); b.putalpha(kenar.point(lambda v: min(255, v * 2) * 0.8)); out.alpha_composite(b)
    return out

def zemin():
    y = np.linspace(0, 1, H)[:, None, None]; x = np.linspace(-1, 1, W)[None, :, None]
    c = np.concatenate([10 + 6 * y, 20 + 14 * y, 40 + 26 * y], 2) * np.ones((1, W, 1))
    c = c * (1 - 0.25 * x ** 2)
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGBA")

def tl(s): return f"{int(s):,}".replace(",", ".")
def alfa(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: v * max(0, a))); return im

def main(plan_yolu, kare_list=None):
    P = json.load(open(plan_yolu, encoding="utf-8")); K = P["kimlik"]
    klasor = KOK / "docs" / K; klasor.mkdir(parents=True, exist_ok=True)
    T = P["zaman"]; SURE = T["bitis"]
    ZEM = zemin(); HAR = harita_katmani()
    MAP_Y = P.get("harita_y", 560)                      # harita katmanının ekrandaki üst kenarı
    SEH = P["sehirler"]                                  # çoktan aza
    maxn = max(s["n"] for s in SEH)
    LOGO = G.pil_katman(lambda im, d: G.logo_ortala(im, "bilet", 286, 190))
    TK = G.bildirim_pil("takip", y=P.get("takip_y", 1110))   # (img, x, y)
    # --- sabit yazı katmanları
    def K1(im, d):   # kanca 1. satır
        f = G.BR(70); G.golgeli(im, (W / 2, 412), P["kanca"][0], f, anchor="mm", g=200, bl=10)
    KANCA1 = G.pil_katman(K1)
    def BAS(im, d):
        G.kanca_iki(im, d, P["harita_baslik"], 470, boy=64)
    BASLIK = G.pil_katman(BAS)
    def NOT_(im, d):
        s = P["yerel_not"]; f = G.IB(36); w = d.textlength(s, font=f) + 72
        box = (W / 2 - w / 2, 1150, W / 2 + w / 2, 1222)
        d.rounded_rectangle(box, 36, fill=(10, 18, 34, 215), outline=TUR + (255,), width=3)
        d.text((W / 2, 1187), s, font=f, fill=(255, 255, 255, 250), anchor="mm")
    NOTK = G.pil_katman(NOT_)
    def NE(im, d):
        G.kanca_iki(im, d, P["ne_baslik"], 470, boy=66)
    NEB = G.pil_katman(NE)
    def UY(im, d):
        G.golgeli(im, (W / 2, 1218), P["fiyat_notu"], G.IM(26), (255, 255, 255, 205), anchor="mm", g=170, bl=5)
    UYARI = G.pil_katman(UY)
    def SONY(im, d):
        G.kanca_iki(im, d, P["son"], 690, boy=92)
        s = P["son_alt"]; G.golgeli(im, (W / 2, 820), s, G.IS(38), (255, 255, 255, 235), anchor="mm", g=170, bl=6)
    SON = G.pil_katman(SONY)
    def YOR(im, d):
        s = P["yorum"]; f = G.IS(32); w = d.textlength(s, font=f) + 64
        d.rounded_rectangle((W / 2 - w / 2, 1176, W / 2 + w / 2, 1232), 28, fill=(255, 255, 255, 30), outline=(255, 255, 255, 120), width=2)
        d.text((W / 2, 1204), s, font=f, fill=(255, 255, 255, 240), anchor="mm")
    YORUM = G.pil_katman(YOR)
    # --- fırsat satırları (önceden çiz)
    RX0, RX1, RY0, RH, RG = 90, 900, 640, 150, 22
    def satir(o):
        im = Image.new("RGBA", (RX1 - RX0, RH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        bay = G.bayrak(o["bayrak"], 74); d.ellipse((24, RH / 2 - 40, 104, RH / 2 + 40), fill=(255, 255, 255, 230)); im.alpha_composite(bay, (27, int(RH / 2 - 37)))
        d.text((128, RH / 2 - 30), o["sehir"], font=G.BC7(58), fill=(255, 255, 255, 255), anchor="lm")
        d.text((130, RH / 2 + 26), o["alt"], font=G.IS(27), fill=(255, 255, 255, 205), anchor="lm")
        fs = G.BC7(78); tw = d.textlength(" TL", font=G.BC7(40))
        d.text((RX1 - RX0 - 28, RH / 2 - 8), " TL", font=G.BC7(40), fill=G.ALTIN + (255,), anchor="rm")
        d.text((RX1 - RX0 - 28 - tw, RH / 2 - 12), o["fiyat"], font=fs, fill=G.ALTIN + (255,), anchor="rm")
        d.text((RX1 - RX0 - 28, RH / 2 + 40), o["tarih"], font=G.IM(24), fill=(255, 255, 255, 170), anchor="rm")
        return im
    SAT = [satir(o) for o in P["firsatlar"]]

    def ekran(s):
        x, y = proj(s["lon"], s["lat"]); return x, y + MAP_Y
    def pin(d, x, y, r, a, nab_t):
        nab = nab_t % 1.4 / 1.4; r2 = r + 26 * nab
        d.ellipse((x - r2, y - r2, x + r2, y + r2), outline=TUR + (int(150 * (1 - nab) * a),), width=3)
        d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill=(255, 255, 255, int(255 * a)))
        d.ellipse((x - r, y - r, x + r, y + r), fill=TUR + (int(255 * a),))
    def etiket(im, d, s, x, y, a, sayi):
        ad = s["ad"]; fa = G.IB(30); fn = G.BC7(38)
        wa = d.textlength(ad, font=fa); wn = d.textlength(sayi, font=fn) if sayi else 0
        w = wa + (wn + 14 if sayi else 0) + 30; h = 48
        lx, ly = x + s.get("dx", 0), y + s.get("dy", -46)
        bx0 = min(max(lx - w / 2, 70), W - 70 - w)
        if s.get("dx") or s.get("dy", -46) != -46:
            d.line((x, y, bx0 + w / 2, ly), fill=(255, 255, 255, int(170 * a)), width=2)
        d.rounded_rectangle((bx0, ly - h / 2, bx0 + w, ly + h / 2), 14, fill=(255, 255, 255, int(240 * a)))
        d.text((bx0 + 15, ly + 1), ad, font=fa, fill=(16, 24, 44, int(255 * a)), anchor="lm")
        if sayi: d.text((bx0 + 15 + wa + 10, ly + 2), sayi, font=fn, fill=TUR + (int(255 * a),), anchor="lm")

    n = int(SURE * FPS); kareler = range(n) if kare_list is None else [int(x * FPS) for x in kare_list]
    p = None
    if kare_list is None:
        p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", str(klasor / "_sessiz.mp4")], stdin=subprocess.PIPE)
    kapak = None
    for i in kareler:
        t = i / FPS
        fr = ZEM.copy()
        # harita: hafif yaklaşma; 3. ve 4. bölümde soluklaşır
        sc = 1.0 + 0.035 * min(1, t / T["ne"])
        mk = HAR.resize((int(MW * sc), int(MH * sc)), Image.BILINEAR) if sc > 1.001 else HAR
        ox, oy = int((W - mk.width) / 2), int(MAP_Y - (mk.height - MH) / 2)
        sol = 1 - 0.72 * G.ease((t - T["ne"]) / 0.6)
        fr.alpha_composite(alfa(mk, sol), (ox, oy))
        def ek(s):   # ölçekli ekran konumu
            x, y = ekran(s); return W / 2 + (x - W / 2) * sc, MAP_Y + MH / 2 + (y - MAP_Y - MH / 2) * sc
        d = ImageDraw.Draw(fr)
        # --- pinler (kanca sırasında sayaçla birlikte yanar; harita bölümünde sayılarla etiketlenir)
        for k, s in enumerate(SEH):
            x, y = ek(s)
            t_yan = T["sayac0"] + (T["sayac1"] - T["sayac0"]) * (k / len(SEH))
            a = G.ease((t - t_yan) / 0.3) * (sol if t > T["ne"] else 1)
            if a <= 0.01: continue
            r = 9 + 15 * math.sqrt(s["n"] / maxn)
            pin(d, x, y, r, a, t * 0.8 + k * 0.37)
        if T["harita"] - 0.2 < t < T["ne"] + 0.3:
            for k, s in enumerate(SEH):
                te = T["harita"] + 0.25 + k * T["etiket_ara"]
                a = G.ease((t - te) / 0.3) * (1 - G.ease((t - T["ne"]) / 0.3))
                if a <= 0.01: continue
                x, y = ek(s); etiket(fr, d, s, x, y, a, str(s["n"]))
        # --- kanca
        if t < T["harita"] + 0.3:
            a = 1 - G.ease((t - T["harita"]) / 0.3) if t > T["harita"] else 1
            fr.alpha_composite(alfa(KANCA1, a))
            v = G.ease((t - T["sayac0"]) / (T["sayac1"] - T["sayac0"]))
            sayi = round(P["sayac"][0] + (P["sayac"][1] - P["sayac"][0]) * v)
            ust = G.pil_katman(lambda im, dd: (G.golgeli(im, (W / 2 - 10, 535), str(sayi), G.BC7(190), G.ALTIN, anchor="rm", g=200, bl=12),
                                               G.golgeli(im, (W / 2 + 6, 560), P["sayac_yazi"], G.BR(72), G.ALTIN, anchor="lm", g=200, bl=10)))
            fr.alpha_composite(alfa(ust, a))
            if t > T["sayac1"] - 0.1:   # alt satır
                b = G.ease((t - T["sayac1"] + 0.1) / 0.35) * a
                alt = G.pil_katman(lambda im, dd: G.golgeli(im, (W / 2, 1180), P["kanca_alt"], G.BR(56), anchor="mm", g=200, bl=8))
                fr.alpha_composite(alfa(alt, b), (0, int((1 - b) * 20)))
        # --- harita bölümü başlık + yerel not
        if T["harita"] < t < T["ne"] + 0.3:
            a = min(G.ease((t - T["harita"]) / 0.4), 1 - G.ease((t - T["ne"]) / 0.3))
            fr.alpha_composite(alfa(BASLIK, a))
            if t > T["yerel"]:
                b = min(G.ease((t - T["yerel"]) / 0.35), a)
                fr.alpha_composite(alfa(NOTK, b), (0, int((1 - b) * 24)))
        # --- ne yapıyoruz
        if T["ne"] < t < T["son"] + 0.3:
            a = min(G.ease((t - T["ne"]) / 0.4), 1 - G.ease((t - T["son"]) / 0.3))
            fr.alpha_composite(alfa(NEB, a))
            kut = []
            for k, im_ in enumerate(SAT):
                ts = T["ne"] + 0.55 + k * T["satir_ara"]
                b = min(G.ease((t - ts) / 0.4), a)
                if b <= 0.01: continue
                y0 = RY0 + k * (RH + RG) + (1 - b) * 40
                kut.append(((RX0, y0, RX1, y0 + RH), b, im_))
            if kut:
                base = fr.convert("RGB"); sm = base.resize((W // 4, H // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BICUBIC)
                sm = Image.blend(sm, Image.new("RGB", (W, H), (10, 22, 40)), 0.5)
                m = Image.new("L", (W, H), 0); md = ImageDraw.Draw(m); e = Image.new("L", (W, H), 0); ed = ImageDraw.Draw(e)
                for (bx, b, _) in kut: md.rounded_rectangle(bx, 30, fill=int(255 * b)); ed.rounded_rectangle(bx, 30, outline=int(130 * b), width=2)
                fr = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), Image.composite(sm, base, m), e).convert("RGBA")
                for (bx, b, im_) in kut: fr.alpha_composite(alfa(im_, b), (RX0, int(bx[1])))
            if t > T["ne"] + 0.55 + 2 * T["satir_ara"] + 0.3:
                fr.alpha_composite(alfa(UYARI, a))
        # --- son: takip
        if t > T["son"]:
            a = G.ease((t - T["son"]) / 0.45)
            fr.alpha_composite(Image.new("RGBA", (W, H), (4, 10, 22, int(120 * a))))
            fr.alpha_composite(alfa(SON, a), (0, int((1 - a) * 30)))
            b = G.ease((t - T["takip"]) / 0.35)
            if b > 0:
                img, x, y = TK; fr.alpha_composite(alfa(img, b), (x, int(y + (1 - b) * 50)))
            c = G.ease((t - T["yorum"]) / 0.35)
            if c > 0: fr.alpha_composite(alfa(YORUM, c))
        fr.alpha_composite(LOGO)
        rgb = fr.convert("RGB")
        if i == int(T.get("kapak", 2.4) * FPS): kapak = rgb
        if p: p.stdin.write(rgb.tobytes())
        else: rgb.save(klasor / f"_tk_{t:05.2f}.jpg", quality=88)
    if p:
        p.stdin.close(); p.wait()
        if kapak: kapak.save(klasor / "kapak.jpg", quality=92)
        ses(P, klasor, SURE)

def ses(P, klasor, SURE):
    T = P["zaman"]; S_ = KOK / "sablon"
    m = {"muzik": P["muzik"]} if P.get("muzik") else (G.muzik_sec("dj", P["kimlik"], senkron=False) or {"muzik": "muzik_katalog/dj/dj-mx623.mp3"})
    if P.get("efekt") == "sade":   # Yusuf 08.12 14:10: sayaç/pin sesleri kötü → yalnız Gezio zili (başta + takip bildiriminde)
        olay = [("ses/gezio_ding.wav", 0.0, 0.8), ("ses/gezio_ding.wav", T["takip"], 0.45)]
    else: olay = [("ses/gezio_ding.wav", 0.0, 0.9), ("ses/px_kasa.wav", T["sayac1"] - 0.05, 0.6), ("ses/px_vuus.wav", T["harita"], 0.5)] + \
           [("ses/px_ding.wav", T["harita"] + 0.25 + k * T["etiket_ara"], 0.28) for k in range(len(P["sehirler"]))] + \
           [("ses/px_vuus.wav", T["ne"], 0.5)] + [("ses/px_tik3.wav", T["ne"] + 0.55 + k * T["satir_ara"], 0.5) for k in range(len(P["firsatlar"]))] + \
           [("ses/px_vuus.wav", T["son"], 0.5), ("ses/gezio_ding.wav", T["takip"], 0.7)]
    girdi = ["-i", str(klasor / "_sessiz.mp4"), "-i", str(S_ / m["muzik"])]
    fl = [f"[1:a]atrim=0:{SURE},afade=t=in:st=0:d=0.4,afade=t=out:st={SURE - 1.4}:d=1.4,volume={P.get('muzik_ses', 0.7)}[m]"]
    for j, (f, t0, v) in enumerate(olay):
        girdi += ["-i", str(S_ / f)]; fl.append(f"[{j + 2}:a]adelay={int(t0 * 1000)}|{int(t0 * 1000)},volume={v}[e{j}]")
    fl.append("[m]" + "".join(f"[e{j}]" for j in range(len(olay))) + f"amix=inputs={len(olay) + 1}:normalize=0,atrim=0:{SURE}[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", ";".join(fl), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(klasor / "ozel_reel.mp4")], check=True)
    (klasor / "_sessiz.mp4").unlink(missing_ok=True)
    json.dump({"tur": "tesekkur_haritasi", "sure": SURE, "muzik": pathlib.Path(m["muzik"]).name, "plan": P},
              open(klasor / "ozel_reel.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("teşekkür haritası:", klasor / "ozel_reel.mp4")

if __name__ == "__main__":
    kl = None
    if "--kare" in sys.argv: kl = [float(x) for x in sys.argv[sys.argv.index("--kare") + 1].split(",")]
    main(sys.argv[1], kl)
