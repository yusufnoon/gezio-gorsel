"""Gezio istatistik: @geziobilet'in son postlarının erişim, kaydetme, paylaşma ve etkileşim sayılarını
Instagram'dan çeker ve docs/istatistik.json dosyasına yazar. Kontrol turu bu dosyayı okuyup tabloya işler.
Gizli ayar: META_TOKEN (paylas.py ile aynı)."""
import json, os, time, urllib.parse, pathlib
from paylas import G, istek, sayfa_bilgisi

KOK = pathlib.Path(__file__).parent
METRIKLER = ["reach", "saved", "shares", "likes", "comments", "total_interactions"]

def kimlik_bul(permalink):
    """Bu repo üzerinden paylaşılan postların kimliğini paylasim.json'dan bulur."""
    for f in (KOK / "docs").glob("*/paylasim.json"):
        try:
            d = json.load(open(f, encoding="utf-8"))
            if permalink and permalink in json.dumps(d.get("linkler", {})): return d.get("kimlik")
        except Exception: pass
    return ""

def main():
    meta = os.environ.get("META_TOKEN", "")
    if not meta: raise SystemExit("META_TOKEN yok")
    sayfa = sayfa_bilgisi(meta)
    ig = (sayfa.get("instagram_business_account") or {}).get("id"); tok = sayfa["access_token"]
    medya = istek(f"{G}/{ig}/media?" + urllib.parse.urlencode({
        "fields": "id,caption,timestamp,permalink,media_type,media_product_type,like_count,comments_count",
        "limit": 40, "access_token": tok})).get("data", [])
    satirlar = []
    for m in medya:
        s = {"id": m["id"], "tarih": m.get("timestamp", "")[:10], "tur": m.get("media_product_type") or m.get("media_type"),
             "link": m.get("permalink", ""), "baslik": (m.get("caption") or "").split("\n")[0][:90],
             "kimlik": kimlik_bul(m.get("permalink", "")), "likes": m.get("like_count", 0), "comments": m.get("comments_count", 0)}
        try:
            ins = istek(f"{G}/{m['id']}/insights?" + urllib.parse.urlencode({"metric": ",".join(METRIKLER), "access_token": tok}))
            for x in ins.get("data", []):
                s[x["name"]] = (x.get("values") or [{}])[0].get("value", x.get("total_value", {}).get("value"))
        except Exception as e:
            s["hata"] = str(e)[:200]
        r = s.get("reach") or 0
        s["kaydet_orani"] = round(100 * (s.get("saved") or 0) / r, 2) if r else 0
        s["paylas_orani"] = round(100 * (s.get("shares") or 0) / r, 2) if r else 0
        satirlar.append(s)
    cikti = {"guncelleme": time.strftime("%d.%m.%Y %H:%M"), "hesap": (sayfa.get("instagram_business_account") or {}).get("username"), "postlar": satirlar}
    (KOK / "docs").mkdir(exist_ok=True)
    json.dump(cikti, open(KOK / "docs" / "istatistik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(satirlar)} post işlendi")
    for s in sorted(satirlar, key=lambda x: -(x.get("saved") or 0) - (x.get("shares") or 0))[:10]:
        print(s["tarih"], s.get("reach"), "erişim ·", s.get("saved"), "kayıt ·", s.get("shares"), "paylaşım ·", s["baslik"][:50], s.get("hata", ""))

if __name__ == "__main__":
    main()
