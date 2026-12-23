// GDD §6.2 / §21.12 Thermal view (see header)

#include "Weapons/AegisThermalSubsystem.h"
#include "AegisPlayerCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/MeshComponent.h"
#include "Data/AegisShotFXData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/AegisShotFX.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"

UAegisThermalSubsystem* UAegisThermalSubsystem::GetThermal(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<UAegisThermalSubsystem>() : nullptr;
}

bool UAegisThermalSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UAegisThermalSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisThermalSubsystem, STATGROUP_Tickables);
}

void UAegisThermalSubsystem::SetWarm(AAegisEnemyBase* Enemy, bool bOn)
{
	auto Set = [bOn](UMeshComponent* M) { if (M->bRenderCustomDepth != bOn) { M->SetRenderCustomDepth(bOn); } };
	Enemy->ForEachComponent<UMeshComponent>(true, Set);
	if (AActor* Head = Enemy->GetHeadActor()) { Head->ForEachComponent<UMeshComponent>(true, Set); }   // Malik's head is an actor of its own
}

void UAegisThermalSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const AAegisPlayerCharacter* Player = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	const UAegisWeaponInventoryComponent* Inventory = Player ? Player->FindComponentByClass<UAegisWeaponInventoryComponent>() : nullptr;
	const AAegisWeaponBase* Weapon = Inventory ? Inventory->GetCurrentWeapon() : nullptr;
	const bool bOn = Weapon && Weapon->IsThermalActive();
	if (!bOn && Amount <= 0.f) { return; }

	const float Real = DeltaTime / FMath::Max(0.05f, UGameplayStatics::GetGlobalTimeDilation(this));
	Amount = FMath::Clamp(Amount + (bOn ? Real / 0.12f : -Real / 0.09f), 0.f, 1.f);
	UCameraComponent* Cam = Player ? Player->FindComponentByClass<UCameraComponent>() : nullptr;
	if (Cam && Camera.Get() != Cam)
	{
		const UAegisShotFXData* Look = AegisShotFX::Data();
		if (UMaterialInterface* M = Look ? Look->ThermalMaterial.Get() : nullptr)
		{
			View = UMaterialInstanceDynamic::Create(M, this);
			Cam->PostProcessSettings.WeightedBlendables.Array.Add(FWeightedBlendable(0.f, View));
		}
		Camera = Cam;
	}
	if (Cam && View)
	{
		for (FWeightedBlendable& B : Cam->PostProcessSettings.WeightedBlendables.Array) { if (B.Object == View) { B.Weight = Amount > 0.f ? 1.f : 0.f; } }
		View->SetScalarParameterValue(TEXT("Amount"), Amount);
	}

	if (Amount > 0.f)
	{
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			// New gear (helmets, shields) can come on at any time: every body is looked at again; that is only a flag test per mesh.
			const bool bWarm = !It->IsDead() && !It->IsBuried() && !It->IsHidden();
			if (bWarm) { SetWarm(*It, true); Warm.Add(*It); }
			else if (Warm.Remove(*It) > 0) { SetWarm(*It, false); }
		}
	}
	else
	{
		for (const TWeakObjectPtr<AAegisEnemyBase>& E : Warm) { if (AAegisEnemyBase* Enemy = E.Get()) { SetWarm(Enemy, false); } }
		Warm.Reset();
	}
}
