"""Gezio Eczanesi için kodla bestelenmiş müzik (Yusuf 12.12: "Müzikleri sen kendin yap", ElevenLabs yok).
Hafif, eğlenceli, 112 BPM, Do majör: marimba ana melodi, pizzicato karşı ses, sıcak pad, bas, yumuşak davul.
Kullanım: python beste_eczane.py <çıktı.mp3> [süre_sn]"""
import sys, subprocess, numpy as np
from scipy.signal import fftconvolve

SR = 44100
import os
BPM = int(os.environ.get("BESTE_BPM", 112))
VURUS = 60 / BPM
rng = np.random.default_rng(7)

def nota(n):  # MIDI → Hz
    return 440.0 * 2 ** ((n - 69) / 12)

def zarf(L, a=0.005, d=0.25, s=0.0, r=0.05):
    t = np.arange(L) / SR
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-3)))
    rel = int(r * SR)
    if rel and L > rel: e[-rel:] *= np.linspace(1, 0, rel)
    return e

def marimba(f, sure, hiz=1.0):
    L = int(sure * SR); t = np.arange(L) / SR
    s = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 18) + 0.15 * np.sin(2 * np.pi * f * 10 * t) * np.exp(-t * 40))
    return s * zarf(L, 0.002, 0.32 / hiz)

def pizz(f, sure):
    L = int(sure * SR); t = np.arange(L) / SR
    s = sum((0.6 ** k) * np.sin(2 * np.pi * f * (k + 1) * t) for k in range(6))
    return 0.5 * s * zarf(L, 0.003, 0.12)

def pad(fs, sure):
    L = int(sure * SR); t = np.arange(L) / SR; s = np.zeros(L)
    for f in fs:
        for dt in (-0.12, 0.0, 0.12):
            ff = f * 2 ** (dt / 12)
            s += np.sin(2 * np.pi * ff * t) + 0.3 * np.sin(2 * np.pi * 2 * ff * t)
    e = np.minimum(1, t / 0.4) * np.minimum(1, (sure - t) / 0.4)
    return s / (len(fs) * 3) * e

def bas(f, sure):
    L = int(sure * SR); t = np.arange(L) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return s * zarf(L, 0.004, 0.35, 0.25, 0.04)

def kick(sure=0.35):
    L = int(sure * SR); t = np.arange(L) / SR
    f = 50 + 90 * np.exp(-t * 35)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)

def shaker(sure=0.09):
    L = int(sure * SR); n = rng.standard_normal(L)
    n = np.diff(np.concatenate([[0], n]))  # tiz
    return n * zarf(L, 0.004, 0.03)

def clap(sure=0.25):
    L = int(sure * SR); n = rng.standard_normal(L); t = np.arange(L) / SR
    e = np.exp(-t * 22) * (1 + 0.6 * (np.sin(2 * np.pi * 90 * t) > 0.6))
    return n * e * 0.5

def koy(buf, sig, t, kazanc):
    i = int(t * SR)
    if i >= len(buf): return
    j = min(len(buf), i + len(sig)); buf[i:j] += sig[: j - i] * kazanc

def yap(sure):
    L = int((sure + 2) * SR)
    mel = np.zeros(L); kar = np.zeros(L); pd = np.zeros(L); bs = np.zeros(L); dr = np.zeros(L)
    # Akorlar (her biri 1 ölçü = 4 vuruş): C – Am – F – G
    akor = [(60, [48, 64, 67], 36), (57, [45, 60, 64], 33), (53, [53, 57, 60], 29), (55, [55, 59, 62], 31)]
    if os.environ.get("BESTE_AKOR") == "pop":   # Am – F – C – G (hikâye/marka filmi)
        akor = [(57, [45, 60, 64], 33), (53, [53, 57, 60], 29), (60, [48, 64, 67], 36), (55, [55, 59, 62], 31)]
    # Melodi deseni (8'lik nota adımları, None = sus): ölçü başına 8 adım
    motif = [
        [72, None, 76, 79, None, 76, 74, None],
        [72, None, 76, 81, None, 79, 76, None],
        [77, None, 76, 74, None, 72, 74, None],
        [74, 76, 79, None, 83, None, 79, None],
    ]
    motif2 = [
        [79, 76, 72, None, 76, None, 79, 84],
        [81, None, 79, 76, None, 72, 76, None],
        [77, 76, 77, 81, None, 79, 77, None],
        [79, None, 83, None, 86, 84, 83, 79],
    ]
    olcu = 4 * VURUS
    n_olcu = int(np.ceil(sure / olcu)) + 1
    for o in range(n_olcu):
        t0 = o * olcu
        kok, pad_notalar, bas_n = akor[o % 4]
        giris = o < 2   # ilk iki ölçü sade (kanca için)
        pd_sig = pad([nota(n) for n in pad_notalar], olcu + 0.3)
        koy(pd, pd_sig, t0, 0.22)
        # bas: 1 ve 3. vuruş + senkop
        for v, uz in ((0, 1.2), (2, 0.9), (3.5, 0.45)):
            if giris and v != 0: continue
            koy(bs, bas(nota(bas_n), uz * VURUS), t0 + v * VURUS, 0.55)
        # melodi
        desen = (motif if (o // 4) % 2 == 0 else motif2)[o % 4]
        for k, n in enumerate(desen):
            if n is None: continue
            koy(mel, marimba(nota(n), 0.9), t0 + k * VURUS / 2, 0.30 if not giris else 0.24)
        # pizzicato karşı ses (arpej), girişten sonra
        if not giris:
            arp = [pad_notalar[0] + 12, pad_notalar[1] + 12, pad_notalar[2] + 12, pad_notalar[1] + 12]
            for k in range(8):
                koy(kar, pizz(nota(arp[k % 4]), 0.3), t0 + k * VURUS / 2 + VURUS / 4, 0.10)
        # davul
        for v in range(4):
            if not giris or v == 0: koy(dr, kick(), t0 + v * VURUS, 0.75 if v in (0, 2) else 0.5)
            if not giris and v in (1, 3): koy(dr, clap(), t0 + v * VURUS, 0.35)
        if not giris:
            for k in range(8): koy(dr, shaker(), t0 + k * VURUS / 2 + (0.02 if k % 2 else 0), 0.10 if k % 2 else 0.06)
    # Yankı (kısa oda)
    ir_L = int(1.2 * SR); ir = rng.standard_normal(ir_L) * np.exp(-np.arange(ir_L) / SR * 4.5); ir /= np.abs(ir).sum() ** 0.5 * 18
    islak = fftconvolve(mel + 0.6 * kar + 0.4 * pd, ir)[:L]
    mix = mel + kar + pd + bs + dr + islak * 0.9
    # yumuşak sıkıştırma + normalize
    mix = np.tanh(mix * 1.4) / np.tanh(1.4)
    mix = mix[: int(sure * SR)]
    mix /= np.abs(mix).max() + 1e-9
    mix *= 0.89
    # hafif stereo (gecikme)
    sag = np.concatenate([np.zeros(int(0.011 * SR)), mix])[: len(mix)]
    return np.stack([mix, 0.85 * sag + 0.15 * mix], axis=1)

if __name__ == "__main__":
    cikti = sys.argv[1]; sure = float(sys.argv[2]) if len(sys.argv) > 2 else 40
    st = yap(sure)
    pcm = (st * 32767).astype(np.int16).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libmp3lame", "-b:a", "192k", cikti], input=pcm, check=True)
    print("yazıldı", cikti, sure, "sn")
