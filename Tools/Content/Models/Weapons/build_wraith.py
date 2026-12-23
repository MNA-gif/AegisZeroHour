# GDD §21.4 · "Wraith" compact SMG (own model): perforated barrel shroud, side charging handle, straight magazine, mini holo sight.
# Parts: bolt with handle, magazine, selector, trigger. Unreal cm: +y barrel, +z up, palm at (0, -15, -7).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("Wraith")
k = Kit("SM_Wraith_Body", MATS, 0.07, 3, flipx=True); AX = 4.6
# upper and lower receiver with a parting line
up = k.slab(rnd([(-21, 3.0), (-21, 6.0), (-19.4, 7.4), (9.6, 7.4), (11.0, 6.4), (11.0, 2.6), (-19, 2.6)], .3), 4.3, "Shell", .55, bevel=.09)
k.cut(up, [k.box((2.9, -3.4, 5.0), (3.0, 7.6, 1.9), "Dark", keep=False), k.box((-2.6, 0.5, 5.6), (1.4, 14.5, .8), "Dark", keep=False)])
k.box((.8, -3.4, 5.0), (1.4, 7.4, 1.7), "Dark", bevel=.02)
lo = k.slab(rnd([(-19.8, 2.45), (-20.2, .4), (-18.9, -.6), (-4.2, -.6), (-3.0, -3.6), (5.4, -3.6), (6.6, -1.0), (10.6, .1), (10.6, 2.45)], .35), 3.9, "Shell", .45, bevel=.09)
k.cut(lo, k.box((0, 1.1, -2.0), (2.5, 5.7, 4.0), "Dark", keep=False))
# magazine well collar
c = k.slab(rnd([(-3.4, -2.6), (-3.6, -4.4), (5.6, -4.4), (5.8, -2.6)], .3), 4.4, "Dark", .3); k.cut(c, k.box((0, 1.1, -3.6), (2.5, 5.7, 4.0), "Dark", keep=False))
# side plates
for s in (-1, 1):
    pl = k.prism(rnd([(-18.6, 3.3), (-17.6, 6.6), (-9.0, 6.6), (-8.2, 5.4), (-8.2, 3.3)], .3), s * 2.0, s * 2.48, "Panel", .12, bevel=.05)
    k.cut(pl, [k.prism(rnd([(-16.4 + i * 1.5, 3.9), (-15.7 + i * 1.5, 3.9), (-14.6 + i * 1.5, 6.0), (-15.3 + i * 1.5, 6.0)], .2), s * 1.8, s * 3, "Dark", keep=False) for i in range(3)])
    k.prism(rnd([(2.4, 3.3), (2.4, 6.6), (8.4, 6.6), (9.8, 5.2), (9.8, 3.3)], .3), s * 2.0, s * 2.46, "Panel", .12, bevel=.05)
    k.prism(rnd([(-16.6, .3), (-16.0, 1.9), (-6.0, 1.9), (-5.2, .3)], .3), s * 1.85, s * 2.2, "Dark", .1, bevel=.04)
    k.prism([(3.4, 4.3), (3.4, 4.5), (8.4, 4.5), (8.4, 4.3)], s * 2.44, s * 2.54, "Glow", bevel=0)
    for y, z in ((-17.4, 3.9), (-9.0, 6.0), (3.1, 6.0), (9.0, 3.9)): k.bolt((s * 2.44, y, z), (s, 0, 0), .27, .13)
    k.cyl((s * 1.8, -18.6, .9), (s * 2.35, -18.6, .9), .5, "Steel", 18); k.cyl((s * 1.8, 8.4, 1.2), (s * 2.35, 8.4, 1.2), .42, "Steel", 18)
k.text("WRAITH", (2.23, -7.0, .72), (0, -1, 0), (0, 0, 1), .92, "Mark", .02); k.text("LM-9 / 4.6", (2.23, -12.0, .72), (0, -1, 0), (0, 0, 1), .45, "Mark", .02)
# perforated shroud round the barrel: octagon with three rows of holes a side
n = 8; sh = k.lathe([(0, 1.95), (0, 2.62), (24.5, 2.62), (25.6, 2.2), (25.6, 1.75), (0, 1.75), (0, 1.95)], "Dark", (0, 10.6, AX), (0, 1, 0), n, bevel=.08, a0=TAU / 16)
cut = []
for a in range(8):
    with k.at((0, 0, AX), (0, a * 45, 0)):
        if a in (0, 4): cut += [k.prism(rnd([(13.6 + i * 3.7, -.55), (13.6 + i * 3.7, .55), (16.2 + i * 3.7, .55), (16.2 + i * 3.7, -.55)], .5, 4), 1.0, 4.0, "Dark", keep=False) for i in range(6)]
        else: cut += [k.cyl((1.0, 14.0 + i * 2.45, 0), (4.0, 14.0 + i * 2.45, 0), .62, "Dark", 14, keep=False) for i in range(9)]
k.cut(sh, cut)
k.lathe([(0, 1.15), (26, 1.15), (26.2, 1.0), (27.4, 1.0), (27.4, .52), (20, .52), (20, 0)], "Steel", (0, 10.0, AX), (0, 1, 0), 28, bevel=.04)
for i in range(4): k.ring((0, 15 + i * 5.2, AX), (0, 1, 0), 1.1, 1.42, .7, "Glow", 24, bevel=.02)
k.lathe([(0, 1.7), (.4, 2.35), (4.6, 2.35), (5.2, 2.0), (5.2, .7), (3.2, .55), (0, .55), (0, 1.7)], "Steel", (0, 35.4, AX), (0, 1, 0), 32, bevel=.06)
for i in range(5): k.ring((0, 36.4 + i * .8, AX), (0, 1, 0), 2.3, 2.44, .3, "Dark", 32, bevel=0)
# hand guard under the shroud with a stop for the hand
hg = k.slab(rnd([(10.8, 2.6), (10.8, .2), (13.0, -1.6), (24.4, -1.6), (26.2, -3.8), (27.8, -3.8), (28.2, .4), (27.0, 2.6)], .6, 4), 3.7, "Rubber", .7, bevel=.10)
for i in range(6): k.both([(13.6 + i * 1.7, -1.0), (14.3 + i * 1.7, -1.0), (15.0 + i * 1.7, 1.5), (14.3 + i * 1.7, 1.5)], 1.7, 1.98, "Dark", ch=.08, bevel=0)
# top rail, sights
rail(k, -19.0, 12.0, 7.3); SIGHT = red_dot(k, -7.5, 8.25, .78, "Glow")
k.box((0, 33.6, AX + 3.0), (.5, 1.5, 1.3), "Dark", .1); k.box((0, 33.6, AX + 3.75), (.2, .9, .25), "Accent", bevel=0)
# no stock (compact): end cap with a sling eye
k.slab(rnd([(-20.6, 6.9), (-22.4, 6.4), (-22.9, 4.6), (-22.6, 1.8), (-20.6, .8)], .5), 3.7, "Dark", .55, bevel=.09)
k.slab(rnd([(-22.2, 5.9), (-23.3, 5.6), (-23.6, 4.4), (-23.3, 2.6), (-22.2, 2.3)], .4), 2.7, "Rubber", .35, bevel=.09)
for s in (-1, 1): k.bolt((s * 1.85, -21.6, 5.4), (s, 0, 0), .32); k.bolt((s * 1.85, -21.6, 2.4), (s, 0, 0), .32)
k.ring((-2.35, -21.6, 3.9), (1, 0, 0), .55, .92, .4, "Steel", 18, bevel=.05)
pistol_grip(k, .2); trigger_guard(k, -12.6, -4.2, -.3, 4.4)
body = k.done()

k = Kit("SM_Wraith_Bolt", MATS, .05, 5, flipx=True)          # goes back 6 cm; the handle sticks out on the left
k.lathe([(0, .8), (6.8, .8), (7.0, .6)], "Steel", (1.1, -6.8, 5.0), (0, 1, 0), 22); k.box((-2.3, 6.2, 5.6), (1.0, 1.5, .62), "Dark", .1); k.lathe([(0, .5), (.3, .62), (1.9, .62), (2.1, .45), (2.1, 0)], "Dark", (-2.6, 6.2, 5.6), (-1, 0, 0), 18)
bolt = k.done(ao=1)

k = Kit("SM_Wraith_Mag", MATS, .07, 6)
m = k.slab(rnd([(-1.6, .2), (3.8, .2), (3.8, -15.6), (3.3, -16.4), (-1.2, -16.0), (-1.6, -15.0)], .4), 2.25, "Dark", .35); k.cut(m, [k.box((s * 1.25, 1.1, -5.6 - i * 2.4), (.5, 1.1, 1.5), "Dark", keep=False) for i in range(4) for s in (-1, 1)])
for i in range(4): k.box((0, 1.1, -5.6 - i * 2.4), (1.75, .9, 1.3), "Brass", .1, bevel=.02)
k.slab(rnd([(-2.1, -15.2), (-2.1, -16.8), (4.3, -17.5), (4.3, -15.7)], .3), 2.75, "Rubber", .3); k.lathe([(0, .5), (3.0, .5), (3.9, .25)], "Brass", (0, -.8, .55), (0, 1, 0), 14)
mag = k.done(ao=1.5)
trig = trigger("SM_Wraith_Trigger"); trig["at"] = (0, -8.8, -.5)
print("SIGHT", SIGHT, "MUZZLE y 40.6 z", AX)
finish([body, bolt, mag, trig], [((86, 0, 26), (0, 0, 0), 30), ((-78, 14, 24), (0, 0, 0), 30), ((-16, -56, 20), (-1, 20, 1), 30), ((44, -26, 18), (0, -2, 2), 34)])
