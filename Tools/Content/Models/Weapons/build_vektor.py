# GDD §21.4 · "Vektor" energy carbine (own model): white ceramic shells round a violet core, a turning coil ring before the hand and two jaws at the
# muzzle that open while it fires. Parts: ring, upper jaw (the lower one is the same mesh turned), cell, trigger. Unreal cm: +y barrel, +z up, palm (0, -15, -7).
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("Vektor")
k = Kit("SM_Vektor_Body", MATS, 0.08, 3, flipx=True); AX = 4.4
# dark inner frame
k.slab(rnd([(-24, 1.0), (-25, 4.0), (-24, 7.0), (-20, 7.9), (11.0, 7.9), (13.0, 6.6), (13.0, 0.4), (8.0, -.9), (-19.4, -.9)], .5), 3.5, "Dark", .4, bevel=.09)
# ceramic shells with a long diagonal opening that shows the core
for s in (-1, 1):
    p1 = k.prism(rnd([(-24.6, 3.4), (-23.4, 7.2), (-19.6, 8.3), (4.6, 8.3), (-1.6, 4.6), (-13.0, 4.2), (-16.0, 2.6), (-23.8, 1.6)], .7, 4), s * 1.6, s * 2.65, "Panel", .3, bevel=.09)
    p2 = k.prism(rnd([(-17.6, 1.8), (-14.6, 3.2), (-3.0, 3.4), (7.0, 8.2), (12.4, 7.0), (12.6, 1.2), (7.8, -1.0), (-16.4, -1.0)], .7, 4), s * 1.6, s * 2.65, "Panel", .3, bevel=.09)
    k.cut(p2, [k.prism(rnd([(6.0 + i * 1.7, 1.2), (6.9 + i * 1.7, 1.2), (8.0 + i * 1.7, 4.4), (7.1 + i * 1.7, 4.4)], .25), s * 1.4, s * 3.2, "Dark", keep=False) for i in range(3)])
    k.prism(rnd([(-15.4, 3.1), (-13.0, 3.9), (-2.2, 4.1), (4.4, 7.6), (5.2, 7.6), (-2.6, 3.5), (-14.6, 3.2)], .1), s * 1.7, s * 2.02, "Glow", bevel=0)
    k.prism(rnd([(-22.6, 4.4), (-21.8, 6.2), (-15.6, 6.4), (-16.6, 4.4)], .3), s * 2.6, s * 2.86, "Shell", .1); k.prism([(-21.4, 5.2), (-21.3, 5.5), (-17.0, 5.6), (-17.1, 5.3)], s * 2.84, s * 2.93, "Accent", bevel=0)
    for y, z in ((-23.0, 3.0), (-12.6, 1.0), (4.2, .4), (11.4, 6.0)): k.lathe([(0, .42), (.10, .42), (.16, .32), (.16, 0)], "Accent", (s * 2.62, y, z), (s, 0, 0), 18, bevel=0)
k.text("VEKTOR", (2.68, -5.6, .15), (0, -1, 0), (0, 0, 1), 1.0, "Dark", .02); k.text("E-45  PHASE", (2.68, -5.6, -.45), (0, -1, 0), (0, 0, 1), .4, "Dark", .02)
# core tube, hand guard under it, fork that carries the ring
k.lathe([(0, 1.55), (6, 1.55), (6.3, 1.15), (33.5, 1.15), (33.5, .5), (25, .5), (25, 0)], "Steel", (0, 11.5, AX), (0, 1, 0), 32, bevel=.05)
for i in range(5): k.ring((0, 19.2 + i * .62, AX), (0, 1, 0), 1.1, 1.5, .34, "Accent", 32, bevel=.03)
k.lathe([(0, 1.3), (3.6, 1.3)], "Glow", (0, 28.2, AX), (0, 1, 0), 28, bevel=0); [k.ring((0, 28.6 + i * .9, AX), (0, 1, 0), 1.25, 1.62, .42, "Dark", 28, bevel=.03) for i in range(4)]
hg = k.slab(rnd([(12.6, 1.6), (12.6, -.8), (15.0, -2.4), (28.6, -2.4), (31.6, -.6), (32.4, 1.6), (30.6, 2.4), (14.0, 2.4)], .9, 4), 4.1, "Panel", .7, bevel=.10); k.cut(hg, [k.box((s * 2.3, 21.6, -.5), (.9, 11.5, 1.5), "Dark", keep=False) for s in (-1, 1)])
k.both(rnd([(16.2, -1.1), (16.2, .1), (27.0, .1), (27.0, -1.1)], .3), 1.6, 2.02, "Rubber", ch=.08); [k.both([(17.0 + i * 1.6, -1.1), (17.6 + i * 1.6, -1.1), (17.9 + i * 1.6, .1), (17.3 + i * 1.6, .1)], 1.98, 2.12, "Dark", bevel=0) for i in range(6)]
for s in (-1, 1): k.prism(rnd([(12.0, 7.4), (12.0, 5.6), (17.5, 6.6), (30.2, 6.6), (35.6, 5.4), (36.6, 6.0), (31.0, 8.1), (16.0, 8.1)], .5), s * 1.5, s * 2.25, "Panel", .2, bevel=.07); k.prism([(18.0, 7.2), (18.0, 7.42), (30.0, 7.42), (30.0, 7.2)], s * 2.22, s * 2.31, "Glow", bevel=0)
k.slab(rnd([(12.0, 6.9), (12.0, 7.9), (31.0, 7.9), (35.0, 6.2), (35.0, 5.6)], .3), 3.1, "Dark", .2); k.box((0, 33.6, AX), (4.4, 2.2, 3.6), "Shell", .5)
for s in (-1, 1): k.lathe([(0, .8), (.5, .8), (.7, .6), (.7, 0)], "Accent", (0, 35.6, AX + s * 1.75), (1, 0, 0), 20); k.lathe([(0, .8), (.5, .8), (.7, .6), (.7, 0)], "Accent", (0, 35.6, AX + s * 1.75), (-1, 0, 0), 20)
# holo frame sight: thin double frame
rail(k, -14.0, 1.0, 7.9, 1.9); z = 8.85; y0 = -6.5
k.slab(rnd([(y0 - 2.4, z), (y0 - 2.2, z + .9), (y0 + 2.6, z + .9), (y0 + 3.0, z)], .25), 2.8, "Shell", .25)
o = rnd([(-2.3, z + .5), (-2.75, z + 2.6), (-2.0, z + 4.9), (2.0, z + 4.9), (2.75, z + 2.6), (2.3, z + .5)], .5, 4); i = inset(o, .34)
k.cut(k.prism(o, y0 + .2, y0 + 1.0, "Shell", .1, plane="xz", bevel=.04), k.prism(i, y0 - 1, y0 + 2, "Shell", plane="xz", keep=False)); k.prism(inset(o, .30), y0 + .56, y0 + .62, "Lens", plane="xz", bevel=0)
g = k.prism(inset(o, .28), y0 + .16, y0 + .22, "Glow", plane="xz", bevel=0); k.cut(g, k.prism(inset(o, .36), y0 - 1, y0 + 2, "Glow", plane="xz", keep=False)); SIGHT = z + 2.9
# skeleton stock in one flowing piece
st = k.slab(rnd([(-23.6, 7.4), (-30, 7.6), (-41.6, 7.4), (-43.0, 6.4), (-43.8, -4.6), (-42.6, -6.0), (-40.2, -5.4), (-32.0, .2), (-23.8, 1.0)], {0: .4, 1: 2, 2: 1, 3: 1, 4: .8, 5: .8, 6: 1.5, 7: 2.5, 8: .4}, 4), 3.1, "Panel", .5, bevel=.09)
k.cut(st, k.slab(rnd([(-28.4, 2.6), (-29.4, 5.2), (-40.2, 5.0), (-41.0, -2.6), (-40.0, -2.8), (-32.6, 2.1)], .9, 4), 7, "Dark", keep=False)); k.slab(rnd([(-43.0, 7.2), (-44.8, 6.6), (-45.6, -4.6), (-44.4, -6.4), (-43.0, -6.0)], .5), 3.5, "Rubber", .6, bevel=.11)
k.both(rnd([(-31.0, 6.0), (-31.2, 6.4), (-40.0, 6.3), (-40.0, 5.9)], .1), 1.5, 1.64, "Accent", bevel=0)
pistol_grip(k, .1); trigger_guard(k, -12.6, -4.0, -.7, 4.2)
body = k.done()

# coil ring: turns about the barrel (pivot = its centre)
k = Kit("SM_Vektor_Ring", MATS, .06, 4)
r = k.lathe([(-1.1, 2.55), (-1.1, 3.35), (-.7, 3.75), (.7, 3.75), (1.1, 3.35), (1.1, 2.55), (-1.1, 2.55)], "Shell", (0, 0, 0), (0, 1, 0), 48, bevel=.05)
c = []
for a in range(6):
    with k.at((0, 0, 0), (0, a * 60, 0)): c.append(k.box((3.7, 0, 0), (1.0, 1.1, 1.8), "Dark", keep=False))
k.cut(r, c)
for a in range(6):
    with k.at((0, 0, 0), (0, a * 60, 0)): k.box((3.45, 0, 0), (.42, .9, 1.5), "Glow", bevel=0)
    with k.at((0, 0, 0), (0, a * 60 + 30, 0)): k.box((3.72, 0, 0), (.5, 2.5, 1.2), "Panel", .12); k.box((2.3, 0, 0), (1.3, .5, .36), "Accent", .05); k.bolt((3.96, 0, 0), (1, 0, 0), .26)
ring = k.done(ao=1.2); ring["at"] = (0, 25.0, AX)

# jaw: hinge at the origin, opens round x
k = Kit("SM_Vektor_Jaw", MATS, .07, 5)
k.slab(rnd([(-.9, -.6), (-.9, .8), (1.0, 1.9), (9.0, 1.9), (13.4, .2), (13.8, -.7), (12.6, -.9), (8.0, .1), (2.0, .1), (.9, -.7)], .35), 3.3, "Panel", .35, bevel=.08)
k.slab(rnd([(1.6, .15), (1.6, -.35), (7.8, -.35), (12.4, -1.2), (12.8, -.8), (8.0, .2)], .1), 1.9, "Accent", .1); k.slab([(2.4, -.33), (2.4, -.45), (7.6, -.45), (7.6, -.33)], 1.2, "Glow", bevel=0)
k.both(rnd([(1.8, .6), (2.4, 1.4), (8.6, 1.4), (10.8, .7), (8.6, .6)], .15), 1.6, 1.78, "Shell", ch=.06); k.cyl((-1.9, 0, 0), (1.9, 0, 0), .55, "Steel", 18)
jaw = k.done(ao=1.2); jaw["at"] = (0, 35.6, AX + 1.75)

# energy cell in front of the trigger
k = Kit("SM_Vektor_Mag", MATS, .07, 6)
m = k.slab(rnd([(-2.6, .4), (3.6, .4), (4.8, -11.6), (3.8, -13.0), (-1.0, -12.6), (-1.8, -11.4)], .6, 4), 2.7, "Shell", .5, bevel=.08); k.cut(m, k.slab(rnd([(-.8, -2.6), (2.2, -2.6), (2.9, -9.8), (-.1, -9.8)], .5), 5, "Dark", keep=False))
k.slab(rnd([(-.9, -2.5), (2.3, -2.5), (3.0, -9.9), (-.2, -9.9)], .3), 1.5, "Glow", .2, bevel=0); [k.slab([(-.8 + i * .13, -3.6 - i * 1.4), (2.6 + i * .13, -3.6 - i * 1.4), (2.6 + i * .13, -4.0 - i * 1.4), (-.8 + i * .13, -4.0 - i * 1.4)], 2.1, "Accent", .05, bevel=0) for i in range(5)]
k.slab(rnd([(-2.2, -11.6), (-1.6, -13.8), (4.4, -14.2), (5.3, -12.2), (5.1, -11.6)], .5), 3.1, "Panel", .4, bevel=.08)
mag = k.done(ao=1.4); mag["at"] = (0, 1.0, 0)
trig = trigger("SM_Vektor_Trigger"); trig["at"] = (0, -8.8, -1.0)
print("SIGHT", SIGHT, "MUZZLE y 48.5 z", AX)
finish([body, ring, jaw, mag, trig], [((94, 4, 26), (0, 0, 0), 30), ((-88, 18, 24), (0, 1, 0), 30), ((-16, -60, 20), (-1, 20, 1), 30), ((44, 6, 20), (0, 20, 3), 34)], more=[(jaw, (0, 35.6, AX - 1.75), 180, False)])
