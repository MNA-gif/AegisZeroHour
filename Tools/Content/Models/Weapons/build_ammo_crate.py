# Not in GDD (Emrecan 22.12.2026) · the open ammunition crate of the supply spots (own model). Unreal space in cm, stands on z 0, opens to +x.
# Slots: Shell, Panel, Steel, Rubber, Brass, Glow.   blender -b --factory-startup --python build_ammo_crate.py -- <out folder> [preview.png]
import bpy, sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit_lib import *

args = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
p = Part("SM_AmmoCrate", ["Shell", "Panel", "Steel", "Rubber", "Brass", "Glow"])


def box(x0, x1, y0, y1, z0, z1, mat, rot=None):
    P = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    p.hull([rot(*q) for q in P] if rot else P, mat)


W, D, H, T = 46.0, 25.0, 32.0, 2.4                                              # half width (y), half depth (x), height, wall
box(-D, D, -W, W, 3, 3 + T, "Shell")
for s in (-1, 1):
    box(s * D, s * (D - T), -W, W, 3, H, "Shell"); box(-D, D, s * W, s * (W - T), 3, H, "Shell")
    box(s * (D + 0.9), s * (D - T - 0.5), -W - 0.9, W + 0.9, H - 2.6, H, "Steel"); box(-D - 0.9, D + 0.9, s * (W + 0.9), s * (W - T - 0.5), H - 2.6, H, "Steel")
    box(-D + 3, D - 3, s * (W - 14), s * (W - 7), 0, 3, "Rubber")
    for t in (-1, 1):                                                           # corner guards
        box(s * (D + 1.3), s * (D - 5), t * (W + 1.3), t * (W - 5), 2.4, 9, "Steel"); box(s * (D + 1.1), s * (D - 4), t * (W + 1.1), t * (W - 4), H - 8, H + 0.3, "Steel")
    # handles
    p.path([(-7, s * (W + 1), 21), (-7, s * (W + 4.6), 20), (7, s * (W + 4.6), 20), (7, s * (W + 1), 21)], 0.85, "Rubber", 8)
    box(-9, 9, s * W, s * (W + 1.2), 17.5, 24.5, "Steel")
# front: ribs, a light panel, the glowing line that is seen from far
for k in range(5):
    y = -W + 12 + k * 17; box(D, D + 1.0, y - 1.3, y + 1.3, 5, H - 4, "Shell")
box(D, D + 1.4, -21, 21, 10.5, 22.5, "Panel"); box(D + 1.2, D + 1.9, -18, 18, 15.6, 17.4, "Glow")
box(-D, -D - 1.4, -21, 21, 10.5, 22.5, "Panel"); box(-D - 1.2, -D - 1.9, -18, 18, 15.6, 17.4, "Glow")
for s in (-1, 1):                                                               # latches
    box(D, D + 2.2, s * 31 - 3, s * 31 + 3, H - 8.5, H - 1, "Steel"); box(D + 2, D + 3, s * 31 - 1.8, s * 31 + 1.8, H - 6.5, H - 2.5, "Brass")
# lid: opened 105 degrees round its hinge at the back
A = math.radians(105); hx, hz = -D - 0.6, H + 0.4
lid = lambda x, y, z: (hx + (x - hx) * math.cos(A) - (z - hz) * math.sin(A), y, hz + (x - hx) * math.sin(A) + (z - hz) * math.cos(A))
box(-D, D, -W, W, H + 5, H + 5 + T, "Shell", lid)
for s in (-1, 1):
    box(-D, D, s * W, s * (W - T), H + 0.6, H + 6, "Shell", lid); box(s * D, s * (D - T), -W, W, H + 0.6, H + 6, "Shell", lid)
    box(-D - 0.4, D + 0.4, s * (W - 9), s * (W - 15), H + 6, H + 8.2, "Steel", lid)
box(-D + 4, D - 4, -W + 5, W - 5, H + 4.2, H + 5.2, "Rubber", lid)               # foam in the lid
box(-7, 7, -15, 15, H + 3.7, H + 4.6, "Panel", lid)
p.tube((hx, -W + 3, hz), (hx, W - 3, hz), 1.1, "Steel", 10)
# contents: foam bed, two rows of magazines standing up, a tray of loose rounds
box(-D + T, D - T, -W + T, W - T, 5, 17, "Rubber")
for r, x in enumerate((-13.5, 1.0)):
    for k in range(9):
        y = -36.5 + k * 6.6; lean = (k * 37 % 5 - 2) * 0.35
        p.hull([(x + dx + (lean if z > 20 else 0), y + dy, z) for dx in (-5.2, 5.2) for dy in (-1.7, 1.7) for z in (15, 27.5 - (k * 7 % 3) * 0.7)], "Steel" if (k + r) % 4 else "Panel")
        p.tube((x - 3.4 + lean, y, 27.2), (x + 3.0 + lean, y, 27.6), 0.95, "Brass", 8)
for k in range(26):
    y, x = -36 + (k % 13) * 4.4, 11.5 + (k // 13) * 5.2
    p.tube((x, y, 16.4), (x, y, 21.5), 1.25, "Brass", 8); p.tube((x, y, 21.5), (x, y, 24.4), 1.0, "Steel", 8, 0.25)
for y in (28, 36.5):                                                            # two sealed boxes at the side
    box(-19, 19, y - 3.6, y + 3.6, 15, 28, "Panel"); box(-19.3, 19.3, y - 3.8, y + 3.8, 22, 24, "Glow")
o = p.done(bevel=0.22, angle=35, uv=0.04)
if args[0] != "-":
    export(o, args[0])
if len(args) > 1:
    T_ = {k: (c, c) for k, c in {"Shell": (0.05, 0.065, 0.06), "Panel": (0.35, 0.36, 0.37), "Steel": (0.10, 0.105, 0.115), "Rubber": (0.015, 0.015, 0.017), "Brass": (0.55, 0.36, 0.12), "Glow": (1.0, 0.42, 0.06)}.items()}
    view([(o, 0, 0, 0, 0)], args[1], (130, 70, 105), (0, 0, 22), tint=T_, lens=42)
