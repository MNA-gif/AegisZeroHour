# AEGIS: ZERO HOUR — Design

How the game should play, look and sound, on a few pages. It was put together on 24.12.2026 from the documents we worked with:
the [game design document](GDD.md) (Turkish, every number and scene), the [art direction](art/ART_DIRECTION.md) and the level
documents in [levels/](levels/). If this page and the GDD disagree, the GDD wins. For the content of Chapter 4,
[levels/Ch4_NeonAbattoir.md](levels/Ch4_NeonAbattoir.md) wins.

## 1. The game in one sentence

The leader of a special unit, wearing the most advanced combat suit in the world, tears down the facilities of a biotech cartel to
rescue a kidnapped childhood friend.

Genre: fast first-person shooter, single player, linear, four chapters. PC, Unreal Engine 5.8, C++.

## 2. Pillars

A feature that serves none of these four is cut (GDD §1.2).

| Pillar | What it means in the game |
|---|---|
| **Feel the suit** | Weight, hydraulics, titanium, visor: heavy landings, a ground slam that grows with the height, armour plates, a HUD inside the helmet |
| **Momentum is life** | Standing still is death: dash, slide, double jump; health and ammunition come from enemies, not from waiting |
| **Two ways, one goal** | Stealth (light, noise, silent kills, suppressor) and open attack are both rewarded |
| **Trust nobody** | The story puts every voice on the radio to the test |

## 3. Core loop

```text
 enter an area  ->  scout or attack  ->  fight on the move  ->  stagger an enemy  ->  glory kill
      ^                                                                                  |
      |                                                                                  v
 next area  <-  workbench: spend alloy and polymer  <-  arena cleared  <-  health, armour, ammo, Chrono energy
```

- **Health does not come back by itself.** Armour comes back only from glory kills and silent kills, so a hurt player has to go closer.
- **Drops follow need:** below 35 % health the game drops Bio-Gel, below 45 % ammunition it drops magazines (GDD §4.7).
- **Chrono-Reflex** slows the world to a quarter while the player stays at full speed. Kills fill it, a glory kill fills the most.
- **Upgrades are scarce:** five weapons with three mods each, and armour mods. The materials lie in hidden caches.
- At the end of a chapter a report grades style, time and secrets.

## 4. Combat

| Enemy role | Colour | Threat | Answer |
|---|---|---|---|
| Rusher | Orange | Runs at the player from the sides | Shotgun, slide kick, Chrono-Reflex |
| Support | Cyan | Makes up to four allies stronger | Kill first |
| Glass Cannon | Red laser | One heavy shot, announced for 1.2 s | Dash, head shot, silent kill |
| Elite | Role colour and gold | More health and one ability of its own | Depends on the ability |

Rules that keep it fair (GDD §5.2): at most three ranged and two close attackers at a time, enemies off the screen do half damage and
warn by sound, nobody spawns in the player's sight.

| Weapon | Type | Best for |
|---|---|---|
| Wraith | Submachine gun | Start weapon, close and middle range |
| Breacher | Automatic shotgun | Close range, throws bodies back |
| Kodiak | Assault rifle | Middle and long range |
| Vektor | Pulse rifle with a gravity wave | Shields, throwing things and enemies |
| ARC-9 | Arc cannon | Groups |

**Bosses.** Every boss has one attack that nobody else has (GDD §21.8, §21.9): Malik drops containers and burns the ground, Frost
freezes the player, Kolos is a machine 40 m tall, the twins sweep the arena with the current between them, Seraphim fights on wings of light.

## 5. Chapters

| | Place | Colour | Mood |
|---|---|---|---|
| 1 Rusty Rain | Harbour at night | Red and orange on wet black | Noir, wet, narrow |
| 2 White Silence | Glacier and cryo station | Cobalt blue, orange emergency light | Silent, frozen, clinical |
| 3 Crimson Temple | Dig, temple and server hall | Gold and crimson, cold server light | Sacred, dusty, old against machine |
| 4 Neon Abattoir | Factory, then the garden above the clouds | Purple and toxic green, then white and gold | Sick and violent, then a false heaven |

Chapter 5 of the GDD did not fit in the time we had. Its ending was moved into the last part of Chapter 4.

Level rules (GDD §4.15, §7.0): a fight area has a stealth way and an open way, except bosses and defence scenes. The first arena after a
new weapon suits that weapon. Warm lights show the main way, cold blue ones the stealth way. A checkpoint stands at the start and end of
every arena and before every boss, a workbench at the start of a chapter and before its boss.

## 6. Visual rules

- **Two companies.** Aegis (player): graphite and gunmetal, ice blue `#5CC8FF`, angular. Helios (enemy): white and gold, smooth curves,
  friendly signs. In every Helios place the kind face and the cruelty are in the same picture.
- **Readability beats style.** Role colours never change between chapters. Green, orange and blue glow belong to health, ammunition and
  armour. Enemy shots are red-pink, the player's are white-yellow. Every character can be told by the outline at 30 m.
- **No colour over a whole body.** A coming hit is announced by a small yellow flare on the striking hand or the muzzle.
- **Every impact has at least three layers** (flash, particles, dust or smoke) and carries light and sound.
- **Animation has weight:** wind-up, speed, impact, overshoot, rest. Large masses start and stop slowly.

## 7. HUD and menus

The HUD is part of the helmet (GDD §12, §21.12).

- **Perspective:** health and armour bottom left, weapon bottom right, each panel turned 23 degrees into the depth.
- **Movement:** the panels lag behind the camera with a spring, sink on a landing, shake and split into red and cyan on a hit. The
  crosshair never moves. The setting "camera shake" calms all of it.
- **Vitals:** 20 cells with a trail of what was lost, armour plates that break off, a red pulse at low health.
- **Weapon:** outline of the weapon, one mark per round, falling cases, reload sweep.
- **Centre:** Chrono and dash in an arc under the crosshair, so the eyes stay in the middle.
- **One language for everything:** panels with cut corners, drawn icons, thin light lines, key caps. Font: Rajdhani (OFL).
- **Loading screen:** picture of the chapter, name, field notes and the real progress.
- **Accessibility:** colour-blind modes, size of subtitles, less flicker, hold or toggle, game speed, violence filter.

## 8. Sound

Weapons and hits come first in the mix, voices stay readable over the music. The music changes with the state: explore, tension, fight,
boss. Silence is used on purpose. Recordings are preferred over synthetic sounds; sources are listed in `ThirdPartyLicenses/`.

## 9. Limits

No open world, multiplayer, microtransactions, wall running, grappling hook or vehicles to drive (GDD §1.4).

References for feel, not for content: Doom Eternal, Ultrakill, Trepang2, F.E.A.R., Half-Life 2, Crysis (HUD).
