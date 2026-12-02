"""Rakip analizi (elle): Instagram Business Discovery ile rakip hesapların takipçi, gönderi sayısı ve son 50
gönderisinin türü / beğeni / yorum / tarih bilgisi → docs/rakip/rakip.json. Sadece okuma. Gizli ayar: META_TOKEN."""
import json, os, time, urllib.parse, pathlib
from paylas import G, istek

KOK = pathlib.Path(__file__).parent
HESAPLAR = os.environ.get("HESAPLAR", "").split(",")
ADET = int(os.environ.get("ADET", "50") or 50)          # hesap başına en fazla gönderi (50'lik sayfalar)
CIKTI = os.environ.get("CIKTI", "rakip") or "rakip"     # docs/rakip/<CIKTI>.json
MEDYA = "caption,like_count,comments_count,media_product_type,media_type,timestamp,permalink,children{media_type}"

def main():
    meta = os.environ["META_TOKEN"]
    sayfalar = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "name,access_token,instagram_business_account{id,username}", "access_token": meta})).get("data", [])
    s = next(x for x in sayfalar if (x.get("instagram_business_account") or {}).get("username") == "geziobilet")
    ig, tok = s["instagram_business_account"]["id"], s["access_token"]
    sonuc = {"guncelleme": time.strftime("%d.%m.%Y %H:%M"), "hesaplar": {}}
    for h in [x.strip().lstrip("@") for x in HESAPLAR if x.strip()]:
        alan = ("business_discovery.username(%s){username,name,biography,website,followers_count,follows_count,media_count,"
                "media.limit(50){%s}}" % (h, MEDYA))
        try:
            d = istek(f"{G}/{ig}?" + urllib.parse.urlencode({"fields": alan, "access_token": tok}))["business_discovery"]
            m = d.get("media") or {}
            liste = m.get("data", [])
            imlec = (m.get("paging") or {}).get("cursors", {}).get("after")
            while imlec and len(liste) < ADET:
                time.sleep(1)
                a2 = "business_discovery.username(%s){media.after(%s).limit(50){%s}}" % (h, imlec, MEDYA)
                m = istek(f"{G}/{ig}?" + urllib.parse.urlencode({"fields": a2, "access_token": tok}))["business_discovery"].get("media") or {}
                liste += m.get("data", [])
                imlec = (m.get("paging") or {}).get("cursors", {}).get("after")
            for x in liste:
                if "children" in x:
                    x["slayt"] = len((x.pop("children") or {}).get("data", []))
            d["media"] = liste[:ADET]
            sonuc["hesaplar"][h] = d
            print(h, d.get("followers_count"), len(d["media"]))
        except Exception as e:
            sonuc["hesaplar"][h] = {"hata": str(e)[:300]}
            print(h, "HATA", str(e)[:150])
        time.sleep(1)
    (KOK / "docs" / "rakip").mkdir(parents=True, exist_ok=True)
    json.dump(sonuc, open(KOK / "docs" / "rakip" / f"{CIKTI}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
