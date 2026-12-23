"""GDD §7.3 - data of Chapter 3: sounds (make_ch3_audio.py), night sea, story models, the air of the desert and of the sea storm, DA_CrimsonTemple,
DA_BoatScene_Ch3, the Drill Colossus as the boss body and its pilot. Run in a fresh editor on the test map after setup_desert_kit.py; safe to run again.
builtins.aegis_part = list of parts to run (sounds, sea, air, boss, data); empty = all."""
import builtins, json, unreal
_r = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(_r + "Tools/Content/setup_air.py", encoding="utf-8").read().rsplit("\nrun()", 1)[0])
AIR, AIRMESH, air_inst, air_layer, air_data, air_new, AirGraph = DIR, MESH, instance, layer, data, new, Graph
exec(open(_r + "Tools/Content/mat_lib.py", encoding="utf-8").read())
DIG, FBX = "/Game/Aegis/Environment/Desert/Dig", _r + "Tools/Content/Models/Desert/"
PARTS = getattr(builtins, "aegis_part", None) or ["sounds", "sea", "air", "boss", "data"]
L = unreal.load_asset
V, LC = unreal.Vector, unreal.LinearColor

# ----------------------------------------------------------------------------------------------------------- sounds
LOOPS = ("Sandstorm_Loop", "Drill_Loop", "Sand_Wave_Loop", "Sea_Storm_Loop", "Boat_Engine_Loop", "Server_Hum_Loop", "Mirror_Grind_Loop")
FAR = ("Sun_Eye", "Drill_Hit", "Seal_Open", "Colossus_Dive", "Scaffold_Collapse", "Tower_Hit")
FLAT = ("Sandstorm_Loop", "Sandstorm_Warning", "Sea_Storm_Loop", "Boat_Engine_Loop", "Thunder", "Download_Done", "Vektor_Pull")
NEAR = ("Mirror_Grind_Loop", "Mirror_Turn", "Mirror_Lit", "Torch_Out", "Vault_Lock", "Vault_Open", "Holo_Record", "Drill_Loop", "Sand_Wave_Loop", "Server_Hum_Loop")


def attenuation(name, inner, falloff):
    p = "/Game/Aegis/Audio/Mix/" + name; a = L(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(EAL_FIND("ATT_Gore"), p)
    s = a.get_editor_property("attenuation"); s.set_editor_property("attenuation_shape_extents", V(inner, 0, 0)); s.set_editor_property("falloff_distance", falloff)
    a.set_editor_property("attenuation", s); EAL.save_loaded_asset(a); return a


def EAL_FIND(n):
    return [x.split(".")[0] for x in EAL.list_assets("/Game/Aegis/Audio", True) if x.endswith("." + n)][0]


def sounds():
    src = _r + "Tools/Content/Audio/"; near, far = attenuation("ATT_Ch3_Near", 260, 2200), attenuation("ATT_Ch3_Far", 900, 9000)
    jobs = [("Music", "/Game/Aegis/Audio/Music", "MUS_Ch3_Explore", True, "SC_Music", None), ("Music", "/Game/Aegis/Audio/Music", "MUS_Ch3_Combat", True, "SC_Music", None), ("Ch3", "/Game/Aegis/Audio/Music", "MUS_Heatwave_Front", True, "SC_Music", None), ("Ambience", "/Game/Aegis/Audio/Ambience", "AMB_Ch3_Desert", True, "SC_World", None)]
    jobs += [("Ch3", "/Game/Aegis/Audio/SFX/Ch3", "SFX_" + n, n in LOOPS, "SC_World", near if n in NEAR else far if n in FAR else None) for n in sorted(set(LOOPS + FAR + FLAT + NEAR))]
    for folder, dest, name, loop, cls, att in jobs:
        if not EAL.does_asset_exist(dest + "/" + name):
            imp(dest, name, src + folder + "/" + name + ".wav"); print("IMPORTED", name)
        w = L(dest + "/" + name); w.set_editor_property("sound_class_object", L("/Game/Aegis/Audio/Mix/" + cls)); w.set_editor_property("looping", loop)
        if att: w.set_editor_property("attenuation_settings", att)
        EAL.save_loaded_asset(w); del w


# --------------------------------------------------------------------------------------------------------------- sea
WAVE = r"""
struct SW { float3 all(float2 p, float t, out float2 slope, out float crest)
  { float3 d = 0; slope = 0; crest = 0; float a = 62, k = 6.2832 / 4600, ang = 0.35;
    for (int i = 0; i < 9; i++) { float2 dir = float2(cos(ang), sin(ang)); float w = sqrt(981 * k), f = k * dot(dir, p) - w * t * 1.15 + i * 1.7, s, c; sincos(f, s, c);
      d.z += a * s; d.xy += dir * a * 0.75 * c; slope += dir * k * a * c; crest += s * a / 62; a *= 0.70; k *= 1.62; ang += (i % 2 ? 1.0 : -1.35) * (0.5 + 0.17 * i); }
    return d; } } W;
"""
CALM = "float2 h = P.xy; float hull = length(max(abs(h - float2(-40, 0)) - float2(1000, 190), 0)); float amp = lerp(0.30, 1.0, smoothstep(150, 2400, hull)) * smoothstep(42000, 20000, length(h));"
SEA_V = WAVE + "float2 s; float c; " + CALM + " float3 d = W.all(float2(P.x + Travel, P.y), T, s, c); return float3(d.xy * amp, d.z * amp - 45);"
SEA_P = r"""
struct FN { float h(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
  float f(float2 p) { return n(p) * 0.5 + n(p * 2.1 + 7) * 0.28 + n(p * 4.3 + 3) * 0.15 + n(p * 9.1) * 0.07; } } N;
""" + WAVE + r"""
float2 s; float c; """ + CALM + r"""
float2 q = float2(P.x + Travel, P.y); W.all(q, T, s, c); s *= amp;
float dist = length(P.xy), nearby = saturate(1 - dist / 9000), e = 0.35;
float2 r = q * 0.011 + float2(T * 0.5, -T * 0.35), r2 = q * 0.031 - float2(T * 0.8, T * 0.6);
float a0 = N.f(r) + 0.5 * N.f(r2); float2 g = float2(N.f(r + float2(e, 0)) + 0.5 * N.f(r2 + float2(e, 0)) - a0, N.f(r + float2(0, e)) + 0.5 * N.f(r2 + float2(0, e)) - a0) / e;
s += g * 0.42 * (0.35 + 0.65 * nearby);
Normal = normalize(float3(-s, 1));
// foam: breaking crests, and the wake the boat leaves
float web = 1 - abs(N.f(q * 0.010 + g * 0.3) * 2 - 1); web = pow(web, 5) + pow(1 - abs(N.f(q * 0.027) * 2 - 1), 6) * 0.6;
float brk = smoothstep(1.0, 2.3, c * amp + (N.f(q * 0.0016) - 0.5) * 2.2);
float back = -(P.x + 900), side = abs(P.y), wide = 130 + max(back, 0) * 0.16;
float churn = step(0, back) * smoothstep(wide, wide * 0.45, side) * exp(-max(back, 0) / 5200);
float arms = step(-1700, back) * exp(-pow((side - 130 - (back + 1700) * 0.30) / (46 + 0.055 * (back + 1700)), 2)) * exp(-max(back + 1700, 0) / 5200);
float rush = smoothstep(150, 0, hull) * 0.7;
float foam = saturate(brk * web * 1.25 + churn * (0.35 + 1.1 * N.f(float2(q.x * 0.018, q.y * 0.03))) + arms * (0.25 + 1.2 * web) + rush * (0.4 + web));
Rough = lerp(Rough0 + 0.16 * (1 - nearby), 0.85, foam); Spec = lerp(0.35, 0.2, foam);
Color = lerp(float3(0.0035, 0.0085, 0.012) + float3(0.004, 0.018, 0.018) * saturate(c * 0.4), float3(0.50, 0.56, 0.60), foam);
return foam * float3(0.004, 0.006, 0.008);
"""


CONE = r"""
float side = abs(dot(normalize(Nrm), normalize(Cam))); float f = pow(saturate(side), 1.4) * pow(saturate(VC.r), 1.35);
float dust = 0.65 + 0.35 * sin(WP.x * 0.021 + WP.z * 0.05 + T * 0.7) * sin(WP.y * 0.027 - T * 0.5);
return Color.rgb * f * dust * Power * saturate(Depth / 120) * saturate((Scene - Depth) / 60);
"""
DOME = r"""
struct H { float hex(float2 p, out float d) { float2 r = float2(1, 1.7320508), h = r * 0.5; float2 a = fmod(abs(p) + 1000 * r, r) - h, b = fmod(abs(p) + 1000 * r + h, r) - h; float2 g = dot(a, a) < dot(b, b) ? a : b;
    float2 q = abs(g); d = 0.5 - max(q.x, dot(q, float2(0.5, 0.8660254))); float2 id = p - g; return frac(sin(dot(floor(id * 4 + 0.5), float2(12.9898, 78.233))) * 43758.5453); } } X;
float3 n = normalize(WP - Mid); float d; float2 uv = float2(atan2(n.y, n.x) * 6.0, asin(clamp(n.z, -1, 1)) * 7.2); float id = X.hex(uv, d);
float rim = pow(1 - saturate(abs(dot(normalize(Nrm), normalize(Cam)))), 2.2), line_ = smoothstep(0.055, 0.0, d), pulse = pow(saturate(sin(T * 1.6 + id * 6.28)), 6);
float touch = exp(-abs(Scene - Depth) / 14), band = pow(saturate(sin(n.z * 9 - T * 2.2)), 18) * 0.5;
return Color.rgb * Power * (0.030 + 0.85 * rim + line_ * (0.10 + 0.5 * rim) + pulse * 0.09 + band * 0.25 + touch * 1.1);
"""


def sea():
    g = Mat(DIG, "M_NightSea", tangent_space_normal=False); N_ = g.node
    ex = N_(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    sub = g.ex(unreal.MaterialExpressionSubtract); MEL.connect_material_expressions(ex[0], "", sub, "A"); MEL.connect_material_expressions(N_(unreal.MaterialExpressionObjectPositionWS)[0], "", sub, "B")
    pos, T = (sub, ""), N_(unreal.MaterialExpressionTime); trav = g.scalar("Travel", 0)
    g.out(g.code(SEA_V, F3, dict(P=pos, T=T, Travel=trav)), P.MP_WORLD_POSITION_OFFSET)
    c = g.code(SEA_P, F3, dict(P=pos, T=T, Travel=trav, Rough0=g.scalar("Rough", 0.14)), Color=F3, Normal=F3, Rough=F1, Spec=F1)
    for prop, pin in ((P.MP_EMISSIVE_COLOR, "return"), (P.MP_BASE_COLOR, "Color"), (P.MP_NORMAL, "Normal"), (P.MP_ROUGHNESS, "Rough"), (P.MP_SPECULAR, "Spec")):
        g.out(c, prop, pin)
    g.done()
    # light cone of the watch drones, shield dome of the Techno-Priests
    A_, U_ = unreal.BlendMode.BLEND_ADDITIVE, unreal.MaterialShadingModel.MSM_UNLIT
    ins = lambda g: dict(WP=g.node(unreal.MaterialExpressionWorldPosition), Nrm=g.node(unreal.MaterialExpressionVertexNormalWS), Cam=g.node(unreal.MaterialExpressionCameraVectorWS), T=g.node(unreal.MaterialExpressionTime),
                         VC=g.node(unreal.MaterialExpressionVertexColor), Depth=g.node(unreal.MaterialExpressionPixelDepth), Scene=g.node(unreal.MaterialExpressionSceneDepth))
    g = Mat(DIG, "M_DroneCone", blend=A_, shading=U_, two_sided=True)
    g.out(g.code(CONE, F3, dict(ins(g), Color=g.vector("Color", (0.15, 0.65, 1.0, 1)), Power=g.scalar("Power", 0.55))), P.MP_EMISSIVE_COLOR); g.done()
    g = Mat(DIG, "M_ShieldDome", blend=A_, shading=U_, two_sided=True)
    g.out(g.code(DOME, F3, dict(ins(g), Mid=g.node(unreal.MaterialExpressionObjectPositionWS), Color=g.vector("Color", (0.30, 0.80, 1.0, 1)), Power=g.scalar("Power", 1.0))), P.MP_EMISSIVE_COLOR); g.done()
    pr = L("/Game/Aegis/Characters/Enemies/Ch3_Hazmat/TechnoPriest/DA_Enemy_TechnoPriest"); sp = pr.get_editor_property("special")
    sp.set_editor_property("dome_material", L(DIG + "/M_ShieldDome")); sp.set_editor_property("dome_damage_multiplier", 0.0); sp.set_editor_property("dome_radius", 520.0); pr.set_editor_property("special", sp); EAL.save_loaded_asset(pr)
    holo = L(DIG + "/M_Hologram"); inst(DIG, "MI_Hologram_Map", holo, dict(Bad=0.05, Power=2.4))
    kit = L("/Game/Aegis/Environment/Arctic/Glacier/M_CampKit"); inst(DIG, "MI_Dig_Bottle", kit, dict(Metallic=0.0, Roughness=0.08, Wear=0.0, Cover=0.0, Glow=0), dict(Color=(0.02, 0.09, 0.03)))
    slots = dict(Glow=L(DIG + "/MI_Hologram_Map"), Glass=L(DIG + "/MI_Dig_Bottle"), Water=L(DIG + "/M_NightSea"))
    slots.update(Paint=L(DIG + "/MI_Dig_Case"), Steel=L(DIG + "/MI_Dig_Steel"), Rock=L(DIG + "/MI_Desert"))
    for n in ("SM_Neural_Map", "SM_Night_Sea", "SM_Bottle", "SM_Watch_Drone", "SM_Drone_Cone", "SM_Pool_Floor"):
        m = mesh(DIG, n, FBX + n + ".fbx", dict(slots, Glow=L(DIG + "/M_DroneCone") if "Cone" in n else L(DIG + "/MI_Dig_Hot") if "Drone" in n else slots["Glow"]), collision="box" if n == "SM_Watch_Drone" else "complex" if n == "SM_Pool_Floor" else "none")
        if n == "SM_Night_Sea":
            m.set_editor_property("positive_bounds_extension", V(0, 0, 400)); m.set_editor_property("negative_bounds_extension", V(0, 0, 400)); EAL.save_loaded_asset(m)


# --------------------------------------------------------------------------------------------------------------- air
LENS_GRIT = r"""
struct FF { float h(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
  float grain(float2 p, float share) { float2 i = floor(p), f = frac(p) - 0.5, o = float2(h(i + 3.1), h(i + 9.7)) - 0.5; float r = 0.10 + 0.24 * h(i + 5.5); return step(1 - share, h(i)) * smoothstep(r, r * 0.35, length(f - o * 0.5)); } } D;
float2 asp = float2(View.ViewSizeAndInvSize.x * View.ViewSizeAndInvSize.w, 1), q = UV * asp, c2 = abs(UV - 0.5) * 2;
float edge = pow(pow(c2.x, 3.0) + pow(c2.y, 2.6), 0.36), low = smoothstep(0.45, 1.0, UV.y);
float film = smoothstep(lerp(1.5, 0.75, Wet), 1.45, edge + 0.22 * low + (D.n(q * 4 + 3) - 0.5) * 0.5) * (0.55 + 0.45 * D.n(q * 23));
float share = Wet * (0.004 + 0.20 * smoothstep(0.55, 1.35, edge));
float grit = max(max(D.grain(q * 210, share), D.grain(q * 120 + 40, share * 0.55)), D.grain(q * 62 + 90, share * 0.16));
float2 s = clamp(UV + float2(D.n(q * 40) - 0.5, D.n(q * 40 + 9) - 0.5) * 0.004 * film, 0.001, 0.999);
float3 c = SceneTextureLookup(ViewportUVToSceneTextureUV(s, 14), 14, false).rgb; float lum = dot(c, float3(0.3, 0.5, 0.2));
c = lerp(c, float3(0.78, 0.50, 0.26) * (0.16 + 0.85 * lum), saturate(film * 0.62));
return c * (1 - grit * float3(0.20, 0.28, 0.36));
"""


def air():
    m = air_new("M_LensGrit", unreal.BlendMode.BLEND_OPAQUE, unreal.MaterialShadingModel.MSM_UNLIT, unreal.MaterialDomain.MD_POST_PROCESS); g = AirGraph(m)
    m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)
    stx = g.ex(unreal.MaterialExpressionSceneTexture, scene_texture_id=unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
    c = g.code("float4 keep = Scene * 0;\n" + LENS_GRIT.replace("return c * (", "return keep.rgb + c * ("), F3, dict(UV=g.uv(0), Wet=g.scalar("Wet", 0), Scene=(stx, "Color")))
    g.out(c, P.MP_EMISSIVE_COLOR); g.done()
    body = inst(AIR, "MI_BodySand", L(AIR + "/M_BodySnow"), None, dict(Color=(0.42, 0.24, 0.115)))
    vol, tex = L(AIRMESH + "/SM_RainVolume"), L(AIR + "/T_RainHeight_Ch3") if EAL.does_asset_exist(AIR + "/T_RainHeight_Ch3") else None
    M = dict(MapMin=(-12000, -12000, -3200, 0), MapSize=(59000, 24000, 7000, 0)); has = 1 if tex else 0
    grain = air_inst("MI_Air_Sand", "M_AirParticle", dict(Round=0, Width=0.55, Length=34, Opacity=0.55, Share=1, Sway=9, Glow=0.55, HasMap=has), color=(0.95, 0.62, 0.32), tex=tex, vectors=M)
    mote = air_inst("MI_Air_SandMote", "M_AirParticle", dict(Round=1, Width=1.4, Opacity=0.60, Share=1, Sway=26, Glow=0.75, HasMap=has), color=(1.0, 0.74, 0.42), tex=tex, vectors=M)
    drift = air_inst("MI_Air_SandDrift", "M_AirParticle", dict(Round=1, Width=520, Opacity=0.13, Share=0.030, Low=130, Soft=90, Glow=0.60, HasMap=has), color=(0.86, 0.52, 0.27), tex=tex, vectors=M)
    cloud = air_inst("MI_Air_SandCloud", "M_AirParticle", dict(Round=1, Width=1500, Opacity=0.30, Share=0.030, Low=1100, Soft=260, Glow=0.34, HasMap=has), color=(0.62, 0.31, 0.13), tex=tex, vectors=M)
    streak = air_inst("MI_Air_SandStreak", "M_AirParticle", dict(Round=0, Width=1.3, Length=110, Opacity=0.65, Share=1, Sway=5, Glow=0.50, HasMap=has), color=(0.85, 0.50, 0.24), tex=tex, vectors=M)
    air_data("DA_Air_Ch3", volume_mesh=vol, roof_height=900.0, wind=V(-760, 420, -60), toward_player=420.0, turn_time=1.4, gust_share=0.5, gust_period=6.0,
             layers=[air_layer(mote, 1500, (0.5, 0.5, 0.4)), air_layer(grain, 1700, (1.5, 1.5, 1)), air_layer(drift, 5200, (1.1, 1.1, 0)), air_layer(streak, 1500, (2.6, 2.6, 1), 1.15), air_layer(streak, 3000, (2.9, 2.9, 1), 1.3),
                     air_layer(cloud, 5200, (1.8, 1.8, 0), 1.1)],
             lens_material=L(AIR + "/M_LensGrit"), lens_amount=0.34, lens_look_up=0.05, lens_in_time=5.0, lens_dry_time=9.0, body_material=body, body_in_time=40.0, body_dry_time=60.0)
    rain = air_inst("MI_Air_SeaRain", "M_AirParticle", dict(Width=0.5, Length=130, Opacity=0.60, Round=0, Sway=0, Glow=0.035, Flash=0.05, HasMap=0))
    spray = air_inst("MI_Air_SeaSpray", "M_AirParticle", dict(Round=1, Width=2.2, Opacity=0.55, Share=1, Sway=18, Glow=0.05, Flash=0.05, HasMap=0), color=(0.7, 0.8, 0.9))
    air_data("DA_Air_Sea", volume_mesh=vol, roof_height=700.0, wind=V(-1500, 380, -2300), toward_player=0.0, turn_time=1.0, gust_share=0.5, gust_period=4.0,
             layers=[air_layer(rain, 2400), air_layer(spray, 1600, (1.2, 1.0, 0.15))], lens_material=L(AIR + "/M_LensRain"), lens_amount=0.30, body_material=None)


# -------------------------------------------------------------------------------------------------------------- boss
def cdo_set(path, comp, values):
    import vibeue
    bp = L(path); pkg = path + "." + "Default__" + path.split("/")[-1] + "_C" + (":" + comp if comp else "")
    r = vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools", "set_properties", {"instance": {"refPath": pkg}, "values": json.dumps(values)}); print("CDO", pkg.split(".")[-1], str(r)[:160])
    unreal.BlueprintEditorLibrary.compile_blueprint(bp); EAL.save_loaded_asset(bp)


def boss():
    B = "/Game/Aegis/Characters/Bosses/Haddad/"; da = L(B + "DA_Enemy_Haddad")
    # GDD §7.3: the boss is the machine; the man in it is a body of his own (he crawls out at the end).
    if not EAL.does_asset_exist(B + "DA_Enemy_HaddadPilot"):
        EAL.duplicate_asset(B + "DA_Enemy_Haddad", B + "DA_Enemy_HaddadPilot")
    pd, rusher = L(B + "DA_Enemy_HaddadPilot"), L("/Game/Aegis/Characters/Enemies/Rusher/DA_Enemy_Rusher")
    for k in ("boss",): pd.set_editor_property(k, None)
    for k in ("telegraph_montage", "strike_montage", "stagger_montage", "death_montage", "machine_share", "blood_scale"):
        pd.set_editor_property(k, rusher.get_editor_property(k))
    own = []                                                                    # his own limbs, not the Rusher's; the machine sheds none
    for g in rusher.get_editor_property("gib_pieces"):
        q = g.copy(); q.set_editor_property("mesh", L(B + "Gibs/SM_Boss_Haddad_Gib_" + g.get_editor_property("mesh").get_name().rsplit("_", 1)[1])); own.append(q)
    pd.set_editor_property("gib_pieces", own); da.set_editor_property("gib_pieces", [])
    pd.set_editor_property("character_mesh", L(B + "SK_Boss_Haddad")); pd.set_editor_property("mesh_scale", 1.85); pd.set_editor_property("elite", False); pd.set_editor_property("can_be_glory_killed", True); EAL.save_loaded_asset(pd)
    if not EAL.does_asset_exist(B + "BP_HaddadPilot"):
        EAL.duplicate_asset("/Game/Aegis/Characters/Enemies/Rusher/BP_Enemy_Rusher", B + "BP_HaddadPilot")
    cdo_set(B + "BP_HaddadPilot", "", {"EnemyData": {"refPath": B + "DA_Enemy_HaddadPilot.DA_Enemy_HaddadPilot"}})
    cdo_set(B + "BP_Boss_Haddad", "CollisionCylinder", {"CapsuleHalfHeight": 170.0, "CapsuleRadius": 80.0})
    da.set_editor_property("character_mesh", L(B + "SK_Boss_DrillColossus")); da.set_editor_property("weak_point_radius", 40.0); da.set_editor_property("mesh_scale", 3.4); da.set_editor_property("mesh_offset", V(0, 0, -170)); da.set_editor_property("body_radius", 85.0)
    da.set_editor_property("machine_share", 1.0); da.set_editor_property("can_be_glory_killed", False); EAL.save_loaded_asset(da)
    bd = L(B + "DA_Boss_Haddad"); bd.set_editor_property("engage_radius", 5600.0)      # as soon as the player stands in the pit
    for n, v in (("PlasmaMortar", dict(sight_radius=6500.0, ranged_max_range=6500.0)), ("TechnoPriest", dict(sight_radius=4000.0))):   # GDD §7.3: duels at 30-60 m
        e = L("/Game/Aegis/Characters/Enemies/Ch3_Hazmat/%s/DA_Enemy_%s" % (n, n))
        for k, x in v.items():
            if hasattr(e, k): print("RANGE", n, k, e.get_editor_property(k), "->", x); e.set_editor_property(k, x)
        EAL.save_loaded_asset(e)
    ph = list(bd.get_editor_property("phases")); a = [x for x in ph[1].get_editor_property("attacks") if x.get_editor_property("type") != unreal.AegisBossAttackType.TELEPORT]
    ph[1].set_editor_property("attacks", a); bd.set_editor_property("phases", ph); EAL.save_loaded_asset(bd); print("phase 2 attacks", [str(x.get_editor_property("type")) for x in a])


# -------------------------------------------------------------------------------------------------------------- data
def da_of(folder, name, cls):
    f = unreal.DataAssetFactory(); f.set_editor_property("data_asset_class", cls); p = folder + "/" + name
    return L(p) if EAL.does_asset_exist(p) else AT.create_asset(name, folder, cls, f)


def fill(d, **kw):
    for k, v in kw.items():
        assert v is not None, k
        d.set_editor_property(k, v)
    EAL.save_loaded_asset(d); print("DATA", d.get_name())


def temple_data():
    S_ = lambda n: L("/Game/Aegis/Audio/SFX/Ch3/SFX_" + n); E = "/Game/Aegis/Characters/Enemies/Ch3_Hazmat/"; cls = lambda p: L(p).generated_class()
    slam = L("/Game/Aegis/Data/DA_SlamFX"); p = "/Game/Aegis/Data/DA_SandBurstFX"; sand = L(p) if EAL.does_asset_exist(p) else EAL.duplicate_asset(slam.get_path_name().split(".")[0], p)
    ring = inst(DIG, "MI_SandBurst_Ring", slam.get_editor_property("dust_ring_material"), None, dict(Color=(0.62, 0.36, 0.17))); wall = inst(DIG, "MI_SandBurst_Wall", slam.get_editor_property("dust_wall_material"), None, dict(Color=(0.62, 0.36, 0.17)))
    fill(sand, dust_ring_material=ring, dust_wall_material=wall, debris_material=L(DIG + "/MI_Desert"), wall_height_min=260.0, wall_height_max=620.0, debris_count_max=44, debris_speed_max=1350.0, wall_time=1.6)
    fill(da_of("/Game/Aegis/Data/Environment", "DA_CrimsonTemple", unreal.AegisTempleData), hunter_class=cls(E + "SandHunter/BP_Enemy_SandHunter"), elite_class=cls(E + "SandClaw/BP_Enemy_SandClaw"),
         storm_sound=S_("Sandstorm_Loop"), storm_warning_sound=S_("Sandstorm_Warning"), storm_music=L("/Game/Aegis/Audio/Music/MUS_Heatwave_Front"), drill_sound=S_("Drill_Loop"), drill_hit_sound=S_("Drill_Hit"), beam_mesh=L(DIG + "/SM_Beam_Tube"), beam_material=L(DIG + "/MI_SunBeam_Mirror"),
         mirror_turn_sound=S_("Mirror_Turn"), mirror_lit_sound=S_("Mirror_Lit"), seal_sound=S_("Seal_Open"), eye_sound=S_("Sun_Eye"), grind_sound=S_("Mirror_Grind_Loop"),
         rise_dust=L("/Game/Aegis/Data/DA_PuffFX"), scorch_smoke=L("/Game/Aegis/Data/DA_PuffFX"), scorch_decal=L("/Game/Aegis/Materials/FX/MI_Scorch_Barrel"), tower_hit_sound=S_("Tower_Hit"), download_done_sound=S_("Download_Done"), pulse_fx=L("/Game/Aegis/Data/DA_EmpBlastFX"),
         sand_burst_fx=sand, pulse_radius=5200.0)


def shot(at, a, b, la, lb, fov=62.0, ride=0.6):
    s = unreal.AegisBoatShot()
    for k, v in dict(at=at, look_from=V(*la), look_to=V(*lb), fov=fov, ride=ride).items(): s.set_editor_property(k, v)
    s.set_editor_property("from", V(*a)); s.set_editor_property("to", V(*b)); return s


def line(at, who, text, dur):
    x = unreal.AegisBoatLine()
    for k, v in dict(at=at, speaker=who, text=text, duration=dur).items(): x.set_editor_property(k, v)
    return x


def boat_data():
    S_ = lambda n: L("/Game/Aegis/Audio/SFX/Ch3/SFX_" + n); U = "/Game/Aegis/Audio/UI/SFX_UI_"
    # Boat space: bow +x, deck z 136, cabin x -60..330. Wide, stern, Emre, inside the cabin (visor), Emre again, wide.
    shots = [shot(0.0, (-3100, -1900, 620), (-1900, -1500, 420), (300, 0, 200), (200, 0, 180), 58, 0.15), shot(4.6, (-1180, 210, 300), (-1010, 170, 285), (-300, 0, 215), (-250, 20, 225), 60, 0.8),
             shot(6.8, (-285, -215, 268), (-300, -180, 272), (-400, 60, 262), (-395, 60, 268), 54, 0.95), shot(12.4, (352, 40, 318), (372, 26, 316), (1500, -30, 225), (1500, 10, 232), 70, 0.9),
             shot(24.2, (-150, -70, 292), (-190, -55, 288), (-470, 40, 278), (-470, 40, 280), 48, 0.95), shot(28.2, (-1500, 1300, 420), (-3200, 1900, 900), (100, 0, 180), (700, 0, 260), 58, 0.1)]
    lines = [line(8.9, "Emre", "(Gülüyor) Abi şuna bak! Yer çekimi yok bunda resmen!", 3.0), line(24.8, "Emre", "Bir şey mi var abi?", 2.0), line(27.4, "Kaelen", "Yok. Dinlen.", 2.4)]
    fill(da_of("/Game/Aegis/Data/Story", "DA_BoatScene_Ch3", unreal.AegisBoatSceneData), boat_mesh=L(DIG + "/SM_Boat_Attack"), sea_mesh=L(DIG + "/SM_Night_Sea"), sea_material=L(DIG + "/M_NightSea"), gun_mesh=L("/Game/Aegis/Weapons/Vektor/SM_Vektor"),
         bottle_mesh=L(DIG + "/SM_Bottle"), beam_mesh=L(DIG + "/SM_Beam_Tube"), beam_material=inst(DIG, "MI_SunBeam_Vektor", L(DIG + "/M_SunBeam"), dict(Power=0.13, Soft=3.6), dict(Color=(0.35, 0.55, 1.0))), emre_class=L("/Game/Aegis/Characters/Companions/Emre/BP_Emre").generated_class(),
         air=L("/Game/Aegis/Data/DA_Air_Sea"), sea_sound=S_("Sea_Storm_Loop"), engine_sound=S_("Boat_Engine_Loop"), thunder_sound=S_("Thunder"), pulse_sound=S_("Vektor_Pull"), visor_on_sound=L(U + "Boot"), visor_tick_sound=L(U + "Change"),
         shots=shots, lines=lines, lightning=[1.4, 5.6, 11.2, 17.3, 22.6, 28.9, 30.4])


for part in PARTS:
    {"sounds": sounds, "sea": sea, "air": air, "boss": boss, "data": lambda: (temple_data(), boat_data())}[part]()
print("CH3 DATA done", PARTS)
