"""Özel Reels (REEL-…) kapağını V8 diliyle yeniden üretir (kural 14) ve videonun ilk karesi olarak ekler:
docs/<kimlik>/kapak.jpg (eskisi kapak_eski.jpg) + ozel_reel_kapakli.mp4 (ilk 0,1 sn kapak; TikTok/Shorts ilk kareyi kapak alır).
Kullanım: python ozel_kapak.py <kimlik>"""
import sys, json, shutil, pathlib, subprocess, tempfile
KOK = pathlib.Path(__file__).parent
def main(kimlik):
    kl = KOK / "docs" / kimlik; S = json.load(open(kl / "ozel.json", encoding="utf-8"))
    import ozel_reels
    gk = pathlib.Path(tempfile.mkdtemp())
    v0 = S["videolar"][0]
    ozel_reels.video_indir(v0, gk / f"v_{v0}.mp4", kx=(S.get("kirp") or {}).get(str(v0)))
    if (kl / "kapak.jpg").exists() and not (kl / "kapak_eski.jpg").exists(): shutil.copy(kl / "kapak.jpg", kl / "kapak_eski.jpg")
    ozel_reels.kapak_yap(S, gk, kl)
    src = kl / "ozel_reel.mp4"
    if src.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", "0.1", "-framerate", "30", "-i", str(kl / "kapak.jpg"),
                        "-f", "lavfi", "-t", "0.1", "-i", "anullsrc=r=44100:cl=stereo", "-i", str(src), "-filter_complex",
                        "[0:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[k];[2:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[v];"
                        "[2:a]aresample=44100,aformat=channel_layouts=stereo[a2];[k][1:a][v][a2]concat=n=2:v=1:a=1[ov][oa]",
                        "-map", "[ov]", "-map", "[oa]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", str(kl / "ozel_reel_kapakli.mp4")], check=True)
    print("özel kapak ->", kl / "kapak.jpg")
if __name__ == "__main__": main(sys.argv[1])
