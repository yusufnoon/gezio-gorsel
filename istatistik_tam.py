"""Gezio tam istatistik (elle çalıştırılır): sistem kullanıcısının eriştiği bütün Instagram hesaplarının
(@geziobilet, @geziotatil) bütün post ve Reels'leri için erişim, görüntüleme, etkileşim; hesap düzeyinde
takipçi sayısı ve takip eden / etmeyen erişim kırılımı; varsa iki Threads hesabının gönderi istatistikleri.
Çıktı: docs/istatistik_tam.json. Mevcut haftalık istatistik.py'ye dokunmaz.
Gizli ayarlar: META_TOKEN, THREADS_TOKEN (isteğe bağlı), THREADS_TATIL_TOKEN (isteğe bağlı)."""
import json, os, time, urllib.parse, pathlib
from paylas import G, T, istek

KOK = pathlib.Path(__file__).parent
POST_M = ["reach", "views", "likes", "comments", "saved", "shares", "total_interactions", "follows", "profile_visits"]
REEL_M = ["reach", "views", "likes", "comments", "saved", "shares", "total_interactions",
          "ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "reels_skip_rate", "reposts", "follows", "profile_visits"]   # 05.12: geçme (ilk 3 sn) oranı
STORY_M = ["reach", "views", "replies", "shares", "total_interactions"]
THREADS_M = ["views", "likes", "replies", "reposts", "quotes", "shares"]

def q(d): return urllib.parse.urlencode(d)

def deger(x):
    if "total_value" in x: return x["total_value"].get("value")
    return (x.get("values") or [{}])[0].get("value")

def metrikler(url_tab, liste, tok, ek=None):
    """Önce hepsini birlikte ister; hata olursa tek tek (desteklenmeyen metrik diğerlerini bozmasın)."""
    out, hatalar = {}, {}
    try:
        d = istek(f"{url_tab}/insights?" + q({"metric": ",".join(liste), "access_token": tok, **(ek or {})}))
        for x in d.get("data", []): out[x["name"]] = deger(x)
        return out, hatalar
    except Exception:
        pass
    for m in liste:
        try:
            d = istek(f"{url_tab}/insights?" + q({"metric": m, "access_token": tok, **(ek or {})}))
            for x in d.get("data", []): out[x["name"]] = deger(x)
        except Exception as e:
            hatalar[m] = str(e)[:160]
    return out, hatalar

def tum_medya(ig, tok):
    url = f"{G}/{ig}/media?" + q({"fields": "id,caption,timestamp,permalink,media_type,media_product_type,like_count,comments_count",
                                  "limit": 50, "access_token": tok})
    medya = []
    while url and len(medya) < 500:
        d = istek(url); medya += d.get("data", []); url = (d.get("paging") or {}).get("next")
    return medya

def hesap_ozet(ig, tok):
    o = {}
    try: o.update(istek(f"{G}/{ig}?" + q({"fields": "username,name,biography,website,profile_picture_url,followers_count,follows_count,media_count", "access_token": tok})))
    except Exception as e: o["hata"] = str(e)[:200]
    simdi = int(time.time())
    # Son 28 gün (API en fazla 30 gün aralık kabul eder)
    pen = {"period": "day", "metric_type": "total_value", "since": simdi - 28 * 86400, "until": simdi}
    for ad, ek in [("erisim_takip_kirilimi", {"breakdown": "follow_type"}), ("toplam", {})]:
        try:
            met = "reach,views" if ek else "reach,views,accounts_engaged,total_interactions,likes,comments,saves,shares,follows_and_unfollows,profile_links_taps"
            if ad == "toplam":
                r, h = metrikler(f"{G}/{ig}", met.split(","), tok, pen)
                o["son28gun"] = r
                if h: o["son28gun_hatalar"] = h
            else:
                for m in met.split(","):
                    d = istek(f"{G}/{ig}/insights?" + q({"metric": m, "access_token": tok, **pen, **ek}))
                    for x in d.get("data", []):
                        kir = {}
                        for b in (x.get("total_value") or {}).get("breakdowns", []):
                            for r_ in b.get("results", []): kir["/".join(r_.get("dimension_values", []))] = r_.get("value")
                        o.setdefault(ad, {})[m] = kir
        except Exception as e:
            o[ad + "_hata"] = str(e)[:200]
    # 06.12: takipçi demografisi (şehir/ülke/yaş-cinsiyet) — Instagram 100 takipçiden sonra verir
    for kir in ["city", "country", "age", "gender"]:
        try:
            d = istek(f"{G}/{ig}/insights?" + q({"metric": "follower_demographics", "period": "lifetime", "metric_type": "total_value", "breakdown": kir, "access_token": tok}))
            sonuc_ = {}
            for x in d.get("data", []):
                for bb in (x.get("total_value") or {}).get("breakdowns", []):
                    for r_ in bb.get("results", []): sonuc_["/".join(r_.get("dimension_values", []))] = r_.get("value")
            o.setdefault("takipci_demografi", {})[kir] = sonuc_
        except Exception as e:
            o.setdefault("takipci_demografi_hata", {})[kir] = str(e)[:160]
    # Günlük takipçi artışı
    try:
        d = istek(f"{G}/{ig}/insights?" + q({"metric": "follower_count", "period": "day", "since": simdi - 28 * 86400, "until": simdi, "access_token": tok}))
        o["gunluk_yeni_takipci"] = {v["end_time"][:10]: v["value"] for x in d.get("data", []) for v in x.get("values", [])}
    except Exception as e:
        o["gunluk_yeni_takipci_hata"] = str(e)[:200]
    return o

def reels_tarzlari():
    """Otomatik bilet Reels'lerinin tarzı (merak / fiyat), Reels linkine göre: iki tarzın karşılaştırması için (Yusuf 30.11)."""
    harita = {}
    for pj in (KOK / "docs").glob("*/paylasim.json"):
        try:
            link = (json.load(open(pj, encoding="utf-8")).get("linkler") or {}).get("reels")
            bj = next((pj.parent / f for f in ("ozel_reel.json", "gezi_reel_pro.json") if (pj.parent / f).exists()), pj.parent / "bilet_reel_pro.json")
            tarz = json.load(open(bj, encoding="utf-8")).get("tarz")
        except (OSError, ValueError): continue
        if link and tarz: harita[link.rstrip("/").split("/")[-1]] = (tarz, pj.parent.name)
    return harita

def instagram_hesaplar(meta):
    tarzlar = reels_tarzlari()
    hesaplar = istek(f"{G}/me/accounts?" + q({"fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": meta}))
    sonuc = []
    for s in hesaplar.get("data", []):
        iba = s.get("instagram_business_account") or {}
        if not iba.get("id"): continue
        tok, ig = s["access_token"], iba["id"]
        print("Hesap:", iba.get("username"), "| sayfa:", s["name"])
        h = {"hesap": iba.get("username"), "sayfa": s["name"], "ozet": hesap_ozet(ig, tok), "medya": []}
        for m in tum_medya(ig, tok):
            tur = m.get("media_product_type") or m.get("media_type")
            liste = REEL_M if tur == "REELS" else STORY_M if tur == "STORY" else POST_M
            ins, hat = metrikler(f"{G}/{m['id']}", liste, tok)
            r = {"id": m["id"], "tarih": m.get("timestamp", "")[:16].replace("T", " "), "tur": tur, "medya_tipi": m.get("media_type"),
                 "link": m.get("permalink", ""), "baslik": (m.get("caption") or "").split("\n")[0][:100],
                 "likes_alan": m.get("like_count"), "comments_alan": m.get("comments_count"), **ins}
            kod = r["link"].rstrip("/").split("/")[-1]
            if kod in tarzlar: r["reels_tarz"], r["kimlik"] = tarzlar[kod]
            if tur == "REELS" and r.get("reach"):
                r["gonderilme_orani"] = round(100 * (r.get("shares") or 0) / r["reach"], 2)   # sends per reach, %
                r["kaydetme_orani"] = round(100 * (r.get("saved") or 0) / r["reach"], 2)
            if hat: r["metrik_hatalari"] = hat
            h["medya"].append(r)
        print(" ", len(h["medya"]), "medya")
        sonuc.append(h)
    return sonuc

def threads_hesap(tok, etiket):
    o = {"etiket": etiket, "gonderiler": []}
    try:
        me = istek(f"{T}/me?" + q({"fields": "id,username", "access_token": tok})); o["hesap"] = me.get("username")
        url = f"{T}/me/threads?" + q({"fields": "id,text,timestamp,permalink,media_type,is_quote_post", "limit": 50, "access_token": tok})
        sayac = 0
        while url and sayac < 300:
            d = istek(url)
            for g in d.get("data", []):
                sayac += 1
                r = {"id": g["id"], "tarih": g.get("timestamp", "")[:16].replace("T", " "), "link": g.get("permalink"),
                     "baslik": (g.get("text") or "").split("\n")[0][:100], "alinti": g.get("is_quote_post")}
                try:
                    ins = istek(f"{T}/{g['id']}/insights?" + q({"metric": ",".join(THREADS_M), "access_token": tok}))
                    for x in ins.get("data", []): r[x["name"]] = deger(x)
                except Exception as e: r["hata"] = str(e)[:160]
                o["gonderiler"].append(r)
            url = (d.get("paging") or {}).get("next")
        try:
            ins = istek(f"{T}/me/threads_insights?" + q({"metric": "followers_count", "access_token": tok}))
            o["takipci"] = {x["name"]: deger(x) for x in ins.get("data", [])}.get("followers_count")
        except Exception as e: o["takipci_hata"] = str(e)[:160]
    except Exception as e:
        o["hata"] = str(e)[:200]
    print("Threads", etiket, o.get("hesap"), len(o["gonderiler"]), "gönderi")
    return o

def main():
    meta = os.environ.get("META_TOKEN", "")
    if not meta: raise SystemExit("META_TOKEN yok")
    cikti = {"guncelleme": time.strftime("%d.%m.%Y %H:%M"), "instagram": instagram_hesaplar(meta), "threads": []}
    for ad, et in (("THREADS_TOKEN", "bilet"), ("THREADS_TATIL_TOKEN", "tatil")):
        if os.environ.get(ad): cikti["threads"].append(threads_hesap(os.environ[ad], et))
    (KOK / "docs").mkdir(exist_ok=True)
    json.dump(cikti, open(KOK / "docs" / "istatistik_tam.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # Günlük kayıt: her gün ayrı dosya (aynı gün tekrar çalışırsa üstüne yazar). 12.12 değerlendirmesi bunlardan yapılır.
    gun = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 3 * 3600))  # Türkiye günü
    (KOK / "docs" / "istatistik_gunluk").mkdir(exist_ok=True)
    json.dump(cikti, open(KOK / "docs" / "istatistik_gunluk" / f"{gun}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Yazıldı: docs/istatistik_tam.json ve docs/istatistik_gunluk/" + gun + ".json")

if __name__ == "__main__":
    main()
