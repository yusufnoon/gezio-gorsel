"""Tek seferlik izin testi: Threads kelime araması ve Instagram etiket araması bu uygulamaya açık mı?
Hiçbir şey paylaşmaz, sadece okur. Anahtar değerleri yazdırılmaz; sadece sonuç sayısı ve hata mesajları."""
import os, urllib.parse
from paylas import G, T, istek

def q(d): return urllib.parse.urlencode(d)
def dene(ad, f):
    try: print(ad, "→", f())
    except Exception as e: print(ad, "→ HATA:", str(e)[:300])

for etiket, ad in (("bilet", "THREADS_TOKEN"), ("tatil", "THREADS_TATIL_TOKEN")):
    tok = os.environ.get(ad, "")
    if not tok: print("Threads", etiket, "anahtar yok"); continue
    for sorgu, tur in (("ucuz uçak bileti", "TOP"), ("tatil", "TOP"), ("kapadokya", "RECENT")):
        def f(sorgu=sorgu, tur=tur, tok=tok):
            d = istek(f"{T}/keyword_search?" + q({"q": sorgu, "search_type": tur,
                      "fields": "id,text,permalink,timestamp,username,media_type", "access_token": tok}))
            v = d.get("data", [])
            return f"{len(v)} sonuç; ilk: " + (" | ".join(f"@{x.get('username')} {str(x.get('text',''))[:50]!r}" for x in v[:2]) or "-")
        dene(f"Threads[{etiket}] '{sorgu}' {tur}", f)

meta = os.environ.get("META_TOKEN", "")
hesaplar = istek(f"{G}/me/accounts?" + q({"fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": meta}))
for s in hesaplar.get("data", []):
    iba = s.get("instagram_business_account") or {}
    if not iba.get("id"): continue
    tok, ig = s["access_token"], iba["id"]
    print("Instagram hesabı:", iba.get("username"))
    for etiket in ("ucuzbilet", "seyahat", "kapadokya"):
        def f(etiket=etiket):
            h = istek(f"{G}/ig_hashtag_search?" + q({"user_id": ig, "q": etiket, "access_token": tok})).get("data", [])
            if not h: return "etiket bulunamadı"
            d = istek(f"{G}/{h[0]['id']}/top_media?" + q({"user_id": ig, "fields": "id,caption,like_count,comments_count,permalink,timestamp,media_type", "limit": 10, "access_token": tok}))
            v = d.get("data", [])
            return f"{len(v)} popüler post; ilk: " + (" | ".join(f"{x.get('like_count')}♥ {x.get('permalink')}" for x in v[:2]) or "-")
        dene(f"Instagram #{etiket}", f)
