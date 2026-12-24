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


def _aegis_boss_clips():
    """Kastor and Vural walk with clips retargeted from Paragon: Kallari. The pack may not go into a public repository, so they are made here once."""
    import os
    import unreal
    content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    if os.path.exists(content + "Aegis/Characters/Shared/Loco/Kallari/Sprint_Kal.uasset"):
        return
    if not os.path.isdir(content + "ParagonKallari"):
        unreal.log_warning("AEGIS: Paragon: Kallari is missing (see README): the bosses Kastor and Vural have no steps")
        return

    def make():
        ns = {"__name__": "boss_clips", "STEPS": ()}
        exec(open(content + "../Tools/Content/setup_boss_moves.py", encoding="utf-8").read(), ns)
        ns["step_clips"]()
        folder = "/Game/Aegis/Characters/Shared/Loco/Kallari"
        for a in unreal.EditorAssetLibrary.list_assets(folder):
            unreal.EditorAssetLibrary.save_asset(a, False)
        # The walking sets were loaded with empty clips: load them again (nothing is saved into them).
        unreal.EditorLoadingAndSavingUtils.reload_packages([unreal.load_asset("/Game/Aegis/Characters/Bosses/%s/DA_Loco_%s" % (b, b)).get_outermost() for b in ("Kastor", "Vural")])
        unreal.log("AEGIS: the steps of Kastor and Vural were made from Paragon: Kallari")

    state = {"frames": 0}

    def tick(_dt):
        state["frames"] += 1
        if state["frames"] < 90 or unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
            return
        unreal.unregister_slate_post_tick_callback(state["handle"])
        make()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)


_aegis_boss_clips()


def _aegis_glory_clips():
    """The Tank and the repair drone fall with death clips taken as they are from the Paragon packs; the same rule: made here once."""
    import os
    import unreal
    content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    clips = [("Rusher", "Back"), ("Rusher", "Face"), ("Support", "Back")]
    if all(os.path.exists(content + "Aegis/Characters/Enemies/%s/Animations/A_%s_GloryFall_%s.uasset" % (r, r, s)) for r, s in clips):
        return
    if not (os.path.isdir(content + "ParagonKallari") and os.path.isdir(content + "ParagonLtBelica")):
        unreal.log_warning("AEGIS: the Paragon packs are missing (see README): the Tank and the repair drone have no execution falls")
        return

    def make():
        ns = {"__name__": "glory_clips", "CLIPS_ONLY": True}
        exec(open(content + "../Tools/Content/setup_glory_falls.py", encoding="utf-8").read(), ns)
        ns["raw_clips"]()
        # Montages that were loaded with empty clips: load them again (nothing is saved into them).
        unreal.EditorLoadingAndSavingUtils.reload_packages([unreal.load_asset("/Game/Aegis/Characters/Enemies/%s/Animations/AM_%s_GloryFall_%s" % (r, r, s)).get_outermost() for r, s in clips])
        unreal.log("AEGIS: the execution falls were made from the Paragon packs")

    state = {"frames": 0}

    def tick(_dt):
        state["frames"] += 1
        if state["frames"] < 120 or unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
            return
        unreal.unregister_slate_post_tick_callback(state["handle"])
        make()

    state["handle"] = unreal.register_slate_post_tick_callback(tick)


_aegis_glory_clips()


def _aegis_emre_body():
    """Emre's body comes from the Fab pack Survival Character, which may not go into a public repository: made here once. Without the pack he keeps SK_Emre."""
    import os
    import unreal
    content = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    if os.path.exists(content + "Aegis/Characters/Companions/Emre/Survival/SK_Emre_Survival.uasset"):
        return
    if not os.path.isdir(content + "Survival_Character"):
        unreal.log_warning("AEGIS: Survival Character is missing (see README): Emre keeps his old body")
        return
    state = {"frames": 0}

    def tick(_dt):
        state["frames"] += 1
        if state["frames"] < 150 or unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():
            return
        unreal.unregister_slate_post_tick_callback(state["handle"])
        exec(compile(open(content + "../Tools/Content/make_emre_survival.py", encoding="utf-8").read(), "make_emre_survival.py", "exec"), {"__name__": "emre_body"})

    state["handle"] = unreal.register_slate_post_tick_callback(tick)


_aegis_emre_body()
