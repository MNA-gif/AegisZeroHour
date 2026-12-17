# AEGIS: ZERO HOUR — Art Pipeline

**Owner:** Emrecan Garip
How a character or environment asset goes from idea to a playable asset in Unreal Engine 5.8. Art rules: `docs/art/ART_DIRECTION.md`. Status of every asset: `docs/art/ASSET_LIST.md`.

---

## 1. Tools

| Step | Tool | Why |
|---|---|---|
| Concept / brief | GDD + this repo's art docs | One written brief per asset (prompt, role colour, budget). |
| 3D generation | **Tripo Studio** (HD v3.1, PBR, via the Tripo MCP connector driven by Claude) | Fast textured base meshes for a 5-chapter game made by a student team. |
| Rigging | Tripo auto-rig, `unreal` skeleton convention | Humanoid skeleton that UE's IK Retargeter maps automatically. |
| Clean-up (when needed) | Blender 4.x | Pivot, scale, material slot split, weak-point separation, decimation. |
| Import / setup | `Tools/Content/import_tripo_assets.py` (UE Python, VibeUE) | Repeatable import: folders, names, materials, Nanite, collision. |
| Verification | PIE + `capture_image` screenshots | Silhouette, role colour and scale checked in game, not only in the viewer. |

AI generation is used as a **base**. Every asset is reviewed against the art rules (silhouette, role colour, scale, triangle budget) and is regenerated or fixed until it passes. Prompts are kept in `ASSET_LIST.md` so every asset can be reproduced.

## 2. Character workflow

1. **Brief:** GDD identity + role → prompt. Characters are generated in a **T-pose**, facing +X, with nothing held in the hands (weapons are separate actors in the game).
2. **Generate:** Tripo HD v3.1, PBR on, 2K textures, face limit 20–50k (see budgets in ART_DIRECTION §6).
3. **Review:** preview image checked for: T-pose clean, hands open, role colour visible, no fused geometry between arms and body. Fail → new prompt, new idempotency key.
4. **Rig:** Tripo rig, topology `biped`, spec `unreal`.
5. **Export:** FBX, embedded textures → `Tools/Content/Models/Tripo/Characters/<Name>/SK_<Name>.fbx`. The FBX files are not committed (Git LFS quota); the imported `.uasset` files are. `Tools/Content/Models/Tripo/README.md` says how to download them again.
6. **Import in UE:** `import_tripo_assets.py` creates `SK_<Name>` and its skeleton in `/Game/Aegis/Characters/<Group>/<Name>/`, and gives the mesh its own `MI_<Name>` of `M_TripoPBR` (Tripo's own `tripo_mat_*` names collide between assets).
7. **Animation:** the existing enemy Anim Blueprints (Paragon skeletons) are reused through IK Retargeters (`RTG_<Hero>_To_Tripo`, one per Paragon hero: Kallari, Murdock, Belica, and Steel / Grux / Howitzer for the heavies). All 31 Tripo characters share one skeleton (`SK_Ch1_Fedai_Skeleton`), so one retarget serves every enemy. Scripts: `setup_tripo_enemies.py`, `setup_heavy_anims.py`.
8. **Hook up:** `setup_tripo_enemies.py` sets `CharacterMesh` + `AnimClass` in each enemy / boss Data Asset (`UAegisEnemyData`). No code change needed.
9. **Ragdoll:** one shared physics asset `PA_Ragdoll_Tripo`, built with the rules of `Tools/Content/build_ragdolls.py`.
10. **Check in PIE:** walk, attack telegraph, glory kill, dismemberment and ragdoll. Screenshot each.

## 3. Environment workflow

1. Modular where the layout needs it (the grey box kit in `Tools/Env/build_port_kit.py` stays as collision/blockout); Tripo props are **dressing and hero props** on top of the grey box.
2. Tripo HD v3.1, PBR, real-world scale in the prompt; pivot bottom-centre (Tripo default).
3. Export FBX → `Tools/Content/Models/Tripo/Environment/<Chapter>/SM_<Name>.fbx`.
4. Import: Nanite on for props over 20k triangles, simple box/convex collision, `MI_` per material.
5. Replace grey box meshes by name in the chapter builder script, or place by hand and keep the builder as layout reference.

## 4. Quality checklist (per asset, before "done")

- [ ] Matches GDD description and ART_DIRECTION (palette, role colour, shape language).
- [ ] Correct real-world scale (human = 180 cm, container = 12.2 × 2.4 × 2.6 m).
- [ ] Within triangle budget; textures 2K PBR (BC / N / ORM).
- [ ] Clean T-pose, rig deforms without tearing at shoulders, elbows, knees.
- [ ] Imported with the right name and folder; no unused materials.
- [ ] Seen in PIE in the chapter's lighting, screenshot attached to the PROGRESS entry.
- [ ] Twist rule (GDD §3.2) respected in names and comments.

## 5. Reproducibility

Every Tripo generation is logged in `ASSET_LIST.md` with its prompt key, Tripo task ID, model version and settings. Re-running the same prompt with a new idempotency key regenerates a variant; the logged one is the approved version.
