"""GEZİO VİDEO KALİTE KONTROLÜ (Yusuf 03.12 23:55: "Her videoda viral puanını kendin ölç, dene; oluştuktan sonra bir kere
daha nasıl daha güzel ve kullanılır olur, neyi düzeltmek gerek bak, kalite kontrolünden geçir, öyle oluştur. Tüm videolar.")

Ölçülebilenleri otomatik ölçer, gerisini Claude'un puanlaması için rapora boş satır olarak koyar:
  - sahne sahne süre, ekrandaki yazının kelime sayısı, okuma için gereken süre (ana metin kelime/3 + 1 sn; takvimde gün başına +0,12 sn) → KISA uyarısı
  - "takip": true sahnedeki Gezio takip bildiriminin ekranda kalma süresi (≥ 2,5 sn olmalı)
  - toplam süre, ilk kare (0,0 sn) ve her 0,5 sn'den kareler → docs/<kimlik>/_kk_kareler.jpg (iletişim sayfası)
  - ses var mı, ortalama ses seviyesi
  - NETLİK (05.12): kaynak kliplerin keskinlik ölçüsü ve çözünürlüğü; ilk ekran fotoğraf mı, kanca uzun mu uyarıları
VİRAL PUANI (100): ilk kare mesajı 15 · kanca 15 · okunurluk 15 · hareket/akış 10 · kaydetme sebebi 10 · gönderme sebebi 10 ·
doğruluk/kaynak 10 · marka ve güvenli alan 5 · son kare/çağrı 5 · ses 5. 80 altı → düzelt, yeniden üret, tekrar kontrol.
Kullanım: python kalite_kontrol.py <kimlik>   (docs/<kimlik>/ozel.json + ozel_reel.mp4; ozel.json yoksa sadece video ölçülür)
Çıktı: docs/<kimlik>/_kk_rapor.md + _kk_kareler.jpg"""
import sys, json, re, subprocess, pathlib
from PIL import Image, ImageDraw

KOK = pathlib.Path(__file__).parent
VARS = {"ikitarih": 3.0, "an": 3.8, "soru": 5.0, "kanca": 3.4, "takvim": 4.6, "kart": 3.3, "kapanis": 4.2, "yer": 2.7, "elyazi": 2.5}

def kelimeler(s):
    parca = []
    for k in ("satir", "alt", "alt2", "vurgu", "baslik", "buyuk", "degil", "ad", "il", "fiyat", "fiyat_not"):   # küçük etiketler (ust, hap, not) göz ucuyla okunur, sayılmaz
        v = s.get(k)
        if isinstance(v, list): parca += [str(x) for x in v]
        elif v: parca.append(str(v))
    for k in ("satirlar",):
        parca += [str(x) for x in s.get(k, [])]
    return len(re.findall(r"\w+", " ".join(parca)))

def main(kimlik):
    d = KOK / "docs" / kimlik; mp4 = next((d / n for n in ("ozel_reel.mp4", "bilet_reel_pro.mp4") if (d / n).exists()), None)
    if not mp4: sys.exit("video yok")
    pr = json.loads(subprocess.run(["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(mp4)],
                                   capture_output=True, text=True).stdout)
    sure = float(pr["format"]["duration"]); ses = any(s["codec_type"] == "audio" for s in pr["streams"])
    vol = re.findall(r"mean_volume: ([-\d.]+)", subprocess.run(["ffmpeg", "-i", str(mp4), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                                                                capture_output=True, text=True).stderr) if ses else []
    satir = [f"# Kalite kontrolü · {kimlik}", "", f"- Toplam süre: {sure:.1f} sn · ses: {'var, ort. ' + vol[0] + ' dB' if vol else 'YOK'}"]
    oz = d / "ozel.json"
    if oz.exists():
        S = json.loads(oz.read_text()); t = 0.0
        satir += ["", "| # | Sahne | Başlangıç | Süre | Kelime | Gereken | Durum |", "|---|---|---|---|---|---|---|"]
        for i, s in enumerate(S["sahneler"]):
            sr = float(s.get("sure", VARS.get(s["tip"], 3.0))); w = kelimeler(s)
            ger = round(w / 3.0 + 1.0 + (0.12 * len(s.get("gunler", [])) if s["tip"] == "takvim" else 0), 1)   # 3 kelime/sn + 1 sn ilk bakış; takvimde günlerin yanma süresi
            durum = "OK" if sr >= ger else "KISA"
            if s.get("takip") and s["tip"] != "kapanis":
                bil = max(0.9, sr - 0.6) - 0.35
                durum += f" · takip bildirimi {bil:.1f} sn" + (" KISA" if bil < 2.5 else "")
            satir.append(f"| {i+1} | {s['tip']} | {t:.1f} | {sr:.1f} | {w} | {ger} | {durum} |"); t += sr
    # ---- 05.12 NETLİK + ilk ekran denetimi (Yusuf onayı): kaynak klip ölçüleri üreticinin json'undan; yoksa bitmiş videodan yaklaşık ölçüm
    from gezio_kimlik import NETLIK_ESIK
    rj = next((d / n for n in ("bilet_reel_pro.json", "ozel_reel.json") if (d / n).exists()), None)
    R = json.loads(rj.read_text(encoding="utf-8")) if rj else {}
    satir += ["", f"## Netlik (eşik {NETLIK_ESIK}; altı DÜŞÜK → daha net / ≥1440p çekim seç)", ""]
    if R.get("netlik"):
        satir += ["| Kaynak | Çözünürlük | Ölçü | Durum |", "|---|---|---|---|"]
        for x in R["netlik"]:
            kisa = x.get("cozunurluk") and min(int(v) for v in x["cozunurluk"].split("x")) < 1080
            dr_ = ("DÜŞÜK (keskinleştirildi)" if x.get("keskinlestirildi") else "OK") + (" · FOTOĞRAF" if x.get("foto") else "") + (" · ÇÖZÜNÜRLÜK DÜŞÜK" if kisa else "")
            satir.append(f"| {x['id']} | {x.get('cozunurluk') or '-'} | {x['olcu']} | {dr_} |")
        dus = [x for x in R["netlik"] if x.get("keskinlestirildi")]
        satir.append(f"\n- Netlik puanı: {100 - round(100 * len(dus) / len(R['netlik']))}/100 ({len(dus)} yumuşak kaynak / {len(R['netlik'])})")
    else:
        import numpy as np, cv2
        from gezio_kimlik import netlik_olc
        ol = []
        for x in [i + 0.5 for i in range(int(sure))]:
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(x), "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
            if len(raw) == 1080 * 1920 * 3: ol.append((x, netlik_olc(np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3))))
        dus = [f"{x:.1f} sn ({v:.0f})" for x, v in ol if v < NETLIK_ESIK]
        satir.append("- Bitmiş videodan yaklaşık ölçüm (yazılar ölçüyü yükseltir): " + ("DÜŞÜK anlar: " + ", ".join(dus) if dus else "hepsi eşiğin üstünde"))
    if R.get("uyari"):
        satir += ["", "## Uyarılar (düzeltilmeden sunulmaz)", ""] + [f"- {u}" for u in R["uyari"]]
    satir += ["", "## Viral puanı (Claude doldurur, 80 altı → düzelt)", "",
              "| Ölçüt | Puan | Not |", "|---|---|---|"] + [f"| {k} | /{p} | |" for k, p in
              [("İlk kare mesajı", 15), ("Kanca", 15), ("Okunurluk", 15), ("Hareket/akış", 10), ("Kaydetme sebebi", 10),
               ("Gönderme sebebi", 10), ("Doğruluk/kaynak", 10), ("Marka ve güvenli alan", 5), ("Son kare/çağrı", 5), ("Ses", 5)]]
    (d / "_kk_rapor.md").write_text("\n".join(satir) + "\n", encoding="utf-8")
    ts = [round(x * 0.5, 1) for x in range(int(sure / 0.5) + 1)][:72]
    kare = []
    for x in ts:
        out = f"/tmp/_kk_{x}.jpg"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(x), "-i", str(mp4), "-frames:v", "1", "-vf", "scale=180:-1", out])
        try: kare.append((x, Image.open(out).convert("RGB")))
        except Exception: pass
    sut = 12; sat = (len(kare) + sut - 1) // sut
    sh = Image.new("RGB", (sut * 184, sat * 340), "white"); dr = ImageDraw.Draw(sh)
    for i, (x, im) in enumerate(kare):
        X, Y = (i % sut) * 184, (i // sut) * 340; sh.paste(im, (X, Y + 18)); dr.text((X + 2, Y + 2), f"{x}s", fill="black")
    sh.save(d / "_kk_kareler.jpg", quality=80)
    print("\n".join(satir))

if __name__ == "__main__":
    main(sys.argv[1])
