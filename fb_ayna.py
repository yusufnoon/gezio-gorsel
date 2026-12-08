"""Gezio FB aynası: Instagram'da yayınlanan Reels'leri ilgili Facebook sayfasına Reels olarak aktarır
(@geziobilet → Gezio Bilet, @geziotatil → Gezio Tatil; ortak Reels iki sayfaya da). Yusuf 29.11:
"geziobilette yapılanlar geziobilet Facebook'ta, geziotatilde yapılanlar geziotatil Facebook'ta".
Postlar (carousel) zaten paylas.py ile Facebook'a gidiyor; burada sadece Reels aktarılır (çoğu telefondan elle atılıyor).
Durum: docs/fb_ayna.json (aktarılan / atlanan medya). Aynı Reels ikinci kez gönderilmez.
Girdi (ortam): KURU=1 hiçbir şey paylaşmaz; BASLANGIC=1 mevcut Reels'leri paylaşmadan "görüldü" sayar;
SADECE=<medya id,...> sadece bunları aktarır. Gizli ayar: META_TOKEN."""
import calendar, json, os, time, urllib.parse, urllib.request, urllib.error, pathlib
from paylas import G, istek

KOK = pathlib.Path(__file__).parent
DURUM = KOK / "docs" / "fb_ayna.json"
ESLEME = {"geziobilet": "Gezio Bilet", "geziotatil": "Gezio Tatil"}
GEZIO_TATIL_FB = False   # Yusuf 08.12: Gezio Tatil Facebook sayfasına Reels aktarılmaz
if not GEZIO_TATIL_FB: ESLEME.pop("geziotatil")
YAS_SINIRI_SAAT = 72  # bundan eski Reels otomatik aktarılmaz (ilk kurulumda geçmiş yığılmasın)

def q(d): return urllib.parse.urlencode(d)

def reels_aktar(sayfa, video_url, aciklama):
    """Facebook Sayfası Reels yükleme: start → (file_url ile) upload → finish/PUBLISHED."""
    tok, pid = sayfa["access_token"], sayfa["id"]
    bas = istek(f"{G}/{pid}/video_reels", {"upload_phase": "start", "access_token": tok})
    vid = bas["video_id"]
    # Facebook bazı adreslerden (IG CDN) dosyayı kendisi çekemiyor → videoyu indirip baytları doğrudan yükle.
    with urllib.request.urlopen(video_url, timeout=300) as r: veri = r.read()
    req = urllib.request.Request(bas.get("upload_url") or f"https://rupload.facebook.com/video-upload/v23.0/{vid}",
                                 data=veri, method="POST",
                                 headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(len(veri))})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"yükleme {e.code}: {e.read().decode(errors='replace')[:400]}") from None
    istek(f"{G}/{pid}/video_reels", {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                     "description": aciklama, "access_token": tok})
    for _ in range(40):  # işlenmesini bekle (en fazla ~6-7 dk)
        d = istek(f"{G}/{vid}?" + q({"fields": "status,permalink_url", "access_token": tok}))
        st = d.get("status") or {}
        if (st.get("video_status") in ("ready", "published")) or (st.get("publishing_phase") or {}).get("status") == "complete":
            return "https://www.facebook.com" + d["permalink_url"] if (d.get("permalink_url") or "").startswith("/") else (d.get("permalink_url") or f"https://www.facebook.com/reel/{vid}")
        if st.get("video_status") == "error": raise RuntimeError(f"FB video hatası: {st}")
        time.sleep(10)
    return f"https://www.facebook.com/reel/{vid}"

def kendi_video(permalink):
    """Bu Reels paylas.py ile atıldıysa docs/<kimlik>/reel.mp4'nin Pages adresi (IG CDN adresi geçici ve FB reddedebiliyor)."""
    kod = (permalink or "").rstrip("/").rsplit("/", 1)[-1]
    if not kod: return None
    taban = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
    for f in (KOK / "docs").glob("*/paylasim.json"):
        try:
            d = json.load(open(f, encoding="utf-8"))
            if kod in str((d.get("linkler") or {}).get("reels") or "") and (f.parent / "reel.mp4").exists():
                return f"{taban}/{f.parent.name}/reel.mp4"
        except Exception: pass
    return None

def ortaklar(mid, tok):
    try:
        d = istek(f"{G}/{mid}/collaborators?" + q({"access_token": tok}))
        return [c.get("username") for c in d.get("data", []) if c.get("invite_status", "Accepted") in ("Accepted", "ACCEPTED", None)]
    except Exception:
        return []

def main():
    meta = os.environ.get("META_TOKEN", "")
    if not meta: raise SystemExit("META_TOKEN yok")
    kuru, baslangic = os.environ.get("KURU") == "1", os.environ.get("BASLANGIC") == "1"
    sadece = {x.strip() for x in os.environ.get("SADECE", "").split(",") if x.strip()}
    durum = json.load(open(DURUM, encoding="utf-8")) if DURUM.exists() else {"aktarilan": {}, "atlanan": {}}
    sayfalar = {s["name"]: s for s in istek(f"{G}/me/accounts?" + q({"fields": "id,name,access_token,instagram_business_account{id,username}",
                                                                     "access_token": meta})).get("data", [])}
    simdi = time.time(); rapor = []
    for sayfa in list(sayfalar.values()):
        iba = sayfa.get("instagram_business_account") or {}
        if iba.get("username") not in ESLEME: continue
        tok = sayfa["access_token"]
        medya = istek(f"{G}/{iba['id']}/media?" + q({"fields": "id,caption,timestamp,permalink,media_product_type,media_url",
                                                      "limit": 25, "access_token": tok})).get("data", [])
        for m in medya:
            if m.get("media_product_type") != "REELS": continue
            mid = m["id"]
            if mid in durum["aktarilan"]: continue
            yeniden = mid in durum.get("hatali", {})
            if sadece and mid not in sadece: continue
            if mid in durum["atlanan"] and mid not in sadece: continue  # elle istenirse atlanan da aktarılır
            yas = (simdi - calendar.timegm(time.strptime(m["timestamp"][:19], "%Y-%m-%dT%H:%M:%S"))) / 3600  # IG zamanı UTC
            hedef_adlar = [ESLEME[iba["username"]]] + [ESLEME[o] for o in ortaklar(mid, tok) if o in ESLEME and ESLEME[o] != ESLEME[iba["username"]]]
            kayit = {"hesap": iba["username"], "tarih": m["timestamp"][:16], "ig": m.get("permalink"), "baslik": (m.get("caption") or "").split("\n")[0][:80], "hedefler": hedef_adlar}
            if not sadece and yas < 1.0:
                continue  # 01.12: yeni Reels'e 1 saat dokunma; paylas.py ile gidenler bu sürede fb_ayna.json'a işlenir
            if baslangic or (not sadece and not yeniden and yas > YAS_SINIRI_SAAT):
                kayit["neden"] = "başlangıç" if baslangic else f"{int(yas)} saatlik, sınırdan eski"
                rapor.append(("ATLANDI", kayit))
                if not kuru: durum["atlanan"][mid] = kayit
                continue
            if kuru:
                rapor.append(("AKTARILACAKTI", kayit)); continue
            kendi = kendi_video(m.get("permalink", ""))
            if kendi: m["media_url"] = kendi  # paylas.py ile atılmış Reels: kalıcı GitHub Pages videosu
            if not m.get("media_url"):
                # Instagram, telifli (trend) müzik eklenmiş Reels'in videosunu API'ye vermiyor → aktarılamaz.
                kayit["neden"] = "telifli müzik: Instagram videoyu vermiyor (IG uygulamasında 'Facebook'ta paylaş' açık olmalı)"
                durum["atlanan"][mid] = kayit; rapor.append(("ATLANDI", kayit)); continue
            kayit["fb"] = {}
            for ad in hedef_adlar:
                if ad not in sayfalar: kayit["fb"][ad] = "sayfa sistem kullanıcısına bağlı değil"; continue
                try: kayit["fb"][ad] = reels_aktar(sayfalar[ad], m["media_url"], m.get("caption") or "")
                except Exception as e: kayit["fb"][ad] = "HATA: " + str(e)[:300]
            if all(str(v).startswith("HATA") or "bağlı değil" in str(v) for v in kayit["fb"].values()):
                durum.setdefault("hatali", {})[mid] = kayit; rapor.append(("HATA", kayit)); continue  # bir sonraki turda yeniden denenir
            durum["aktarilan"][mid] = kayit; durum["atlanan"].pop(mid, None); durum.get("hatali", {}).pop(mid, None)
            rapor.append(("AKTARILDI", kayit))
    for durum_adi, k in rapor: print(durum_adi, json.dumps(k, ensure_ascii=False))
    if not rapor: print("Yeni Reels yok")
    if not kuru:
        DURUM.parent.mkdir(exist_ok=True)
        json.dump(durum, open(DURUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if __name__ == "__main__":
    main()
