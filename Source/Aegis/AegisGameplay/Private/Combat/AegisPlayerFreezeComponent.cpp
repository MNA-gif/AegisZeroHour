// GDD §21.8 Warden Frost · UAegisPlayerFreezeComponent (see header)

#include "Combat/AegisPlayerFreezeComponent.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/MeshComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "EngineUtils.h"
#include "Environment/AegisPuffFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"

namespace
{
	const TCHAR* DataPath = TEXT("/Game/Aegis/Data/DA_PlayerFreeze.DA_PlayerFreeze");
	bool GColdTick = false;   // the cold's own damage is on its way
}

UAegisPlayerFreezeComponent::UAegisPlayerFreezeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

AAegisPlayerCharacter* UAegisPlayerFreezeComponent::Player() const { return Cast<AAegisPlayerCharacter>(GetOwner()); }
UAegisPlayerFreezeComponent* UAegisPlayerFreezeComponent::Find(const AActor* P) { return P ? P->FindComponentByClass<UAegisPlayerFreezeComponent>() : nullptr; }
int32 UAegisPlayerFreezeComponent::GetBlowsNeeded() const { return Data ? Data->Blows : 3; }
float UAegisPlayerFreezeComponent::GetLookScale() const { return bFrozen && Data ? Data->LookScale : 1.f; }

bool UAegisPlayerFreezeComponent::HoldsFire(const UWorld* World)
{
	const UAegisPlayerFreezeComponent* C = Find(World ? UGameplayStatics::GetPlayerPawn(World, 0) : nullptr);
	return C && (C->bFrozen || (C->Data && C->Now - C->FreeAt < C->Data->Grace));
}

bool UAegisPlayerFreezeComponent::BlocksDamage(const AActor* Target)
{
	if (GColdTick) { return false; }
	const UAegisPlayerFreezeComponent* C = Find(Target);
	return C && C->bFrozen;
}

bool UAegisPlayerFreezeComponent::FreezePlayer(AAegisPlayerCharacter* P, AActor* Source)
{
	if (!P || P->IsDead() || P->IsActionLocked()) { return false; }
	UAegisPlayerFreezeComponent* C = Find(P);
	if (!C)
	{
		C = NewObject<UAegisPlayerFreezeComponent>(P, TEXT("PlayerFreeze"));
		C->Data = LoadObject<UAegisPlayerFreezeData>(nullptr, DataPath);
		if (!C->Data) { C->Data = GetDefault<UAegisPlayerFreezeData>(); }
		C->RegisterComponent();
	}
	if (C->bFrozen || C->Now - C->FreeAt < C->Data->Immunity) { return false; }
	C->Begin(Source);
	return true;
}

void UAegisPlayerFreezeComponent::Begin(AActor* Source)
{
	AAegisPlayerCharacter* P = Player();
	bFrozen = true; From = Source; FrozenAt = Now; Blows = 0; Cracks = 0.f; DamageClock = 0.f; Flash = 0.6f;
	P->GetCharacterMovement()->StopMovementImmediately();
	if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); Inv->AltFireReleased(); Inv->AimReleased(); Inv->SpecialReleased(); }
	// GDD §21.8: "donukken dusman ates etmesin": whatever was winding up is broken off.
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { if (!It->IsDead()) { It->CancelAttack(); It->CancelChain(); } }
	if (!ViewMat && Data->ViewMaterial)
	{
		ViewMat = UMaterialInstanceDynamic::Create(Data->ViewMaterial, this);
		if (UCameraComponent* Cam = P->GetFirstPersonCamera()) { Cam->PostProcessSettings.WeightedBlendables.Array.Add(FWeightedBlendable(0.f, ViewMat)); }
	}
	if (ViewMat) { ViewMat->SetScalarParameterValue(TEXT("Seed"), FMath::FRand()); }
	SetArmsIced(true);
	if (Data->FreezeSound) { UGameplayStatics::PlaySound2D(this, Data->FreezeSound, 0.9f); }
	if (Data->ColdLoop) { Cold = UGameplayStatics::SpawnSound2D(this, Data->ColdLoop, 0.7f); }
	P->AddCameraShake(1.6f);
	P->AddFovPunch(-5.f);
	SetComponentTickEnabled(true);
	UE_LOG(LogAegisGameplay, Log, TEXT("Player frozen by %s"), *GetNameSafe(Source));
}

bool UAegisPlayerFreezeComponent::Strike()
{
	AAegisPlayerCharacter* P = Player();
	if (!bFrozen || !P || Now - LastBlow < Data->BlowInterval || Now - FrozenAt < 0.35) { return false; }
	LastBlow = Now;
	++Blows;
	Flash = 1.f;
	const bool bLast = Blows >= Data->Blows;
	P->AddCameraShake(bLast ? 3.2f : 1.5f + 0.4f * Blows);
	P->AddFovPunch(bLast ? 7.f : 2.5f);
	const FVector Eye = P->GetPawnViewLocation(), Ahead = P->GetControlRotation().Vector();
	if (AAegisPuffFX* FX = Data->Puffs ? AAegisPuffFX::Get(GetWorld(), Data->Puffs) : nullptr)
	{
		FX->Sparks(Eye + Ahead * 60.f, Ahead, bLast ? 40 : 12, bLast ? 700.f : 380.f, 55.f, FLinearColor(1.4f, 2.4f, 3.2f), 7.f, 0.5f);
		if (bLast)
		{
			FX->Chunks(P->GetActorLocation() + Ahead * 40.f, 26, 55.f, 380.f, 420.f, 0.05f, 0.2f, 3.5f, Ahead * 260.f);
			FX->Burst(P->GetActorLocation() - FVector(0, 0, 60), 10, 60.f, 260.f, 90.f, 60.f, 240.f, 1.6f, FLinearColor(0.72f, 0.86f, 0.95f), 0.3f);
		}
	}
	if (USoundBase* S = bLast ? Data->ShatterSound : Data->CrackSound) { UGameplayStatics::PlaySound2D(this, S, bLast ? 1.f : 0.85f, bLast ? 1.f : 0.9f + 0.12f * Blows); }
	if (bLast) { Release(true); }
	return true;
}

void UAegisPlayerFreezeComponent::Release(bool bShatter)
{
	if (!bFrozen) { return; }
	bFrozen = false;
	FreeAt = Now;
	if (bShatter) { Ice = FMath::Min(Ice, 0.55f); }
	SetArmsIced(false);
	if (Cold) { Cold->FadeOut(0.3f, 0.f); Cold = nullptr; }
	UE_LOG(LogAegisGameplay, Log, TEXT("Player free after %.1f s (%d blows)"), Now - FrozenAt, Blows);
}

void UAegisPlayerFreezeComponent::SetArmsIced(bool bIced)
{
	AAegisPlayerCharacter* P = Player();
	if (!P || !Data->ArmsMaterial) { return; }
	TInlineComponentArray<UMeshComponent*> Meshes(P);
	if (const UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { if (const AActor* W = Inv->GetCurrentWeapon()) { TInlineComponentArray<UMeshComponent*> Gun(W); Meshes.Append(Gun); } }
	for (UMeshComponent* M : Meshes) { if (M->bOnlyOwnerSee || M->FirstPersonPrimitiveType == EFirstPersonPrimitiveType::FirstPerson) { M->SetOverlayMaterial(bIced ? Data->ArmsMaterial.Get() : nullptr); } }
}

void UAegisPlayerFreezeComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, TickType, Fn);
	Now += Dt;
	AAegisPlayerCharacter* P = Player();
	if (!P) { return; }
	if (bFrozen)
	{
		UCharacterMovementComponent* M = P->GetCharacterMovement();
		M->Velocity = FVector(0.f, 0.f, FMath::Min(0.f, (float)M->Velocity.Z));
		DamageClock += Dt;
		if (DamageClock >= 0.5f)
		{
			const float Bite = FMath::Min(Data->DamagePerSecond * DamageClock, P->GetHealth() - Data->MinHealth);
			DamageClock = 0.f;
			if (Bite > 0.f) { TGuardValue<bool> G(GColdTick, true); UAegisDamageLibrary::ApplyDamage(From.IsValid() ? From.Get() : P, P, Bite, AegisTags::Damage_Type_Cryo); }
		}
		if (P->IsDead() || Now - FrozenAt > Data->MaxSeconds) { Release(false); }
	}
	Ice = bFrozen ? FMath::Min(1.f, Ice + Dt / 0.28f) : FMath::Max(0.f, Ice - Dt / 1.1f);
	Flash = FMath::Max(0.f, Flash - Dt * 3.2f);
	Cracks = FMath::FInterpTo(Cracks, bFrozen ? float(Blows) / FMath::Max(1, Data->Blows) : (Ice > 0.f ? 1.f : 0.f), Dt, 30.f);
	if (ViewMat)
	{
		ViewMat->SetScalarParameterValue(TEXT("Amount"), Ice);
		ViewMat->SetScalarParameterValue(TEXT("Cracks"), Cracks);
		ViewMat->SetScalarParameterValue(TEXT("Flash"), Flash);
		if (UCameraComponent* Cam = P->GetFirstPersonCamera())
		{
			for (FWeightedBlendable& B : Cam->PostProcessSettings.WeightedBlendables.Array) { if (B.Object == ViewMat) { B.Weight = Ice > 0.f ? 1.f : 0.f; } }
		}
	}
}

void UAegisPlayerFreezeComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bFrozen) { Release(false); }
	Super::EndPlay(Reason);
}
