"""GEZİO FIRSAT REELS'İ — STANDART (V8). Yusuf 03.12 18:35: "Hepsi artık böyle çıkacak. Direkt kural."
Kuala Lumpur prototipinde (03.12, sürüm V8) oturtulan dil; bilet ve tatil içeriklerinde aynı kimlik kullanılır.

AKIŞ (müzik vuruşuna oturur, 1 vuruş = 0,4644 sn, toplam ~22 sn, sonda ilk kareye yumuşak dönüş):
 1) Fırsat (8 vuruş ≈ 4 sn; Yusuf 05.12): TEK imza çekim (şehrin simgesi), sahne boyu yavaş yakınlaşma. Üstte kanca (Bricolage, 2 satır:
    beyaz + turuncu). Cam kart: bayrak + ŞEHİR, sağ üstte konum ikonu + ülke · "<Ay> ortalaması ~X TL" (üstü çizili, varsa) ·
    büyük turuncu fiyat (TL / TL'den) · rota kodu · TEK YÖN/GİDİŞ-DÖNÜŞ · AKTARMASIZ (yeşil) / N AKTARMALI · tarih · vize.
    Kartın altında "Fiyatlar <gün>'da kontrol edildi" hapı (yeşil onay). Havayolu yazılmaz (açıklamada).
 2) Perdeli cam (3 vuruş): açık kabin duvarı, "Oraya gittiğinde / seni ne bekliyor?" (lacivert + turuncu), perde kapalı gelir,
    yukarı çekilir, cam büyüyüp ilk yere girer (aynı çekim kesintisiz devam eder). Perde sesi.
 3) Yerler (5 × 4 vuruş ≈ 1,9 sn; doğrulanmış video azsa 3–4 yer — o zaman gönder bildirimi çıkmaz, takip çıkar): tam ekran gerçek çekim, sol altta konum ikonu + ad (yalnız doğrulanmış yer adı).
    Gezio bildirimleri (aynı kutu ailesi, yarı saydam koyu cam): 2. yerde takip ("Ucuz rotaları biz buluruz, / sen takip
    etmeyi unutma!"), 3. yerin ilk yarısında gider; 4. yerde gönder ("Beraber gitmek istediğin / arkadaşına gönder.").
 4) Konaklama (8 vuruş): "Peki burada / konaklama ne kadar?" · bölge · varış geceleri · iki cam kart (Ekonomik seçim, Kaliteli
    seçim: ad, puan, fiyat, "1 gece · 2 kişi") · yalnız @geziotatil imzası. Otel fotoğrafı yok (lisanslı kaynak onayı bekleniyor).
 5) Son (7 vuruş): iki logo yan yana · "Gitmek istediğin şehri yorumlara yaz, / en ucuzunu bulup senin için paylaşalım!" ·
    yeşil WhatsApp şeridi.
Ses: Gezio zili (ses logosu) 0. sn; müzik 2 vuruş sonra vuruşla girer; perde sesi.
Güvenli alan: yazılar x 90–940, y 230–1480 (Reels arayüzü üstte ~220, altta ~420 px, sağda butonlar).

Girdi: sablon/v8_plan/<kimlik>.json ya da docs/<kimlik>/veri.json içindeki "v8" alanı (bkz. sablon/v8_plan/ORNEK.md). Görüntüler: Pexels (ücretsiz, atıf gerekmez) / Pixabay.
Yerel kaynak klasörü (isteğe bağlı): V8_KAYNAK=<klasör> içinde <id>.mp4 varsa indirilmez.
Çıktı: docs/<kimlik>/bilet_reel_pro.mp4 (+ .json tarz "v8") ve kapak.jpg. Kullanım: python firsat_v8.py <kimlik>"""
import sys, os, json, math, subprocess, pathlib, urllib.request
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

KOK = pathlib.Path(__file__).resolve().parent
S_ = KOK / 'sablon'
W, H, FPS = 1080, 1920, 30
KANCA_MAX = 24   # 05.12 Yusuf: ilk ekran başlığı daha kısa; satır başına en fazla 24 karakter (2–4 kelime)
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}
BEYAZ, ALTIN, TURUNCU, YESIL, LACI_K = (255, 255, 255), (255, 196, 110), (254, 140, 1), (25, 179, 107), (14, 22, 40)

def F(n, s): return ImageFont.truetype(str(S_ / 'font' / n), s)
BC7 = lambda s: F('bc-700.ttf', s); BC6 = lambda s: F('bc-600.ttf', s)
IB = lambda s: F('InterDisplay-Bold.otf', s); IS = lambda s: F('InterDisplay-SemiBold.otf', s); IM = lambda s: F('InterDisplay-Medium.otf', s)
def BR(s, w=800, wd=100):
    f = F('BricolageGrotesque.ttf', s); f.set_variation_by_axes([96, w, wd]); return f

yy = np.arange(H, dtype=np.float32)[:, None]; xx = np.arange(W, dtype=np.float32)[None, :]

# ------------------------------------------------------------------ yardımcılar
def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def giris(t, t0, sure=0.35): return ease((t - t0) / sure)
def katman(fn):
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fn(im, ImageDraw.Draw(im)); return np.asarray(im, np.float32)
def golgeli(im, xy, s, f, renk=BEYAZ, anchor='la', g=160, bl=8):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + 4), s, font=f, fill=(0, 6, 20, g), anchor=anchor)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(bl)))
    ImageDraw.Draw(im).text(xy, s, font=f, fill=renk + (255,) if len(renk) == 3 else renk, anchor=anchor)
def hap(d, cx, cy, s, f, dolgu=None, cizgi=None, yazi=BEYAZ, px=24, h=58):
    w = d.textlength(s, font=f) + 2 * px
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), h / 2, fill=dolgu, outline=cizgi, width=3 if cizgi else 0)
    d.text((cx, cy + 1), s, font=f, fill=yazi, anchor='mm'); return w
def bindir(dst, rgba, a=1.0, dx=0, dy=0):
    if a <= 0: return dst
    L = rgba
    if dx or dy: L = cv2.warpAffine(rgba, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), flags=cv2.INTER_LINEAR)
    al = L[..., 3:4] / 255 * a
    return dst * (1 - al) + L[..., [2, 1, 0]] * al
def grade(f, kon=1.08, doy=1.15, isik=1.0):
    f = (f - 128) * kon + 128 + 6; g = f.mean(2, keepdims=True); return np.clip((g + (f - g) * doy) * isik, 0, 255)
def it(img, j, n, z0=1.0, z1=1.05, cy=0.45):
    z = z0 + (z1 - z0) * j / max(1, n - 1); M = cv2.getRotationMatrix2D((W / 2, H * cy), 0, z)
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
def alt_karartma(y0, y1, guc): return (np.clip((yy - y0) / max(1, y1 - y0), 0, 1) ** 1.3 * guc)[..., None]
UST = (np.clip(1 - yy / 380, 0, 1) ** 1.5 * 0.45)[..., None]
def cam_panel(bg, box, r=40, ton=0.46, kenar=0.5):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255); m = np.asarray(m, np.float32)[..., None] / 255
    sm = cv2.resize(bg, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bl = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 13), (W, H), interpolation=cv2.INTER_CUBIC)
    out = bg * (1 - m) + (bl * (1 - ton) + np.array([40, 22, 10], np.float32) * ton) * m
    e = Image.new('L', (W, H), 0); ImageDraw.Draw(e).rounded_rectangle(box, r, outline=255, width=3); e = np.asarray(e, np.float32)[..., None] / 255
    return out * (1 - e * kenar) + 255 * e * kenar
def logo_img(tur, gen):
    lg = Image.open(S_ / 'logo' / f'gezio_{tur}_yatay_koyu_zemin.png').convert('RGBA')
    return lg.resize((gen, int(lg.height * gen / lg.width)), Image.LANCZOS)
def logo_kucuk(im, y=250, gen=170):
    lg = logo_img('bilet', gen); sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), (W // 2 - gen // 2, y + 4), lg.getchannel('A'))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(lg, (W // 2 - gen // 2, y))
def pin_ikon(d, x, y, boy=30, renk=(255, 255, 255, 255), ic=(30, 40, 60, 255)):
    d.ellipse((x, y - boy * 0.8, x + boy, y + boy * 0.2), fill=renk)
    d.polygon([(x + boy * 0.1, y - boy * 0.15), (x + boy * 0.9, y - boy * 0.15), (x + boy / 2, y + boy * 0.65)], fill=renk)
    d.ellipse((x + boy * 0.3, y - boy * 0.5, x + boy * 0.7, y - boy * 0.1), fill=ic)
def gonder_ikon(boy, renk):
    s = boy * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); q = ImageDraw.Draw(im)
    q.polygon([(s * .06, s * .46), (s * .94, s * .08), (s * .58, s * .94), (s * .46, s * .56)], fill=renk)
    q.polygon([(s * .46, s * .56), (s * .94, s * .08), (s * .40, s * .62)], fill=(0, 0, 0, 0))
    return im.resize((boy, boy), Image.LANCZOS)
def zil_ikon(boy, renk):
    s = boy * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); q = ImageDraw.Draw(im)
    q.pieslice((s * .2, s * .12, s * .8, s * .72), 180, 360, fill=renk); q.rectangle((s * .2, s * .42, s * .8, s * .68), fill=renk)
    q.rounded_rectangle((s * .12, s * .64, s * .88, s * .74), s * .04, fill=renk)
    q.ellipse((s * .42, s * .76, s * .58, s * .9), fill=renk); q.ellipse((s * .45, s * .05, s * .55, s * .15), fill=renk)
    return im.resize((boy, boy), Image.LANCZOS)

# ------------------------------------------------------------------ görüntü
def video_yolu(v, is_):
    """v: {"id": 123, "kaynak": "pexels"|"pixabay", "url": opsiyonel}. Yerel V8_KAYNAK, sonra indirme."""
    yerel = os.environ.get('V8_KAYNAK')
    if yerel and (pathlib.Path(yerel) / f"{v['id']}.mp4").exists(): return pathlib.Path(yerel) / f"{v['id']}.mp4"
    hedef = is_ / f"{v['id']}.mp4"
    if hedef.exists(): return hedef
    u = v.get('url')
    if not u and v.get('kaynak', 'pexels') == 'pexels':
        try:   # pexels.com/download/video/<id>/ → videos.pexels.com yönlendirmesi
            class R(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k): return None
            op = urllib.request.build_opener(R)
            try: op.open(urllib.request.Request(f"https://www.pexels.com/download/video/{v['id']}/", headers=UA), timeout=30)
            except urllib.error.HTTPError as e: u = e.headers.get('Location')
        except Exception as e: print('pexels yönlendirme alınamadı', v['id'], e)
    if not u and v.get('kaynak') == 'pixabay':
        import kisa_reels as KR
        hits = KR.pixabay({"id": v['id']}); vv = (hits[0].get('videos', {}) if hits else {})
        u = (vv.get('large') or {}).get('url') or (vv.get('medium') or {}).get('url')
    if not u: raise SystemExit(f"video bulunamadı: {v}")
    for den in range(3):   # yarım inen dosyada (IncompleteRead) tekrar dene
        try: hedef.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read()); break
        except Exception as e:
            print('indirme tekrar', den + 1, v['id'], e)
            if den == 2: raise
    return hedef

def foto_yolu(v, is_):
    """v: {"id": 123, "foto": true} → Pexels fotoğrafı. Yerel V8_KAYNAK/foto/<id>.jpg, sonra indirme."""
    yerel = os.environ.get('V8_KAYNAK')
    if yerel and (pathlib.Path(yerel) / 'foto' / f"{v['id']}.jpg").exists(): return pathlib.Path(yerel) / 'foto' / f"{v['id']}.jpg"
    hedef = is_ / f"foto_{v['id']}.jpg"
    if hedef.exists(): return hedef
    u = v.get('url') or f"https://images.pexels.com/photos/{v['id']}/pexels-photo-{v['id']}.jpeg?auto=compress&cs=tinysrgb&w=2160"
    hedef.write_bytes(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read())
    return hedef

def foto_kareler(v, is_, ss, n):
    """Fotoğraftan yavaş yakınlaşma (Ken Burns). ss saniye ofseti: geçişten sonra hareket kesintisiz sürer."""
    im = Image.open(foto_yolu(v, is_)).convert('RGB')
    BW, BH = int(W * 1.3), int(H * 1.3)
    r = max(BW / im.width, BH / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x0, y0 = (im.width - BW) // 2, (im.height - BH) // 2
    base = cv2.cvtColor(np.asarray(im.crop((x0, y0, x0 + BW, y0 + BH))), cv2.COLOR_RGB2BGR)
    hiz = float(v.get("hiz", 0.02)); dy = float(v.get('kay', 0.0))   # saniyede yakınlaşma, dikey kayma (-1..1)
    out = []
    for i in range(n):
        t = ss + i / FPS; z = min(1.3, 1.0 + hiz * t)
        cw, ch = BW / z, BH / z
        cx = BW / 2; cy = BH / 2 + dy * (BH - ch) / 2 * min(1, t / 6)
        M = np.float32([[W / cw, 0, -(cx - cw / 2) * W / cw], [0, H / ch, -(cy - ch / 2) * H / ch]])
        out.append(cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT))
    return out

_cache = {}
NETLIK = {}   # 05.12 netlik: kaynak başına {"id", "olcu", "cozunurluk", "keskinlestirildi", "foto"} → bilet_reel_pro.json + kalite kontrolü
def kareler(v, is_, ss, n):
    k = (v['id'], ss, n)
    if k in _cache: return _cache[k]
    from gezio_kimlik import netlik_olc, keskinlestir, NETLIK_ESIK
    if v.get('foto'):
        out = foto_kareler(v, is_, ss, n); coz = ''
    else:
        yol = video_yolu(v, is_)
        coz = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', str(yol)],
                             capture_output=True, text=True).stdout.strip()
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{ss:.3f}', '-i', str(yol), '-t', f'{n / FPS + 0.3:.3f}',
                              '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS}',
                              '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
        if not len(fr): raise SystemExit(f"kare okunamadı: {v}")
        out = [fr[min(i, len(fr) - 1)] for i in range(n)]
    olcu = float(np.median([netlik_olc(out[i]) for i in sorted({0, n // 2, n - 1})]))
    yumusak = olcu < NETLIK_ESIK
    if yumusak: out = [keskinlestir(f) for f in out]   # yumuşak kaynak: hafif keskinleştirme (hale yapmayacak kadar)
    NETLIK.setdefault(str(v['id']), {'id': v['id'], 'olcu': round(olcu), 'cozunurluk': coz, 'keskinlestirildi': yumusak, 'foto': bool(v.get('foto'))})
    if yumusak: print(f"NETLİK DÜŞÜK: {v['id']} ölçü {olcu:.0f} (< {NETLIK_ESIK}) {coz} → keskinleştirildi; mümkünse daha net/≥1440p bir çekim seç")
    _cache[k] = out; return out

# ------------------------------------------------------------------ ana iş
def kapak_gorseli(klasor):
    """05.12 Yusuf ("fırsat postlarında hâlâ eski kapak"): postun kapak görseli 1.jpg (Facebook/Threads karuseli, WhatsApp,
    Ofis küçük resmi, reklam) = V8 ilk ekranın 4:5 kesiti (logo + kanca + cam kart + kontrol hapı). Eski şablon kapağı 1_eski.jpg."""
    import shutil
    k1, e = klasor / '1.jpg', klasor / '1_eski.jpg'
    if not (klasor / 'kapak.jpg').exists(): return
    if k1.exists() and not e.exists(): shutil.copy(k1, e)
    Image.open(klasor / 'kapak.jpg').convert('RGB').crop((0, 180, 1080, 1530)).save(k1, quality=92)

def main(kimlik):
    klasor = KOK / 'docs' / kimlik; klasor.mkdir(parents=True, exist_ok=True)
    plan = S_ / 'v8_plan' / f'{kimlik}.json'
    if plan.exists(): P = json.load(open(plan, encoding='utf-8'))
    else:   # onay hazırlığı planı Postlar K JSON'una "v8" alanı olarak yazar → docs/<kimlik>/veri.json
        _v = json.load(open(klasor / 'veri.json', encoding='utf-8')); P = _v.get('v8')
        if P and not P.get('rozet') and _v.get('rozet'):   # 04.12: kart köşe etiketi postun rozetinden (FIRSAT / UYGUN FİYAT → UYGUN)
            P['rozet'] = 'FIRSAT' if _v['rozet'].upper().startswith('FIRSAT') else 'UYGUN'
        if not P: raise SystemExit('V8 planı yok (sablon/v8_plan/<kimlik>.json ya da veri.json "v8")')
    is_ = KOK / 'sablon' / 'is' / f'v8_{kimlik}'; is_.mkdir(parents=True, exist_ok=True)
    if not P.get('muzik'):   # Yusuf 04.12: müzik bölgeye/havaya göre katalogdan ("muzik_tur"); her video aynı parça olmaz
        from gezio_kimlik import muzik_sec
        sec = muzik_sec(P.get('muzik_tur') or 'dj', kimlik)
        if sec: P.update(muzik=sec['muzik'], beat=sec['beat'], muzik_vurus=sec['muzik_vurus'])
    BEAT = float(P.get('beat', 0.4644))
    UYARI = []
    if P['bilet_video'].get('foto'):   # 05.12 16:40 Yusuf: "Arkadaki görsel kesinlikle hareketli olmalı"
        UYARI.append("İLK EKRAN FOTOĞRAF: bilet_video hareketli VİDEO olmalı (tarih/mevsime uygun çekim seç)")
    for i_, ks in enumerate(P['kanca']):
        if len(ks) > KANCA_MAX: UYARI.append(f"KANCA UZUN: {i_ + 1}. satır {len(ks)} karakter (en fazla {KANCA_MAX}): “{ks}”")
    for u in UYARI: print('UYARI ·', u)
    nv = lambda v: int(round(v * BEAT * FPS))
    # sahne planı
    PLAN = [('firsat', P['bilet_video'], 8, P['bilet_video'].get('bas', 0.0), None)]   # 05.12 18:04 Yusuf: fırsat ekranı ~5,5 sn → ~4 sn (10 → 8 vuruş)
    y0 = P['yerler'][0]; PLAN.append(('gecis', y0, 3, y0.get('bas', 0.0), None))
    yerler = P['yerler'][:5]
    if len(yerler) < 3: raise SystemExit('V8 için en az 3 doğrulanmış yer gerekli (eski Reels kalır)')
    for i, y in enumerate(yerler):
        bas = y.get('bas', 0.0) + (nv(3) / FPS if i == 0 else 0)          # 1. yer geçişin bittiği yerden devam eder
        PLAN.append(('yer', y, 4, bas, y['ad']))
    PLAN.append(('otel', P['otel_video'], 8, P['otel_video'].get('bas', 0.0), None))
    PLAN.append(('son', P['son_video'], 7, P['son_video'].get('bas', 0.0), None))
    TEK = os.environ.get('V8_TEK_KARE')   # deneme: yalnız ilk ekranın tek karesi (video üretmez)
    if TEK: PLAN = PLAN[:1]
    OLCEK = float(os.environ.get('V8_KART_OLCEK') or P.get('kart_olcek') or 1.10)   # 05.12 18:32 Yusuf: kapak kartı "B boyutu" = %10 büyük (kartın üst-orta noktasından; kanca ve logo yerinde)
    seq = []
    for si, (tur, v, vur, ss, ad) in enumerate(PLAN):
        n = nv(vur); fr = kareler(v, is_, ss, n); seq += [(fr[i], i, n, si) for i in range(n)]
    N = len(seq); S = [0]
    for p in PLAN: S.append(S[-1] + nv(p[2]))
    T = lambda si: S[si] / FPS

    # ---- 1) fırsat kartı
    BOX = (140, 830, 940, 1300)   # 05.12 18:04 Yusuf: kapaktaki fırsat kartı ESKİ yerinde ve boyutunda kalır (sola çekme geri alındı; otel kartları ve son sayfa yeni halinde)
    KCX = (BOX[0] + BOX[2]) / 2
    def KART(im, d, ic=False):
        x0, y0, x1, y1 = BOX
        if not ic: logo_kucuk(im)
        k1, k2 = P['kanca']; f = BR(88)   # 04.12 Yusuf: kanca %25 büyük (70 → 88)
        while max(d.textlength(k1, font=f), d.textlength(k2, font=f)) > 980: f = BR(f.size - 2)
        ara = int(f.size * 0.98)   # 04.12 14:50 Yusuf: satır arası dar
        if not ic:
            golgeli(im, (W / 2, y0 - 108 - ara), k1, f, anchor='mm', g=200, bl=10)
            golgeli(im, (W / 2, y0 - 108), k2, f, ALTIN, anchor='mm', g=200, bl=10)
            if OLCEK != 1.0: return
        fyol = (KOK / 'sablon' / 'is' / f"_bayrak_{P['bayrak']}.png")
        if os.environ.get('V8_KAYNAK') and (pathlib.Path(os.environ['V8_KAYNAK']) / f"flag_{P['bayrak']}.png").exists():
            fyol = pathlib.Path(os.environ['V8_KAYNAK']) / f"flag_{P['bayrak']}.png"
        if not fyol.exists():
            fyol.write_bytes(urllib.request.urlopen(urllib.request.Request(f"https://flagcdn.com/w160/{P['bayrak']}.png", headers=UA), timeout=20).read())
        fl = Image.open(fyol).convert('RGBA'); r = max(60 / fl.width, 60 / fl.height)
        fl = fl.resize((int(fl.width * r + 1), int(fl.height * r + 1)), Image.LANCZOS)
        fl = fl.crop(((fl.width - 60) // 2, (fl.height - 60) // 2, (fl.width - 60) // 2 + 60, (fl.height - 60) // 2 + 60))
        fm = Image.new('L', (60, 60), 0); ImageDraw.Draw(fm).ellipse((0, 0, 59, 59), fill=255); fl.putalpha(fm)
        halka = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(halka).ellipse((x0 + 37, y0 + 35, x0 + 103, y0 + 101), fill=(255, 255, 255, 230))
        im.alpha_composite(halka); im.alpha_composite(fl, (x0 + 40, y0 + 38))
        sf = BC7(72)
        while d.textlength(P['sehir'], font=sf) > 470: sf = BC7(sf.size - 2)
        golgeli(im, (x0 + 114, y0 + 68), P['sehir'], sf, anchor='lm')
        uw = d.textlength(P['ulke'], font=IS(29))
        d.text((x1 - 40, y0 + 70), P['ulke'], font=IS(29), fill=(255, 255, 255, 215), anchor='rm')
        pin_ikon(d, x1 - 40 - uw - 32, y0 + 78, 23, (255, 255, 255, 215), (40, 48, 66, 255))
        if P.get('ortalama'):   # 04.12 Yusuf: "fiyatın fırsat olduğu belli olmuyor" → normal fiyat daha görünür, kırmızı-turuncu çizgiyle üstü çizili
            a = P['ortalama_etiket'] + ' '; fa, fb = IM(31), IS(36); ga = d.textlength(a, font=fa); b = P['ortalama']; gb = d.textlength(b, font=fb)
            d.text((x0 + 42, y0 + 130), a, font=fa, fill=(255, 255, 255, 200), anchor='lm')
            d.text((x0 + 42 + ga, y0 + 130), b, font=fb, fill=(255, 255, 255, 235), anchor='lm')
            d.line((x0 + 38 + ga, y0 + 136, x0 + 48 + ga + gb, y0 + 126), fill=(255, 84, 60, 245), width=5)
        pf = BC7(176); tl = "TL'den" if P.get('den') else 'TL'; tf = BC7(52 if P.get('den') else 64)
        while d.textlength(P['fiyat'], font=pf) + d.textlength(tl, font=tf) > 520: pf = BC7(pf.size - 4)
        # 05.12 18:52 Yusuf: "bazı tasarımlarda değiyorsa fiyatı biraz küçült" → yalnız sağdaki rota/haplara değecekse küçülür (diğer kartlar aynı)
        sag = max(d.textlength(P['yon'], font=IB(29)) + 48, d.textlength(P['aktarma'], font=IB(29)) + 48, d.textlength(P['rota'], font=IB(40)))
        while x0 + 50 + d.textlength(P['fiyat'], font=pf) + d.textlength(tl, font=tf) > x1 - 40 - sag - 18 and pf.size > 120:
            pf = BC7(pf.size - 4); print('fiyat küçüldü ->', pf.size)
        golgeli(im, (x0 + 40, y0 + 212), P['fiyat'], pf, ALTIN, anchor='lm', g=190)
        d.text((x0 + 50 + d.textlength(P['fiyat'], font=pf), y0 + 246), tl, font=tf, fill=ALTIN + (255,), anchor='lm')
        d.text((x1 - 40, y0 + 160), P['rota'], font=IB(40), fill=(255, 255, 255, 255), anchor='rm')
        w1 = d.textlength(P['yon'], font=IB(29)) + 48; hap(d, x1 - 40 - w1 / 2, y0 + 222, P['yon'], IB(29), cizgi=(255, 255, 255, 235), h=52)
        w2 = d.textlength(P['aktarma'], font=IB(29)) + 48
        if P.get('direkt'): hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), dolgu=YESIL + (255,), h=52)
        else: hap(d, x1 - 40 - w2 / 2, y0 + 286, P['aktarma'], IB(29), cizgi=(255, 214, 150, 235), yazi=(255, 214, 150), h=52)
        for q in np.arange(x0 + 36, x1 - 36, 26): d.line((q, y0 + 346, q + 13, y0 + 346), fill=(255, 255, 255, 110), width=2)
        tf2 = BC7(64)
        tmax = (x1 - 40 - d.textlength(P['vize'], font=IB(34)) - 28) - (x0 + 40)   # tarih vizeyle çakışmasın (Stockholm 04.12)
        while d.textlength(P['tarih'], font=tf2) > min(520, tmax): tf2 = BC7(tf2.size - 2)
        golgeli(im, (x0 + 40, y0 + 405), P['tarih'], tf2, anchor='lm')
        d.text((x1 - 40, y0 + 405), P['vize'], font=IB(34), fill=(150, 240, 190, 255) if P.get('vize_iyi', True) else (255, 214, 150, 255), anchor='rm')
        st = P['kontrol']; fs_ = IS(28); sw = d.textlength(st, font=fs_) + 92; cy = y1 + 52
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((KCX - sw / 2, cy - 22, KCX + sw / 2, cy + 30), 26, fill=(0, 0, 0, 90))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
        d.rounded_rectangle((KCX - sw / 2, cy - 26, KCX + sw / 2, cy + 26), 26, fill=(10, 16, 30, 190), outline=(255, 255, 255, 80), width=2)
        cx_ = KCX - sw / 2 + 34; d.ellipse((cx_ - 13, cy - 13, cx_ + 13, cy + 13), fill=(37, 211, 102, 255))
        d.line([(cx_ - 6, cy + 1), (cx_ - 1, cy + 6), (cx_ + 7, cy - 5)], fill=(255, 255, 255, 255), width=4)
        d.text((KCX - sw / 2 + 62, cy + 1), st, font=fs_, fill=(255, 255, 255, 240), anchor='lm')
    KK = katman(KART)
    if OLCEK != 1.0:   # kanca/logo yerinde; kart içeriği + kontrol hapı kartın üst-ortasından büyür
        M_ = np.float32([[OLCEK, 0, KCX * (1 - OLCEK)], [0, OLCEK, BOX[1] * (1 - OLCEK)]])
        ic_ = cv2.warpAffine(katman(lambda im, d: KART(im, d, True)), M_, (W, H), flags=cv2.INTER_LANCZOS4)
        a_ = ic_[..., 3:4] / 255; KK = np.concatenate([KK[..., :3] * (1 - a_) + ic_[..., :3] * a_, np.maximum(KK[..., 3:4], ic_[..., 3:4])], 2)
        BOX = (KCX - (KCX - BOX[0]) * OLCEK, BOX[1], KCX + (BOX[2] - KCX) * OLCEK, BOX[1] + (BOX[3] - BOX[1]) * OLCEK)
    # 05.12 16:40 Yusuf: "Fırsat Reels'lerimizde UYGUN ya da FIRSAT etiketini kaldıralım (onaylanmış postlar ve bundan sonrakiler)".
    # Köşe etiketi artık çizilmez; plandaki "rozet" alanı yok sayılır (kampanya/kaydet kapaklarındaki etiket ayrı, o duruyor).
    def rozet(img, t): return img

    # ---- 2) perdeli cam
    def SORU(im, d):
        d.text((W / 2, 410), 'Oraya gittiğinde', font=BR(80), fill=LACI_K + (255,), anchor='mm')
        d.text((W / 2, 500), 'seni ne bekliyor?', font=BR(80), fill=(214, 104, 0, 255), anchor='mm')
    KS = katman(SORU)
    def pencere(s, cy=1010):
        w0, h0 = 500 * s, 700 * s; box = (W / 2 - w0 / 2, cy - h0 / 2, W / 2 + w0 / 2, cy + h0 / 2); r = int(230 * s)
        m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
        m = np.asarray(m.filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
        hal = Image.new('L', (W, H), 0); ImageDraw.Draw(hal).rounded_rectangle((box[0] - 32 * s, box[1] - 32 * s, box[2] + 32 * s, box[3] + 32 * s), r + int(28 * s), fill=255)
        return m, np.asarray(hal.filter(ImageFilter.GaussianBlur(3)), np.float32)[..., None] / 255, box
    DUVAR = (np.zeros((H, W, 3), np.float32) + np.array([236, 232, 228], np.float32)) * \
            (0.86 + 0.14 * (1 - np.clip(np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - 1010) / H) ** 2) * 1.8, 0, 1)))[..., None]
    def perde(box, acik):
        x0, y0, x1, y1 = box; h = (y1 - y0) * (1 - acik)
        im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); q = ImageDraw.Draw(im)
        if h > 2:
            q.rectangle((x0, y0, x1, y0 + h), fill=(226, 222, 216, 255))
            for y_ in np.arange(y0 + 18, y0 + h - 10, 22): q.line((x0, y_, x1, y_), fill=(206, 201, 194, 255), width=2)
            q.rounded_rectangle((W / 2 - 46, y0 + h - 26, W / 2 + 46, y0 + h - 12), 7, fill=(176, 170, 162, 255))
            q.line((x0, y0 + h, x1, y0 + h), fill=(150, 144, 136, 255), width=4)
        return np.asarray(im, np.float32)

    # ---- 3) yer adı + Gezio bildirimleri
    def pin_ad(ad):
        def f(im, d):
            x, y = 64, 318   # 04.12 14:50 Yusuf: küçük ve sade; Instagram üst çubuğunun (geri tuşu) altında
            fn = IS(40)
            sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(sh)
            pin_ikon(sd, x, y + 2, 28, (0, 0, 0, 150), (0, 0, 0, 0)); sd.text((x + 44, y + 2), ad, font=fn, fill=(0, 0, 0, 150), anchor='lm')
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6))); pin_ikon(d, x, y, 28)
            golgeli(im, (x + 42, y - 2), ad, fn, anchor='lm', g=150)
        return katman(f)
    KY = {p[4]: pin_ad(p[4]) for p in PLAN if p[0] == 'yer'}
    BILD_Y = 1450   # 04.12 14:50: mobil önizlemede 1585 Instagram kullanıcı adı/açıklama satırına çarpıyordu; 1450 = açıklamanın hemen üstü
    def bildirim(ikon, s1, s2, vurgu=None):
        def f(im, d):
            Y = BILD_Y
            f1, f2 = IS(32), IM(32); w = max(d.textlength(s1, font=f1), d.textlength(s2, font=f2)) + 140; x0 = W / 2 - w / 2
            tk = vurgu is not None
            d.rounded_rectangle((x0, Y - 52, W / 2 + w / 2, Y + 52), 26, fill=(8, 12, 24, 185), outline=(255, 255, 255, 70), width=2)
            d.ellipse((x0 + 20, Y - 28, x0 + 76, Y + 28), fill=(254, 140, 1, 230) if tk else (255, 255, 255, 45))
            im.alpha_composite(ikon(30, (255, 255, 255, 250)), (int(x0 + 33), Y - 15))
            d.text((x0 + 96, Y - 17), s1, font=f1, fill=(255, 255, 255, 250), anchor='lm')
            d.text((x0 + 96, Y + 19), s2, font=f2, fill=vurgu or (255, 255, 255, 230), anchor='lm')
        return katman(f)
    K_TAKIP = bildirim(zil_ikon, 'Ucuz rotaları biz buluruz,', 'sen takip etmeyi unutma!', (255, 205, 150, 235))
    K_GONDER = bildirim(gonder_ikon, 'Beraber gitmek istediğin', 'arkadaşına gönder.')
    def bild(img, L, t, t_in, t_out=None):
        a = giris(t, t_in, 0.35)
        if t_out is not None: a = min(a, 1 - giris(t, t_out, 0.3))
        return bindir(img, L, a, dy=(1 - a) * 50) if a > 0 else img

    # ---- 4) konaklama
    O = P['otel']; OBOX = [(100, 720, 980, 975), (100, 1005, 980, 1260)]   # 05.12 18:32 Yusuf: otel kartları fırsat kartıyla aynı genişlikte (880) ve ORTADA; Instagram butonlarına göre şekil alınmaz
    def OTEL(im, d):
        golgeli(im, (W / 2, 420), 'Peki burada', BR(78), anchor='mm', g=190, bl=10)
        golgeli(im, (W / 2, 508), 'konaklama ne kadar?', BR(78), ALTIN, anchor='mm', g=190, bl=10)
        golgeli(im, (W / 2, 610), O['baslik'], BC6(42), anchor='mm', g=170)
        golgeli(im, (W / 2, 660), O['not'], IM(30), (230, 236, 246), anchor='mm', g=170)
        renk = {'Ekonomik seçim': (255, 214, 130), 'Kaliteli seçim': (70, 190, 120)}
        for ot, (x0, y0, x1, y1) in zip(O['oteller'], OBOX):
            et = ot['etiket']; hap(d, x0 + 40 + d.textlength(et, font=BC6(31)) / 2 + 24, y0 + 54, et, BC6(31), dolgu=renk.get(et, (255, 214, 130)) + (255,), yazi=LACI_K, h=48)
            af = BC6(44); ad_ = ot['ad']; amax = (x1 - x0) - 80 - d.textlength(f"{ot['fiyat']} TL", font=BC7(82)) - 28   # ad fiyata değmesin
            while d.textlength(ad_, font=af) > amax and af.size > 34: af = BC6(af.size - 2)
            while d.textlength(ad_, font=af) > amax and len(ad_) > 8: ad_ = ad_[:-2].rstrip() + '…'
            golgeli(im, (x0 + 40, y0 + 128), ad_, af, anchor='lm', g=120)
            d.text((x0 + 40, y0 + 186), ot['puan'], font=IS(31), fill=(255, 214, 130, 255), anchor='lm')
            golgeli(im, (x1 - 40, y0 + 112), f"{ot['fiyat']} TL", BC7(82), ALTIN, anchor='rm', g=150)
            d.text((x1 - 40, y0 + 176), ot.get('alt', '1 gece · 2 kişi'), font=IM(29), fill=(230, 236, 246, 255), anchor='rm')
        lt = logo_img('tatil', 200); im.alpha_composite(lt, (W // 2 - 100, 1330))
        d.text((W / 2, 1330 + lt.height + 22), '@geziotatil', font=IS(28), fill=(255, 255, 255, 200), anchor='mm')
    KO = katman(OTEL)

    # ---- 5) son
    def SON(im, d):
        lb, lt = logo_img('bilet', 200), logo_img('tatil', 200); gap = 56; x = W / 2 - (lb.width + lt.width + gap) / 2; cy = 520
        im.alpha_composite(lb, (int(x), int(cy - lb.height / 2))); im.alpha_composite(lt, (int(x + lb.width + gap), int(cy - lt.height / 2)))
        d.line((x + lb.width + gap / 2, cy - 30, x + lb.width + gap / 2, cy + 30), fill=(255, 255, 255, 140), width=2)
        golgeli(im, (W / 2, 790), 'Gitmek istediğin şehri', BR(70), anchor='mm', g=190, bl=10)
        golgeli(im, (W / 2, 872), 'yorumlara yaz,', BR(70), anchor='mm', g=190, bl=10)
        golgeli(im, (W / 2, 990), 'en ucuzunu bulup', BR(80), ALTIN, anchor='mm', g=190, bl=10)
        golgeli(im, (W / 2, 1078), 'senin için paylaşalım!', BR(80), ALTIN, anchor='mm', g=190, bl=10)
        s = 'Bilet ve otel linkleri WhatsApp kanalımızda'; w = d.textlength(s, font=IS(33)) + 70
        d.rounded_rectangle((W / 2 - w / 2, 1200, W / 2 + w / 2, 1264), 32, fill=(37, 211, 102, 240))
        d.text((W / 2, 1233), s, font=IS(33), fill=(255, 255, 255, 255), anchor='mm')
    KSON = katman(SON)

    # ---- kareler
    durum = {'ilk': None}
    def kare(k):
        img, j, n, si = seq[k]; t = k / FPS; img = img.astype(np.float32); tur = PLAN[si][0]; t0 = T(si)
        if tur == 'firsat':
            img = grade(it(img, j, n, 1.0, 1.07), isik=1.02) * (1 - UST * 0.8) * (1 - alt_karartma(1350, 1850, 0.5))
            img = img * (1 - (np.clip(1 - np.abs(yy - 690) / 200, 0, 1) * 0.35)[..., None])
            out = rozet(bindir(cam_panel(img, BOX, ton=0.44), KK, 1.0), t)
            if k == 0: durum['ilk'] = out.copy()
            return out
        if tur == 'gecis':
            p = j / max(1, n - 1); ac = ease(min(1, max(0, (p - 0.25) / 0.32)))
            s = 1.0 + 5.2 * ease(max(0, (p - 0.58) / 0.42)) ** 1.5
            m, hal, box = pencere(s)
            out = DUVAR * (1 - hal) + np.array([250, 249, 247], np.float32) * hal
            out = out * (1 - m) + grade(img) * (1 - alt_karartma(1000, 1600, 0.55)) * m
            pr = perde(box, ac); pa = pr[..., 3:4] / 255 * m; out = out * (1 - pa) + pr[..., [2, 1, 0]] * pa
            return bindir(out, KS, 1 - giris(p, 0.6, 0.18))
        if tur == 'otel':
            img = cv2.GaussianBlur(grade(it(img, j, n, 1.0, 1.03)) * 0.46, (0, 0), 2.2)   # 05.12 netlik: bulanıklık 6 → 2,2 (yer seçilsin, yazı cam kartlarda)
            for bx in OBOX: img = cam_panel(img, bx, r=34, ton=0.5)
            return bindir(img, KO, giris(t, t0 + 0.05), dy=(1 - giris(t, t0 + 0.05)) * 20)
        if tur == 'son':
            out = bindir(grade(img) * 0.5, KSON, giris(t, t0 + 0.05), dy=(1 - giris(t, t0 + 0.05)) * 20)
            kalan = (N - 1 - k) / FPS
            if kalan < 0.35 and durum['ilk'] is not None: a = 1 - kalan / 0.35; out = out * (1 - a) + durum['ilk'] * a
            return out
        img = grade(it(img, j, n, 1.0, 1.05)) * (1 - alt_karartma(1000, 1600, 0.55))
        img = bindir(img, KY[PLAN[si][4]], giris(t, t0 + 0.1, 0.3), dx=(1 - giris(t, t0 + 0.1, 0.3)) * -20)
        img = bild(img, K_TAKIP, t, T(3) + 0.2, max(T(4) + 0.6, T(3) + 2.9))   # kural 12: takip ≥ 2,5 sn okunur (müzik temposu değişse de)            # takip: 2. yerde gelir, 3. yerin ilk yarısında gider
        if len(yerler) >= 5: img = bild(img, K_GONDER, t, T(5) + 0.2)   # gönder: 4. yerde (yalnız 5 yer varsa; Yusuf 03.12 19:03)
        return img

    if TEK:
        cv2.imwrite(TEK, np.clip(kare(0), 0, 255).astype(np.uint8)); print('tek kare ->', TEK); return
    gv = is_ / '_v.mp4'
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', str(gv)], stdin=subprocess.PIPE)
    kapak = None
    for k in range(N):
        fr = np.clip(kare(k), 0, 255).astype(np.uint8); pr.stdin.write(fr.tobytes())
        if k == int(1.5 * FPS): kapak = fr
    pr.stdin.close(); pr.wait()
    sure = N / FPS; muzik = P.get('muzik', 'muzik_bolge/tropik/t02-house-july.mp3'); vurus = float(P.get('muzik_vurus', 32.59))
    pd = int(round((T(1) + 0.25) * 1000))
    cikti = klasor / 'bilet_reel_pro.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(gv), '-i', str(S_ / 'ses/gezio_ding.wav'),
                    '-ss', f'{vurus - 2 * BEAT:.3f}', '-i', str(S_ / muzik), '-i', str(S_ / 'ses/px_perde.wav'),
                    '-filter_complex', f"[2:a]atrim=0:{sure:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d={2 * BEAT:.3f},volume=0.95[m];"
                                       f"[3:a]adelay={pd}|{pd},volume=0.7[pe];[1:a][m][pe]amix=inputs=3:normalize=0:duration=longest,atrim=0:{sure:.3f}[a]",
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(cikti)], check=True)
    Image.fromarray(cv2.cvtColor(kapak, cv2.COLOR_BGR2RGB)).save(klasor / 'kapak.jpg', quality=92)
    kapak_gorseli(klasor)
    json.dump({'muzik': pathlib.Path(muzik).name, 'muzik_tur': P.get('muzik_tur', ''), 'sure': round(sure, 2), 'tarz': 'v8', 'kanca': ' '.join(P['kanca']),
               'yerler': [y['ad'] for y in yerler], 'netlik': list(NETLIK.values()), 'uyari': UYARI}, open(klasor / 'bilet_reel_pro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    gv.unlink(missing_ok=True)
    print(f'V8 Reels -> docs/{kimlik}/bilet_reel_pro.mp4 ({sure:.1f} sn)')

if __name__ == '__main__':
    main(sys.argv[1])
