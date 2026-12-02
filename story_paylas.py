"""Instagram story paylaşır (öne çıkan kapakları vb.). Girdi: HESAP (bilet/tatil), GORSELLER (virgülle, docs/ altındaki yollar).
Görseller GitHub Pages adresinden verilir. Sonuç: docs/story_sonuc.json. Sadece Yusuf'un onayladığı görseller için çalıştırılır."""
import json, os, time, urllib.parse
from paylas import G, istek, sayfa_bilgisi, KOK

PAGES = "https://yusufnoon.github.io/gezio-gorsel/"

def main():
    meta = os.environ["META_TOKEN"]
    s = sayfa_bilgisi(meta, "Gezio Tatil" if os.environ.get("HESAP") == "tatil" else "Gezio Bilet", kesin=True)
    ig, tok = s["instagram_business_account"]["id"], s["access_token"]
    sonuc = []
    for yol in [y.strip() for y in os.environ["GORSELLER"].split(",") if y.strip()]:
        url = PAGES + yol.removeprefix("docs/")
        try:
            k = istek(f"{G}/{ig}/media", {"image_url": url, "media_type": "STORIES", "access_token": tok})
            for _ in range(30):
                d = istek(f"{G}/{k['id']}?" + urllib.parse.urlencode({"fields": "status_code", "access_token": tok}))
                if d.get("status_code") == "FINISHED": break
                time.sleep(3)
            p = istek(f"{G}/{ig}/media_publish", {"creation_id": k["id"], "access_token": tok})
            sonuc.append({"gorsel": yol, "id": p.get("id")})
        except Exception as e:
            sonuc.append({"gorsel": yol, "hata": str(e)[:300]})
        print(sonuc[-1]); time.sleep(4)
    json.dump(sonuc, open(KOK / "docs" / "story_sonuc.json", "w"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
