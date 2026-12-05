"""Kaydet / plan Reels'i için V8 kapak (05.12 Yusuf: reklamdaki 2027 izin planı Reels'inin kapağı eski boş çerçeveydi).
Fırsat Reels'inin ilk ekranıyla aynı aile: logo (y 250), iki satır kanca (beyaz + turuncu), canlı cam kart + KAYDET etiketi;
kartta takvim sahnelerinden satırlar (tarih · bayram · kaç gün izinle kaç gün tatil), altında kaydet hapı.
Girdi: docs/<kimlik>/ozel.json (tur kaydet, sahneler: kanca + takvim). Çıktı: docs/<kimlik>/kapak.jpg (eskisi kapak_eski.jpg).
Kullanım: python plan_kapak.py <kimlik> [--arka foto.jpg]"""
import sys, json, re, shutil, pathlib, subprocess
from PIL import Image, ImageDraw, ImageFilter
import gezio_kimlik as G
KOK = pathlib.Path(__file__).parent; W, H = 1080, 1920

def satirlar(S):
    out = []
    for s in S["sahneler"]:
        if s.get("tip") != "takvim": continue
        b = s.get("baslik", ""); ad = b.split("·")[-1].strip()
        ad = ad.title().replace("Bayrami", "Bayramı") if ad.isupper() else ad
        alt = s.get("alt", ""); m = re.search(r"([\d,]+) gün izinle ([\d,]+) gün", alt)
        t2 = s.get("alt2", ""); dm = re.findall(r"(\d+) ([A-ZÇĞİÖŞÜa-zçğıöşü]+)", t2)
        if m and len(dm) >= 2:
            tarih = f"{dm[0][0]}–{dm[1][0]} {dm[1][1]}" if dm[0][1] == dm[1][1] else f"{dm[0][0]} {dm[0][1][:3]} – {dm[1][0]} {dm[1][1][:3]}"
            out.append((G.buyuk(tarih), ad, f"{m.group(1)} gün izin", f"{m.group(2)} gün"))
        else:
            n = re.search(r"(\d+ × \d+ gün)", t2 + " " + alt)
            out.append(("İZİNSİZ", "Hafta sonuyla", "izin almadan", n.group(1) if n else alt))
    return out

def ciz(arka, S, cikti):
    a = arka.convert("RGB"); r = max(W / a.width, H / a.height); a = a.resize((int(a.width * r + 1), int(a.height * r + 1)), Image.LANCZOS)
    a = a.crop(((a.width - W) // 2, (a.height - H) // 2, (a.width - W) // 2 + W, (a.height - H) // 2 + H))
    rows = satirlar(S)
    box = (110, 830, 970, 830 + 118 + 104 * len(rows))
    im = G.cam_canli(G.karart(a, alt0=box[3] - 100), box, ton=0.46).convert("RGBA"); d = ImageDraw.Draw(im)
    G.logo_ortala(im, S.get("hesap", "bilet"), 250, 170)
    k = next(s for s in S["sahneler"] if s.get("tip") == "kanca")
    ust = " ".join(k.get("satirlar", [])); vur = (k.get("vurgu") or "").rstrip(".") + "!"
    G.kanca_iki(im, d, [ust, vur], box[1] - 108, boy=92)
    x0, y0, x1, y1 = box
    d.text((x0 + 40, y0 + 62), "HANGİ GÜN İZİN ALACAĞIN", font=G.IB(30), fill=(255, 255, 255, 200), anchor="lm")
    for i, (tarih, ad, izin, tatil) in enumerate(rows):
        cy = y0 + 150 + i * 104
        if i: 
            q = x0 + 36
            while q < x1 - 36: d.line((q, cy - 52, q + 13, cy - 52), fill=(255, 255, 255, 90), width=2); q += 26
        tf = G.BC7(50)
        while d.textlength(tarih, font=tf) > 250: tf = G.BC7(tf.size - 2)
        G.golgeli(im, (x0 + 40, cy - 14), tarih, tf, anchor="lm")
        d.text((x0 + 42, cy + 26), ad, font=G.IM(27), fill=(255, 255, 255, 200), anchor="lm")
        tt = G.BC7(64); G.golgeli(im, (x1 - 40, cy - 4), tatil, tt, G.ALTIN, anchor="rm", g=180)
        tw = d.textlength(tatil, font=tt)
        d.text((x1 - 40 - tw - 22, cy - 2), izin if izin.startswith("izin") else izin + "le", font=G.IS(28), fill=(255, 214, 150, 235), anchor="rm")
    im.alpha_composite(G.rozet_katman((W, H), box, "KAYDET"))
    G.kontrol_hapi(im, d, "Kaydet, izin günlerini kaçırma", y1 + 56)
    im.convert("RGB").save(cikti, quality=92)
    return cikti

def main(kimlik, arka=None):
    kl = KOK / "docs" / kimlik; S = json.load(open(kl / "ozel.json", encoding="utf-8"))
    if arka is None:
        from ozel_reels import video_indir
        v = video_indir(S["videolar"][0], pathlib.Path("/tmp") / f"pk_{S['videolar'][0]}.mp4")
        b = subprocess.run(["ffmpeg", "-v", "error", "-ss", "2", "-i", str(v), "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True).stdout
        import io; arka = Image.open(io.BytesIO(b))
    else: arka = Image.open(arka)
    if (kl / "kapak.jpg").exists() and not (kl / "kapak_eski.jpg").exists(): shutil.copy(kl / "kapak.jpg", kl / "kapak_eski.jpg")
    ciz(arka, S, kl / "kapak.jpg"); print("plan kapağı ->", kl / "kapak.jpg")

if __name__ == "__main__":
    a = sys.argv[1:]; main(a[0], a[a.index("--arka") + 1] if "--arka" in a else None)
