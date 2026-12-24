# Chapter 4: player, companion, enemies, arenas, doors, bosses, lift, loot, talks. Runs after "low", "high" and "world".
W = begin("play")
E4, E5, BOSS = "/Game/Aegis/Characters/Enemies/Ch4_BioOps/", "/Game/Aegis/Characters/Enemies/Ch5_Elite/", "/Game/Aegis/Characters/Bosses/"
MUT, BOMB, PROTO, NANO = (cls(E4 + "%s/BP_Enemy_%s" % (n, n)) for n in ("AdrenalineMutant", "ArcBomber", "FaultyPrototype", "NanoRepairDrone"))
RELAY, LEG, KNIGHT, SOLAR = (cls(E5 + "%s/BP_Enemy_%s" % (n, n)) for n in ("AngelRelay", "GoldenLegionnaire", "SeraphimKnight", "SolarGunner"))
PTS = {PROTO: 8, KNIGHT: 8, NANO: 3, RELAY: 3, BOMB: 3, SOLAR: 3}
DA_DECK = arena_data("DA_Arena_Ch4_Deck", [([MUT, MUT, MUT], 6), ([BOMB, MUT, MUT], 7)], PTS, 6)
DA_BRIDGE = arena_data("DA_Arena_Ch4_Bridges", [([MUT, MUT, BOMB], 7), ([NANO, MUT, MUT, BOMB], 9), ([MUT, MUT, MUT, BOMB], 9)], PTS, 6)
DA_PLANT = arena_data("DA_Arena_Ch4_Plant", [([MUT, MUT, BOMB, NANO], 9), ([BOMB, BOMB, MUT, MUT, MUT], 10), ([NANO, MUT, MUT, BOMB, MUT], 10), ([PROTO, MUT, MUT, NANO], 12)], PTS, 7)
DA_GALLERY = arena_data("DA_Arena_Ch4_Gallery", [([LEG, LEG, SOLAR], 7), ([RELAY, LEG, LEG, SOLAR], 9), ([KNIGHT, LEG, LEG], 12)], PTS, 6)

# =============================================================================== Z1 · platform (3 min)
zone("Z1_Platform", "Z1"); D = -1300.0
spawn(unreal.PlayerStart, -8450, 0, D + 100, 0, "PlayerStart"); checkpoint(-8350, 0, D, 1)
pickup(-8450, 0, D + 100, "Vektor", MODE.START_KIT, "Vektor_StartKit")
emre = spawn(cls("/Game/Aegis/Characters/Companions/Emre/BP_Emre"), -8300, 260, D + 110, -20, "Emre")
emre.set_editor_property("own_chatter", ["Midem hâlâ teknede abi.", "Bu dalgalar normal mi? Normal değil mi? Tamam, sormadım say.", "Tüpün içindeki bana baktı. Yemin ederim baktı.", "Annem 'denize açılma' derdi. Haklıymış.",
                                         "Vektor'u bana doğrultma abi, lütfen.", "Kerem Bey'i bulunca ilk işim ona bir çay ısmarlamak."])
spawn(unreal.AegisWorkbench, -8050, -470, D, 90, "Workbench_T3")
stash(-7950, 420, D + 4, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "Dock"); stash(-2380, 1850, 4, RES.NANO_ALLOY, 1, ROUTE.STORM, "CraneFoot"); stash(1300, -1900, 4, RES.BIO_POLYMER, 1, ROUTE.SHADOW, "DeckVent")
story(-8450, 0, D + 200, (500, 700, 300), [
    ("Vural", "Son durak burası. Kerem alt kattaki ameliyathanede. Girin, alın ve çıkın. Fazla etrafa bakınmayın.", 3.0, 6.0),
    ("Emre", "'Fazla etrafa bakınmayın' ne demek? Abi, bu adamla ilgili bir şeyler…", 1.2, 4.0),
    ("Kaelen", "Biliyorum.", 0.4, 1.6), ("Emre", "…Biliyor musun?", 0.5, 2.0), ("Kaelen", "Önce Kerem.", 0.4, 2.0)], "Briefing", on_start=True)
SPD = [(-2600, 1000, 0), (-2400, -1100, 0), (-900, 0, 0), (1500, 900, 0), (1500, -900, 0), (600, 0, 0)]
arena(DA_DECK, (-4950, 0, 200), (300, 2100, 500), SPD, "Deck")
g = enemy(MUT, -5000, -300, 0, 180, "DeckGuard"); patrol([(-5000, -900, 0), (-5000, 500, 0)], g, False, "DeckPatrol")
checkpoint(-5700, 0, 0, 2)
story(-6000, 0, 200, (300, 900, 400), [("Emre", "Tabelaya bak abi. 'İnsanlık İçin Gelecek.' Bu gelecekte ben yokum, teşekkürler.", 0.6, 4.5)], "Sign")
story(-4700, 0, 200, (200, 2100, 400), [("Valkyrie", "Vektor çekirdeği yüklü. Yerçekimi dalgası hedefleri iter. Korkuluklar zayıf.", 1.2, 4.0), ("Emre", "Yani… denize mi atacağız adamları? Olur. Güzel plan.", 0.4, 3.5)], "VektorLesson")
for x, y, l in ((-5450, 700, LOOT.AMMO_UNIVERSAL), (-3300, -1200, LOOT.AMMO_UNIVERSAL), (-400, 900, LOOT.AMMO_UNIVERSAL), (1500, 450, LOOT.BIO_GEL_LARGE)): supply(x, y, 0, l, 60.0, "Deck_%d" % x, 5000.0)
sound("Ch3/SFX_Sea_Storm_Loop", -8200, 0, D, "SeaDock", 0.8, 1500, 5000); sound("Ch3/SFX_Sea_Storm_Loop", -1500, 0, -900, "SeaDeck", 0.55, 2500, 4500)

# =============================================================================== Z2 · laboratory (5 min)
zone("Z2_Laboratory", "Z2")
checkpoint(2300, 0, 0, 3)
story(2500, 0, 200, (300, 700, 300), [("Emre", "Bağış kutusu koymuşlar. Kapıya. Bağış kutusu.", 1.0, 3.5), ("Kaelen", "Yürü.", 0.5, 1.4)], "Reception")
SPB = [(5800, -1250, 0), (5800, 1250, 0), (5600, 200, 0), (7700, -1500, 0), (7700, 1500, 0), (7750, 300, 0)]
arena(DA_BRIDGE, (3950, 0, 200), (120, 1700, 500), SPB, "Bridges")
story(3700, 0, 200, (260, 1500, 400), [("Emre", "Tüplerin içinde… insan mı bunlar abi?", 1.0, 3.0), ("Emre", "Altımız deniz. Cama basıyorum ve altımız deniz.", 2.0, 3.5)], "Bridges")
stash(3560, -1760, 4, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "BridgeTank"); stash(5500, 1330, 4, RES.BIO_POLYMER, 1, ROUTE.STORM, "BridgeIsland")
for x, y, l in ((3700, 620, LOOT.AMMO_UNIVERSAL), (5700, -620, LOOT.AMMO_UNIVERSAL), (6100, 1250, LOOT.BIO_GEL_LARGE), (7800, 600, LOOT.AMMO_UNIVERSAL)): supply(x, y, 0, l, 45.0, "Bridge_%d" % x, 4500.0)
# --- the line: one big arena, doors shut
checkpoint(8250, 0, 0, 4)
d_in, d_out = door(8000, 0, 0, 440, 340, "PlantDoor_West", True), door(12400, 0, 0, 440, 340, "PlantDoor_East", False)
SPP = [(11900, -1500, 0), (11900, 1200, 0), (10200, -1500, 0), (10300, 1200, 0), (9000, 1850, 400), (11300, 1850, 400), (12100, 0, 0)]
plant = arena(DA_PLANT, (8950, 0, 200), (160, 2150, 700), SPP, "Plant", [d_in, d_out])
story(8500, 0, 200, (350, 1500, 500), [("Emre", "Burası fabrika. İnsan fabrikası.", 0.8, 3.0), ("Valkyrie", "Nöral montaj hattı. Kapılar kilitleniyor.", 1.2, 3.0)], "Plant")
stash(10200, 2030, 404, RES.NANO_ALLOY, 1, ROUTE.STORM, "Mezzanine"); stash(8300, -2050, 4, RES.BIO_POLYMER, 1, ROUTE.EXPLORATION, "PlantCorner")
for x, y, z, l in ((8450, 1500, 0, LOOT.AMMO_UNIVERSAL), (10000, -1300, 0, LOOT.AMMO_UNIVERSAL), (12000, 1500, 0, LOOT.AMMO_UNIVERSAL), (10500, 1800, 400, LOOT.BIO_GEL_LARGE), (11900, -1200, 0, LOOT.BIO_GEL_LARGE)): supply(x, y, z, l, 35.0, "Plant_%d_%d" % (x, y), 4500.0)
sound("Ch2/SFX_Machine_Hum", 10200, 0, 300, "Plant", 0.8, 900, 2600)

# =============================================================================== Z3 · office, theatre, twins, lift (4 min)
zone("Z3_Theatre", "Z3")
checkpoint(12650, 0, 0, 5)
for x, y, l in ((12750, -230, LOOT.AMMO_UNIVERSAL), (12900, 230, LOOT.BIO_GEL_LARGE), (13150, -230, LOOT.AMMO_UNIVERSAL)): supply(x, y, 0, l, 0.0, "Corridor_%d" % x, 1500.0)
t_in, t_out = door(13400, 0, 0, 440, 340, "TheatreDoor_West", True), door(16000, 0, 0, 440, 340, "TheatreDoor_East", False)
chair = story(14550, 0, 120, (330, 330, 220), [
    ("Valkyrie", "YÜZEY SICAKLIĞI: 36,1°C", 1.2, 3.5), ("Emre", "Daha yeni kalkmış abi. Dakikalar önce.", 0.6, 3.0),
    ("Valkyrie", "KAYIŞLAR: AÇIK  //  BİLİNÇ: TAM", 0.8, 3.0), ("Emre", "Asansör çalışıyor. Yukarı çıkarmışlar. Dur… burada bir kayıt cihazı var.", 0.6, 4.0),
    ("Vural", "[Kayıt] Kaelen'i okyanus platformuna çektim. İşini orada bitirin.", 1.4, 4.5), ("Emre", "Bu… bu komutanın sesi.", 1.2, 2.4)], "EmptyChair")
kastor = spawn(cls(BOSS + "Kastor/BP_Boss_Kastor"), 15550, -520, 95, 180, "Boss_Kastor"); polluks = spawn(cls(BOSS + "Polluks/BP_Boss_Polluks"), 15650, 520, 95, 180, "Boss_Polluks")
arc = pickup(14700, 700, 110, "ARC9", MODE.LOCKED, "ARC9", "Emre", "ARC-9! Bunu gazetede bile okumamıştım abi. Islak zeminde dikkat et, zincirleme çarpıyor!")
light(14700, 700, 260, PURPLE, 40, 700, "ARC9", 1.4)
gate = props(spawn(unreal.AegisBossGate, 14700, 0, 60, 0, "BossGate_Twins"), bosses=[kastor, polluks], entry=[t_in], exit=[t_out], reward=arc, ambush_after=chair)
story(15150, 1800, 120, (260, 320, 220), [("Terminal", "Prosedür tamamlandı. Tahliye onaylandı. Teşekkürler, Aurelia.", 0.4, 4.0), ("Terminal", "GÖNDEREN: —", 0.0, 2.2), ("Emre", "Kendi adamlarını bile öldürüyorlar… Bunlar insan değil abi.", 0.8, 3.5)], "VennTerminal")
stash(14150, 2080, 4, RES.BIO_POLYMER, 1, ROUTE.EXPLORATION, "VennOffice"); stash(13550, -900, 4, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "Theatre")
for k, (x, y) in enumerate(((13700, 480), (13700, -480), (15700, 700), (15700, -700))): supply(x, y, 0, LOOT.BIO_GEL_LARGE if k == 1 else LOOT.AMMO_UNIVERSAL, 26.0, "Theatre_%d" % k, 2600.0)
checkpoint(16300, 0, 0, 6)
story(16800, 0, 200, (300, 1500, 400), [
    ("Emre", "Bize ihanet etti! Bunca zaman dostumuzu kurtarmamızı engelledi, bizi ölüme yolladı!", 0.8, 5.0), ("Emre", "Abi, o adam benim… ben ona inanmıştım!", 0.4, 3.2),
    ("Kaelen", "Sakin ol evlat. Duygularına yenilirsen ölürsün.", 1.0, 3.6), ("Emre", "Sen nasıl bu kadar sakin olabiliyorsun?", 0.8, 3.0), ("Kaelen", "Olmuyorum.", 1.2, 1.8),
    ("Kaelen", "Yukarı çıkıp ikisinin de hesabını keseceğiz.", 1.4, 3.4)], "EmreAnger")
lift = spawn(unreal.AegisElevator, 18550, 0, 0, 0, "Lift"); props(lift, cabin_mesh=L(O + "SM_Ocean_LiftCabin"), size=V(600, 600, 40), travel=-12000.0, ride_seconds=22.0, start_delay=1.5); gate.set_editor_property("lift", lift)
stash(17950, 1650, 4, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "LiftHall"); stash(16200, -1850, 4, RES.BIO_POLYMER, 1, ROUTE.EXPLORATION, "LiftHall_B")
for x, y, l in ((17300, 1650, LOOT.AMMO_UNIVERSAL), (17300, -1650, LOOT.AMMO_UNIVERSAL), (17900, -1200, LOOT.BIO_GEL_LARGE)): supply(x, y, 0, l, 0.0, "LiftHall_%d_%d" % (x, y), 2500.0)

# =============================================================================== Z4 · garden (2 min, no fight)
zone("Z4_Garden", "Z4"); Z = SKY; T = SKY + 900
checkpoint(19300, 0, Z, 7)
# workbench before the first bosses: Tools/Env/add_boss_benches.py
story(19400, 0, Z + 200, (300, 900, 400), [("Emre", "Güneş… Fırtınanın üstüne bahçe yapmışlar. Aşağıda insan kesip burada gül yetiştirmişler.", 1.0, 5.0)], "Garden")
story(20600, 0, Z + 200, (260, 1400, 400), [
    ("Emre", "Abi, annem bu işe girdiğimde çok ağladı. 'Kahraman olma, sağ dön yeter' dedi.", 0.8, 5.0), ("Emre", "Kerem Bey'i kurtarınca onu yemeğe götüreceğim. Sen de gel.", 0.8, 4.0),
    ("Emre", "Ama kaskı çıkarman lazım, annem kasklı adamla yemek yemez.", 0.4, 3.8), ("Kaelen", "Gelirim.", 1.6, 2.0)], "GardenBench")
stash(20350, -1350, Z + 24, RES.NANO_ALLOY, 1, ROUTE.EXPLORATION, "Garden_A"); stash(22050, 1300, Z + 24, RES.BIO_POLYMER, 1, ROUTE.EXPLORATION, "Garden_B"); stash(21300, 430, Z + 4, RES.NANO_ALLOY, 2, ROUTE.EXPLORATION, "Garden_C")
for x, y, l in ((19500, -260, LOOT.AMMO_UNIVERSAL), (22000, 260, LOOT.AMMO_UNIVERSAL), (22000, -260, LOOT.BIO_GEL_LARGE)): supply(x, y, Z, l, 0.0, "Garden_%d_%d" % (x, y), 2500.0)

# =============================================================================== Z5 · marble gallery: guards, then Vural in the rotunda
zone("Z5_Gallery", "Z5")
checkpoint(22750, 0, Z, 8)
g_in, g_out = door(22400, 0, Z, 480, 440, "GalleryDoor_West", True, gold=True), door(27400, 0, Z, 600, 560, "GalleryDoor_East", False, gold=True)
arena(DA_GALLERY, (23700, 0, Z + 200), (150, 1150, 500), [(26900, -800, Z), (26900, 800, Z), (26200, 0, Z), (25200, 850, Z), (25200, -850, Z)], "Gallery", [g_in, g_out])
story(23000, 0, Z + 200, (200, 1100, 400), [("Vural", "Buraya kadar gelebildin demek Kaelen. Aferin. Ama kaçış helikopterini iptal ettim.", 0.6, 4.8), ("Emre", "Seni bulacağım.", 0.4, 2.0), ("Vural", "Çaylak. Sen hâlâ burada mısın?", 0.5, 2.6)], "VuralRadio")
for x, y, l in ((23000, 850, LOOT.AMMO_UNIVERSAL), (24500, -900, LOOT.AMMO_UNIVERSAL), (25900, 900, LOOT.AMMO_UNIVERSAL), (24300, 900, LOOT.BIO_GEL_LARGE), (27100, -900, LOOT.BIO_GEL_LARGE)): supply(x, y, Z, l, 40.0, "Gallery_%d" % x, 3500.0)
checkpoint(27100, 0, Z, 9, boss=True)
r_in, r_out = door(27480, 0, Z, 600, 560, "RotundaDoor_West", True, gold=True), door(32180, 0, Z, 600, 560, "RotundaDoor_East", False, gold=True)
vural = spawn(cls(BOSS + "Vural/BP_Boss_Vural"), 30300, 0, Z + 95, 180, "Boss_Vural")
props(spawn(unreal.AegisBossGate, 29800, 0, Z + 60, 0, "BossGate_Vural"), bosses=[vural], entry=[r_in], exit=[r_out])
for k in range(8):
    a = math.radians(k * 45 + 10); supply(29800 + 1900 * math.cos(a), 1900 * math.sin(a), Z, LOOT.BIO_GEL_LARGE if k % 4 == 1 else LOOT.AMMO_UNIVERSAL, 38.0 if k % 4 == 1 else 24.0, "Rotunda_%d" % k, 4000.0)

# =============================================================================== Z6 · throne room, terrace
zone("Z6_Throne", "Z6")
checkpoint(32500, 0, Z, 10); checkpoint(34350, 0, T, 11, boss=True)
story(32700, 0, Z + 250, (200, 400, 400), [("Valkyrie", "Sınırlayıcılar yeniden çevrimiçi.", 0.8, 3.0)], "Limiters")
t_in = door(34000, 0, T, 660, 640, "ThroneDoor_West", True, gold=True); t_out = door(39420, 0, T, 640, 620, "ThroneDoor_East", False, gold=True)
sterling = spawn(cls(BOSS + "Sterling/BP_Boss_Sterling"), 37340 - 26, 0, T + 133 + 46, 180, "Boss_Sterling")
props(spawn(unreal.AegisBossGate, 36500, 0, T + 60, 0, "BossGate_Sterling"), bosses=[sterling], entry=[t_in], exit=[t_out])
for k, (x, y) in enumerate(((34600, 1900), (34600, -1900), (36000, 2050), (36000, -2050), (37400, 2050), (37400, -2050), (38800, 1900), (38800, -1900))): supply(x, y, T, LOOT.BIO_GEL_LARGE if k in (2, 5) else LOOT.AMMO_UNIVERSAL, 36.0 if k in (2, 5) else 22.0, "Throne_%d" % k, 5000.0)
done()
