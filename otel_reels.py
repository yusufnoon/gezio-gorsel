"""@geziotatil kampanya Reels'i — V8 DİLİ (05.12 Yusuf: "tatil içerikleri de aynı dil; eski tarzda hiç tasarım kalmasın").
Fırsat Reels'iyle (firsat_v8.py) aynı aile: Bricolage kanca (beyaz + turuncu), canlı cam kart, turuncu büyük fiyat, konum ikonu + ad,
Gezio takip bildirimi, son sayfa (iki logo + yorum çağrısı + WhatsApp şeridi), Gezio zili, müzik katalogdan ve vuruşa oturur.

AKIŞ (1 vuruş ≈ 0,45–0,6 sn; toplam ~20–25 sn; sonda ilk kareye yumuşak dönüş):
 1) Kampanya (10 vuruş): kampanyanın EN GÜZEL otelinin bölgesi (hareketli), üstte tatil logosu + kanca, cam kartta o otel:
    ad, bölge, fiyat, kişi/gece, pansiyon, tarih, kaynak; köşede KAMPANYA etiketi.
 2) Neden orası (2–3 sahne × 5 vuruş): tam ekran çekim, sol üstte konum ikonu + otel/yer, altta büyük tek cümle. 2. sahnede takip bildirimi.
 3) Liste (9 vuruş): "Listede N otel daha" + cam satırlar (ad, yer, fiyat).
 4) Son (7 vuruş): ortak son sayfa.
Görüntü: veri.json "reels_gezi.videolar" {"kanca", "sebep0..2", "liste", "kapanis"} Pixabay video ID'leri (hareketli; tercih edilen),
yoksa postun bölge fotoğrafları (sablon/is) yavaş yakınlaşmayla. Müzik: "reels_gezi.muzik_tur" / veri "muzik_tur", yoksa temadan
(yılbaşı/Noel → noel, termal/kayak/kar → piyano, sahil → lounge, diğer → akustik); gezio_kimlik.muzik_sec.
Çıktı: docs/<kimlik>/gezi_reel_pro.mp4 + gezi_reel_pro.json (+ kapak.jpg ilk ekran). Kullanım: python otel_reels.py <kimlik> [--foto klasör]"""
import sys, json, pathlib, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
import gezio_kimlik as G
import firsat_v8 as V8
from firsat_v8 import W, H, FPS, grade, it, bindir, cam_panel, alt_karartma, UST, giris

KOK = pathlib.Path(__file__).resolve().parent
S_ = KOK / 'sablon'
BOX = (140, 830, 940, 1300)          # fırsat kartıyla aynı yer (Yusuf 05.12 18:04: kapak kartı eski yerinde)
SATIR_X = (100, 980)              # 06.12 Yusuf: otel kartları fırsat kartıyla aynı genişlikte ve ORTADA (firsat_v8 OBOX)
OLCEK = 1.10                      # 06.12: kampanya kartı da fırsat kartı gibi B boyutu (%10, üst-ortadan)
BOXB = ((BOX[0] + BOX[2]) / 2 - (BOX[2] - BOX[0]) / 2 * OLCEK, BOX[1], (BOX[0] + BOX[2]) / 2 + (BOX[2] - BOX[0]) / 2 * OLCEK, BOX[1] + (BOX[3] - BOX[1]) * OLCEK)

def say(x): return int(''.join(c for c in str(x) if c.isdigit()) or 0)

def tema_muzik(V):
    R = V.get('reels_gezi') or {}
    if R.get('muzik_tur') or V.get('muzik_tur'): return R.get('muzik_tur') or V.get('muzik_tur')
    m = ' '.join(str(V.get(k) or '') for k in ('etiket', 'ust', 'baslik', 'kimlik')).lower()
    if any(k in m for k in ('yılbaşı', 'yilbasi', 'noel')): return 'noel'
    if any(k in m for k in ('termal', 'kayak', 'kar ', 'kış', 'kis')): return 'piyano'
    if any(k in m for k in ('sahil', 'deniz', 'yaz', 'plaj')): return 'lounge'
    return 'akustik'

def ogeler(V):
    yerler = [y for y in (V.get('yerler') or []) if y.get('ad')]; adlar = [str(y['ad']).lower() for y in yerler]
    out = []
    for i, o in enumerate([o for o in (V.get('oteller') or []) if o.get('ad')][:6]):
        b = str(o.get('bolge') or o.get('yer', '')).split(',')[0].strip()
        j = adlar.index(b.lower()) if b.lower() in adlar else min(i, max(0, len(yerler) - 1))
        out.append({**o, 'bolge_kisa': b, 'foto': f'yer{j}'})
    return out

def yildiz_sec(V, O):
    y = (V.get('reels_gezi') or {}).get('yildiz')
    if isinstance(y, int) and 0 <= y < len(O): return y
    def puan(o):
        try: return float(str(o.get('puan', '0')).replace(',', '.'))
        except ValueError: return 0.0
    return max(range(len(O)), key=lambda i: (puan(O[i]), -say(O[i].get('fiyat'))))

# ------------------------------------------------------------------ görüntü kaynakları
def foto_bgr(yol):
    im = Image.open(yol).convert('RGB'); BW, BH = int(W * 1.25), int(H * 1.25)
    r = max(BW / im.width, BH / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    x0, y0 = (im.width - BW) // 2, (im.height - BH) // 2
    return cv2.cvtColor(np.asarray(im.crop((x0, y0, x0 + BW, y0 + BH))), cv2.COLOR_RGB2BGR)

def kaynak_kareler(src, n, yon=1):
    """src: ('video', yol) → kareler; ('foto', yol) → yavaş yakınlaşma/uzaklaşma (fotoğraf da durağan kalmaz)."""
    if src[0] == 'video':
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', str(src[1]), '-t', f'{n / FPS + 0.3:.3f}',
                              '-vf', f'scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS}',
                              '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout
        fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
        if len(fr): return [fr[min(i, len(fr) - 1)] for i in range(n)]
    base = foto_bgr(src[1]); BH_, BW_ = base.shape[:2]; out = []
    for i in range(n):
        p = i / max(1, n - 1); z = (1.0 + 0.22 * p) if yon > 0 else (1.22 - 0.22 * p)
        cw, ch = BW_ / z, BH_ / z
        M = np.float32([[W / cw, 0, -(BW_ / 2 - cw / 2) * W / cw], [0, H / ch, -(BH_ / 2 - ch / 2) * H / ch]])
        out.append(cv2.warpAffine(base, M, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REFLECT))
    return out

def main(kimlik, foto_klasoru=None):
    klasor = KOK / 'docs' / kimlik
    V = json.load(open(klasor / 'veri.json', encoding='utf-8'))
    tatil = kimlik.startswith('TATIL-') or V.get('hesap') == 'tatil'
    if not tatil or V.get('tip') == 'ozet' or V.get('reels') is False:
        print("@geziotatil'in kendi postu değil: tatil Reels'i üretilmedi"); return
    O = ogeler(V)
    if len(O) < 3: print("En az 3 otel gerekir: tatil Reels'i üretilmedi"); return
    R = V.get('reels_gezi') or {}
    fk = pathlib.Path(foto_klasoru) if foto_klasoru else S_ / 'is'; gk = fk / 'gezi_otel'
    plan = None
    if not foto_klasoru and R.get('videolar'):
        from bilet_pro import videolari_hazirla
        plan = videolari_hazirla({'reels_bilet': {'videolar': R['videolar']}}, gk)
    VID = {s['ad']: gk / s['video'] for s in (plan or {}).get('sahneler', []) if (gk / s['video']).exists()}
    def kaynak(ad, foto):
        if ad in VID: return ('video', VID[ad])
        for f in (foto, 'bilet'):
            if (fk / f'{f}.jpg').exists(): return ('foto', fk / f'{f}.jpg')
        raise SystemExit('Görüntü yok (sablon/is/bilet.jpg): tatil Reels\'i üretilmedi')

    yi = yildiz_sec(V, O); Y = O[yi]; diger = [o for j, o in enumerate(O) if j != yi][:4]
    sebep = [str(s).strip() for s in (R.get('sebepler') or []) if str(s).strip()][:3] or \
            [x for x in list(Y.get('etiketler') or []) + [Y.get('pansiyon', ''), (f"Misafir puanı {Y['puan']}" if Y.get('puan') else '')] if x][:3]
    sec = G.muzik_sec(tema_muzik(V), kimlik) or G.muzik_sec('gezi', kimlik)
    if not sec: raise SystemExit('Müzik kataloğu boş: tatil Reels\'i üretilemedi')
    BEAT = float(sec['beat']); nv = lambda v: int(round(v * BEAT * FPS))
    PLAN = [('kampanya', kaynak('kanca', Y['foto']), 10)] + [('sebep', kaynak(f'sebep{i}', Y['foto']), 5) for i in range(len(sebep))]
    if diger: PLAN.append(('liste', kaynak('liste', 'otel'), 9))
    PLAN.append(('son', kaynak('kapanis', 'kapanis'), 7))
    seq = []; NET = []
    for si, (tur, src, vur) in enumerate(PLAN):
        n = nv(vur); fr = kaynak_kareler(src, n, 1 if si % 2 == 0 else -1)
        olcu = float(np.median([G.netlik_olc(fr[i]) for i in sorted({0, n // 2, n - 1})]))
        if olcu < G.NETLIK_ESIK: fr = [G.keskinlestir(f) for f in fr]
        NET.append({'id': pathlib.Path(src[1]).name, 'olcu': round(olcu), 'cozunurluk': '', 'keskinlestirildi': olcu < G.NETLIK_ESIK, 'foto': src[0] == 'foto'})
        seq += [(fr[i], i, n, si) for i in range(n)]
    N = len(seq); S = [0]
    for p in PLAN: S.append(S[-1] + nv(p[2]))
    T = lambda si: S[si] / FPS

    # ---- 1) kampanya kartı (yıldız otel)
    KP = G.kampanya_verisi(V)
    KP.update(baslik=G.buyuk(Y['ad']), adet=Y['bolge_kisa'], fiyat=str(Y.get('fiyat') or KP['fiyat']), birim='TL',
              pansiyon=G.buyuk(Y.get('pansiyon') or ''), alt=' · '.join(x for x in [f"★ {Y['puan']}" if Y.get('puan') else '', (Y.get('etiketler') or [''])[0]] if x))
    kanca = [s.strip() for s in str(R.get('kanca') or V.get('baslik') or V.get('etiket') or '').split('\n') if s.strip()]
    if R.get('kanca_alt'): kanca = [kanca[0], str(R['kanca_alt']).strip()]
    def KART(im, d):
        G.logo_ortala(im, 'tatil', 250, 170)
        G.kanca_iki(im, d, kanca, BOX[1] - 108, boy=88)
        kat = Image.new('RGBA', (W, H), (0, 0, 0, 0)); G.kampanya_karti(kat, ImageDraw.Draw(kat), BOX, KP)
        cx_ = (BOX[0] + BOX[2]) / 2
        kat = kat.transform((W, H), Image.AFFINE, (1 / OLCEK, 0, cx_ - cx_ / OLCEK, 0, 1 / OLCEK, BOX[1] - BOX[1] / OLCEK), resample=Image.BICUBIC)
        im.alpha_composite(kat)
        im.alpha_composite(G.rozet_katman((W, H), BOXB, 'KAMPANYA'))
    KK = G.katman(KART)

    # ---- 2) neden orası
    def SEBEP(metin):
        def f(im, d):
            fn = G.BR(84); kel = metin.split(); sat = [metin]
            if d.textlength(metin, font=fn) > 800 and len(kel) > 1:   # iki dengeli satır (tek kelime altta kalmasın)
                i_ = min(range(1, len(kel)), key=lambda q: abs(d.textlength(' '.join(kel[:q]), font=fn) - d.textlength(' '.join(kel[q:]), font=fn)))
                sat = [' '.join(kel[:i_]), ' '.join(kel[i_:])]
                while max(d.textlength(x, font=fn) for x in sat) > 820: fn = G.BR(fn.size - 2)
            y = 1250 - (len(sat) - 1) * 92
            for i, s_ in enumerate(sat): G.golgeli(im, (100, y + i * 92), s_, fn, G.ALTIN if i == len(sat) - 1 and len(sat) > 1 else G.BEYAZ, anchor='lm', g=200, bl=10)
        return G.katman(f)
    KS = [SEBEP(s) for s in sebep]
    AD = G.yer_adi(f"{Y['ad']} · {Y['bolge_kisa']}" if len(Y['ad']) + len(Y['bolge_kisa']) < 34 else Y['ad'])
    K_TAKIP = G.bildirim_takip()

    # ---- 3) liste
    RBOX = [(SATIR_X[0], 690 + i * 168, SATIR_X[1], 690 + i * 168 + 146) for i in range(len(diger))]
    def LISTE(im, d):
        G.kanca_iki(im, d, [f"Listede {len(diger)} otel daha,", 'hepsi kampanyalı!'], 560, boy=78, gen=820)
        for o, (x0, y0, x1, y1) in zip(diger, RBOX):
            fy = f"{o.get('fiyat', '')} TL" if o.get('fiyat') else ''
            fw = d.textlength(fy, font=G.BC7(62)); af = G.BC6(42); ad_ = o['ad']; amax = (x1 - x0) - 76 - fw - 24
            while d.textlength(ad_, font=af) > amax and af.size > 32: af = G.BC6(af.size - 2)
            while d.textlength(ad_, font=af) > amax and len(ad_) > 8: ad_ = ad_[:-2].rstrip() + '…'
            G.golgeli(im, (x0 + 36, y0 + 50), ad_, af, anchor='lm', g=120)
            alt = ' · '.join(x for x in [o.get('yer') or o['bolge_kisa'], o.get('pansiyon', '')] if x)
            d.text((x0 + 36, y0 + 104), alt, font=G.IM(28), fill=(230, 236, 246, 235), anchor='lm')
            if fy: G.golgeli(im, (x1 - 36, y0 + 73), fy, G.BC7(62), G.ALTIN, anchor='rm', g=150)
        if KP.get('tarih'): G.golgeli(im, (W / 2, RBOX[-1][3] + 62), f"{KP['tarih']} · {KP['kisi']}", G.IS(30), (230, 236, 246), anchor='mm', g=170)
    KL = G.katman(LISTE) if diger else None
    KSON = G.son_sayfa(serit='Otel linkleri WhatsApp kanalımızda')

    durum = {'ilk': None}
    def kare(k):
        img, j, n, si = seq[k]; t = k / FPS; img = img.astype(np.float32); tur = PLAN[si][0]; t0 = T(si)
        if tur == 'kampanya':
            img = grade(it(img, j, n, 1.0, 1.05), isik=1.02) * (1 - UST * 0.8) * (1 - alt_karartma(1350, 1850, 0.5))
            img = img * (1 - (np.clip(1 - np.abs(V8.yy - 690) / 200, 0, 1) * 0.35)[..., None])
            out = bindir(cam_panel(img, tuple(int(v) for v in BOXB), ton=0.44), KK, 1.0)
            if k == 0: durum['ilk'] = out.copy()
            return out
        if tur == 'sebep':
            i = si - 1
            img = grade(img) * (1 - alt_karartma(900, 1500, 0.6)) * (1 - UST * 0.6)
            a = giris(t, t0 + 0.08, 0.3)
            img = bindir(img, AD, a, dx=(1 - a) * -20); img = bindir(img, KS[i], a, dy=(1 - a) * 24)
            if len(sebep) >= 2: img = G.bildirim_gir(img, K_TAKIP, t, T(2) + 0.15, T(3) - 0.1 if len(sebep) >= 3 and T(3) - T(2) >= 2.9 else None) if si >= 2 else img
            return img
        if tur == 'liste':
            img = cv2.GaussianBlur(grade(it(img, j, n, 1.0, 1.03)) * 0.46, (0, 0), 2.2)
            for bx in RBOX: img = cam_panel(img, bx, r=30, ton=0.5)
            a = giris(t, t0 + 0.05); return bindir(img, KL, a, dy=(1 - a) * 20)
        out = bindir(grade(img) * 0.5, KSON, giris(t, t0 + 0.05), dy=(1 - giris(t, t0 + 0.05)) * 20)
        kalan = (N - 1 - k) / FPS
        if kalan < 0.35 and durum['ilk'] is not None: a = 1 - kalan / 0.35; out = out * (1 - a) + durum['ilk'] * a
        return out

    gv = klasor / '_gezi_v.mp4'
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', str(gv)], stdin=subprocess.PIPE)
    kapak = None
    for k in range(N):
        fr = np.clip(kare(k), 0, 255).astype(np.uint8); pr.stdin.write(fr.tobytes())
        if k == int(1.5 * FPS): kapak = fr
    pr.stdin.close(); pr.wait()
    sure = N / FPS; vurus = float(sec['muzik_vurus'])
    gecici = klasor / '_gezi_tmp.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(gv), '-i', str(S_ / 'ses/gezio_ding.wav'), '-ss', f'{max(0, vurus - 2 * BEAT):.3f}', '-i', str(S_ / sec['muzik']),
                    '-filter_complex', f"[2:a]atrim=0:{sure:.3f},asetpts=PTS-STARTPTS,afade=t=in:st=0:d={2 * BEAT:.3f},volume=0.95[m];"
                                       f"[1:a][m]amix=inputs=2:normalize=0:duration=longest,atrim=0:{sure:.3f}[a]",
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(gecici)], check=True)
    gv.unlink(missing_ok=True); gecici.replace(klasor / 'gezi_reel_pro.mp4')
    Image.fromarray(cv2.cvtColor(kapak, cv2.COLOR_BGR2RGB)).save(klasor / 'kapak.jpg', quality=92)
    json.dump({'muzik': pathlib.Path(sec['muzik']).name, 'muzik_tur': sec['tur'], 'sure': round(sure, 1), 'tarz': 'v8-tatil', 'kanca': ' '.join(kanca),
               'yildiz': Y['ad'], 'netlik': NET, 'uyari': (["GÖRÜNTÜ FOTOĞRAF: hareketli video tercih edilir (reels_gezi.videolar)"] if all(x['foto'] for x in NET) else [])},
              open(klasor / 'gezi_reel_pro.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(f"Tatil Reels'i (V8) -> docs/{kimlik}/gezi_reel_pro.mp4 ({sure:.1f} sn, {len(PLAN)} sahne, {pathlib.Path(sec['muzik']).name})")

if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[a.index('--foto') + 1] if '--foto' in a else None)
