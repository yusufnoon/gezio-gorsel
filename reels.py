"""Gezio Reels üretici: docs/<kimlik>/1..4.jpg -> docs/<kimlik>/reel.mp4 (1080x1920, ~11 sn)
Her slayt bulanık arka planın önünde yavaşça yakınlaşır, slaytlar arasında yumuşak geçiş olur.
Müzik telifsizdir: burada üretilen sade bir akor altlığı (dışarıdan şarkı kullanılmaz).
Kullanım: python reels.py <kimlik>"""
import sys, pathlib, subprocess, math, wave, struct
import json
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw, ImageFont

KOK = pathlib.Path(__file__).parent
W, H, FPS = 1080, 1920, 30
SURE = [3.2, 2.6, 2.6, 2.8]          # her slaytın ekranda kalma süresi (sn)
GECIS = 0.35                          # çapraz geçiş (sn)
GEN = 960                             # slayt genişliği (Reels arayüzü kenarları kapatmasın)
UST = 250                             # slaytın üst boşluğu (altta açıklama yazısına yer kalsın)

def kare(slayt):
    """Bir slayt için arka plan + ön plan hazırla."""
    arka = slayt.copy()
    o = max(W / arka.width, H / arka.height)
    arka = arka.resize((math.ceil(arka.width * o), math.ceil(arka.height * o)), Image.LANCZOS)
    x, y = (arka.width - W) // 2, (arka.height - H) // 2
    arka = arka.crop((x, y, x + W, y + H)).filter(ImageFilter.GaussianBlur(40))
    arka = ImageEnhance.Brightness(arka).enhance(0.55)
    return arka

def baslik_ekle(arka, V):
    """Üst kısma kanca yazısı: 'Atina'ya 1.671 TL!' ve altına rota."""
    if not V: return arka
    d = ImageDraw.Draw(arka)
    f1 = ImageFont.truetype(str(KOK / "sablon/font/baloo-2-800.ttf"), 76)
    f2 = ImageFont.truetype(str(KOK / "sablon/font/nunito-800.ttf"), 36)
    if V.get("tip") == "ozet":
        ust = f"{V.get('baslik') or 'Haftanın'} en ucuz uçuşlar"
        alt = f"{V.get('enucuz','')} TL'den başlayan {len(V.get('liste', []))} rota · kaydet" if V.get("enucuz") else "Kaydır, rotanı seç, kaydet"
    else:
        ust = f"{V.get('varisYa') or V.get('varis','')} {V.get('fiyat','')} TL!"
        alt = f"{V.get('kalkis','')} - {V.get('varis','')} · {str(V.get('yon','')).lower()}"
        if V.get("normal"): alt += f" · normalde ~{V['normal']} TL"
    for metin, font, y, renk in ((ust, f1, 70, (255, 255, 255)), (alt, f2, 172, (254, 140, 1))):
        while d.textlength(metin, font=font) > W - 80 and font.size > 24:
            font = ImageFont.truetype(font.path, font.size - 2)
        x = (W - d.textlength(metin, font=font)) / 2
        d.text((x + 2, y + 3), metin, font=font, fill=(0, 0, 0))
        d.text((x, y), metin, font=font, fill=renk)
    return arka

def cerceve(slayt, arka, t):
    """t: 0..1 arası ilerleme; slayt %0'dan %4'e yavaşça büyür."""
    z = 1 + 0.04 * t
    g = int(GEN * z); h = int(slayt.height * g / slayt.width)
    on = slayt.resize((g, h), Image.BILINEAR)
    k = arka.copy()
    k.paste(on, ((W - g) // 2, UST - (h - int(slayt.height * GEN / slayt.width)) // 2))
    return k

def muzik(yol, sure):
    """Telifsiz, sade bir akor altlığı (Am - F - C - G) üret."""
    sr = 44100
    akor = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [130.81, 196.0, 261.63], [196.0, 246.94, 293.66]]
    n = int(sr * sure); bolum = n / len(akor)
    with wave.open(str(yol), "w") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        veri = bytearray()
        for i in range(n):
            a = akor[min(int(i / bolum), len(akor) - 1)]
            t = i / sr
            yerel = (i % bolum) / sr
            zarf = min(1, yerel / 0.4) * (0.75 + 0.25 * math.cos(2 * math.pi * yerel / 2.8))
            s = sum(math.sin(2 * math.pi * f * t) + 0.3 * math.sin(4 * math.pi * f * t) for f in a)
            arp = a[int(t * 4) % 3] * 2
            s += 0.5 * math.sin(2 * math.pi * arp * t) * math.exp(-((t * 4) % 1) * 3)
            genel = min(1, t / 0.8, (sure - t) / 1.0)
            v = int(max(-1, min(1, s * 0.09 * zarf * genel)) * 32767)
            veri += struct.pack("<hh", v, v)
        w.writeframes(bytes(veri))

def main(kimlik):
    klasor = KOK / "docs" / kimlik
    slaytlar = [Image.open(klasor / f"{i}.jpg").convert("RGB") for i in range(1, 5) if (klasor / f"{i}.jpg").exists()]
    if not slaytlar: raise SystemExit("slayt yok")
    sureler = SURE[:len(slaytlar)]
    try: V = json.load(open(klasor / 'veri.json', encoding='utf-8'))
    except Exception: V = None
    arkalar = [baslik_ekle(kare(s), V) for s in slaytlar]
    toplam = sum(sureler) - GECIS * (len(slaytlar) - 1)
    ses = klasor / "_muzik.wav"; muzik(ses, toplam)
    cikti = klasor / "reel.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", str(ses), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(cikti)], stdin=subprocess.PIPE)
    baslangic = []; t0 = 0
    for d in sureler: baslangic.append(t0); t0 += d - GECIS
    for f in range(int(toplam * FPS)):
        t = f / FPS
        aktif = [i for i, b in enumerate(baslangic) if b <= t < b + sureler[i]]
        kareler = []
        for i in aktif:
            ilerleme = (t - baslangic[i]) / sureler[i]
            kareler.append((i, cerceve(slaytlar[i], arkalar[i], ilerleme)))
        if len(kareler) == 2:
            (i, a), (j, b) = kareler
            oran = min(1, (t - baslangic[j]) / GECIS)
            k = Image.blend(a, b, oran)
        else:
            k = kareler[0][1]
        ff.stdin.write(k.tobytes())
    ff.stdin.close(); ff.wait(); ses.unlink()
    if ff.returncode: raise SystemExit("ffmpeg hatası")
    print(f"Reels üretildi -> docs/{kimlik}/reel.mp4 ({toplam:.1f} sn)")

if __name__ == "__main__":
    main(sys.argv[1])
