# GDD §19.10 NVIDIA DLSS and Reflex · PIE test: the saved choice reaches the plugins, and the game falls back to TSR where DLSS
# is missing. Runs on every PC: with the DLSS plugin (Tools/Setup/install_dlss.ps1) and an RTX card it checks the modes, without
# them the fallback. Puts the player's own settings back at the end. Results: Saved/Tests/gpu_results.txt

import unreal, builtins, os

PROJECT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(PROJECT, "Saved", "Tests", "gpu_results.txt")
RESULTS = []
G, UP, RX = unreal.AegisGpuFeatures, unreal.AegisUpscaler, unreal.AegisReflex


def check(name, ok, detail):
    RESULTS.append(("PASS" if ok else "FAIL", name, detail))


def scale():
    r = unreal.GameUserSettings.get_game_user_settings().get_resolution_scale_information_ex()
    return r[1]


def run():
    old_up, old_rx, old_scale = G.get_upscaler(), G.get_reflex(), scale()
    have, why = G.is_dlss_available(), str(G.get_dlss_problem())
    check("DLSS: available, or the settings page says why not", have != bool(why), "available %s, text '%s'" % (have, why))
    G.set_upscaler(UP.TSR)
    unreal.GameUserSettings.get_game_user_settings().set_resolution_scale_value_ex(80.0)
    G.set_upscaler(UP.DLSS_QUALITY)
    if have:
        check("DLSS Quality: on, with the render size the plugin asks for", G.get_upscaler() == UP.DLSS_QUALITY and abs(scale() - G.get_upscaler_screen_percentage(UP.DLSS_QUALITY)) < 1.0
              and unreal.SystemLibrary.get_console_variable_int_value("r.NGX.DLSS.Enable") == 1, "mode %s scale %.0f" % (G.get_upscaler(), scale()))
        sizes = [G.get_upscaler_screen_percentage(m) for m in (UP.DLAA, UP.DLSS_QUALITY, UP.DLSS_BALANCED, UP.DLSS_PERFORMANCE, UP.DLSS_ULTRA_PERFORMANCE)]
        check("DLSS: every mode draws fewer pixels than the one before", all(a > b for a, b in zip(sizes, sizes[1:])), "%s" % [round(s) for s in sizes])
    else:
        check("No DLSS: a saved DLSS mode still draws with TSR at the player's own scale", G.get_upscaler() == UP.TSR and abs(scale() - 80.0) < 0.5, "mode %s scale %.0f" % (G.get_upscaler(), scale()))
    G.set_upscaler(UP.TSR)
    check("Back to TSR: the player's own scale returns", G.get_upscaler() == UP.TSR and abs(scale() - 80.0) < 0.5, "scale %.0f" % scale())

    # The engine keeps Reflex off inside the editor unless this is set (it always works in the game itself).
    unreal.SystemLibrary.execute_console_command(None, "t.EnableReflexInEditor 1")
    lib = getattr(unreal, "ReflexBlueprintLibrary", None)
    if G.is_reflex_available() and lib:
        got = []
        for m in (RX.OFF, RX.ON, RX.ON_BOOST):
            G.set_reflex(m); got.append(lib.get_reflex_mode())
        want = [unreal.ReflexMode.DISABLED, unreal.ReflexMode.ENABLED, unreal.ReflexMode.ENABLED_PLUS_BOOST]
        check("Reflex: off / on / on + boost reach the plugin", got == want, "%s" % got)
    else:
        G.set_reflex(RX.ON)
        check("No Reflex on this PC: the choice is kept, nothing breaks", G.get_reflex() == RX.ON, "available %s" % G.is_reflex_available())
    G.set_reflex(old_rx); G.set_upscaler(old_up)
    unreal.SystemLibrary.execute_console_command(None, "t.EnableReflexInEditor 0")
    unreal.GameUserSettings.get_game_user_settings().set_resolution_scale_value_ex(old_scale)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    passed = sum(1 for r in RESULTS if r[0] == "PASS")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(["%s  %s  (%s)" % r for r in RESULTS] + ["TOTAL %d passed, %d failed" % (passed, len(RESULTS) - passed)]) + "\n")
    print("gpu test ->", OUT)


try:
    run()
except Exception:
    import traceback
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("FAIL  crashed  (%s)\nTOTAL 0 passed, 1 failed\n" % traceback.format_exc().replace("\n", " | "))
