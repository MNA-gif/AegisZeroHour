# Paragon: Kallari (Epic Games)

- **Used for:** Rusher enemy model and animations (Ch1 Cartel placeholder art, GDD §5.1)
- **Source:** Fab (fab.com), "Paragon: Kallari", added to the project by Nebil through the Epic Launcher on 09.12.2026
- **Folder:** `Content/ParagonKallari/` (2.2 GB, unchanged); copies we made: `Content/Aegis/Characters/Enemies/Rusher/ABP_Enemy_Rusher`, `Animations/A_Rusher_*`, `Animations/AM_Rusher_*`, and limb pieces cut from the Kallari mesh by `Tools/Content/make_gibs.py`: `Rusher/Gibs/SM_Rusher_Gib_*` (derived assets, same licence)
- **Licence:** Epic Content (Fab Standard License): free to use in Unreal Engine projects, including commercial ones. The raw assets must NOT be redistributed outside a game build (no public repo with the source files, no asset packs).
- **Repo note:** keep `Content/ParagonKallari/` out of any public repository; team members add the pack from Fab themselves.
- **Steps of the bosses Kastor and Vural** (`Content/Aegis/Characters/Shared/Loco/Kallari/*_Kal`): 11 clips retargeted by `Tools/Content/setup_boss_moves.py` (`clips`). Not in the repository; `Content/Python/init_unreal.py` makes them on every computer that has the pack.
