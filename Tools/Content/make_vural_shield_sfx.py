"""Vural throws Emre (Ch4 rotunda scene): ElevenLabs takes (24.12.2026, flow CYwEIWCTP44CTJVR7cWp) -> Tools/Content/Audio/Ch4.

Shield on + body hits it, shield bursts, grab, throw, landing. Cuts the silent start, sets the length and the loudness; the burst dies down faster than the take.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_vural_shield_sfx.py <folder with the 48 kHz mono takes>
then: Tools/Content/setup_vural_shield_sound.py in the editor.
"""
import array, math, os, sys, wave

OUT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Ch4"), 48000
os.makedirs(OUT, exist_ok=True)
#            take: start gate (part of the peak), length s, fade s, loudest 50 ms in dB, time constant of the extra decay after 0.3 s (0 = none)
SOUNDS = {"Shield_Up": (.1, 1.1, .3, -8, 0), "Shield_Burst": (.1, 2.2, .8, -6.5, .55), "Grab": (.1, .6, .2, -16, 0), "Throw": (.05, .75, .2, -13, 0), "Land": (.2, 1.25, .5, -7, 0)}


def loud(y):
    n = RATE // 20
    return max(math.sqrt(sum(v * v for v in y[i:i + n]) / n) for i in range(0, max(1, len(y) - n), n // 4))


for name, (gate, length, fade, level, decay) in SOUNDS.items():
    with wave.open(os.path.join(sys.argv[1], name + ".wav"), "rb") as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1, name
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
    x = [v / 32768 for v in a]; g = gate * max(map(abs, x)); s = max(0, next(i for i, v in enumerate(x) if abs(v) > g) - 96)
    y, n = x[s:s + int(length * RATE)], int(fade * RATE)
    y = [v * min(1.0, i / 48, (len(y) - 1 - i) / n) for i, v in enumerate(y)]
    if decay: y = [v * math.exp(-max(0.0, i / RATE - .3) / decay) for i, v in enumerate(y)]
    want, k = 10 ** (level / 20), 1.0
    for _ in range(6):                                        # the limiter (tanh) takes some loudness away: repeat
        k *= want / loud([math.tanh(v * k) for v in y])
    y = [.97 * math.tanh(v * k) for v in y]
    with wave.open(os.path.join(OUT, "SFX_Vural_" + name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array("h", (int(v * 32767) for v in y)).tobytes())
    print("%-16s cut %3.0f ms, %.2f s, gain %+.1f dB, peak %.2f, loudest at %.0f ms" % (name, 1000 * s / RATE, len(y) / RATE, 20 * math.log10(k), max(map(abs, y)), 1000 * max(range(len(y)), key=lambda i: abs(y[i])) / RATE))
