exec(open("C:/Users/Karahan/AppData/Local/Temp/claude/s/591260538610/scratchpad/blender/lib.py", encoding="utf-8").read())
names = []
MT, GL = "M_Metal", "M_Glow"


def prof_mats(prof, glow_segs, default=MT, other=None):
    other = other or {}
    return [GL if i in glow_segs else other.get(i, default) for i in range(len(prof) - 1)]


def struts(b, n, r, z0, z1, w, d, a0=0.0, m=MT):
    for k in range(n):
        a = a0 + 2 * pi * k / n
        box(b, (r * cos(a), r * sin(a), (z0 + z1) / 2), (d, w, z1 - z0), m, rot=Matrix.Rotation(a, 3, 'Z'))


def xbox(b, p0, p1, w, h, m):
    p0 = Vector(p0); p1 = Vector(p1); d = p1 - p0
    R = Vector((1, 0, 0)).rotation_difference(d.normalized()).to_matrix()
    box(b, (p0 + p1) / 2, (d.length, w, h), m, rot=R)


# 13. Small bio-gel injector, 12 cm
b = B([MT, GL])
prof = [(0, 0), (0.017, 0), (0.02, 0.003), (0.02, 0.02), (0.0175, 0.023), (0.0175, 0.027), (0.0158, 0.028),
        (0.0158, 0.072), (0.0175, 0.073), (0.0175, 0.077), (0.02, 0.08), (0.02, 0.092), (0.0125, 0.096),
        (0.0125, 0.103), (0.0055, 0.105), (0.0055, 0.112), (0.0022, 0.12), (0, 0.12)]
lathe(b, prof, 12, prof_mats(prof, {6}))
struts(b, 3, 0.0163, 0.027, 0.073, 0.005, 0.004, a0=pi / 6)
for s_ in (-1, 1):
    box(b, (0, s_ * 0.025, 0.087), (0.014, 0.014, 0.006), MT)          # finger flanges
box(b, (0, 0, 0.1085), (0.0125, 0.0125, 0.002), GL)                      # nozzle glow collar
ob = finalize(b, "SM_Loot_BioGel_Small", origin='base', bw=0.0008, seg=1, angle=35)
export(ob); names.append(ob.name)

# 14. Large bio-gel canister, 20 cm, two windows + handle
b = B([MT, GL])
prof = [(0, 0), (0.032, 0), (0.036, 0.004), (0.036, 0.026), (0.033, 0.029), (0.031, 0.03), (0.031, 0.075),
        (0.034, 0.076), (0.036, 0.078), (0.036, 0.09), (0.034, 0.092), (0.031, 0.093), (0.031, 0.138),
        (0.034, 0.139), (0.036, 0.141), (0.036, 0.158), (0.03, 0.163), (0.022, 0.165), (0.022, 0.17), (0, 0.17)]
lathe(b, prof, 12, prof_mats(prof, {5, 11}))
struts(b, 4, 0.0318, 0.029, 0.14, 0.007, 0.005, a0=pi / 4)
arch = [(0.022 * cos(pi * t / 6), 0, 0.168 + 0.028 * sin(pi * t / 6)) for t in range(7)]
tube(b, arch, 0.0055, 8, MT)
for s_ in (-1, 1):
    box(b, (s_ * 0.022, 0, 0.17), (0.014, 0.016, 0.008), MT)
box(b, (0, 0, 0.0145), (0.074, 0.006, 0.006), GL)                        # base status bar
ob = finalize(b, "SM_Loot_BioGel_Large", origin='base', bw=0.001, seg=1, angle=35)
export(ob); names.append(ob.name)

# 15. Compact ammo box, 14 x 8 x 8 cm
b = B([MT, GL])
box(b, (0, 0, 0.015), (0.14, 0.08, 0.03), MT)
box(b, (0, 0, 0.034), (0.136, 0.076, 0.008), GL)                         # recessed glow stripe
box(b, (0, 0, 0.048), (0.14, 0.08, 0.02), MT)
box(b, (0, 0, 0.069), (0.144, 0.084, 0.022), MT)                         # lid with lip
for y in (-0.024, 0.0, 0.024):
    box(b, (0, y, 0.0825), (0.11, 0.008, 0.005), MT)                     # lid ridges
for s_ in (-1, 1):
    box(b, (s_ * 0.073, 0, 0.042), (0.008, 0.04, 0.012), MT)             # end grips
    box(b, (0, s_ * 0.0425, 0.069), (0.04, 0.002, 0.007), GL)            # lid label light
ob = finalize(b, "SM_Loot_Ammo_Small", origin='base', bw=0.0015, seg=2, angle=35)
export(ob); names.append(ob.name)

# 16. Universal ammo case, 22 x 12 x 12 cm, handle + latches
b = B([MT, GL])
box(b, (0, 0, 0.022), (0.22, 0.12, 0.044), MT)
box(b, (0, 0, 0.049), (0.215, 0.115, 0.01), GL)
box(b, (0, 0, 0.068), (0.22, 0.12, 0.028), MT)
box(b, (0, 0, 0.0955), (0.226, 0.126, 0.027), MT)
for y in (-0.035, 0.035):
    box(b, (0, y, 0.1115), (0.19, 0.01, 0.005), MT)
for s_ in (-1, 1):
    box(b, (s_ * 0.045, 0, 0.1145), (0.012, 0.02, 0.011), MT)            # handle posts
    box(b, (s_ * 0.065, -0.0635, 0.078), (0.022, 0.006, 0.03), MT)       # latch plates
    box(b, (s_ * 0.065, -0.067, 0.0925), (0.014, 0.004, 0.011), MT)      # latch hooks
    box(b, (s_ * 0.1115, 0, 0.068), (0.003, 0.06, 0.008), GL)            # end lights
    cyl(b, (s_ * 0.08, 0.063, 0.083), (s_ * 0.04, 0.063, 0.083), 0.005, sides=8, m=MT)   # rear hinges
    for t in (-1, 1):
        box(b, (s_ * 0.106, t * 0.056, 0.041), (0.016, 0.016, 0.082), MT)    # corner guards
box(b, (0, 0, 0.1215), (0.11, 0.02, 0.01), MT)                           # handle bar
box(b, (0, -0.0605, 0.022), (0.06, 0.002, 0.016), MT)                    # front plate
ob = finalize(b, "SM_Loot_Ammo_Universal", origin='base', bw=0.002, seg=2, angle=35, minlen=0.016)
export(ob); names.append(ob.name)

# 17. Hexagonal armour nano-plate, 12 cm, faceted, glowing seams
b = B(["M_Armor", MT, GL])
prof = [(0, 0), (0.034, 0.006), (0.05, 0.009), (0.057, 0.012), (0.057, 0.016), (0.0545, 0.017), (0.0545, 0.021),
        (0.057, 0.022), (0.057, 0.026), (0.05, 0.029), (0.047, 0.029), (0.046, 0.027), (0.043, 0.027),
        (0.042, 0.03), (0.036, 0.032), (0, 0.042)]
mats = ["M_Armor", MT, MT, MT, MT, GL, MT, MT, MT, MT, GL, GL, GL, "M_Armor", "M_Armor"]
lathe(b, prof, 6, mats)
for k in range(6):
    a = pi / 3 * k
    xbox(b, (0.036 * cos(a), 0.036 * sin(a), 0.0322), (0, 0, 0.0422), 0.0022, 0.0016, GL)  # facet seams
ob = finalize(b, "SM_Loot_ArmorShard", origin='base', bw=0.0008, seg=1, angle=35)
export(ob); names.append(ob.name)

# 18. Nano-alloy crystal cluster on a metal base, ~10 cm
b = B([MT, GL])
prof = [(0, 0), (0.03, 0), (0.033, 0.003), (0.033, 0.009), (0.028, 0.014), (0.012, 0.016), (0, 0.016)]
lathe(b, prof, 8, [MT, MT, GL, MT, MT, MT], rot=pi / 8)


def crystal(b, p, d, L, r, spin):
    prof = [(0, -0.004), (r, 0.0), (r * 0.92, L * 0.68), (0, L)]
    M = Matrix.Translation(Vector(p)) @ rot_to(d) @ Matrix.Rotation(spin, 4, 'Z')
    lathe(b, prof, 6, GL, M=M)


crystal(b, (0, 0, 0.012), (0, 0, 1), 0.085, 0.012, 0.2)
crystal(b, (0.012, 0.006, 0.012), (0.5, 0.25, 1), 0.06, 0.009, 0.5)
crystal(b, (-0.012, 0.004, 0.012), (-0.55, 0.3, 1), 0.055, 0.0085, 0.1)
crystal(b, (0.002, -0.013, 0.012), (0.1, -0.6, 1), 0.05, 0.008, 0.7)
crystal(b, (-0.008, -0.006, 0.013), (-0.35, -0.4, 1), 0.034, 0.006, 0.3)
ob = finalize(b, "SM_Loot_NanoFragment", origin='base', bw=0.0008, seg=1, angle=35)
export(ob); names.append(ob.name)

# 19. Bio-polymer capsule, 10 cm, ribbed
b = B([MT, "M_Polymer", GL])
prof = [(0, 0), (0.014, 0), (0.018, 0.004), (0.018, 0.012), (0.02, 0.014), (0.02, 0.016)]
mats = [MT] * 5
z = 0.016
for k in range(5):
    rr = 0.0225 + 0.0018 * sin(pi * (k + 0.5) / 5)
    prof += [(0.0185, z + 0.0018), (rr - 0.001, z + 0.0038), (rr, z + 0.0068), (rr - 0.001, z + 0.0098)]
    mats += [GL, "M_Polymer", "M_Polymer", "M_Polymer"]
    z += 0.0128
prof += [(0.0185, z + 0.0006), (0.02, z + 0.0016), (0.02, z + 0.0046), (0.018, z + 0.0066), (0.018, z + 0.0116),
         (0.012, z + 0.0156), (0.006, z + 0.0166), (0.006, z + 0.0196), (0, z + 0.0196)]
mats += [GL, MT, MT, MT, MT, MT, MT, MT, MT]
lathe(b, prof, 10, mats)
struts(b, 3, 0.0232, 0.014, z + 0.002, 0.0045, 0.003, a0=pi / 10)
ob = finalize(b, "SM_Loot_BioPolymer", origin='base', bw=0.0008, seg=1, angle=50)
export(ob); names.append(ob.name)

sheet(names, "loot.png", spacing=0.3, elev=70, azim=20)
sheet(["SM_WristBlade", "SM_Cyber_Chunk_A"], "blade_side.png", spacing=0.5, elev=90, azim=0)
sheet(["SM_WristBlade", "SM_Gore_Stump_Cap", "SM_Gore_NeckCap"], "blade_top.png", spacing=0.45, elev=10, azim=0)
