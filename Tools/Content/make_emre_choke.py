"""Emre is choked by Vural (Ch4 rotunda scene): one ElevenLabs take with Emre's voice (Efe, eleven_v4, 24.12.2026) -> Tools/Content/Audio/Ch4/VO_Emre_Choke_*.

The take has long gaps between the gasps: the strongest ones are put close together. 01 = while he is held (22.35 s .. first shot), 02 = weak, after the shots.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_emre_choke.py <48 kHz mono wav of Audio/Ch4/VO_Emre_Choke_take.mp3>
then: Tools/Content/setup_vural_shield_sound.py in the editor.
"""
import array, math, os, sys, wave

OUT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Ch4"), 48000
#           pieces of the take (start, end s), loudest 50 ms in dB
SOUNDS = {"01": ([(0.02, .88), (2.07, 2.7), (4.09, 4.68)], -13), "02": ([(8.28, 9.0)], -18)}

with wave.open(sys.argv[1], "rb") as w:
    assert w.getframerate() == RATE and w.getnchannels() == 1
    a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
for name, (pieces, level) in SOUNDS.items():
    y = []
    for s, e in pieces:
        x = [v / 32768 for v in a[int(s * RATE):int(e * RATE)]]; n = RATE // 50
        y += [v * min(1.0, i / 240, (len(x) - 1 - i) / n) for i, v in enumerate(x)]
    n = RATE // 20
    k = 10 ** (level / 20) / max(math.sqrt(sum(v * v for v in y[i:i + n]) / n) for i in range(0, len(y) - n, n // 4))
    y = [.97 * math.tanh(v * k) for v in y]
    with wave.open(os.path.join(OUT, "VO_Emre_Choke_%s.wav" % name), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array("h", (int(v * 32767) for v in y)).tobytes())
    print(name, "%.2f s, gain %+.1f dB, peak %.2f" % (len(y) / RATE, 20 * math.log10(k), max(map(abs, y))))
