# Chapter 4, lower half (z 0 = deck): geometry, props and lights. See build_ch4_neon_abattoir.py.
W = begin("low", "Low")
# =============================================================================== platform in the storm
zone("Z1_Platform", "Z1")
for n in ("Deck", "Landing", "Facade", "Hull", "Tower"): put(n, nav=n in ("Deck", "Landing"))
put(DIG + "SM_Night_Sea", 6000, 0, -1800, 0, 1.0, "Sea", False, shadow=False, label="Sea")
put("Crane", -5200, -1150, 0, 14, 1.0, "Deck"); put("Crane", -2050, 1720, 0, 188, 0.92, "Deck")
for x, y, z, yaw in ((-4700, 700, 0, 90), (-4700, 1010, 0, 92), (-4690, 850, 216, 96), (-4450, -1500, 0, 8), (-4100, -1500, 0, 0), (-2100, -900, 0, 90), (-1800, -930, 0, 84), (-1980, -900, 216, 88), (-1500, 900, 0, 0), (-500, 1700, 0, 20), (-300, -1500, 0, 0), (50, -1480, 0, 6), (-150, -1500, 216, 2), (900, 1250, 0, 90), (1250, 1250, 0, 90), (900, -900, 0, 30), (-5600, 1800, 0, 0), (-5200, 1800, 0, 4), (-3300, 1500, 0, 90)):
    put("Cargo", x, y, z, yaw, 1.0, "Deck")
for x, y, yaw in ((-4250, 150, 90), (-4300, -700, 80), (-2300, 250, 90), (-2300, -300, 96), (-1200, 0, 90), (-1100, -700, 100), (-900, 750, 84), (200, 300, 90), (250, -400, 90), (1100, 0, 90), (-3300, 850, 0), (-3300, -850, 0)): put("Barrier", x, y, 0, yaw, 1.0, "Deck")
for x, y, s in ((-3400, 2000, 1), (-1300, 1950, 1), (-1050, 1950, 0.8), (400, -1950, 1.1), (1500, 1900, 1), (-5700, -1900, 1), (-2900, -1950, 0.9)): put("Vent", x, y, 0, x % 90, s, "Deck")
for x, y, yaw in ((-3300, -1500, 0), (-600, -2050, 0), (700, 1950, 0), (-4800, 2050, 0)): put("Pipes", x, y, 0, yaw, 1.0, "Deck")
for x, y, yaw in ((-5850, 420, -45), (-5850, -420, 45), (-4100, 2080, -90), (-2500, -2080, 90), (-700, 2080, -90), (700, -2080, 90), (1650, 700, 180), (1650, -700, 180), (-7950, 520, 180), (-8500, -520, 0)):
    z = -1300 if x < -7000 else 0; put("LampPost", x, y, z, yaw, 1.0, "Deck", nav=False); a = math.radians(yaw); light(x + 60 * math.cos(a), y + 60 * math.sin(a), z + 495, WHITE, 1300, 2600, "Lamp_%d" % x, 1.6, x in (-5850, 1650), 62, -72, yaw, 12)
light(-3300, 0, -900, PURPLE, 260, 2600, "MoonPool", 1.5); light(-6900, 0, -300, WHITE, 120, 1600, "Landing", 0.8); light(-7400, 0, -640, WHITE, 60, 1300, "Stairs", 0.6)
for y in (-900, 0, 900): light(1560, y, 1000, PURPLE, 60, 1500, "Sign_%d" % y, 1.4)
light(1720, 0, 400, WHITE, 1100, 1700, "Entrance", 1.4, False, 60)
for x, y, z in ((-5200, -1150, 1050), (-2050, 1720, 1000)): light(x, y, z, REDL, 40, 1400, "Crane_%d" % x, 1.5)
put(DIG + "SM_Boat_Attack", -9150, 0, -1790, 0, 1.0, "Landing", nav=False, label="Boat")
put(SHARED + "SM_Shared_HeliosSign", 1862, -1290, 1070, 180, 2.4, "Facade", False, label="Logo"); light(1740, -1290, 1190, WARM, 16, 420, "Logo", 0.2)
put("Sign_Helios", 1862, 120, 1145, 0, 1.0, "Facade", False, shadow=False); put("Sign_Slogan", 1864, 120, 1046, 0, 1.0, "Facade", False, shadow=False)

# =============================================================================== laboratory: reception, bridges, plant
zone("Z2_Laboratory", "Z2")
for n in ("Reception_Floor", "Reception_Walls", "Reception_Ceiling", "Bridge_Floor", "Bridge_Walls", "Bridge_Ceiling", "Plant_Floor", "Plant_Walls", "Plant_Ceiling", "Plant_Mezzanine", "Plant_Line"): put(n, sub="Rooms", nav="Ceiling" not in n)
for x in (2350, 3050): fill(x, 0, 330, 24, 1300)
light(2700, -500, 300, PURPLE, 20, 900, "Reception_P"); put(ENV + "Tower/SM_Tower_DonationKiosk", 3150, -640, 0, 90, 1.9, "Reception", label="Kiosk"); put(ENV + "BioLab/SM_BioLab_GlassTank", 3180, 640, 0, -90, 2.3, "Reception", label="Specimen")
for i, x in enumerate(range(3700, 7900, 860)):                                          # tanks along the walls of the bridge hall: one of them is empty and red
    for y, s_ in ((-1640, 1), (1640, -1)):
        dark = (i, s_) in ((2, 1), (4, -1)); z = 0 if x < 4000 or x > 7400 else 0
        put("Tank_Dark" if dark else "Tank_Big", x, y, z, 0, 0.92, "Tanks")
        if 4000 < x < 7400: put("Tank_Bracket", x, y, 0, 0 if s_ < 0 else 180, 1.0, "Tanks")
        light(x, y - s_ * -190, 260, REDL if dark else TOXIC, 34 if dark else 46, 1300, "Tank_%d_%d" % (x, y), 0.9)
for x in (3700, 5000, 5800, 6800, 7700):
    for y in (-700, 700): fill(x, y, 760, 85, 2300)
for x in (4700, 6800): light(x, 0, -420, PURPLE, 240, 2600, "Below_%d" % x, 1.6)
for x, y, yaw in ((5600, -900, 90), (5600, 900, 90), (6000, -450, 90), (6000, 480, 90), (5800, 0, 0), (7600, -700, 90), (7600, 900, 90)): put("Barrier", x, y, 0, yaw, 1.0, "Bridge")
for x, y in ((3560, 1050), (3600, -1080), (7850, 1700), (7850, -1700)): put("Cargo", x, y, 0, 90, 0.8, "Bridge")
# --- plant
for i, x in enumerate(range(8500, 12200, 430)): put("Pod", x, (-330, 330)[i % 2], 560, x % 90, 1.0, "Line", False, nav=False)
for x, y, yaw in ((9250, 420, -90), (10350, -420, 90), (11350, 420, -90), (8900, -420, 90)): put("RobotArm", x, y, 0, yaw, 1.0, "Line")
for x, y, yaw in ((8550, -1000, 90), (8700, 900, 80), (9500, -1050, 0), (10500, 1050, 0), (11500, -1000, 0), (12000, 500, 90), (12000, -600, 90), (10100, -700, 90)): put("Barrier", x, y, 0, yaw, 1.0, "Plant")
for x, y in ((9100, -1850), (10200, -1850), (11300, -1850)): put("Tank_Big", x, y, 0, 0, 1.0, "Plant"); light(x, y + 190, 260, TOXIC, 60, 1500, "PlantTank_%d" % x, 0.9)
for x, y, yaw in ((9650, -1700, 0), (10750, -1700, 0), (11950, -1900, 90), (8300, -1900, 90), (9000, 2000, 0), (11400, 2000, 0)): put("Cargo", x, y, 400 if y > 1500 else 0, yaw, 0.85, "Plant")
for x in (8600, 9700, 10800, 11900):
    for y in (-1100, 1100): fill(x, y, 820, 95, 2500)
for x in (8700, 9900, 11100, 12100): fill(x, 1850, 190, 48, 1400, vol=0.1)   # under the mezzanine: it was black there
for x in (9000, 10400, 11700): light(x, 0, 930, WHITE, 900, 1700, "Line_%d" % x, 1.8, x == 10400, 48); light(x, 1850, 700, TOXIC, 26, 1100, "Mezz_%d" % x)
for y in (-900, 900): light(8080, y, 420, REDL, 26, 1000, "PlantAlarm_%d" % y, 1.2)

# =============================================================================== operating theatre, office, hall of the lift
zone("Z3_Theatre", "Z3")
for n in ("Corridor_Floor", "Corridor_Walls", "Corridor_Ceiling", "Theatre_Floor", "Theatre_Walls", "Theatre_Ceiling", "Office_Floor", "Office_Walls", "Office_Ceiling", "Lobby_Floor", "Lobby_Walls", "Lobby_Ceiling", "Shaft"): put(n, sub="Rooms", nav="Ceiling" not in n and n != "Shaft")
for x in (12650, 13150): fill(x, 0, 300, 14, 900)
put("LampRing", 14700, 0, 470, 0, 1.0, "Stage", False); light(14700, 0, 455, (1.0, 0.93, 0.84), 330, 1500, "Stage", 1.6, True, 44, source=60)
put(ENV + "BioLab/SM_BioLab_SurgicalChair", 14700, 0, 34, 180, 1.9, "Stage", label="Chair")
for a in (40, 140, 250): t = math.radians(a); put("SurgeryArm", 14700 + 300 * math.cos(t), 300 * math.sin(t), 34, a + 180, 1.0, "Stage", nav=False)
for x, y in ((14560, 200), (14830, -220)): put("DripStand", x, y, 34, x % 360, 1.0, "Stage", nav=False)
for x, y, yaw in ((13800, 850, 20), (13800, -850, -20), (15600, 850, 160), (15600, -850, 200)): put(ENV + "BioLab/SM_BioLab_OperatingTable", x, y, 0, yaw, 1.7, "Theatre", label="Table"); put("DripStand", x + 110, y + 120, 0, yaw, 1.0, "Theatre", nav=False)
for x, y in ((13560, 1150), (13560, -1150), (15860, -1150)): put(ENV + "BioLab/SM_BioLab_GlassTank", x, y, 0, 45, 2.4, "Theatre", label="Tank")
for x in (13900, 15500):
    for y in (-750, 750): fill(x, y, 560, 26, 1500, (0.72, 0.84, 1.0))
for y in (-1230, 1230): light(14700, y, 560, PURPLE, 30, 1300, "Gallery_%d" % y)
for x, y, yaw in ((14250, 2210, 180), (14600, 2210, 180), (15250, 2210, 180), (14060, 1700, -90)): put("Shelf", x, y, 0, yaw, 1.0, "Office")
put(SHARED + "SM_Shared_HackTerminal", 15330, 1800, 0, 180, 1.1, "Office", label="VennTerminal"); put(ENV + "BioLab/SM_BioLab_CoreVault", 15250, 1480, 0, 180, 1.6, "Office", label="Vault"); fill(14450, 1800, 270, 40, 1300, WARM); fill(15100, 1800, 270, 40, 1300, WARM); light(15300, 1800, 200, PURPLE, 6, 420, "VennTerminal")
for x, y, yaw in ((16500, -600, 90), (16500, 600, 90), (17100, -1500, 0), (17100, 1500, 0), (17750, -900, 90), (17750, 900, 90)): put("Marble_Cover", x, y, 0, yaw, 1.0, "Lobby")
for y in (-1700, 1700): put("Statue", 18000, y, 0, 180, 1.2, "Lobby")
for x in (16550, 17650):
    for y in (-1200, 0, 1200): fill(x, y, 640, 60, 2000, (1.0, 0.82, 0.62))
light(17100, 0, 930, WARM, 1400, 1700, "Lobby", 1.4, True, 50); light(18120, 0, 330, WARM, 40, 1100, "LiftDoor", 1.4)
for z in range(1300, 9400, 1350): light(18550, 0, z, PURPLE, 40, 1000, "Shaft_%d" % z, 1.4)
done()
