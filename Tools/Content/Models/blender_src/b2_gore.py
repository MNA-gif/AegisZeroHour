exec(open("C:/Users/Karahan/AppData/Local/Temp/claude/s/591260538610/scratchpad/blender/lib.py", encoding="utf-8").read())
names = []


def tendril(b, p0, d, length, r, seed, m="M_Gore"):
    rnd = random.Random(seed)
    p0 = Vector(p0); d = Vector(d).normalized()
    side = d.orthogonal().normalized()
    pts = []
    for k in range(5):
        t = k / 4
        wob = side * sin(t * 3.0 + seed) * length * 0.18 + d.cross(side) * rnd.uniform(-1, 1) * length * 0.08
        pts.append(p0 + d * length * t + wob * t)
    tube(b, pts, r, 5, m, rfunc=lambda i: r * (1 - 0.7 * i / 4), cap1=True)


# 6. Lumpy meat chunk, ~10 cm
b = B(["M_Gore"])
lump(b, (0, 0, 0), 0.042, scale=(1.15, 0.9, 0.75), subdiv=3, seed=3, amp=0.42, freq=1.7, jitter=0.4)
lump(b, (0.034, 0.012, 0.01), 0.024, scale=(1, 0.9, 0.85), subdiv=2, seed=5, amp=0.45, freq=1.9, jitter=0.35)
lump(b, (-0.03, -0.016, -0.006), 0.02, scale=(1, 1, 0.8), subdiv=2, seed=7, amp=0.45, freq=1.9, jitter=0.35)
tendril(b, (0.02, -0.025, 0.0), (0.4, -1, 0.1), 0.03, 0.004, 1)
tendril(b, (-0.03, 0.02, 0.01), (-0.6, 0.8, 0.3), 0.025, 0.0035, 2)
ob = finalize(b, "SM_Gore_Chunk_A", mode='flat', decimate=0.62)
export(ob); names.append(ob.name)

# 7. Small meat chunk with a broken white bone, ~6 cm
b = B(["M_Gore", "M_Bone"])
lump(b, (0, 0, 0), 0.025, scale=(1.1, 0.85, 0.8), subdiv=2, seed=11, amp=0.42, freq=1.8, jitter=0.4)
lump(b, (-0.015, 0.01, -0.004), 0.016, scale=(1, 1, 0.85), subdiv=2, seed=13, amp=0.45, freq=2.0, jitter=0.35)
tube(b, [(-0.012, 0.0, -0.002), (0.008, 0.002, 0.004), (0.026, 0.004, 0.010), (0.036, 0.005, 0.014)], 0.0065, 8,
     "M_Bone", rfunc=lambda i: 0.0065 * (1.25 if i == 0 else 1.0), torn=0.004, seed=4)
tendril(b, (0.018, -0.012, -0.004), (0.7, -0.6, -0.2), 0.02, 0.0028, 3)
ob = finalize(b, "SM_Gore_Chunk_B", mode='flat')
export(ob); names.append(ob.name)

# 8. Flat torn flesh flap, ~12 x 8 cm
b = B(["M_Gore"])
r = slab(b, 0.12, 0.08, 0.012, cols=8, rows=6, top="M_Gore", side="M_Gore", broken="M_Gore", bottom="M_Gore",
         round_k=0.5, jag={'top': 0.012, 'bottom': 0.01, 'left': 0.01, 'right': 0.012}, seed=19, zjit=0.0015,
         thick_fn=lambda x, y: 0.012 * max(0.3, (1 - (x / 0.06) ** 2) * (1 - (y / 0.04) ** 2)) + 0.002)
for v in b.bm.verts:
    x, y, z = v.co
    v.co.z += 0.008 * noise.noise(Vector((x * 22, y * 22, 0.5))) + (0.002 * noise.noise(Vector((x * 70, y * 70, 3.1))) if z > 0 else 0)
bend(b, Rx=0.16)
ob = finalize(b, "SM_Gore_Chunk_C", mode='flat')
export(ob); names.append(ob.name)

# 11. Limb stump cap: 14 cm disc, 3 cm thick, raw top (+Z out of the wound), bone ring, two cable ends
b = B(["M_Gore", "M_Bone", "M_Cable"])


def wound_disc(b, R, h, seed, sides=18):
    prof = [(0, 0), (R, 0), (R, h * 0.47), (R * 0.95, h * 0.68), (R * 0.8, h * 0.82), (R * 0.62, h * 0.9),
            (R * 0.43, h * 0.96), (R * 0.22, h), (0, h)]
    rings, _ = lathe(b, prof, sides, "M_Gore")
    rnd = random.Random(seed)
    for ri, rg in enumerate(rings[3:], start=3):
        for v in rg:
            x, y, z = v.co
            v.co.z += 0.011 * noise.noise(Vector((x * 28, y * 28, seed))) + rnd.uniform(-0.003, 0.003)
            if len(rg) > 1:
                v.co.x += rnd.uniform(-0.002, 0.002)
                v.co.y += rnd.uniform(-0.002, 0.002)
    # torn muscle bundles bulging out of the cut
    for k in range(5):
        a = rnd.uniform(0, 2 * pi) if k else 0.6
        rr = R * rnd.uniform(0.45, 0.78)
        lump(b, (rr * cos(a), rr * sin(a), h * 0.86), R * rnd.uniform(0.16, 0.23), scale=(1.25, 0.9, 0.62), subdiv=1,
             seed=int(seed * 10) + k, amp=0.35, freq=2.0, jitter=0.3)
    return rings


def bone_ring(b, cx, cy, ro, ri, z0, z1, sides, seed, inner="M_Gore", zi=None):
    zi = zi if zi is not None else z1 - 0.008
    prof = [(ro, z0), (ro, z1), (ri, z1), (ri, zi), (0, zi - 0.002)]
    rings, _ = lathe(b, prof, sides, ["M_Bone", "M_Bone", "M_Bone", inner])
    rnd = random.Random(seed)
    for k in range(sides):
        dz = rnd.uniform(-0.004, 0.003)
        rings[1][k].co.z += dz
        rings[2][k].co.z += dz
    for rg in rings:
        for v in rg:
            v.co.x += cx
            v.co.y += cy


def cable_end(b, x, y, z0, h, r, d, seed):
    d = Vector(d)
    pts = [Vector((x, y, z0)), Vector((x, y, z0 + h * 0.45)), Vector((x, y, z0 + h * 0.8)) + d * h * 0.25,
           Vector((x, y, z0 + h)) + d * h * 0.6]
    tube(b, pts, r, 6, "M_Cable", torn=r * 0.8, seed=seed)


wound_disc(b, 0.07, 0.03, 2.0)
bone_ring(b, 0.004, 0.002, 0.019, 0.011, 0.012, 0.038, 10, 5)
cable_end(b, 0.036, -0.022, 0.015, 0.03, 0.0045, (0.4, -0.3, 0), 6)
cable_end(b, -0.03, 0.03, 0.015, 0.024, 0.0038, (-0.3, 0.4, 0), 7)
ob = finalize(b, "SM_Gore_Stump_Cap", mode='hard', origin='none', bw=0.0, sharp=30)
export(ob); names.append(ob.name)

# 12. Neck cap: 12 cm, spine in the middle (spinal canal toward +Y = back, trachea toward -Y = front), cables
b = B(["M_Gore", "M_Bone", "M_Cable"])
wound_disc(b, 0.06, 0.028, 9.0)
bone_ring(b, 0.0, 0.0, 0.014, 0.004, 0.012, 0.036, 10, 8, inner="M_Bone", zi=0.033)   # vertebral body
bone_ring(b, 0.0, 0.021, 0.0085, 0.0048, 0.012, 0.034, 8, 9)                      # neural arch / spinal canal
box(b, (0, 0.033, 0.03), (0.005, 0.012, 0.007), "M_Bone")                         # spinous process
bone_ring(b, 0.0, -0.032, 0.0095, 0.0068, 0.012, 0.032, 10, 10)                    # trachea
cable_end(b, 0.026, -0.014, 0.015, 0.03, 0.0048, (0.35, -0.2, 0), 11)
cable_end(b, -0.026, -0.014, 0.015, 0.028, 0.0048, (-0.35, -0.2, 0), 12)
cable_end(b, 0.036, 0.014, 0.015, 0.022, 0.003, (0.5, 0.2, 0), 13)
cable_end(b, -0.035, 0.016, 0.015, 0.025, 0.003, (-0.5, 0.3, 0), 14)
cable_end(b, 0.016, 0.04, 0.015, 0.018, 0.0028, (0.2, 0.5, 0), 15)
ob = finalize(b, "SM_Gore_NeckCap", mode='hard', origin='none', bw=0.0, sharp=30)
export(ob); names.append(ob.name)

sheet(names, "gore.png", spacing=0.3, elev=50, azim=20)
