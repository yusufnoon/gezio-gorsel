"""Tek seferlik: Gezio Tatil Facebook sayfasına profil fotoğrafı (@geziotatil Instagram profil fotoğrafı)
ve kapak (docs/marka/gezio_tatil_kapak.png) koyar. Gizli ayar: META_TOKEN."""
import os, urllib.parse
from paylas import G, istek, sayfa_bilgisi

def main():
    meta = os.environ["META_TOKEN"]
    s = sayfa_bilgisi(meta, "Gezio Tatil", kesin=True); tok, pid = s["access_token"], s["id"]
    ig = (s.get("instagram_business_account") or {}).get("id")
    taban = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
    if os.environ.get("PROFIL") == "1":
      try:
        pp = istek(f"{G}/{ig}?" + urllib.parse.urlencode({"fields": "profile_picture_url", "access_token": tok}))["profile_picture_url"]
        print("Profil foto yüklendi (yayınsız):", istek(f"{G}/{pid}/photos", {"url": pp, "published": "false", "access_token": tok}))
      except Exception as e: print("Profil HATA:", e)
    try:
        f = istek(f"{G}/{pid}/photos", {"url": f"{taban}/marka/gezio_tatil_kapak.png?v={int(__import__('time').time())}", "published": "false", "access_token": tok})
        print("Kapak foto yüklendi (yayınsız):", f)
    except Exception as e: print("Kapak HATA:", e)

if __name__ == "__main__":
    main()
