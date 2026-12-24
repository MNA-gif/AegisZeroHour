# Chapter 4 cutscenes: Vural and Emre in the rotunda, Sterling in the throne room, the ending. Data: /Game/Aegis/Data/Story/DA_Scene_Ch4_*.
# Runs after "play" (needs Boss_Vural, Boss_Sterling, Emre) and setup_ch4_anims.py. Places count from the scene actor, x = towards the throne.
W = begin("scenes")
C, H = "/Game/Aegis/Characters/", "/Game/Aegis/Characters/Story/Ch4/"
SFX, MUS, STORY = "/Game/Aegis/Audio/SFX/", "/Game/Aegis/Audio/Music/", "/Game/Aegis/Data/Story/"
KAELEN, EMRE, VURAL, LANTERN = C + "Player/Valkyrie/SK_Kaelen_Valkyrie", C + "Companions/Emre/SK_Emre", C + "Bosses/Vural/SK_Boss_Vural", C + "Story/Lantern/SK_Lantern"
STERLING, ANGEL, LANTERN_B = C + "Bosses/Sterling/SK_Boss_Sterling", C + "Bosses/Sterling/SK_Boss_Seraphim01", C + "Story/Lantern/SK_Lantern_B"
IDLE, JOG, FALL, DYING = C + "Enemies/Support/Tripo/Idle_Relaxed_Tripo", C + "Enemies/Rusher/Tripo/Jog_Fwd_Tripo", C + "Enemies/Rusher/Tripo/A_Rusher_GloryFall_Back_Tripo", C + "Bosses/Malik/Tripo/A_Malik_Dying"
EV = unreal.AegisSceneEvent; KS, ES, VS = 1.8, 1.72, 1.9                             # heights: Kaelen 1.80, Emre 1.72, Vural 1.90


def an(p): a = L(p if p.startswith("/") else H + p); assert a, p; return a


def ay(p): return 0.0 if not p.startswith("/") or "/Story/" in p else -90.0         # Lyra clips look along +Y, the ones made for the story along +X


def who(id, mesh=None, anim=None, at=(0, 0, 0), yaw=0.0, s=1.0, prop=None, hidden=False, held=None, bone=None, mat=None, turn=None):
    k = dict(id=id, at=V(*at), turn=R(*(turn or (0, yaw, 0))), scale=s, hidden=hidden)
    if mesh: k["mesh"] = L(mesh); assert k["mesh"], mesh
    if prop: k["prop"] = L(prop); assert k["prop"], prop
    if anim: k.update(anim=an(anim), anim_yaw=ay(anim))
    if held: k.update(held_by=held, bone=bone)
    if mat: k["material"] = L(mat)
    return props(unreal.AegisSceneActor(), **k)


def B(at, type, **k): return props(unreal.AegisSceneBeat(), at=at, type=type, **k)
def anim(at, w, a, loop=True): return B(at, EV.ANIM, who=w, anim=an(a), anim_yaw=ay(a), loop=loop)
def move(at, w, to, yaw, sec, soft=True): return B(at, EV.MOVE, who=w, to=V(*to), turn=R(0, yaw, 0), seconds=sec, loop=soft)
def show(at, w): return B(at, EV.SHOW, who=w)
def hide(at, w): return B(at, EV.HIDE, who=w)
def snd(at, name, vol=1.0, pitch=1.0): s = L(name if name.startswith("/") else SFX + name); assert s, name; return B(at, EV.SOUND, sound=s, value=vol, seconds=pitch)
def music(at, name, vol, fade): s = L(MUS + name) if EAL.does_asset_exist(MUS + name) else None; return B(at, EV.MUSIC, sound=s, value=vol, seconds=fade)
def flash(at, to, cd, color, sec=0.2, w=None): return B(at, EV.FLASH, who=w or "", to=V(*to), value=cd, color=unreal.LinearColor(*color), seconds=sec)
def shake(at, cm): return B(at, EV.SHAKE, value=cm)
def shot(at, a, b, la, lb=None, fov=50.0, unrest=1.0, f=3.2): return props(unreal.AegisSceneShot(), at=at, from_=V(*a), to=V(*(b or a)), look_from=V(*la), look_to=V(*(lb or la)), fov=fov, unrest=unrest, fstop=f)
def say(at, sp, text, dur): return props(unreal.AegisSceneLine(), at=at, speaker=sp, text=unreal.Text(text), duration=dur)
def card(at, dur, text, color, size=2.0, y=0.5, blink=False): return props(unreal.AegisSceneCard(), at=at, duration=dur, text=unreal.Text(text), color=unreal.LinearColor(*color), size=size, y=y, blink=blink)


def scene(name, at, ext, trig, cast, beats, shots, lines, cards=(), end=10.0, actor=None, **data):
    p = STORY + "DA_Scene_Ch4_" + name; d = L(p) if EAL.does_asset_exist(p) else None
    if not d: f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", unreal.AegisStorySceneData); d = unreal.AssetToolsHelpers.get_asset_tools().create_asset("DA_Scene_Ch4_" + name, STORY[:-1], unreal.AegisStorySceneData, f)
    props(d, cast=cast, beats=sorted(beats, key=lambda b: b.get_editor_property("at")), shots=shots, lines=lines, cards=list(cards), end=end, **data); EAL.save_loaded_asset(d)
    a = spawn(unreal.AegisStoryScene, *at, 0, "Scene_" + name); a.trigger.set_relative_location(V(*trig), False, False); a.trigger.set_box_extent(V(*ext)); return props(a, data=d, **(actor or {}))


T = SKY + 900; NOWHERE = (0, 0, -3000)
emre, vural, sterling = find("Emre"), find("Boss_Vural"), find("Boss_Sterling"); assert emre and vural and sterling
BLUE, GOLDC, SHOT = (0.25, 0.6, 1.0, 1), (1.0, 0.72, 0.25, 1), (1.0, 0.75, 0.4, 1)

# =============================================================================== 0 · the ride above the clouds: storm, cloud, gold, garden (GDD §21.11)
zone("Z3_Theatre", "Z3"); lift = find("Lift"); assert lift
RIDERS = (("C", (0, 0), 0), ("K", (-75, -80), 180), ("E", (70, 95), 168))


def ride(t, z0, z1, sec, yaw=None, soft=False):
    """cabin and riders from z0 to z1; yaw = both look that way"""
    return [b for w, (x, y), a in RIDERS for b in (move(t, w, (x, y, z0), a if yaw is None or w == "C" else yaw, 0.0), move(t, w, (x, y, z1), a if yaw is None or w == "C" else yaw, sec, soft))]


def on(s, ride_="C", even=False): return props(s, ride=ride_, even=even)
def bolt(at, vol=0.0, pitch=1.0): return [B(at, EV.LIGHTNING)] + ([snd(at + 0.35, "Ch3/SFX_Thunder", vol, pitch)] if vol else [])


WALK = C + "Shared/Loco/Walk_Fwd_Loco"; GX = 390                                       # GX: the garden begins this far from the lift
scene("Ascension", (18550, 0, 0), (120, 220, 160), (0, 0, 100), [
    props(who("C", prop=O + "SM_Ocean_LiftCabin", at=(0, 0, 1150)), light_cd=26.0, light_at=V(0, 0, 320), light_radius=1300.0),
    who("K", KAELEN, IDLE, (-75, -80, 1150), 180, KS), who("E", EMRE, IDLE, (70, 95, 1150), 168, ES)],
    ride(0.0, 1150, 2150, 5.2) + bolt(1.1, 0.7) + bolt(3.6) + ride(5.2, 3900, 5900, 5.4) + bolt(5.7, 1.1, 0.8) + bolt(8.6, 0.8) + ride(10.6, 6300, 9100, 3.6) + bolt(11.5, 1.0, 1.1) + ride(14.2, 9150, 11050, 5.8) + ride(20.0, 10350, 11750, 8.0, None, True) + ride(28.0, 11820, 12000, 2.6, 0, True) +
    [snd(0.0, "SFX_Slam_Hydraulic", 0.7, 0.7), shake(14.6, 3), shake(16.0, 2),
     music(9.0, "MUS_Ch4_Ascension", 0.85, 0.3), snd(30.4, "Ch2/SFX_Door_Open", 0.6, 0.8),
     anim(32.0, "K", "A_Walk_Slow"), move(32.0, "K", (GX - 130, -60, 12000), 0, 0.0), move(32.0, "K", (GX - 130 + 13.2 * 52, -60, 12000), 0, 13.2, False),
     anim(32.0, "E", WALK), move(32.0, "E", (GX - 60, 95, 12000), 0, 0.0), move(32.0, "E", (GX + 640, 95, 12000), 4, 4.6, False), anim(36.6, "E", IDLE), move(36.6, "E", (GX + 650, 95, 12000), 40, 0.9)],
    [on(shot(0, (225, 190, 212), (190, 150, 204), (-150, -40, 122), (-190, -50, 118), 60, 1.0, 0)), shot(5.2, (-4700, -6300, 3500), (-4100, -5600, 5000), (300, 0, 4700), (300, 0, 6500), 44, 3.0, 0),
     props(shot(10.6, (-1150, -640, 7350), (-1150, -640, 7500), (0, 0, 6500), (0, 0, 9300), 62, 2.5, 0), even=True), on(shot(14.2, (-300, -215, 158), (-262, -178, 164), (-60, -52, 150), (-40, -34, 150), 38, 1.6, 2.8)),
     shot(20.0, (-7400, 2200, 11500), (-9700, 3000, 12450), (0, 350, 11420), (400, 1250, 12980), 54, 3.0, 0), on(shot(28.0, (-275, 20, 188), (-215, 12, 178), (500, 0, 118), (500, 0, 136), 64, 0.8, 0)),
     shot(32.0, (GX + 760, -205, 12062), (GX + 700, -190, 12080), (GX - 60, 0, 12130), (GX + 180, -10, 12136), 46, 0.8, 3.2), shot(38.4, (GX + 30, -150, 12190), (GX + 330, 0, 12720), (GX + 900, -20, 12150), (GX + 2100, 0, 12170), 68, 1.0, 0)],
    [], (), 45.6, dict(lift=lift, hide_during=[lift], move_player=True, player_after=V(750, -40, 12100), player_yaw=0.0), key_light=10.0, fade_out=0.6, fade_in=0.8, end_fade=0.7)

# =============================================================================== 1 · rotunda: "Kalkanını… indirdim abi…"
zone("Z5_Gallery", "Z5"); GUN = "/Game/Audio/Sounds/Weapons/Pistol/MSS_Weapons_Pistol_Fire"
body = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, V(29550, -60, SKY), R(0, 0)); bc = body.skeletal_mesh_component; bc.set_skinned_asset_and_update(L(EMRE)); body.set_actor_scale3d(V(ES, ES, ES))
scene("Vural", (29800, 0, SKY), (450, 1300, 400), (-1650, 0, 200), [
    who("K", KAELEN, IDLE, (-760, -90, 0), 0, KS), who("E", EMRE, IDLE, (-620, 130, 0), 0, ES), who("V", VURAL, "A_Stand_Smoke", (500, 0, 0), 180, VS),
    who("Cig", prop=O + "SM_Ocean_Cigarette", held="V", bone="hand_r", at=(5.2, 0.6, 1.6), s=0.55),
    who("Shield", prop=O + "SM_Ocean_Shield_Glass", at=(500, 0, 100), s=1.35, hidden=True),
    who("Card", prop=O + "SM_Ocean_KeyCard", at=(-338, -52, 1.2), turn=(0, 35, 0), s=1.2, hidden=True), who("Tag", prop=O + "SM_Ocean_DogTag", at=(-326, -36, 1.4), turn=(0, 160, 0), s=1.2, hidden=True)],
    [music(0.0, "MUS_Ch4_Tension", 0.7, 2.0),
     hide(17.6, "Cig"), anim(17.6, "V", IDLE),
     anim(19.0, "E", JOG), move(19.0, "E", (375, 10, 0), 0, 1.75, False), show(20.55, "Shield"), flash(20.6, (380, 0, 130), 160, BLUE, 0.5), snd(20.55, "Ch4/SFX_Vural_Shield_Up", 1.0), shake(20.6, 7),
     anim(20.65, "E", C + "Enemies/Rusher/Tripo/A_Rusher_Strike_Tripo", False), hide(21.35, "Shield"), flash(21.35, (420, 0, 130), 420, BLUE, 0.5), snd(21.35, "Ch4/SFX_Vural_Shield_Burst", 1.1), shake(21.35, 12),
     anim(22.3, "V", "A_Choke_Hold"), anim(22.3, "E", "A_Choke_Victim"), move(22.3, "E", (450, 0, 19), 0, 0.0), snd(22.3, "Ch4/SFX_Vural_Grab", 1.0), snd(22.4, "Ch4/VO_Emre_Choke_01", 1.0), snd(25.95, "Ch4/VO_Emre_Choke_02", 1.0),
     music(22.3, "", 0.0, 0.1)] +
    [b for t in (24.4, 25.05, 25.7) for b in (snd(t, GUN, 1.1, 0.75), snd(t + 0.02, "SFX_Gore_FleshHit", 1.0, 0.8), flash(t, (470, -30, 105), 220, SHOT, 0.12), shake(t, 9))] +
    [anim(26.8, "V", C + "Enemies/Rusher/Tripo/A_Rusher_Strike_Tripo", False), anim(26.8, "E", FALL, False), move(26.8, "E", (-120, -40, 12), 0, 0.75), snd(26.85, "Ch4/SFX_Vural_Throw", 1.0), snd(27.45, "Ch4/SFX_Vural_Land", 1.1), shake(27.45, 6),
     anim(28.6, "V", IDLE), anim(28.6, "E", DYING), move(28.6, "E", (-250, -60, 0), 90, 0.0), anim(28.6, "K", "A_Kneel_Hold"), move(28.6, "K", (-250, -170, 0), 90, 0.0),
     snd(28.6, "SFX_Chrono_Heartbeat", 0.8, 0.8), snd(31.5, "SFX_Chrono_Heartbeat", 0.7, 0.7), snd(34.4, "SFX_Chrono_Heartbeat", 0.6, 0.6),
     show(36.2, "Card"), show(36.2, "Tag"), snd(36.3, "SFX_Glory_StockHit", 0.35, 1.6),
     snd(39.8, "SFX_OffScreenWarning", 0.8, 0.8), snd(41.0, "SFX_OffScreenWarning", 0.8, 0.8), flash(39.9, (0, 0, 0), 60, (1, 0.05, 0.02, 1), 3.5, "K"), snd(39.9, "SFX_GlassCannon_Charge", 0.9, 0.6)],
    [shot(0, (-1120, -210, 185), (-1010, -190, 180), (500, 10, 130), fov=42, f=0),
     shot(4.7, (190, -150, 165), (240, -120, 168), (500, 0, 158), fov=40), shot(10.8, (-770, 195, 178), (-735, 185, 174), (500, 0, 120), fov=40, f=0),
     shot(16.2, (330, 60, 105), (350, 50, 108), (500, 0, 168), fov=44), shot(18.9, (-250, -900, 170), (-60, -900, 165), (-250, 40, 95), (300, 0, 95), 50, 2.5, 0),
     shot(20.5, (330, -430, 90), (320, -400, 95), (450, 0, 125), fov=52, unrest=3.0), shot(22.3, (430, -300, 148), (440, -250, 150), (468, 0, 138), fov=46, unrest=1.6),
     shot(24.35, (300, -90, 170), (310, -85, 168), (500, 10, 158), fov=46, unrest=2.5), shot(25.6, (-560, -30, 150), (-580, -40, 152), (-760, -90, 160), fov=36, unrest=1.4),
     shot(26.75, (-520, -420, 60), (-520, -400, 55), (430, -10, 110), (-120, -40, 40), 55, 2.5, 0),
     shot(28.6, (-540, 50, 100), (-490, 25, 92), (-245, -100, 72), (-245, -95, 62), 46, 0.7), shot(32.6, (-345, -20, 66), (-336, -26, 60), (-250, -72, 24), None, 34, 0.6),
     shot(36.2, (-388, -66, 44), (-380, -62, 36), (-331, -44, 1), None, 38, 0.4), shot(39.0, (-250, 10, 80), (-250, -20, 88), (-250, -140, 104), None, 40, 0.5)],
    [say(0.8, "Vural", "Yıllarca sizin gibi idealist aptalların kıçını topladım!", 4.2), say(4.7, "Vural", "Helios bana tek seferde, Aegis'in ömrüm boyunca vereceği maaşın on katını verdi.", 5.9),
     say(10.75, "Vural", "Kerem'in koordinatlarını ben sattım. Sizi her seferinde boş tesislere ben yolladım.", 5.5), say(16.4, "Vural", "Artık ayak bağı olmanızdan bıktım!", 2.5), say(19.1, "Kaelen", "Emre, bekle! Kalkanı var!", 2.2),
     say(29.4, "Emre", "Kalkanını… indirdim abi…", 3.0), say(33.0, "Emre", "Kerem'i kurtar…", 2.6)],
    [card(39.8, 3.0, "UYARI: SINIRLAYICILAR DEVRE DIŞI — OVERDRIVE AKTİF", (1.0, 0.08, 0.05, 1), 2.0, 0.7, True)], 43.0,
    dict(sleeper=vural, hide_during=[body], move_player=True, player_after=V(-420, -200, 100), player_yaw=12.0, emre_dies=True, seen_beyond=2700.0), key_light=9.0)
# Emre stays where he fell: hidden from the start, the end of the scene shows everything in hide_during.
bc.set_update_animation_in_editor(True); bc.override_animation_data(L(DYING), False, False, 0.0, 0.0); tag(body, "Emre_Body", "Story", False); bc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); body.set_editor_property("hidden", True)

# =============================================================================== 2 · throne room: Sterling
zone("Z6_Throne", "Z6"); SEAT = (1580, 0, 158)
seat = eas.spawn_actor_from_class(unreal.SkeletalMeshActor, V(37000 + SEAT[0], 0, T + SEAT[2]), R(0, 180)); sc = seat.skeletal_mesh_component; sc.set_skinned_asset_and_update(L(LANTERN)); seat.set_actor_scale3d(V(KS, KS, KS))
sc.set_update_animation_in_editor(True); sc.override_animation_data(an("A_Throne_Slumped"), True, True, 0.0, 1.0); sc.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION); tag(seat, "LANTERN_Seat", "Story", False)
CABLE = (1590, 0, 226); cable = put("NeckCable", 37000 + CABLE[0], 0, T + CABLE[2], 0, 1.0, "Story", False, half=False, label="LANTERN_Cable")
# Sterling speaks from inside the armour, on his throne in front of the machine; he is the real boss (sleeper_acts), his cues come from AAegisSeraphimRig.
def cue(at, name, sec=1.0): return B(at, EV.CUE, cue=name, seconds=sec)


HEAD = (296, 14, 212)
scene("Sterling", (37000, 0, T), (260, 1900, 400), (-2100, 0, 200), [who("K", KAELEN, IDLE, (-1750, 40, 0), 0, KS)],
    [music(0.0, "MUS_Ch4_Tension", 0.55, 2.0), cue(17.4, "Grab", 1.9), cue(18.9, "Ignite"), cue(20.0, "Rise", 2.4), shake(20.9, 3), shake(22.0, 4), music(22.3, "", 0.0, 0.1), cue(23.0, "Wings", 2.8), shake(23.6, 6), cue(27.2, "Ascend"), shake(27.3, 9), cue(28.6, "Throne", 3.2), shake(28.7, 4), shake(31.4, 8)],
    [shot(0, (-2120, -150, 205), (-1560, -60, 150), (340, 0, 190), None, 36, 0.8, 0), shot(5.2, (-330, -170, 60), (-250, -130, 66), (310, 0, 205), None, 48, 0.7, 0), shot(8.2, (30, -170, 208), (70, -122, 212), HEAD, None, 32, 0.5, 3.0),
     shot(13.6, (560, -640, 420), (980, -470, 380), (1500, 0, 170), (1580, 0, 220), 46, 0.8, 0), shot(17.2, (-10, -330, 190), (20, -300, 196), (270, -10, 160), (270, -10, 190), 52, 0.7, 0), shot(20.0, (-150, 60, 30), (-250, 80, 26), (300, 0, 190), (260, 0, 235), 60, 1.0, 0),
     shot(22.9, (-330, -120, 60), (-560, -200, 40), (290, 0, 230), (290, 0, 270), 62, 1.2, 0), shot(27.1, (-520, 330, 30), (-760, 420, 60), (280, 0, 280), (280, 0, 640), 66, 2.2, 0), shot(30.0, (-900, -1500, 320), (-1080, -1320, 300), (330, 0, 520), (330, 0, 560), 60, 2.0, 0)],
    [say(1.2, "Sterling", "Kaelen Yılmaz. MK-IX. Ne kadar zarif bir makine. Ne kadar… veri dolu.", 6.2), say(8.4, "Sterling", "Bu tahtı ben inşa etmedim, Kaelen. Ben yalnızca oturmayı bekledim.", 5.0),
     say(13.9, "Sterling", "İnsanlık zayıf. Biz onlara kusursuz bir itaat ve evrim sunuyoruz. Arkadaşının zihni yeni dünyanın temel taşı olacak!", 8.0)],
    (), 33.0, dict(sleeper=sterling, sleeper_acts=True, sleeper_seat=unreal.Transform(V(314, 0, 179), R(0, 180), V(1, 1, 1)), seen_beyond=0.0), key_light=7.0)

# =============================================================================== 3 · the ending
KP, LP, KY, SIDE = (1270, 20, 0), (1270, -28, 0), -12, 36     # 48 apart: far enough that the bodies do not go into each other
X0, V0 = 3490.0, 52.0; walk = lambda t: X0 + (t - 31.0) * V0   # the walk on the terrace, cm / s
exit_ = spawn(unreal.AegisChapterExit, 41900, 0, T + 500, 0, "ChapterExit"); exit_.set_editor_property("locked", True); exit_.trigger.set_box_extent(V(5, 5, 5))
KES = "/Game/Aegis/Vehicles/Kestrel/SM_Kestrel_"
heli = [put(KES + "Body", 42150, 0, T + 8, 180, 1.0, "Terrace", True, half=True, label="Kestrel")]
heli += [put(KES + n, 42150, 0, T + 8, 180, 1.0, "Terrace", False, half=True, label="Kestrel_" + n) for n in ("MainRotor", "TailFan")]      # the parts share the pivot of the body
scene("Ending", (37000, 0, T), (4300, 2700, 1300), (0, 0, 300), [
    who("K", KAELEN, "A_Walk_Slow", (740, 0, 0), 0, KS), who("L", LANTERN, "A_Throne_Slumped", SEAT, 180, KS), who("LB", LANTERN_B, "A_Carry_Face_L", (walk(47.5), SIDE, 0), 0, KS, hidden=True),
    who("Wire", prop=O + "SM_Ocean_NeckCable", at=CABLE), who("Tag", prop=O + "SM_Ocean_DogTag", at=(1233, 37, 128), turn=(-90, 150, 0), s=1.5, hidden=True)],
    [move(0, "K", (1030, 0, 0), 0, 4.2, False), music(0.0, "", 0.0, 0.1),
     anim(4.4, "K", "A_Cable_Pull", False), move(4.4, "K", (1452, 0, 92), 0, 0.0),
     flash(5.7, (1540, 0, 235), 130, GOLDC, 0.35), snd(5.7, "Ch2/SFX_Laser_Off", 1.0, 0.8), shake(5.7, 4), flash(7.7, (1540, 0, 235), 240, GOLDC, 0.6), snd(7.7, "SFX_Break_Metal", 0.8, 1.1), snd(7.7, "Ch2/SFX_Laser_Off", 1.0, 0.6), shake(7.7, 7), hide(7.75, "Wire"), anim(7.9, "L", "A_Throne_Wake", False),
     anim(10.6, "K", "A_Carry_Stand_K"), anim(10.6, "L", "A_Carry_Stand_L"), move(10.6, "K", KP, 180, 0.0), move(10.6, "L", LP, 180, 0.0), snd(10.7, "SFX_Glory_StockHit", 0.4, 0.6), music(11.0, "MUS_Ch4_Finale", 0.8, 0.6),
     anim(14.8, "L", "A_Carry_Ask_L", False), show(20.4, "Tag"),
     anim(31.0, "K", "A_Carry_Walk_K"), anim(31.0, "L", "A_Carry_Walk_L"), move(31.0, "K", (walk(31), KY, 0), 0, 0.0), move(31.0, "L", (walk(31), SIDE, 0), 0, 0.0), hide(31.0, "Tag"),
     move(31.05, "K", (walk(56), KY, 0), 0, 25.0, False), move(31.05, "L", (walk(56), SIDE, 0), 0, 25.0, False),
     hide(47.5, "L"), show(47.5, "LB"), move(47.5, "K", (walk(47.5), KY - 10, 0), 0, 0.0), move(47.52, "K", (walk(56), KY - 10, 0), 0, 8.48, False),      # close-ups: his armour stays out of the sleeve
      move(47.5, "LB", (walk(56), SIDE, 0), 0, 8.5, False),
     flash(49.6, (-6, 10, 74), 130, GOLDC, 0.09, "LB")],
    [shot(0, (420, -170, 210), (560, -140, 200), (1100, 0, 130), (1500, 0, 190), 48, 1.0, 0), shot(4.4, (1425, 135, 232), (1432, 122, 236), (1530, 0, 222), None, 56, 1.2, 2.8), shot(8.4, (1440, -120, 235), (1455, -95, 238), (1575, 0, 240), None, 44, 0.8),
     shot(10.6, (980, -60, 120), (1010, -50, 130), (1270, 0, 125), None, 46, 0.8), shot(14.8, (1120, -52, 150), (1135, -50, 152), (1270, -26, 148), None, 38, 0.6), shot(20.4, (1178, 68, 143), (1194, 59, 137), (1235, 34, 129), None, 36, 0.4),
     shot(25.4, (1070, 40, 158), (1085, 36, 158), (1270, 4, 146), None, 40, 0.6), shot(31.0, (3190, -90, 175), (3400, -70, 190), (4300, 20, 150), (4900, 20, 150), 52, 0.8, 0),
     shot(41.0, (walk(41) + 250, 54, 150), (walk(47.5) + 190, 44, 150), (walk(41), 12, 142), (walk(47.5), 12, 142), 42, 0.7), shot(47.5, (walk(47.5) + 150, 60, 152), (walk(50.4) + 92, 50, 152), (walk(47.5), 38, 150), (walk(50.4), 38, 150), 34, 0.4, 2.4),
     shot(50.4, (walk(50.4) + 92, 50, 148), (walk(54.2) + 80, 48, 147), (walk(50.4) + 8, 46, 145), (walk(54.2) + 8, 46, 144), 28, 0.2, 4.0)],
    [say(15.8, "Kerem", "Emre… o nerede?", 3.0), say(25.6, "Kaelen", "O görevini yaptı kardeşim. Hadi eve dönelim.", 4.2), say(50.8, "Kerem", "[alçak sesle güler]", 3.2)],
    (), 54.2, dict(wait_for_dead=sterling, wait_after=2.0, hide_during=[seat, cable], credits=True), end_fade=0.0, key_light=8.0)
done()
