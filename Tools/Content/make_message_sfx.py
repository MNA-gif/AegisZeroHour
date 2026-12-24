"""GDD §7.1, the encrypted message at the end of Chapter 1: ElevenLabs takes (24.12.2026) -> Tools/Content/Audio/Message.

type.wav (flow YF1YLz759yDJaofkLckB) is cut into single keys, one per typed letter; sent.wav (flow cAILX0uX7Toq0r58pbgU) loses its silent start.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_message_sfx.py <folder with 48 kHz mono type.wav and sent.wav>
then: Tools/Content/setup_message_sound.py in the editor.
"""
import array, os, sys, wave

OUT, RATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio", "Message"), 48000
KEYS, KEY_LEN, SENT_LEN = 10, 0.10, 1.4                       # number of keys, seconds
os.makedirs(OUT, exist_ok=True)


def load(name):
    with wave.open(os.path.join(sys.argv[1], name), "rb") as w:
        a = array.array("h"); a.frombytes(w.readframes(w.getnframes()))
    return [v / 32768 for v in a]


def write(name, y, fade, peak):
    g = peak / max(map(abs, y)); n = int(fade * RATE)
    y = [v * g * min(1.0, i / 48, (len(y) - 1 - i) / n) for i, v in enumerate(y)]
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array("h", (int(v * 32767) for v in y)).tobytes())
    print("%-20s %.2f s, loudest at %.0f ms" % (name, len(y) / RATE, 1000 * max(range(len(y)), key=lambda i: abs(y[i])) / RATE))


x = load("type.wav"); gate = 0.25 * max(map(abs, x)); keys, i = [], int(0.05 * RATE)
while i < len(x) - int(KEY_LEN * RATE):
    if abs(x[i]) > gate:
        keys.append(max(0, i - 96)); i += int(KEY_LEN * RATE)
    else: i += 1
print(len(keys), "keys found")
for k, s in enumerate(keys[::max(1, len(keys) // KEYS)][:KEYS]): write("SFX_Msg_Key_%02d" % (k + 1), x[s:s + int(KEY_LEN * RATE)], 0.03, 0.7)
x = load("sent.wav"); gate = 0.03 * max(map(abs, x)); s = next(i for i, v in enumerate(x) if abs(v) > gate)
write("SFX_Msg_Sent", x[max(0, s - 96):s + int(SENT_LEN * RATE)], 0.5, 0.8)
