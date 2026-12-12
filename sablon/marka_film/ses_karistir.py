"""Marka filmi sesi: kodla bestelenmiş müzik + arayüz efektleri (tık, ding, damga). ElevenLabs yok.
Kullanım: python ses_karistir.py <sessiz.mp4> <müzik.mp3> <çıktı.mp4>"""
import sys, subprocess, numpy as np, pathlib
SR = 44100
KOK = pathlib.Path(__file__).resolve().parents[2]
def oku(yol):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-f", "s16le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.int16).reshape(-1, 2).astype(np.float32) / 32768
def tak():
    import importlib.util
    sp = importlib.util.spec_from_file_location("ds", KOK / "damga_ses.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    s = m.tak().astype(np.float32); return np.stack([s, s], 1)
video, muzik, cikti = sys.argv[1:4]
sure = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], capture_output=True, text=True).stdout)
L = int(sure * SR); mix = np.zeros((L, 2), np.float32)
m = oku(muzik)[:L]; m = m * 0.75
f = np.minimum(1, np.arange(len(m)) / (0.4 * SR)) * np.minimum(1, (len(m) - np.arange(len(m))) / (2.5 * SR))
mix[: len(m)] += m * f[:, None]
S = KOK / "sablon" / "ses"
tik = [oku(S / f"px_tik{i}.wav") for i in range(6)]; damga = tak() * 0.6
import importlib.util
_sp = importlib.util.spec_from_file_location("bl", KOK / "beste_luks.py"); _m = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(_m)
_c = _m.kabin_ding().astype(np.float32); ding = gding = np.stack([_c, _c], 1)
def koy(sig, t, k):
    i = int(t * SR); j = min(L, i + len(sig)); mix[i:j] += sig[: j - i] * k
H = 3.0   # baştaki kanca süresi
T = dict(s2=3.4 + H, s3=10.2 + H, s4=14.6 + H, s5=19.6 + H, s6=26.0 + H)
for i in range(4, 30, 4): koy(tik[i % 6], H - 0.3 + i * 0.075, 0.12)   # çok hafif
for a in (0.95, 1.9): koy(tik[3], a, 0.22)   # kanca kartı dönüyor            # sekmeler açılıyor
koy(ding, T["s3"] + 0.35, 0.45)                                                 # en ucuz gün bulundu
for a in (0.9, 1.8, 2.7): koy(tik[2], T["s4"] + a, 0.3)                         # kontrol işaretleri
koy(damga, T["s4"] + 3.6, 0.7)                                                  # DOĞRULANDI damgası
koy(gding, T["s5"] + 1.2, 0.4)                                                  # paylaşım bildirimi
koy(tik[4], T["s5"] + 3.4, 0.25)                                                 # kanal mesajı
koy(tik[1], T["s6"] + 3.1, 0.35)                                                 # takip et tıkı
mix = np.tanh(mix * 1.0) / np.tanh(1.0); mix *= 0.9 / max(1e-6, np.abs(mix).max())
raw = pathlib.Path("/tmp/marka_ses.raw"); raw.write_bytes((mix * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", cikti], check=True)
print("yazıldı", cikti)
