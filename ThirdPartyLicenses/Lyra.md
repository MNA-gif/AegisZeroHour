# Lyra Starter Game (Epic Games)

- **Used for:** first-person weapon models and weapon effects (placeholder art, GDD §6): Wraith = Lyra rifle, Breacher = Lyra shotgun
- **Source:** Fab (fab.com), "Lyra Starter Game", installed by Nebil at `../LyraStarterGame` on 09.12.2026; 88 packages (~394 MB) copied with the same `/Game/` paths so references stay valid
- **Folders copied:** `Content/Weapons/` (Rifle, Shotgun, Generic: `SM_Rifle`, `SM_Shotgun`, materials, textures), `Content/Effects/` (`NS_WeaponFire_MuzzleFlash_Rifle`, `NS_WeaponFire_Tracer`, `NS_WeaponFire_Tracer_Shotgun`, `NS_ImpactConcrete`, `NS_ImactSparksCharacter` and their materials, textures, curves and modules)
- **Licence:** Epic Content (Fab Standard License): free to use in Unreal Engine projects, including commercial ones. The raw assets must NOT be redistributed outside a game build.
- **Repo note:** keep `Content/Weapons/` and `Content/Effects/` out of any public repository.
- **Pistol (22.12.2026):** the frame, slide and magazine of the side arm are cut out of `SK_Pistol`. They are Lyra art too, so `Content/Aegis/Weapons/Pistol/` is git-ignored; `Content/Python/init_unreal.py` makes them on every computer at the first editor start.
