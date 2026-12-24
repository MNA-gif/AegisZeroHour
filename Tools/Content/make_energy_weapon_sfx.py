"""Vektor and ARC-9 (GDD §6.1, energy weapons): ElevenLabs takes (24.12.2026, flow 5CYIjH95SFuX1Ji22Aqf) -> Tools/Content/Audio/EnergyWeapons.

Cuts the silent start, shortens the tails (Vektor 750 rpm, ARC-9 300 rpm) and brings every sound to the loudness of the one it replaces.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_energy_weapon_sfx.py <folder with the 48 kHz mono takes>
then: Tools/Content/setup_energy_weapon_sound.py in the editor.
"""
import array, math, os, sys, wave

OUT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "EnergyWeapons"), 48000
os.makedirs(OUT, exist_ok=True)
#            take: start gate (part of the peak), length s, fade s, loudest 50 ms in dB
SOUNDS = {"Vektor_Fire_01": (.2, .42, .28, -7), "Vektor_Fire_02": (.2, .42, .28, -7), "Vektor_Fire_03": (.2, .42, .28, -7),
          "ARC9_Fire_01": (.3, .75, .45, -8), "ARC9_Fire_02": (.3, .75, .45, -8), "ARC9_Fire_03": (.3, .75, .45, -8),
          "Energy_CellOut": (.1, .7, .3, -24), "Energy_CellIn": (.1, .5, .25, -22), "Energy_Dry": (.1, .3, .15, -18),
          "Vektor_Charge": (.2, .85, .35, -24), "ARC9_Charge": (.2, .85, .35, -24)}


def loud(y):
    n = RATE // 20
    return max(math.sqrt(sum(v * v for v in y[i:i + n]) / n) for i in range(0, max(1, len(y) - n), n // 4))


for name, (gate, length, fade, level) in SOUNDS.items():
    with wave.open(os.path.join(sys.argv[1], name + ".wav"), "rb") as w:
        assert w.getframerate() == RATE and w.getnchannels() == 1, name
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
    x = [v / 32768 for v in a]; g = gate * max(map(abs, x)); s = max(0, next(i for i, v in enumerate(x) if abs(v) > g) - 96)
    y, n = x[s:s + int(length * RATE)], int(fade * RATE)
    y = [v * min(1.0, i / 48, (len(y) - 1 - i) / n) for i, v in enumerate(y)]
    want, k = 10 ** (level / 20), 1.0
    for _ in range(6):                                        # the limiter (tanh) takes some loudness away: repeat
        k *= want / loud([math.tanh(v * k) for v in y])
    y = [.97 * math.tanh(v * k) for v in y]
    with wave.open(os.path.join(OUT, "SFX_" + name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array("h", (int(v * 32767) for v in y)).tobytes())
    print("%-16s cut %3.0f ms, %.2f s, gain %+.1f dB, peak %.2f, loudest at %.0f ms" % (name, 1000 * s / RATE, len(y) / RATE, 20 * math.log10(k), max(map(abs, y)), 1000 * max(range(len(y)), key=lambda i: abs(y[i])) / RATE))
