"""Lüks, sakin "havaalanı salonu / kabin" müziği (Yusuf 12.12: "luxury uçak sesleri gibi, kafa ezen ses olmasın").
Kodla bestelenir (ElevenLabs yok): maj7 pad akorları, yumuşak elektrik piyano arpeji, derin bas, çok hafif shaker,
alttan jet motoru uğultusu (filtrelenmiş gürültü), başta kalkış "whoosh"u.
Kullanım: python beste_luks.py <çıktı.mp3> [süre_sn]"""
import sys, subprocess, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt

SR = 44100
BPM = 84
V = 60 / BPM
rng = np.random.default_rng(11)

def hz(n): return 440.0 * 2 ** ((n - 69) / 12)

def rhodes(f, sure):
    L = int(sure * SR); t = np.arange(L) / SR
    tremolo = 1 + 0.08 * np.sin(2 * np.pi * 5.2 * t)
    s = (np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))  # FM çan tınısı
         + 0.25 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 2.5))
    env = np.minimum(1, t / 0.006) * np.exp(-t * 1.6)
    return s * env * tremolo

def pad(fs, sure):
    L = int(sure * SR); t = np.arange(L) / SR; s = np.zeros(L)
    for f in fs:
        for dt in (-0.07, 0.0, 0.07):
            ff = f * 2 ** (dt / 12)
            s += np.sin(2 * np.pi * ff * t) + 0.18 * np.sin(2 * np.pi * 2 * ff * t + 0.3)
    att = min(1.2, sure / 3)
    env = np.minimum(1, t / att) * np.minimum(1, (sure - t) / att)
    return s / (len(fs) * 3) * env

def bas(f, sure):
    L = int(sure * SR); t = np.arange(L) / SR
    return np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.02) * np.exp(-t * 0.9) * np.minimum(1, (sure - t) / 0.1)

def shaker(sure=0.12):
    L = int(sure * SR); n = rng.standard_normal(L)
    n = sosfilt(butter(2, 6000, "hp", fs=SR, output="sos"), n)
    t = np.arange(L) / SR
    return n * np.minimum(1, t / 0.01) * np.exp(-t * 35)

def jet(sure):
    """Kabin/jet motoru uğultusu: alçak geçiren filtreli gürültü, yavaş dalgalanma."""
    L = int(sure * SR); n = rng.standard_normal(L)
    n = sosfilt(butter(3, 380, "lp", fs=SR, output="sos"), n)
    n2 = sosfilt(butter(2, [1800, 4200], "bp", fs=SR, output="sos"), rng.standard_normal(L)) * 0.12
    t = np.arange(L) / SR
    return (n / (np.abs(n).max() + 1e-9) + n2) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.09 * t))

def whoosh(sure=2.6):
    """Kalkış: gürültü yükselip açılır (filtre süpürmesi taklidi: iki bandın karışımı)."""
    L = int(sure * SR); t = np.arange(L) / SR; n = rng.standard_normal(L)
    lo = sosfilt(butter(2, 500, "lp", fs=SR, output="sos"), n); hi = sosfilt(butter(2, 2500, "lp", fs=SR, output="sos"), n)
    p = np.clip(t / sure, 0, 1)
    s = lo * (1 - p) + hi * p
    env = np.sin(np.pi * np.clip(t / sure, 0, 1)) ** 1.5
    return s / (np.abs(s).max() + 1e-9) * env

def koy(b, s, t, k):
    i = int(t * SR)
    if i >= len(b): return
    j = min(len(b), i + len(s)); b[i:j] += s[: j - i] * k

def yap(sure):
    L = int((sure + 3) * SR)
    pd = np.zeros(L); ep = np.zeros(L); bs = np.zeros(L); dr = np.zeros(L)
    # Fmaj7 – Em7 – Dm9 – Cmaj7/G (yumuşak, "lüks salon")
    akor = [([53, 57, 60, 64], 41, [65, 69, 72, 76]), ([52, 55, 59, 62], 40, [64, 67, 71, 74]),
            ([50, 53, 57, 60, 64], 38, [62, 65, 69, 72]), ([48, 52, 55, 59], 43, [60, 64, 67, 71])]
    olcu = 4 * V
    for o in range(int(np.ceil(sure / olcu)) + 1):
        t0 = o * olcu; pn, bn, arp = akor[o % 4]
        koy(pd, pad([hz(n) for n in pn], olcu + 0.6), t0, 0.30)
        koy(bs, bas(hz(bn), olcu * 0.95), t0, 0.40)
        if o >= 1:   # arpej ilk ölçüden sonra
            desen = [0, 2, 1, 3, 2, 1, 3, 2] if o % 2 else [0, 1, 2, 3, 2, 3, 1, 2]
            for k, d in enumerate(desen):
                koy(ep, rhodes(hz(arp[d]), 1.6), t0 + k * V / 2 + (0.012 if k % 2 else 0), 0.16 if k % 2 else 0.20)
        if o >= 2:
            for k in range(8): koy(dr, shaker(), t0 + k * V / 2 + (0.03 if k % 2 else 0), 0.035 if k % 2 else 0.02)
    # yankı (geniş salon)
    ir_L = int(2.4 * SR); ir = rng.standard_normal(ir_L) * np.exp(-np.arange(ir_L) / SR * 2.4)
    ir /= np.sqrt((ir ** 2).sum()) * 6
    islak = fftconvolve(ep + 0.5 * pd, ir)[:L]
    mix = pd + ep + bs + dr + islak * 0.55
    mix += jet(L / SR) * 0.055
    koy(mix, whoosh(), 0.0, 0.10)
    mix = mix[: int(sure * SR)]
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)
    mix /= np.abs(mix).max() + 1e-9; mix *= 0.88
    sag = np.concatenate([np.zeros(int(0.014 * SR)), mix])[: len(mix)]
    return np.stack([mix, 0.8 * sag + 0.2 * mix], 1)

def kabin_ding():
    """Uçak kabini 'bing-bong' ikaz sesi: iki yumuşak çan notası (yüksek → alçak)."""
    def can(f, sure):
        L = int(sure * SR); t = np.arange(L) / SR
        s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t * 4) + 0.12 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 8)
        return s * np.minimum(1, t / 0.004) * np.exp(-t * 2.2)
    a = can(hz(76), 1.6); b = can(hz(72), 1.8)
    out = np.zeros(int(2.4 * SR)); out[: len(a)] += a; i = int(0.42 * SR); out[i:i + len(b)] += b
    return out / np.abs(out).max()

if __name__ == "__main__":
    cikti = sys.argv[1]; sure = float(sys.argv[2]) if len(sys.argv) > 2 else 40
    st = yap(sure)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k", cikti],
                   input=(st * 32767).astype(np.int16).tobytes(), check=True)
    print("yazıldı", cikti)
