"""Rakip Reels videolarını indirir (işleniş analizi için). Business Discovery ile hesabın Reels'lerini tarar,
en çok etkileşim alan TOP tanesini + KELIMELER içeren açıklamaları seçer, mp4'leri video/ klasörüne indirir.
Videolar repoya girmez; workflow artifact olarak yüklenir. Liste: docs/rakip/video_liste.json. Sadece okuma."""
import json, os, time, urllib.parse, urllib.request, pathlib
from paylas import G, istek

KOK = pathlib.Path(__file__).parent
HESAPLAR = [x.strip().lstrip("@") for x in os.environ.get("HESAPLAR", "").split(",") if x.strip()]
ADET = int(os.environ.get("ADET", "200") or 200)
TOP = int(os.environ.get("TOP", "5") or 5)
KELIMELER = [k.strip().lower() for k in os.environ.get("KELIMELER", "").split("|") if k.strip()]
MEDYA = "caption,like_count,comments_count,media_product_type,media_type,media_url,timestamp,permalink"

def medya(ig, tok, h):
    liste, imlec = [], None
    while len(liste) < ADET:
        kisim = f"media.after({imlec}).limit(50)" if imlec else "media.limit(50)"
        alan = "business_discovery.username(%s){followers_count,%s{%s}}" % (h, kisim, MEDYA)
        m = istek(f"{G}/{ig}?" + urllib.parse.urlencode({"fields": alan, "access_token": tok}))["business_discovery"].get("media") or {}
        liste += m.get("data", [])
        imlec = (m.get("paging") or {}).get("cursors", {}).get("after")
        if not imlec: break
        time.sleep(1)
    return liste

def main():
    meta = os.environ["META_TOKEN"]
    sayfalar = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "access_token,instagram_business_account{id,username}", "access_token": meta})).get("data", [])
    s = next(x for x in sayfalar if (x.get("instagram_business_account") or {}).get("username") == "geziobilet")
    ig, tok = s["instagram_business_account"]["id"], s["access_token"]
    (KOK / "video").mkdir(exist_ok=True)
    cikti = []
    for h in HESAPLAR:
        try:
            liste = [m for m in medya(ig, tok, h) if m.get("media_product_type") == "REELS"]
        except Exception as e:
            print(h, "HATA", str(e)[:200]); continue
        eng = lambda m: (m.get("like_count") or 0) + 3 * (m.get("comments_count") or 0)
        secim = sorted(liste, key=eng, reverse=True)[:TOP]
        for m in liste:
            if KELIMELER and any(k in (m.get("caption") or "").lower() for k in KELIMELER) and m not in secim:
                secim.append(m)
        print(h, "reels", len(liste), "secilen", len(secim))
        for m in secim:
            kod = m["permalink"].rstrip("/").split("/")[-1]
            kayit = {"hesap": h, "kod": kod, "permalink": m["permalink"], "tarih": m["timestamp"], "begeni": m.get("like_count"),
                     "yorum": m.get("comments_count"), "aciklama": (m.get("caption") or "")[:400], "dosya": None}
            if m.get("media_url"):
                try:
                    yol = KOK / "video" / f"{h}_{kod}.mp4"
                    urllib.request.urlretrieve(m["media_url"], yol)
                    kayit["dosya"] = yol.name
                except Exception as e:
                    kayit["hata"] = str(e)[:150]
            else:
                kayit["hata"] = "media_url yok (telifli ses olabilir)"
            cikti.append(kayit)
    (KOK / "docs" / "rakip").mkdir(parents=True, exist_ok=True)
    json.dump(cikti, open(KOK / "docs" / "rakip" / "video_liste.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
