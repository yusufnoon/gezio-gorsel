"""Kapak videosu adayları (05.12): Pixabay'da aramalar → her videonun küçük resmi + parlaklık; en aydınlık/uygun adaylar
docs/_aday/<kimlik>.jpg kare sayfasına (id'lerle) yazılır, docs/_aday/<kimlik>.json listesi. Seçilen id veri.json "kapak_video"ya yazılır.
Kullanım: python kapak_aday.py <kimlik> "arama 1" "arama 2" ..."""
import sys, os, json, io, pathlib, urllib.request, urllib.parse
from PIL import Image, ImageDraw, ImageStat
KOK = pathlib.Path(__file__).parent; UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel)"}
def al(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40).read()
def main(kimlik, aramalar):
    key = os.environ["PIXABAY_KEY"]; sonuc, gor = [], set()
    for q in aramalar:
        d = json.loads(al(f"https://pixabay.com/api/videos/?key={key}&q={urllib.parse.quote(q)}&per_page=20&safesearch=true"))
        for h in d.get("hits", []):
            if h["id"] in gor: continue
            v = h.get("videos", {}); l = v.get("large") or {}
            if min(l.get("width", 0), l.get("height", 0)) < 1080 and min((v.get("medium") or {}).get("width", 0), (v.get("medium") or {}).get("height", 0)) < 1080: continue
            th = (v.get("medium") or v.get("small") or {}).get("thumbnail")
            if not th: continue
            try: im = Image.open(io.BytesIO(al(th))).convert("RGB")
            except Exception: continue
            gor.add(h["id"]); parlak = ImageStat.Stat(im.convert("L")).mean[0]
            sonuc.append({"id": h["id"], "q": q, "parlak": round(parlak, 1), "sure": h.get("duration"), "etiket": h.get("tags", ""), "im": im})
    sonuc.sort(key=lambda r: -r["parlak"]); sec = sonuc[:24]
    hd = KOK / "docs" / "_aday"; hd.mkdir(parents=True, exist_ok=True)
    w, hh = 320, 180; s = Image.new("RGB", (w * 6, (hh + 30) * ((len(sec) + 5) // 6)), "white"); dr = ImageDraw.Draw(s)
    for i, r in enumerate(sec):
        x, y = (i % 6) * w, (i // 6) * (hh + 30); t = r["im"].copy(); t.thumbnail((w, hh)); s.paste(t, (x, y))
        dr.text((x + 4, y + hh + 4), f"{r['id']}  L{r['parlak']}  {r['sure']}s", fill="black")
    s.save(hd / f"{kimlik}.jpg", quality=85)
    json.dump([{k: v for k, v in r.items() if k != "im"} for r in sec], open(hd / f"{kimlik}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("aday:", len(sec))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2:])
