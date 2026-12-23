# GDD §6.2 / §21.12 · Kodiak's shock grenade: steel nose, four coil windows, fins at the tail. Unreal cm, 17 cm long, along +y, pivot in the middle.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wpn_common import *
reset(); palette("Kodiak")
k = Kit("SM_ShockGrenade", MATS, 0.08, 3)
C = (0, 0, 0)
k.lathe([(-8.2, 1.5), (-7.6, 2.0), (-5.2, 2.0), (-4.9, 2.5), (-4.0, 2.7), (-3.6, 2.2)], "Dark", C)
k.lathe([(-3.7, 1.75), (3.7, 1.75)], "Glow", C)                                     # the charged coil
k.lathe([(3.6, 2.2), (4.0, 2.7), (5.0, 2.7), (5.3, 2.35), (6.9, 1.9), (8.1, 1.1), (8.6, .3)], "Panel", C)
k.lathe([(5.05, 2.75), (5.25, 2.75)], "Accent", C)
import math
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2; x, z = math.cos(a), math.sin(a)
    k.cyl((x * 2.25, -4.2, z * 2.25), (x * 2.25, 4.2, z * 2.25), .42, "Steel", 14)
    k.bolt((x * 2.72, 4.5, z * 2.72), (x, 0, z), .3, .14)
    b = i * math.pi / 2; x, z = math.cos(b), math.sin(b)
    k.cyl((x * 1.5, -6.8, z * 1.5), (x * 2.9, -7.9, z * 2.9), .3, "Shell", 10)
for y in (-2.2, 0, 2.2): k.lathe([(y - .28, 2.02), (y + .28, 2.02)], "Steel", C)
finish([k.done(ao=1.0)], [((16, 10, 9), (0, 0, 0), 34), ((-14, -14, 6), (0, 0, 0), 34)])
