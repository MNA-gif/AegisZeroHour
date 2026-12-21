// GDD §14.4 Gameplay tags

#include "AegisGameplayTags.h"

namespace AegisTags
{
	UE_DEFINE_GAMEPLAY_TAG(State_Invulnerable, "State.Invulnerable");
	UE_DEFINE_GAMEPLAY_TAG(State_Invulnerable_Dash, "State.Invulnerable.Dash");
	UE_DEFINE_GAMEPLAY_TAG(State_Invulnerable_Execution, "State.Invulnerable.Execution");
	UE_DEFINE_GAMEPLAY_TAG(State_Invulnerable_Cheat, "State.Invulnerable.Cheat");
	UE_DEFINE_GAMEPLAY_TAG(State_Invulnerable_Scripted, "State.Invulnerable.Scripted");
	UE_DEFINE_GAMEPLAY_TAG(State_Chrono_Active, "State.Chrono.Active");
	UE_DEFINE_GAMEPLAY_TAG(State_Overdrive_Active, "State.Overdrive.Active");

	UE_DEFINE_GAMEPLAY_TAG(SetByCaller_Damage, "SetByCaller.Damage");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Headshot, "Damage.Headshot");

	UE_DEFINE_GAMEPLAY_TAG(Enemy_Role_Rusher, "Enemy.Role.Rusher");
	UE_DEFINE_GAMEPLAY_TAG(Enemy_Role_Support, "Enemy.Role.Support");
	UE_DEFINE_GAMEPLAY_TAG(Enemy_Role_GlassCannon, "Enemy.Role.GlassCannon");
	UE_DEFINE_GAMEPLAY_TAG(Enemy_Role_Elite, "Enemy.Role.Elite");
	UE_DEFINE_GAMEPLAY_TAG(Enemy_State_Staggered, "Enemy.State.Staggered");

	UE_DEFINE_GAMEPLAY_TAG(Loot_BioGel, "Loot.BioGel");
	UE_DEFINE_GAMEPLAY_TAG(Loot_Ammo_Universal, "Loot.Ammo.Universal");
	UE_DEFINE_GAMEPLAY_TAG(Loot_ArmorShard, "Loot.ArmorShard");
	UE_DEFINE_GAMEPLAY_TAG(Loot_NanoFragment, "Loot.NanoFragment");
	UE_DEFINE_GAMEPLAY_TAG(Loot_BioPolymerFragment, "Loot.BioPolymerFragment");

	UE_DEFINE_GAMEPLAY_TAG(Damage_Type, "Damage.Type");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Type_Kinetic, "Damage.Type.Kinetic");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Type_Energy, "Damage.Type.Energy");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Type_Fire, "Damage.Type.Fire");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Type_Cryo, "Damage.Type.Cryo");
	UE_DEFINE_GAMEPLAY_TAG(Damage_Type_Shock, "Damage.Type.Shock");
}
