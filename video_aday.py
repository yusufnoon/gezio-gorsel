"""Pixabay video adayları: her arama için ilk 12 sonucun küçük resimlerini ID'li bir kolajda toplar (Claude bakıp seçer).
Kullanım: python video_aday.py "anahtar=arama metni" ["anahtar2=arama 2" ...]   Çıktı: /tmp/aday/<anahtar>.jpg + <anahtar>.json
Gizli ayar: PIXABAY_KEY."""
import sys, os, json, io, urllib.request, urllib.parse, pathlib
from PIL import Image, ImageDraw, ImageFont
KEY = os.environ["PIXABAY_KEY"]
UA = {"User-Agent": "Mozilla/5.0 (gezio-gorsel; +https://github.com/yusufnoon/gezio-gorsel)"}
def ac(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=30); OUT = pathlib.Path("/tmp/aday"); OUT.mkdir(exist_ok=True)
F = ImageFont.truetype("sablon/font/InterDisplay-Bold.otf", 26) if os.path.exists("sablon/font/InterDisplay-Bold.otf") else ImageFont.load_default()
for arg in sys.argv[1:]:
    ad, q = arg.split("=", 1)
    try:
        d = json.load(ac("https://pixabay.com/api/videos/?" + urllib.parse.urlencode({"key": KEY, "q": q, "per_page": 12, "safesearch": "true"})))
    except Exception as e:
        print("arama hatası:", ad, q, e); continue
    hits = d.get("hits", [])[:12]
    kol = Image.new("RGB", (4 * 400, 3 * 260), (20, 20, 20)); bilgi = []
    for i, h in enumerate(hits):
        v = h.get("videos", {}); th = (v.get("medium") or v.get("small") or {}).get("thumbnail")
        x, y = (i % 4) * 400, (i // 4) * 260
        try:
            im = Image.open(io.BytesIO(ac(th).read())).convert("RGB"); im.thumbnail((400, 225)); kol.paste(im, (x, y))
        except Exception: pass
        en = max((s.get("width", 0), s.get("height", 0)) for s in v.values() if isinstance(s, dict))
        ImageDraw.Draw(kol).text((x + 6, y + 228), f"{h['id']} · {h.get('duration')}sn · {en[0]}x{en[1]}", font=F, fill=(255, 220, 120))
        bilgi.append({"id": h["id"], "sure": h.get("duration"), "etiket": h.get("tags"), "en": en})
    kol.save(OUT / f"{ad}.jpg", quality=82); json.dump(bilgi, open(OUT / f"{ad}.json", "w"), ensure_ascii=False)
    print(ad, q, len(hits))
