# GDD §21.4 · "ARC-9" arc cannon (own model): battery block, three capacitor rings that spin up, three electrodes round an emitter ball.
# Parts: capacitor ring (x3), electrode claw (x3 round the barrel), battery, trigger. Unreal cm: +y barrel, +z up, palm at (0, -15, -7).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("ARC9")
k = Kit("SM_ARC9_Body", MATS, 0.09, 3, flipx=True); AX = 3.6
rec = k.slab(rnd([(-23, .6), (-24.4, 3.6), (-23.4, 7.4), (-20.6, 8.8), (4.4, 8.8), (7.6, 7.4), (9.4, 4.2), (9.4, -.6), (6.6, -2.8), (-2.8, -2.8), (-4.2, -.8), (-20, -.8)], .5), 5.8, "Shell", .9, bevel=.11)
k.cut(rec, k.box((0, 1.6, -2.6), (4.6, 7.6, 5.0), "Dark", keep=False))
for s in (-1, 1):
    k.prism(rnd([(-22.0, 3.4), (-20.8, 7.2), (-10.6, 7.6), (-9.0, 6.0), (-9.0, 2.0), (-20.6, 1.8)], .5), s * 2.6, s * 3.4, "Panel", .25, bevel=.08)
    p = k.prism(rnd([(-7.6, 2.0), (-7.6, 7.4), (3.6, 7.6), (6.6, 6.2), (8.2, 3.4), (8.2, .2), (-6.0, .2)], .5), s * 2.6, s * 3.3, "Panel", .25, bevel=.08); k.cut(p, k.prism(rnd([(-6.2, 3.0), (-6.2, 6.4), (2.8, 6.4), (5.2, 4.6), (5.2, 3.0)], .5), s * 2.3, s * 3.8, "Dark", keep=False))
    k.prism(rnd([(-6.0, 3.2), (-6.0, 6.2), (2.7, 6.2), (5.0, 4.5), (5.0, 3.2)], .4), s * 2.75, s * 2.92, "Dark", bevel=0)
    for i in range(5): k.cyl((s * 2.9, -5.0 + i * 1.75, 3.5), (s * 2.9, -5.0 + i * 1.75, 5.9 - max(0, i - 3) * .7), .52, "Glow" if i % 2 == 0 else "Brass", 14, bevel=0)
    for y, z in ((-20.4, 2.9), (-10.2, 2.9), (-10.8, 6.6), (6.9, 1.3), (-6.8, 1.2)): k.bolt((s * 3.34, y, z), (s, 0, 0), .42, .18)
    for i in range(5): k.prism([(-19.6 + i * 1.5, .15), (-18.9 + i * 1.5, .15), (-18.1 + i * 1.5, 1.35), (-18.8 + i * 1.5, 1.35)], s * 2.85, s * 2.98, "Accent", bevel=0)          # hazard stripes
k.text("ARC-9", (3.43, -12.2, 4.6), (0, -1, 0), (0, 0, 1), 1.7, "Mark", .02); k.text("DANGER  60 KV", (3.43, -12.2, 3.7), (0, -1, 0), (0, 0, 1), .52, "Accent", .02)
# insulated barrel with ribbed ceramic, cage of three rods that carries the rings
k.lathe([(0, 2.9), (1.4, 2.9), (1.8, 2.2), (27.4, 2.2), (27.8, 1.8), (30.0, 1.8), (30.0, 0)], "Dark", (0, 9.0, AX), (0, 1, 0), 36, bevel=.06)
for i in range(16): k.ring((0, 11.6 + i * 1.62, AX), (0, 1, 0), 2.15, 2.72 if i % 4 else 2.95, .62, "Brass" if i % 4 else "Steel", 36, bevel=.05)
for a in (90, 210, 330):
    with k.at((0, 0, AX), (0, a, 0)): k.prism(rnd([(8.0, 4.6), (8.0, 6.0), (36.6, 5.8), (38.4, 4.8), (37.0, 4.2)], .4), -.75, .75, "Shell", .18, bevel=.07); k.prism([(12, 5.92), (12, 6.06), (34, 5.94), (34, 5.80)], -.22, .22, "Glow", bevel=0)
k.lathe([(0, 2.6), (0, 6.0), (.5, 6.4), (1.9, 6.4), (2.4, 6.0), (2.4, 2.6), (0, 2.6)], "Shell", (0, 7.8, AX), (0, 1, 0), 48, bevel=.07); k.lathe([(0, 1.7), (0, 5.8), (.4, 6.2), (1.5, 6.2), (1.9, 5.8), (1.9, 1.7), (0, 1.7)], "Shell", (0, 36.4, AX), (0, 1, 0), 48, bevel=.07)
k.ball((0, 41.6, AX), 1.75, "Glow", 24); k.lathe([(0, 1.8), (1.2, 2.0), (2.6, 1.2)], "Steel", (0, 38.2, AX), (0, 1, 0), 30)
# support grip under the cage
k.slab(rnd([(12.0, -1.8), (12.0, -3.4), (13.4, -4.6), (28.0, -4.6), (30.0, -3.2), (30.0, -1.8)], .7, 4), 4.4, "Rubber", .7, bevel=.11); [k.slab([(14.6 + i * 2.1, -4.4), (15.5 + i * 2.1, -4.4), (15.5 + i * 2.1, -4.85), (14.6 + i * 2.1, -4.85)], 3.4, "Dark", .1) for i in range(6)]; k.box((0, 21, -1.9), (3.0, 17.5, 1.2), "Dark", .2)
# cables, top cover, dot sight
for s in (-1, 1): k.sweep([(s * 2.4, -9.0, 8.4), (s * 3.9, -2.0, 9.2), (s * 4.2, 5.0, 9.0), (s * 3.6, 9.0, 8.2)], .46, "Rubber", 12); k.sweep([(s * 2.6, 6.0, -1.8), (s * 4.2, 9.0, -2.4), (s * 3.9, 13.0, -1.6), (s * 2.9, 15.0, -1.8)], .38, "Accent", 12)
k.slab(rnd([(-19.0, 8.6), (-18.0, 9.8), (2.0, 9.8), (4.0, 8.6)], .4), 3.0, "Dark", .35); rail(k, -16.5, 0.5, 9.75, 2.1); SIGHT = red_dot(k, -8.0, 10.75, .95, "Accent")
# short heavy stock
st = k.slab(rnd([(-22.6, 7.6), (-36.0, 7.8), (-37.4, 7.0), (-37.4, -5.2), (-34.6, -5.8), (-29.6, -2.0), (-22.6, .8)], {0: .4, 1: .5, 2: .5, 3: .8, 4: 1, 5: 2, 6: .4}, 4), 4.5, "Shell", .7, bevel=.10); k.cut(st, k.slab(rnd([(-28.2, 1.4), (-28.8, 5.2), (-34.6, 5.2), (-34.6, -2.6), (-33.4, -2.6)], .8, 4), 8, "Dark", keep=False))
k.slab(rnd([(-37.0, 8.0), (-39.4, 7.4), (-39.8, .6), (-39.4, -5.0), (-37.2, -5.8)], .6), 4.7, "Rubber", .7, bevel=.12); k.both(rnd([(-23.8, 5.8), (-24.0, 6.9), (-34.8, 7.0), (-35.4, 5.9)], .3), 2.2, 2.5, "Panel", ch=.12)
pistol_grip(k, .1); trigger_guard(k, -12.6, -4.4, -.6, 4.3)
body = k.done()

k = Kit("SM_ARC9_Ring", MATS, .07, 4)                         # pivot = centre, turns about y
r = k.lathe([(-1.0, 3.35), (-1.0, 4.25), (-.6, 4.7), (.6, 4.7), (1.0, 4.25), (1.0, 3.35), (-1.0, 3.35)], "Steel", (0, 0, 0), (0, 1, 0), 48, bevel=.05); c = []
for a in range(8):
    with k.at((0, 0, 0), (0, a * 45, 0)): c.append(k.box((4.7, 0, 0), (1.0, 1.0, 1.5), "Dark", keep=False))
k.cut(r, c)
for a in range(8):
    with k.at((0, 0, 0), (0, a * 45, 0)): k.box((4.38, 0, 0), (.36, .8, 1.2), "Glow", bevel=0)
    with k.at((0, 0, 0), (0, a * 45 + 22.5, 0)): k.cyl((3.2, 0, 0), (4.95, 0, 0), .42, "Brass", 14)
ring = k.done(ao=1.2); ring["at"] = (0, 16.4, AX)

k = Kit("SM_ARC9_Claw", MATS, .07, 5)                         # hinge at the origin; +z = away from the barrel
k.slab(rnd([(-1.0, -.7), (-1.0, .9), (1.4, 1.7), (7.4, 1.2), (12.6, -1.6), (13.0, -2.7), (12.0, -2.5), (7.2, -.5), (1.2, -.7)], .35), 1.7, "Panel", .3, bevel=.07); k.slab(rnd([(7.0, -.2), (12.4, -2.1), (14.2, -3.9), (11.6, -2.9), (6.8, -.9)], .15), .8, "Brass", .1)
k.cyl((-1.25, 0, 0), (1.25, 0, 0), .6, "Steel", 18); k.box((0, 3.6, 1.55), (.5, 3.6, .3), "Glow", bevel=0)
claw = k.done(ao=1.2); claw["at"] = (0, 38.0, AX + 5.2)

k = Kit("SM_ARC9_Battery", MATS, .08, 6)
b = k.slab(rnd([(-2.0, .6), (5.2, .6), (5.2, -10.6), (4.4, -11.6), (-1.2, -11.6), (-2.0, -10.6)], .5), 4.3, "Panel", .6, bevel=.09); k.cut(b, [k.box((s * 2.2, 1.6, -5.6), (1.0, 4.6, 6.6), "Dark", keep=False) for s in (-1, 1)])
for s in (-1, 1): [k.cyl((s * 1.7, .2 + i * 1.4, -8.6), (s * 1.7, .2 + i * 1.4, -2.6), .6, "Glow" if i == 1 else "Brass", 16, bevel=.03) for i in range(3)]; k.box((s * 1.95, 1.6, -5.6), (.4, 4.7, .6), "Dark", .08)
k.slab(rnd([(-2.4, -11.0), (-2.0, -12.8), (5.2, -12.8), (5.6, -11.0)], .4), 4.8, "Rubber", .5, bevel=.1); k.box((0, 1.6, -12.8), (1.6, 4.4, .4), "Accent", .1)
bat = k.done(ao=1.4)
trig = trigger("SM_ARC9_Trigger"); trig["at"] = (0, -8.8, -.9)
print("SIGHT", SIGHT, "MUZZLE y 50.5 z", AX)
finish([body, ring, claw, bat, trig], [((90, 4, 28), (0, 2, 0), 30), ((-86, 18, 26), (0, 3, 0), 30), ((-16, -58, 22), (-1, 20, 1), 30), ((44, 10, 20), (0, 24, 3), 34)], more=[(ring, (0, 16.4 + i * 7.4, AX), i * 15, False) for i in (1, 2)] + [(claw, (5.2 * math.sin(math.radians(a)), 38.0, AX + 5.2 * math.cos(math.radians(a))), a, False) for a in (120, 240)])
