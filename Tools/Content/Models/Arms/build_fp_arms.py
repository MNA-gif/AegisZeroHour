# GDD §21.3 · Kaelen's armoured right arm for the first-person view (own model): 19 rigid parts, each in the space of its bone (Belica skeleton, right
# side: -x runs to the finger tip, -y is the back of the hand, +y the palm, +z the thumb side; forearm and upper arm: -z back, +z palm side, +y elbow
# point). The left arm uses the same meshes with scale -1 (the left bones are the right ones turned inside out).
# blender -b --factory-startup --python build_fp_arms.py -- <out folder or -> [blend file to save the parts in]
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import *

ARGS = sys.argv[sys.argv.index("--") + 1:]
MATS = ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Glow"]
LOOK["Shell"] = ((0.034, 0.038, 0.046), 0.35, 0.40, (0.36, 0.37, 0.40), 0); LOOK["Panel"] = ((0.135, 0.150, 0.172), 0.35, 0.40, (0.46, 0.47, 0.50), 0)
reset(); PARTS = []


def sup(a, b, p, n, c=(0, 0), a0=0):
    """super-ellipse section (y, z) with half sizes a, b"""
    out = []
    for k in range(n):
        t = TAU * k / n + a0; ct, st = math.cos(t), math.sin(t)
        out.append((c[0] + a * math.copysign(abs(ct) ** (2 / p), ct), c[1] + b * math.copysign(abs(st) ** (2 / p), st)))
    return out


def tube(k, secs, mat, p=2.6, n=24, **kw):
    """body through sections (x, half y, half z, centre y, centre z)"""
    return k.rings([[(x, y, z) for y, z in sup(a, b, p, n, (cy, cz))] for x, a, b, cy, cz in secs], mat, **kw)


def shell(k, x0, x1, r0, r1, a0, a1, t, mat, ch=0.12, n=9, cy=0.0, flat=0.86, bevel=None, z=1.0):
    """curved plate over the back (-y) of a finger: angles a0..a1 from the back, radius r0 -> r1, thickness t"""
    R = []; s = 1 if x1 > x0 else -1; L = abs(x1 - x0)
    for u, c in ((0, ch), (ch / L, 0), (1 - ch / L, 0), (1, ch)):
        x = x0 + (x1 - x0) * u; r = r0 + (r1 - r0) * u
        A = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        out = [(x, cy - max(math.cos(a), -0.2) * (r + t - c) * flat, math.sin(a) * (r + t - c) * z) for a in A]; inn = [(x, cy - math.cos(a) * (r - .12) * flat, math.sin(a) * (r - .12) * z) for a in A]
        R.append(out + inn[::-1])
    return k.rings(R, mat, bevel)


def finger(bone, L, r, seg, seed):
    """seg 1 = next to the hand, 2 = middle, 3 = tip"""
    k = Kit("SM_FPArm_" + bone, MATS, 0.035, seed); tip = seg == 3; e = r * (1.02 if tip else 0.86); S = []
    # glove core with round ends: the joints never open a gap
    for i in range(6): a = math.pi / 2 * i / 5; S.append((r * .92 * math.cos(a) if i < 5 else 0, r * math.sin(a) * .93 + .02, r * math.sin(a) + .02, 0, 0))
    m = r * (.90 if tip else .95); S.append((-L * .5, m * .95, m, .02, 0))
    for i in range(6): a = math.pi / 2 * i / 5; q = r * (.84 if tip else .93); S.append((-L - e * .92 * math.sin(a) + (e * .3 if tip else 0), q * math.cos(a) * .92 + .02, q * math.cos(a) + .02, .10 if tip else 0, 0))
    tube(k, S, "Rubber", 2.3, 20, bevel=0)
    # hinge pin through the joint
    if seg > 1:
        for s in (-1, 1): k.lathe([(0, .50 * r), (.10, .50 * r), (.16, .40 * r), (.16, .20 * r), (.09, .18 * r), (.09, 0)], "Steel", (0, -.10, s * (r - .06)), (0, 0, s), 16, bevel=0)
    # armour on the back: main shell, raised keel, side line
    a = 84 if seg < 3 else 92; x0, x1 = (-.62 * r if seg > 1 else -.35), -L + (.40 * r if not tip else -.42 * r)
    shell(k, x0, x1, r * 1.0, r * (.94 if not tip else .84), -a, a, .20, "Shell", .10, 10)
    top = -(r * .86 + .16); xm = (x0 + x1) / 2; h = abs(x1 - x0) / 2
    k.prism(rnd([(xm - h * .74, -.42 * r), (xm - h * .92, 0), (xm - h * .74, .42 * r), (xm + h * .66, .52 * r), (xm + h * .86, 0), (xm + h * .66, -.52 * r)], .12), top + .06, top - .16, "Panel", .07, plane="xz", bevel=.03)
    if seg == 1:
        k.prism(rnd([(xm - h * .40, -.09), (xm - h * .40, .09), (xm + h * .3, .09), (xm + h * .3, -.09)], .05), top - .12, top - .19, "Glow", plane="xz", bevel=0)
    # rubber pads on the palm side
    n = 3 if seg != 2 else 2
    for i in range(n):
        x = -L * (.24 + .56 * (i + .5) / n) - (.25 * L if tip else 0) * .4
        k.prism(rnd([(x - .30, -.56 * r), (x - .30, .56 * r), (x + .30, .56 * r), (x + .30, -.56 * r)], .14), r * .80, r * .96, "Dark", .05, plane="xz", bevel=.02)
    PARTS.append(k.done(ao=.8, rays=16))


for f, (l1, l2, l3), r, sd in (("index", (4.32, 2.24, 2.15), 1.04, 11), ("middle", (4.18, 2.88, 2.2), 1.08, 21), ("ring", (3.66, 2.86, 2.1), 1.04, 31), ("pinky", (2.58, 2.15, 1.85), .96, 41)):
    for i, L in enumerate((l1, l2, l3), 1): finger("%s_0%d_r" % (f, i), L, r * (1.0, .97, .93)[i - 1], i, sd + i)
finger("thumb_02_r", 3.48, 1.16, 2, 52); finger("thumb_03_r", 2.35, 1.10, 3, 53)

# thumb root: the ball of the thumb and its plate
k = Kit("SM_FPArm_thumb_01_r", MATS, .05, 51)
tube(k, [(2.0, .5, .5, .1, 0), (1.6, 1.25, 1.25, .1, 0), (.4, 1.72, 1.7, .1, 0), (-1.6, 1.66, 1.66, .05, 0), (-3.6, 1.36, 1.36, 0, 0), (-4.9, 1.12, 1.14, 0, 0), (-5.6, .7, .7, 0, 0), (-5.85, .25, .25, 0, 0)], "Rubber", 2.3, 20, bevel=0)
shell(k, -.6, -4.25, 1.66, 1.24, -80, 80, .22, "Shell", .12, 10); k.prism(rnd([(-3.8, -.5), (-4.0, 0), (-3.8, .5), (-1.4, .72), (-.9, 0), (-1.4, -.72)], .15), -1.36, -1.72, "Panel", .08, plane="xz"); k.bolt((-1.9, -1.70, 0), (0, -1, 0), .26, .1)
PARTS.append(k.done(ao=1))

# hand: glove, back plates, hydraulics, knuckle guards, palm pads
k = Kit("SM_FPArm_hand_r", MATS, .06, 61)
KN = {"index": (-10.61, .24, 2.15), "middle": (-10.51, -.21, -.20), "ring": (-9.72, .34, -2.31), "pinky": (-8.49, .96, -4.17)}
tube(k, [(2.2, 2.2, 2.7, 0, 0), (.6, 2.25, 2.85, 0, 0), (-1.2, 2.05, 3.25, .05, .05), (-3.2, 1.85, 3.65, .25, -.15), (-5.6, 1.72, 3.95, .35, -.45), (-7.8, 1.55, 4.05, .40, -.78), (-9.0, 1.35, 3.75, .38, -.62), (-10.0, 1.02, 2.6, .2, .3), (-10.5, .55, 1.7, .1, .7)], "Rubber", 3.0, 32, bevel=0)
# lower armour shell wrapped over both edges of the hand
sh = [(-1.4, -2.35), (-1.4, 2.35), (-3.0, 3.35), (-8.8, 3.35), (-9.7, 2.6), (-9.35, .9), (-9.45, -1.0), (-8.6, -3.1), (-7.4, -4.75), (-5.4, -4.75), (-3.0, -3.65)]
k.prism(rnd(sh, .45), -1.05, -2.20, "Shell", .30, plane="xz", bevel=.07)
for z, rx, x0, x1 in ((3.55, -58, -2.9, -8.6), (-4.55, 52, -3.4, -7.6)):
    with k.at((0, -.35, z), (rx, 0, 0)): k.prism(rnd([(x0, -.95), (x0 - .5, 1.05), (x1 + .5, 1.05), (x1, -.95)], .3), -.35, -.95, "Shell", .15, plane="xz")
# raised centre plate with the glow line, bolts
k.prism(rnd([(-1.9, -1.55), (-1.9, 1.55), (-3.4, 2.25), (-7.2, 2.25), (-8.0, 1.5), (-8.0, -1.7), (-7.0, -2.7), (-3.6, -2.5)], .4), -2.1, -2.78, "Panel", .20, plane="xz", bevel=.06)
k.prism(rnd([(-3.2, -.95), (-3.2, .95), (-6.4, .95), (-6.9, .5), (-6.9, -.95)], .25), -2.7, -3.02, "Shell", .12, plane="xz")
k.prism(rnd([(-3.8, -.42), (-3.8, .42), (-6.1, .42), (-6.1, -.42)], .15), -2.98, -3.07, "Glow", .02, plane="xz", bevel=0)
for i in range(3): k.box((-4.25 - i * .72, -3.08, 0), (.16, .12, 1.0), "Dark", bevel=0)
for x, z in ((-2.5, 1.35), (-2.5, -1.35), (-7.35, 1.75), (-7.2, -2.1)): k.bolt((x, -2.76, z), (0, -1, 0), .27, .12)
# two hydraulic rams from the wrist to the knuckles
for z, x1 in ((2.95, -9.0), (-3.35, -8.0)):
    k.cyl((-1.5, -2.35, z * .86), (-5.2, -2.35, z), .46, "Dark", 16, bevel=.05); k.cyl((-5.1, -2.35, z), (x1, -2.05, z * .97), .25, "Steel", 12, bevel=0); k.ring((-5.15, -2.35, z), (-1, 0, 0), .24, .54, .28, "Steel", 16, bevel=.03); k.ring((-2.3, -2.35, z * .89), (-1, 0, 0), .4, .53, .3, "Accent", 16, bevel=.02)
# knuckle guards: four thick caps, one a finger
for f, (x, y, z) in KN.items():
    w = 1.02 if f != "pinky" else .92
    with k.at((x + .35, y, z), (0, (0, 0, 4, 12)[list(KN).index(f)], 0)):
        k.rings([[(px, py, s * w * q) for px, py in rnd([(1.35, -1.05), (.95, -2.05), (-.45, -2.12), (-1.05, -1.5), (-1.05, -.9), (0, -1.0)], .22)] for s, q in ((-1, .82), (-1, 1.0), (1, 1.0), (1, .82))], "Shell", .06)
        k.prism(rnd([(.62, -.42), (.62, .42), (-.28, .42), (-.42, 0), (-.28, -.42)], .12), -2.02, -2.24, "Steel", .07, plane="xz", bevel=.03)
# palm: grip pads
for x0, x1, z0, z1 in ((-7.4, -9.4, -3.4, 2.3), (-2.4, -6.6, -4.0, -1.6)): k.prism(rnd([(x0, z0), (x0, z1), (x1, z1), (x1, z0)], .5), 1.55, 2.12, "Dark", .2, plane="xz", bevel=.05)
for i in range(4): k.box((-7.9 - i * .42, 2.12, -.5), (.16, .1, 4.6), "Rubber", bevel=0)
PARTS.append(k.done(ao=1.6))


def armour(k, secs, t, mat, p=3.2, n=36, bevel=.08):
    """closed armour tube with real wall thickness"""
    A = [(x, a + t, b + t, cy, cz) for x, a, b, cy, cz in secs]; B = secs[::-1]
    return k.rings([[(x, y, z) for y, z in sup(a, b, p, n, (cy, cz))] for x, a, b, cy, cz in A + B], mat, bevel, loop=True)


# wrist half of the forearm (turns with the wrist). x: 0 = wrist joint, + = to the elbow; -z = back of the arm
k = Kit("SM_FPArm_lowerarm_twist_01_r", MATS, .07, 71)
S = []
for i in range(6): S += [(-1.9 + i * .72, 2.75 + .05 * i, 2.35 + .05 * i, 0, 0), (-1.54 + i * .72, 3.08 + .05 * i, 2.68 + .05 * i, 0, 0)]
tube(k, S + [(13.0, 3.7, 3.4, 0, 0)], "Rubber", 2.4, 28, bevel=0)
g = armour(k, [(1.9, 3.7, 3.25, 0, 0), (3.4, 3.95, 3.5, 0, 0), (8.0, 4.35, 3.95, .1, 0), (12.6, 4.75, 4.35, .15, 0)], .55, "Shell")
k.cut(g, [k.prism(rnd([(4.0, -1.1), (4.8, -2.4), (10.4, -2.4), (11.4, -1.1), (11.4, 1.1), (10.4, 2.4), (4.8, 2.4), (4.0, 1.1)], .3), -3.95 - z, -7.5, "Dark", plane="xy", keep=False) for z in (.25,)] +
         [k.box((6.2 + i * 1.3, -6.0, 1.2), (.62, 4.0, 2.2), "Dark", keep=False) for i in range(4)])
armour(k, [(1.2, 3.55, 3.1, 0, 0), (2.5, 3.75, 3.3, 0, 0)], .85, "Panel", bevel=.10)                                     # cuff ring
# back plate: heavy, stepped, with the glow slot
k.prism(rnd([(2.2, -2.0), (2.2, 2.0), (3.4, 2.9), (11.6, 3.25), (12.9, 2.2), (12.9, -2.2), (11.6, -3.25), (3.4, -2.9)], .5), -3.9, -5.15, "Shell", .38, plane="xy", bevel=.09)
k.prism(rnd([(3.6, -1.7), (3.6, 1.7), (5.0, 2.2), (10.6, 2.4), (11.8, 1.5), (11.8, -1.5), (10.6, -2.4), (5.0, -2.2)], .4), -5.05, -5.62, "Panel", .22, plane="xy", bevel=.07)
k.prism(rnd([(5.2, -.62), (5.2, .62), (9.8, .62), (10.3, 0), (9.8, -.62)], .2), -5.55, -5.80, "Dark", .08, plane="xy"); k.prism(rnd([(5.7, -.26), (5.7, .26), (9.4, .26), (9.4, -.26)], .12), -5.78, -5.86, "Glow", plane="xy", bevel=0)
for x, y in ((4.4, 1.3), (4.4, -1.3), (10.9, 1.6), (10.9, -1.6)): k.bolt((x, y, -5.60), (0, 0, -1), .34, .15)
# ram on the thumb side, hoses on the other
k.cyl((3.0, -4.75, -.9), (10.2, -5.35, -.9), .82, "Dark", 20, bevel=.07); k.cyl((1.4, -4.45, -.9), (3.1, -4.7, -.9), .42, "Steel", 14, bevel=0); [k.ring((x, -4.75 - (x - 3) * .083, -.9), (1, .083, 0), .7, .98, .42, m, 20, bevel=.03) for x, m in ((3.3, "Steel"), (6.4, "Accent"), (9.9, "Steel"))]
for z in (-.6, .6): k.sweep([(2.4, 4.35, z), (4.5, 5.0, z * 1.1), (8.0, 5.3, z * 1.2), (12.2, 5.35, z)], .30, "Rubber", 10); 
for x in (4.4, 9.2): k.box((x, 5.0 + (x - 4.4) * .05, 0), (.8, .75, 2.4), "Steel", .12)
k.prism(rnd([(3.8, -2.0), (3.8, 2.0), (10.8, 2.4), (10.8, -2.4)], .6), 3.9, 4.55, "Dark", .25, plane="xy", bevel=.07); [k.prism(rnd([(x, -2.3), (x, 2.3), (x + 1.0, 2.3), (x + 1.0, -2.3)], .2), 4.45, 4.85, "Rubber", .1, plane="xy") for x in (5.0, 8.6)]
PARTS.append(k.done(ao=2.0))

# elbow half of the forearm: x 0 = elbow, - = to the wrist
k = Kit("SM_FPArm_lowerarm_r", MATS, .08, 81)
k.ball((0, 0, 0), 4.6, "Rubber", 24); tube(k, [(1.0, 4.2, 4.0, 0, 0), (-4, 4.5, 4.3, 0, 0), (-13.4, 4.1, 3.8, 0, 0)], "Rubber", 2.4, 28, bevel=0)
for i in range(3): armour(k, [(-12.6 + i * .78, 4.35, 3.98, .1, 0), (-12.15 + i * .78, 4.35, 3.98, .1, 0)], .42, "Steel" if i == 1 else "Dark", bevel=.04)          # turning ring between both halves
f = armour(k, [(-3.0, 5.6, 5.3, .2, 0), (-6.4, 5.45, 5.1, .2, 0), (-10.4, 4.85, 4.45, .15, 0)], .62, "Shell")
k.cut(f, [k.box((-6.4, -8.0, 1.6 * s), (4.6, 5.0, .55), "Dark", keep=False) for s in (-1, 0, 1)])
k.prism(rnd([(-2.6, -2.4), (-2.6, 2.4), (-4.2, 3.4), (-8.8, 3.0), (-10.2, 1.9), (-10.2, -1.9), (-8.8, -3.0), (-4.2, -3.4)], .5), -4.9, -6.55, "Panel", .40, plane="xy", bevel=.09)
k.prism(rnd([(-4.0, -1.0), (-4.0, 1.0), (-8.6, .8), (-8.6, -.8)], .3), -6.5, -6.8, "Dark", .1, plane="xy"); [k.bolt((x, y, -6.52), (0, 0, -1), .36, .16) for x, y in ((-4.2, 2.2), (-4.2, -2.2), (-8.9, 1.9), (-8.9, -1.9))]
# elbow cap and its hinges
k.rings([[(x, y, z * q) for x, y in rnd([(3.4, 3.0), (3.9, 5.2), (1.2, 7.2), (-3.4, 6.9), (-4.4, 5.4), (-2.0, 4.0)], .6)] for z, q in ((-3.1, .86), (-3.1, 1.0), (3.1, 1.0), (3.1, .86))], "Panel", .10)
for s in (-1, 1): k.lathe([(0, 2.5), (.9, 2.5), (1.15, 2.2), (1.15, 1.4), (.8, 1.3), (.8, .7), (1.2, .6), (1.2, 0)], "Steel", (0, 0, s * 4.2), (0, 0, s), 32, bevel=.05)
PARTS.append(k.done(ao=2.5))

# upper arm
k = Kit("SM_FPArm_upperarm_r", MATS, .09, 91)
tube(k, [(3.5, 3.0, 3.2, 0, 0), (1.5, 5.0, 5.4, 0, 0), (-6, 5.4, 5.6, 0, 0), (-15, 4.9, 5.0, .1, 0), (-24, 4.4, 4.4, .4, 0), (-27, 3.6, 3.8, .6, 0)], "Rubber", 2.4, 28, bevel=0)
armour(k, [(-5.0, 5.7, 5.9, 0, 0), (-12, 5.6, 5.8, 0, 0), (-18.5, 5.2, 5.3, .1, 0)], .65, "Shell"); [armour(k, [(-20.4 - i * 1.5, 4.95 - i * .1, 4.95 - i * .1, .25, 0), (-21.3 - i * 1.5, 4.9 - i * .1, 4.9 - i * .1, .25, 0)], .35, "Dark", bevel=.05) for i in range(3)]
k.prism(rnd([(-5.8, -3.0), (-5.8, 3.0), (-8, 3.8), (-15.5, 3.4), (-17.8, 2.0), (-17.8, -2.0), (-15.5, -3.4), (-8, -3.8)], .6), -5.6, -7.2, "Panel", .45, plane="xy", bevel=.10); k.prism(rnd([(-8.5, -.5), (-8.5, .5), (-15, .5), (-15, -.5)], .2), -7.15, -7.4, "Accent", .06, plane="xy")
k.rings([[(x, y, z) for y, z in sup(a, b, 2.6, 32, (0, -.8))] for x, a, b in ((5.5, 1.5, 1.5), (5.0, 4.6, 4.8), (2.5, 7.0, 7.4), (-2.5, 7.6, 8.0), (-6.0, 7.0, 7.4), (-6.0, 6.2, 6.6), (-1, 6.2, 6.6), (4, 3, 3))], "Shell", .10)
PARTS.append(k.done(ao=2.5))

# the way from the shoulder to the body: only seen when a hand reaches far out (glory kills); same bone as the upper arm
k = Kit("SM_FPArm_shoulder_r", MATS, .10, 92)
tube(k, [(3, 5.6, 5.8, 0, 0), (8, 6.6, 6.8, 0, 0), (20, 7.0, 7.2, 0, 0), (34, 7.6, 7.8, 0, 0), (56, 8.6, 8.8, 0, 0), (58, 6, 6, 0, 0)], "Rubber", 2.4, 28, bevel=0)
for i in range(4): armour(k, [(6.4 + i * 1.5, 6.5 + i * .12, 6.7 + i * .12, 0, 0), (7.3 + i * 1.5, 6.55 + i * .12, 6.75 + i * .12, 0, 0)], .35, "Dark", bevel=.05)
armour(k, [(13.0, 7.2, 7.4, 0, 0), (20, 7.5, 7.7, 0, 0), (28, 7.7, 7.9, 0, 0)], .7, "Shell"); armour(k, [(29.5, 7.8, 8.0, 0, 0), (54, 8.8, 9.0, 0, 0)], .6, "Shell")
PARTS.append(k.done(ao=2.5))

if ARGS[0] != "-":
    for o in PARTS: export(o, ARGS[0])
if len(ARGS) > 1: bpy.ops.wm.save_as_mainfile(filepath=ARGS[1])
print("PARTS", len(PARTS), sum(len(o.data.polygons) for o in PARTS), "faces")
