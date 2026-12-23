"""GDD §21.11 · freight harbour kit of Chapter 1: materials (instances of M_OceanKit, wet and worn) and meshes (Models/Port/build_port_world.py).
builtins.port_parts = None (materials + all; longer than 30 s) or [names]; "mat" = materials. Meshes: /Game/Aegis/Environment/Port/World/SM_PW_*."""
import builtins, time, unreal
_R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/Content/"
_G = {}
for _f in ("mat_lib.py", "Models/Ocean/geo_lib.py", "Models/Port/build_port_world.py"): exec(compile(open(_R + _f, encoding="utf-8").read(), _f, "exec"), _G)
_D, _O = "/Game/Aegis/Environment/Port/World", "/Game/Aegis/Environment/Ocean"
# colour, metallic, roughness, wear, wet, vary, bump, chips, glow
KITS = {
    "PaintRed": ((0.27, 0.030, 0.018), .1, .48, 1.0, .75, .30, .05, .9, 0), "PaintBlue": ((0.020, 0.080, 0.20), .1, .48, 1.0, .75, .30, .05, .9, 0), "PaintGreen": ((0.025, 0.115, 0.070), .1, .5, 1.0, .75, .30, .05, .9, 0), "PaintOrange": ((0.42, 0.105, 0.012), .1, .46, .9, .75, .22, .05, .9, 0),
    "PaintGrey": ((0.16, 0.17, 0.175), .2, .5, 1.0, .75, .30, .05, .9, 0), "PaintWhite": ((0.46, 0.46, 0.43), .1, .46, 1.0, .75, .12, .04, .9, 0), "PaintYellow": ((0.50, 0.24, 0.015), .1, .45, .9, .75, .15, .05, .9, 0), "PaintBrown": ((0.15, 0.050, 0.028), .1, .58, 1.0, .7, .25, .06, .9, 0),
    "PaintBlack": ((0.020, 0.021, 0.024), .3, .42, .9, .8, .25, .05, .8, 0), "HullBlack": ((0.022, 0.026, 0.034), .3, .5, 1.0, .8, .2, .06, .9, 0), "BridgeGreen": ((0.060, 0.105, 0.090), .3, .55, 1.0, .75, .25, .06, 1.0, 0), "SheetGreen": ((0.085, 0.125, 0.115), .4, .5, 1.0, .75, .18, .05, .9, 0),
    "Steel": ((0.13, 0.14, 0.155), .85, .42, .8, .5, .18, .06, .6, 0), "SteelWet": ((0.075, 0.080, 0.088), .8, .46, 1.0, .9, .25, .08, .9, 0), "RailTop": ((0.34, 0.34, 0.34), 1.0, .24, .35, .6, .06, .03, .2, 0), "Rust": ((0.105, 0.045, 0.022), .45, .74, 1.0, .5, .30, .14, .5, 0), "Gold": ((0.60, 0.36, 0.12), 1.0, .3, .5, .3, .1, .03, .1, 0),
    "Hazard": ((0.52, 0.27, 0.02), .1, .5, .9, .5, .1, .05, .9, 0), "Concrete": ((0.150, 0.145, 0.135), 0, .84, .9, .55, .14, .10, .12, 0), "ConcreteFloor": ((0.105, 0.102, 0.096), 0, .72, .9, 1.0, .10, .08, .10, 0), "Brick": ((0.125, 0.048, 0.034), 0, .85, 1.0, .4, .2, .12, .1, 0),
    "Ballast": ((0.070, 0.066, 0.062), 0, .92, 1.0, .5, .5, .45, 0, 0), "Timber": ((0.115, 0.075, 0.042), 0, .82, .9, .5, .55, .16, 0, 0), "Rubber": ((0.016, 0.016, 0.018), 0, .7, .4, .7, .1, .1, 0, 0), "Dark": ((0.012, 0.013, 0.016), .2, .65, .4, .4, .1, .05, 0, 0), "Tarp": ((0.035, 0.075, 0.105), 0, .55, .6, .8, .1, .2, 0, 0),
    "WinDark": ((0.012, 0.018, 0.026), .4, .10, .2, .9, .2, .02, 0, 0), "RedDark": ((0.20, 0.008, 0.006), 0, .25, .3, .8, .1, .02, 0, 0),
    "WinWarm": ((1.0, 0.56, 0.20), 0, .4, 0, 0, 0, 0, 0, 2.2), "WinCold": ((0.55, 0.80, 1.0), 0, .4, 0, 0, 0, 0, 0, 2.0), "LampSodium": ((1.0, 0.50, 0.14), 0, .4, 0, 0, 0, 0, 0, 30.0), "LampWhite": ((0.80, 0.90, 1.0), 0, .4, 0, 0, 0, 0, 0, 30.0), "RedGlow": ((1.0, 0.05, 0.02), 0, .4, 0, 0, 0, 0, 0, 14.0), "GreenGlow": ((0.10, 1.0, 0.25), 0, .4, 0, 0, 0, 0, 0, 8.0)}


def mats(make):
    r = {}; parent = unreal.load_asset(_O + "/M_OceanKit")
    for n, (c, m, ro, we, wet, va, bu, ch, gl) in KITS.items():
        r[n] = _G["inst"](_D, "MI_PW_" + n, parent, dict(Metallic=m, Roughness=ro, Wear=we, Wet=wet, Vein=0, Vary=va, Bump=bu, Chips=ch, Glow=gl), dict(Color=c)) if make else unreal.load_asset(_D + "/MI_PW_" + n)
    return dict(r, Glass=unreal.load_asset(_O + "/MI_Ocean_Glass"))


_P = getattr(builtins, "port_parts", None); _M = mats(_P is None or _P == "mat")
for _n in ([] if _P == "mat" else _P or list(_G["PARTS"])):
    _t = time.time(); _G["PARTS"][_n]().done(_D, _M); print("PART %s %.1f s" % (_n, time.time() - _t))
