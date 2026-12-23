# GDD §21.4 · "Breacher" pump shotgun (own model): twin rail, accelerator coils on the barrel, side saddle, stock. Parts: pump, bolt, two vent
# flaps, coil rotor, shell. Unreal cm: +y barrel, +z up, palm at (0, -15, -7). See wpn_common.py for the command line.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("Breacher")
k = Kit("SM_Breacher_Body", MATS, 0.07, 3, flipx=True)
AX, TU = 5.0, 1.5                                                                        # barrel axis, magazine tube axis (z)
# receiver
rec = k.slab(rnd([(-20.5, 0.2), (-21.5, 2.0), (-21.5, 6.2), (-19.4, 7.9), (7.2, 7.9), (9.4, 6.9), (9.4, -0.6), (-3.2, -0.6), (-19.2, -0.6)], .35), 4.7, "Shell", 0.55, bevel=0.10)
k.cut(rec, [k.box((3.0, -2.2, 4.9), (3.2, 8.4, 2.5), "Dark", keep=False),                 # ejection port (drawn on +x, flipx puts it on the right side of the weapon, -x)
            k.prism(rnd([(-15.5, 1.0), (-15.5, 2.3), (-8.5, 2.3), (-7.4, 1.0)], .3), 2.15, 3.2, "Dark", keep=False), k.prism(rnd([(-15.5, 1.0), (-15.5, 2.3), (-8.5, 2.3), (-7.4, 1.0)], .3), -3.2, -2.15, "Dark", keep=False)])
k.cut(rec, k.box((0, 3.4, -.4), (2.3, 6.4, 2.6), "Dark", keep=False)); k.box((0, 3.4, .75), (2.2, 6.2, .3), "Dark", .08, bevel=.02); k.box((0, 6.3, -.45), (2.6, .5, .5), "Accent", .1, bevel=.03)   # loading port in the belly
k.box((0.9, -2.2, 4.9), (1.6, 8.2, 2.3), "Dark", bevel=0.03)
k.cut(k.prism(rnd([(-18.6, 3.5), (-17.4, 7.0), (6.6, 7.0), (8.0, 5.6), (8.0, 3.2), (5.6, 2.2), (-6.0, 2.2), (-7.4, 3.1), (-17.4, 3.1)], .3), -2.25, -2.75, "Panel", 0.12, bevel=0.05), k.box((-2.8, -2.2, 4.9), (1, 7.2, 1.9), "Dark", keep=False))
k.prism(rnd([(-18.6, 3.5), (-17.4, 7.0), (-7.4, 7.0), (-6.6, 6.2), (-6.6, 3.1), (-17.4, 3.1)], .3), 2.25, 2.75, "Panel", 0.12, bevel=0.05)
k.prism(rnd([(2.4, 7.0), (6.6, 7.0), (8.0, 5.6), (8.0, 3.2), (6.6, 2.2), (2.4, 2.2)], .3), 2.25, 2.75, "Panel", 0.12, bevel=0.05)
for y, z in ((-16.6, 5.2), (-8.4, 6.2), (3.4, 6.2), (3.4, 3.0), (7.0, 3.6)): k.bolt((2.72, y, z), (1, 0, 0), .33); 
for y, z in ((-16.6, 5.2), (7.0, 3.6)): k.bolt((-2.72, y, z), (-1, 0, 0), .33)
k.text("BREACHER", (2.77, -8.0, 5.3), (0, -1, 0), (0, 0, 1), 1.0, "Mark", .02); k.text("HL-12  COIL ASSIST", (2.77, -8.0, 4.55), (0, -1, 0), (0, 0, 1), .42, "Mark", .02)
k.both(rnd([(-14.8, 1.35), (-14.8, 1.95), (-9.0, 1.95), (-8.5, 1.35)], .1), 2.1, 2.28, "Glow", bevel=0)
for y in (-19.4, 8.6): k.both([(y, .4), (y, 6.4), (y + .16, 6.4), (y + .16, .4)], 2.3, 2.42, "Dark", bevel=0)
for i in range(4): k.prism(rnd([(-17.0 + i * 1.5, 3.7), (-16.2 + i * 1.5, 3.7), (-15.0 + i * 1.5, 6.3), (-15.8 + i * 1.5, 6.3)], .2), 2.7, 2.83, "Dark", bevel=0)     # grille on the right plate
k.prism(rnd([(3.4, 3.4), (3.4, 5.8), (6.8, 5.6), (7.2, 3.4)], .3), 2.72, 2.95, "Shell", .08); k.prism([(4.0, 4.1), (4.0, 4.35), (6.4, 4.35), (6.4, 4.1)], 2.93, 3.0, "Accent", bevel=0)
k.lathe([(0, 1.05), (.35, 1.05), (.5, .85), (.5, .6), (.2, .55), (.2, 0)], "Steel", (2.3, -4.6, .75), (1, 0, 0), 24); k.cyl((2.3, -4.6, .75), (2.75, -4.6, .75), .3, "Accent", 12)      # safety
# side saddle (left): five shells in a tray
tray = k.prism(rnd([(-7.4, 2.2), (-7.4, 4.0), (1.6, 4.0), (1.6, 2.2)], .3), -2.6, -3.3, "Rubber", .12)
for i in range(5):
    y = -6.4 + i * 1.82; k.cyl((-3.75, y, 1.5), (-3.75, y, 5.6), .78, "Accent", 18, bevel=.05); k.lathe([(0, .80), (.1, .9), (.25, .9), (.3, .8), (1.25, .8), (1.3, .76)], "Brass", (-3.75, y, .55), (0, 0, 1), 18, bevel=.02)
    k.ring((-3.75, y, 3.2), (0, 0, 1), .76, 1.02, 1.5, "Rubber", 18, bevel=.05)
# barrel, magazine tube, clamp, muzzle
k.lathe([(0, 1.75), (3, 1.75), (3.4, 1.42), (35.0, 1.42), (35.0, 1.02), (20, 1.02), (20, 0)], "Dark", (0, 9, AX), (0, 1, 0), 36, bevel=.05)
k.lathe([(0, 1.35), (31.5, 1.35), (31.7, 1.55), (33.2, 1.55), (33.6, 1.2), (34.2, .9)], "Steel", (0, 8.6, TU), (0, 1, 0), 30, bevel=.05)
for i in range(6): k.ring((0, 40.4 + i * .28, TU), (0, 1, 0), 1.3, 1.62, .12, "Dark", 30, bevel=0)
cl = k.prism(rnd([(-1.9, TU - 1.6), (-2.05, AX + .4), (-1.3, AX + 2.0), (1.3, AX + 2.0), (2.05, AX + .4), (1.9, TU - 1.6), (1.1, TU - 2.2), (-1.1, TU - 2.2)], .5), 35.4, 38.2, "Shell", .25, plane="xz"); 
k.bolt((2.0, 36.8, 3.2), (1, 0, 0), .4); k.bolt((-2.0, 36.8, 3.2), (-1, 0, 0), .4)
# muzzle brake: slotted, with standoff teeth
br = k.lathe([(0, 1.5), (0.4, 2.05), (6.4, 2.05), (7.0, 1.85), (7.0, 1.12), (0, 1.12), (0, 1.5)], "Steel", (0, 43.2, AX), (0, 1, 0), 40, bevel=.05)
cuts = []
for a in range(4):
    with k.at((0, 0, AX), (0, 45 + a * 90, 0)): cuts += [k.box((2.0, 45.4 + j * 1.5, 0), (2.0, .72, 1.5), "Dark", keep=False) for j in range(2)]
for a in range(8):
    with k.at((0, 0, AX), (0, a * 45, 0)): cuts.append(k.box((1.7, 50.0, 0), (1.6, 1.1, .55), "Dark", keep=False))
k.cut(br, cuts)
# twin accelerator rails over and beside the barrel, holding the coils
for s in (-1, 1):
    r = k.prism(rnd([(9.0, AX - .9), (9.0, AX + 1.9), (11.0, AX + 2.5), (33.4, AX + 2.5), (35.8, AX + 1.5), (35.8, AX - .2), (33.8, AX - .9)], .35), s * 1.95, s * 2.75, "Shell", .2, bevel=.07)
    k.cut(r, [k.prism(rnd([(y0, AX + .1), (y0 + .8, AX + 1.6), (y0 + 5.2, AX + 1.6), (y0 + 4.4, AX + .1)], .25), s * 1.5, s * 3.2, "Dark", keep=False) for y0 in (13.2, 20.0, 26.8)])
    k.prism([(10.2, AX + 1.95), (10.2, AX + 2.15), (33.0, AX + 2.15), (33.6, AX + 1.95)], s * 2.7, s * 2.82, "Glow", bevel=0)
    for y in (11.6, 34.0): k.bolt((s * 2.72, y, AX + .6), (s, 0, 0), .32)
for y0 in (13.2, 20.0, 26.8):
    for j in range(5): k.ring((0, y0 + .8 + j * .9, AX), (0, 1, 0), 1.40, 1.86, .52, "Brass", 32, bevel=.03)
k.slab(rnd([(9.2, AX + 2.3), (9.2, AX + 3.0), (34.2, AX + 3.0), (35.6, AX + 2.3)], .2), 2.6, "Dark", .2)
rail(k, -18.5, 22.0, AX + 2.9)
k.box((0, 33.2, AX + 3.6), (.5, 1.7, 1.2), "Dark", .1); k.box((0, 33.2, AX + 4.3), (.22, .9, .3), "Accent", bevel=0)     # fibre front post
SIGHT = red_dot(k, -8.0, AX + 3.95, .92)
# capacitor on the front of the receiver, cables to the coils
k.box((0, 10.6, AX - 2.3), (3.6, 2.6, 2.6), "Dark", .3)
for s in (-1, 1): k.sweep([(s * 1.9, 8.8, AX - 1.4), (s * 2.5, 11.0, AX - 1.9), (s * 2.35, 14.0, AX - 1.4), (s * 2.0, 16.5, AX - .7)], .24, "Rubber")
# grip, guard, stock
pistol_grip(k); trigger_guard(k)
st = k.slab(rnd([(-20.6, 7.2), (-26.5, 6.9), (-31, 7.4), (-45.2, 7.2), (-45.2, -5.6), (-42.4, -6.4), (-36.5, -3.6), (-28.0, 0.2), (-23.5, 0.6), (-20.6, 0.9)], {0: .3, 1: 1.5, 2: 1, 3: .3, 4: .3, 5: .8, 6: 2.0, 7: 2.0, 8: 1, 9: .3}, 4), 3.5, "Shell", .3, bevel=.09)
k.cut(st, [k.slab(rnd([(-25.8, 2.4), (-26.4, 4.6), (-33.4, 4.8), (-33.4, .4)], .7, 4), 6, "Dark", keep=False), k.slab(rnd([(-35.4, 4.8), (-42.6, 4.7), (-42.6, -3.6), (-41.4, -3.6), (-35.4, -.7)], .7, 4), 6, "Dark", keep=False)])
k.slab(rnd([(-45.2, 7.6), (-47.4, 7.2), (-47.8, 0.8), (-47.4, -5.4), (-46.6, -6.6), (-45.0, -6.2)], .5), 3.9, "Rubber", .6, bevel=.12)
for i in range(6): k.slab([(-47.95, 5.6 - i * 2), (-47.95, 5.0 - i * 2), (-46.8, 5.0 - i * 2), (-46.8, 5.6 - i * 2)], 3.2, "Rubber", .1)
k.slab(rnd([(-28, 7.0), (-29.2, 8.7), (-41.2, 8.7), (-42.6, 7.0)], .5), 2.9, "Rubber", .55, bevel=.12)
k.both(rnd([(-37.0, 4.6), (-41.4, 4.5), (-41.4, 5.8), (-36.0, 5.9)], .2), 1.6, 1.86, "Panel", ch=.1); k.cyl((0, -34.4, 6.8), (0, -34.4, -2.0), .55, "Steel", 16)
k.cyl((-2.3, -23.2, 4.4), (2.3, -23.2, 4.4), 1.5, "Steel", 28, bevel=.1); k.bolt((2.3, -23.2, 4.4), (1, 0, 0), .8, .2); k.bolt((-2.3, -23.2, 4.4), (-1, 0, 0), .8, .2)
k.ring((2.6, -43.6, -4.2), (1, 0, 0), .55, .95, .4, "Steel", 18)
body = k.done()

# pump (slides back along the tube)
k = Kit("SM_Breacher_Pump", MATS, 0.07, 5, flipx=True)
pr = rnd([(-2.25, TU + 1.3), (-2.55, TU - .2), (-2.2, TU - 1.9), (-1.2, TU - 2.5), (1.2, TU - 2.5), (2.2, TU - 1.9), (2.55, TU - .2), (2.25, TU + 1.3)], .5, 3)
b = k.prism(pr, 13.5, 28.0, "Dark", .45, plane="xz", bevel=.1); k.cut(b, [k.lathe([(0, 1.42), (18, 1.42)], "Dark", (0, 12, TU), keep=False)] + [k.box((0, 15.6 + i * 1.72, TU - 2.6), (7, .62, 1.0), "Dark", keep=False) for i in range(7)]
      + [k.box((s * 2.75, 15.6 + i * 1.72, TU - 1.0), (.7, .62, 2.2), "Dark", keep=False) for i in range(7) for s in (-1, 1)])
k.prism(inset(pr, -.12), 27.4, 29.2, "Rubber", .3, plane="xz", bevel=.08); k.prism(inset(pr, -.12), 12.4, 14.0, "Rubber", .3, plane="xz", bevel=.08)
k.cut(k.solids[-1], k.lathe([(0, 1.42), (18, 1.42)], "Dark", (0, 8, TU), keep=False)); k.cut(k.solids[-2], k.lathe([(0, 1.42), (18, 1.42)], "Dark", (0, 20, TU), keep=False))
for s in (-1, 1): k.box((s * 2.05, 8.8, TU + .55), (.34, 9.0, .8), "Steel", .08); k.prism([(16, TU + .75), (16, TU + 1.0), (26, TU + 1.0), (26, TU + .75)], s * 2.45, s * 2.58, "Glow", bevel=0)
pump = k.done()

# bolt in the ejection port
k = Kit("SM_Breacher_Bolt", MATS, 0.05, 7, flipx=True)
k.lathe([(0, 1.05), (7.6, 1.05), (7.9, .85)], "Steel", (1.15, -6.0, 4.9), (0, 1, 0), 24); k.box((2.0, -4.6, 5.2), (.9, 3.0, .9), "Steel", .15); k.cyl((2.0, -5.4, 5.2), (4.3, -5.4, 5.2), .38, "Dark", 14); k.ball((4.4, -5.4, 5.2), .56, "Dark")
bolt = k.done(ao=1)

# vent flap: hinge at the origin, opens round y (one mesh, the left one is turned 180 degrees)
k = Kit("SM_Breacher_Flap", MATS, 0.04, 9)
f = k.prism(rnd([(-3.6, 0), (3.6, 0), (3.0, -1.9), (-3.0, -1.9)], .25), 0, .34, "Accent", .08); k.cut(f, [k.box((.17, -1.9 + i * 1.27, -1.0), (1, .5, 1.0), "Dark", keep=False) for i in range(4)]); k.cyl((.1, -3.5, 0), (.1, 3.5, 0), .2, "Steel", 12)
flap = k.done(ao=1); flap["at"] = (2.3, -12.0, 2.45)
trig = trigger(); trig["at"] = (0, -8.8, -.7)

# shell that flies out (pivot = centre)
k = Kit("SM_Breacher_Shell", MATS, 0.03, 2)
k.lathe([(0, .0), (.0, .86), (.25, .86), (.3, .78), (1.4, .78), (1.45, .74)], "Brass", (0, -2.6, 0), (0, 1, 0), 20); k.lathe([(0, .74), (4.2, .74), (4.5, .6), (4.5, 0)], "Accent", (0, -1.2, 0), (0, 1, 0), 20)
shell = k.done(ao=0); shell["at"] = (200, 0, 0)
print("SIGHT", SIGHT, "MUZZLE y 50.4 z", AX)
finish([body, pump, bolt, flap, trig, shell], [((96, 2, 26), (0, 0, 0), 30), ((-88, 16, 24), (0, 0, 0), 28), ((-16, -62, 20), (-1, 20, 1), 30), ((44, -34, 18), (0, -8, 3), 34)], more=[(flap, (-2.3, -12.0, 2.45), 0, True)])
