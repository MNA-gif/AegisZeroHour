# GDD §21.7 · Emre's EMP charge: a hand-sized puck with a coil, three pairs of capacitors, a grab handle and four floor claws (own model).
# blender -b --factory-startup --python build_emp.py -- <out folder or -> <png>
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from hs_lib import *
ARGS = sys.argv[sys.argv.index("--") + 1:]; reset()
k = Kit("SM_Emre_Emp", ["Shell", "Panel", "Steel", "Dark", "Rubber", "Accent", "Glow", "Brass"], .06, 3); Z = (0, 0, 1)
k.lathe([(0, 9.6), (.8, 10.4), (2.6, 10.4), (3.4, 9.8)], "Dark", (0, 0, 0), Z, 12); k.lathe([(3.4, 8.0), (3.7, 8.6), (5.2, 8.6), (5.6, 8.1)], "Shell", (0, 0, 0), Z, 12)
k.ring((0, 0, 3.55), Z, 8.7, 9.5, .5, "Glow", 36, bevel=0)
for i in range(12):
    a = TAU * i / 12; c, s = math.cos(a), math.sin(a)
    k.box((c * 9.15, s * 9.15, 3.55), (.7, .7, .9), "Steel", .1)
for i in range(3):
    for d in (-.23, .23):
        a = TAU * i / 3 + d + .52; c, s = math.cos(a), math.sin(a); k.lathe([(0, 1.35), (.3, 1.5), (3.0, 1.5), (3.3, 1.2)], "Brass", (c * 5.7, s * 5.7, 5.4), Z, 18); k.lathe([(3.2, .8), (3.6, .6)], "Glow", (c * 5.7, s * 5.7, 5.4), Z, 14, bevel=0)
k.lathe([(5.4, 3.0), (6.0, 3.3), (7.6, 3.3), (8.0, 2.8)], "Panel", (0, 0, 0), Z, 6); k.lathe([(7.9, 2.2), (8.3, 1.9)], "Glow", (0, 0, 0), Z, 24, bevel=0)
for i in range(9): k.ring((0, 0, 5.75 + i * .01), Z, 3.6 + i * .001, 3.95, .3, "Steel", 24, bevel=0) if i == 0 else None
for i in range(4):
    a = TAU * i / 4 + .785; c, s = math.cos(a), math.sin(a)
    with k.at((c * 10.2, s * 10.2, 1.6), (0, 0, math.degrees(a))): k.box((.9, 0, .3), (2.6, 2.6, 1.8), "Steel", .4); k.box((1.6, 0, -1.4), (.7, 1.5, 2.2), "Dark", .2); k.bolt((1.0, 0, 1.2), Z, .4)
k.sweep([(-7.2, 0, 5.2), (-7.4, 0, 9.0), (-5.6, 0, 11.0), (0, 0, 11.4), (5.6, 0, 11.0), (7.4, 0, 9.0), (7.2, 0, 5.2)], .62, "Steel", 12); k.cyl((-4.2, 0, 11.35), (4.2, 0, 11.35), 1.1, "Rubber", 14)
k.box((0, -8.8, 4.4), (4.2, .5, .7), "Accent", .1)
o = k.done(ao=1.5)
if ARGS[0] != "-": export(o, ARGS[0])
if len(ARGS) > 1: shoot(ARGS[1], [((34, -30, 26), (0, 0, 4), 45)], (900, 600))
