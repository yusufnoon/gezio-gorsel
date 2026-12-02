"""Reels kapağı (Yusuf 30.11: bütün Reels'lerde aynı, minimal, hoş kapak). 1080x1920; yazılar profil ızgarasında da
görünsün diye ortadaki 3:4 alanda (y ≈ 240–1680). Arka plan: Reels'in kendi görüntüsünden bir kare (videoysa ortalarından).
Düzen: hafif karartma → küçük altın etiket (aralıklı büyük harf) → büyük Lora italik başlık → ince altın çizgi →
alt satır (Inter) → altta küçük Gezio logosu. Çıktı: docs/<kimlik>/kapak.jpg (paylas.py cover_url olarak verir).
Kullanım (deneme): python kapak.py <arka.jpg|video.mp4> <çıktı.jpg> "<etiket>" "<başlık>" "<alt>" [bilet|tatil]"""
import sys, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from reels import KOK, W, H
from gezi_yazili import blok, etiket, baslik_f, metin_f, ALTIN

LACI = (2, 10, 26)

def kare_al(kaynak, oran=0.4):
    """Videodan ya da fotoğraftan 1080x1920 kırpılmış tek kare."""
    k = pathlib.Path(kaynak)
    if k.suffix.lower() in (".mp4", ".mov", ".webm"):
        uz = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(k)],
                                  capture_output=True, text=True).stdout.strip() or 2)
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{uz * oran:.2f}", "-i", str(k), "-frames:v", "1",
                            "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}",
                            "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        if len(b) >= W * H * 3: return Image.frombytes("RGB", (W, H), b[:W * H * 3])
        raise SystemExit(f"kare alınamadı: {k}")
    im = Image.open(k).convert("RGB"); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))

def kapak_ciz(arka, cikti, ust, baslik, alt="", logo="bilet"):
    """Yusuf 02.12: bütün kapaklar profil ızgarasında aynı görünsün → fırsat Reels'iyle AYNI çerçeve (marka.py):
    üstte aynı logo, aynı boyda cam kart, altında aynı "Gönder" hapı. Kartın içinde: altın etiket, Lora italik başlık,
    ince çizgi, alt satır. Arka plan Reels'in kendi görüntüsü; sadece kartın arkası ölçülü gölgelenir (görüntü canlı kalır)."""
    import marka
    from cam_bilet import cam_kart
    if isinstance(arka, Image.Image):
        a = arka.convert("RGB"); s = max(W / a.width, H / a.height)
        a = a.resize((int(a.width * s + 1), int(a.height * s + 1)), Image.LANCZOS)
        x, y = (a.width - W) // 2, (a.height - H) // 2; arka = a.crop((x, y, x + W, y + H))
    im = (arka if isinstance(arka, Image.Image) else kare_al(arka)).convert("RGB")
    x0, y0, w, h = marka.KART
    # ölçülü gölge: kartın arkası, görüntünün parlaklığına göre (%18–42), dışa doğru yumuşakça söner (numpy'siz)
    isik = sum(im.crop((x0, y0, x0 + w, y0 + h)).resize((24, 40)).convert("L").getdata()) / (24 * 40 * 255)
    a_ = max(0.18, min(0.42, 0.22 + (isik - 0.35) * 0.8))
    m = Image.new("L", (W // 4, H // 4), 0)
    ImageDraw.Draw(m).rounded_rectangle(((x0 - 20) // 4, (y0 - 20) // 4, (x0 + w + 20) // 4, (y0 + h + 20) // 4), 20, fill=int(255 * a_))
    m = m.filter(ImageFilter.GaussianBlur(22)).resize((W, H), Image.BILINEAR)
    kenar = Image.new("L", (1, H))
    for yy in range(H): kenar.putpixel((0, yy), int(255 * 0.35 * max(0, 1 - min(yy, H - yy) / 420)))   # logo ve hap okunsun
    m = ImageChops.lighter(m, kenar.resize((W, H)))
    siyah = Image.new("RGB", (W, H), (2, 8, 20))
    im = Image.composite(siyah, im, m).convert("RGBA")
    cam_kart(im, x0, y0, w, h)
    parca = []
    if ust: parca.append(etiket(ust, ALTIN, 30))
    b = blok(baslik, baslik_f(118 if len(baslik) <= 12 else 96 if len(baslik) <= 22 else 80), hiza="orta", gen=w - 110, satir_ara=1.06)
    parca.append(b)
    parca.append(Image.new("RGBA", (90, 5), ALTIN + (255,)))
    if alt: parca.append(blok(alt, metin_f(44), (236, 238, 244), hiza="orta", gen=w - 130))
    bosluk = [0, 22, 38, 32]
    toplam = sum(p.height for p in parca) + sum(bosluk[1:len(parca)])
    y = y0 + h // 2 - toplam // 2
    for i, p in enumerate(parca):
        if i: y += bosluk[i]
        im.alpha_composite(p, ((W - p.width) // 2, y)); y += p.height
    lg = marka.logo(logo); im.alpha_composite(lg, marka.logo_xy(lg))
    marka.gon_ciz(im)
    im.convert("RGB").save(cikti, quality=90)
    return cikti

if __name__ == "__main__":
    a = sys.argv[1:]
    kapak_ciz(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else "", a[5] if len(a) > 5 else "bilet")
