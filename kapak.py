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

def kapak_ciz(arka, cikti, ust, baslik, alt="", logo="bilet", karartma=None):
    """05.12 V8 DİLİ (Yusuf: "kapaklar hâlâ eski tasarım"): boş cam çerçeve YOK. Fırsat Reels'inin ilk ekranıyla aynı aile:
    üstte küçük logo (y 250), ortada iki satır kanca (beyaz + turuncu Bricolage), üstünde turuncu etiket (ust),
    altında canlı cam hap içinde turuncu alt satır (alt). Yazılar profil ızgarasının 3:4 alanında (y 240–1680)."""
    import gezio_kimlik as G
    if isinstance(arka, Image.Image):
        a = arka.convert("RGB"); s = max(W / a.width, H / a.height)
        a = a.resize((int(a.width * s + 1), int(a.height * s + 1)), Image.LANCZOS)
        x, y = (a.width - W) // 2, (a.height - H) // 2; arka = a.crop((x, y, x + W, y + H))
    im = (arka if isinstance(arka, Image.Image) else kare_al(arka)).convert("RGB")
    im = G.karart(im, alt0=900, alt_guc=0.6)
    # orta bant: kancanın okunması için yumuşak karartma
    import numpy as np
    a_ = np.asarray(im, np.float32); yy = np.arange(H, dtype=np.float32)[:, None, None]
    k = np.exp(-((yy - 900) / 380) ** 2) * (0.38 if karartma is None else karartma / 100)
    im = Image.fromarray(np.clip(a_ * (1 - k), 0, 255).astype("uint8")).convert("RGBA")
    d = ImageDraw.Draw(im)
    G.logo_ortala(im, logo if logo in ("bilet", "tatil") else "bilet", 250, 170)
    satir = [s_.strip() for s_ in str(baslik or "").split("\n") if s_.strip()]
    iki = len(satir) > 1 or len(" ".join(satir).split()) > 1
    G.kanca_iki(im, d, satir, 960, boy=(104 if len(" ".join(satir)) <= 24 else 92) if iki else 150)
    if ust:
        h_ = G.hap_img(G.buyuk(ust), "altin", 34); h_ = h_.rotate(4, expand=True, resample=Image.BICUBIC)
        im.alpha_composite(h_, ((W - h_.width) // 2, 700 if iki else 800))
    if alt:
        fa = G.BR(52); tw = d.textlength(alt, font=fa)
        while tw > 820: fa = G.BR(fa.size - 2); tw = d.textlength(alt, font=fa)
        box = (int(W / 2 - tw / 2 - 44), 1090, int(W / 2 + tw / 2 + 44), 1190)
        im = G.cam_canli(im, box, r=50, ton=0.5).convert("RGBA"); d = ImageDraw.Draw(im)
        G.golgeli(im, (W / 2, 1140), alt, fa, G.ALTIN, anchor="mm", g=170, bl=8)
    im.convert("RGB").save(cikti, quality=92)
    return cikti

if __name__ == "__main__":
    a = sys.argv[1:]
    kapak_ciz(a[0], a[1], a[2], a[3], a[4] if len(a) > 4 else "", a[5] if len(a) > 5 else "bilet")
