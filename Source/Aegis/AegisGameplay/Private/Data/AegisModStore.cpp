// GDD §4.11 / §4.12 Workbench · UAegisModSubsystem

#include "Data/AegisModStore.h"
#include "Economy/AegisEconomySubsystem.h"
#include "AegisGameplay.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"

UAegisModSubsystem* UAegisModSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UAegisModSubsystem>() : nullptr;
}

FAegisModStats UAegisModSubsystem::GetArmorStatsFor(const UObject* WorldContext)
{
	const UAegisModSubsystem* Mods = Get(WorldContext);
	return Mods ? Mods->GetArmorStats() : FAegisModStats();
}

void UAegisModSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	ScanMods();
}

void UAegisModSubsystem::ScanMods()
{
	AllMods.Reset();
	FAssetRegistryModule& Module = FModuleManager::LoadModuleChecked<FAssetRegistryModule>(TEXT("AssetRegistry"));
	TArray<FAssetData> Assets;
	Module.Get().GetAssetsByPath(TEXT("/Game/Aegis/Data/Mods"), Assets, /*bRecursive*/ true);
	for (const FAssetData& Asset : Assets)
	{
		if (UAegisModData* Mod = Cast<UAegisModData>(Asset.GetAsset()))
		{
			AllMods.Add(Mod);
		}
	}
	AllMods.Sort([](const UAegisModData& A, const UAegisModData& B)
	{
		if (A.Category != B.Category) { return A.Category < B.Category; }
		if (A.WeaponId != B.WeaponId) { return A.WeaponId.LexicalLess(B.WeaponId); }
		if (A.Cost != B.Cost) { return A.Cost < B.Cost; }
		return A.ModId.LexicalLess(B.ModId);
	});
	UE_LOG(LogAegisGameplay, Log, TEXT("Mods: %d found"), AllMods.Num());
}

TArray<UAegisModData*> UAegisModSubsystem::GetModsForWeapon(FName WeaponId) const
{
	TArray<UAegisModData*> Out;
	for (UAegisModData* Mod : AllMods)
	{
		if (Mod->Category == EAegisModCategory::Weapon && Mod->WeaponId == WeaponId) { Out.Add(Mod); }
	}
	return Out;
}

TArray<UAegisModData*> UAegisModSubsystem::GetArmorMods() const
{
	TArray<UAegisModData*> Out;
	for (UAegisModData* Mod : AllMods)
	{
		if (Mod->Category == EAegisModCategory::Armor) { Out.Add(Mod); }
	}
	return Out;
}

UAegisModData* UAegisModSubsystem::FindMod(FName ModId) const
{
	for (UAegisModData* Mod : AllMods)
	{
		if (Mod->ModId == ModId) { return Mod; }
	}
	return nullptr;
}

void UAegisModSubsystem::SetActive(FName ModId, bool bActive)
{
	if (!Owned.Contains(ModId)) { return; }
	if (bActive) { Disabled.Remove(ModId); } else { Disabled.Add(ModId); }
}

EAegisModBuyResult UAegisModSubsystem::CanBuy(const UAegisModData* Mod) const
{
	if (!Mod || !AllMods.Contains(Mod)) { return EAegisModBuyResult::UnknownMod; }
	if (Owned.Contains(Mod->ModId)) { return EAegisModBuyResult::AlreadyOwned; }
	if (!Mod->RequiredMod.IsNone() && !Owned.Contains(Mod->RequiredMod)) { return EAegisModBuyResult::MissingRequired; }
	const UAegisEconomySubsystem* Economy = GetGameInstance() ? GetGameInstance()->GetSubsystem<UAegisEconomySubsystem>() : nullptr;
	if (!Economy) { return EAegisModBuyResult::NotEnoughResources; }
	const bool bWeapon = Mod->Category == EAegisModCategory::Weapon;
	return Economy->CanAfford(bWeapon ? Mod->Cost : 0, bWeapon ? 0 : Mod->Cost) ? EAegisModBuyResult::Bought : EAegisModBuyResult::NotEnoughResources;
}

EAegisModBuyResult UAegisModSubsystem::Buy(const UAegisModData* Mod)
{
	const EAegisModBuyResult Check = CanBuy(Mod);
	if (Check != EAegisModBuyResult::Bought)
	{
		return Check;
	}
	UAegisEconomySubsystem* Economy = GetGameInstance()->GetSubsystem<UAegisEconomySubsystem>();
	const bool bWeapon = Mod->Category == EAegisModCategory::Weapon;
	if (!Economy->Spend(bWeapon ? Mod->Cost : 0, bWeapon ? 0 : Mod->Cost))
	{
		return EAegisModBuyResult::NotEnoughResources;
	}
	Owned.Add(Mod->ModId);
	UE_LOG(LogAegisGameplay, Log, TEXT("Workbench: bought %s (%d %s)"), *Mod->ModId.ToString(), Mod->Cost, bWeapon ? TEXT("Nano-Alloy") : TEXT("Bio-Polymer"));
	OnModBought.Broadcast(Mod);
	return EAegisModBuyResult::Bought;
}

void UAegisModSubsystem::Grant(FName ModId)
{
	if (const UAegisModData* Mod = FindMod(ModId))
	{
		if (!Owned.Contains(ModId))
		{
			Owned.Add(ModId);
			OnModBought.Broadcast(Mod);
		}
	}
}

void UAegisModSubsystem::GrantAll()
{
	for (const UAegisModData* Mod : AllMods) { Grant(Mod->ModId); }
}

void UAegisModSubsystem::ResetMods()
{
	Owned.Reset();
	Disabled.Reset();
}

void UAegisModSubsystem::SetOwnedIds(const TArray<FName>& Ids)
{
	Owned.Reset();
	for (FName Id : Ids) { if (FindMod(Id)) { Owned.Add(Id); } }
}

FAegisModStats UAegisModSubsystem::GetWeaponStats(FName WeaponId) const
{
	FAegisModStats Out;
	for (const UAegisModData* Mod : AllMods)
	{
		if (Mod->Category == EAegisModCategory::Weapon && Mod->WeaponId == WeaponId && IsActive(Mod->ModId))
		{
			Out.Combine(Mod->Stats);
		}
	}
	return Out;
}

FAegisModStats UAegisModSubsystem::GetStatsWith(FName WeaponIdOrArmor, FName ExtraModId) const
{
	const bool bArmor = WeaponIdOrArmor == FName("Armor");
	FAegisModStats Out;
	for (const UAegisModData* Mod : AllMods)
	{
		const bool bMine = bArmor ? Mod->Category == EAegisModCategory::Armor : (Mod->Category == EAegisModCategory::Weapon && Mod->WeaponId == WeaponIdOrArmor);
		if (bMine && (IsActive(Mod->ModId) || Mod->ModId == ExtraModId))
		{
			Out.Combine(Mod->Stats);
		}
	}
	return Out;
}

int32 UAegisModSubsystem::GetWeaponPowerLevel(FName WeaponId) const
{
	int32 N = 0;
	for (const UAegisModData* Mod : AllMods)
	{
		N += (Mod->Category == EAegisModCategory::Weapon && Mod->WeaponId == WeaponId && IsActive(Mod->ModId)) ? 1 : 0;
	}
	return N;
}

FAegisModStats UAegisModSubsystem::GetArmorStats() const
{
	FAegisModStats Out;
	for (const UAegisModData* Mod : AllMods)
	{
		if (Mod->Category == EAegisModCategory::Armor && IsActive(Mod->ModId))
		{
			Out.Combine(Mod->Stats);
		}
	}
	return Out;
}
