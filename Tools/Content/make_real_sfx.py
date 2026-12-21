"""GDD §10 Sound - builds every game sound from REAL recordings (replaces the synthesised placeholders).

Each output keeps its old file name, so no data asset or C++ path changes. The loudness of each new sound is matched to
the old one (reference levels in REF_DB), so the mix stays as it was.
Sources (CC0 packs from OpenGameArt and Epic's Lyra sounds): see ThirdPartyLicenses/CC0_Sounds.md.
Run:  <UE>/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I Tools/Content/make_real_sfx.py <folder with the source WAVs>
then: Tools/Content/import_real_sfx.py in the editor.
"""
import array, math, os, random, struct, sys

RATE = 48000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Audio")
SRC = sys.argv[1]
random.seed(1612)
G, B, X, W = "lyra__Lyra_", "breakf_bfh1_", "lyra__Explosions_Grenade_", "lyra__grenade_explode_"
S2 = "sfx2_sfx100v2_"


def read(path):
    """PCM 16/24/32 and float WAV -> list of channels at RATE."""
    d = open(path, "rb").read()
    i, fmt, raw = 12, None, b""
    while i + 8 <= len(d):
        k, n = d[i:i + 4], struct.unpack("<I", d[i + 4:i + 8])[0]
        if k == b"fmt ": fmt = struct.unpack("<HHIIHH", d[i + 8:i + 24])
        if k == b"data": raw = d[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    tag, ch, rate, _, _, bits = fmt
    if bits == 16: a = array.array("h", raw[:len(raw) // 2 * 2]); s = 1 / 32768
    elif bits == 32 and tag == 3: a = array.array("f", raw[:len(raw) // 4 * 4]); s = 1.0
    elif bits == 32: a = array.array("i", raw[:len(raw) // 4 * 4]); s = 1 / 2147483648
    else: a = [int.from_bytes(raw[j:j + 3], "little", signed=True) for j in range(0, len(raw) // 3 * 3, 3)]; s = 1 / 8388608
    return [resample([v * s for v in a[c::ch]], rate / RATE) for c in range(min(ch, 2))]


def resample(x, step):
    """4-point Hermite; step > 1 = faster and higher."""
    if abs(step - 1) < 1e-6: return list(x)
    p = [x[0]] + list(x) + [x[-1], x[-1], x[-1]]
    out = []
    for i in range(int((len(x) - 1) / step)):
        t = i * step; k = int(t); f = t - k
        a, b, c, e = p[k], p[k + 1], p[k + 2], p[k + 3]
        out.append(((((3 * (b - c) - a + e) * .5) * f + (a - 2.5 * b + 2 * c - .5 * e)) * f + (c - a) * .5) * f + b)
    return out


def mono(name):
    c = read(os.path.join(SRC, name + ".wav"))
    return c[0] if len(c) == 1 else [(a + b) * .5 for a, b in zip(*c)]


def onepole(x, fc, high=False):
    k, y, out = 1 - math.exp(-2 * math.pi * fc / RATE), 0.0, []
    for v in x:
        y += k * (v - y); out.append(v - y if high else y)
    return out


def fade(x, a, b):
    na, nb = int(a * RATE), int(b * RATE)
    for i in range(min(na, len(x))): x[i] *= i / na
    for i in range(min(nb, len(x))): x[-1 - i] *= i / nb
    return x


def layer(name, at=0.0, db=0.0, pitch=1.0, hp=0, lp=0, start=0.0, length=0.0, rev=False, trim=True):
    """One recording, silence cut from its front, peak-normalised, then gained."""
    x = mono(name)
    pk = max(abs(v) for v in x) or 1
    if trim:
        x = x[max(0, next(i for i, v in enumerate(x) if abs(v) > pk * .03) - 60):]
        last = next(i for i in range(len(x) - 1, 0, -1) if abs(x[i]) > pk * .004); x = x[:last + 1]
    x = x[int(start * RATE):]
    if pitch != 1.0: x = resample(x, pitch)
    if length: x = x[:int(length * RATE)]
    if hp: x = onepole(x, hp, True)
    if lp: x = onepole(onepole(x, lp), lp)
    fade(x, 0.001 if start else 0.0005, min(0.12, len(x) / RATE * .3))
    if rev: x.reverse()
    g = 10 ** (db / 20) / (max(abs(v) for v in x) or 1)
    return int(at * RATE), [v * g for v in x]


def loud(ch, win=.1):
    """Loudest 100 ms RMS in dB."""
    n, best = int(win * RATE), 1e-9
    for i in range(0, max(1, len(ch[0]) - n // 2), n // 2):
        best = max(best, sum(v * v for c in ch for v in c[i:i + n]) / (n * len(ch)))
    return 10 * math.log10(best)


def mean(ch): return 10 * math.log10(sum(v * v for c in ch for v in c[::5]) / (len(ch) * len(ch[0][::5])) + 1e-12)


def save(rel, ch, target, level=loud):
    g = 10 ** ((target - level(ch)) / 20)
    soft = lambda v: v if abs(v) < .7 else math.copysign(.7 + .27 * math.tanh((abs(v) - .7) / .27), v)
    a = array.array("h")
    for f in zip(*ch):
        for v in f: a.append(int(soft(v * g) * 32767))
    raw = a.tobytes(); n = len(ch)
    path = os.path.join(OUT, rel + ".wav")
    with open(path, "wb") as fo:
        fo.write(b"RIFF" + struct.pack("<I", 36 + len(raw)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, n, RATE, RATE * 2 * n, 2 * n, 16) + b"data" + struct.pack("<I", len(raw)) + raw)
    print("%-38s %6.2f s  %6.1f dB (target %.1f) peak %.2f" % (rel, len(ch[0]) / RATE, level(ch) + 20 * math.log10(g), target, max(abs(v) for v in a) / 32767))


def mix(length, *layers):
    out = [0.0] * int(length * RATE)
    for at, x in layers:
        for i, v in enumerate(x[:max(0, len(out) - at)]): out[at + i] += v
    return [fade(out, 0.0, min(.15, length * .25))]


L = layer
SFX = {
    "SFX_Break_Concrete": lambda: mix(1.8, L("impact_qubodupImpactStone"), L(W + "whack_02", 0, -5), L(B + "rock_breaking_01", 0, -2, .85), L(B + "rock_falling_01", .10, -5, .85), L(B + "rock_falling_03", .38, -9), L(S2 + "stones_02", .70, -14), L(S2 + "stones_03", 1.05, -19)),
    "SFX_Break_Metal": lambda: mix(1.5, L("sfx1_metal_07"), L("mw_metal_slam_01", 0, -1), L("mw_metal_sheet_03", .02, -6, .85), L(B + "metal_falling_01", .16, -8, .9), L("mw_metal_falling_01", .30, -15, .85)),
    "SFX_Break_Wood": lambda: mix(1.3, L("mw_wood_breaking_01", 0, 0, .85), L("sfx1_slam_04", 0, -3), L("wood_crack01_mp3", .01, -6, 1, length=.7), L("mw_wood_falling_05", .16, -6), L("mw_wood_falling_06", .45, -11)),
    "SFX_Chain_Windup": lambda: mix(.8, L(G + "MeleeWhoosh_02", .08, -2, .75), L(G + "MeleeWhoosh_03", .42, 0, .8), L("mw_keys_05", 0, -7, .6), L("mw_keys_02", .36, -9, .65)),
    "SFX_Chain_Hit": lambda: mix(.5, L("impact_qubodupImpactMetal", 0, 0, .9), L(G + "MeleeImpact_02", 0, -2), L("mw_metal_slam_01", 0, -4), L("mw_keys_02", .05, -12, .7)),
    "SFX_Chrono_Enter": lambda: mix(1.5, L(W + "thump_02", 0, -3), L(G + "Portal_02", 0, -2, .85, lp=6000, length=.95, rev=True), L(W + "thump_01", .93, 0), L(S2 + "air_02", .02, -20, .8)),
    "SFX_Chrono_Exit": lambda: mix(1.0, L(G + "Portal_02", 0, 0, 1.2), L(S2 + "air_03", 0, -14, .8)),
    "SFX_OffScreenWarning": lambda: mix(.45, L(G + "EndOfRound-Tick-01", 0, 0, 1.15)),
    "SFX_GlassCannon_Charge": lambda: mix(1.2, L("sci50_teleport_02", 0, 0, 1.0, length=1.15), L(G + "EnemyDestroyed_01", 0, -5, 1, length=1.15, rev=True)),
    "SFX_GlassCannon_Shot": lambda: mix(.9, L(X + "Punch-Close_03"), L("bang_cannon_04", 0, -6), L("sci60_sfx_03b", 0, -9, .8)),
    "SFX_Glory_BladeOut": lambda: mix(.55, L("swords_sword_6", .05, 0), L("mw_metal_spring_02", 0, -9, 1.1), L(S2 + "switch_01", 0, -5)),
    # Glory kills (Nebil 20.12.2026: "tam o brutal hissi vermiyor"): each hit = impact + bone crunch (slices of the
    # splat_crack / wood_crack recordings) + wet flesh + a low body thump (grenade thump pitched down, low-passed) + a wet tail.
    "SFX_Glory_HeadPop": lambda: mix(1.1, L(G + "ImpactHeadshot_04"), L("squish_impactsplat01_mp3", .01, -2), L("splat_crack12_mp3", 0, 0, .7, start=.14, length=.18, trim=False),
                                     L("splat_crack11_mp3", .03, -1, .75, start=.06, length=.16, trim=False), L(B + "wood_breaking_04", 0, -9, .75), L(W + "thump_02", 0, -9, .6, lp=200, length=.7),
                                     L("squish_impactsplat02_mp3", .12, -7, .9), L("water_slime_11", .35, -10, .9)),
    "SFX_Glory_Punch": lambda: mix(.7, L(G + "MeleeImpact_02"), L("impact_qubodupImpactMeat02", 0, -3), L("splat_crack12_mp3", .005, 0, .8, start=.14, length=.16, trim=False),
                                   L("wood_crack05_mp3", .01, -5, .7, start=.26, length=.3, trim=False), L(W + "thump_02", 0, -10, .65, lp=220, length=.6), L("squish_impactsplat07_mp3", .02, -7)),
    "SFX_Glory_Rip": lambda: mix(1.3, L("mw_wood_cracking_01", 0, -8, .6), L("squish_impactsplat06_mp3", .12), L("splat_crack12_mp3", .12, 0, .75, start=.56, length=.2, trim=False),
                                 L("splat_crack11_mp3", .2, -2, .8, start=1.08, length=.2, trim=False), L(B + "wood_breaking_03", .13, -9, .7), L("squish_impactsplat05_mp3", .25, -5, .9),
                                 L(G + "MeleeImpact_03", .12, -5), L(W + "thump_01", .12, -11, .65, lp=220, length=.6), L("water_slime_13", .4, -5, .85), L("water_slime_09", .7, -10, .9)),
    "SFX_Glory_Stab": lambda: mix(.8, L("squish_impactsplat03_mp3"), L("impact_qubodupImpactMeat01", 0, -3), L(G + "ImpactHeadshot_02", 0, -6, .8),
                                  L("splat_crack11_mp3", .02, -2, .8, start=.07, length=.14, trim=False), L(W + "thump_01", 0, -12, .7, lp=250, length=.5),
                                  L("water_slime_04", .10, -4, .85), L("swords_sword_4", 0, -15, start=.12)),
    "SFX_Glory_StockHit": lambda: mix(.6, L(G + "MeleeImpact_01"), L("impact_qubodupImpactWood", 0, -6), L("splat_crack11_mp3", .005, 0, .85, start=.5, length=.14, trim=False),
                                      L("impact_qubodupImpactMeat01", 0, -6), L(W + "thump_03", 0, -11, .7, lp=250, length=.5), L("squish_impactsplat08_mp3", .03, -10)),
    "SFX_Land_Metal": lambda: mix(.6, L("lyra__Movement_Land-Generic_01"), L("sfx1_metal_09", 0, -5), L("mw_metal_sheet_05", .02, -14, .8)),
    "SFX_Slam_Hydraulic": lambda: mix(1.7, L(X + "Punch-Close_04"), L(W + "whack_02", 0, -3), L(S2 + "air_02", .03, -11), L(B + "rock_falling_01", .16, -10, .85), L(S2 + "stones_02", .5, -16)),
    "UI/SFX_UI_Hover": lambda: mix(.09, L(G + "UI_SubMenu_Highlight_01")),
    "UI/SFX_UI_Change": lambda: mix(.08, L(G + "UI_SubMenu_Highlight_02")),
    "UI/SFX_UI_Select": lambda: mix(.9, L(G + "UI_Lobby_Select")),
    "UI/SFX_UI_Back": lambda: mix(.45, L(G + "UI_MainMenu_Highlight_02", 0, 0, .85)),
    "UI/SFX_UI_Start": lambda: mix(2.4, L(G + "UI_MainMenu_Select")),
    "UI/SFX_UI_Boot": lambda: mix(2.0, L(G + "Plyr_Spawn_02")),
}


# The old synthesised versions of these were too loud or too harsh; offsets in dB against the old level.
ADJUST = {"SFX_OffScreenWarning": -9, "SFX_Chrono_Heartbeat": -5, "SFX_GlassCannon_Charge": -4, "SFX_Slam": 1,
          "SFX_Glory_": 3, "SFX_GlassCannon_Shot": 2, "Step_Water": -6, "Step_Splash": -4, "Step_Metal": -2, "Step_Wood": -4,
          "UI_Start": -5, "UI_Select": -3, "UI_Back": -3}


def steps(kind, names, length, pitches, **kw):
    for i in range(6):
        SFX["Footsteps/SFX_Step_%s_%02d" % (kind, i + 1)] = (lambda i=i: mix(length, L(names[i % len(names)], 0, 0, pitches[i], **kw)))


steps("Metal", ["sfx1_metal_03", "mw_metal_hit_03", "mw_metal_sheet_05", B + "metal_hit_04", B + "metal_hit_05", "sfx1_metal_01"], .3, [.95, .85, .9, .9, .95, .9], lp=7000)
steps("Splash", [S2 + "footstep_wet_01", S2 + "footstep_wet_02", S2 + "footstep_wet_03"], .32, [1, 1, 1, .88, .9, .9])
steps("Water", ["water_splash_14", "water_splash_15", "water_splash_10", "water_splash_02", "water_splash_08", "water_splash_03"], .55, [1, .95, .95, 1.05, 1.1, 1.1])
steps("Wood", [S2 + "footstep_wood_01", S2 + "footstep_wood_02", S2 + "footstep_wood_03", S2 + "footstep_wood_04"], .3, [1, 1, 1, 1, .92, .93])


def heartbeat():
    """One beat of the recording in a 1.25 s loop (48 bpm)."""
    x = mono("heart_slow")
    n, h = int(1.25 * RATE), RATE // 100
    e = [max(abs(v) for v in x[i:i + h]) for i in range(0, len(x), h)]
    first = next(i for i, v in enumerate(e) if v > max(e) * .3)
    x = x[max(0, first * h - int(.03 * RATE)):][:int(.8 * RATE)]
    return [fade(onepole(x, 900), .005, .2) + [0.0] * (n - len(x))]


def loop(name, start, lo, hi, xf):
    """Musical loop: the end point in [lo, hi] s whose sound matches the start best, crossfaded over xf seconds."""
    ch = read(os.path.join(SRC, name + ".wav"))
    m = [a + b for a, b in zip(*ch)]
    s0, win = int(start * RATE), int(6 * RATE)
    h = RATE // 200
    bands = [onepole(m, 150), onepole(m, 2500, True)]   # kick / hats: their onsets carry the rhythm
    lev = [[math.log(1e-4 + math.sqrt(sum(v * v for v in b[i:i + h:2]) / h)) for i in range(0, len(m), h)] for b in bands]
    e = [sum(max(0.0, l[i] - l[i - 2]) for l in lev) if i > 1 else 0.0 for i in range(len(lev[0]))]
    def score(a, x, y, k):
        p, q = a[x:x + k], a[y:y + k]
        mp, mq = sum(p) / k, sum(q) / len(q)
        num = sum((u - mp) * (v - mq) for u, v in zip(p, q))
        return num / (math.sqrt(sum((u - mp) ** 2 for u in p) * sum((v - mq) ** 2 for v in q)) + 1e-9)
    k = win // h
    cands = [c for c in range(int(lo * 200), min(int(hi * 200), len(e) - k))]
    c = max(cands, key=lambda c: score(e, s0 // h, c, k))
    env_score = score(e, s0 // h, c, k)
    d = onepole(m, 1500)
    best = max(range(c * h - h * 2, c * h + h * 2, 12), key=lambda p: sum(d[s0 + i] * d[p + i] for i in range(0, RATE, 24)))
    n = int(xf * RATE)
    out = []
    for x in ch:
        y = x[s0:best]
        for i in range(n):                     # the part before the start point leads back into it
            t = i / n
            y[-n + i] = y[-n + i] * math.cos(t * math.pi / 2) + x[s0 - n + i] * math.sin(t * math.pi / 2)
        out.append(y)
    print("loop", name, "%.2f..%.2f s match %.2f" % (start, best / RATE, env_score))
    return out


def stereo(name, length, out=.4):
    c = read(os.path.join(SRC, name + ".wav"))
    return [fade(x[:int(length * RATE)], 0, out) for x in c]


LONG = {
    "Music/MUS_MainMenu": lambda: loop("darksci_title", 34.0, 120, 190, 4.0),
    "Music/MUS_Ch1_Explore": lambda: read(os.path.join(SRC, "mus_claimed_loop.wav")),
    "Music/MUS_Ch1_Combat": lambda: loop("mus_open_warfare", 26.0, 98.2, 98.7, .1),   # 24 bars of 3.02 s
    "Music/MUS_Stinger_ChapterComplete": lambda: stereo(G + "EndOfRound-Victory_01", 6.0, 1.0),
    "Ambience/AMB_Rain_Loop": lambda: read(os.path.join(SRC, "rain_3.wav")),   # already seamless
}

if __name__ == "__main__":
    import json
    ref_file = os.path.join(OUT, "reference_levels.json")
    refs = json.load(open(ref_file)) if os.path.exists(ref_file) else {}
    only = sys.argv[2:]
    jobs = dict(SFX); jobs["SFX_Chrono_Heartbeat"] = heartbeat; jobs.update(LONG)
    for rel in jobs:
        if rel not in refs:                    # first run: measure the sound that is being replaced
            old = read(os.path.join(OUT, rel + ".wav"))
            refs[rel] = round(mean(old) if rel in LONG else loud(old), 2)
    json.dump(refs, open(ref_file, "w"), indent=1)
    for rel, make in jobs.items():
        if only and not any(o in rel for o in only): continue
        save(rel, make(), refs[rel] + sum(v for k, v in ADJUST.items() if k in rel), mean if rel in LONG else loud)
