"""Reels kapağı (Yusuf 30.11: bütün Reels'lerde aynı, minimal, hoş kapak). 1080x1920; yazılar profil ızgarasında da
görünsün diye ortadaki 3:4 alanda (y ≈ 240–1680). Arka plan: Reels'in kendi görüntüsünden bir kare (videoysa ortalarından).
Düzen: hafif karartma → küçük altın etiket (aralıklı büyük harf) → büyük Lora italik başlık → ince altın çizgi →
alt satır (Inter) → altta küçük Gezio logosu. Çıktı: docs/<kimlik>/kapak.jpg (paylas.py cover_url olarak verir).
Kullanım (deneme): python kapak.py <arka.jpg|video.mp4> <çıktı.jpg> "<etiket>" "<başlık>" "<alt>" [bilet|tatil]"""
import sys, subprocess, pathlib
from PIL import Image, ImageDraw, ImageFilter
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
    if isinstance(arka, Image.Image):
        a = arka.convert("RGB"); s = max(W / a.width, H / a.height)
        a = a.resize((int(a.width * s + 1), int(a.height * s + 1)), Image.LANCZOS)
        x, y = (a.width - W) // 2, (a.height - H) // 2; arka = a.crop((x, y, x + W, y + H))
    im = (arka if isinstance(arka, Image.Image) else kare_al(arka)).convert("RGBA")
    # karartma: ortada (yazı bandı) daha koyu, kenarlar hafif → görüntü belli, yazı rahat okunur
    g = Image.new("L", (1, H))
    for y in range(H):
        d = abs(y - 960) / 960
        g.putpixel((0, y), int(70 + 95 * max(0, 1 - d * 1.6)))
    kat = Image.new("RGBA", (W, H), LACI + (0,)); kat.putalpha(g.resize((W, H))); im.alpha_composite(kat)
    parca = []
    if ust: parca.append(etiket(ust, ALTIN, 32))
    b = blok(baslik, baslik_f(128 if len(baslik) <= 12 else 104 if len(baslik) <= 22 else 88), hiza="orta", gen=W - 140, satir_ara=1.06)
    parca.append(b)
    cz = Image.new("RGBA", (90, 5), ALTIN + (255,))
    parca.append(cz)
    if alt: parca.append(blok(alt, metin_f(46), (236, 238, 244), hiza="orta", gen=W - 180))
    bosluk = [0, 14, 34, 30]
    toplam = sum(p.height for p in parca) + sum(bosluk[1:len(parca)])
    y = 960 - toplam // 2
    for i, p in enumerate(parca):
        if i: y += bosluk[i]
        im.alpha_composite(p, ((W - p.width) // 2, y)); y += p.height
    lg = Image.open(KOK / f"sablon/logo/gezio_{logo}_yatay_koyu_zemin.png").convert("RGBA"); lg.thumbnail((250, 130))
    im.alpha_composite(lg, ((W - lg.width) // 2, 1500))
    im.convert("RGB").save(cikti, quality=90)
    return cikti

if __name__ == "__main__":
    a = sys.argv[1:]
    kapak_ciz(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else "", a[5] if len(a) > 5 else "bilet")
