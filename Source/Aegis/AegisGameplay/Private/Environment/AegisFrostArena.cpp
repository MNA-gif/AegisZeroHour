// GDD §7.2 Boss: Warden Frost · AAegisFrostArena

#include "Environment/AegisFrostArena.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisHackBarrier.h"
#include "GAS/AegisDamageLibrary.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/LightComponent.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/Light.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"

AAegisFrostArena::AAegisFrostArena()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Tags.Add(TEXT("FrostArena"));
}

void AAegisFrostArena::BeginPlay()
{
	Super::BeginPlay();
	if (Fog && Fog->GetComponent())
	{
		BaseFogDensity = Fog->GetComponent()->FogDensity;
		BaseFogOpacity = Fog->GetComponent()->FogMaxOpacity;
	}
	for (ALight* L : AlarmLights) { if (L && L->GetLightComponent()) { L->GetLightComponent()->SetIntensity(0.f); } }
}

bool AAegisFrostArena::IsOnHeatVent(FVector Where) const
{
	for (const FVector& V : HeatVents)
	{
		if (FBox::BuildAABB(V, VentExtent).IsInsideOrOn(Where)) { return true; }
	}
	return false;
}

void AAegisFrostArena::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	if (!P) { return; }
	const FVector PL = P->GetActorLocation();

	if (!bAlarm && FBox::BuildAABB(AmbushCenter, AmbushExtent).IsInsideOrOn(PL))
	{
		bAlarm = true;
		for (ALight* L : AlarmLights) { if (L && L->GetLightComponent()) { L->GetLightComponent()->SetIntensity(AlarmIntensity); } }
		UE_LOG(LogAegisGameplay, Log, TEXT("Frost arena: Kerem's pod is empty, alarm lights on"));
	}

	UAegisBossComponent* BC = Boss ? Boss->GetBoss() : nullptr;
	const bool bAlive = Boss && !Boss->IsDead() && !(BC && BC->IsDefeated());
	if (!bWoken && bAlive && FBox::BuildAABB(YardCenter, YardExtent).IsInsideOrOn(PL))
	{
		bWoken = true;
		Boss->Alert(P);
		UE_LOG(LogAegisGameplay, Log, TEXT("Frost arena: the player is in the yard, Frost wakes"));
	}

	// Cold aura (only while he fights).
	bOnVent = IsOnHeatVent(PL);
	const bool bAura = bWoken && bAlive && !P->IsDead() && !bOnVent && FVector::Dist(PL, Boss->GetActorLocation()) <= ColdAuraRadius;
	if (bAura != bInAura)
	{
		bInAura = bAura;
		P->CustomTimeDilation = bInAura ? ColdAuraSlow : 1.f;
	}
	if (bInAura && ColdAuraDamagePerSecond > 0.f)
	{
		DamageAcc += DeltaSeconds;
		if (DamageAcc >= 0.5f)
		{
			UAegisDamageLibrary::ApplyDamage(Boss, P, ColdAuraDamagePerSecond * DamageAcc, AegisTags::Damage_Type_Cryo);
			DamageAcc = 0.f;
		}
	}

	// Phase 3 Cryo Storm (phase index 2) thickens the fog; the defeat lifts it.
	const float StormTarget = (bAlive && BC && BC->GetPhaseIndex() >= 2) ? 1.f : 0.f;
	Storm = FMath::FInterpConstantTo(Storm, StormTarget, DeltaSeconds, StormTarget > Storm ? 0.4f : 0.25f);
	if (Fog && Fog->GetComponent())
	{
		Fog->GetComponent()->SetFogDensity(FMath::Lerp(BaseFogDensity, StormFogDensity, Storm));
		Fog->GetComponent()->SetFogMaxOpacity(FMath::Lerp(BaseFogOpacity, StormFogMaxOpacity, Storm));
	}

	if (!bAlive && bWoken && !bDefeatHandled)
	{
		bDefeatHandled = true;
		if (LaserGrid) { LaserGrid->OpenAll(); }
		UE_LOG(LogAegisGameplay, Log, TEXT("Frost arena: Frost defeated"));
	}
}
