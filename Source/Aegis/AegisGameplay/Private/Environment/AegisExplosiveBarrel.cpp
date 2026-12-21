// GDD §18.5 Explosive red barrels · AAegisExplosiveBarrel

#include "Environment/AegisExplosiveBarrel.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisBreakableData.h"
#include "Data/AegisEnemyData.h"
#include "Data/AegisExplosiveData.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisFireFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "Components/DecalComponent.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraFunctionLibrary.h"
#include "Sound/SoundBase.h"

AAegisExplosiveBarrel::AAegisExplosiveBarrel()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Mesh);
	Flash->SetUsingAbsoluteLocation(true);
	Flash->SetIntensityUnits(ELightUnits::Candelas);
	Flash->SetIntensity(0.f);
	Flash->SetLightColor(FLinearColor(1.f, 0.45f, 0.14f));
	Flash->SetCastShadows(false);
	Flash->SetVisibility(false);
	Tags.Add(TEXT("ExplosiveBarrel"));
}

void AAegisExplosiveBarrel::OnConstruction(const FTransform& Transform)
{
	// A bare barrel (placed by hand or spawned by a test) gets the standard data.
	if (!Data) { Data = LoadObject<UAegisBreakableData>(nullptr, TEXT("/Game/Aegis/Data/DA_Break_ExplosiveBarrel.DA_Break_ExplosiveBarrel")); }
	if (!Explosive) { Explosive = LoadObject<UAegisExplosiveData>(nullptr, TEXT("/Game/Aegis/Data/DA_ExplosiveBarrel.DA_ExplosiveBarrel")); }
	Super::OnConstruction(Transform);
}

bool AAegisExplosiveBarrel::ApplyBreakDamage(float Damage, FVector From, float /*Force*/)
{
	if (bExploded || Damage <= 0.f) { return false; }
	LitFrom = From;
	Ignite(Explosive ? Explosive->FuseSeconds : 0.f);
	return false;   // it breaks when it blows up
}

void AAegisExplosiveBarrel::Ignite(float Delay)
{
	if (bExploded || (FuseLeft >= 0.f && FuseLeft <= Delay)) { return; }
	if (FuseLeft < 0.f && Explosive && Explosive->FuseSound)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Explosive->FuseSound, Mesh->Bounds.Origin);
	}
	FuseLeft = FMath::Max(0.f, Delay);
	Flash->SetWorldLocation(Mesh->Bounds.Origin + FVector(0.f, 0.f, 70.f));
	Flash->SetAttenuationRadius(600.f);
	Flash->SetVisibility(true);
	SetActorTickEnabled(true);
}

void AAegisExplosiveBarrel::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bExploded && FuseLeft >= 0.f)
	{
		Flash->SetIntensity(FMath::FRandRange(20.f, 90.f));
		FuseLeft -= DeltaSeconds;
		if (FuseLeft <= 0.f) { Explode(); }
		return;
	}
	if (LookAge >= 0.f) { UpdateLook(DeltaSeconds); }
}

bool AAegisExplosiveBarrel::IsBehindWall(const FVector& Centre, const AActor* Target) const
{
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisBarrelWall), false, this);
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	for (TActorIterator<AAegisBreakableProp> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	Q.AddIgnoredActor(Target);
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByChannel(Hit, Centre, Target->GetActorLocation() + FVector(0.f, 0.f, 30.f), ECC_Visibility, Q);
}

void AAegisExplosiveBarrel::Explode()
{
	if (bExploded) { return; }
	bExploded = true;
	FuseLeft = -1.f;
	ExplodedAt = GetWorld()->GetTimeSeconds();
	const FVector Centre = Mesh->Bounds.Origin;
	BlastCentre = Centre;
	const FVector From = LitFrom.IsZero() ? Centre - FVector(0.f, 0.f, 60.f) : FMath::Lerp(Centre - FVector(0.f, 0.f, 60.f), LitFrom, 0.15f);
	Break(From, 2.5f);
	if (!Explosive) { return; }

	HurtEnemies(Centre, UGameplayStatics::GetPlayerPawn(this, 0));
	HurtPlayer(Centre);

	// Everything breakable around it: other barrels light up one after the other, crates and tanks break.
	for (TActorIterator<AAegisBreakableProp> It(GetWorld()); It; ++It)
	{
		AAegisBreakableProp* Prop = *It;
		if (Prop == this || Prop->IsBroken()) { continue; }
		const float Dist = FVector::Dist(Prop->GetMesh()->Bounds.Origin, Centre);
		if (Dist > Explosive->Radius) { continue; }
		if (AAegisExplosiveBarrel* Barrel = Cast<AAegisExplosiveBarrel>(Prop)) { Barrel->Ignite(Explosive->ChainDelay); }
		else { Prop->ApplyBreakDamage(FMath::Lerp(Explosive->DamageCenter, Explosive->DamageEdge, Dist / Explosive->Radius), Centre, 1.8f); }
	}
	TArray<FOverlapResult> Overlaps;
	GetWorld()->OverlapMultiByObjectType(Overlaps, Centre, FQuat::Identity, FCollisionObjectQueryParams(ECC_PhysicsBody), FCollisionShape::MakeSphere(Explosive->Radius));
	for (const FOverlapResult& O : Overlaps)
	{
		if (UPrimitiveComponent* C = O.GetComponent(); C && C->IsSimulatingPhysics() && !Cast<AAegisEnemyBase>(C->GetOwner()))
		{
			C->AddRadialImpulse(Centre, Explosive->Radius, 700.f, ERadialImpulseFalloff::RIF_Linear, /*bVelChange*/ true);
		}
	}
	StartLook(Centre);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s exploded: %d enemies killed, player %.0f"), *GetName(), LastKills, LastPlayerDamage);
}

void AAegisExplosiveBarrel::HurtEnemies(const FVector& Centre, AActor* Source)
{
	const UAegisExplosiveData* D = Explosive;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead()) { continue; }
		const float Dist = FVector::Dist(E->GetActorLocation(), Centre);
		if (Dist > D->Radius) { continue; }
		const bool bWall = IsBehindWall(Centre, E);
		float Damage = FMath::Lerp(D->DamageCenter, D->DamageEdge, Dist / D->Radius) * (bWall ? D->BehindWallScale : 1.f) * (E->GetBoss() ? D->BossScale : 1.f);
		const UAegisEnemyData* ED = E->GetEnemyData();
		const bool bLight = ED && !ED->bElite && !E->GetBoss() && E->GetMaxHealth() <= D->LethalMaxHealth
			&& (ED->Role == AegisTags::Enemy_Role_Rusher || ED->Role == AegisTags::Enemy_Role_Support || ED->Role == AegisTags::Enemy_Role_GlassCannon);
		if (bLight && !bWall && Dist <= D->Radius * D->LethalShare) { Damage = FMath::Max(Damage, 100000.f); }
		if (E->ApplyBlast(Source ? Source : this, Centre, Damage, D)) { ++LastKills; }
	}
}

void AAegisExplosiveBarrel::HurtPlayer(const FVector& Centre)
{
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!P || P->IsDead()) { return; }
	const float Dist = FVector::Dist(P->GetActorLocation(), Centre);
	P->AddCameraShake(Explosive->Shake * FMath::Square(FMath::Clamp(1.f - Dist / (Explosive->Radius * 3.f), 0.f, 1.f)));
	if (Dist > Explosive->Radius) { return; }
	const float Near = 1.f - Dist / Explosive->Radius;
	LastPlayerDamage = Explosive->PlayerMaxDamage * FMath::Clamp(Near * 1.35f, 0.15f, 1.f) * (IsBehindWall(Centre, P) ? Explosive->BehindWallScale : 1.f);
	UAegisDamageLibrary::ApplyDamage(this, P, LastPlayerDamage, AegisTags::Damage_Type_Fire);
	FVector Out = (P->GetActorLocation() - Centre).GetSafeNormal2D();
	P->LaunchCharacter((Out + FVector(0.f, 0.f, 0.45f)) * Explosive->PlayerPush * (0.35f + 0.65f * Near), false, false);
}

void AAegisExplosiveBarrel::StartLook(const FVector& Centre)
{
	const UAegisExplosiveData* D = Explosive;
	LookAge = 0.f;
	SetActorTickEnabled(true);
	if (D->ExplosionFX) { UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, D->ExplosionFX, Centre, FRotator::ZeroRotator, FVector(D->ExplosionFXScale)); }
	if (D->ExplosionSound) { UGameplayStatics::PlaySoundAtLocation(this, D->ExplosionSound, Centre, 1.f, FMath::FRandRange(0.92f, 1.06f)); }
	if (D->MetalSound) { UGameplayStatics::PlaySoundAtLocation(this, D->MetalSound, Centre, 0.9f, FMath::FRandRange(0.7f, 0.85f)); }

	FHitResult Floor;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisBarrelFloor), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Floor, Centre, Centre - FVector(0.f, 0.f, 400.f), ECC_Visibility, Q))
	{
		const FVector Feet = Floor.ImpactPoint;
		if (D->ShockFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), D->ShockFX, Feet, D->Radius, 1.f, this); }
		if (D->ScorchDecal)
		{
			if (UDecalComponent* Mark = UGameplayStatics::SpawnDecalAtLocation(this, D->ScorchDecal, FVector(60.f, D->ScorchSize, D->ScorchSize), Feet,
				FRotator(-90.f, FMath::FRandRange(0.f, 360.f), 0.f), 90.f))
			{
				Mark->SetFadeScreenSize(0.002f);
				Mark->SetFadeOut(75.f, 15.f, true);
			}
		}
		if (D->AfterFire && D->AfterFireSeconds > 0.f)
		{
			const FTransform Xf(FRotator::ZeroRotator, Feet);
			if (AAegisFireFX* Fire = GetWorld()->SpawnActorDeferred<AAegisFireFX>(AAegisFireFX::StaticClass(), Xf, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
			{
				Fire->Data = D->AfterFire;
				Fire->Radius = 70.f;
				Fire->Seed = FMath::Rand();
				Fire->FinishSpawning(Xf);
				Fire->BurnOut(D->AfterFireSeconds);
			}
		}
	}

	Flash->SetWorldLocation(Centre + FVector(0.f, 0.f, 120.f));
	Flash->SetAttenuationRadius(D->Radius * 2.6f);
	Flash->SetIntensity(D->LightIntensity);
	Flash->SetVisibility(true);
	for (int32 i = 0; i < D->FireballCards && D->FireballMaterial; ++i)
	{
		UMaterialBillboardComponent* Card = NewObject<UMaterialBillboardComponent>(this);
		Card->SetupAttachment(Mesh);
		Card->SetUsingAbsoluteLocation(true); Card->SetUsingAbsoluteScale(true); Card->SetUsingAbsoluteRotation(true);
		Card->SetCastShadow(false);
		Card->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(D->FireballMaterial, this);
		Mid->SetScalarParameterValue(TEXT("Seed"), FMath::FRandRange(0.f, 50.f));
		Mid->SetScalarParameterValue(TEXT("Intensity"), 0.f);
		const float Size = D->FireballSize * FMath::FRandRange(0.6f, 1.f);
		Card->AddElement(Mid, nullptr, false, Size * 0.5f, Size * 0.5f, nullptr);
		FVector Dir = FMath::VRand(); Dir.Z = FMath::Abs(Dir.Z);
		Card->SetWorldLocation(Centre + Dir * 25.f);
		Card->RegisterComponent();
		Cards.Add(Card);
		CardMaterials.Add(Mid);
		CardVelocity.Add(Dir * FMath::FRandRange(180.f, 520.f) + FVector(0.f, 0.f, 160.f));
		CardSize.Add(Size);
	}
}

void AAegisExplosiveBarrel::UpdateLook(float Dt)
{
	const UAegisExplosiveData* D = Explosive;
	LookAge += Dt;
	const float L = FMath::Clamp(LookAge / D->LightSeconds, 0.f, 1.f);
	Flash->SetIntensity(D->LightIntensity * FMath::Square(1.f - L));
	if (L >= 1.f) { Flash->SetVisibility(false); }
	const float A = FMath::Clamp(LookAge / D->FireballSeconds, 0.f, 1.f);
	for (int32 i = 0; i < Cards.Num(); ++i)
	{
		if (!Cards[i]) { continue; }
		CardVelocity[i] *= FMath::Exp(-3.f * Dt);
		Cards[i]->AddWorldOffset((CardVelocity[i] + FVector(0.f, 0.f, 90.f)) * Dt);
		const float Grow = CardSize[i] * 0.5f * (0.45f + 0.75f * (1.f - FMath::Square(1.f - A)));
		if (Cards[i]->Elements.Num() > 0)
		{
			Cards[i]->Elements[0].BaseSizeX = Grow;
			Cards[i]->Elements[0].BaseSizeY = Grow;
			Cards[i]->MarkRenderStateDirty();
		}
		CardMaterials[i]->SetScalarParameterValue(TEXT("Intensity"), D->FireballIntensity * FMath::Square(1.f - A));
	}
	if (A >= 1.f)
	{
		for (UMaterialBillboardComponent* C : Cards) { if (C) { C->DestroyComponent(); } }
		Cards.Reset(); CardMaterials.Reset(); CardVelocity.Reset(); CardSize.Reset();
	}
	if (A >= 1.f && L >= 1.f) { LookAge = -1.f; SetActorTickEnabled(false); }
}
