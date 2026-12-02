"""Rakip analizi (elle): Instagram Business Discovery ile rakip hesapların takipçi, gönderi sayısı ve son 50
gönderisinin türü / beğeni / yorum / tarih bilgisi → docs/rakip/rakip.json. Sadece okuma. Gizli ayar: META_TOKEN."""
import json, os, time, urllib.parse, pathlib
from paylas import G, istek

KOK = pathlib.Path(__file__).parent
HESAPLAR = os.environ.get("HESAPLAR", "").split(",")

def main():
    meta = os.environ["META_TOKEN"]
    sayfalar = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "name,access_token,instagram_business_account{id,username}", "access_token": meta})).get("data", [])
    s = next(x for x in sayfalar if (x.get("instagram_business_account") or {}).get("username") == "geziobilet")
    ig, tok = s["instagram_business_account"]["id"], s["access_token"]
    sonuc = {"guncelleme": time.strftime("%d.%m.%Y %H:%M"), "hesaplar": {}}
    for h in [x.strip().lstrip("@") for x in HESAPLAR if x.strip()]:
        alan = ("business_discovery.username(%s){username,name,biography,followers_count,media_count,"
                "media.limit(50){caption,like_count,comments_count,media_product_type,media_type,timestamp,permalink}}" % h)
        try:
            d = istek(f"{G}/{ig}?" + urllib.parse.urlencode({"fields": alan, "access_token": tok}))["business_discovery"]
            d["media"] = (d.get("media") or {}).get("data", [])
            sonuc["hesaplar"][h] = d
            print(h, d.get("followers_count"), len(d["media"]))
        except Exception as e:
            sonuc["hesaplar"][h] = {"hata": str(e)[:300]}
            print(h, "HATA", str(e)[:150])
        time.sleep(1)
    (KOK / "docs" / "rakip").mkdir(parents=True, exist_ok=True)
    json.dump(sonuc, open(KOK / "docs" / "rakip" / "rakip.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
