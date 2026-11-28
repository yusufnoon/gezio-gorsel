"""Gezi reels hazırlığı: seslendirme (ücretsiz Microsoft Türkçe sesleri, edge-tts) + kelime zamanları + Pixabay videoları.
Çıktı: sablon/is/gezi/plan.json ve aynı klasörde ses/video dosyaları. gezi_reels.py bunları okuyup videoyu çizer.
Metin: veri.json "seslendirme" alanı (Claude yazar) ya da yoksa veri.json'dan kalıp metin.
Kullanım: python gezi_hazirlik.py <kimlik> [ses1,ses2]   (sesler: Emel, Ahmet)"""
import asyncio, json, os, re, sys, subprocess, urllib.parse, urllib.request
from uret import indir, KOK, UA

SESLER = {"Emel": "tr-TR-EmelNeural", "Ahmet": "tr-TR-AhmetNeural"}
HIZ = "+12%"

def okunus(fiyat):
    """'18.450' -> '18.450 lira' (TTS Türkçe okuyor)."""
    return f"{fiyat} lira" if fiyat else ""

def kalip_metin(V):
    """Claude metni yoksa veri.json'dan sade bir metin kur."""
    Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:5]
    sehir, ya = V.get("varis", ""), V.get("varisYa", "")
    yon = "gidiş-dönüş" if "dönüş" in str(V.get("yon", "")).lower() else "tek yön"
    s = {"kanca": {"metin": f"{ya} {okunus(V.get('fiyat'))}ya gidebileceğini biliyor muydun?"},
         "bilet": {"metin": f"İstanbul'dan {ya} {yon} {okunus(V.get('fiyat'))}." + (f" Normalde {okunus(V.get('normal'))}." if V.get("normal") else "")},
         "yerler": [], "kolaj": {"metin": "Sen hangisini seçerdin? Numarasını yorumlara yaz."},
         "kapanis": {"metin": "Bunu birlikte gideceğin kişiye gönder."}}
    for y in Y:
        nt = " ".join(str(y.get("not", "")).split())
        s["yerler"].append({"metin": f"{y['ad']}. {nt}." if nt else f"{y['ad']}."})
    return s

def pixabay_video(sorgu, kullanilan, en_az=4):
    key = os.environ.get("PIXABAY_KEY", "")
    if not sorgu: return None
    if not key: print("PIXABAY_KEY tanımlı değil, video aranamadı"); return None
    q = {"key": key, "q": sorgu, "per_page": 20, "safesearch": "true", "order": "popular", "video_type": "film"}
    hits = json.load(urllib.request.urlopen(urllib.request.Request("https://pixabay.com/api/videos/?" + urllib.parse.urlencode(q), headers=UA), timeout=30)).get("hits", [])
    for h in hits:
        if h["id"] in kullanilan or h.get("duration", 0) < en_az: continue
        v = h.get("videos", {})
        sec = next((v[k] for k in ("medium", "large") if v.get(k, {}).get("url") and 1080 <= v[k].get("height", 0) <= 1440), None) \
            or next((v[k] for k in ("large", "medium") if v.get(k, {}).get("url")), None)
        if sec: kullanilan.add(h["id"]); return sec["url"]
    return None

async def seslendir(metin, ses, dosya):
    import edge_tts
    c = edge_tts.Communicate(metin, SESLER[ses], rate=HIZ, boundary="WordBoundary")
    kelimeler = []
    with open(dosya, "wb") as f:
        async for p in c.stream():
            if p["type"] == "audio": f.write(p["data"])
            elif p["type"] == "WordBoundary":
                kelimeler.append([p["offset"] / 1e7, (p["offset"] + p["duration"]) / 1e7, p["text"]])
    sure = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(dosya)],
                                capture_output=True, text=True).stdout.strip() or 0)
    return {"dosya": dosya.name, "sure": sure, "kelimeler": kelimeler}

def main(kimlik, sesler=("Emel", "Ahmet")):
    V = json.load(open(KOK / "docs" / kimlik / "veri.json", encoding="utf-8"))
    S = V.get("seslendirme") or kalip_metin(V)
    klasor = KOK / "sablon" / "is" / "gezi"; klasor.mkdir(parents=True, exist_ok=True)
    for f in klasor.iterdir(): f.unlink()
    Y = [y for y in (V.get("yerler") or []) if y.get("ad")][:5]
    sira = [("kanca", S["kanca"])] + [("bilet", S["bilet"])] + [(f"yer{i}", x) for i, x in enumerate(S.get("yerler", [])[:len(Y)])] \
        + [("kolaj", S.get("kolaj") or {}), ("kapanis", S.get("kapanis") or {})]
    plan = {"kimlik": kimlik, "sesler": list(sesler), "sahneler": []}
    kullanilan = set()
    for i, (ad, x) in enumerate(sira):
        sahne = {"ad": ad, "metin": x.get("metin", ""), "video": None, "ses": {}}
        sorgu = x.get("video")
        if sorgu and ad != "kolaj":
            try:
                url = pixabay_video(sorgu, kullanilan)
                if url:
                    ham = klasor / f"_ham{i:02d}.mp4"; indir(url, ham)
                    hedef = klasor / f"v{i:02d}_{ad}.mp4"
                    # dikey 1080x1920'ye kırp, en fazla 12 sn, küçük dosya (hem önbellek hem çizim hızı için)
                    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(ham), "-t", "12", "-an",
                                    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30",
                                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", str(hedef)], check=True)
                    ham.unlink(); sahne["video"] = hedef.name
                    print(ad, "video:", sorgu)
                else: print(ad, "video bulunamadı:", sorgu)
            except Exception as e: print(ad, "video hatası:", str(e)[:150])
        for ses in sesler:
            if sahne["metin"]:
                sahne["ses"][ses] = asyncio.run(seslendir(sahne["metin"], ses, klasor / f"s{i:02d}_{ses}.mp3"))
        plan["sahneler"].append(sahne)
    json.dump(plan, open(klasor / "plan.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("plan hazır:", len(plan["sahneler"]), "sahne")

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], tuple(a[1].split(",")) if len(a) > 1 else ("Emel", "Ahmet"))
