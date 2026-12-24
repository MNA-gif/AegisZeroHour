# MH-6 Little Bird Helicopter Animated (Hephaestus Studio)

- Source: Fab, https://www.fab.com/listings/7a886b27-287f-44be-9e77-1450cae1a445 (FBX zip, 27.4 MB).
- Licence: Fab Standard License (free listing). The EULA was accepted by Nebil on fab.com on 20.12.2026.
- Where: `Content/Aegis/Vehicles/MH6/` (meshes git-ignored: Fab content must not go into the repo). Our own materials `Content/Aegis/Vehicles/MH6/Materials/MI_MH6_*` (children of `M_AegisProp`, the FBX textures did not import) are in the repo.
- Used in: `DA_HelipadScene_Ch1` (Body = `SM_MH6_Body`, MainRotor = `SM_MH6_MainRotor`, RotorHub = `SM_MH6_RotorHub`, TailRotor = `SM_MH6_TailRotor`): the evac helicopter of the Chapter 1 helipad scene.
- A member without it: download the listing from Fab, import `Helicopter.fbx` into `/Game/Aegis/Vehicles/MH6/Parts` (static meshes, combine off), rename the four meshes as above, move them to `/Game/Aegis/Vehicles/MH6/` and assign the `MI_MH6_*` materials, then run `Tools/Content/setup_mh6_materials.py` (black windows). Without the meshes the scene still plays (Emre, lines, cut) with no helicopter visible.
