"""Runs when the editor starts. Not in GDD (Emrecan 22.12.2026) · the pistol is cut out of the Lyra pistol, and Lyra art may not go into the repository:
when its three parts are missing on this computer (fresh clone or pull) they are made here once, from the local Lyra content. Nothing to do by hand."""


def _aegis_pistol_parts():
    # All start scripts of the editor share one namespace: everything stays inside this function.
    import os
    import unreal
    content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    if all(os.path.exists(content + "Aegis/Weapons/Pistol/SM_Pistol_%s.uasset" % n) for n in ("Frame", "Slide", "Magazine")):
        return
    if not os.path.exists(content + "Weapons/Pistol/Mesh/SK_Pistol.uasset"):
        unreal.log_warning("AEGIS: Lyra content is missing (Content/Weapons, see README): the weapons have no models")
        return

    def make():
        ns = {"__name__": "pistol_parts", "SIDEARM_RUN": False}
        exec(open(content + "../Tools/Content/setup_sidearms.py", encoding="utf-8").read(), ns)
        ns["make_parts"]()
        # The weapon was loaded with empty mesh references: load it again (nothing is saved into it).
        unreal.EditorLoadingAndSavingUtils.reload_packages([unreal.load_asset("/Game/Aegis/Data/Weapons/DA_Weapon_Pistol").get_outermost()])
        unreal.log("AEGIS: the pistol parts were made from the Lyra pistol")

    state = {"frames": 0}

    def tick(_dt):
        state["frames"] += 1
        if state["frames"] < 60 or unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
            return
        unreal.unregister_slate_post_tick_callback(state["handle"])
        make()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)


_aegis_pistol_parts()
