// GDD §14.4 Gameplay tags · native tags used by C++ (the full list is in Config/DefaultGameplayTags.ini)

#pragma once

#include "NativeGameplayTags.h"

namespace AegisTags
{
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Invulnerable);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Invulnerable_Dash);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Invulnerable_Execution);
	/** Not in GDD §14.4: set by the aegis.God console command (GDD §14.6). */
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Invulnerable_Cheat);
	/** Not in GDD §14.4 (Karahan 21.12.2026): Emre's supply lock, downed state, revive grace, boss intro (GDD §18.1-2). */
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Invulnerable_Scripted);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Chrono_Active);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(State_Overdrive_Active);

	/** Not in GDD §14.4: carries the damage amount on damage effects (SetByCaller). */
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(SetByCaller_Damage);
	/** Not in GDD §14.4: added to a damage spec when the hit was a headshot (Chrono +15 %, GDD §4.5). */
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Headshot);

	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Enemy_Role_Rusher);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Enemy_Role_Support);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Enemy_Role_GlassCannon);
	/** GDD §5.1: the Elite variant of a role. Used for director points and loot, not as the enemy's own role. */
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Enemy_Role_Elite);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Enemy_State_Staggered);

	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Loot_BioGel);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Loot_Ammo_Universal);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Loot_ArmorShard);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Loot_NanoFragment);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Loot_BioPolymerFragment);

	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type_Kinetic);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type_Energy);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type_Fire);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type_Cryo);
	AEGISCORE_API UE_DECLARE_GAMEPLAY_TAG_EXTERN(Damage_Type_Shock);
}
