# AEGIS: ZERO HOUR — Art Direction

**Owner:** Emrecan Garip (character and environment art)
**Source of truth:** `docs/GDD.md` §2 (world and characters), §7 (chapters), §11 (visual direction). If this document and the GDD disagree, the GDD wins.
**Related:** `docs/art/ASSET_LIST.md` (every asset and its status), `docs/art/ART_PIPELINE.md` (how an asset is made and imported).

---

## 1. Visual thesis

> A prototype war suit tearing through a charity that is a slaughterhouse.

Every frame must say three things:

1. **You are inside a machine.** Weight, hydraulics, titanium, visor (GDD pillar "Feel the Suit").
2. **Helios looks kind.** White, gold, posters, children's drawings.
3. **The horror is in the same frame as the kindness.** GDD §2.1: in every Helios facility the "relief" face and the atrocity are visible together. This is the main visual theme, not decoration.

## 2. The two companies

| | Aegis Bio-Dynamics (player side) | Helios Global Relief (enemy) |
|---|---|---|
| Base colours | Matte graphite `#2B2F33`, gunmetal `#4A5058` | Clean white `#F2EFE8`, warm gold `#C9A24A` |
| Accent | Ice blue `#5CC8FF` (light, visor, HUD) | Sun gold emissive `#FFC75A` |
| Shapes | Angular, faceted, minimal, function first | Smooth curves, halos, sun discs, wings |
| Logo | Shield + orbit ring | Sun disc |
| Surfaces | Brushed titanium, rubberised plates, scuffs at edges | Polished marble, gold leaf, frosted glass |
| Typography on props | Stencil, technical labels | Rounded, friendly, "trustworthy" |

Helios signage text is always the slogan **"HELIOS: A FUTURE FOR HUMANITY"** (EN) / **"HELIOS: İNSANLIK İÇİN GELECEK"** (TR).

## 3. Readability rules (GDD §11, mandatory)

These rules beat style. A model that breaks them is not finished.

| Element | Rule |
|---|---|
| **Enemy role colour** | Rusher = **orange** accents, Support = **cyan** accents, Glass Cannon = **red** laser/scope, Elite = role colour + **gold trim**. Same colours in every chapter. |
| Role shape | Rusher: hunched, forward-leaning, light armour. Support: backpack/device silhouette with antennas or drones. Glass Cannon: long weapon, scope, thin frame. Elite: bigger (×1.2–1.4 scale), one signature feature (chain, aura tank, claws, wings). |
| Pickup colours | Green (Bio-Gel), orange (ammo), blue (armour) are **reserved**. No environment light or emissive uses these exact hues near the critical path. |
| Projectiles | Enemy: red-pink. Player: white-yellow. |
| Silhouette test | Every character must be identifiable as a black silhouette at 30 m. |
| Contrast | An enemy must separate from its chapter background in a greyscale screenshot. |

## 4. Chapter palettes and moods

| Ch | Name | Dominant | Secondary | Key light | Materials | Mood words |
|---|---|---|---|---|---|---|
| 1 | Rusty Rain | Red / orange (crane & neon) | Wet asphalt black, rust | Sodium and neon spots, lightning | Rusted steel, wet concrete, tarp, rubber | Noir, wet, industrial, claustrophobic |
| 2 | White Silence | Cobalt blue | Orange emergency light | Cold top light, blinding white outside | Frosted metal, ice, insulated panels | Silent, frozen, clinical |
| 3 | Crimson Temple | Gold / crimson sandstone | Cold white server light | Volumetric sun shafts | Sandstone, brutalist concrete, server glass | Sacred, dusty, ancient vs. machine |
| 4 | Neon Abattoir | Neon purple / toxic green | Sterile white (OR lamps) | Lightning, tank glow | Wet steel, glass tanks, surgical steel | Violent, sick, storm |
| 5 | Golden Cage | White / gold | Sunset orange; red in Overdrive | Pure sunlight | Marble, gold leaf, glass, plants | Heaven that is hell |

Post-process LUTs strengthen the dominant colour per chapter (GDD §11).

## 5. Character art rules

- **Kaelen** is never shown with the helmet off (GDD §2.2). Only arms in first person; full suit only in third-person cinematic shots.
- **Kerem** appears physically only in the finale. All twist-related assets use the code name **Lantern** (GDD §3.2). No asset, file, material or comment uses "betrayal", "traitor", "villain" or similar for him.
- **Enemies are cybernetic:** blood + hydraulic fluid + sparks (GDD §4.8). Every enemy model has visible cybernetic parts (ports, plates, tubes) so the gore system reads correctly.
- **Bosses** are 1.5–2.5× a human. Weak points (GDD §7) are modelled as separate, glowing, readable parts (e.g. Malik's back hydraulic tank, Frost's nitrogen tanks, Haddad's cockpit glass).

## 6. Technical budgets (UE 5.8, 60 FPS at 1440p)

| Asset type | Triangles (LOD0) | Textures | Notes |
|---|---|---|---|
| Player FP arms | ≤ 30k | 2K PBR | Visible all the time; highest polish. |
| Hero character (Kaelen, Emre, Kerem) | 30–50k | 2K–4K PBR | Cinematic close-ups. |
| Boss | 40–60k | 2K–4K PBR | Weak points as separate material slot. |
| Regular enemy | 20–30k | 2K PBR | Up to 14 on screen (GDD §14.7). |
| Large environment prop | Nanite, 50k–500k | 2K PBR | Nanite on, collision simple. |
| Small prop | 2–10k | 1K–2K PBR | |

PBR set per material: Base Colour, Normal, ORM (Occlusion / Roughness / Metallic packed). Texel density target: 10.24 px/cm for characters, 5.12 px/cm for large props.

## 7. Naming (GDD §14.5)

`SK_` skeletal mesh, `SM_` static mesh, `M_` / `MI_` materials, `T_<Asset>_<Map>` textures (`_D`, `_N`, `_ORM`, `_E`).

Examples: `SK_Boss_Malik`, `SK_Ch1_Fedai`, `SM_Port_Container_40ft`, `T_Port_Container_40ft_D`.

Folders: characters in `/Game/Aegis/Characters/<Group>/<Name>/`, Chapter 1 environment in `/Game/Aegis/Environment/Port/`.

## 8. References (mood, not content)

Doom Eternal (enemy readability, arena props), Ultrakill (chapter atmospheres), Trepang2 / F.E.A.R. (gritty military sci-fi), Deus Ex: Human Revolution (black-gold corporate aesthetic for Helios), Dead Space (diegetic suit feel). Nothing is copied; references guide tone only.
