"""Gezio kısa linkleri (Yusuf 01.12).

WhatsApp kanal mesajlarındaki uzun linkler (Booking, Skyscanner, Aviasales, Etstur ...)
yusufnoon.github.io/gezio-gorsel/l/<kod> adresine çevrilir. Bu betik her kod için
docs/l/<kod>/index.html yönlendirme sayfasını yazar ve docs/l/linkler.json haritasını günceller.

Kullanım: python kisa_link.py veri.json
veri.json: {"linkler": {"dus1": "https://www.booking.com/...", ...}}
Kodlar ve tablo (Sheet "Kısa Linkler") Apps Script'te (kisaLinkler) tutulur.
"""
import html
import json
import os
import re
import sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "l")
KOD_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")

SAYFA = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>Gezio · yönlendiriliyor</title>
<meta http-equiv="refresh" content="0;url={a}">
<link rel="canonical" href="{a}">
<script>location.replace({j});</script>
<style>body{{font-family:system-ui,sans-serif;background:#0b1d33;color:#fff;display:flex;align-items:center;justify-content:center;height:100vh;margin:0;text-align:center}}a{{color:#ffb547}}</style>
</head><body><p>Fırsata yönlendiriliyorsun…<br><br><a href="{a}">Açılmazsa buraya dokun</a></p></body></html>
"""


def yaz(kod, url):
    if not KOD_RE.match(kod):
        raise ValueError(f"geçersiz kod: {kod!r}")
    if not re.match(r"^https?://", url):
        raise ValueError(f"geçersiz link ({kod}): {url!r}")
    klasor = os.path.join(KOK, kod)
    os.makedirs(klasor, exist_ok=True)
    with open(os.path.join(klasor, "index.html"), "w", encoding="utf-8") as f:
        f.write(SAYFA.format(a=html.escape(url, quote=True), j=json.dumps(url).replace("</", "<\\/")))


def main():
    veri = json.load(open(sys.argv[1], encoding="utf-8"))
    linkler = veri.get("linkler") or {}
    os.makedirs(KOK, exist_ok=True)
    harita_yolu = os.path.join(KOK, "linkler.json")
    try:
        harita = json.load(open(harita_yolu, encoding="utf-8"))
    except Exception:
        harita = {}
    hatalar = []
    for kod, url in linkler.items():
        kod = str(kod).strip().lower()
        try:
            yaz(kod, str(url).strip())
            harita[kod] = str(url).strip()
        except ValueError as e:
            hatalar.append(str(e))
    with open(harita_yolu, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(harita.items())), f, ensure_ascii=False, indent=1)
    print(f"{len(linkler) - len(hatalar)} kısa link yazıldı")
    for h in hatalar:
        print("HATA:", h)
    if hatalar and len(hatalar) == len(linkler):
        sys.exit(1)


if __name__ == "__main__":
    main()
