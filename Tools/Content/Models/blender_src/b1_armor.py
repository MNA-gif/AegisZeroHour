exec(open("C:/Users/Karahan/AppData/Local/Temp/claude/s/591260538610/scratchpad/blender/lib.py", encoding="utf-8").read())

ARM = ["M_Armor", "M_ArmorCore", "M_Metal"]
names = []

# 1. Chest plate fragment, 28 x 22 cm, curved like a torso section, jagged top edge
b = B(ARM)
us = [-1, -0.7, -0.4, -0.1, 0.2, 0.3, 0.36, 0.6, 1]
r = slab(b, 0.28, 0.22, 0.016, rows=4, us=us, round_k=0.22, jag={'top': 0.05, 'right': 0.015}, seed=11,
         ledge=0.007, step=0.006)
strip = [f for f in r['top'] if 0.3 * 0.14 - 0.002 < f.calc_center_median().x < 0.36 * 0.14 + 0.002]
g = bmesh.ops.inset_region(b.bm, faces=strip, thickness=0.0012, depth=-0.0035, use_even_offset=True)
b.setmat(strip + g['faces'], "M_ArmorCore")
zt = 0.008 + 0.006
for (x, y) in [(-0.105, -0.072), (0.10, -0.07), (-0.115, 0.01), (-0.02, -0.08)]:
    bolt(b, x, y, zt, r=0.0055, h=0.004)
bend(b, Rx=0.20, Ry=0.45)
ob = finalize(b, "SM_ArmorFrag_Plate_A", bw=0.0015, seg=1, angle=35)
export(ob); names.append(ob.name)

# 2. Shoulder pauldron piece, rounded, 20 x 16 cm, broken lower edge
b = B(ARM)
r = slab(b, 0.20, 0.16, 0.012, cols=7, rows=5, round_k=0.75, jag={'bottom': 0.035}, seed=23,
         ledge=0.006, step=0.005)
# raised rolled ridge along the top rim
ridge = [f for f in r['top'] if f.calc_center_median().y > 0.045]
rr = bmesh.ops.inset_region(b.bm, faces=ridge, thickness=0.0015, depth=0.004, use_even_offset=True)
b.setmat(rr['faces'], "M_Armor")
for (x, y) in [(-0.06, 0.035), (0.06, 0.035)]:
    bolt(b, x, y, 0.006 + 0.005, r=0.005, h=0.0035)
bend(b, Rx=0.10, Ry=0.14)
ob = finalize(b, "SM_ArmorFrag_Plate_B", bw=0.0015, seg=1, angle=35)
export(ob); names.append(ob.name)

# 3. Small jagged shard, 8 x 5 cm, 1.5 cm thick
b = B(ARM)
r = slab(b, 0.08, 0.05, 0.010, cols=5, rows=3, jag={'top': 0.016, 'right': 0.014, 'left': 0.008}, seed=37,
         ledge=0.004, step=0.004, zjit=0.0008)
bolt(b, -0.022, -0.012, 0.009, r=0.0045, h=0.003)
bend(b, Rx=0.22)
ob = finalize(b, "SM_ArmorFrag_Shard_A", bw=0.0012, seg=1, angle=35)
export(ob); names.append(ob.name)

# 4. Thin sliver, 10 x 3 cm, bent tip
b = B(["M_Armor", "M_ArmorCore"])
taper = lambda x, y: (x, y * (1 - 0.55 * max(0.0, (x + 1) / 2) ** 2))
r = slab(b, 0.10, 0.03, 0.007, cols=8, rows=2, shape=taper, jag={'top': 0.007, 'bottom': 0.005, 'right': 0.004},
         seed=41, ledge=0.003, step=0.003, zjit=0.0006)
x0, Rb = 0.012, 0.045
for v in b.bm.verts:
    if v.co.x > x0:
        t = v.co.x - x0
        a = t / Rb
        v.co.x = x0 + (Rb + v.co.z) * sin(a)
        v.co.z = (Rb + v.co.z) * cos(a) - Rb
ob = finalize(b, "SM_ArmorFrag_Shard_B", bw=0.001, seg=1, angle=35)
export(ob); names.append(ob.name)

# 5. Chunky triangular chip, ~6 cm
b = B(["M_Armor", "M_ArmorCore"])
tri = lambda x, y: (x * (1 - 0.78 * (y + 1) / 2) + 0.12 * (y + 1) / 2, y)
r = slab(b, 0.065, 0.058, 0.016, cols=4, rows=4, shape=tri, jag={'left': 0.004, 'right': 0.0035, 'bottom': 0.008},
         seed=53, ledge=0.004, step=0.005, zjit=0.0015,
         thick_fn=lambda x, y: 0.016 * (1.1 - 0.35 * abs(x) / 0.0325 - 0.15 * y / 0.029))
ob = finalize(b, "SM_ArmorFrag_Shard_C", bw=0.0012, seg=1, angle=35)
export(ob); names.append(ob.name)

sheet(names, "armor.png", spacing=0.3, elev=50, azim=20)
sheet(names, "armor_back.png", spacing=0.3, elev=50, azim=20, flip=True)
