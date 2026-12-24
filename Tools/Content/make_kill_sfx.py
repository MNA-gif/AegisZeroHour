"""Kill confirmation (GDD §4.3): body thump + bone crack, short and dry. It replaces Lyra's "robot destroyed" crackle (Nebil 24.12.2026).

Mixes sounds that are already in the project. Run: <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_kill_sfx.py
then: Tools/Content/setup_kill_sound.py in the editor.
"""
import array, math, os, wave

ROOT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio"), 48000
LENGTH, FADE, PEAK, CRACK = 0.45, 0.25, 0.8, 0.55              # s, s, highest sample, bone crack against the thump
os.makedirs(os.path.join(ROOT, "Kill"), exist_ok=True)


def load(name):
    with wave.open(os.path.join(ROOT, name + ".wav"), "rb") as w:
        assert w.getsampwidth() == 2, name
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes())); a = a[::w.getnchannels()]; r = w.getframerate()
    y = []
    for i in range(int(LENGTH * RATE)):                       # linear resample, zeros after the end
        p = i * r / RATE; k = int(p)
        y.append((a[k] + (a[k + 1] - a[k]) * (p - k)) / 32768 if k + 1 < len(a) else 0.0)
    return y


thump = load("SFX_Glory_Punch")
for n in range(1, 5):
    y = [t + CRACK * c for t, c in zip(thump, load("Gore/SFX_Gore_BoneCrack_%02d" % n))]
    g, f = PEAK / max(map(abs, y)), FADE * RATE
    y = [v * g * min(1.0, (len(y) - 1 - i) / f) for i, v in enumerate(y)]
    with wave.open(os.path.join(ROOT, "Kill", "SFX_Kill_%02d.wav" % n), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array("h", (int(v * 32767) for v in y)).tobytes())
    print("SFX_Kill_%02d" % n, "gain %.2f" % g)
