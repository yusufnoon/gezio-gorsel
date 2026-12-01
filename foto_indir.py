"""Bir gönderinin fotoğraflarını sablon/is/ altına indirir (Reels için): bilet, otel, kapanis, yer0..6.
Önce veri.json'daki linkler denenir; link bayatsa PIXABAY_KEY ile yeniden aranır.
Kullanım: python foto_indir.py <kimlik>"""
import json, sys, pathlib
from uret import pixabay, indir, KOK

def main(kimlik):
    V = json.load(open(KOK / "docs" / kimlik / "veri.json", encoding="utf-8"))
    is_ = KOK / "sablon" / "is"; is_.mkdir(exist_ok=True)
    f = V.get("foto") or {}
    istek = {"bilet": [f.get("bilet"), f"{V.get('varis', '')} city"], "otel": [f.get("otel"), f"{V.get('varis', '')} hotel"],
             "kapanis": [f.get("kapanis"), f"{V.get('varis', '')} travel"]}
    for i, y in enumerate((V.get("yerler") or [])[:7]):
        istek[f"yer{i}"] = [y.get("foto"), f"{y.get('ad', '')} {V.get('varis', '')}"]
    for ad, (link, sorgu) in istek.items():
        # yerler uçak camından görünüyor: link bayatsa önce uzaktan/geniş açı çekim ara (Yusuf 01.12)
        sirali = (link, "genis", "ara") if ad.startswith("yer") else (link, "ara")
        for kaynak in sirali:
            try:
                url = link if kaynak not in ("ara", "genis") else pixabay(sorgu + (" aerial view" if kaynak == "genis" else ""))
                if not url: continue
                indir(url, is_ / f"{ad}.jpg"); print(ad, "ok", "(arama)" if kaynak == "ara" else ""); break
            except Exception as e:
                print(ad, "alınamadı:", str(e)[:120])

if __name__ == "__main__":
    main(sys.argv[1])
