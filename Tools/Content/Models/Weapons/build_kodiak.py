# GDD §21.4 · "Kodiak" heavy battle rifle (own model): no scope any more, a red dot on the rail. Parts: bolt, magazine, recoiling muzzle with barrel,
# trigger. Unreal cm: +y barrel, +z up, palm at (0, -15, -7).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("Kodiak")
k = Kit("SM_Kodiak_Body", MATS, 0.08, 3, flipx=True); AX = 4.4
up = k.slab(rnd([(-22, 2.8), (-22.4, 6.4), (-20.4, 8.2), (11.6, 8.2), (13.4, 7.0), (13.4, 2.4), (-20, 2.4)], .35), 5.0, "Shell", .7, bevel=.10)
k.cut(up, k.box((3.2, -3.0, 5.3), (3.2, 9.0, 2.4), "Dark", keep=False)); k.box((1.0, -3.0, 5.3), (1.6, 8.8, 2.2), "Dark", bevel=.02)
lo = k.slab(rnd([(-21.0, 2.2), (-21.4, .2), (-19.6, -.7), (-3.4, -.7), (-2.4, -3.0), (8.4, -3.4), (9.6, -.8), (13.0, .2), (13.0, 2.2)], .35), 4.4, "Shell", .5, bevel=.10); k.cut(lo, k.box((0, 3.0, -2.4), (2.9, 8.2, 4.4), "Dark", keep=False))
for s in (-1, 1):
    k.prism(rnd([(-19.8, 3.2), (-18.6, 7.2), (-8.8, 7.2), (-7.9, 6.2), (-7.9, 3.2)], .4), s * 2.3, s * 2.95, "Panel", .2, bevel=.06)
    k.prism(rnd([(2.0, 3.2), (2.0, 7.2), (10.0, 7.2), (12.4, 5.6), (12.4, 3.2)], .4), s * 2.3, s * 2.95, "Panel", .2, bevel=.06)
    k.prism(rnd([(-17.8, 0.2), (-17.0, 1.8), (-5.6, 1.8), (-4.8, .2)], .3), s * 2.1, s * 2.5, "Dark", .12)
    for y, z in ((-18.6, 4.0), (-8.9, 4.0), (-9.4, 6.5), (3.0, 6.5), (3.0, 4.0), (11.4, 4.0)): k.bolt((s * 2.92, y, z), (s, 0, 0), .33, .15)
    for i in range(3): k.prism(rnd([(4.6 + i * 1.8, 4.2), (5.4 + i * 1.8, 4.2), (6.4 + i * 1.8, 6.4), (5.6 + i * 1.8, 6.4)], .2), s * 2.9, s * 3.02, "Dark", bevel=0)
    k.cyl((s * 2.0, -19.4, .7), (s * 2.62, -19.4, .7), .55, "Steel", 20); k.cyl((s * 2.0, 10.8, .9), (s * 2.62, 10.8, .9), .5, "Steel", 20)
    k.prism(rnd([(-1.8, -2.6), (-1.2, -.9), (7.6, -.9), (8.4, -2.9)], .3), s * 2.1, s * 2.55, "Dark", .12)
k.text("KODIAK", (2.97, -10.2, 4.75), (0, -1, 0), (0, 0, 1), 1.15, "Mark", .02); k.text("HB-7 / 8.6 MM", (2.97, -10.2, 4.0), (0, -1, 0), (0, 0, 1), .45, "Mark", .02)
k.cyl((-2.1, -10.8, 1.0), (-2.75, -10.8, 1.0), .6, "Steel", 20); k.box((-2.85, -10.0, 1.0), (.4, 2.2, .5), "Accent", .08)       # selector
# hand guard: hexagon, armoured top, open flanks showing the hot barrel
hx = rnd([(-2.1, AX + 3.0), (-3.0, AX + .6), (-2.8, AX - 2.6), (-1.6, AX - 4.0), (1.6, AX - 4.0), (2.8, AX - 2.6), (3.0, AX + .6), (2.1, AX + 3.0)], .5)
hg = k.prism(hx, 13.2, 36.5, "Panel", .5, plane="xz", bevel=.10)
c = [k.lathe([(0, 2.05), (40, 2.05)], "Dark", (0, 10, AX), n=28, keep=False)] + [k.prism(rnd([(16.0 + i * 5.1, AX - .9), (17.0 + i * 5.1, AX + 1.2), (20.4 + i * 5.1, AX + 1.2), (19.4 + i * 5.1, AX - .9)], .4), -5, 5, "Dark", keep=False) for i in range(4)] \
    + [k.box((0, 16.6 + i * 2.6, AX - 4.2), (3.4, 1.0, 1.0), "Dark", keep=False) for i in range(7)]
k.cut(hg, c)
for i in range(4): k.both([(16.0 + i * 5.1, AX - 1.45), (16.0 + i * 5.1, AX - 1.25), (19.2 + i * 5.1, AX - 1.25), (19.2 + i * 5.1, AX - 1.45)], 2.86, 2.98, "Glow", bevel=0)
for y in (14.4, 35.2): k.both(rnd([(y - .7, AX - 2.2), (y - .7, AX + .2), (y + .7, AX + .2), (y + .7, AX - 2.2)], .2), 2.8, 3.1, "Dark", ch=.08); [k.bolt((s * 3.08, y, AX - 1.0), (s, 0, 0), .36) for s in (-1, 1)]
k.prism(rnd([(-1.7, AX - 3.8), (-1.9, AX - 5.0), (-1.2, AX - 5.7), (1.2, AX - 5.7), (1.9, AX - 5.0), (1.7, AX - 3.8)], .4), 14.5, 27.5, "Rubber", .4, plane="xz", bevel=.10)   # palm rest
for i in range(6): k.box((0, 16 + i * 2.0, AX - 5.6), (3.0, .6, .5), "Rubber", .1)
k.prism(rnd([(28, AX - 3.8), (29.2, AX - 7.0), (30.6, AX - 7.0), (31.4, AX - 3.8)], .5), -1.1, 1.1, "Rubber", .4, bevel=.1)                                   # hand stop
# gas tube, rail, sights
k.cyl((0, 13, AX + 3.1), (0, 44, AX + 3.1), .72, "Steel", 20); k.box((0, 43.5, AX + 1.6), (2.2, 2.6, 4.4), "Dark", .35); k.bolt((1.1, 43.5, AX + 2.8), (1, 0, 0), .34); k.bolt((-1.1, 43.5, AX + 2.8), (-1, 0, 0), .34)
rail(k, -20.5, 34.5, 8.15, 2.2); SIGHT = red_dot(k, -8.5, 9.1, .95)
k.box((0, 43.5, AX + 4.6), (.6, 1.7, 1.7), "Dark", .12); k.box((0, 43.5, AX + 5.6), (.24, 1.0, .35), "Accent", bevel=0)
# buffer tube and heavy stock
k.cyl((0, -21.5, 4.6), (0, -40, 4.6), 1.55, "Dark", 28); [k.ring((0, -24.4 - i * 1.4, 4.6), (0, 1, 0), 1.5, 1.72, .5, "Steel", 28) for i in range(3)]
st = k.slab(rnd([(-29.5, 7.4), (-46.2, 7.6), (-46.2, -6.4), (-43.4, -7.2), (-38.5, -4.4), (-31.5, 1.2), (-29.5, 1.6)], {0: 1, 1: .3, 2: .3, 3: 1.0, 4: 2.0, 5: 1.2, 6: .4}, 4), 4.0, "Panel", .4, bevel=.10)
k.cut(st, [k.slab(rnd([(-36.0, 2.0), (-43.4, 2.2), (-43.4, -4.4), (-42.4, -4.4)], .7, 4), 8, "Dark", keep=False)])
k.both(rnd([(-31.6, 3.2), (-32.6, 6.2), (-43.8, 6.4), (-43.8, 3.4)], .4), 1.95, 2.25, "Dark", ch=.12); k.slab(rnd([(-46.0, 8.0), (-48.4, 7.6), (-48.8, .6), (-48.4, -6.4), (-47.4, -7.6), (-45.8, -7.0)], .5), 4.3, "Rubber", .7, bevel=.12)
k.slab(rnd([(-31, 7.3), (-32.2, 9.0), (-42.6, 9.0), (-44, 7.3)], .5), 3.2, "Rubber", .6, bevel=.12); [k.bolt((s * 2.2, -42.6, 4.9), (s, 0, 0), .4) for s in (-1, 1)]
pistol_grip(k); trigger_guard(k, -12.6, -3.8)
body = k.done()

k = Kit("SM_Kodiak_Muzzle", MATS, .07, 4)                    # slides back 2.4 cm with the shot
k.lathe([(0, 1.7), (28, 1.7), (28.4, 1.3), (45, 1.3), (45, .72), (30, .72), (30, 0)], "Dark", (0, 12.4, AX), (0, 1, 0), 32, bevel=.05)
for i in range(9): k.ring((0, 15.6 + i * 2.2, AX), (0, 1, 0), 1.65, 1.95, .7, "Steel", 32, bevel=.03)
mb = k.prism(rnd([(-2.3, AX + 1.0), (-1.6, AX + 1.9), (1.6, AX + 1.9), (2.3, AX + 1.0), (2.3, AX - 1.0), (1.6, AX - 1.9), (-1.6, AX - 1.9), (-2.3, AX - 1.0)], .3), 47.6, 56.4, "Steel", .3, plane="xz", bevel=.07)
k.cut(mb, [k.lathe([(0, .95), (12, .95)], "Dark", (0, 46, AX), n=24, keep=False)] + [k.prism(rnd([(48.9 + i * 2.5, AX - 1.2), (49.6 + i * 2.5, AX + 1.2), (50.8 + i * 2.5, AX + 1.2), (50.1 + i * 2.5, AX - 1.2)], .2), -4, 4, "Dark", keep=False) for i in range(3)])
muz = k.done()

k = Kit("SM_Kodiak_Bolt", MATS, .05, 5, flipx=True)
k.lathe([(0, 1.0), (8.0, 1.0), (8.3, .8)], "Steel", (1.2, -7.2, 5.3), (0, 1, 0), 24); k.box((2.1, -5.2, 5.7), (1.0, 3.4, .9), "Steel", .15); k.cyl((2.2, -6.2, 5.7), (4.6, -6.2, 5.9), .42, "Dark", 14); k.lathe([(0, .62), (1.4, .75), (1.7, .55), (1.7, 0)], "Dark", (4.3, -6.2, 5.9), (1, 0, .08), 18)
bolt = k.done(ao=1)

k = Kit("SM_Kodiak_Mag", MATS, .08, 6)
def ml(z): return -.9 + (z / 16.0) ** 2 * 3.0
for a, b, mt, w in ((.4, -14.4, "Dark", 2.7),):
    R = []
    for i in range(9):
        z = a + (b - a) * i / 8; y = ml(z)
        R.append([(-w / 2 + .35, y - .0, z), (-w / 2, y + .5, z), (-w / 2, y + 7.2, z), (-w / 2 + .35, y + 7.7, z), (w / 2 - .35, y + 7.7, z), (w / 2, y + 7.2, z), (w / 2, y + .5, z), (w / 2 - .35, y, z)])
    k.rings(R, mt)
for i in range(4):
    z = -4.2 - i * 2.5; y = ml(z); k.both(rnd([(y + 1.0, z), (y + 1.1, z + 1.3), (y + 6.6, z + 1.3), (y + 6.5, z)], .3), 1.2, 1.5, "Panel", ch=.1, bevel=.03)
z = -14.2; y = ml(z); k.slab(rnd([(y - .5, z + .4), (y - .2, z - 1.4), (y + 8.4, z - 1.4), (y + 8.2, z + .4)], .4), 3.3, "Rubber", .4); k.box((0, y + 4, z - 1.4), (1.4, 5, .3), "Accent", .08); k.lathe([(0, .62), (4.6, .62), (6.4, .3)], "Brass", (0, .2, .9), (0, 1, 0), 16)
mag = k.done(ao=1.5)
trig = trigger("SM_Kodiak_Trigger"); trig["at"] = (0, -8.8, -.7)
print("SIGHT", SIGHT, "MUZZLE y 56.4 z", AX)
finish([body, muz, bolt, mag, trig], [((104, 2, 28), (0, 2, 0), 30), ((-98, 18, 26), (0, 3, 0), 30), ((-16, -66, 21), (-1, 22, 1), 30), ((48, -30, 20), (0, 0, 2), 34)])
