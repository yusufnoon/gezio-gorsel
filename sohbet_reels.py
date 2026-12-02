"""Gezio sohbet skeci (deneme, 02.12): kurgu bir grup sohbeti ekranda akar, sonra uçak camı.
Yüz ve ses yok. Kişiler ve mesajlar KURGUDUR; gerçek bir grup gibi sunulmaz.
Kullanım: python sohbet_reels.py <cikti.mp4> [--kare 0.0,5.0]"""
import sys, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter

KOK = pathlib.Path(__file__).resolve().parent
W, H, FPS = 1080, 1920, 30
FONT = KOK / "sablon/font"
def F(ad, b): return ImageFont.truetype(str(FONT / ad), b)
LORA = lambda b: ImageFont.truetype(str(FONT / "Lora-Italic-Variable.ttf"), b)
def lora(b):
    f = LORA(b)
    try: f.set_variation_by_name("SemiBold Italic")
    except Exception: pass
    return f
MET, YAR, KAL = F("InterDisplay-Medium.otf", 44), F("InterDisplay-SemiBold.otf", 32), F("InterDisplay-Bold.otf", 40)

LACI = (6, 14, 30); KART = (30, 41, 59); TURUNCU = (254, 140, 1); BEYAZ = (255, 255, 255); SOLUK = (170, 180, 196); ALTIN = (240, 196, 110)
RENK = {"Selin": (255, 160, 196), "Burak": (120, 196, 255), "Mert": (140, 226, 150)}

KANCA = "Grupta herkes “gidelim” dedi."
GRUP = "Bu sene kesin gidiyoruz"
UYE = "Sen, Selin, Burak, Mert"
# (zaman, kim, metin)  kim: "sen" | ad | "sistem" | "yaziyor:<ad>"
AKIS = [
    (0.0, "sen", "Bu sene kesin gidiyoruz. Kim var?"),
    (0.8, "Burak", "Ben varım!!"),
    (1.5, "Selin", "Ben her tarihe uyarım"),
    (2.2, "Mert", "Yeter ki gidelim, para dert değil"),
    (3.2, "sen", "Tamam! 15 Mayıs Cuma, bileti buldum."),
    (4.0, "sen", "Alıyorum, herkes onaylasın"),
    (4.6, "yaziyor:Selin", ""),
    (5.9, "Selin", "Ayy o hafta kuzenimin düğünü var"),
    (6.8, "Burak", "Ben o hafta izin alamam ki"),
    (7.7, "Mert", "Maaş bi yatsın, sonra konuşalım"),
    (8.7, "sistem", "Mert gruptan ayrıldı"),
    (9.6, "sen", "..."),
]
GECIS, UCAK_T, SON_T, TOPLAM = 10.6, 10.6, 13.4, 17.0

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def sar(d, s, fn, gen):
    out, sat = [], ""
    for k in s.split():
        dene = (sat + " " + k).strip()
        if d.textlength(dene, font=fn) <= gen or not sat: sat = dene
        else: out.append(sat); sat = k
    if sat: out.append(sat)
    return out

def balon(kim, metin):
    """Mesaj balonu RGBA görüntüsü (kenar boşluksuz)."""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    if kim == "sistem":
        g = int(d0.textlength(metin, font=YAR)) + 56
        im = Image.new("RGBA", (g, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, g - 1, 63), 32, fill=(255, 255, 255, 30))
        d.text((g / 2, 32), metin, font=YAR, fill=SOLUK, anchor="mm"); return im
    if kim.startswith("yaziyor:"):
        im = Image.new("RGBA", (190, 96), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 189, 95), 34, fill=KART + (255,)); return im
    ben = kim == "sen"
    satirlar = sar(d0, metin, MET, 700)
    gen = max(int(d0.textlength(s, font=MET)) for s in satirlar)
    ust = 0 if ben else 46
    if not ben: gen = max(gen, int(d0.textlength(kim, font=YAR)))
    w, h = gen + 64, ust + 30 + len(satirlar) * 58 + 22
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=(TURUNCU if ben else KART) + (255,))
    if not ben: d.text((32, 22), kim, font=YAR, fill=RENK.get(kim, ALTIN))
    for j, s in enumerate(satirlar):
        d.text((32, ust + 24 + j * 58), s, font=MET, fill=(20, 16, 10) if ben else BEYAZ)
    return im

def ust_bar():
    im = Image.new("RGBA", (W, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 230), fill=(12, 22, 42, 255)); d.line((0, 229, W, 229), fill=(255, 255, 255, 30), width=2)
    d.ellipse((60, 70, 160, 170), fill=TURUNCU + (255,)); d.text((110, 120), "B", font=F("InterDisplay-Bold.otf", 52), fill=(20, 16, 10), anchor="mm")
    d.text((190, 78), GRUP, font=KAL, fill=BEYAZ); return im

# --- sohbet yerleşimi ---
ALAN_UST, ALAN_ALT, ARA = 470, 1540, 22
OGELER = []
y = 0
for t, kim, m in AKIS:
    b = balon(kim, m)
    x = W - 60 - b.width if kim == "sen" else (W - b.width) // 2 if kim == "sistem" else 60
    OGELER.append({"t": t, "kim": kim, "img": b, "x": x, "y": y}); y += b.height + ARA
# "yazıyor" balonu Selin'in mesajı gelince yerini ona bırakır
for i, o in enumerate(OGELER):
    if o["kim"].startswith("yaziyor:"):
        ad = o["kim"].split(":")[1]; j = next(k for k in range(i + 1, len(OGELER)) if OGELER[k]["kim"] == ad)
        o["bitis"] = OGELER[j]["t"]
        fark = o["img"].height + ARA
        for k in range(i + 1, len(OGELER)): OGELER[k]["y"] -= fark

ZEMIN = Image.new("RGBA", (W, H), LACI + (255,))
UST = ust_bar()
BANT = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_d = ImageDraw.Draw(BANT); _d.rectangle((0, 0, W, ALAN_UST - 40), fill=LACI + (255,))
for _i in range(40): _d.line((0, ALAN_UST - 40 + _i, W, ALAN_UST - 40 + _i), fill=LACI + (int(255 * (1 - _i / 40)),))
def alt_yazi(d, t):
    if t < 0.2: return
    pass

def sohbet_kare(t):
    im = ZEMIN.copy(); d = ImageDraw.Draw(im)
    # görünür ögeler
    gor = [o for o in OGELER if o["t"] <= t and not ("bitis" in o and t >= o["bitis"])]
    if gor:
        son = max(o["y"] + o["img"].height for o in gor)
        # kaydırma: son öge alanın altına sığsın (yumuşak)
        hedef = max(0, son - (ALAN_ALT - ALAN_UST))
        onceki = [o for o in gor if o is not gor[-1]]
        eski = max(0, (max(o["y"] + o["img"].height for o in onceki) if onceki else 0) - (ALAN_ALT - ALAN_UST))
        kay = eski + (hedef - eski) * ease((t - gor[-1]["t"]) / 0.25)
    else: kay = 0
    for o in gor:
        p = ease((t - o["t"]) / 0.22) if o["t"] > 0 else 1
        yy = ALAN_UST + o["y"] - kay + (1 - p) * 24
        if yy + o["img"].height < 240: continue
        b = o["img"]
        if p < 1: b = b.copy(); b.putalpha(b.getchannel("A").point(lambda v: int(v * p)))
        im.alpha_composite(b, (int(o["x"]), int(yy)))
        if o["kim"].startswith("yaziyor:"):          # üç nokta
            for k in range(3):
                faz = (t * 3 + k * 0.33) % 1; r = 9 + 4 * (1 - abs(faz - 0.5) * 2)
                cx, cy = o["x"] + 55 + k * 40, yy + 48
                d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(200, 208, 220, 255))
    im.alpha_composite(BANT, (0, 0))
    im.alpha_composite(UST, (0, 0))
    durum = next((f"{o['kim'].split(':')[1]} yazıyor…" for o in gor if o["kim"].startswith("yaziyor:")), UYE)
    d.text((190, 136), durum, font=YAR, fill=(140, 226, 150) if "yazıyor" in durum else SOLUK)
    # kanca: 0. sn'de hazır
    d.text((W / 2, 340), KANCA, font=lora(66), fill=BEYAZ, anchor="mm")
    return im.convert("RGB")

def ucak_kareleri():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(KOK / "sablon/video/ucak_bulut.mp4"),
                          "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield Image.frombytes("RGB", (W, H), b)

def yazi(im, xy, s, fn, renk, a):
    if a <= 0: return
    k = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(k)
    d.text((xy[0] + 3, xy[1] + 4), s, font=fn, fill=(0, 0, 0, int(140 * a)), anchor="mm")
    k = k.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(k)
    d.text(xy, s, font=fn, fill=renk + (int(255 * a),), anchor="mm"); im.alpha_composite(k)

def ucak_kare(t, arka):
    im = arka.convert("RGBA"); lt = t - UCAK_T
    kar = 70 if t < SON_T else 70 + int(80 * ease((t - SON_T) / 0.5))
    im.alpha_composite(Image.new("RGBA", (W, H), LACI + (kar,)))
    if t < SON_T + 0.3:
        a = 1 - ease((t - SON_T) / 0.3) if t >= SON_T else 1
        yazi(im, (W / 2, 640), "15 Mayıs.", lora(120), BEYAZ, ease((lt - 0.3) / 0.45) * a)
        yazi(im, (W / 2, 800), "Uçaktaki tek kişi: sen.", F("InterDisplay-SemiBold.otf", 58), ALTIN, ease((lt - 1.1) / 0.45) * a)
    else:
        st = t - SON_T
        yazi(im, (W / 2, 620), "Gruptaki “her tarihe", lora(84), BEYAZ, ease((st - 0.3) / 0.4))
        yazi(im, (W / 2, 720), "uyarım”cıyı etiketle.", lora(84), BEYAZ, ease((st - 0.3) / 0.4))
        yazi(im, (W / 2, 860), "Bileti biz buluruz. Arkadaşı sen ikna et.", F("InterDisplay-Medium.otf", 42), ALTIN, ease((st - 0.9) / 0.4))
        a = ease((st - 1.3) / 0.4)
        if a > 0:
            lg = Image.open(KOK / "sablon/logo/gezio_bilet_yatay_koyu_zemin.png").convert("RGBA"); lg.thumbnail((360, 180))
            lg.putalpha(lg.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(lg, ((W - lg.width) // 2, 980))
    return im.convert("RGB")

def kareler():
    uk = ucak_kareleri(); son_sohbet = None
    for fi in range(int(TOPLAM * FPS)):
        t = fi / FPS
        if t < GECIS: son_sohbet = sohbet_kare(t); yield t, son_sohbet; continue
        u = ucak_kare(t, next(uk))
        a = ease((t - GECIS) / 0.35)
        yield t, (Image.blend(son_sohbet, u, a) if a < 1 else u)

def ses(cikti_v, cikti):
    olay = [(o["t"], "px_tik%d.wav" % (i % 8)) for i, o in enumerate(OGELER) if not o["kim"].startswith("yaziyor") and o["kim"] != "sistem" and o["t"] > 0]
    olay += [(o["t"], "px_vuus.wav") for o in OGELER if o["kim"] == "sistem"] + [(GECIS, "px_vuus.wav"), (SON_T + 1.3, "px_ding.wav")]
    girdi = ["-i", str(cikti_v), "-i", str(KOK / "sablon/muzik/07-happy-upbeat.mp3")]
    for _, s in olay: girdi += ["-i", str(KOK / "sablon/ses" / s)]
    f = [f"[1:a]atrim=0:{TOPLAM},asetpts=PTS-STARTPTS,volume=0.35,afade=t=out:st={TOPLAM - 1.5}:d=1.5[m]"]
    for i, (t, _) in enumerate(olay): f.append(f"[{i + 2}:a]adelay={int(t * 1000)}|{int(t * 1000)},volume=0.8[e{i}]")
    f.append("[m]" + "".join(f"[e{i}]" for i in range(len(olay))) + f"amix=inputs={len(olay) + 1}:normalize=0,atrim=0:{TOPLAM}[a]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", ";".join(f), "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(cikti)], check=True)

def main(cikti, anlar=None):
    cikti = pathlib.Path(cikti)
    if anlar:
        for t, k in kareler():
            for a in anlar:
                if abs(t - a) < 0.5 / FPS: k.save(cikti.with_name(f"_s_{a:05.2f}.png"))
        return
    v = cikti.with_suffix(".v.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", str(v)], stdin=subprocess.PIPE)
    for _, k in kareler(): ff.stdin.write(k.tobytes())
    ff.stdin.close(); ff.wait()
    ses(v, cikti); v.unlink()
    print("hazır:", cikti)

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], [float(x) for x in a[a.index("--kare") + 1].split(",")] if "--kare" in a else None)
