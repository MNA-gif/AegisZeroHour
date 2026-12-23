# GDD §21.11 · night scene on the sea: the new patrol boat (SM_Boat_Hull / House / Gear, Tools/Content/Models/Ocean/build_boat.py), storm sea with
# breaking crests, foam lace and wake (M_NightSea), sky with clouds in front of the moon (M_BoatSky), spray of the bow (M_BoatSpray), new shots.
# Run on the test map, PIE stopped, after setup_desert_kit.py / setup_ch3_data.py / setup_ocean_kit.py. Safe to run again.
# builtins.boat_steps = ("mats", "sea", "mesh", "data") picks parts.
import builtins, unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
BT, BSRC, BDIG = "/Game/Aegis/Environment/Ocean/Boat", ROOT + "Tools/Content/Models/Ocean/", "/Game/Aegis/Environment/Desert/Dig"
BL = unreal.load_asset; BV = unreal.Vector; BSTEPS = getattr(builtins, "boat_steps", ("mats", "sea", "mesh", "data"))
# colour, metallic, roughness, wear, wet, chips, bump
BKIT = {"Hull": ((0.062, 0.078, 0.092), 0.15, 0.42, 0.75, 0.85, 0.55, 0.05), "Boot": ((0.012, 0.012, 0.014), 0.0, 0.5, 0.4, 0.8, 0.2, 0.03), "Bottom": ((0.13, 0.022, 0.014), 0.0, 0.6, 0.8, 0.9, 0.5, 0.06), "Deck": ((0.030, 0.034, 0.038), 0.0, 0.72, 0.7, 0.95, 0.25, 0.16),
        "White": ((0.52, 0.54, 0.55), 0.0, 0.45, 0.7, 0.7, 0.4, 0.03), "Steel": ((0.24, 0.25, 0.26), 0.85, 0.36, 0.5, 0.7, 0.0, 0.03), "Rubber": ((0.012, 0.012, 0.012), 0.0, 0.7, 0.3, 0.6, 0.0, 0.05), "Orange": ((0.62, 0.14, 0.012), 0.0, 0.5, 0.5, 0.7, 0.2, 0.04),
        "Cloth": ((0.062, 0.060, 0.036), 0.0, 0.85, 0.5, 0.45, 0.0, 0.12)}

SKY = r"""
struct SK { float h(float2 p) { float3 q = frac(p.xyx * float3(0.1031, 0.1130, 0.0937) + 0.37); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * f * (f * (f * 6 - 15) + 10); return lerp(lerp(h(i), h(i + float2(1, 0)), f.x), lerp(h(i + float2(0, 1)), h(i + 1), f.x), f.y); }
  float f(float2 p, int o) { float s = 0, a = 0.5; float2x2 m = float2x2(0.8, 0.6, -0.6, 0.8); for (int i = 0; i < o; i++) { s += a * n(p); p = mul(m, p) * 2.03 + 3.1; a *= 0.5; } return s; }
  float3 sky(float3 d, float t, float3 moon, float flash, float disc, int o)
  { float el = max(d.z, 0.0); float2 uv = d.xy / (el + 0.16) * 0.95 + float2(t * 0.012, t * 0.004);
    float2 w = float2(f(uv * 0.8 + 5, 3), f(uv * 0.8 + 19, 3)); float c = f(uv + w * 1.4, o), thick = smoothstep(0.34, 0.66, c), m = saturate(dot(d, moon));
    float lit = f(uv + w * 1.4 + (moon.xy - d.xy) * 0.22, 3);                                    // thinner towards the moon = bright rim
    float3 base = lerp(float3(0.020, 0.028, 0.044), float3(0.006, 0.009, 0.017), smoothstep(0, 0.6, el));
    float glow = pow(m, 7) * 0.10 + pow(m, 60) * 0.55 + pow(m, 900) * 3.0; float3 mc = float3(0.62, 0.76, 1.0);
    float3 col = base * (1.25 - 0.75 * thick) + mc * glow * (0.10 + 0.95 * exp(-thick * 3.2)) + mc * saturate(c - lit + 0.06) * (0.03 + pow(m, 5) * 0.35) * thick;
    col += mc * disc * 9.0 * smoothstep(0.99945, 0.99965, m) * exp(-thick * 4.5);
    float2 cell = floor(d.xy / (el + 0.3) * 260); col += disc * step(0.9975, h(cell)) * (1 - thick) * smoothstep(0.1, 0.4, el) * 0.10;                    // a few stars in the gaps
    float bolt = pow(saturate(dot(d, normalize(float3(0.8, 0.55, 0.12)))), 6); return col + flash * float3(0.60, 0.68, 1.0) * (0.05 + 0.75 * bolt) * (0.25 + 1.1 * smoothstep(0.30, 0.75, lit)); } } Y;
"""
# Storm sea: twelve waves round the wind with sharpened crests; boat space, the sea runs past the boat with "Travel".
WAVES = r"""
struct SW { float3 all(float2 p, float t, int o, out float2 slope, out float crest)
  { float3 d = 0; slope = 0; crest = 0; float a = 78, k = 6.2832 / 5200, sum = 0;
    for (int i = 0; i < o; i++) { float ang = 2.75 + (frac(i * 0.618 + 0.2) - 0.5) * (0.7 + 0.13 * i); float2 dir = float2(cos(ang), sin(ang)); float w = sqrt(981 * k), f = k * dot(dir, p) - w * t * 1.1 + i * 1.7, s, c; sincos(f, s, c);
      float sh = a * (s + 0.28 * (0.5 - 0.5 * cos(2 * f))); d.z += sh - a * 0.14; d.xy += dir * a * 0.92 * c; slope += dir * k * a * (c + 0.28 * sin(2 * f)); crest += s * a / 78; a *= 0.735; k *= 1.52; }
    return d; } } W;
"""
CALM_B = "float2 h = P.xy; float w_ = 235 * saturate((1010 - P.x) / 700); float hull = length(max(abs(h - float2(-20, 0)) - float2(980, w_), 0)); float amp = lerp(0.26, 1.0, smoothstep(120, 2100, hull)) * smoothstep(42000, 18000, length(h));"
SEA_VS = WAVES + "float2 s; float c; " + CALM_B + " float3 d = W.all(float2(P.x + Travel, P.y), T, 12, s, c); float bow = exp(-pow(hull / 130, 2)) * smoothstep(200, 700, P.x) * 34; return float3(d.xy * amp, d.z * amp - 45 + bow);"
SEA_PS = SKY + WAVES + r"""
struct SEAF : SK { // small wind waves with sharp crests (height), lace of foam (0 = line, 1 = hole)
  float oct(float2 u, float ch) { u += n(u) * 1.6; float2 a = 1 - abs(sin(u)), b = abs(cos(u)); a = lerp(a, b, a); return pow(saturate(1 - pow(saturate(a.x * a.y), 0.65)), ch); }
  float small(float2 q, float t, int o) { float s = 0, a = 1, ch = 3.2; float2x2 m = float2x2(1.6, 1.2, -1.2, 1.6); float2 u = q * 0.0085; for (int i = 0; i < o; i++) { s += (oct(u + t * 1.25, ch) + oct(u - t * 1.05, ch)) * a; u = mul(m, u) * 1.02; a *= 0.27; ch = lerp(ch, 1, 0.25); } return s; }
  float lace(float2 p) { float2 i = floor(p), f = frac(p); float a = 8, b = 8; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float2 g = float2(x, y), o = float2(h(i + g), h(i + g + 37.7)); float d = length(g + o - f); if (d < a) { b = a; a = d; } else b = min(b, d); } return smoothstep(0.0, 0.42, b - a); } } G;
float2 s, s1; float c, c1; """ + CALM_B + r"""
float2 q = float2(P.x + Travel, P.y); W.all(q, T, 12, s, c); s *= amp; W.all(q, T - 0.55, 6, s1, c1);
float dist = length(Eye), close = saturate(1 - dist / 5200), mid = saturate(1 - dist / 16000); int o = dist < 2600 ? 5 : dist < 9000 ? 3 : 2;
float e = 2.5 + dist * 0.0022, a0 = G.small(q, T, o); float2 g = float2(G.small(q + float2(e, 0), T, o) - a0, G.small(q + float2(0, e), T, o) - a0) / e; s += g * 9.5 * (0.30 + 0.70 * mid);
float3 n = normalize(float3(-s, 1)), v = normalize(Eye), rf = reflect(-v, n); if (dot(n, v) < 0.02) n = normalize(n + v * (0.02 - dot(n, v))); Normal = n;
// foam: fresh on crests that break, old lace behind them, streaks along the wind, wake and bow wave of the boat
float2 fq = q + g * 60; float l1 = 1 - G.lace(fq * 0.0125), l2 = 1 - G.lace(fq * 0.034 + 7), mist = Y.f(q * 0.0021 + 3, 3), gr = Y.f(fq * 0.055, 3);
float fresh = smoothstep(1.45, 2.9, c * amp + (mist - 0.5) * 2.6), old = smoothstep(0.95, 2.7, c1 * amp + (mist - 0.5) * 2.8);
float2 wd = float2(cos(2.75), sin(2.75)); float2 sq = float2(dot(q, wd), dot(q, float2(-wd.y, wd.x))); float streak = smoothstep(0.52, 0.80, Y.f(float2(sq.x * 0.0011, sq.y * 0.0105), 4)) * 0.55;
float back = -(P.x + 940), side = abs(P.y), wide = 150 + max(back, 0) * 0.10; float churn = step(0, back) * smoothstep(wide * 1.25, wide * 0.35, side) * exp(-max(back, 0) / 7600);
float ab = -(P.x - 760), arm = step(0, ab) * exp(-pow((side - 60 - ab * 0.30) / (40 + ab * 0.035), 2)) * exp(-ab / 5200), inside = step(0, ab) * smoothstep(0, 1, saturate((60 + ab * 0.30 - side) / (160 + ab * 0.08))) * exp(-ab / 3400) * 0.45, rush = smoothstep(130, 8, hull);
float want = saturate(fresh * 1.1 + arm * 1.15 + rush * 0.9 + churn * 1.05), thin = saturate(old * 0.72 + streak * mid + inside + churn * 0.6);
float foam = saturate(smoothstep(1.05 - want, 1.55 - want, 0.55 * l1 + 0.35 * l2 + 0.75 * gr) + thin * pow(l1, 3) * 0.75 + thin * pow(l2, 3) * 0.5) * (0.65 + 0.5 * gr);
float fr = 0.02 + 0.98 * pow(1 - saturate(dot(n, v)), 5); rf.z = abs(rf.z) + 0.02; float3 refl = Y.sky(normalize(rf), T, Moon.xyz, Flash, 0, 4);
float path = pow(saturate(dot(normalize(rf), Moon.xyz)), lerp(160, 700, close)) * 5.5; refl += float3(0.62, 0.76, 1.0) * path;                     // the moon on the water
float up = saturate(c * amp * 0.34 + 0.10) * pow(saturate(dot(-v, float3(Moon.xy, 0)) * 0.5 + 0.55), 2) * saturate(1 - n.z + 0.35); float3 deep = float3(0.0012, 0.0036, 0.0050) + float3(0.004, 0.030, 0.032) * up * 1.5;
Rough = lerp(0.10 + 0.22 * (1 - mid), 0.9, foam); Spec = lerp(0.22, 0.10, foam); Color = lerp(float3(0.0025, 0.0065, 0.0085), float3(0.60, 0.66, 0.70), foam);
return (refl * fr * Refl + deep + Flash * float3(0.05, 0.06, 0.09) * fr) * (1 - foam) + foam * (float3(0.010, 0.014, 0.020) + Flash * 0.10);
"""
SPRAY_VS = r"""
float side = VC.r < 0.5 ? -1 : 1, u = frac(VC.r * 2), kind = VC.g, L, tt, size; float3 p, v; float ph;
if (kind < 0.62) { L = 0.75 + 0.55 * VC.b; ph = frac(T / L + VC.a); float x = lerp(860, 330, u * u), w = 205 * saturate((985 - x) / 560); tt = ph * L;                       // sheets off the bow
  float pw = lerp(0.40, 1.0, Burst); p = float3(x, side * (w + 14), 6); v = float3(-620 - 500 * VC.b, side * (190 + 330 * frac(VC.b * 7.3)) * pw, (260 + 430 * frac(VC.a * 5.1)) * pw); size = lerp(22, 130, ph) * (0.6 + 0.8 * frac(VC.g * 9.7)); }
else if (kind < 0.86) { L = 0.9 + 0.5 * VC.b; ph = frac(T / L + VC.a); tt = ph * L; p = float3(-1070, side * 120 + (u - 0.5) * 70, 0); v = float3(-900 - 500 * u, (VC.b - 0.5) * 240, 190 + 260 * frac(VC.a * 3.7)); size = lerp(26, 150, ph); }      // jets
else { L = 1.6 + VC.b; ph = frac(T / L + VC.a); tt = ph * L; p = float3(lerp(900, 500, u), side * 170 * u, 90 + 60 * u); v = float3(-1250, side * 90, 120 + 160 * VC.b) * lerp(0.7, 1, Burst); size = lerp(60, 340, ph); }                              // mist over the bow
Life = ph; Kind = kind; float3 q = p + v * tt + float3(0, 0, -0.5 * 800 * tt * tt * (kind < 0.86 ? 1 : 0.25)); float2 c = (UV - 0.5) * 2; float r = VC.a * 6.28 + ph * (VC.b - 0.5) * 2.4, sr, cr; sincos(r, sr, cr); c = float2(c.x * cr - c.y * sr, c.x * sr + c.y * cr);
float3 dir = normalize(v + float3(0, 0, -800 * tt)); return Org + q + (ResolvedView.ViewRight * c.x + ResolvedView.ViewUp * c.y) * size - WP;
"""
SPRAY_PS = SKY.replace("struct SK", "struct SK2") + r"""
float2 c = UV - 0.5; float r = length(c) * 2, id = VC.a * 91; float grain = Y.f(UV * 3.1 + id, 4), drops = smoothstep(0.80, 0.90, Y.n(UV * 26 + id * 3)) * 0.8; float mist = VC.g > 0.86 ? 1 : 0;
float a = smoothstep(1, 0.15, r) * smoothstep(0.30 + 0.25 * Life, 0.85, grain + 0.25 * (1 - r)) + drops * smoothstep(0.9, 0.3, r) * (1 - mist); a *= smoothstep(0, 0.10, Life) * (1 - smoothstep(0.45, 1, Life)) * lerp(0.75, 0.13, mist) * lerp(0.45, 1, Burst);
Op = saturate(a * saturate((Scene - Depth) / 45) * saturate((Depth - 60) / 160)); return Light.rgb * (0.7 + 0.6 * grain) + Flash * float3(0.22, 0.26, 0.38);
"""


def boat_mats():
    k = BL("/Game/Aegis/Environment/Ocean/M_OceanKit"); assert k
    for n, (c0, me, ro, we, wt, ch, bu) in BKIT.items(): inst(BT, "MI_Boat_" + n, k, dict(Metallic=me, Roughness=ro, Wear=we, Wet=wt, Chips=ch, Bump=bu, Vary=0.12, Vein=0, Glow=0), dict(Color=c0, Dirt=(0.50, 0.36, 0.26), Under=(0.10, 0.035, 0.014)))
    for n, c0, gl in (("Glow", (1.0, 0.70, 0.38), 0.5), ("Cold", (0.30, 0.80, 1.0), 0.55), ("Red", (1.0, 0.05, 0.03), 0.30), ("Green", (0.10, 0.95, 0.35), 0.40)): inst(BT, "MI_Boat_" + n, k, dict(Metallic=0, Roughness=0.4, Wear=0, Wet=0, Chips=0, Bump=0, Vary=0, Vein=0, Glow=gl), dict(Color=c0))
    inst(BT, "MI_Boat_Glass", BL("/Game/Aegis/Environment/Ocean/M_OceanGlass"), dict(Base=0.10, Edge=0.35, Smear=0.30, Power=0, Liquid=0, Rough=0.05), dict(Color=(0.10, 0.16, 0.18)))


def sea_space(g):
    N_ = g.node; ex = N_(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS); sub = g.ex(unreal.MaterialExpressionSubtract)
    MEL.connect_material_expressions(ex[0], "", sub, "A"); MEL.connect_material_expressions(N_(unreal.MaterialExpressionObjectPositionWS)[0], "", sub, "B"); return (sub, "")


def boat_sea():
    g = Mat(BDIG, "M_NightSea", tangent_space_normal=False); N_ = g.node; pos, T = sea_space(g), N_(unreal.MaterialExpressionTime); trav = g.scalar("Travel", 0); moon = g.vector("Moon", (0.819, -0.331, 0.469, 0)); fl = g.scalar("Flash", 0)
    g.out(g.code(SEA_VS, F3, dict(P=pos, T=T, Travel=trav)), P.MP_WORLD_POSITION_OFFSET)
    eye = g.ex(unreal.MaterialExpressionSubtract); MEL.connect_material_expressions(N_(unreal.MaterialExpressionCameraPositionWS)[0], "", eye, "A"); MEL.connect_material_expressions(N_(unreal.MaterialExpressionWorldPosition)[0], "", eye, "B")
    c = g.code(SEA_PS, F3, dict(P=pos, T=T, Travel=trav, Eye=(eye, ""), Moon=moon, Flash=fl, Refl=g.scalar("Refl", 1.0)), Color=F3, Normal=F3, Rough=F1, Spec=F1)
    for prop, pin in ((P.MP_EMISSIVE_COLOR, "return"), (P.MP_BASE_COLOR, "Color"), (P.MP_NORMAL, "Normal"), (P.MP_ROUGHNESS, "Rough"), (P.MP_SPECULAR, "Spec")): g.out(c, prop, pin)
    g.done()
    g = Mat(BT, "M_BoatSky", shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True); N_ = g.node
    c = g.code(SKY + "float3 d = -normalize(Cam); if (d.z < 0) d.z *= 0.05; return Y.sky(normalize(d), T, Moon.xyz, Flash, 1, 6);", F3, dict(Cam=N_(unreal.MaterialExpressionCameraVectorWS), T=N_(unreal.MaterialExpressionTime), Moon=g.vector("Moon", (0.819, -0.331, 0.469, 0)), Flash=g.scalar("Flash", 0)))
    g.out(c, P.MP_EMISSIVE_COLOR); g.done()
    g = Mat(BT, "M_BoatSpray", blend=unreal.BlendMode.BLEND_TRANSLUCENT, shading=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True); N_ = g.node; VC = N_(unreal.MaterialExpressionVertexColor)
    T = N_(unreal.MaterialExpressionTime); uv = N_(unreal.MaterialExpressionTextureCoordinate); bu = g.scalar("Burst", 0.5)
    f4 = g.ex(unreal.MaterialExpressionAppendVector); MEL.connect_material_expressions(VC[0], "", f4, "A"); MEL.connect_material_expressions(VC[0], "A", f4, "B"); V4 = (f4, "")
    ex = N_(unreal.MaterialExpressionWorldPosition, world_position_shader_offset=unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
    vs = SPRAY_VS.replace("Life = ph; Kind = kind; ", ""); g.out(g.code(vs, F3, dict(WP=ex, Org=N_(unreal.MaterialExpressionObjectPositionWS), VC=V4, UV=uv, T=T, Burst=bu)), P.MP_WORLD_POSITION_OFFSET)
    ps = "float L_ = VC.g < 0.62 ? 0.75 + 0.55 * VC.b : VC.g < 0.86 ? 0.9 + 0.5 * VC.b : 1.6 + VC.b, Life = frac(T / L_ + VC.a);\n" + SPRAY_PS.replace("} } Y;", "} } Y;", 1)
    c = g.code(ps, F3, dict(VC=V4, UV=uv, T=T, Burst=bu, Scene=N_(unreal.MaterialExpressionSceneDepth), Depth=N_(unreal.MaterialExpressionPixelDepth), Light=g.vector("Light", (0.085, 0.105, 0.135, 1)), Flash=g.scalar("Flash", 0)), Op=F1)
    g.out(c, P.MP_EMISSIVE_COLOR, "return"); g.out(c, P.MP_OPACITY, "Op"); g.done()


def boat_mesh():
    k = {n: BL(BT + "/MI_Boat_" + n) for n in list(BKIT) + ["Glow", "Cold", "Red", "Green", "Glass"]}; assert all(k.values())
    for n in ("Hull", "House", "Gear"): mesh(BT, "SM_Boat_" + n, BSRC + "SM_Boat_" + n + ".fbx", k, nanite=False)
    m = mesh(BT, "SM_Boat_Spray", BSRC + "SM_Boat_Spray.fbx", dict(Spray=BL(BT + "/M_BoatSpray"))); m.set_editor_property("positive_bounds_extension", BV(3000, 2000, 900)); m.set_editor_property("negative_bounds_extension", BV(3000, 2000, 900)); EAL.save_loaded_asset(m)
    m = mesh(BT, "SM_Boat_Sea", BSRC + "SM_Boat_Sea.fbx", dict(Water=BL(BDIG + "/M_NightSea"))); m.set_editor_property("positive_bounds_extension", BV(0, 0, 500)); m.set_editor_property("negative_bounds_extension", BV(0, 0, 500)); EAL.save_loaded_asset(m)


def boat_data2():
    def shot(at, a, b, la, lb, fov, ride):
        x = unreal.AegisBoatShot()
        for k, v in dict(at=at, from_=BV(*a), to=BV(*b), look_from=BV(*la), look_to=BV(*lb), fov=fov, ride=ride).items(): x.set_editor_property("from" if k == "from_" else k, v)
        return x
    # wide from the bow side with the moon behind, low along the side, Emre with the bottle, inside the wheelhouse (visor), Emre, away over the wake
    shots = [shot(0.0, (2500, 1500, 260), (1750, 1080, 330), (200, 0, 170), (150, 0, 230), 50, 0.12), shot(3.6, (-1500, 520, 210), (-1230, 430, 250), (0, 60, 190), (300, 60, 200), 62, 0.55),
             shot(6.8, (-285, -215, 268), (-300, -180, 272), (-400, 60, 262), (-395, 60, 268), 54, 0.95), shot(12.4, (44, 6, 316), (92, 2, 312), (600, 0, 272), (600, 6, 268), 74, 0.95),
             shot(24.2, (-150, -70, 292), (-190, -55, 288), (-470, 40, 278), (-470, 40, 280), 48, 0.95), shot(28.2, (-1450, 620, 300), (-3300, 1500, 1050), (0, 0, 200), (900, 0, 260), 56, 0.12)]
    d = BL("/Game/Aegis/Data/Story/DA_BoatScene_Ch3"); assert d
    for k, v in dict(boat_mesh=BL(BT + "/SM_Boat_Hull"), extra_meshes=[BL(BT + "/SM_Boat_House"), BL(BT + "/SM_Boat_Gear")], sky_mesh=BL("/Engine/BasicShapes/Sphere"), sky_material=BL(BT + "/M_BoatSky"), spray_mesh=BL(BT + "/SM_Boat_Spray"), spray_material=BL(BT + "/M_BoatSpray"),
                     sea_mesh=BL(BT + "/SM_Boat_Sea"), sea_material=BL(BDIG + "/M_NightSea"), shots=shots, lamp_glow=0.5, moon_angle=unreal.Rotator(roll=0, pitch=-13, yaw=37), moon_intensity=4.0, sky_light=1.6, fog_density=0.010, fog_color=unreal.LinearColor(0.022, 0.031, 0.048, 1)).items(): d.set_editor_property(k, v)
    print("BOAT DATA", EAL.save_loaded_asset(d, False))


for _s, _f in (("mats", boat_mats), ("sea", boat_sea), ("mesh", boat_mesh), ("data", boat_data2)):
    if _s in BSTEPS: _f(); print("BOAT", _s)
