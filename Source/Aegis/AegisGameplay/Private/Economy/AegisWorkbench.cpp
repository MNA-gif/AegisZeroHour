// GDD §4.11 Workbench / §4.12 Mods · AAegisWorkbench

#include "Economy/AegisWorkbench.h"
#include "Data/AegisModData.h"
#include "Data/AegisModStore.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Data/AegisWeaponData.h"
#include "Data/AegisFeelTuning.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplay.h"
#include "Data/AegisEconomyTuning.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

TWeakObjectPtr<AAegisWorkbench> AAegisWorkbench::OpenBench;

AAegisWorkbench::AAegisWorkbench()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Mesh->SetStaticMesh(Cube.Object);
	}
	Mesh->SetRelativeScale3D(FVector(1.6f, 0.8f, 0.9f));
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Mesh->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
	Tabs = { FName("Wraith"), FName("Breacher"), FName("Kodiak"), FName("Vektor"), FName("ARC9"), FName("Armor") };
}

void AAegisWorkbench::BeginPlay()
{
	Super::BeginPlay();
}

void AAegisWorkbench::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bOpen) { CloseMenu(); }
	Super::EndPlay(Reason);
}

float AAegisWorkbench::GetInteractHoldTime(const AAegisPlayerCharacter* Player) const
{
	return 0.4f;
}

AAegisWorkbench* AAegisWorkbench::GetOpenBench(const UObject* /*WorldContext*/)
{
	return OpenBench.Get();
}

FText AAegisWorkbench::GetTabName(int32 Index) const
{
	if (!Tabs.IsValidIndex(Index)) { return FText::GetEmpty(); }
	static const TMap<FName, FText> Names = {
		{ FName("Wraith"), NSLOCTEXT("Aegis", "TabWraith", "VX-9 WRAITH") }, { FName("Breacher"), NSLOCTEXT("Aegis", "TabBreacher", "BREACHER") },
		{ FName("Kodiak"), NSLOCTEXT("Aegis", "TabKodiak", "KODIAK") }, { FName("Vektor"), NSLOCTEXT("Aegis", "TabVektor", "VEKTOR") },
		{ FName("ARC9"), NSLOCTEXT("Aegis", "TabArc9", "ARC-9") }, { FName("Armor"), NSLOCTEXT("Aegis", "TabArmor", "ARMOR") } };
	const FText* N = Names.Find(Tabs[Index]);
	return N ? *N : FText::FromName(Tabs[Index]);
}

int32 AAegisWorkbench::GetTabSlot(int32 Index) const
{
	const AAegisPlayerCharacter* P = User.Get();
	const UAegisWeaponInventoryComponent* Inv = P ? P->GetWeaponInventory() : nullptr;
	for (int32 i = 0; Inv && i < Inv->GetWeaponCount(); ++i)
	{
		const AAegisWeaponBase* W = Inv->GetWeaponInSlot(i);
		if (W && W->GetWeaponData() && W->GetWeaponData()->WeaponId == GetTabId(Index)) { return i + 1; }
	}
	return 0;
}

TArray<FAegisWorkbenchRow> AAegisWorkbench::GetRows() const
{
	TArray<FAegisWorkbenchRow> Rows;
	UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	if (!Mods || !Tabs.IsValidIndex(Tab)) { return Rows; }
	const FName TabId = Tabs[Tab];
	const TArray<UAegisModData*> List = TabId == FName("Armor") ? Mods->GetArmorMods() : Mods->GetModsForWeapon(TabId);
	for (const UAegisModData* Mod : List)
	{
		FAegisWorkbenchRow Row;
		Row.ModId = Mod->ModId;
		Row.Name = Mod->DisplayName;
		Row.Description = Mod->Description;
		Row.Cost = Mod->Cost;
		Row.bArmor = Mod->Category == EAegisModCategory::Armor;
		Row.bOwned = Mods->IsOwned(Mod->ModId);
		Row.bActive = Mods->IsActive(Mod->ModId);
		Row.bLocked = !Mod->RequiredMod.IsNone() && !Mods->IsOwned(Mod->RequiredMod);
		Row.bAffordable = Mods->CanBuy(Mod) == EAegisModBuyResult::Bought;
		Rows.Add(Row);
	}
	return Rows;
}

void AAegisWorkbench::OpenMenu(AAegisPlayerCharacter* Player)
{
	if (bOpen || !Player) { return; }
	bOpen = true;
	User = Player;
	Selection = 0;
	Message = FText::GetEmpty();
	OpenBench = this;
	bWasPaused = UGameplayStatics::IsGamePaused(this);
	UGameplayStatics::SetGamePaused(this, true);
	OpenedAt = FPlatformTime::Seconds();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Workbench] opened"));
}

void AAegisWorkbench::CloseMenu()
{
	if (!bOpen) { return; }
	bOpen = false;
	if (!bWasPaused) { UGameplayStatics::SetGamePaused(this, false); }
	if (OpenBench.Get() == this) { OpenBench.Reset(); }
	// The upgraded weapon comes to hand with a banner, so the player feels the new power at once.
	if (AAegisPlayerCharacter* P = User.Get(); P && LastUpgradedWeapon != NAME_None)
	{
		if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory())
		{
			for (int32 i = 0; i < Inv->GetWeaponCount(); ++i)
			{
				AAegisWeaponBase* W = Inv->GetWeaponInSlot(i);
				if (W && W->GetWeaponData() && W->GetWeaponData()->WeaponId == LastUpgradedWeapon)
				{
					if (Inv->GetCurrentSlot() != i) { Inv->EquipSlot(i); }
					static const TCHAR* Roman[] = { TEXT("0"), TEXT("I"), TEXT("II"), TEXT("III"), TEXT("IV"), TEXT("V") };
					const int32 Level = FMath::Clamp(W->GetPowerLevel(), 0, 5);
					P->ShowUpgradeBanner(FText::Format(NSLOCTEXT("Aegis", "UpgradeBanner", "{0} UPGRADED  -  POWER {1}"),
						GetTabName(Tabs.IndexOfByKey(LastUpgradedWeapon)), FText::FromString(Roman[Level])));
					break;
				}
			}
		}
	}
	LastUpgradedWeapon = NAME_None;
	User.Reset();
	UE_LOG(LogAegisGameplay, Log, TEXT("[Workbench] closed"));
}

int32 AAegisWorkbench::GetTabPowerLevel() const
{
	const UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	if (!Mods || !Tabs.IsValidIndex(Tab) || Tabs[Tab] == FName("Armor")) { return -1; }
	return Mods->GetWeaponPowerLevel(Tabs[Tab]);
}

float AAegisWorkbench::GetInstallFlash() const
{
	return static_cast<float>(FPlatformTime::Seconds() - InstalledAt);
}

TArray<FAegisStatLine> AAegisWorkbench::GetStatPreview() const
{
	TArray<FAegisStatLine> Lines;
	const UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	if (!Mods || !Tabs.IsValidIndex(Tab)) { return Lines; }
	const FName TabId = Tabs[Tab];
	const TArray<FAegisWorkbenchRow> Rows = GetRows();
	const FName Extra = Rows.IsValidIndex(Selection) && !Rows[Selection].bOwned ? Rows[Selection].ModId : NAME_None;
	const FAegisModStats Now = Mods->GetStatsWith(TabId, NAME_None);
	const FAegisModStats With = Mods->GetStatsWith(TabId, Extra);
	auto Add = [&Lines](const TCHAR* Label, float A, float B, float Max, bool bHigher, const TCHAR* Fmt)
	{
		FAegisStatLine L;
		L.Label = FText::FromString(Label);
		L.Current = A;
		L.Preview = B;
		L.Max = FMath::Max3(Max, A, B);
		L.bHigherIsBetter = bHigher;
		L.Format = Fmt;
		Lines.Add(L);
	};
	if (TabId == FName("Armor"))
	{
		const AAegisPlayerCharacter* P = User.Get();
		const float BaseArmor = P ? P->GetMaxArmor() - Now.ExtraArmor : 100.f;
		Add(TEXT("ARMOR"), BaseArmor + Now.ExtraArmor, BaseArmor + With.ExtraArmor, 150.f, true, TEXT("%.0f"));
		Add(TEXT("CHRONO TIME +"), Now.ChronoDurationBonus, With.ChronoDurationBonus, 2.f, true, TEXT("%.1f s"));
		Add(TEXT("CHRONO GAIN +"), Now.ChronoGainBonus * 100.f, With.ChronoGainBonus * 100.f, 30.f, true, TEXT("%.0f %%"));
		Add(TEXT("DASH CHARGES +"), Now.ExtraDashCharges, With.ExtraDashCharges, 1.f, true, TEXT("%.0f"));
		Add(TEXT("SHOCKWAVE RADIUS"), Now.ShockwaveRadiusMultiplier * 100.f, With.ShockwaveRadiusMultiplier * 100.f, 150.f, true, TEXT("%.0f %%"));
		Add(TEXT("BIO-GEL HEAL"), Now.BioGelMultiplier * 100.f, With.BioGelMultiplier * 100.f, 140.f, true, TEXT("%.0f %%"));
		Add(TEXT("MOVE NOISE"), Now.MovementNoiseMultiplier * 100.f, With.MovementNoiseMultiplier * 100.f, 100.f, false, TEXT("%.0f %%"));
		return Lines;
	}
	// Weapon tab: needs the weapon data; take it from the user's inventory.
	const UAegisWeaponData* D = nullptr;
	if (const AAegisPlayerCharacter* P = User.Get())
	{
		if (const UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory())
		{
			for (int32 i = 0; i < Inv->GetWeaponCount() && !D; ++i)
			{
				const AAegisWeaponBase* W = Inv->GetWeaponInSlot(i);
				if (W && W->GetWeaponData() && W->GetWeaponData()->WeaponId == TabId) { D = W->GetWeaponData(); }
			}
		}
	}
	if (!D) { return Lines; }
	// A removable mod (suppressor) changes no stats of its own: it costs damage and buys stealth.
	bool bSuppNow = false;
	for (const UAegisModData* M : Mods->GetModsForWeapon(TabId)) { bSuppNow |= M->bRemovable && Mods->IsActive(M->ModId); }
	const UAegisModData* ExtraMod = Extra != NAME_None ? Mods->FindMod(Extra) : nullptr;
	const bool bSuppWith = bSuppNow || (ExtraMod && ExtraMod->bRemovable);
	const float SuppNow = bSuppNow ? D->SuppressorDamageMultiplier : 1.f;
	const float SuppWith = bSuppWith ? D->SuppressorDamageMultiplier : 1.f;
	const float Shot = D->Damage * D->PelletsPerShot;
	const float Dps = Shot * D->RPM / 60.f;
	auto Reload = [D](const FAegisModStats& M) { return M.ReloadTimeOverride > 0.f ? M.ReloadTimeOverride : D->ReloadTime * M.ReloadTimeMultiplier; };
	auto Mag = [D](const FAegisModStats& M) { return static_cast<float>(M.MagazineSizeOverride > 0 ? M.MagazineSizeOverride : D->MagazineSize); };
	Add(TEXT("DAMAGE"), Shot * Now.DamageMultiplier * SuppNow, Shot * With.DamageMultiplier * SuppWith, Shot * 1.5f, true, TEXT("%.0f"));
	Add(TEXT("VS ARMOR"), Shot * Now.DamageMultiplier * Now.ArmoredDamageMultiplier * SuppNow, Shot * With.DamageMultiplier * With.ArmoredDamageMultiplier * SuppWith, Shot * 1.5f, true, TEXT("%.0f"));
	Add(TEXT("DPS"), Dps * Now.DamageMultiplier * SuppNow, Dps * With.DamageMultiplier * SuppWith, Dps * 1.5f, true, TEXT("%.0f"));
	Add(TEXT("STEALTH"), bSuppNow ? 100.f : 0.f, bSuppWith ? 100.f : 0.f, 100.f, true, TEXT("%.0f"));
	Add(TEXT("ACCURACY"), 100.f / (1.f + D->SpreadDegrees * Now.SpreadMultiplier), 100.f / (1.f + D->SpreadDegrees * With.SpreadMultiplier), 100.f, true, TEXT("%.0f"));
	Add(TEXT("STABILITY"), 100.f / (1.f + D->RecoilPitch * 4.f * Now.RecoilMultiplier), 100.f / (1.f + D->RecoilPitch * 4.f * With.RecoilMultiplier), 100.f, true, TEXT("%.0f"));
	Add(TEXT("MAGAZINE"), Mag(Now), Mag(With), D->MagazineSize * 2.f, true, TEXT("%.0f"));
	Add(TEXT("RELOAD"), Reload(Now), Reload(With), D->ReloadTime * 1.2f, false, TEXT("%.1f s"));
	if (Now.FastReloadEvery + With.FastReloadEvery > 0)
	{
		Add(TEXT("QUICK RELOAD"), Now.FastReloadEvery > 0 ? Now.FastReloadTime : Reload(Now), With.FastReloadEvery > 0 ? With.FastReloadTime : Reload(With), D->ReloadTime * 1.2f, false, TEXT("%.1f s"));
	}
	if (Now.PierceEnemies + With.PierceEnemies > 0) { Add(TEXT("PIERCE"), Now.PierceEnemies, With.PierceEnemies, 3.f, true, TEXT("%.0f")); }
	if (Now.Ricochets + With.Ricochets > 0) { Add(TEXT("RICOCHET"), Now.Ricochets, With.Ricochets, 3.f, true, TEXT("%.0f")); }
	if (Now.BurnDPS + With.BurnDPS > 0.f) { Add(TEXT("BURN DPS"), Now.BurnDPS, With.BurnDPS, 20.f, true, TEXT("%.0f")); }
	// Special mods: a line only when the weapon has (or would get) the effect.
	auto AddIf = [&Add](const TCHAR* Label, float A, float B, float Neutral, float Max, const TCHAR* Fmt)
	{
		if (!FMath::IsNearlyEqual(A, Neutral) || !FMath::IsNearlyEqual(B, Neutral)) { Add(Label, A, B, Max, true, Fmt); }
	};
	AddIf(TEXT("AIM SPEED"), 100.f / FMath::Max(Now.AimTimeMultiplier, 0.01f), 100.f / FMath::Max(With.AimTimeMultiplier, 0.01f), 100.f, 150.f, TEXT("%.0f %%"));
	AddIf(TEXT("ZOOM"), Now.AimZoomOverride > 0.f ? Now.AimZoomOverride : D->AimZoom, With.AimZoomOverride > 0.f ? With.AimZoomOverride : D->AimZoom, D->AimZoom, 4.f, TEXT("x%.1f"));
	AddIf(TEXT("THERMAL SIGHT"), Now.bThermalVision ? 100.f : 0.f, With.bThermalVision ? 100.f : 0.f, 0.f, 100.f, TEXT("%.0f"));
	AddIf(TEXT("PIERCE COVER"), Now.bPierceThinCover ? 100.f : 0.f, With.bPierceThinCover ? 100.f : 0.f, 0.f, 100.f, TEXT("%.0f"));
	AddIf(TEXT("STAGGER"), Now.StaggerTime, With.StaggerTime, 0.f, 1.5f, TEXT("%.1f s"));
	AddIf(TEXT("WAVE STUN"), Now.GravityWaveStun, With.GravityWaveStun, 0.f, 3.f, TEXT("%.1f s"));
	AddIf(TEXT("GRAVITY HOOK"), Now.bGravityHook ? 100.f : 0.f, With.bGravityHook ? 100.f : 0.f, 0.f, 100.f, TEXT("%.0f"));
	AddIf(TEXT("CHAIN TARGETS"), D->ChainTargets + Now.ChainExtraTargets, D->ChainTargets + With.ChainExtraTargets, D->ChainTargets, D->ChainTargets + 3.f, TEXT("%.0f"));
	AddIf(TEXT("SINGULARITY RADIUS"), Now.SingularityRadiusMultiplier * 100.f, With.SingularityRadiusMultiplier * 100.f, 100.f, 200.f, TEXT("%.0f %%"));
	AddIf(TEXT("SINGULARITY TIME"), Now.SingularityDurationOverride > 0.f ? Now.SingularityDurationOverride : D->SingularityDuration,
		With.SingularityDurationOverride > 0.f ? With.SingularityDurationOverride : D->SingularityDuration, D->SingularityDuration, 6.f, TEXT("%.1f s"));
	AddIf(TEXT("KILL BLAST"), Now.CapacitorBlastDamage, With.CapacitorBlastDamage, 0.f, 120.f, TEXT("%.0f"));
	return Lines;
}

void AAegisWorkbench::MoveTab(int32 Delta)
{
	Tab = (Tab + Delta + Tabs.Num()) % FMath::Max(1, Tabs.Num());
	Selection = 0;
	Message = FText::GetEmpty();
}

void AAegisWorkbench::MoveSelection(int32 Delta)
{
	const int32 N = GetRows().Num();
	if (N > 0) { Selection = (Selection + Delta + N) % N; }
	Message = FText::GetEmpty();
}

EAegisModBuyResult AAegisWorkbench::Confirm()
{
	UAegisModSubsystem* Mods = UAegisModSubsystem::Get(this);
	const TArray<FAegisWorkbenchRow> Rows = GetRows();
	if (!Mods || !Rows.IsValidIndex(Selection)) { return EAegisModBuyResult::UnknownMod; }
	const FAegisWorkbenchRow& Row = Rows[Selection];
	if (Row.bOwned)
	{
		Mods->SetActive(Row.ModId, !Row.bActive);
		Message = Row.bActive ? NSLOCTEXT("Aegis", "ModOff", "Switched off") : NSLOCTEXT("Aegis", "ModOn", "Switched on");
		return EAegisModBuyResult::Bought;
	}
	const EAegisModBuyResult Result = Mods->Buy(Mods->FindMod(Row.ModId));
	switch (Result)
	{
	case EAegisModBuyResult::Bought:
		Message = NSLOCTEXT("Aegis", "ModBought", "Installed");
		InstalledAt = FPlatformTime::Seconds();
		if (!Row.bArmor) { LastUpgradedWeapon = Tabs[Tab]; }
		if (AAegisPlayerCharacter* P = User.Get())
		{
			if (USoundBase* Snd = P->GetFeelTuning()->ModInstallSound.Get()) { UGameplayStatics::PlaySound2D(this, Snd); }
		}
		break;
	case EAegisModBuyResult::NotEnoughResources: Message = Row.bArmor ? NSLOCTEXT("Aegis", "NeedBio", "Not enough Bio-Polymer") : NSLOCTEXT("Aegis", "NeedNano", "Not enough Nano-Alloy"); break;
	case EAegisModBuyResult::MissingRequired: Message = NSLOCTEXT("Aegis", "NeedPrev", "Install the previous level first"); break;
	default: break;
	}
	return Result;
}

void AAegisWorkbench::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bOpen) { return; }
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (!PC) { return; }
	// A short grace so the E that opened the menu does not buy something at once.
	if (FPlatformTime::Seconds() - OpenedAt < 0.25) { return; }
	if (PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::Tab)) { CloseMenu(); return; }
	if (PC->WasInputKeyJustPressed(EKeys::Left) || PC->WasInputKeyJustPressed(EKeys::A)) { MoveTab(-1); }
	if (PC->WasInputKeyJustPressed(EKeys::Right) || PC->WasInputKeyJustPressed(EKeys::D)) { MoveTab(1); }
	if (PC->WasInputKeyJustPressed(EKeys::Up) || PC->WasInputKeyJustPressed(EKeys::W)) { MoveSelection(-1); }
	if (PC->WasInputKeyJustPressed(EKeys::Down) || PC->WasInputKeyJustPressed(EKeys::S)) { MoveSelection(1); }
	if (PC->WasInputKeyJustPressed(EKeys::Enter) || PC->WasInputKeyJustPressed(EKeys::E)) { Confirm(); }
}
