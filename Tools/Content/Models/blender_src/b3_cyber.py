exec(open("C:/Users/Karahan/AppData/Local/Temp/claude/s/591260538610/scratchpad/blender/lib.py", encoding="utf-8").read())
names = []


def prism(b, poly, y0, y1, m):
    A = [b.bm.verts.new((x, y0, z)) for x, z in poly]
    C = [b.bm.verts.new((x, y1, z)) for x, z in poly]
    fs = [b.bm.faces.new(A), b.bm.faces.new(list(reversed(C)))]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        fs.append(b.bm.faces.new((A[i], A[j], C[j], C[i])))
    b.setmat(fs, m)
    return A + C, fs


def since(b, n0):
    return [v for v in b.bm.verts if v not in n0]


# 9. Servo / actuator chunk (~8 cm body) with torn cables
b = B(["M_Metal", "M_Cable"])
prof = [(0, -0.028), (0.0125, -0.028), (0.0145, -0.026), (0.0145, -0.013), (0.0168, -0.011), (0.0168, -0.006),
        (0.0145, -0.005), (0.0168, -0.004), (0.0168, 0.001), (0.0145, 0.002), (0.0145, 0.016),
        (0.0115, 0.0185), (0.0115, 0.024), (0.0048, 0.025), (0.0048, 0.044), (0, 0.044)]
lathe(b, prof, 10, "M_Metal", M=Matrix.Rotation(radians(90), 4, 'Y'))
box(b, (0.049, 0, 0), (0.01, 0.006, 0.014), "M_Metal")                                  # clevis eye
cyl(b, (0.05, -0.0055, 0.0035), (0.05, 0.0055, 0.0035), 0.0028, sides=8, m="M_Metal")  # pin
box(b, (-0.004, 0, -0.0175), (0.032, 0.022, 0.006), "M_Metal")                          # mounting foot
box(b, (-0.004, 0, -0.0145), (0.02, 0.01, 0.004), "M_Metal")
for yy in (-0.008, 0.008):
    cyl(b, (-0.014, yy, -0.0215), (-0.014, yy, -0.0135), 0.0022, sides=6, m="M_Metal")
    cyl(b, (0.006, yy, -0.0215), (0.006, yy, -0.0135), 0.0022, sides=6, m="M_Metal")
n0 = set(b.bm.verts)
slab(b, 0.036, 0.034, 0.004, cols=4, rows=4, top="M_Metal", side="M_Metal", broken="M_Metal", bottom="M_Metal",
     jag={'top': 0.006, 'right': 0.005, 'bottom': 0.004}, seed=61, round_k=0.2)
bmesh.ops.transform(b.bm, matrix=Matrix.Translation((-0.03, 0, 0.002)) @ Matrix.Rotation(radians(90), 4, 'Y'),
                    verts=since(b, n0))
tube(b, [(-0.024, 0.004, 0.004), (-0.04, 0.006, 0.006), (-0.052, 0.012, 0.014), (-0.058, 0.02, 0.026)], 0.003, 5,
     "M_Cable", torn=0.0025, seed=1, core="M_Metal")
tube(b, [(-0.024, -0.006, 0.0), (-0.04, -0.009, -0.002), (-0.05, -0.02, -0.008), (-0.054, -0.031, -0.006)],
     0.0026, 5, "M_Cable", torn=0.002, seed=2, core="M_Metal")
tube(b, [(-0.024, 0.0, -0.007), (-0.036, 0.001, -0.012), (-0.046, 0.003, -0.022), (-0.062, 0.004, -0.026)],
     0.0022, 5, "M_Cable", torn=0.002, seed=3, core="M_Metal")
ob = finalize(b, "SM_Cyber_Chunk_A", bw=0.0008, seg=1, angle=40, minlen=0.006)
export(ob); names.append(ob.name)

# 10. Broken skull plate / jaw piece with circuitry grooves and a thin emissive strip (~9 cm)
b = B(["M_Metal", "M_Glow"])
M_ = "M_Metal"
r = slab(b, 0.09, 0.06, 0.007, cols=6, vs=[-1, -0.55, -0.2, -0.08, 0.3, 0.65, 1], top=M_, side=M_, broken=M_,
         bottom=M_, round_k=0.35, jag={'right': 0.018, 'top': 0.006}, seed=71, ledge=0.003, step=0.002,
         ledge_mat=M_)
strip = [f for f in r['top'] if -0.0062 < f.calc_center_median().y < -0.0022]
g = bmesh.ops.inset_region(b.bm, faces=strip, thickness=0.0007, depth=-0.0012, use_even_offset=True)
b.setmat(strip, "M_Glow")
circ = [f for f in r['top'] if f.calc_center_median().y > 0.003 and f.calc_center_median().x < 0.022]
bmesh.ops.inset_individual(b.bm, faces=circ, thickness=0.0016, depth=-0.0012, use_even_offset=True)
for x in (-0.03, -0.018, -0.006, 0.006):
    box(b, (x, -0.0325, -0.0005), (0.0075, 0.009, 0.006), "M_Metal")                    # blocky teeth
cyl(b, (-0.046, -0.022, -0.002), (-0.046, 0.002, -0.002), 0.0068, sides=10, m="M_Metal")  # jaw hinge knuckle
cyl(b, (-0.046, 0.002, -0.002), (-0.046, 0.005, -0.002), 0.0035, sides=8, m="M_Metal")
bend(b, Rx=0.07, Ry=0.09)
ob = finalize(b, "SM_Cyber_Chunk_B", bw=0.0008, seg=1, angle=35, minlen=0.004)
export(ob); names.append(ob.name)

# 20. Wrist blade: housing x 0..0.10 (origin at housing rear end), blade to x = 0.42, tanto tip
b = B(["M_Metal", "M_Blade", "M_Glow"])
# blade stations: x, spine z, grind z, edge z, half-thickness at spine/grind, at edge
L0, YK, TIP = 0.08, 0.395, 0.42
st = [(L0, 0.02, -0.004, -0.02), (0.24, 0.02, -0.004, -0.02), (YK, 0.02, -0.004, -0.02),
      (0.41, 0.0158, 0.0062, -0.0002)]
rings = []
for (x, zs, zg, ze) in st:
    t, e = 0.003, 0.0004
    rings.append([b.bm.verts.new(p) for p in [(x, t, zs), (x, t, zg), (x, e, ze), (x, -e, ze), (x, -t, zg), (x, -t, zs)]])
tipv = b.bm.verts.new((TIP, 0, 0.013))
bf = []
for i in range(len(rings) - 1):
    for k in range(6):
        k2 = (k + 1) % 6
        bf.append(b.bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k])))
for k in range(6):
    bf.append(b.bm.faces.new((rings[-1][k], rings[-1][(k + 1) % 6], tipv)))
bf.append(b.bm.faces.new(list(reversed(rings[0]))))
b.setmat(bf, "M_Blade")
# housing body (side profile in XZ, extruded along Y)
prism(b, [(0.0, -0.018), (0.1, -0.018), (0.1, 0.012), (0.088, 0.022), (0.014, 0.022), (0.0, 0.012)],
      -0.024, 0.024, "M_Metal")
box(b, (0.104, 0, 0.0015), (0.012, 0.034, 0.044), "M_Metal")                    # front collar / blade guide
box(b, (0.111, 0, 0.0015), (0.004, 0.014, 0.052), "M_Metal")                    # guide lip
for yy in (-0.0255, 0.0255):
    box(b, (0.052, yy, -0.004), (0.074, 0.005, 0.01), "M_Metal")                # side rails
    box(b, (0.052, yy * 1.08, -0.004), (0.05, 0.002, 0.0025), "M_Glow")         # side glow line
box(b, (0.05, 0.0, 0.0235), (0.06, 0.03, 0.003), "M_Metal")                     # top armour panel
box(b, (0.05, 0.0, 0.0255), (0.045, 0.006, 0.0016), "M_Glow")                   # top status strip
cyl(b, (0.0, 0.0, 0.0), (0.006, 0.0, 0.0), 0.009, sides=10, m="M_Metal")         # rear actuator cap
n0 = set(b.bm.verts)
slab(b, 0.085, 0.105, 0.004, cols=3, rows=6, top="M_Metal", side="M_Metal", broken="M_Metal", bottom="M_Metal",
     round_k=0.15)
cv = since(b, n0)
bend(b, Ry=0.042, verts=cv)
bmesh.ops.translate(b.bm, vec=(0.05, 0, -0.02), verts=cv)
for xx in (0.022, 0.078):
    box(b, (xx, 0, -0.0215), (0.008, 0.04, 0.006), "M_Metal")                   # cuff brackets
ob = finalize(b, "SM_WristBlade", origin='none', bw=0.0009, seg=1, angle=35)
export(ob); names.append(ob.name)

sheet(names, "cyber.png", spacing=0.3, elev=40, azim=30)
sheet(names, "cyber_b.png", spacing=0.3, elev=40, azim=30, flip=True)
