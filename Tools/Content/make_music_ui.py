# REPLACED by make_real_sfx.py (16.12.2026). Do not run: it overwrites the real recordings in Tools/Content/Audio.
# GDD §10 Sound and music · procedural menu music (Aegis theme: piano, 4 notes), Chapter 1 explore / combat layers,
# chapter-complete stinger, Chapter 1 rain ambience and the UI sounds. No download, no licence: everything is synthesised here.
# Writes 16-bit 44.1 kHz WAVs to Tools/Content/Audio/Music, /Ambience, /UI and /Footsteps. Import: Tools/Content/import_music_ui.py (in the editor).
# Run (any Python 3, standard library only): python3 -I Tools/Content/make_music_ui.py [names...]

import math, os, random, struct, sys, wave

RATE = 44100
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")
TAU = 2.0 * math.pi


# ----------------------------------------------------------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------------------------------------------------------

def write(folder, name, left, right=None, peak_level=0.89):
    out = os.path.join(ROOT, folder)
    os.makedirs(out, exist_ok=True)
    chans = [left] if right is None else [left, right]
    peak = max(1e-6, max(max(abs(s) for s in c) for c in chans))
    k = 32767.0 * peak_level / peak
    with wave.open(os.path.join(out, name + ".wav"), "wb") as f:
        f.setnchannels(len(chans))
        f.setsampwidth(2)
        f.setframerate(RATE)
        if right is None:
            data = struct.pack("<%dh" % len(left), *[int(s * k) for s in left])
        else:
            inter = [0] * (2 * len(left))
            inter[0::2] = [int(s * k) for s in left]
            inter[1::2] = [int(s * k) for s in right]
            data = struct.pack("<%dh" % len(inter), *inter)
        f.writeframes(data)
    print("wrote", folder + "/" + name, round(len(left) / RATE, 2), "s", "stereo" if right else "mono")


def silence(seconds):
    return [0.0] * int(RATE * seconds)


def midi(n):
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


# ----------------------------------------------------------------------------------------------------------------------
# DSP building blocks
# ----------------------------------------------------------------------------------------------------------------------

def table(harmonics, size=4096):
    """One cycle of a waveform from (harmonic, amplitude) pairs."""
    t = [0.0] * size
    for h, a in harmonics:
        for i in range(size):
            t[i] += a * math.sin(TAU * h * i / size)
    peak = max(abs(x) for x in t)
    return [x / peak for x in t]


PAD_TABLE = table([(1, 1.0), (2, 0.42), (3, 0.24), (4, 0.12), (5, 0.07), (6, 0.04)])
SAW_TABLE = table([(h, 1.0 / h) for h in range(1, 24)])
SINE_TABLE = table([(1, 1.0)])


def osc(buf, start, length, freq, amp, tab, env=None, detune_cents=0.0, phase0=0.0):
    """Adds a table oscillator into buf[start:start+length]. env(i/length) -> gain."""
    size = len(tab)
    f = freq * 2.0 ** (detune_cents / 1200.0)
    step = f * size / RATE
    ph = phase0 * size
    end = min(len(buf), start + length)
    for i in range(start, end):
        g = amp if env is None else amp * env((i - start) / length)
        buf[i] += g * tab[int(ph) & (size - 1)]
        ph += step


def lowpass(x, cutoff):
    a = 1.0 - math.exp(-TAU * cutoff / RATE)
    y, out = 0.0, [0.0] * len(x)
    for i, s in enumerate(x):
        y += a * (s - y)
        out[i] = y
    return out


def highpass(x, cutoff):
    lp = lowpass(x, cutoff)
    return [a - b for a, b in zip(x, lp)]


def svf_bandpass(x, freq, q):
    f = 2.0 * math.sin(math.pi * min(freq, RATE / 6) / RATE)
    low = band = 0.0
    out = [0.0] * len(x)
    for i, s in enumerate(x):
        high = s - low - q * band
        band += f * high
        low += f * band
        out[i] = band
    return out


def reverb(x, size=1.0, damp=0.35, wet=0.35, seed=0):
    """Freeverb-style: 6 damped combs + 3 allpasses. Returns a wet+dry signal."""
    rnd = random.Random(seed)
    combs = [int((1116 + 23 * k + rnd.randint(0, 40)) * size * 1.6) for k in (0, 3, 7, 11, 15, 19)]
    aps = [556 + rnd.randint(0, 30), 441 + rnd.randint(0, 30), 341 + rnd.randint(0, 20)]
    fb = 0.84
    n = len(x)
    wetsum = [0.0] * n
    for d in combs:
        buf = [0.0] * d
        idx = 0
        store = 0.0
        for i in range(n):
            o = buf[idx]
            store = o * (1.0 - damp) + store * damp
            buf[idx] = x[i] + store * fb
            idx += 1
            if idx == d:
                idx = 0
            wetsum[i] += o
    y = wetsum
    for d in aps:
        buf = [0.0] * d
        idx = 0
        out = [0.0] * n
        for i in range(n):
            b = buf[idx]
            o = -y[i] + b
            buf[idx] = y[i] + b * 0.5
            idx += 1
            if idx == d:
                idx = 0
            out[i] = o
        y = out
    g = wet / len(combs)
    return [x[i] * (1.0 - wet) + y[i] * g for i in range(n)]


def loop_fold(x, loop_len):
    """Makes x (longer than loop_len) seamless: the tail after loop_len is added onto the start."""
    out = x[:loop_len]
    for i in range(loop_len, len(x)):
        out[i - loop_len] += x[i]
    return out


def mix_into(dst, src, at=0, gain=1.0):
    end = min(len(dst), at + len(src))
    for i in range(at, end):
        dst[i] += gain * src[i - at]


def noise(n, seed):
    rnd = random.Random(seed)
    return [rnd.uniform(-1.0, 1.0) for _ in range(n)]


def pink(n, seed):
    rnd = random.Random(seed)
    b0 = b1 = b2 = 0.0
    out = [0.0] * n
    for i in range(n):
        w = rnd.uniform(-1.0, 1.0)
        b0 = 0.99765 * b0 + w * 0.0990460
        b1 = 0.96300 * b1 + w * 0.2965164
        b2 = 0.57000 * b2 + w * 1.0526913
        out[i] = (b0 + b1 + b2 + w * 0.1848) * 0.2
    return out


def soft_clip(x, drive):
    k = math.tanh(drive)
    return [math.tanh(drive * s) / k for s in x]


# ----------------------------------------------------------------------------------------------------------------------
# Instruments
# ----------------------------------------------------------------------------------------------------------------------

def piano_note(freq, seconds, vel=1.0, seed=0):
    """Felt piano: slightly inharmonic partials, fast attack, two-stage decay, soft hammer noise."""
    n = int(RATE * seconds)
    out = [0.0] * n
    B = 0.0004
    partials = [(1, 1.0), (2, 0.55), (3, 0.28), (4, 0.16), (5, 0.08), (6, 0.05), (7, 0.025)]
    for h, a in partials:
        f = freq * h * math.sqrt(1.0 + B * h * h)
        if f > RATE / 2.2:
            continue
        decay = 2.2 + 0.9 * h
        step = TAU * f / RATE
        ph = random.Random(seed + h).uniform(0, TAU)
        for i in range(n):
            t = i / RATE
            env = (0.65 * math.exp(-t * decay) + 0.35 * math.exp(-t * decay * 0.18))
            out[i] += a * env * math.sin(ph)
            ph += step
    # attack shaping + hammer
    hm = lowpass(noise(int(RATE * 0.03), seed), 2500.0)
    for i in range(len(hm)):
        out[i] += 0.08 * hm[i] * (1.0 - i / len(hm))
    att = int(RATE * 0.004)
    for i in range(min(att, n)):
        out[i] *= i / att
    rel = int(RATE * 0.25)
    for i in range(max(0, n - rel), n):
        out[i] *= (n - i) / rel
    return [s * vel for s in out]


def pad_chord(buf, start, length, notes, amp, detune=7.0):
    def env(t):
        a = min(1.0, t / 0.28)
        r = min(1.0, (1.0 - t) / 0.25)
        return (a * r) ** 1.6
    for k, n in enumerate(notes):
        f = midi(n)
        for d in (-detune, detune * 0.6):
            osc(buf, start, length, f, amp / len(notes), PAD_TABLE, env, d, phase0=0.13 * k + (0.5 if d > 0 else 0.0))


def kick(seconds=0.5, pitch=52.0, punch=1.0):
    n = int(RATE * seconds)
    out, ph = [0.0] * n, 0.0
    for i in range(n):
        t = i / RATE
        f = pitch + 120.0 * math.exp(-t * 32.0) * punch
        ph += TAU * f / RATE
        out[i] = math.sin(ph) * math.exp(-t * 7.0) + 0.3 * math.sin(ph * 0.5) * math.exp(-t * 4.0)
    click = highpass(noise(int(RATE * 0.006), 11), 2000.0)
    for i in range(len(click)):
        out[i] += 0.4 * click[i]
    return soft_clip(out, 1.6)


def snare(seconds=0.35, seed=3):
    n = int(RATE * seconds)
    nz = svf_bandpass(noise(n, seed), 2600.0, 0.6)
    out = [0.0] * n
    for i in range(n):
        t = i / RATE
        out[i] = 0.9 * nz[i] * math.exp(-t * 14.0) + 0.6 * math.sin(TAU * 185.0 * t) * math.exp(-t * 26.0)
    return soft_clip(out, 2.0)


def metal_hit(seconds=1.6, base=220.0, seed=5):
    """Struck steel: inharmonic partials (container / pipe)."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    out = [0.0] * n
    for ratio in (1.0, 1.47, 2.09, 2.56, 3.17, 4.08, 5.33):
        f = base * ratio * rnd.uniform(0.98, 1.02)
        step = TAU * f / RATE
        dec = 2.0 + ratio * 1.3
        ph = rnd.uniform(0, TAU)
        a = 1.0 / ratio ** 0.7
        for i in range(n):
            out[i] += a * math.exp(-(i / RATE) * dec) * math.sin(ph)
            ph += step
    nz = highpass(noise(int(RATE * 0.02), seed), 3000.0)
    for i in range(len(nz)):
        out[i] += 0.5 * nz[i] * (1 - i / len(nz))
    return out


def hat(seconds=0.08, seed=9, open_=False):
    n = int(RATE * (0.35 if open_ else seconds))
    nz = highpass(noise(n, seed), 7000.0)
    dec = 9.0 if open_ else 60.0
    return [nz[i] * math.exp(-(i / RATE) * dec) for i in range(n)]


def bass_note(freq, seconds, drive=2.2):
    n = int(RATE * seconds)
    buf = [0.0] * n
    osc(buf, 0, n, freq, 1.0, SAW_TABLE, lambda t: min(1.0, t * 40.0) * (1.0 - t) ** 0.6)
    osc(buf, 0, n, freq * 0.5, 0.6, SINE_TABLE, lambda t: min(1.0, t * 40.0) * (1.0 - t) ** 0.4)
    return soft_clip(lowpass(buf, 900.0), drive)


# ----------------------------------------------------------------------------------------------------------------------
# Music
# ----------------------------------------------------------------------------------------------------------------------

# The Aegis theme: four notes, D - F - E - A (falls a fourth at the end: unresolved, the suit as a cage).
THEME = [62, 65, 64, 57]


def menu_music():
    """MUS_MainMenu: 64 s loop, 60 BPM, D minor. Dark pad, the 4-note piano theme over it, a slow sub pulse, air."""
    bpm = 60.0
    beat = 60.0 / bpm
    bars = 16
    loop = int(RATE * beat * 4 * bars)
    tail = int(RATE * 8)
    L = [0.0] * (loop + tail)
    R = [0.0] * (loop + tail)
    pad = [0.0] * (loop + tail)
    chords = [[50, 57, 62, 64, 65], [46, 53, 58, 62, 69], [43, 50, 55, 58, 62], [45, 52, 57, 61, 64]]  # Dm(add9) Bbmaj7 Gm A
    for c, notes in enumerate(chords):
        start = int(RATE * beat * 4 * 4 * c)
        pad_chord(pad, start, int(RATE * beat * 4 * 4 + RATE * 3), notes, 0.5)
    pad = lowpass(pad, 1400.0)
    # Piano theme: every chord plays the motif; the last time the A resolves up to D.
    piano = [0.0] * (loop + tail)
    for c in range(4):
        bar0 = c * 4
        motif = list(THEME)
        if c == 3:
            motif = [62, 65, 64, 69]
        for k, n in enumerate(motif):
            at = int(RATE * beat * (4 * (bar0 + 1) + k * 1.5))
            vel = 0.8 if k < 3 else 0.62
            mix_into(piano, piano_note(midi(n), 4.5, vel, seed=c * 10 + k), at)
        # a low answer two bars later
        at = int(RATE * beat * 4 * (bar0 + 3))
        mix_into(piano, piano_note(midi(chords[c][0] + 12), 5.0, 0.42, seed=99 + c), at)
    # Sub pulse every 2 beats from bar 5 (a heartbeat under the menu).
    sub = [0.0] * (loop + tail)
    for b in range(8, bars * 2):
        at = int(RATE * beat * 2 * b)
        mix_into(sub, kick(0.9, 38.0, 0.25), at, 0.35)
    air = lowpass(highpass(pink(loop + tail, 4), 300.0), 3000.0)
    for i in range(len(L)):
        L[i] = pad[i] * 0.9 + piano[i] * 0.55 + sub[i] + air[i] * 0.05
        R[i] = pad[i] * 0.9 + piano[i] * 0.48 + sub[i] + air[(i + 977) % len(air)] * 0.05
    # Stereo width: piano a bit right, pad slightly delayed left.
    d = int(RATE * 0.011)
    L = [0.0] * d + L[:-d] if d else L
    L = reverb(L, 1.15, 0.4, 0.42, 1)
    R = reverb(R, 1.2, 0.4, 0.42, 2)
    write("Music", "MUS_MainMenu", loop_fold(L, loop), loop_fold(R, loop), 0.7)


def ch1_layers():
    """MUS_Ch1_Explore and MUS_Ch1_Combat: two 32 s loops (120 BPM, 16 bars, D minor) that play together;
    the music subsystem crossfades between them, so they stay in time."""
    bpm = 120.0
    beat = 60.0 / bpm
    bars = 16
    loop = int(RATE * beat * 4 * bars)
    tail = int(RATE * 4)
    n = loop + tail
    roots = [38, 38, 34, 36] * 4   # D D Bb C per bar group of 4 bars -> per bar index // 1

    # ---- Explore: low drone, ticking clock, distant metal, the theme low and slow. ----
    L = [0.0] * n
    R = [0.0] * n
    drone = [0.0] * n
    for g in range(4):
        root = [38, 34, 36, 33][g]
        start = int(RATE * beat * 16 * g)
        pad_chord(drone, start, int(RATE * beat * 16 + RATE * 2), [root, root + 7, root + 12], 0.6, 4.0)
    drone = lowpass(drone, 700.0)
    ticks = [0.0] * n
    for b in range(bars * 4):
        at = int(RATE * beat * b)
        mix_into(ticks, hat(0.05, 20 + b), at, 0.18 if b % 2 == 0 else 0.1)
    metal = [0.0] * n
    for b in (2, 7, 11, 14):
        mix_into(metal, metal_hit(2.5, 110.0, b), int(RATE * beat * 4 * b + RATE * beat * 2), 0.25)
    theme = [0.0] * n
    for g in range(2):
        for k, note in enumerate(THEME):
            mix_into(theme, piano_note(midi(note - 12), 3.5, 0.5, seed=200 + g * 4 + k), int(RATE * beat * (4 * (4 + 8 * g) + k * 3)))
    air = lowpass(pink(n, 8), 1800.0)
    for i in range(n):
        L[i] = drone[i] + ticks[i] + metal[i] + theme[i] * 0.7 + air[i] * 0.05
        R[i] = drone[i] + ticks[(i + 331) % n] + metal[i] * 0.8 + theme[i] * 0.6 + air[(i + 1301) % n] * 0.05
    L = reverb(L, 1.1, 0.45, 0.32, 3)
    R = reverb(R, 1.15, 0.45, 0.32, 4)
    write("Music", "MUS_Ch1_Explore", loop_fold(L, loop), loop_fold(R, loop), 0.6)

    # ---- Combat: four-on-the-floor kick, industrial snare, driven bass ostinato, metal hits, theme on a lead. ----
    drums = [0.0] * n
    K = kick()
    S = snare()
    for b in range(bars * 4):
        at = int(RATE * beat * b)
        mix_into(drums, K, at, 0.9)
        if b % 4 in (1, 3):
            mix_into(drums, S, at, 0.6)
        for s in range(2):
            mix_into(drums, hat(0.05, 40 + b * 2 + s), at + int(RATE * beat * 0.5 * s), 0.22 if s else 0.12)
        if b % 8 == 7:
            mix_into(drums, S, at + int(RATE * beat * 0.5), 0.4)
            mix_into(drums, S, at + int(RATE * beat * 0.75), 0.5)
    bass = [0.0] * n
    pattern = [0, 0, 12, 0, 0, 10, 0, 7]   # 8th notes
    for bar in range(bars):
        root = [38, 38, 34, 36][(bar // 4) % 4] - 12
        for s, off in enumerate(pattern):
            at = int(RATE * beat * (4 * bar + s * 0.5))
            mix_into(bass, bass_note(midi(root + off), beat * 0.45), at, 0.55)
    hits = [0.0] * n
    for bar in range(0, bars, 2):
        mix_into(hits, metal_hit(1.4, 180.0, 50 + bar), int(RATE * beat * 4 * bar), 0.35)
    lead = [0.0] * n
    for g in (1, 3):
        for k, note in enumerate(THEME):
            st = int(RATE * beat * (16 * g + k * 2))
            osc(lead, st, int(RATE * beat * 1.9), midi(note), 0.22, SAW_TABLE, lambda t: min(1.0, t * 12.0) * (1.0 - t) ** 0.8)
    lead = lowpass(lead, 2400.0)
    CL = [0.0] * n
    CR = [0.0] * n
    for i in range(n):
        CL[i] = drums[i] + bass[i] + hits[i] + lead[i] * 0.8 + drone[i] * 0.4
        CR[i] = drums[i] + bass[i] + hits[(i + 211) % n] * 0.9 + lead[i] * 0.7 + drone[i] * 0.4
    CL = reverb(CL, 0.8, 0.5, 0.18, 5)
    CR = reverb(CR, 0.85, 0.5, 0.18, 6)
    write("Music", "MUS_Ch1_Combat", loop_fold(CL, loop), loop_fold(CR, loop), 0.75)


def stinger():
    """MUS_Stinger_ChapterComplete: low impact, the theme resolved on a bright chord, long tail."""
    n = int(RATE * 7)
    L = [0.0] * n
    mix_into(L, kick(1.5, 34.0, 0.6), 0, 0.8)
    mix_into(L, metal_hit(4.0, 98.0, 77), 0, 0.3)
    for k, note in enumerate([62, 65, 64, 69]):
        mix_into(L, piano_note(midi(note), 5.0, 0.7, seed=300 + k), int(RATE * (0.35 + k * 0.32)))
    pad = [0.0] * n
    pad_chord(pad, int(RATE * 1.6), int(RATE * 5.2), [50, 57, 62, 66, 69], 0.5)   # D major: resolved
    mix_into(L, lowpass(pad, 1800.0), 0, 0.8)
    R = list(L)
    write("Music", "MUS_Stinger_ChapterComplete", reverb(L, 1.2, 0.4, 0.4, 7), reverb(R, 1.25, 0.4, 0.4, 8), 0.8)


# ----------------------------------------------------------------------------------------------------------------------
# Ambience
# ----------------------------------------------------------------------------------------------------------------------

def rain_loop():
    """AMB_Rain_Loop: 24 s seamless heavy rain on steel and asphalt, drips, gusts, a far rumble."""
    loop = int(RATE * 24)
    tail = int(RATE * 2)
    n = loop + tail
    chans = []
    for c in range(2):
        body = highpass(lowpass(pink(n, 10 + c), 6000.0), 350.0)
        hiss = highpass(noise(n, 20 + c), 4000.0)
        rnd = random.Random(30 + c)
        drops = [0.0] * n
        for _ in range(int(24 * 55)):
            at = rnd.randint(0, n - 2000)
            f = rnd.uniform(1800.0, 5200.0)
            a = rnd.uniform(0.05, 0.35)
            ln = rnd.randint(300, 900)
            ph = 0.0
            for i in range(ln):
                drops[at + i] += a * math.sin(ph) * math.exp(-i / (ln * 0.18))
                ph += TAU * f / RATE
        gust = lowpass(noise(n, 40 + c), 0.25)
        gust_peak = max(abs(g) for g in gust) or 1.0
        rumble = lowpass(pink(n, 50), 90.0)
        out = [0.0] * n
        for i in range(n):
            g = 0.75 + 0.25 * (gust[i] / gust_peak)
            out[i] = g * (body[i] * 0.9 + hiss[i] * 0.12) + drops[i] * 0.5 + rumble[i] * 0.6
        # crossfade the tail into the head for a seamless loop
        x = out[:loop]
        for i in range(tail):
            w = i / tail
            x[i] = x[i] * w + out[loop + i] * (1.0 - w)
        chans.append(x)
    write("Ambience", "AMB_Rain_Loop", chans[0], chans[1], 0.6)


# ----------------------------------------------------------------------------------------------------------------------
# UI sounds (visor interface: clean, short, cold)
# ----------------------------------------------------------------------------------------------------------------------

def blip(freqs, seconds, decay, harm=0.25, noise_amt=0.0, seed=0):
    n = int(RATE * seconds)
    out = [0.0] * n
    seg = n // len(freqs)
    rnd = random.Random(seed)
    for k, f in enumerate(freqs):
        ph = 0.0
        for i in range(seg):
            t = i / RATE
            env = min(1.0, i / 60.0) * math.exp(-t * decay)
            out[k * seg + i] += env * (math.sin(ph) + harm * math.sin(2 * ph) + harm * 0.4 * math.sin(3 * ph))
            if noise_amt:
                out[k * seg + i] += noise_amt * env * rnd.uniform(-1, 1)
            ph += TAU * f / RATE
    return out


def ui_sounds():
    # Hover: a tiny cold tick.
    h = blip([2350.0], 0.05, 70.0, 0.15, 0.15, 1)
    write("UI", "SFX_UI_Hover", highpass(h, 600.0), None, 0.35)
    # Select: two rising tones + soft low thump.
    s = blip([880.0, 1320.0], 0.16, 22.0, 0.3, 0.0, 2)
    mix_into(s, kick(0.15, 90.0, 0.2), 0, 0.35)
    write("UI", "SFX_UI_Select", s, None, 0.55)
    # Back: two falling tones.
    write("UI", "SFX_UI_Back", blip([1100.0, 740.0], 0.15, 24.0, 0.3, 0.0, 3), None, 0.45)
    # Change (option value): short mid click.
    write("UI", "SFX_UI_Change", highpass(blip([1560.0], 0.06, 55.0, 0.4, 0.2, 4), 400.0), None, 0.4)
    # Start / deploy: sub impact, steel ring, rising air.
    n = int(RATE * 2.6)
    st = [0.0] * n
    mix_into(st, kick(1.4, 36.0, 0.8), 0, 1.0)
    mix_into(st, metal_hit(2.4, 146.0, 61), 0, 0.35)
    swell = lowpass(noise(int(RATE * 0.6), 62), 2500.0)
    for i in range(len(swell)):
        swell[i] *= (i / len(swell)) ** 2
    pre = [0.0] * int(RATE * 0.6)
    st = pre + st
    mix_into(st, swell, 0, 0.35)
    write("UI", "SFX_UI_Start", reverb(st, 1.0, 0.4, 0.3, 9), None, 0.8)
    # Boot: visor power-up hum rising, then a chirp.
    n = int(RATE * 1.6)
    b = [0.0] * n
    ph = 0.0
    for i in range(n):
        t = i / n
        f = 60.0 + 180.0 * t ** 2
        ph += TAU * f / RATE
        b[i] = (math.sin(ph) + 0.5 * math.sin(2 * ph) + 0.25 * math.sin(4 * ph)) * min(1.0, t * 3.0) * (1.0 - t) ** 0.3 * 0.6
    mix_into(b, blip([1760.0, 2640.0], 0.18, 18.0, 0.2, 0.0, 10), int(RATE * 1.3), 0.6)
    write("UI", "SFX_UI_Boot", reverb(b, 0.7, 0.4, 0.25, 11), None, 0.6)


# ----------------------------------------------------------------------------------------------------------------------
# Footstep surface layers (GDD §10): played by enemies by the physical surface under their feet.
# ----------------------------------------------------------------------------------------------------------------------

def _decay_sine(n, freq, dec, amp, rnd, at=0, glide=0.0):
    out = [0.0] * n
    ph = rnd.uniform(0, TAU)
    for i in range(at, n):
        t = (i - at) / RATE
        f = freq * (1.0 + glide * math.exp(-t * 40.0))
        out[i] = amp * math.exp(-t * dec) * math.sin(ph)
        ph += TAU * f / RATE
    return out


def _burst(n, seed, at, length, lo, hi, amp, attack=0.002):
    """Filtered noise burst (band lo..hi Hz) starting at sample `at`."""
    m = int(RATE * length)
    nz = highpass(lowpass(noise(m, seed), hi), lo)
    out = [0.0] * n
    a = max(1, int(RATE * attack))
    for i in range(m):
        if at + i >= n:
            break
        env = min(1.0, i / a) * math.exp(-4.5 * i / m)
        out[at + i] = amp * env * nz[i]
    return out


def step_metal(seed):
    """Boot on a steel container roof / diamond plate: heel thump + short inharmonic ring + toe tap + hollow body."""
    rnd = random.Random(seed)
    n = int(RATE * 0.5)
    out = [0.0] * n
    mix_into(out, _burst(n, seed, 0, 0.012, 1800, 7000, 0.55))
    mix_into(out, _decay_sine(n, rnd.uniform(78, 96), 38.0, 0.9, rnd, glide=0.6))
    base = rnd.uniform(330, 520)
    for ratio in (1.0, 1.52, 2.31, 3.07, 4.13, 5.6):
        mix_into(out, _decay_sine(n, base * ratio * rnd.uniform(0.97, 1.03), 22.0 + ratio * 7.0, 0.22 / ratio ** 0.5, rnd))
    mix_into(out, _decay_sine(n, rnd.uniform(58, 72), 9.0, 0.28, rnd))              # container boom
    toe = int(RATE * rnd.uniform(0.04, 0.06))
    mix_into(out, _burst(n, seed + 7, toe, 0.01, 2500, 8000, 0.3))
    mix_into(out, _decay_sine(n, base * 1.9, 45.0, 0.12, rnd, at=toe))
    return out


def step_wood(seed):
    """Boot on pier planks: dull thump, hollow board resonance, toe tap, sometimes a creak."""
    rnd = random.Random(seed)
    n = int(RATE * 0.42)
    out = [0.0] * n
    mix_into(out, _decay_sine(n, rnd.uniform(110, 150), 30.0, 1.0, rnd, glide=0.4))
    mix_into(out, svf_bandpass(_burst(n, seed, 0, 0.09, 200, 1400, 0.9), rnd.uniform(380, 560), 0.35))
    mix_into(out, _burst(n, seed + 3, 0, 0.01, 1500, 5000, 0.25))
    toe = int(RATE * rnd.uniform(0.045, 0.065))
    mix_into(out, _decay_sine(n, rnd.uniform(170, 220), 45.0, 0.35, rnd, at=toe))
    if seed % 3 == 0:                                                                    # creak
        at = int(RATE * 0.08)
        f0 = rnd.uniform(420, 620)
        ph = 0.0
        for i in range(int(RATE * 0.16)):
            t = i / RATE
            f = f0 * (1.0 + 0.25 * t / 0.16)
            ph += TAU * f / RATE
            saw = (ph / TAU) % 1.0 * 2.0 - 1.0
            if at + i < n:
                out[at + i] += 0.05 * saw * math.sin(math.pi * t / 0.16)
    return out


def step_splash(seed):
    """Wet layer for rain-soaked ground: short bright spray and a few droplets."""
    rnd = random.Random(seed)
    n = int(RATE * 0.32)
    out = [0.0] * n
    mix_into(out, _burst(n, seed, 0, 0.09, 1800, 6500, 0.9, attack=0.004))
    mix_into(out, _burst(n, seed + 1, int(RATE * 0.01), 0.16, 700, 2600, 0.35, attack=0.01))
    for k in range(rnd.randint(6, 11)):                                                  # droplets
        at = int(RATE * rnd.uniform(0.01, 0.18))
        mix_into(out, _decay_sine(n, rnd.uniform(1400, 3800), rnd.uniform(90, 160), rnd.uniform(0.08, 0.2), rnd, at=at, glide=0.5))
    return out


def step_water(seed):
    """Wading through shallow water: low slosh plus a splash."""
    rnd = random.Random(seed)
    n = int(RATE * 0.6)
    out = [0.0] * n
    slosh = lowpass(noise(n, seed), rnd.uniform(500, 800))
    for i in range(n):
        t = i / RATE
        out[i] += 1.4 * slosh[i] * min(1.0, t / 0.03) * math.exp(-t * 7.0)
    mix_into(out, step_splash(seed + 100), gain=0.8)
    return out


def footsteps():
    for kind, fn in (("Metal", step_metal), ("Wood", step_wood), ("Splash", step_splash), ("Water", step_water)):
        for v in range(1, 7):
            write("Footsteps", "SFX_Step_%s_%02d" % (kind, v), fn(v * 31 + len(kind)), peak_level=0.8)


JOBS = {"ui": ui_sounds, "menu": menu_music, "ch1": ch1_layers, "stinger": stinger, "rain": rain_loop, "steps": footsteps}

if __name__ == "__main__":
    names = sys.argv[1:] or list(JOBS)
    for name in names:
        JOBS[name]()
