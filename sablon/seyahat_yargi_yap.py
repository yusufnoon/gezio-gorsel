"""Gezio · 'Seyahat eden insanlar daha az yargılar' Reels'i (Yusuf 28.12 onaylı senaryo).
Klipler Pexels (ücretsiz) + gezio-gorsel sablon/yerel. 1080x1920, 30 fps, HD."""
import sys, subprocess, json, pathlib
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, '/home/claude/gezio-gorsel')
import gezio_kimlik as G

K = pathlib.Path('/home/claude/seyahat'); H = K / 'ham'; ARA = K / 'ara'; ARA.mkdir(exist_ok=True)
W, Hh, FPS, XF = 1080, 1920, 30, 0.3
LORA = '/home/claude/gezio-gorsel/sablon/font/Lora-Variable.ttf'
def lora(b, v='SemiBold'):
    f = ImageFont.truetype(LORA, b); f.set_variation_by_name(v); return f
TUR = (255, 160, 70)

# (klip, başlangıç sn, süre, kırpma: 'orta' | x-oranı, hız, satırlar, vurgu satır no'ları)
SAH = [
 ('ucak_kanat.mp4', 2.0, 3.0, 'orta', 1, ['Seyahat eden insanlar', 'daha az yargılar.'], [1]),
 ('p3551155.mp4', 3.0, 2.6, 'orta', 1, ['Daha iyi insan', 'oldukları için değil…'], []),
 ('p30880686.mp4', 1.5, 3.0, 'orta', 1, ['…“normal”in her yerde', 'başka olduğunu', 'gördükleri için.'], [2]),
 ('tokyo_shibuya.mp4', 3.0, 3.0, 'orta', 1, ['Japonya’da bahşiş bırakmak', 'çoğu yerde', 'kabalık sayılır.'], []),
 ('p13402196.mp4', 3.0, 3.0, 0.5, 1, ['Bulgaristan’da başını', 'aşağı yukarı sallamak', '“hayır” demektir.'], []),
 ('p29047656.mp4', 2.0, 2.8, 'orta', 1, ['Bizde ise “hayır” demek için', 'kaş kaldırılır.'], [1]),
 ('p35429021.mp4', 18.0, 3.0, 0.84, 1, ['İspanya’da akşam yemeği', 'çoğu zaman', 'saat 22.00’de yenir.'], []),
 ('p29744569.mp4', 0.0, 2.8, 'orta', 0.9, ['Tayland’da birinin başına', 'dokunmak saygısızlıktır.'], []),
 ('ucak_kanat.mp4', 8.0, 4.8, 'orta', 1, ['Gördükçe anlarsın:', 'kimse yanlış değil,', 'sadece farklı.'], [2]),
]
CTA = 'Bunu gezmeyi seven birine gönder.'

def klip_hazirla(i, s):
    ad, ss, sure, kr, hiz, *_ = s
    src = H / ad; out = ARA / f's{i}.mp4'
    if out.exists(): return out
    w, h = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(src)]).decode().strip().split(','))
    cw = min(w, round(h * 9 / 16)); ch = round(cw * 16 / 9)
    x = (w - cw) // 2 if kr == 'orta' else int(max(0, min(w - cw, kr * w - cw / 2)))
    kaynak_sure = sure * hiz + 0.1
    vf = f'crop={cw}:{ch}:{x}:{(h - ch) // 2},scale={W}:{Hh}:flags=lanczos,setpts=PTS/{hiz},fps={FPS},format=yuv420p'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(ss), '-t', str(kaynak_sure), '-i', str(src), '-vf', vf, '-t', str(sure), '-an',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', str(out)], check=True)
    return out

def yazi_png(i, satirlar, vurgu, cta=False):
    im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = lora(70);
    while max(d.textlength(s, font=f) for s in satirlar) > 900: f = lora(f.size - 2)
    ara = int(f.size * 1.28); y0 = 880 - (len(satirlar) - 1) * ara / 2
    # okunurluk için yumuşak koyu bant
    band = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    bd.rounded_rectangle((70, y0 - ara * .9, W - 70, y0 + (len(satirlar) - 1) * ara + ara * .9), 60, fill=(0, 0, 0, 38))
    im.alpha_composite(band.filter(ImageFilter.GaussianBlur(45)))
    gol = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); gd = ImageDraw.Draw(gol)
    for k, s in enumerate(satirlar): gd.text((W / 2, y0 + k * ara + 3), s, font=f, fill=(0, 0, 0, 120), anchor='mm')
    im.alpha_composite(gol.filter(ImageFilter.GaussianBlur(5)))
    for k, s in enumerate(satirlar):
        d.text((W / 2, y0 + k * ara), s, font=f, fill=(TUR + (255,)) if k in vurgu else (255, 255, 255, 255), anchor='mm', stroke_width=2, stroke_fill=(20, 24, 34, 120))
    if cta:
        fc = G.IS(36); ty = y0 + (len(satirlar) - 1) * ara + 150
        tw = d.textlength(CTA, font=fc) + 64
        d.rounded_rectangle((W / 2 - tw / 2, ty - 34, W / 2 + tw / 2, ty + 34), 34, fill=(255, 255, 255, 235))
        d.text((W / 2, ty), CTA, font=fc, fill=(16, 28, 48, 255), anchor='mm')
    p = ARA / f'y{i}{"c" if cta else ""}.png'; im.save(p); return p

def logo_png():
    im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); G.logo_ortala(im, 'bilet', 288, 170); p = ARA / 'logo.png'; im.save(p); return p

def main(muzik, cikti, ses=0.75):
    klipler = [klip_hazirla(i, s) for i, s in enumerate(SAH)]
    sur = [s[2] for s in SAH]
    bas = [0.0]
    for d in sur[:-1]: bas.append(bas[-1] + d - XF)
    TOPLAM = bas[-1] + sur[-1]
    girdi = []; [girdi.extend(['-i', str(k)]) for k in klipler]
    fl = []; son = '[0:v]'
    for i in range(1, len(klipler)):
        fl.append(f'{son}[{i}:v]xfade=transition=fade:duration={XF}:offset={bas[i]:.3f}[x{i}]'); son = f'[x{i}]'
    n = len(klipler); ek = []
    # yazılar
    for i, s in enumerate(SAH):
        t0 = bas[i] + (0.25 if i else 0.0); t1 = bas[i] + sur[i] - 0.2
        ek.append((yazi_png(i, s[5], s[6]), t0, t1))
    son_i = len(SAH) - 1; t_cta = bas[son_i] + 2.0
    # son sahnede CTA'lı yazı, CTA 2,3 sn sonra
    ek[-1] = (ek[-1][0], ek[-1][1], t_cta + 0.01)
    ek.append((yazi_png(son_i, SAH[-1][5], SAH[-1][6], cta=True), t_cta, TOPLAM + 1))
    for j, (p, t0, t1) in enumerate(ek):
        girdi += ['-loop', '1', '-t', f'{TOPLAM:.2f}', '-i', str(p)]
        idx = n + j; fi = 0.35 if j < len(ek) - 1 or True else 0.35
        fade_out = f',fade=t=out:st={t1 - 0.3:.2f}:d=0.3:alpha=1' if t1 < TOPLAM else ''
        fade_in = f'fade=t=in:st={t0:.2f}:d=0.35:alpha=1' if not (j == len(ek) - 1) else f'fade=t=in:st={t0:.2f}:d=0.4:alpha=1'
        if j == 0: fade_in = 'null'   # kanca ilk karede görünür
        if j == len(ek) - 2: fade_out = f',fade=t=out:st={t1:.2f}:d=0.01:alpha=1'
        fl.append(f'[{idx}:v]format=rgba,{fade_in}{fade_out}[t{j}]')
        fl.append(f'{son}[t{j}]overlay=0:0:shortest=0[o{j}]'); son = f'[o{j}]'
    girdi += ['-loop', '1', '-t', f'{TOPLAM:.2f}', '-i', str(logo_png())]
    fl.append(f'{son}[{n + len(ek)}:v]overlay=0:0[ov]')
    mi = n + len(ek) + 1
    girdi += ['-i', muzik]
    fl.append(f'[{mi}:a]atrim=0:{TOPLAM:.2f},afade=t=in:st=0:d=0.6,afade=t=out:st={TOPLAM - 1.8:.2f}:d=1.8,volume={ses}[a]')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *girdi, '-filter_complex', ';'.join(fl), '-map', '[ov]', '-map', '[a]', '-t', f'{TOPLAM:.2f}',
                    '-r', str(FPS), '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                    '-movflags', '+faststart', cikti], check=True)
    print('bitti', cikti, round(TOPLAM, 2), 'sn')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
