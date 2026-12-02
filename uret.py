"""Gezio görsel fabrikası: veri.json -> docs/<kimlik>/1..4.jpg
Kullanım: python uret.py veri.json
veri.foto ve yerler[].foto değerleri doğrudan fotoğraf linki (Apps Script Pixabay'den bulur) ya da arama metni olabilir (PIXABAY_KEY gerekir)."""
import json, os, re, sys, asyncio, urllib.parse, urllib.request, pathlib, shutil
KOK = pathlib.Path(__file__).parent
UA = {"User-Agent": "Mozilla/5.0 GezioGorsel"}

def pixabay(sorgu, sira=0, yatay=True):
    key = os.environ.get("PIXABAY_KEY", "")
    q = {"key": key, "q": sorgu, "image_type": "photo", "per_page": 20, "safesearch": "true", "order": "popular"}
    if yatay: q["orientation"] = "horizontal"
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(q)
    hits = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30)).get("hits", [])
    hits = [h for h in hits if h.get("imageWidth", 0) >= 1600] or hits
    if not hits: return None
    return hits[min(sira, len(hits) - 1)]["largeImageURL"]

def video_kare(spec, hedef):
    """"video:<pixabay video id>[@sn]" → o videodan tek kare (Yusuf 02.12: bölge fotoğrafı yanlış çıkınca gerçek bölge videosundan kare)."""
    vid, _, sn = spec[6:].partition("@")
    d = json.load(urllib.request.urlopen(urllib.request.Request(f"https://pixabay.com/api/videos/?key={os.environ['PIXABAY_KEY']}&id={int(vid)}", headers=UA), timeout=30))
    v = d["hits"][0]["videos"]; u = next(v[k]["url"] for k in ("medium", "large", "small") if v.get(k, {}).get("url"))
    ham = hedef.with_suffix(".mp4"); indir(u, ham)
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", sn or "2", "-i", str(ham), "-frames:v", "1", "-q:v", "2", str(hedef)], check=True)
    ham.unlink(missing_ok=True)

def indir(url, hedef):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(hedef, "wb") as f:
        shutil.copyfileobj(r, f)

async def ciz(html, cikti):
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=os.environ.get("CHROME_PATH") or None, args=["--allow-file-access-from-files"])
        pg = await b.new_page(viewport={"width": 1080, "height": 1400})
        await pg.goto(html.as_uri()); await pg.wait_for_timeout(3000)
        els = await pg.query_selector_all("div.p")
        for i, el in enumerate(els, 1):
            await el.screenshot(path=str(cikti / f"{i}.jpg"), type="jpeg", quality=92)
        await b.close()
        return len(els)

def main(yol):
    V = json.load(open(yol, encoding="utf-8"))
    kimlik = re.sub(r"[^A-Za-z0-9._-]", "-", V["kimlik"])
    is_ = KOK / "sablon" / "is"; is_.mkdir(exist_ok=True)
    sorgu = V.get("foto", {})
    istek = {"bilet": (sorgu.get("bilet"), 0), "otel": (sorgu.get("otel") or sorgu.get("bilet"), 1),
             "kapanis": (sorgu.get("kapanis") or sorgu.get("bilet"), 2)}
    for i, y in enumerate(V.get("yerler", [])[:7]):   # Reels 7 yere kadar gösterir (karusel ilk 5)
        istek[f"yer{i}"] = (y.get("foto") or f"{y['ad']} {V['varis']}", 0)
    fotolar, kullanilan = {}, set()
    for ad, (q, sira) in istek.items():
        if not q: continue
        try:
            url = None
            if str(q).startswith("video:"):
                dosya = is_ / f"{ad}.jpg"; video_kare(str(q), dosya); fotolar[ad] = f"is/{ad}.jpg"; continue
            if str(q).startswith("http"):
                url = q
            for s in ([] if url else range(sira, sira + 5)):
                url = pixabay(q, s)
                if url and url not in kullanilan: break
            if not url: continue
            kullanilan.add(url)
            dosya = is_ / f"{ad}.jpg"; indir(url, dosya); fotolar[ad] = f"is/{ad}.jpg"
        except Exception as ex:
            print("foto alınamadı", ad, q, ex)
    V["fotolar"] = fotolar
    html = KOK / "sablon" / "_sayfa.html"
    t = (KOK / "sablon" / "sablon.html").read_text(encoding="utf-8")
    t = t.replace("<script>\nconst V=window.VERI;", "<script>window.VERI=" + json.dumps(V, ensure_ascii=False) + ";\nconst V=window.VERI;")
    html.write_text(t, encoding="utf-8")
    cikti = KOK / "docs" / kimlik; cikti.mkdir(parents=True, exist_ok=True)
    for f in cikti.glob("*.jpg"): f.unlink()
    n = asyncio.run(ciz(html, cikti))
    json.dump({k: v for k, v in V.items() if k != "fotolar"}, open(cikti / "veri.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{n} slayt üretildi -> docs/{kimlik}/")

if __name__ == "__main__":
    main(sys.argv[1])
