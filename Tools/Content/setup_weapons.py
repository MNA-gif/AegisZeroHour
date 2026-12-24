"""GDD §21.3 / §21.4 (Karahan 23.12.2026) - our own five weapons and the armoured first-person arms: imports the parts (Tools/Content/Models/Weapons
build_<weapon>.py and Models/Arms/build_fp_arms.py write them to Saved/Models), material instances from palettes.json, and fills DA_Weapon_* and DA_FPRig:
moving parts, holds, sights, muzzles, hand spots. Moves (reload, inspect) are in fp_weapon_moves.py.
Steps in WEAPONS_STEPS: "import", "arms", "data", "moves", "input". Safe to run again; run on the test map, never in PIE."""
import unreal, json, math
HS_ONLY = False
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/setup_hard_surface.py", encoding="utf-8").read())
STEPS = globals().get("WEAPONS_STEPS") or ("import", "arms", "data", "moves", "input")
ONLY = globals().get("WEAPONS_ONLY")
SRC = ROOT + "Saved/Models/"
V, Rt, T = unreal.Vector, unreal.Rotator, unreal.Transform
ML = unreal.MathLibrary
PAL = json.load(open(ROOT + "Tools/Content/Models/Weapons/palettes.json"))
hs, dot = unreal.load_asset(HS + "/M_HardSurface"), unreal.load_asset(HS + "/M_RedDot")
SM = {"Breacher": "Body Pump Bolt Flap Shell World", "Wraith": "Body Bolt Mag Trigger World", "Kodiak": "Body Muzzle Bolt Mag Trigger World", "Vektor": "Body Ring Jaw Mag Trigger World", "ARC9": "Body Ring Claw Battery Trigger World"}
DOTS = {"Breacher": ((1, .10, .03, 1), dict(Size=.0045, Ring=1)), "Wraith": ((.25, 1, .25, 1), dict(Size=.0036)), "Kodiak": ((1, .05, .02, 1), dict(Size=.0036)), "Vektor": ((.45, .35, 1, 1), dict(Size=.0036, Ring=.8)), "ARC9": ((.15, .75, 1, 1), dict(Size=.0045, Ring=.8))}
folder = lambda w: "/Game/Aegis/Weapons/" + w
part = lambda w, p: unreal.load_asset(folder(w) + "/SM_%s_%s" % (w, p))
GLOW = {"Wraith": 5.0, "Breacher": 7.0, "Kodiak": 6.0, "Vektor": 7.0, "ARC9": 8.0}


def imports():
    for w, parts in SM.items():
        if ONLY and w not in ONLY: continue
        over = {k: v + [None, None][:0] for k, v in PAL[w].items()}
        g = over["Glow"]; over["Glow"] = [g[0], g[1], g[2], g[0], GLOW[w]]
        col, sc = DOTS[w]; mats = hs_set(folder(w), w, hs, over, (dot, sc, dict(Color=col)))
        for p in parts.split(): mesh(folder(w), "SM_%s_%s" % (w, p), SRC + "SM_%s_%s.fbx" % (w, p), mats)
        if w == "Breacher": mesh(folder(w), "SM_Breacher_Trigger", SRC + "SM_Wpn_Trigger.fbx", mats)


ARMD = "/Game/Aegis/Characters/FPArms"
BONES = ["%s_0%d" % (f, i) for f in ("thumb", "index", "middle", "ring", "pinky") for i in (1, 2, 3)] + ["hand", "lowerarm_twist_01", "lowerarm", "upperarm"]


def arms():
    mats = hs_set(ARMD, "FPArm", hs, {"Shell": ((0.034, 0.038, 0.046), .35, .40), "Panel": ((0.135, 0.150, 0.172), .35, .40), "Glow": ((0.05, 0.55, 1.0), 0, .4, (0.05, 0.55, 1.0), 5.0)})
    L = []
    for b in BONES:
        p = unreal.AegisArmPart(); p.set_editor_property("bone", b); p.set_editor_property("mesh", mesh(ARMD, "SM_FPArm_" + b, SRC + "SM_FPArm_%s_r.fbx" % b, mats)); L.append(p)
    p = unreal.AegisArmPart(); p.set_editor_property("bone", "upperarm"); p.set_editor_property("mesh", mesh(ARMD, "SM_FPArm_shoulder", SRC + "SM_FPArm_shoulder_r.fbx", mats)); L.append(p)
    r = unreal.load_asset("/Game/Aegis/Data/DA_FPRig")
    r.set_editor_property("arm_parts", L); r.set_editor_property("free_arms", True); r.set_editor_property("thumb_fold", [V(0, -30, -22), V(0, 0, -38), V(0, 0, -42)]); r.set_editor_property("left_arm_root", V(40, -10, -60))
    r.set_editor_property("hidden_material_slots", ["M00_upperbody", "M01_lowerbody", "M02_guns", "M03_facemask", "M04_arms"])
    print("FPRIG", EAL.save_loaded_asset(r))


# ---------------------------------------------------------------- holds
AX = lambda x, y, z: ML.make_rotation_from_axes(V(*x), V(*y), V(*z))
R_ROT = AX((-0.12035094067088892, -0.9617199529150019, -0.24619176112290564), (0.9716939893673976, -0.06333695565409236, -0.22759442233003535), (0.20328906047031425, -0.2666142573337691, 0.9421201598944052))
L_ROT = AX((-0.8534693791477972, 0.516825483189865, 0.06694354922349041), (0.362370577562969, 0.680851795720997, -0.6364969731115572), (-0.37453649137801737, -0.518972303874741, -0.7683685082284342))
RIGHT = T(V(-4.81, -25.5, -8.86), R_ROT, V(1, 1, 1))


def left(off=(0, 0, 0), roll=35.0):
    """support hand under the handguard, turned about the barrel so that thumb and back of the hand are seen"""
    a = Rt(pitch=-roll, yaw=0, roll=0); p = ML.greater_greater_vector_rotator(V(8.816, 13.009, -0.603) - V(0, 0, 1), a) + V(0, 0, 1) + V(*off)
    return T(p, ML.compose_rotators(L_ROT, a), V(1, 1, 1))


def P(mesh_, at=(0, 0, 0), drive="SHOT", turn0=(0, 0, 0), scale=(1, 1, 1), **k):
    p = unreal.AegisWeaponPart(); p.set_editor_property("mesh", mesh_); p.set_editor_property("rest", T(V(*at), Rt(pitch=turn0[0], yaw=turn0[1], roll=turn0[2]), V(*scale))); p.set_editor_property("drive", getattr(unreal.AegisPartDrive, drive))
    if "turn" in k: t = k.pop("turn"); p.set_editor_property("turn", Rt(pitch=t[0], yaw=t[1], roll=t[2]))
    if "travel" in k: p.set_editor_property("travel", V(*k.pop("travel")))
    for a, b in k.items(): p.set_editor_property(a, b)
    return p


def trig(w, z): return P(part(w, "Trigger"), (0, -8.8, z), "TRIGGER", turn=(0, 0, -14))


# view: offset, (pitch, yaw, roll); sight (y, z); muzzle (y, z); magazine hand offset from the old grip
HOLD = {
    "Wraith": dict(view=(55, 12.5, -14.6), sight=(-7.5, 10.395), eye=27, muzzle=(40.6, 4.6), left=(0, 0, 0), mag=("Mag", 4.0), zoom=1.3, strip=(2.75, 2, 3.5), kick=(2.2, 2.0)),
    "Breacher": dict(view=(53, 13.5, -15.3), rot=(6, -97, -1), sight=(-8.0, 11.48), eye=28, muzzle=(50.4, 5.0), left=(0, 4, 0), mag=("Shell", 0), zoom=1.2, strip=(2.6, -1, 3.5), kick=(11.0, 11.0)),
    "Kodiak": dict(view=(52, 13.8, -15.2), rot=(6, -97, -1), sight=(-8.5, 11.71), eye=29, muzzle=(56.4, 4.4), left=(0, 7, -1.5), mag=("Mag", 7.6), zoom=1.8, strip=(2.9, 4, 4.5), kick=(3.0, 3.0)),
    "Vektor": dict(view=(52, 13.2, -15.2), rot=(6, -97, -1), sight=(-6.5, 11.75), eye=27, muzzle=(48.5, 4.4), left=(0, 6, .4), mag=("Mag", 5.5), zoom=1.25, strip=(2.9, 9, 2.0), kick=(1.6, 1.8)),
    "ARC9": dict(view=(53, 13.8, -15.8), rot=(6, -97, -1), sight=(-8.0, 13.36), eye=28, muzzle=(50.5, 3.6), left=(0, 7, -3.4), mag=("Battery", 4.5), zoom=1.25, strip=(3.6, -4, 2.5), kick=(2.6, 2.8)),
}


def parts(w):
    m = lambda n: part(w, n)
    if w == "Breacher":
        return [P(m("Pump"), travel=(0, -9.0, 0), delay=.10, out_time=.085, hold_time=.02, back_time=.12, move_driven=True, hand_follows=True), P(m("Bolt"), travel=(0, -6.0, 0), delay=.10, out_time=.085, hold_time=.02, back_time=.12, move_driven=True, hold_on_empty=False),
                P(m("Flap"), (2.3, -12.0, 2.45), "HEAT", turn=(-62, 0, 0)), P(m("Flap"), (-2.3, -12.0, 2.45), "HEAT", scale=(-1, 1, 1), turn=(62, 0, 0)), trig(w, -.7)]
    if w == "Wraith": return [P(m("Bolt"), travel=(0, -5.5, 0), out_time=.016, hold_time=0, back_time=.045, hold_on_empty=True, move_driven=True), trig(w, -.5)]
    if w == "Kodiak": return [P(m("Muzzle"), travel=(0, -2.4, 0), out_time=.014, hold_time=0, back_time=.075), P(m("Bolt"), travel=(0, -6.0, 0), out_time=.016, hold_time=0, back_time=.05, hold_on_empty=True, move_driven=True), trig(w, -.7)]
    if w == "Vektor":
        return [P(m("Ring"), (0, 25, 4.4), "SPIN", spin_idle=38, spin_hot=1150), P(m("Jaw"), (0, 35.6, 6.15), "HEAT", turn=(0, 0, -17)), P(m("Jaw"), (0, 35.6, 2.65), "HEAT", (180, 0, 0), turn=(0, 0, -17)), trig(w, -1.0)]
    a = [P(m("Ring"), (0, 16.4 + i * 7.4, 3.6), "SPIN", spin_idle=(26, -34, 42)[i], spin_hot=(760, -900, 1080)[i]) for i in range(3)]
    for i in range(3):
        q = math.radians(i * 120); a.append(P(m("Claw"), (5.2 * math.sin(q), 38.0, 3.6 + 5.2 * math.cos(q)), "HEAT", (-i * 120, 0, 0), turn=(0, 0, -24)))
    return a + [trig(w, -.9)]


HEAT = {"Breacher": (.45, 2.6, 2.0, 2.5), "Wraith": (.05, 1.3, 1.5, 1.2), "Kodiak": (.06, 1.8, 2.0, 1.5), "Vektor": (.075, 1.2, 2.5, 1.5), "ARC9": (.14, 1.9, 3.0, 3.0)}   # per shot, fade, glow hot, glow shot


def data():
    for w, h in HOLD.items():
        if ONLY and w not in ONLY: continue
        d = unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_" + w); s = d.set_editor_property
        r = h.get("rot", (5, -94, -1)); body = part(w, "Body")
        s("view_mesh", body); s("world_mesh", part(w, "World")); s("view_scale", V(1, 1, 1)); s("view_offset", V(*h["view"])); s("view_rotation", Rt(pitch=r[0], yaw=r[1], roll=r[2]))
        s("sight_offset", V(0, *h["sight"])); s("aim_eye_distance", float(h["eye"])); s("aim_rotation", Rt(pitch=0, yaw=-90, roll=0)); s("muzzle_offset", V(0, *h["muzzle"])); s("aim_zoom", h["zoom"])
        s("right_hand_grip", RIGHT); lg = left(h["left"]); s("left_hand_grip", lg); s("pistol_grip", False)
        s("magazine_mesh", part(w, h["mag"][0])); s("magazine_in_hand_only", w == "Breacher"); s("slide_mesh", None)
        s("parts", parts(w)); a = HEAT[w]; s("heat_per_shot", a[0]); s("heat_fade_time", a[1]); s("glow_hot", a[2]); s("glow_shot", a[3])
        s("view_kick_back", h["kick"][0]); s("view_kick_pitch", h["kick"][1]); s("upgrade_strip_point", V(*h["strip"]))
        shell = unreal.load_asset("/Game/Aegis/Weapons/Breacher/SM_Breacher_Shell")
        if w == "Breacher": s("casing_mesh", shell); s("casing_scale", V(1, 1, 1)); s("casing_delay", .17); s("casing_port", V(-3.4, -3.0, 4.9)); s("casing_velocity", V(-150, -50, 90))
        elif w in ("Wraith", "Kodiak"): s("casing_mesh", shell); s("casing_scale", V(.42, .5, .42) if w == "Wraith" else V(.52, .7, .52)); s("casing_delay", .0); s("casing_port", V(-3.2, -2.5, 5.0)); s("casing_velocity", V(-230, -60, 130))
        else: s("casing_mesh", None)
        s("muzzle_light_color", unreal.LinearColor(*{"Vektor": (.42, .34, 1, 1), "ARC9": (.25, .6, 1, 1), "Breacher": (1, .62, .3, 1)}.get(w, (1, .72, .42, 1))))
        print("DATA", w, EAL.save_loaded_asset(d))


def inputs():
    D = "/Game/Aegis/Core/Input"; tool = AT
    acts = {}
    for n in ("IA_Special", "IA_Inspect"):
        acts[n] = unreal.load_asset(D + "/" + n) if EAL.does_asset_exist(D + "/" + n) else tool.create_asset(n, D, unreal.InputAction, unreal.InputAction_Factory())
        acts[n].set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN); EAL.save_loaded_asset(acts[n])
    imc = unreal.load_asset(D + "/IMC_Default")
    have = {(str(x.action.get_name()) if x.action else None, str(x.key.get_editor_property("key_name"))) for x in imc.get_editor_property("default_key_mappings").get_editor_property("mappings")}
    for a, keys in (("IA_Special", ("C", "MiddleMouseButton", "Gamepad_DPad_Up")), ("IA_Inspect", ("T", "Gamepad_DPad_Left"))):
        for k in keys:
            if (a, k) not in have: key = unreal.Key(); key.import_text(k); imc.map_key(acts[a], key)
    for x in list(imc.get_editor_property("default_key_mappings").get_editor_property("mappings")):      # five weapons, five number keys
        if x.action and x.action.get_name() == "IA_WeaponSlot" and str(x.key.get_editor_property("key_name")) in ("Six", "Seven"): imc.unmap_key(x.action, x.key)
    print("IMC", EAL.save_loaded_asset(imc, False))          # map_key does not mark the asset dirty: without False nothing is written
    # class defaults of a Blueprint go through the object tools (CLAUDE.md)
    import vibeue
    bp = "/Game/Aegis/Characters/Player/BP_AegisPlayer"
    print("BP", vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties", {"instance": {"refPath": bp + ".Default__BP_AegisPlayer_C"},
          "values": json.dumps({"SpecialAction": D + "/IA_Special.IA_Special", "InspectAction": D + "/IA_Inspect.IA_Inspect"})}), EAL.save_asset(bp, False))


if "import" in STEPS: imports()
if "arms" in STEPS: arms()
if "data" in STEPS: data()
if "moves" in STEPS and os.path.exists(ROOT + "Tools/Content/fp_weapon_moves.py"): exec(open(ROOT + "Tools/Content/fp_weapon_moves.py", encoding="utf-8").read())
if "input" in STEPS: inputs()
