"""Gezio paylaşım: docs/<kimlik>/ altındaki slaytları Instagram (ortak gönderi), Facebook sayfası ve Threads'e paylaşır.
Girdi: JSON {"kimlik", "ig", "fb", "threads", "ortak": "geziotatil", "hedefler": ["instagram","facebook","threads"]}
Gizli ayarlar: META_TOKEN (sistem kullanıcısı), THREADS_TOKEN (isteğe bağlı), THREADS_TATIL_TOKEN (isteğe bağlı).
@geziobilet Threads gönderisi yayınlanınca, THREADS_TATIL_TOKEN varsa @geziotatil o gönderiyi otel slaytı (2.jpg)
ve otel metniyle alıntılar (Threads'te ortak gönderi olmadığı için; Yusuf'un kararı 28.11).
TATİL modu (kimlik "TATIL-" ile başlar ya da "hesap": "tatil"): biletten bağımsız @geziotatil postu. Instagram ve Facebook
"Gezio Tatil" sayfasından (bulunamazsa ASLA bilet sayfasına düşmez, hata yazar), Threads THREADS_TATIL_TOKEN ile, alıntı yok.
THREADS METNİ modu (kimlik "THR-" ile başlar): @geziotatil Threads'e sadece yazı (görselsiz) gönderi.
"THRB-" ile başlarsa aynı mod @geziobilet Threads'e (THREADS_TOKEN) gider."""
import json, os, sys, time, urllib.parse, urllib.request, pathlib
GEZIO_TATIL_FB = False   # Yusuf 08.12: Gezio Tatil Facebook sayfasına hiçbir şey gönderilmez; True yapılırsa eski düzen döner
TATIL_AKTIF = False   # Yusuf 07.12: @geziotatil beklemede; True yapılırsa eski düzen (tatil içerikleri @geziotatil + Gezio Tatil) döner
G = "https://graph.facebook.com/v23.0"
T = "https://graph.threads.net/v1.0"
KOK = pathlib.Path(__file__).parent

def istek(url, veri=None, yontem=None):
    data = urllib.parse.urlencode(veri).encode() if veri is not None else None
    req = urllib.request.Request(url, data=data, method=yontem or ("POST" if data else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        govde = e.read().decode(errors="replace")
        raise RuntimeError(f"{e.code} {govde[:600]}") from None

def gorseller(kimlik):
    klasor = KOK / "docs" / kimlik
    adet = len([f for f in klasor.glob("*.jpg") if f.stem.isdigit()])   # kapak.jpg slayt sayılmaz
    if adet < 4: raise RuntimeError(f"docs/{kimlik} altında 4 slayt yok ({adet} var)")
    taban = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
    return [f"{taban}/{kimlik}/{i}.jpg" for i in range(1, adet + 1)]

def bekle_hazir(url_tpl, token, alan="status_code", tamam="FINISHED", deneme=30):
    for _ in range(deneme):
        d = istek(url_tpl + ("&" if "?" in url_tpl else "?") + urllib.parse.urlencode({"fields": alan, "access_token": token}))
        if d.get(alan) == tamam: return
        if d.get(alan) == "ERROR":
            try: d = istek(url_tpl + ("&" if "?" in url_tpl else "?") + urllib.parse.urlencode({"fields": "status_code,status", "access_token": token}))
            except Exception: pass
            raise RuntimeError(f"konteyner hatası: {d}")
        time.sleep(5)
    raise RuntimeError("konteyner zamanında hazır olmadı")

def sayfa_bilgisi(meta, istenen=None, kesin=False):
    hesaplar = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "id,name,access_token,instagram_business_account{id,username}", "access_token": meta}))
    sayfalar = hesaplar.get("data", [])
    if not sayfalar: raise RuntimeError("Sistem kullanıcısına atanmış Facebook sayfası yok")
    istenen = istenen or os.environ.get("SAYFA_ADI", "Gezio Bilet")
    bulunan = next((s for s in sayfalar if s["name"] == istenen), None)
    if bulunan: return bulunan
    if kesin: raise RuntimeError(f'"{istenen}" Facebook sayfası sistem kullanıcısına bağlı değil (bağlı sayfalar: {", ".join(s["name"] for s in sayfalar)})')
    return sayfalar[0]

def threads_metin(token, metin):
    """Görselsiz, sadece yazı Threads gönderisi."""
    k = istek(f"{T}/me/threads", {"media_type": "TEXT", "text": metin[:500], "access_token": token})
    time.sleep(5)
    y = istek(f"{T}/me/threads_publish", {"creation_id": k["id"], "access_token": token})
    return istek(f"{T}/{y['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": token})).get("permalink")

def instagram(sayfa, resimler, metin, ortak):
    ig = (sayfa.get("instagram_business_account") or {}).get("id")
    if not ig: raise RuntimeError("Sayfaya bağlı Instagram hesabı bulunamadı")
    tok = sayfa["access_token"]
    cocuklar = []
    for u in resimler:
        # 02.12: karuselde video öğe (tatil kampanyası hareketli + müzikli kapak, kapak_video.mp4)
        oge = {"media_type": "VIDEO", "video_url": u} if u.endswith(".mp4") else {"image_url": u}
        c = istek(f"{G}/{ig}/media", {**oge, "is_carousel_item": "true", "access_token": tok})
        cocuklar.append(c["id"])
    for c in cocuklar: bekle_hazir(f"{G}/{c}", tok, deneme=60)
    veri = {"media_type": "CAROUSEL", "children": ",".join(cocuklar), "caption": metin, "access_token": tok}
    if ortak: veri["collaborators"] = json.dumps([ortak])
    try:
        ust = istek(f"{G}/{ig}/media", veri)
    except RuntimeError as e:
        if ortak:
            print("Ortak çalışan eklenemedi, ortaksız deneniyor:", e)
            veri.pop("collaborators"); ust = istek(f"{G}/{ig}/media", veri)
        else: raise
    bekle_hazir(f"{G}/{ust['id']}", tok)
    yayin = istek(f"{G}/{ig}/media_publish", {"creation_id": ust["id"], "access_token": tok})
    link = istek(f"{G}/{yayin['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": tok})).get("permalink")
    return link

def instagram_reel(sayfa, video_url, metin, ortak, kapak_url=None):
    """Aynı gönderinin Reels videosunu paylaşır. share_to_feed=true (30.11): Reels hem ana ızgarada hem takipçilerin
    akışında görünür; ızgaradan gizlemek takipçi erişimini ve profil ziyaretçisinin onu görmesini azaltıyor."""
    ig = (sayfa.get("instagram_business_account") or {}).get("id")
    tok = sayfa["access_token"]
    veri = {"media_type": "REELS", "video_url": video_url, "caption": metin, "share_to_feed": "true", "access_token": tok}
    if kapak_url: veri["cover_url"] = kapak_url   # Yusuf 30.11: her Reels'e aynı düzende minimal kapak (kapak.py)
    if ortak: veri["collaborators"] = json.dumps([ortak])
    try:
        k = istek(f"{G}/{ig}/media", veri)
    except RuntimeError as e:
        if not ortak: raise
        print("Reels ortak çalışan eklenemedi, ortaksız deneniyor:", e)
        veri.pop("collaborators"); k = istek(f"{G}/{ig}/media", veri)
    bekle_hazir(f"{G}/{k['id']}", tok, deneme=60)
    yayin = istek(f"{G}/{ig}/media_publish", {"creation_id": k["id"], "access_token": tok})
    link = istek(f"{G}/{yayin['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": tok})).get("permalink")
    fb_ayna_isaretle(yayin["id"], link)
    return link

def fb_ayna_isaretle(mid, link):
    """01.12: Bu Reels Facebook'a paylas.py ile zaten doğrudan gidiyor; FB Ayna'nın aynı Reels'i ikinci kez
    Facebook'a aktarmaması için docs/fb_ayna.json'da 'aktarilan' olarak işaretlenir."""
    try:
        yol = pathlib.Path(__file__).parent / "docs" / "fb_ayna.json"
        d = json.load(open(yol, encoding="utf-8")) if yol.exists() else {"aktarilan": {}, "atlanan": {}}
        d.setdefault("aktarilan", {})[str(mid)] = {"ig": link, "neden": "paylas.py Facebook'a doğrudan gönderdi"}
        json.dump(d, open(yol, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as e:
        print("fb_ayna işareti yazılamadı:", e)

def facebook(sayfa, resimler, metin):
    tok, pid = sayfa["access_token"], sayfa["id"]
    ekler = []
    for u in resimler:
        f = istek(f"{G}/{pid}/photos", {"url": u, "published": "false", "access_token": tok})
        ekler.append({"media_fbid": f["id"]})
    veri = {"message": metin, "access_token": tok}
    for i, e in enumerate(ekler): veri[f"attached_media[{i}]"] = json.dumps(e)
    g = istek(f"{G}/{pid}/feed", veri)
    return f"https://www.facebook.com/{g['id']}"

def fb_kapak(vid, tok, yol):
    """05.12: Facebook Reels'ine kapak (Instagram'daki cover_url ile aynı V8 kapak). Graph: POST /{video-id}/thumbnails
    (source dosyası, is_preferred=true). Hata ana paylaşımı etkilemez."""
    import uuid
    sinir = uuid.uuid4().hex
    govde = b"".join([
        f"--{sinir}\r\nContent-Disposition: form-data; name=\"access_token\"\r\n\r\n{tok}\r\n".encode(),
        f"--{sinir}\r\nContent-Disposition: form-data; name=\"is_preferred\"\r\n\r\ntrue\r\n".encode(),
        f"--{sinir}\r\nContent-Disposition: form-data; name=\"source\"; filename=\"kapak.jpg\"\r\nContent-Type: image/jpeg\r\n\r\n".encode(),
        pathlib.Path(yol).read_bytes(), f"\r\n--{sinir}--\r\n".encode()])
    req = urllib.request.Request(f"{G}/{vid}/thumbnails", data=govde, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={sinir}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"FB kapak {e.code} {e.read().decode(errors='replace')[:300]}") from None

def facebook_reel(sayfa, video_url, metin, kapak_yol=None):
    """Facebook sayfasına Reels (Yusuf 01.12: fırsat videosu Instagram, Facebook ve Threads'in hepsinde).
    Akış: video_reels start → rupload'a file_url ile yükleme → finish (PUBLISHED). Döner: reel linki."""
    tok, pid = sayfa["access_token"], sayfa["id"]
    bas = istek(f"{G}/{pid}/video_reels", {"upload_phase": "start", "access_token": tok})
    vid = bas["video_id"]
    req = urllib.request.Request(bas.get("upload_url") or f"https://rupload.facebook.com/video-upload/v23.0/{vid}", method="POST",
                                 headers={"Authorization": f"OAuth {tok}", "file_url": video_url})
    try:
        with urllib.request.urlopen(req, timeout=180) as r: json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"FB reel yükleme {e.code} {e.read().decode(errors='replace')[:400]}") from None
    istek(f"{G}/{pid}/video_reels", {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                                      "description": metin, "access_token": tok})
    for _ in range(40):   # yayına çıkana kadar bekle (hata varsa bildir)
        time.sleep(6)
        d = istek(f"{G}/{vid}?" + urllib.parse.urlencode({"fields": "status", "access_token": tok})).get("status", {})
        vs = d.get("video_status")
        if vs == "ready" or (d.get("publishing_phase") or {}).get("status") == "complete": break
        if vs == "error" or (d.get("processing_phase") or {}).get("status") == "error": raise RuntimeError(f"FB reel işlenemedi: {d}")
    if kapak_yol and pathlib.Path(kapak_yol).exists():
        try: fb_kapak(vid, tok, kapak_yol); print("FB Reels kapağı eklendi:", vid)
        except Exception as e: print("FB Reels kapağı eklenemedi (Reels yayında):", e)
    return f"https://www.facebook.com/reel/{vid}"

def threads(token, resimler, metin):
    cocuklar = []
    for u in resimler:
        oge = {"media_type": "VIDEO", "video_url": u} if u.endswith(".mp4") else {"media_type": "IMAGE", "image_url": u}
        c = istek(f"{T}/me/threads", {**oge, "is_carousel_item": "true", "access_token": token})
        cocuklar.append(c["id"])
    time.sleep(40 if any(u.endswith(".mp4") for u in resimler) else 10)
    ust = istek(f"{T}/me/threads", {"media_type": "CAROUSEL", "children": ",".join(cocuklar), "text": metin[:500], "access_token": token})
    time.sleep(10)
    y = istek(f"{T}/me/threads_publish", {"creation_id": ust["id"], "access_token": token})
    link = istek(f"{T}/{y['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": token})).get("permalink")
    return link, y["id"]

def tatil_metni(kimlik, uzun=False):
    """@geziotatil metni (Yusuf 01.12 13:38): uçuş bilgisi YOK; oteller + gezilecek yerler, bilet postuyla aynı düzen.
    uzun=True → Facebook Gezio Tatil (yer notlarıyla); False → Threads alıntısı (500 karakter sınırı).
    Döner: (metin, gezilecek yerler slaytının sırası) ya da yerler yoksa None."""
    try:
        V = json.load(open(KOK / "docs" / kimlik / "veri.json", encoding="utf-8"))
    except (OSError, ValueError):
        return None
    yerler = [y for y in V.get("yerler", []) if y.get("ad")][:6]
    if not yerler or not V.get("varisYa") or not V.get("varisDa"):
        return None
    sira = 1 + (1 if (V.get("otel") or {}).get("liste") else 0)
    O = V.get("otel") or {}; L = (O.get("liste") or [])[:5]
    bayrak = "".join(chr(0x1F1E6 + ord(c) - 97) for c in str(V.get("bayrak", "")).lower()[:2]) if V.get("bayrak") else ""
    S = [f"{V['varisYa']} birlikte gitmek istediğin kişiye gönder! {bayrak}❤️", ""]
    if O.get("enUcuz"): S += [f"{V['varisDa']} gecelik {O['enUcuz']} TL'den oteller, gezilecek yerler aşağıda 👇", ""]
    if L:
        ust = " · ".join(x for x in [O.get("tarihler", ""), f"{O.get('gece', 1)} gece", f"{O.get('kisi', 2)} kişi"] if x)
        S.append(f"🏨 Oteller · {ust}")
        for o in L:
            parca = [o.get("ad", ""), o.get("puan", ""), f"{o.get('fiyat', '')} TL" if o.get("fiyat") else ""]
            if uzun and o.get("kampanya"): parca.append(o["kampanya"])
            S.append("• " + " · ".join(x for x in parca if x))
        S.append("")
    S.append("🗺️ Gezilecek yerler")
    for y in yerler:
        not_ = " ".join((y.get("not") or "").split())
        S.append(f"• {y['ad']}" + (f": {not_}" if (not_ and uzun) else ""))
    son = ["", "🎬 Hepsi videoda", "🔗 Otel linkleri WhatsApp kanalımızda. Link biyoda.", "",
           "📌 Kaydet, gidince lazım olur!", "🔔 Her gün yeni fırsat: @geziotatil · @geziobilet"]
    if not uzun:
        son = ["", "🔗 Otel linkleri: whatsapp.com/channel/0029Vb9pbYo4Y9lvQ5vsdn3Q"]
        while len("\n".join(S + son)) > 500 and len(S) > 4: S.pop()   # Threads 500 sınırı: sondan yer at
    return "\n".join(S + son)[:(5000 if uzun else 500)], sira

def fb_tatil_metni(metin):
    """Threads alıntı metnini Facebook'a uyarlar: FB'de alıntı yok, 'alıntıda 👇' yerine bilet sayfasına yönlendirir."""
    for eski in (", detaylar alıntıda 👇", ", alıntıda 👇", " alıntıda 👇"):
        metin = metin.replace(eski, ". Bilet detayları Gezio Bilet sayfamızda ✈️")
    return metin

def facebook_tatil(meta, kimlik, resimler):
    """Bilet postunun @geziotatil karşılığı: Gezio Tatil Facebook sayfasına bilet slaytı + gezilecek yerler slaytı
    ve tatil metni. Ana paylaşımın sonucunu etkilemez. (link) döner; yerler yoksa None."""
    tm = tatil_metni(kimlik, uzun=True)
    if not tm: return None
    sayfa_t = sayfa_bilgisi(meta, "Gezio Tatil", kesin=True)
    gorsel = [resimler[0], resimler[min(tm[1], len(resimler) - 1)]]
    return facebook(sayfa_t, gorsel, fb_tatil_metni(tm[0]))

def threads_alinti(token, alinan_id, metin, resim_url, video_url=None):
    """@geziotatil hesabından, @geziobilet'in Threads gönderisini alıntılayan gönderi (görselli; Reels varsa videolu)."""
    veri = {"media_type": "VIDEO", "video_url": video_url} if video_url else {"media_type": "IMAGE", "image_url": resim_url}
    c = istek(f"{T}/me/threads", {**veri, "text": metin, "quote_post_id": alinan_id, "access_token": token})
    bekle_hazir(f"{T}/{c['id']}", token, alan="status", deneme=60 if video_url else 30)
    y = istek(f"{T}/me/threads_publish", {"creation_id": c["id"], "access_token": token})
    return istek(f"{T}/{y['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": token})).get("permalink")

def _imza(metin):
    """Gönderiyi tanımak için metnin ilk satırı (boşluk ve emojiden arındırılmış)."""
    satirlar = [x for x in (metin or "").strip().split("\n") if x.strip()]
    norm = lambda x: "".join(ch for ch in x.lower() if ch.isalnum())
    if satirlar and norm(satirlar[0]).startswith("bunubirliktegidece"): satirlar = satirlar[1:]   # Reels'lerin ortak ilk satırı
    return norm(satirlar[0])[:60] if satirlar else ""

def zaten_yayinda(platform, sayfa, threads_token, metin):
    """Son gönderilerde aynı ilk satırla başlayan gönderi var mı? (link, None) ya da hata fırlatır.
    Sonucu belirsiz kalan bir denemeden sonra aynı gönderiyi ikinci kez paylaşmamak için kullanılır."""
    imza = _imza(metin)
    if not imza:
        raise RuntimeError("metin boş, kontrol edilemedi")
    if platform == "instagram":
        ig = (sayfa.get("instagram_business_account") or {}).get("id"); tok = sayfa["access_token"]
        liste = istek(f"{G}/{ig}/media?" + urllib.parse.urlencode({"fields": "caption,permalink", "limit": 15, "access_token": tok})).get("data", [])
        bul = [(m.get("caption"), m.get("permalink")) for m in liste]
    elif platform == "facebook":
        tok, pid = sayfa["access_token"], sayfa["id"]
        liste = istek(f"{G}/{pid}/posts?" + urllib.parse.urlencode({"fields": "message,permalink_url", "limit": 15, "access_token": tok})).get("data", [])
        bul = [(m.get("message"), m.get("permalink_url")) for m in liste]
    elif platform == "threads":
        liste = istek(f"{T}/me/threads?" + urllib.parse.urlencode({"fields": "text,permalink", "limit": 15, "access_token": threads_token})).get("data", [])
        bul = [(m.get("text"), m.get("permalink")) for m in liste]
    else:
        raise RuntimeError("bilinmeyen platform")
    for metin2, link in bul:
        if _imza(metin2) == imza:
            return link or "yayında (link alınamadı)"
    return None

def sadece_tatil(kimlik, tekrar=False):
    """Daha önce paylaşılmış bir bilet postu için sadece @geziotatil alıntısını atar.
    Bilet Threads gönderisinin kimliği paylasim.json'daki linkten, @geziobilet'in son gönderileri taranarak bulunur."""
    hedef = KOK / "docs" / kimlik / "paylasim.json"
    sonuc = json.load(open(hedef, encoding="utf-8"))
    if sonuc.get("linkler", {}).get("threads_tatil") and not tekrar:
        print("Bu gönderinin alıntısı zaten atılmış:", sonuc["linkler"]["threads_tatil"]); return
    link = sonuc.get("linkler", {}).get("threads") or ""
    kod = link.rstrip("/").rsplit("/", 1)[-1]
    if not kod: raise RuntimeError("paylasim.json'da Threads linki yok")
    tt, ttt = os.environ.get("THREADS_TOKEN", ""), os.environ.get("THREADS_TATIL_TOKEN", "")
    liste = istek(f"{T}/me/threads?" + urllib.parse.urlencode({"fields": "id,permalink", "limit": 50, "access_token": tt}))
    bulunan = [g["id"] for g in liste.get("data", []) if (g.get("permalink") or "").rstrip("/").endswith("/" + kod)]
    if not bulunan: raise RuntimeError(f"Threads gönderisi bulunamadı: {link}")
    tm = tatil_metni(kimlik)
    if not tm: raise RuntimeError("gezilecek yerler yok, alıntı atılmadı")
    resimler = gorseller(kimlik)
    sonuc["linkler"]["threads_tatil"] = threads_alinti(ttt, bulunan[0], tm[0], resimler[min(tm[1], len(resimler) - 1)])
    sonuc.setdefault("hatalar", {}).pop("threads_tatil", None)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    json.dump(sonuc, open(hedef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def sadece_threads_metni(V):
    """THR- kimlikli günlük yazı @geziotatil, THRB- kimlikli @geziobilet Threads'e görselsiz gönderi. Aynı kimlik ikinci kez gönderilmez."""
    kimlik = V["kimlik"]; klasor = KOK / "docs" / kimlik; klasor.mkdir(parents=True, exist_ok=True)
    hedef = klasor / "paylasim.json"
    sonuc = {"kimlik": kimlik, "zaman": time.strftime("%d.%m.%Y %H:%M:%S"), "run": os.environ.get("GITHUB_RUN_ID", ""), "linkler": {}, "hatalar": {}}
    if hedef.exists():
        try:
            eski = json.load(open(hedef, encoding="utf-8"))
            if eski.get("linkler", {}).get("threads") and not V.get("tekrar"):
                print("Bu yazı zaten paylaşılmış:", eski["linkler"]["threads"]); return
        except Exception: pass
    ad = "THREADS_TOKEN" if kimlik.startswith("THRB-") else "THREADS_TATIL_TOKEN"
    tok = os.environ.get(ad, ""); metin = (V.get("threads") or V.get("ig") or "").strip()
    if not tok: sonuc["hatalar"]["threads"] = ad + " tanımlı değil"
    elif not metin: sonuc["hatalar"]["threads"] = "metin boş"
    elif V.get("kuru"): sonuc["kuru_deneme"] = True; sonuc["metin"] = metin
    else:
        try:
            link = zaten_yayinda("threads", None, tok, metin)
            sonuc["linkler"]["threads"] = link or threads_metin(tok, metin)
        except Exception as e: sonuc["hatalar"]["threads"] = str(e)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    if V.get("kuru"): return
    json.dump(sonuc, open(hedef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not sonuc["linkler"]: sys.exit(1)

def threads_video(token, video_url, metin):
    """Threads'e video gönderisi (Yusuf 01.12: Instagram'daki Reels'in aynısı Threads'te de; yazı kısa)."""
    c = istek(f"{T}/me/threads", {"media_type": "VIDEO", "video_url": video_url, "text": metin[:500], "access_token": token})
    for _ in range(40):
        time.sleep(6)
        d = istek(f"{T}/{c['id']}?" + urllib.parse.urlencode({"fields": "status,error_message", "access_token": token}))
        if d.get("status") == "FINISHED": break
        if d.get("status") in ("ERROR", "EXPIRED"): raise RuntimeError(f"Threads video: {d}")
    y = istek(f"{T}/me/threads_publish", {"creation_id": c["id"], "access_token": token})
    link = istek(f"{T}/{y['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": token})).get("permalink")
    return link, y["id"]

def karusel_metni(metin, kimlik):
    """Yusuf 13.12: V9 fırsat karuseli giderken açıklamadaki "videoda" satırı karusele uyar (kaydır, sayfalarda)."""
    try: j = json.load(open(KOK / "docs" / kimlik / "karusel.json", encoding="utf-8"))
    except (OSError, ValueError): return metin
    if j.get("tarz") != "karusel_v9" or not metin: return metin
    yeni = "👉 Kaydır: tarihler, uçuş, gezilecek yerler, oteller" + (" ve toplam maliyet" if j.get("toplam") else "") + " sayfalarda"
    return "\n".join(yeni if ("videoda" in sat.lower() and ("gezilecek" in sat.lower() or "otel" in sat.lower())) else sat for sat in metin.split("\n"))

def karusel_reels_hazir(kimlik):
    """Postun karusel tasarımlı Reels'i (karusel_reels.py) müzikli hazır mı? Hazırsa IG'de karusel yerine bu Reels gider."""
    b = KOK / "docs" / kimlik / "bilet_reel_pro.json"
    try: j = json.load(open(b, encoding="utf-8"))
    except (OSError, ValueError): return False
    # "kisa": yeni işleniş (kisa_reels.py, Yusuf 02.12 22:05) — aynı yerde, aynı şekilde Reels olarak gider
    return j.get("tarz") in ("karusel", "kisa", "v8") and bool(j.get("muzik")) and (KOK / "docs" / kimlik / "bilet_reel_pro.mp4").exists()

def bugun_firsat_reels_var(haric=""):
    """Bugün (İstanbul saati) bir bilet fırsatının Reels'i paylaşıldı mı? Günde 1 fırsat Reels'i kuralı için (Yusuf 30.11).
    paylasim.json'daki zamanlar UTC yazılır; +3 saatle İstanbul gününe çevrilir. TATIL- ve özet postları sayılmaz."""
    import datetime as _dt
    bugun = (_dt.datetime.utcnow() + _dt.timedelta(hours=3)).date()
    for pj in (KOK / "docs").glob("*/paylasim.json"):
        k = pj.parent.name
        if k == haric or k.startswith(("TATIL-", "OZET", "THR", "TEST", "SABIT", "REEL-")): continue
        try: d = json.load(open(pj, encoding="utf-8"))
        except (OSError, ValueError): continue
        if not (d.get("linkler") or {}).get("reels"): continue
        z = d.get("reels_zaman") or d.get("zaman") or ""
        try: t = _dt.datetime.strptime(z, "%d.%m.%Y %H:%M:%S") + _dt.timedelta(hours=3)
        except ValueError: continue
        if t.date() == bugun: return k
    return None

def gunun_reelsi_mi(V, kimlik):
    """Bilet postunun Reels'i gitsin mi? (Yusuf 30.11: günde 1 fırsat Reels'i; Ofis'te Yusuf seçer, seçmezse Claude'un önerisi.)
    V["reels"]: True/"evet" → Yusuf seçti, gider · False/"hayir" → gitmez · yoksa: hazırlığın önerisi (reels_bilet.oneri ya da
    puan ≥ 8; ikisi de yoksa ilk gelen) ve bugün henüz fırsat Reels'i çıkmadıysa gider."""
    sec = V.get("reels")
    if sec is True or str(sec).lower() in ("evet", "true", "1"): return True, "Yusuf seçti"
    if sec is False or str(sec).lower() in ("hayir", "hayır", "false", "0"): return False, "Yusuf istemedi"
    try: R = json.load(open(KOK / "docs" / kimlik / "veri.json", encoding="utf-8")).get("reels_bilet") or {}
    except (OSError, ValueError): R = {}
    if "oneri" in R or "puan" in R:
        try: oner = bool(R.get("oneri")) if "oneri" in R else float(R.get("puan") or 0) >= 8
        except (TypeError, ValueError): oner = False
        if not oner: return False, f"önerilmedi (puan {R.get('puan', '-')})"
    onceki = bugun_firsat_reels_var(kimlik)
    if onceki: return False, f"bugün fırsat Reels'i zaten çıktı ({onceki})"
    return True, "Claude önerisi"

def sadece_reels(V):
    """Sadece Reels paylaşır (karusel, Facebook, Threads yok): sonradan yeniden üretilen ya da ayrı zamanlanan Reels için.
    V: kimlik, ig (Reels açıklaması), dosya (varsayılan bilet_reel_pro.mp4), ortak (varsayılan geziotatil), kuru,
       hesap ("tatil" → @geziotatil'den, Gezio Tatil sayfası; ortak varsayılanı geziobilet).
    Aynı Reels iki kez gitmesin diye paylasim.json'da "reels" linki varsa paylaşmaz (tekrar=true ile zorlanır).
    Sonuç kimliğin paylasim.json'una "reels" linki olarak eklenir (istatistikteki tarz eşleşmesi buradan okur)."""
    kimlik = V["kimlik"]; dosya = V.get("dosya") or "bilet_reel_pro.mp4"
    hedef = KOK / "docs" / kimlik / "paylasim.json"
    try: onceki = json.load(open(hedef, encoding="utf-8"))
    except (OSError, ValueError): onceki = {"kimlik": kimlik, "linkler": {}, "hatalar": {}}
    onceki.setdefault("linkler", {}); onceki.setdefault("hatalar", {})
    ig_var = bool(onceki["linkler"].get("reels")) and not V.get("tekrar")
    if ig_var and all(onceki["linkler"].get(k) for k in (("facebook", "facebook_tatil") if GEZIO_TATIL_FB else ("facebook",))):
        print("Bu kimliğin Reels'i zaten paylaşılmış:", onceki["linkler"]["reels"]); return
    if not (KOK / "docs" / kimlik / dosya).exists(): raise SystemExit(f"docs/{kimlik}/{dosya} yok")
    gonder = "Bunu birlikte gideceğin kişiye gönder."
    metin = V["ig"] if V["ig"].lstrip().startswith(gonder) else f"{gonder}\n\n{V['ig']}"
    taban = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
    url = f"{taban}/{kimlik}/{dosya}"
    if V.get("kuru"):
        print(json.dumps({"kuru_deneme": True, "video": url, "metin": metin, "ortak": V.get("ortak", "geziotatil"),
                          "kapak": (KOK / "docs" / kimlik / "kapak.jpg").exists()}, ensure_ascii=False, indent=1)); return
    meta = os.environ.get("META_TOKEN", "")
    try:
        if ig_var: raise StopIteration   # Instagram'da zaten var: yalnız eksik Facebook sayfaları tamamlanır
        kp = f"{taban}/{kimlik}/kapak.jpg" if (KOK / "docs" / kimlik / "kapak.jpg").exists() and V.get("kapak", True) is not False else None
        # Yusuf 07.12: @geziotatil beklemede — tatil içerikleri de @geziobilet'ten, ortaksız (tatil hesabında sadece fırsat postları görünür)
        tatil = V.get("hesap") == "tatil" and TATIL_AKTIF
        sayfa = sayfa_bilgisi(meta, "Gezio Tatil", kesin=True) if tatil else sayfa_bilgisi(meta)
        ort_vars = "geziobilet" if tatil else ("" if V.get("hesap") == "tatil" else "geziotatil")
        link = instagram_reel(sayfa, url, metin, V.get("ortak", ort_vars) if TATIL_AKTIF else ort_vars, kp)
        onceki["linkler"]["reels"] = link; onceki["hatalar"].pop("reels", None); onceki["reels_zaman"] = time.strftime("%d.%m.%Y %H:%M:%S")
        print("Reels:", link)
    except StopIteration:
        print("Instagram'da zaten var:", onceki["linkler"]["reels"])
    except Exception as e:
        onceki["hatalar"]["reels"] = str(e); print("Reels hatası:", e)
    # Yusuf 05.12 22:27: içerik Reels'leri de Facebook'ta Reels olarak çıksın, iki sayfada da (fırsat postları gibi).
    # Instagram'a gittiyse; her sayfa için daha önce gönderilmediyse. Hata Instagram sonucunu bozmaz.
    if onceki["linkler"].get("reels") and V.get("facebook", True) is not False:
        kp_yol = KOK / "docs" / kimlik / "kapak.jpg"
        for anahtar, ad in (("facebook", None), ("facebook_tatil", "Gezio Tatil")):
            if onceki["linkler"].get(anahtar): continue
            if ad == "Gezio Tatil" and not GEZIO_TATIL_FB: continue   # Yusuf 08.12: Gezio Tatil FB durduruldu
            try:
                sf = sayfa_bilgisi(meta, ad, kesin=True) if ad else sayfa_bilgisi(meta)
                onceki["linkler"][anahtar] = facebook_reel(sf, url, metin, kp_yol if kp_yol.exists() else None)
                onceki["hatalar"].pop(anahtar, None); print("FB Reels", anahtar, onceki["linkler"][anahtar])
            except Exception as e:
                onceki["hatalar"][anahtar] = str(e); print("FB Reels hatası", anahtar, e)
    json.dump(onceki, open(hedef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not onceki["linkler"].get("reels"): sys.exit(1)

def main(yol):
    V = json.load(open(yol, encoding="utf-8"))
    if V.get("kontrol"):
        meta = os.environ.get("META_TOKEN", "")
        print("META_TOKEN tanımlı:", bool(meta), "| THREADS_TOKEN tanımlı:", bool(os.environ.get("THREADS_TOKEN")))
        hesaplar = istek(f"{G}/me/accounts?" + urllib.parse.urlencode({"fields": "id,name,instagram_business_account{id,username}", "access_token": meta}))
        for s in hesaplar.get("data", []):
            print("Sayfa:", s["name"], "| Instagram:", (s.get("instagram_business_account") or {}).get("username"))
        izin = istek(f"{G}/me/permissions?" + urllib.parse.urlencode({"access_token": meta}))
        print("İzinler:", [p["permission"] for p in izin.get("data", []) if p.get("status") == "granted"])
        for ad in ("THREADS_TOKEN", "THREADS_TATIL_TOKEN"):
            tt = os.environ.get(ad, "")
            if not tt:
                print(ad, "tanımlı değil"); continue
            try:
                th = istek("https://graph.threads.net/v1.0/me?" + urllib.parse.urlencode({"fields": "id,username", "access_token": tt}))
                print(ad, "→ Threads hesabı:", th.get("username"))
            except Exception as e:
                print(ad, "→ Threads hatası:", str(e)[:300])
        if V.get("kimlik"):
            tm = tatil_metni(V["kimlik"])
            print("Tatil alıntı önizleme (slayt " + (str(tm[1] + 1) if tm else "-") + "):\n" + (tm[0] if tm else "yerler yok, alıntı atılmaz"))
        return
    if V.get("sadece_tatil"):
        print("Threads kapalı (Yusuf 04.12): @geziotatil alıntısı gönderilmedi."); return
    if V.get("sadece_reels"):
        return sadece_reels(V)
    kimlik = V["kimlik"]; hedefler = [h for h in (V.get("hedefler") or ["instagram", "facebook"]) if h != "threads"]   # Yusuf 04.12 23:22: Threads TÜM hesaplarda kapalı
    if kimlik.startswith("THR-") or kimlik.startswith("THRB-"):
        print("Threads kapalı (Yusuf 04.12): gönderilmedi."); return
    tatil_icerik = kimlik.startswith("TATIL-") or V.get("hesap") == "tatil"
    tatil = tatil_icerik and TATIL_AKTIF   # Yusuf 07.12: @geziotatil beklemede → tatil postları @geziobilet + Gezio Bilet FB'den
    kaynak = kimlik
    if kimlik.endswith("-K"):
        # Yusuf 14.12: "Karuselini de zamanla" — aynı fırsatın ikinci postu, yalnız Instagram'a V9 karusel (etkileşim ölçümü).
        # Slaytlar asıl postun klasöründen (docs/<kimlik>/1..N.jpg, yayında); sonuç docs/<kimlik>-K/paylasim.json'a yazılır.
        kaynak = kimlik[:-2]; V["reels"] = False; V["ig_bicim"] = "karusel"
        hedefler = [h for h in hedefler if h == "instagram"] or ["instagram"]
        (KOK / "docs" / kimlik).mkdir(parents=True, exist_ok=True)
    resimler = gorseller(kaynak if not any(f.stem.isdigit() for f in (KOK / "docs" / kimlik).glob("*.jpg")) else kimlik)
    # Yusuf 02.12: tatil kampanyası IG ve Threads'te karusel, 1. öğe hareketli + müzikli kapak (kampanya_kapak.py).
    # Facebook görselli kalır (1.jpg aynı tasarımın ilk karesi). Kapak videosu varken ayrı gezi Reels'i gitmez ("reels": true ile gider).
    kapak_video = tatil_icerik and (KOK / "docs" / kimlik / "kapak_video.mp4").exists() and V.get("kapak_video", True) is not False
    ogeler = ([f"{os.environ.get('PAGES_URL', 'https://yusufnoon.github.io/gezio-gorsel')}/{kimlik}/kapak_video.mp4"] + resimler[1:]) if kapak_video else resimler
    sonuc = {"kimlik": kimlik, "zaman": time.strftime("%d.%m.%Y %H:%M:%S"), "run": os.environ.get("GITHUB_RUN_ID", ""),
             "linkler": {}, "hatalar": {}, "zaten_yayindaydi": []}
    kuru = bool(V.get("kuru"))          # kuru deneme: hiçbir şey paylaşmaz, sadece ne yapılacağını yazar
    tekrar = bool(V.get("tekrar")) or kuru
    meta = os.environ.get("META_TOKEN", "")
    sayfa = None
    if meta and ({"instagram", "facebook"} & set(hedefler)):
        try: sayfa = sayfa_bilgisi(meta, "Gezio Tatil", kesin=True) if tatil else sayfa_bilgisi(meta)
        except Exception as e: sonuc["hatalar"]["meta"] = str(e)
    tt = os.environ.get("THREADS_TATIL_TOKEN" if tatil else "THREADS_TOKEN", "")
    ortak = V.get("ortak", "" if tatil else "geziotatil") if TATIL_AKTIF else ("" if tatil_icerik else "geziotatil")
    metinler = {"instagram": V["ig"], "facebook": V.get("fb") or V["ig"], "threads": V.get("threads") or V["ig"]}
    if tekrar:
        # Önceki denemenin sonucu belirsizse: her kanalda gönderi zaten yayında mı? Yayındaysa gönderme.
        # Kontrol yapılamazsa da gönderme (çift paylaşım riski yerine hata yaz).
        for h in list(hedefler):
            try:
                if h in ("instagram", "facebook") and not sayfa: raise RuntimeError("Meta sayfa bilgisi yok")
                if h == "threads" and not tt: raise RuntimeError("THREADS_TOKEN yok")
                link = zaten_yayinda(h, sayfa, tt, metinler[h])
            except Exception as e:
                sonuc["hatalar"][h] = f"yayında olup olmadığı kontrol edilemedi, gönderilmedi: {str(e)[:200]}"
                hedefler.remove(h); continue
            if link:
                sonuc["linkler"][h] = link; sonuc["zaten_yayindaydi"].append(h); hedefler.remove(h)
    if kuru:
        sonuc["kuru_deneme"] = True
        sonuc["gonderilecekti"] = hedefler
        sonuc["ig_ogeler"] = ogeler
        sonuc["ig_bicim"] = "reels" if (not tatil and V.get("tip") != "ozet" and V.get("ig_bicim") != "karusel" and V.get("reels") is not False and karusel_reels_hazir(kimlik)) else "karusel"
        if "threads" in hedefler and os.environ.get("THREADS_TATIL_TOKEN"):
            sonuc["tatil_alinti_metni"] = (tatil_metni(kimlik) or [None])[0]
        if "facebook" in hedefler and not tatil:
            tm = tatil_metni(kimlik)
            sonuc["facebook_tatil_metni"] = fb_tatil_metni(tm[0]) if tm else None
        print(json.dumps(sonuc, ensure_ascii=False, indent=1))
        return
    # Yusuf 01.12: takipçi artana kadar Instagram'da bilet fırsatları karusel yerine Reels olarak gider (karuselle aynı tasarım,
    # karusel_reels.py). Facebook karusel kalır, Threads'e aynı video gider. Özet ve @geziotatil postları değişmez.
    # V["ig_bicim"] = "karusel" ile tek post için eski düzen seçilir. Reels gönderilemezse IG'ye karusel atılır (post kaybolmaz).
    ig_reels = (not tatil and V.get("tip") != "ozet" and V.get("ig_bicim") != "karusel" and V.get("reels") is not False
               and karusel_reels_hazir(kimlik))   # Ofis'te "Bu postu karusel at" → K'de "reels": false
    taban_ = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
    if "instagram" in hedefler and ig_reels and sayfa:
        gonder = "Bunu birlikte gideceğin kişiye gönder."
        reel_metin = V["ig"] if ("gönder" in V["ig"].lstrip().split("\n")[0].lower()) else f"{gonder}\n\n{V['ig']}"
        try:
            kp = f"{taban_}/{kimlik}/kapak.jpg" if (KOK / "docs" / kimlik / "kapak.jpg").exists() else None
            l = instagram_reel(sayfa, f"{taban_}/{kimlik}/bilet_reel_pro.mp4", reel_metin, ortak, kp)
            sonuc["linkler"]["reels"] = sonuc["linkler"]["instagram"] = l; sonuc["ig_bicim"] = "reels"
            sonuc["reels_zaman"] = time.strftime("%d.%m.%Y %H:%M:%S")
        except Exception as e:
            sonuc["hatalar"]["reels"] = str(e); print("Reels gönderilemedi, IG'ye karusel atılıyor:", e)
    if "instagram" in hedefler and not sonuc["linkler"].get("instagram"):
        try: sonuc["linkler"]["instagram"] = instagram(sayfa, ogeler, karusel_metni(V["ig"], kaynak), ortak) if sayfa else None
        except Exception as e:
            if not kapak_video: sonuc["hatalar"]["instagram"] = str(e)
            else:   # video öğe olmazsa post kaybolmasın: görsel karusel
                print("Videolu karusel olmadı, görsellerle deneniyor:", e); sonuc["hatalar"]["instagram_video"] = str(e)
                try: sonuc["linkler"]["instagram"] = instagram(sayfa, resimler, karusel_metni(V["ig"], kaynak), ortak)
                except Exception as e2: sonuc["hatalar"]["instagram"] = str(e2)
    # Reels: müzikli kalkış panosu Reels'i (bilet_reel_pro.mp4) varsa Paylaş ile birlikte otomatik gider ("reels": false ile kapatılır).
    # Müziksizse otomatik gitmez (Yusuf telefondan trend müzikle elle atar). Eski reel.mp4 sadece "reels": true ile.
    pro, pro_bilgi = KOK / "docs" / kimlik / "bilet_reel_pro.mp4", KOK / "docs" / kimlik / "bilet_reel_pro.json"
    try: pro_muzik = json.load(open(pro_bilgi, encoding="utf-8")).get("muzik") if pro_bilgi.exists() else None
    except ValueError: pro_muzik = None
    if tatil:   # @geziotatil'in kendi postu: otel_reels.py'nin gezi Reels'i (Yusuf 30.11: gezi Reels'i otomatik, tatil postlarıyla)
        pro, pro_bilgi = KOK / "docs" / kimlik / "gezi_reel_pro.mp4", KOK / "docs" / kimlik / "gezi_reel_pro.json"
        try: pro_muzik = json.load(open(pro_bilgi, encoding="utf-8")).get("muzik") if pro_bilgi.exists() else None
        except ValueError: pro_muzik = None
    if tatil: gitsin, neden = (V.get("reels") is True) if kapak_video else (V.get("reels", True) is not False), ""
    elif ig_reels: gitsin, neden = False, "IG'ye ana post olarak Reels gitti"
    else: gitsin, neden = gunun_reelsi_mi(V, kimlik)
    if not gitsin and not ig_reels: sonuc["reels_notu"] = "Reels gönderilmedi: " + neden
    reel_ad = pro.name if (pro.exists() and pro_muzik and gitsin) else None
    if "instagram" in hedefler and reel_ad and sayfa:
        taban = os.environ.get("PAGES_URL", "https://yusufnoon.github.io/gezio-gorsel")
        # Açıklamanın ilk satırı gönderme çağrısı (Yusuf 30.11): Instagram'ın yeni kişilere dağıtmada en çok baktığı sinyal DM ile gönderilme.
        gonder = "Bunu birlikte gideceğin kişiye gönder."
        reel_metin = V["ig"] if ("gönder" in V["ig"].lstrip().split("\n")[0].lower()) else f"{gonder}\n\n{V['ig']}"
        try:
            kp = f"{taban}/{kimlik}/kapak.jpg" if (KOK / "docs" / kimlik / "kapak.jpg").exists() else None
            sonuc["linkler"]["reels"] = instagram_reel(sayfa, f"{taban}/{kimlik}/{reel_ad}", reel_metin, ortak, kp)
            if not tatil: sonuc["reels_notu"] = "Günün Reels'i: " + neden
        except Exception as e: sonuc["hatalar"]["reels"] = str(e)
    video_url = f"{taban_}/{kimlik}/bilet_reel_pro.mp4" if ig_reels else None
    if "facebook" in hedefler:
        # Yusuf 01.12: Facebook'a da aynı Reels gider; olmazsa eski usul karusel (post kaybolmaz)
        if video_url and sayfa:
            try: sonuc["linkler"]["facebook"] = facebook_reel(sayfa, video_url, V.get("fb") or V["ig"], KOK / "docs" / kimlik / "kapak.jpg"); sonuc["fb_bicim"] = "reels"
            except Exception as e: sonuc["hatalar"]["facebook_reel"] = str(e); print("FB Reels olmadı, karusel atılıyor:", e)
        if not sonuc["linkler"].get("facebook"):
            try: sonuc["linkler"]["facebook"] = facebook(sayfa, resimler, karusel_metni(V.get("fb") or V["ig"], kimlik)) if sayfa else None
            except Exception as e: sonuc["hatalar"]["facebook"] = str(e)
        if GEZIO_TATIL_FB and not tatil_icerik and meta and sonuc["linkler"].get("facebook"):   # Yusuf 08.12: Gezio Tatil FB durduruldu
            # @geziotatil'de yapılan Gezio Tatil Facebook'ta da olsun (Yusuf 29.11). Hata ana paylaşımı etkilemez.
            try:
                l = None
                tm_ = tatil_metni(kimlik, uzun=True) if video_url else None
                if tm_:   # Reels varsa Gezio Tatil sayfasına da aynı video, tatil metniyle
                    try: l = facebook_reel(sayfa_bilgisi(meta, "Gezio Tatil", kesin=True), video_url, fb_tatil_metni(tm_[0]), KOK / "docs" / kimlik / "kapak.jpg")
                    except Exception as e: print("Gezio Tatil FB Reels olmadı, görselli post:", e)
                l = l or facebook_tatil(meta, kimlik, resimler)
                if l: sonuc["linkler"]["facebook_tatil"] = l
                else: sonuc["hatalar"]["facebook_tatil"] = "gezilecek yerler yok, atılmadı"
            except Exception as e: sonuc["hatalar"]["facebook_tatil"] = str(e)
    if "threads" in hedefler:
        if tt:
            threads_id = None
            try:
                if ig_reels:   # Threads'e de aynı video (yazı kısa: hazırlık "threads" alanını kısa yazar)
                    sonuc["linkler"]["threads"], threads_id = threads_video(tt, f"{taban_}/{kimlik}/bilet_reel_pro.mp4", V.get("threads") or V["ig"])
                else:
                    try: sonuc["linkler"]["threads"], threads_id = threads(tt, ogeler, karusel_metni(V.get("threads") or V["ig"], kimlik))
                    except Exception as e:
                        if not kapak_video: raise
                        print("Threads videolu karusel olmadı, görsellerle:", e)
                        sonuc["linkler"]["threads"], threads_id = threads(tt, resimler, karusel_metni(V.get("threads") or V["ig"], kimlik))
            except Exception as e: sonuc["hatalar"]["threads"] = str(e)
            ttt = "" if tatil else os.environ.get("THREADS_TATIL_TOKEN", "")
            if threads_id and ttt:
                # @geziotatil alıntısı ana paylaşımın sonucunu etkilemez; hata olursa sadece not düşülür.
                try:
                    tm = tatil_metni(kimlik)  # (metin, gezilecek yerler slaytının sırası)
                    if tm:
                        sonuc["linkler"]["threads_tatil"] = threads_alinti(ttt, threads_id, tm[0], resimler[min(tm[1], len(resimler) - 1)], video_url)
                    else:
                        sonuc["hatalar"]["threads_tatil"] = "gezilecek yerler yok, alıntı atılmadı"
                except Exception as e: sonuc["hatalar"]["threads_tatil"] = str(e)
        else: sonuc["hatalar"]["threads"] = ("THREADS_TATIL_TOKEN" if tatil else "THREADS_TOKEN") + " tanımlı değil"
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
    hedef = KOK / "docs" / kimlik / "paylasim.json"
    json.dump(sonuc, open(hedef, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not sonuc["linkler"] or not any(sonuc["linkler"].values()): sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1])
