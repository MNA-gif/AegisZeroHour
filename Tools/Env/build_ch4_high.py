# Chapter 4, upper half: the golden floors above the clouds. Garden, gallery and rotunda stand at z 12000, throne room and terrace at 12900.
W = begin("high", "High"); Z, T = SKY, SKY + 900
zone("Z4_Garden", "Z4")
for n in ("Garden_Floor", "Garden_Glasshouse"): put(n, z=Z, sub="Rooms")
put("/Engine/BasicShapes/Cube", 18902, 0, Z - 6, 0, (0.96, 5.24, 0.12), "Rooms", mat="MI_Ocean_Gold", label="LiftSill")
put("Pond", 20750, 850, Z, sub="Garden")
for i, (x, y) in enumerate(((19500, 900), (19900, -950), (20700, -1100), (21500, -800), (21900, 1000), (19250, -700), (22050, -1250), (19800, 1250))): put("Tree_" + "ABC"[i % 3], x, y, Z + 20, rnd.uniform(0, 360), rnd.uniform(0.85, 1.25), "Garden", nav=False)
for k in range(90):
    x, y = rnd.uniform(19050, 22300), rnd.uniform(330, 1520) * rnd.choice((-1, 1))
    if y > 0 and 20300 < x < 21200: continue
    put("Bush", x, y, Z + 20, rnd.uniform(0, 360), (rnd.uniform(0.6, 1.5),) * 2 + (rnd.uniform(0.5, 1.2),), "Garden", False)
put(ENV + "Tower/SM_Tower_GardenBench", 20750, 1330, Z, -90, 1.5, "Garden", label="Bench"); light(20750, 1100, Z + 260, WARM, 10, 900, "Bench")
for x in (19700, 20750, 21800): fill(x, 0, Z + 700, 70, 2200, (1.0, 0.86, 0.70))
zone("Z5_Gallery", "Z5")
for n in ("Gallery_Floor", "Gallery_Walls", "Gallery_Ceiling", "Rotunda_Floor", "Rotunda_Walls", "Rotunda_Dome", "Stairs_Flight", "Stairs_Walls", "Stairs_Ceiling"): put(n, z=Z, sub="Rooms", nav="Ceiling" not in n and "Dome" not in n)
for x in range(23200, 27300, 1200): put("Chandelier", x, 0, Z + 880, 0, 1.0, "Gallery", False); light(x, 0, Z + 860, WARM, 120, 1900, "Chandelier_%d" % x, 0.8)
for x, y in ((23300, 700), (23300, -700), (24900, 700), (24900, -700), (26500, 700), (26500, -700)): put("Statue", x, y, Z, 90 if y < 0 else -90, 1.0, "Gallery")
for x, y, yaw in ((23900, 350, 90), (24100, -400, 90), (25100, 0, 90), (25800, 420, 90), (25900, -420, 90), (26700, 0, 90)): put("Marble_Cover", x, y, Z, yaw, 1.0, "Gallery")
for x, y in ((24000, 760), (24000, -760), (25700, 760), (25700, -760)): put("Marble_Bench", x, y, Z, 0, 1.0, "Gallery")
for x in (23200, 24900, 26600):
    for y in (-600, 600): fill(x, y, Z + 480, 40, 1700, (1.0, 0.86, 0.70))
for a in range(0, 360, 45): t = math.radians(a + 22.5); fill(29800 + 1500 * math.cos(t), 1500 * math.sin(t), Z + 620, 85, 2400, (1.0, 0.86, 0.70))
light(29800, 0, Z + 2050, (1.0, 0.86, 0.66), 5200, 3600, "Oculus", 1.8, True, 50, source=300)
for a in (45, 135, 225, 315): t = math.radians(a); put("Marble_Cover", 29800 + 1050 * math.cos(t), 1050 * math.sin(t), Z, a, 1.0, "Rotunda")
for x in (32700, 33600): fill(x, 0, Z + (900 if x < 33000 else 1500), 60, 1700, (1.0, 0.86, 0.70))
zone("Z6_Throne", "Z6")
for n in ("Throne_Floor", "Throne_Walls", "Throne_Ceiling", "Terrace", "Palace"): put(n, z=T, sub="Rooms", nav="Ceiling" not in n and n != "Palace")
put("Throne_Machine", 38600, 0, T + 54, 0, 1.0, "Throne"); put(ENV + "Tower/SM_Tower_NeuralThrone", 38600, 0, T + 54, 180, 4.0, "Throne", label="Throne")
for x in range(34900, 38900, 1100):
    for y in (-1100, 1100): fill(x, y, T + 900, 110, 2700, (1.0, 0.82, 0.62))
light(38200, 0, T + 1750, (1.0, 0.82, 0.55), 4200, 2600, "Throne", 1.8, True, 36, source=80); light(38750, 0, T + 420, WARM, 60, 1300, "ThroneBack", 1.2)
for x in (35300, 36500, 37500):
    for y in (-900, 900): put("Marble_Cover", x, y, T, 90 if x != 36500 else 60, 1.1, "Throne")
# The hall of the final boss: his throne on its ring (sinks when he rises), curtains at every tall window.
SER = "/Game/Aegis/Characters/Bosses/Sterling/Seraphim/SM_Seraphim_"
for n in ("Ring", "Throne"): a = put(SER + n, 37340, 0, T, 180, 1.0, "Throne", False, label="Seraphim" + n); a.tags = list(a.tags) + ["SeraphimThrone"]; a.static_mesh_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
for x in range(34340, 39000, 960):
    for y, s in ((-2400, 1), (2400, -1)):
        put(SER + "Rod", x + 310, y + s * 62, T + 1500, 90 * s, (1.6, 1.95, 1.6), "Curtains", False, label="CurtainRod")
        for k in (0, 1): put(SER + "Curtain", x + 310 + (-1, 1)[k] * 285, y + s * 62, T + 1496, 90 * s, (2.2, 2.3, 14.6), "Curtains", False, label="Curtain")
put("CloudSea", 29000, 0, SKY - 1300, sub="Sky", solid=False, shadow=False); put("SkyDome", 29000, 0, SKY, sub="Sky", solid=False, shadow=False)
done()
