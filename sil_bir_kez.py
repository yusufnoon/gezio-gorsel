"""Tek seferlik silme (Yusuf 08.12 16:45: "bu paylaşımları sil hemen"): yerine V3 yüklenen eski 200 teşekkür Reels'i.
Yalnız bu iki hedef silinir: Instagram DgsCnMohxKD ve Gezio Bilet FB reel 1638272187980134. Sonuç docs/_sil_sonuc.json."""
import json, os, urllib.request, urllib.parse, urllib.error
G = "https://graph.facebook.com/v23.0"; T = os.environ["META_TOKEN"]
IG_KOD = "DgsCnMohxKD"; FB_VIDEO = "1638272187980134"
def istek(url, yontem="GET"):
    r = urllib.request.Request(url, method=yontem)
    try:
        with urllib.request.urlopen(r, timeout=60) as y: return json.loads(y.read() or b"{}")
    except urllib.error.HTTPError as e: return {"hata": e.code, "govde": e.read().decode()[:500]}
sonuc = {}
hes = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": T}))
for s in hes.get("data", []):
    if s.get("name") != "Gezio Bilet": continue
    pt = s["access_token"]
    sonuc["fb_kontrol"] = istek(f"{G}/{FB_VIDEO}?" + urllib.parse.urlencode({"access_token": pt}))
    ig = (s.get("instagram_business_account") or {}).get("id")
    if ig:
        m = istek(f"{G}/{ig}/media?" + urllib.parse.urlencode({"fields": "id,permalink", "limit": 30, "access_token": pt}))
        hedef = [x["id"] for x in m.get("data", []) if IG_KOD in (x.get("permalink") or "")]
        sonuc["ig_bulunan"] = hedef; sonuc["ig_id"] = ig; sonuc["ig_liste"] = [(x["id"], x.get("permalink")) for x in m.get("data", [])][:8]; sonuc["ig_ham"] = m if not m.get("data") else "ok"
        for mid in hedef:
            sonuc["ig_" + mid] = istek(f"{G}/{mid}?" + urllib.parse.urlencode({"access_token": T}), "DELETE")
            if sonuc["ig_" + mid].get("hata"): sonuc["ig_" + mid + "_sayfa"] = istek(f"{G}/{mid}?" + urllib.parse.urlencode({"access_token": pt}), "DELETE")
if not sonuc: sonuc["hesap"] = hes
print(json.dumps(sonuc, ensure_ascii=False, indent=1))
json.dump(sonuc, open("docs/_sil_sonuc.json", "w"), ensure_ascii=False, indent=1)
