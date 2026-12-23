# GDD §21.11 · M_ColdWall: the walls of the cryo station (Chapter 2). World space, no texture: insulated panels with joints and ribs, screws, a kick
# plate with a rub rail, a colour stripe, run-off marks, glazed ice, and frost that climbs from the floor and hangs from the seams.
# Run on the test map, PIE stopped; Tools/Env/dress_ch2.py (zone "walls") puts it on the walls.
import unreal
exec(open(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/mat_lib.py", encoding="utf-8").read())
CWD = "/Game/Aegis/Environment/Arctic/Facility"
CWH = r'''
struct CW {
  float Ground, Rib, Frost, Width;
  float h1(float2 p) { p = frac((p + 0.37) * float2(0.1031, 0.1130)); p += dot(p, p.yx + 33.33); return frac((p.x + p.y) * p.x * 7.13 + p.y); }
  float n(float2 p) { float2 i = floor(p), f = frac(p); f = f * f * (3 - 2 * f); return lerp(lerp(h1(i), h1(i + float2(1, 0)), f.x), lerp(h1(i + float2(0, 1)), h1(i + 1), f.x), f.y); }
  float fbm(float2 p) { return n(p) * .5 + n(p * 2.03 + 17.1) * .25 + n(p * 4.1 + 5.3) * .125 + n(p * 8.3 + 9.7) * .0625 + .03; }
  // needles of hoar frost: ridged noise, pulled along a slowly turning direction
  float fern(float2 p) { float a = n(p * .021) * 6.28; float2 d = float2(cos(a), sin(a)); float2 q = float2(dot(p, d) * .05, dot(p, float2(-d.y, d.x)) * .34); return 1 - abs(2 * n(q) - 1) + .5 * (1 - abs(2 * n(q * 2.7 + 3) - 1)); }
  float cover(float2 p) {   // 0..1 frost
    float v = p.y - Ground, e = fbm(p * .012) * 230 + (fern(p) - .8) * 34 - 48;
    float low = smoothstep(26, -30, v - e * Frost);
    float seam = abs(frac(p.x / Width + .5) - .5) * Width; float s = smoothstep(16 * Frost, 0, seam - (fbm(p * float2(.05, .017)) - .52) * 60 * Frost) * .85;
    float r = fmod(v + 4000, 420); float hang = smoothstep(420 - 70 * Frost * fbm(float2(p.x * .03, 3)) * 2, 420, r) * .9;
    return saturate(max(low, max(s, hang)) * (0.72 + 0.4 * fern(p * 1.7)));
  }
  float3 cell(float2 p) { float u = frac(p.x / Width) * Width; return float3(u, min(u, Width - u), floor(p.x / Width)); }
  float screw(float2 p) { float3 c = cell(p); float v = p.y - Ground; float2 d = float2(c.y - 6, (frac(v / 45) - .5) * 45); return length(d); }
  float height(float2 p) {   // cm
    float3 c = cell(p); float v = p.y - Ground, up = step(168, v);
    float h = smoothstep(.5, 2.2, c.y) * 1.6;                                                       // joint between two panels
    h *= lerp(1, smoothstep(.4, 1.6, abs(fmod(v + 4000, 420) - 1.8)), up);
    float w = abs(frac(c.x / 20) - .5) * 20; h += up * Rib * smoothstep(3.2, 5.0, w) * .9 * step(11, c.y);
    h += (smoothstep(150, 152, v) - smoothstep(166, 168, v)) * 3.0;                                  // rub rail
    h += smoothstep(1.9, 1.3, screw(p)) * .5 * (1 - up * step(11, c.y));
    float f = cover(p); return h + f * 1.1 * (.55 + .6 * fern(p * 1.7)) + (fbm(p * .5) - .5) * .10;
  }
} W;
W.Ground = Ground; W.Rib = Rib; W.Frost = Frost; W.Width = Width;
float3 N = normalize(Nrm); float side = abs(N.x) > abs(N.y); float2 p = float2(side ? Pos.y : Pos.x, Pos.z);
float far_ = saturate((Dist - 1200) / 4200), h0 = W.height(p);
// slope of the height from the neighbour pixels: a third of the cost of asking for it again beside the point
float2 px = ddx(p), py = ddy(p); float hx = ddx(h0), hy = ddy(h0), det = px.x * py.y - px.y * py.x; det = abs(det) < 1e-6 ? 1e-6 : det;
float2 g = clamp(float2(hx * py.y - hy * px.y, hy * px.x - hx * py.x) / det, -2.5, 2.5) * lerp(1, .25, far_);
float3 T = side ? float3(0, 1, 0) : float3(1, 0, 0);
Normal = normalize(N - (T * g.x + float3(0, 0, 1) * g.y) * .75);
float v = p.y - Ground; float3 c = W.cell(p); float frost = W.cover(p), up = step(168, v), rail = step(150, v) * (1 - up);
float tone = .90 + .16 * W.h1(float2(c.z, floor((v + 4000) / 420) * up + 3));                         // every panel its own age
float3 col = lerp(Lower, Upper, up) * tone; col = lerp(col, float3(.20, .21, .22), rail);
float stripe = step(196, v) * step(v, 222); col = lerp(col, Stripe * (.75 + .3 * W.fbm(p * .3)), stripe * step(.22, W.fbm(p * float2(.22, .5) + 40)));
float grime = W.fbm(p * .02 + 7); col *= lerp(1, .62, smoothstep(.45, .75, grime) * .7);
float run = W.n(float2(p.x * .22, 11)) * W.n(float2(p.x * .9, p.y * .006)); col *= 1 - .45 * smoothstep(.30, .62, run);     // water ran down here
float scr = 1 - up; float scuff = smoothstep(.66, .74, W.fbm(p * float2(.035, .30) + 80)) * scr; col = lerp(col, float3(.34, .35, .36), scuff * .6);
float rust = smoothstep(.62, .78, W.fbm(p * float2(.09, .028) + 23)) * smoothstep(9, 0, c.y); col = lerp(col, float3(.17, .065, .022), rust * .8);
float joint = smoothstep(2.0, .6, c.y); col *= 1 - joint * .75;
float ice = smoothstep(.56, .70, W.fbm(p * .0075 + 60)) * Glaze; float3 deep = col * float3(.55, .78, .92) + float3(.012, .030, .040);
col = lerp(col, deep, ice * .8);
float3 white = lerp(float3(.40, .52, .62), float3(.74, .81, .86), saturate(W.fern(p * 1.7) * .8)); col = lerp(col, white, frost);
Rough = lerp(lerp(lerp(.52, .72, grime), .10 + .16 * W.fbm(p * .08), ice), .78, frost); Metal = lerp(lerp(.0, .55, max(rail, scuff * .8)), 0, max(frost, ice));
return col * (1 - far_ * .06);
'''
m = Mat(CWD, "M_ColdWall", tangent_space_normal=False)
c = m.code(CWH, F3, dict(Pos=m.node(unreal.MaterialExpressionWorldPosition), Nrm=m.node(unreal.MaterialExpressionVertexNormalWS), Dist=m.node(unreal.MaterialExpressionPixelDepth), Ground=m.scalar("Ground", -2400), Rib=m.scalar("Rib", 1), Frost=m.scalar("Frost", 1),
                         Width=m.scalar("Width", 125), Glaze=m.scalar("Glaze", 1), Upper=m.vector("Upper", (.30, .33, .35, 1)), Lower=m.vector("Lower", (.08, .10, .12, 1)), Stripe=m.vector("Stripe", (.62, .20, .03, 1))),
           Normal=F3, Rough=F1, Metal=F1)
m.out(c, P.MP_BASE_COLOR, "return"); m.out(c, P.MP_NORMAL, "Normal"); m.out(c, P.MP_ROUGHNESS, "Rough"); m.out(c, P.MP_METALLIC, "Metal")
MEL.recompile_material(m.m); EAL.save_loaded_asset(m.m, False); s = MEL.get_statistics(m.m); print("M_ColdWall ps", s.num_pixel_shader_instructions)
inst(CWD, "MI_ColdWall_Tunnel", m.m, dict(Frost=1.25, Glaze=1), dict(Upper=(.15, .22, .28), Lower=(.05, .065, .08), Stripe=(.62, .20, .03)))
inst(CWD, "MI_ColdWall_Lab", m.m, dict(Frost=.75, Glaze=.6), dict(Upper=(.42, .46, .48), Lower=(.10, .16, .19), Stripe=(.03, .30, .42)))
inst(CWD, "MI_ColdWall_Turbine", m.m, dict(Frost=1.1, Glaze=1, Ground=-3200), dict(Upper=(.17, .20, .22), Lower=(.06, .065, .07), Stripe=(.70, .42, .02)))
inst(CWD, "MI_ColdWall_Secure", m.m, dict(Frost=.45, Glaze=.3, Rib=0, Width=200), dict(Upper=(.38, .39, .40), Lower=(.16, .035, .025), Stripe=(.60, .03, .02)))
inst(CWD, "MI_ColdWall_Yard", m.m, dict(Frost=1.6, Glaze=1, Width=250), dict(Upper=(.20, .21, .22), Lower=(.09, .09, .095), Stripe=(.65, .30, .02)))
inst(CWD, "MI_ColdWall_Control", m.m, dict(Frost=.2, Glaze=.1, Rib=0, Width=180), dict(Upper=(.24, .26, .29), Lower=(.05, .055, .065), Stripe=(.04, .34, .55)))
print("COLD WALL done")
