"""GDD §18.10 Voice loudness: every voice line at the same level, above the music (Karahan 21.12.2026).

The ElevenLabs takes sit at -13 .. -37 LUFS (median -27) while the music is at -12 .. -16: the lines drowned.
Chain: high-pass 80 Hz, compressor, gain to TARGET, limiter. Vural speaks over the radio: light band-pass.
Run:  python -I Tools/Content/master_vo.py <out folder>     (needs ffmpeg on the PATH; the MP3 sources stay as they are)
Then in the editor (PIE stopped):  VO_DIR = r"<out folder>"; exec(open(".../Tools/Content/import_mastered_vo.py").read())
"""
import glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

TARGET = -13.0          # LUFS; with the 0.35 music duck a line is ~10 dB above the music
RADIO = ("Vural",)       # Malik is skipped: his lines in the game are the dying versions (make_dying_vo.py)
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "VO")
COMP = "highpass=f=80,acompressor=threshold=-26dB:ratio=3.5:attack=6:release=120:makeup=1"
BAND = ",highpass=f=260,highpass=f=260,lowpass=f=4800,lowpass=f=4800"


def loudness(path, chain):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", chain + ",ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])


def master(path):
    name = os.path.splitext(os.path.basename(path))[0]
    chain = COMP + (BAND if name.split("_")[1] in RADIO else "")
    was = loudness(path, chain)
    # very short takes read too low (the gate needs 400 ms): never more than 26 dB up
    gain = max(-12.0, min(26.0, TARGET - was))
    out = os.path.join(sys.argv[1], name + ".wav")
    full = chain + ",volume=%.2fdB,alimiter=limit=0.89:attack=2:release=60:level=0" % gain
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", path, "-af", full, "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", out], check=True)
    return name, was, loudness(out, "anull")


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(master, sorted(f for f in glob.glob(os.path.join(SRC, "*.mp3")) if "VO_Malik_" not in f)))
    now = sorted(r[2] for r in res)
    print("lines", len(res), "| now min %.1f median %.1f max %.1f LUFS" % (now[0], now[len(now) // 2], now[-1]))
    print("off target:", [(n, round(b, 1)) for n, a, b in res if abs(b - TARGET) > 2.0])
