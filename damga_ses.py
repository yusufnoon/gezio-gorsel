"""Damga sesi (kodla, ElevenLabs yok): videonun verilen anlarına "tak" sesi ekler.
Kullanım: python damga_ses.py <video.mp4> <an1,an2,...>  → videonun sesine karıştırır (yerinde)."""
import sys, subprocess, numpy as np, pathlib
SR = 44100
def tak():
    L = int(0.45 * SR); t = np.arange(L) / SR; rng = np.random.default_rng(3)
    govde = np.sin(2 * np.pi * (70 + 60 * np.exp(-t * 40)) * t) * np.exp(-t * 14)          # tok gövde
    klik = rng.standard_normal(L) * np.exp(-t * 90) * 0.6                                     # lastik/kâğıt çarpması
    kagit = np.convolve(rng.standard_normal(L), np.ones(30) / 30, "same") * np.exp(-t * 25) * 1.2  # kâğıt hışırtısı
    s = govde * 0.9 + klik + kagit
    return s / np.abs(s).max()
def main(video, anlar):
    sure = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], capture_output=True, text=True).stdout)
    buf = np.zeros(int((sure + 1) * SR)); s = tak()
    for a in anlar:
        i = int(a * SR); buf[i:i + len(s)] += s[: len(buf) - i]
    buf = np.clip(buf * 0.8, -1, 1)
    st = np.stack([buf, buf], 1)
    wav = pathlib.Path("/tmp/damga_ses.raw"); wav.write_bytes((st * 32767).astype(np.int16).tobytes())
    gecici = pathlib.Path(video).with_suffix(".sesli.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", str(wav),
                    "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(gecici)], check=True)
    gecici.replace(video)
if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2].split(",")])
