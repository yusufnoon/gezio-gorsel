"""GEZİO FIRSAT KARUSELİ (V9) — Yusuf 13.12.2026 17:31: "Artık fırsatlar karusel dili bu."
Ofis'te "Bu postu karusel at" denen postlarda (ve Reels gönderilemezse IG/FB/Threads'e düşen karuselde) giden slaytlar.

SAYFALAR (1080x1440, 3:4; en fazla 10 — Instagram karusel sınırı):
 1) Kapak: V8 kapağıyla aynı dil — logo, iki satır hook (beyaz + turuncu Bricolage; YÜZDE/İNDİRİM hook'u yok), büyük cam kart
    (bayrak + şehir, "<Ay>'da normalde ~X TL" üstü çizili, büyük turuncu fiyat, rota, yön/aktarma hapları, tarih, vize),
    "Fiyatlar ... kontrol edildi" hapı, turuncu "Gezilecek yerler ve oteller →" düğmesi. Kapakta toplam maliyet YOK (amaç bilet).
 2) "Hangi tarihte ne kadar?": tarih kartları + ikonlu uçuş satırları (uçak, kalkış, iniş, bavul, pasaport) + "Bilmen gerekenler".
 3) Gezilecek yerler (3–5): tam ekran gerçek çekim, büyük yer adı, altta tek satır püf noktası kutusu; 2. yerde takip bildirimi.
 4) "Peki burada konaklama ne kadar?": 5 otel, gecelik fiyat.
 5) "Peki toplam kaça gelir?": uçak + en ucuz otel, kişi başı (yemek, şehir içi ulaşım, vize hariç). Yalnız gidiş-dönüş ve ≥2 gece.
 6) Kapanış: iki logo, "<Şehir>'ya beraber gitmek istediğin kişiye gönder!", yorum çağrısı, WhatsApp şeridi.
Her sayfanın sağ kenarında küçük "›" geçiş sekmesi (kapanışta yok). Yazıların altında/üstünde nefes payı.

GİRDİ: docs/<kimlik>/veri.json — "v8" planı (zorunlu; yoksa eski slaytlar kalır) ve isteğe bağlı "karusel":
  {"ucus": [["ucak","Wizz Air · aktarmasız"], ["kalkis","Gidiş 3 Mayıs 13:10 → 15:15 Luton"], ...],   (yoksa veriden kurulur)
   "ipucu": [["1. satır", "2. satır"], ...],   (en fazla 3; yoksa kutu çıkmaz)
   "puf": {"Big Ben": ["1. satır", "2. satır"], ...}}   (yoksa veri.yerler[].not kullanılır)
Görüntüler: v8 planındaki videolardan (firsat_v8.video_yolu; aynı işte indirilmişse önbellekten) en net kare.
ÇIKTI: docs/<kimlik>/1.jpg … N.jpg (eski slaytların yerine; fazlası silinir) + karusel.json. Kullanım: python firsat_karusel.py <kimlik>"""
import sys, os, re, json, pathlib, subprocess, urllib.request
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
import firsat_v8 as F
from firsat_v8 import BR, BC7, BC6, IB, IS, IM, hap, pin_ikon, zil_ikon, gonder_ikon, logo_img

KOK = pathlib.Path(__file__).resolve().parent
W, H = 1080, 1440
BEYAZ, ALTIN, YESIL = (255, 255, 255), (255, 196, 110), (25, 179, 107)
yy = np.arange(H, dtype=np.float32)[:, None]
AY = {'Oca': 'Ocak', 'Şub': 'Şubat', 'Mar': 'Mart', 'Nis': 'Nisan', 'May': 'Mayıs', 'Haz': 'Haziran', 'Tem': 'Temmuz',
      'Ağu': 'Ağustos', 'Eyl': 'Eylül', 'Eki': 'Ekim', 'Kas': 'Kasım', 'Ara': 'Aralık'}
def uzun_ay(s): return re.sub(r'\b(' + '|'.join(AY) + r')\b', lambda m: AY[m.group(1)], s)
def tl(n): return f"{n:,}".replace(',', '.') + ' TL'
def sayi(s): return int(re.sub(r'\D', '', str(s)) or 0)
def katla(s): return re.sub(r'[^a-z0-9]', '', str(s).lower().translate(str.maketrans('çğıöşüâî', 'cgiosuai')))

# ------------------------------------------------------------------ görüntü
def kare_al(v, is_, en_net=True):
    """v8 plan öğesinden 1080x1440 kare (BGR→RGB float). Birkaç zamandan en netini seçer."""
    if v.get('foto'):
        im = Image.open(F.foto_yolu(v, is_)).convert('RGB'); r = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
        x0, y0 = (im.width - W) // 2, (im.height - H) // 2; return np.asarray(im.crop((x0, y0, x0 + W, y0 + H)), np.float32)
    yol = F.video_yolu(v, is_)
    try: sure = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(yol)], capture_output=True, text=True).stdout)
    except ValueError: sure = 4.0
    bas = float(v.get('bas', 0) or 0)
    zamanlar = [min(sure - 0.2, bas + t) for t in ((0.5, 1.5, 3.0, sure * 0.5) if en_net else (0.5,))]
    from gezio_kimlik import netlik_olc
    en, en_o = None, -1
    for t in zamanlar:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.2f}', '-i', str(yol), '-frames:v', '1', '-vf',
                              f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'],
                             capture_output=True).stdout
        if len(raw) < W * H * 3: continue
        f = np.frombuffer(raw[:W * H * 3], np.uint8).reshape(H, W, 3); o = netlik_olc(f)
        if o > en_o: en, en_o = f, o
    if en is None: raise RuntimeError(f'kare alınamadı: {v}')
    if en_o < 60: en = cv2.addWeighted(en, 1.5, cv2.GaussianBlur(en, (0, 0), 2.2), -0.5, 0)   # yumuşak kaynak: hafif keskinleştir
    return en[..., ::-1].astype(np.float32)

def renk(a):
    a = (a - 128) * 1.06 + 132; g = a.mean(2, keepdims=True); return np.clip(g + (a - g) * 1.12, 0, 255)

def karart(a, ust=0.0, ust_h=380, alt=0.0, alt_y=900, genel=0.0):
    k = np.zeros((H, 1), np.float32)
    if ust: k = np.maximum(k, np.clip(1 - yy / ust_h, 0, 1) ** 1.4 * ust)
    if alt: k = np.maximum(k, np.clip((yy - alt_y) / (H - alt_y), 0, 1) ** 1.2 * alt)
    k = np.maximum(k, genel)
    return a * (1 - k[..., None]) + np.array([24, 14, 8], np.float32) * k[..., None]

def cam(a, box, r=44, ton=0.46):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255); m = np.asarray(m, np.float32)[..., None] / 255
    sm = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bl = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 13), (W, H), interpolation=cv2.INTER_CUBIC)
    out = a * (1 - m) + (bl * (1 - ton) + np.array([10, 22, 40], np.float32) * ton) * m
    e = Image.new('L', (W, H), 0); ImageDraw.Draw(e).rounded_rectangle(box, r, outline=255, width=3); e = np.asarray(e, np.float32)[..., None] / 255
    return out * (1 - e * 0.5) + 255 * e * 0.5

# ------------------------------------------------------------------ çizim yardımcıları
def golge(im, xy, s, f, renk_=BEYAZ, anchor='la', g=170, bl=9):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((xy[0], xy[1] + 4), s, font=f, fill=(0, 6, 20, g), anchor=anchor)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(bl)))
    ImageDraw.Draw(im).text(xy, s, font=f, fill=renk_ + (255,), anchor=anchor)

def daire(im, box, fill):
    L = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(L).ellipse(box, fill=fill); im.alpha_composite(L)

def logo(im, y=72, gen=190):
    lg = logo_img('bilet', gen); sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.paste((0, 0, 0, 120), (W // 2 - gen // 2, y + 4), lg.getchannel('A'))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8))); im.alpha_composite(lg, (W // 2 - gen // 2, y))

def bayrak(im, x, y, s, kod):
    yol = KOK / 'sablon' / 'is' / f'_bayrak_{kod}.png'; yol.parent.mkdir(parents=True, exist_ok=True)
    if not yol.exists(): yol.write_bytes(urllib.request.urlopen(urllib.request.Request(f'https://flagcdn.com/w160/{kod}.png', headers=F.UA), timeout=20).read())
    fl = Image.open(yol).convert('RGBA'); r = max(s / fl.width, s / fl.height); fl = fl.resize((int(fl.width * r + 1), int(fl.height * r + 1)), Image.LANCZOS)
    fl = fl.crop(((fl.width - s) // 2, (fl.height - s) // 2, (fl.width - s) // 2 + s, (fl.height - s) // 2 + s))
    m = Image.new('L', (s, s), 0); ImageDraw.Draw(m).ellipse((0, 0, s - 1, s - 1), fill=255); fl.putalpha(m)
    ImageDraw.Draw(im).ellipse((x - 4, y - 4, x + s + 4, y + s + 4), fill=(255, 255, 255, 235)); im.alpha_composite(fl, (x, y))

def onay_hapi(im, cx, cy, s):
    d = ImageDraw.Draw(im); f = IS(30); sw = d.textlength(s, font=f) + 96
    d.rounded_rectangle((cx - sw / 2, cy - 28, cx + sw / 2, cy + 28), 28, fill=(10, 16, 30, 195), outline=(255, 255, 255, 80), width=2)
    x = cx - sw / 2 + 36; d.ellipse((x - 14, cy - 14, x + 14, cy + 14), fill=(37, 211, 102, 255))
    d.line([(x - 6, cy + 1), (x - 1, cy + 6), (x + 7, cy - 5)], fill=(255, 255, 255, 255), width=4)
    d.text((cx - sw / 2 + 64, cy + 1), s, font=f, fill=(255, 255, 255, 240), anchor='lm')

def kaydir(im, s, y=1330):
    d = ImageDraw.Draw(im); f = IS(32); w = d.textlength(s, font=f) + 110
    d.rounded_rectangle((W / 2 - w / 2, y - 32, W / 2 + w / 2, y + 32), 32, fill=(254, 140, 1, 240))
    d.text((W / 2 - 22, y + 1), s, font=f, fill=BEYAZ + (255,), anchor='mm')
    ax = W / 2 + w / 2 - 44; d.line((ax - 18, y, ax + 10, y), fill=BEYAZ, width=5); d.polygon([(ax + 18, y), (ax + 4, y - 12), (ax + 4, y + 12)], fill=BEYAZ)

def ok(im):   # sağ kenara yapışık küçük geçiş sekmesi
    L = Image.new('RGBA', im.size, (0, 0, 0, 0)); q = ImageDraw.Draw(L); cy = H / 2
    q.rounded_rectangle((W - 40, cy - 38, W + 30, cy + 38), 30, fill=(10, 16, 30, 150), outline=(255, 255, 255, 90), width=2)
    im.alpha_composite(L); d = ImageDraw.Draw(im)
    d.line([(W - 26, cy - 12), (W - 14, cy), (W - 26, cy + 12)], fill=(255, 255, 255, 240), width=5, joint='curve')

def ikon(tur, boy=56, renk_=(255, 255, 255, 255)):
    s = boy * 4; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); q = ImageDraw.Draw(im); w = int(s * .085)
    if tur == 'ucak':
        q.polygon([(s*.50, s*.06), (s*.57, s*.16), (s*.57, s*.40), (s*.94, s*.60), (s*.94, s*.68), (s*.57, s*.56), (s*.56, s*.80),
                   (s*.68, s*.90), (s*.68, s*.96), (s*.50, s*.91), (s*.32, s*.96), (s*.32, s*.90), (s*.44, s*.80), (s*.43, s*.56),
                   (s*.06, s*.68), (s*.06, s*.60), (s*.43, s*.40), (s*.43, s*.16)], fill=renk_)
    elif tur in ('kalkis', 'inis'):
        q.line((s*.08, s*.88, s*.92, s*.88), fill=renk_, width=w)
        u = ikon('ucak', boy, renk_).resize((s, s)).rotate(-60 if tur == 'kalkis' else -120, resample=Image.BICUBIC).resize((int(s*.8), int(s*.8)))
        im.alpha_composite(u, (int(s*.1), 0))
    elif tur == 'canta':
        q.rounded_rectangle((s*.14, s*.30, s*.86, s*.90), s*.08, outline=renk_, width=w)
        q.rounded_rectangle((s*.36, s*.10, s*.64, s*.32), s*.05, outline=renk_, width=w)
        q.line((s*.38, s*.30, s*.38, s*.90), fill=renk_, width=w); q.line((s*.62, s*.30, s*.62, s*.90), fill=renk_, width=w)
    elif tur == 'pasaport':
        q.rounded_rectangle((s*.18, s*.06, s*.82, s*.94), s*.07, outline=renk_, width=w)
        q.ellipse((s*.33, s*.24, s*.67, s*.58), outline=renk_, width=w); q.line((s*.33, s*.41, s*.67, s*.41), fill=renk_, width=int(w*.7))
        q.line((s*.50, s*.24, s*.50, s*.58), fill=renk_, width=int(w*.7)); q.line((s*.32, s*.76, s*.68, s*.76), fill=renk_, width=w)
    elif tur == 'ampul':
        q.ellipse((s*.22, s*.06, s*.78, s*.62), outline=renk_, width=w); q.line((s*.38, s*.72, s*.62, s*.72), fill=renk_, width=w)
        q.line((s*.40, s*.86, s*.60, s*.86), fill=renk_, width=w); q.line((s*.38, s*.58, s*.38, s*.72), fill=renk_, width=w); q.line((s*.62, s*.58, s*.62, s*.72), fill=renk_, width=w)
    return im.resize((boy, boy), Image.LANCZOS)

def sayfa(a, fn, okla=True):
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'); fn(im, ImageDraw.Draw(im))
    if okla: ok(im)
    return im.convert('RGB')

# ------------------------------------------------------------------ veri → içerik
def ucus_satirlari(V, KR):
    if KR.get('ucus'): return [tuple(x) for x in KR['ucus']][:5]
    S = [('ucak', ' · '.join(x for x in [V.get('havayolu', ''), V.get('aktarma', '')] if x))]
    for sat in str(V.get('ucus', '')).split('\n'):
        sat = ' '.join(sat.split())
        if not sat: continue
        if 'dönüş' in sat.lower(): S.append(('inis', 'Dönüş ' + re.sub(r'\s*dönüş\s*', ' ', sat, flags=re.I).strip()))
        elif 'gidiş' in sat.lower() or re.search(r'\d', sat): S.append(('kalkis', 'Gidiş ' + re.sub(r'\s*gidiş\s*', ' ', sat, flags=re.I).strip()))
        else: S.append(('inis', sat))   # tek yön verisinde 2. satır havalimanı rotası: "Antalya → Viyana"
    if V.get('bagaj'): S.append(('canta', ' · '.join(x.strip() for x in str(V['bagaj']).split('\n') if x.strip())))
    if V.get('vize'): S.append(('pasaport', ' '.join(str(V['vize']).split())))
    return S[:5]

def puf(Y, V, KR):
    p = (KR.get('puf') or {}).get(Y['ad'])
    if p: return list(p)[:2] + [''] * (2 - len(list(p)[:2]))
    for y in V.get('yerler', []):
        if katla(y.get('ad')) == katla(Y['ad']) and y.get('not'):
            L = [x.strip() for x in str(y['not']).split('\n') if x.strip()]
            if len(' '.join(L)) <= 48: return [' '.join(L), '']
            return (L + [''])[:2]
    return None

# ------------------------------------------------------------------ sayfalar
def kapak(P, a):
    a = karart(a, ust=0.55, ust_h=520, alt=0.5, alt_y=1000)
    BOX = (50, 470, 1030, 1110); a = cam(a, BOX, ton=0.46)
    def f(im, d):
        logo(im)
        fk = BR(100)
        while max(d.textlength(k, font=fk) for k in P['kanca']) > 1000: fk = BR(fk.size - 2)
        golge(im, (W / 2, 262), P['kanca'][0], fk, anchor='mm', g=210, bl=11)
        golge(im, (W / 2, 262 + fk.size), P['kanca'][1], fk, ALTIN, anchor='mm', g=210, bl=11)
        x0, y0, x1, y1 = BOX
        bayrak(im, x0 + 44, y0 + 40, 74, P['bayrak'])
        uw = d.textlength(P['ulke'], font=IS(32)); sf = BC7(86)
        while d.textlength(P['sehir'], font=sf) > (x1 - x0) - 140 - uw - 90: sf = BC7(sf.size - 2)
        golge(im, (x0 + 140, y0 + 78), P['sehir'], sf, anchor='lm')
        d.text((x1 - 44, y0 + 80), P['ulke'], font=IS(32), fill=(255, 255, 255, 220), anchor='rm')
        pin_ikon(d, x1 - 44 - uw - 34, y0 + 89, 25, (255, 255, 255, 220), (40, 48, 66, 255))
        if P.get('ortalama'):
            ea, eb = P.get('ortalama_etiket', 'Normalde') + ' ', P['ortalama']; fa, fb = IM(34), IS(40); ga = d.textlength(ea, font=fa); gb = d.textlength(eb, font=fb)
            d.text((x0 + 46, y0 + 168), ea, font=fa, fill=(255, 255, 255, 205), anchor='lm')
            d.text((x0 + 46 + ga, y0 + 168), eb, font=fb, fill=(255, 255, 255, 240), anchor='lm')
            d.line((x0 + 42 + ga, y0 + 175, x0 + 52 + ga + gb, y0 + 163), fill=(255, 84, 60, 245), width=5)
        tlk = "TL'den" if P.get('den') else 'TL'; pf, tf = BC7(236), BC7(62)
        sag = max(d.textlength(P['yon'], font=IB(31)) + 52, d.textlength(P['aktarma'], font=IB(31)) + 52, d.textlength(P['rota'], font=IB(44)))
        while x0 + 54 + d.textlength(P['fiyat'], font=pf) + d.textlength(tlk, font=tf) > x1 - 44 - sag - 20 and pf.size > 120: pf = BC7(pf.size - 4)
        golge(im, (x0 + 42, y0 + 312), P['fiyat'], pf, ALTIN, anchor='lm', g=200)
        d.text((x0 + 54 + d.textlength(P['fiyat'], font=pf), y0 + 354), tlk, font=tf, fill=ALTIN + (255,), anchor='lm')
        d.text((x1 - 44, y0 + 248), P['rota'], font=IB(44), fill=BEYAZ + (255,), anchor='rm')
        w1 = d.textlength(P['yon'], font=IB(31)) + 52; hap(d, x1 - 44 - w1 / 2, y0 + 316, P['yon'], IB(31), cizgi=(255, 255, 255, 235), h=56)
        w2 = d.textlength(P['aktarma'], font=IB(31)) + 52
        if P.get('direkt'): hap(d, x1 - 44 - w2 / 2, y0 + 386, P['aktarma'], IB(31), dolgu=YESIL + (255,), h=56)
        else: hap(d, x1 - 44 - w2 / 2, y0 + 386, P['aktarma'], IB(31), cizgi=(255, 214, 150, 235), yazi=(255, 214, 150), h=56)
        for q in np.arange(x0 + 40, x1 - 40, 28): d.line((q, y0 + 466, q + 14, y0 + 466), fill=(255, 255, 255, 110), width=2)
        vz = IB(37); tf2 = BC7(76)
        while d.textlength(P['tarih'], font=tf2) > (x1 - x0) - 88 - d.textlength(P['vize'], font=vz) - 30 and tf2.size > 40: tf2 = BC7(tf2.size - 2)
        golge(im, (x0 + 44, y0 + 550), P['tarih'], tf2, anchor='lm')
        d.text((x1 - 44, y0 + 550), P['vize'], font=vz, fill=(150, 240, 190, 255) if P.get('vize_iyi', True) else (255, 214, 150, 255), anchor='rm')
        if P.get('kontrol'): onay_hapi(im, W / 2, y1 + 62, P['kontrol'])
        kaydir(im, 'Gezilecek yerler ve oteller', 1330)
    return sayfa(a, f)

def ucus(V, P, KR, a):
    a = karart(a, genel=0.42, ust=0.7, ust_h=420)
    T = V.get('tarihler', [])[:3] or [{'tarih': P['tarih'], 'fiyat': P['fiyat']}]
    satir = ucus_satirlari(V, KR)
    ip = [x for x in (KR.get('ipucu') or []) if x][:3]
    blok = len(T) * 168 + 52 + len(satir) * 56 + 12
    bos = 1350 - (270 + blok + 18) - 120; ip = ip[:max(0, bos // 96)]
    y_bas = 270 if ip else 270 + max(0, (1250 - 270 - blok) // 2)   # ipucu yoksa blok ortada, altta kontrol hapı
    R = [(60, y_bas + k * 168, 1020, y_bas + 150 + k * 168) for k in range(len(T))]
    for b in R: a = cam(a, b, r=36, ton=0.5)
    y_in = R[-1][3] + 18
    IN = (60, y_in, 1020, y_in + 52 + len(satir) * 56 + 12); a = cam(a, IN, r=36, ton=0.56)
    IP = (60, IN[3] + 18, 1020, 1350) if ip else None
    if IP: a = cam(a, IP, r=36, ton=0.6)
    gd = 'dönüş' in P['yon'].lower()
    def f(im, d):
        golge(im, (W / 2, 112), 'Hangi tarihte', BR(82), anchor='mm', g=200)
        golge(im, (W / 2, 194), 'ne kadar?', BR(82), ALTIN, anchor='mm', g=200)
        for (x0, y0, x1, y1), t in zip(R, T):
            fd = BC7(74); gun = uzun_ay(str(t.get('tarih', '')))
            while d.textlength(gun, font=fd) > 520 and fd.size > 40: fd = BC7(fd.size - 2)
            golge(im, (x0 + 48, y0 + 58), gun, fd, anchor='lm')
            d.text((x0 + 48, y0 + 114), 'gidiş-dönüş toplam' if gd else 'tek yön', font=IM(30), fill=(230, 236, 246, 230), anchor='lm')
            golge(im, (x1 - 48, y0 + 76), f"{t.get('fiyat', '')} TL", BC7(100), ALTIN, anchor='rm', g=190)
        x0, y0 = IN[0] + 48, IN[1] + 52
        for i, (ik, s) in enumerate(satir):
            y = y0 + i * 56; son = (ik == 'pasaport')
            daire(im, (x0 - 4, y - 24, x0 + 44, y + 24), (254, 140, 1, 235) if i == 0 else (255, 255, 255, 45)); d = ImageDraw.Draw(im)
            im.alpha_composite(ikon(ik, 30), (x0 + 5, int(y - 15)))
            fs = IB(34) if i == 0 else IS(33)
            while d.textlength(s, font=fs) > 820 and fs.size > 24: fs = IS(fs.size - 1)
            d.text((x0 + 66, y), s, font=fs, fill=(255, 214, 150, 255) if son else (255, 255, 255, 250), anchor='lm')
        if not IP and P.get('kontrol'): onay_hapi(im, W / 2, 1320, P['kontrol'])
        if IP:
            x0, y0 = IP[0] + 48, IP[1] + 52
            im.alpha_composite(ikon('ampul', 38, (255, 205, 120, 255)), (x0 - 2, y0 - 20))
            d.text((x0 + 50, y0), 'Bilmen gerekenler', font=IB(36), fill=(255, 205, 120, 255), anchor='lm')
            aral = min(104, (IP[3] - IP[1] - 120) // len(ip))
            for k, s12 in enumerate(ip):
                s1, s2 = (list(s12) + [''])[:2]; y = y0 + 74 + k * aral; fi = IM(30)
                while max(d.textlength(s1, font=fi), d.textlength(s2, font=fi)) > 840 and fi.size > 22: fi = IM(fi.size - 1)
                d.ellipse((x0 + 4, y - 7, x0 + 18, y + 7), fill=(255, 205, 120, 255))
                d.text((x0 + 36, y), s1, font=fi, fill=(255, 255, 255, 245), anchor='lm')
                if s2: d.text((x0 + 36, y + 40), s2, font=fi, fill=(255, 255, 255, 245), anchor='lm')
    return sayfa(a, f)

def yer(Y, i, n, pf, a):
    a = karart(a, ust=0.3, ust_h=260, alt=0.66, alt_y=960)
    takip = (i == 1)
    if takip: a = cam(a, (90, 150, 990, 290), r=34, ton=0.62)
    PB = (50, 1222, 1030, 1378)
    if pf: a = cam(a, PB, r=32, ton=0.55)
    ay = 1128 if pf else 1270
    def f(im, d):
        s = f'Gezilecek yerler · {i + 1}/{n}'; fw = d.textlength(s, font=IS(30)) + 56
        d.rounded_rectangle((60, 60, 60 + fw, 116), 28, fill=(10, 16, 30, 170), outline=(255, 255, 255, 70), width=2)
        d.text((60 + fw / 2, 89), s, font=IS(30), fill=(255, 255, 255, 240), anchor='mm')
        if takip:
            d.ellipse((124, 186, 196, 258), fill=(254, 140, 1, 240)); im.alpha_composite(zil_ikon(38, (255, 255, 255, 255)), (141, 203))
            d.text((224, 200), 'Ucuz rotaları biz buluruz,', font=IS(38), fill=(255, 255, 255, 250), anchor='lm')
            d.text((224, 244), 'sen takip etmeyi unutma!', font=IM(38), fill=(255, 205, 150, 245), anchor='lm')
        fa = BC7(128)
        while d.textlength(Y['ad'], font=fa) > 860 and fa.size > 60: fa = BC7(fa.size - 4)
        pin_ikon(d, 66, ay + 22, 50); golge(im, (136, ay), Y['ad'], fa, anchor='lm', g=200, bl=12)
        if pf:
            x0, y0 = PB[0] + 34, PB[1] + 46
            p1, p2 = pf; fp = IM(31)
            im.alpha_composite(ikon('ampul', 40, (255, 205, 120, 255)), (x0, y0 - 18 + (0 if p2 else 31)))
            while max(d.textlength(p1, font=fp), d.textlength(p2, font=fp)) > 860 and fp.size > 22: fp = IM(fp.size - 1)
            if p2:
                d.text((x0 + 56, y0), p1, font=fp, fill=(255, 255, 255, 250), anchor='lm')
                d.text((x0 + 56, y0 + 62), p2, font=fp, fill=(255, 255, 255, 250), anchor='lm')
            else: d.text((x0 + 56, y0 + 31), p1, font=fp, fill=(255, 255, 255, 250), anchor='lm')
    return sayfa(a, f)

def oteller(V, a):
    O = V['otel']; L = O['liste'][:5]
    a = karart(a, genel=0.55, ust=0.7, ust_h=420)
    ROW = [(60, 380 + k * 160, 1020, 520 + k * 160) for k in range(len(L))]
    for b in ROW: a = cam(a, b, r=30, ton=0.55)
    alt = ' · '.join(x for x in [O.get('tarihler', ''), f"{O.get('gece', 1)} gece", f"{O.get('kisi', 2)} kişi"] if x)
    def f(im, d):
        golge(im, (W / 2, 130), 'Peki burada', BR(80), anchor='mm', g=200)
        golge(im, (W / 2, 214), 'konaklama ne kadar?', BR(80), ALTIN, anchor='mm', g=200)
        golge(im, (W / 2, 310), alt, IS(34), (230, 236, 246), anchor='mm', g=170)
        for (x0, y0, x1, y1), ot in zip(ROW, L):
            fp = BC7(70); pw = d.textlength(f"{ot['fiyat']} TL", font=fp)
            af = BC6(46); ad = ot['ad']
            while d.textlength(ad, font=af) > (x1 - x0) - 110 - pw and af.size > 34: af = BC6(af.size - 2)
            while d.textlength(ad, font=af) > (x1 - x0) - 110 - pw and len(ad) > 8: ad = ad[:-2].rstrip() + '…'
            golge(im, (x0 + 40, y0 + 50), ad, af, anchor='lm', g=120)
            nt = re.sub(r'\d+ gece toplam [\d.]+ TL\s*·?\s*', '', ot.get('not', '')).strip(' ·')
            alt2 = '  ·  '.join(x for x in [ot.get('puan', ''), nt] if x); fn = IS(30)
            while d.textlength(alt2, font=fn) > (x1 - x0) - 110 - pw and fn.size > 22: fn = IS(fn.size - 1)
            d.text((x0 + 40, y0 + 104), alt2, font=fn, fill=(255, 214, 130, 255), anchor='lm')
            golge(im, (x1 - 40, y0 + 58), f"{ot['fiyat']} TL", fp, ALTIN, anchor='rm', g=150)
            d.text((x1 - 40, y0 + 108), 'gecelik', font=IM(28), fill=(230, 236, 246, 240), anchor='rm')
        lt = logo_img('tatil', 180); im.alpha_composite(lt, (W // 2 - 90, 1222))
        d.text((W / 2, 1222 + lt.height + 26), 'Otel linkleri WhatsApp kanalımızda', font=IS(30), fill=(255, 255, 255, 220), anchor='mm')
    return sayfa(a, f)

def toplam_hesap(V, P):
    O = V.get('otel') or {}; L = O.get('liste') or []
    if not L or 'dönüş' not in P['yon'].lower(): return None
    gece = sayi(O.get('gece', 0)); kisi = sayi(O.get('kisi', 2)) or 2
    if gece < 2: return None
    ot = L[0]; m = re.search(r'toplam ([\d.]+) TL', ot.get('not', ''))
    oda = sayi(m.group(1)) if m else sayi(ot['fiyat']) * gece
    T = V.get('tarihler') or [{'tarih': P['tarih'], 'fiyat': P['fiyat']}]
    bilet = sayi(T[0]['fiyat']); otel_kb = round(oda / kisi)
    return dict(gece=gece, ot=ot, bilet=bilet, otel_kb=otel_kb, top=bilet + otel_kb, tarih=uzun_ay(str(T[0]['tarih'])), kisi=kisi)

def toplam(V, P, h, a):
    O = V['otel']
    a = karart(a, genel=0.5, ust=0.7, ust_h=420)
    BX = (60, 330, 1020, 1040); a = cam(a, BX, r=40, ton=0.55)
    def f(im, d):
        golge(im, (W / 2, 140), 'Peki toplam', BR(84), anchor='mm', g=200)
        golge(im, (W / 2, 228), 'kaça gelir?', BR(84), ALTIN, anchor='mm', g=200)
        x0, y0, x1, y1 = BX
        d.text((W / 2, y0 + 62), f"{O.get('tarihler', '')} · {h['gece']} gece · kişi başı", font=IS(34), fill=(230, 236, 246, 240), anchor='mm')
        rows = [('ucak', 'Uçak bileti', f"gidiş-dönüş, {h['tarih']}", tl(h['bilet'])),
                ('canta', f"Otel · {h['gece']} gece", f"{h['ot']['ad']}, {h['kisi']} kişilik odanın payı", tl(h['otel_kb']))]
        for k, (ik, b, alt, fiy) in enumerate(rows):
            y = y0 + 170 + k * 150
            daire(im, (x0 + 44, y - 32, x0 + 108, y + 32), (255, 255, 255, 45)); d = ImageDraw.Draw(im); im.alpha_composite(ikon(ik, 38), (x0 + 57, y - 19))
            d.text((x0 + 132, y - 18), b, font=IB(40), fill=(255, 255, 255, 250), anchor='lm')
            fa = IM(28)
            while d.textlength(alt, font=fa) > 540 and fa.size > 20: fa = IM(fa.size - 1)
            d.text((x0 + 132, y + 26), alt, font=fa, fill=(230, 236, 246, 220), anchor='lm')
            golge(im, (x1 - 48, y), fiy, BC7(70), anchor='rm', g=150)
        for q in np.arange(x0 + 40, x1 - 40, 28): d.line((q, y0 + 420, q + 14, y0 + 420), fill=(255, 255, 255, 120), width=2)
        d.text((W / 2, y0 + 486), 'Kişi başı toplam', font=IS(36), fill=(255, 255, 255, 235), anchor='mm')
        golge(im, (W / 2, y0 + 566), tl(h['top']), BC7(150), ALTIN, anchor='mm', g=200)
        d.text((W / 2, y0 + 650), 'En ucuz otelle · yemek, şehir içi ulaşım ve vize hariç', font=IM(28), fill=(230, 236, 246, 220), anchor='mm')
        golge(im, (W / 2, 1150), 'Beraber gideceğin kişiye gönder,', IS(38), anchor='mm', g=180)
        golge(im, (W / 2, 1204), 'birlikte planlayın.', IS(38), (255, 214, 150), anchor='mm', g=180)
    return sayfa(a, f)

def kapanis(V, a):
    a = karart(a, genel=0.55)
    def f(im, d):
        lb, lt = logo_img('bilet', 210), logo_img('tatil', 210); gap = 60; x = W / 2 - (lb.width + lt.width + gap) / 2; cy = 210
        im.alpha_composite(lb, (int(x), int(cy - lb.height / 2))); im.alpha_composite(lt, (int(x + lb.width + gap), int(cy - lt.height / 2)))
        d.line((x + lb.width + gap / 2, cy - 30, x + lb.width + gap / 2, cy + 30), fill=(255, 255, 255, 140), width=2)
        s1 = f"{V.get('varisYa') or 'Oraya'} beraber"; fs = BR(84)
        while max(d.textlength(s1, font=fs), d.textlength('gitmek istediğin kişiye', font=fs)) > 980: fs = BR(fs.size - 2)
        golge(im, (W / 2, 420), s1, fs, anchor='mm', g=200)
        golge(im, (W / 2, 510), 'gitmek istediğin kişiye', fs, anchor='mm', g=200)
        golge(im, (W / 2, 608), 'gönder!', BR(96), ALTIN, anchor='mm', g=200)
        im.alpha_composite(gonder_ikon(66, (255, 196, 110, 255)), (W // 2 - 33, 682))
        golge(im, (W / 2, 840), 'Gitmek istediğin şehri yorumlara yaz,', IS(38), anchor='mm', g=180)
        golge(im, (W / 2, 894), 'en ucuzunu bulup paylaşalım.', IS(38), (255, 214, 150), anchor='mm', g=180)
        s = 'Bilet ve otel linkleri WhatsApp kanalımızda'; w = d.textlength(s, font=IS(36)) + 80
        d.rounded_rectangle((W / 2 - w / 2, 1010, W / 2 + w / 2, 1082), 36, fill=(37, 211, 102, 245))
        d.text((W / 2, 1046), s, font=IS(36), fill=BEYAZ + (255,), anchor='mm')
        golge(im, (W / 2, 1140), 'Link biyografide', IS(32), (235, 240, 250), anchor='mm', g=170)
        golge(im, (W / 2, 1270), 'Kaydet, tarihler dolmadan planla.', IM(36), anchor='mm', g=170)
    return sayfa(a, f, okla=False)

# ------------------------------------------------------------------ ana iş
def main(kimlik):
    klasor = KOK / 'docs' / kimlik
    if kimlik.startswith(('TATIL-', 'THR', 'OZET', 'REEL-')): print('karusel V9: bilet postu değil, atlandı'); return
    V = json.load(open(klasor / 'veri.json', encoding='utf-8'))
    if V.get('tip') == 'ozet': print('karusel V9: özet postu, atlandı'); return
    plan = KOK / 'sablon' / 'v8_plan' / f'{kimlik}.json'
    P = json.load(open(plan, encoding='utf-8')) if plan.exists() else V.get('v8')
    if not P: print('karusel V9: v8 planı yok, eski slaytlar kalır'); return
    KR = V.get('karusel') or {}
    is_ = KOK / 'sablon' / 'is' / f'v8_{kimlik}'; is_.mkdir(parents=True, exist_ok=True)
    yerler = P['yerler'][:5]
    havuz = [P.get('bilet_video'), P.get('otel_video'), P.get('son_video')] + list(yerler)
    def ilk(sira, en_net=True):   # kaynak inmezse sıradaki çekim (sayfa eksik kalmasın)
        for v in [sira] + havuz:
            if not v: continue
            try: return renk(kare_al(v, is_, en_net))
            except BaseException as e: print('kare alınamadı, sıradaki deneniyor:', v.get('id'), str(e)[:80])
        raise SystemExit('karusel V9: hiçbir çekimden kare alınamadı')
    k_kapak = ilk(P['bilet_video'], en_net=False)
    k_otel = ilk(P.get('otel_video'))
    k_son = ilk(P.get('son_video'))
    S = [kapak(P, k_kapak), ucus(V, P, KR, k_otel)]
    hazir = []
    for Y in yerler:
        try: hazir.append((Y, renk(kare_al(Y, is_))))
        except BaseException as e: print('yer karesi alınamadı, atlandı:', Y.get('ad'), str(e)[:80])
    for i, (Y, a) in enumerate(hazir): S.append(yer(Y, i, len(hazir), puf(Y, V, KR), a))
    if (V.get('otel') or {}).get('liste'): S.append(oteller(V, k_son))
    h = toplam_hesap(V, P)
    if h: S.append(toplam(V, P, h, k_kapak))
    S.append(kapanis(V, k_son))
    S = S[:10]
    for f in klasor.glob('*.jpg'):
        if f.stem.isdigit(): f.unlink()
    for n, s in enumerate(S, 1): s.save(klasor / f'{n}.jpg', quality=90)
    json.dump({'tarz': 'karusel_v9', 'sayfa': len(S), 'toplam': h and h['top'], 'ipucu': bool(KR.get('ipucu')), 'puf': bool(KR.get('puf'))},
              open(klasor / 'karusel.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'karusel V9: {kimlik} → {len(S)} sayfa')

if __name__ == '__main__':
    for k in sys.argv[1:]:
        for kk in k.split(','):
            if kk.strip(): main(kk.strip())
