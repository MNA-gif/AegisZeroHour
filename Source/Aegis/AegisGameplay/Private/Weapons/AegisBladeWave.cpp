// Not in GDD (Emrecan 22.12.2026) · crescent of plasma thrown by the heavy cleave of the greatsword (UAegisWeaponData::HeavyWave)

#include "Weapons/AegisBladeWave.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisGameplayTags.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Weapons/AegisWeaponBase.h"

AAegisBladeWave::AAegisBladeWave()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Mesh->SetReceivesDecals(false);
	Mesh->SetCanEverAffectNavigation(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Mesh);
	Light->SetCastShadows(false);
	Light->SetIntensity(0.f);   // an actor without data stays dark
}

void AAegisBladeWave::Launch(AAegisWeaponBase* From, const FAegisBladeWaveData& InData, const FLinearColor& Color)
{
	Data = InData;
	Weapon = From;
	Mesh->SetStaticMesh(Data.Mesh);
	Light->SetLightColor(Color);
	Light->SetAttenuationRadius(Data.LightRadius);
	Light->SetIntensity(Data.LightIntensity);
	if (Data.LaunchSound) { UGameplayStatics::PlaySoundAtLocation(this, Data.LaunchSound, GetActorLocation()); }
	CutEnemies(GetActorLocation(), 0.f);
}

bool AAegisBladeWave::FindWall(const FVector& From, const FVector& To, FHitResult& Wall) const
{
	// By channel, not by object type: a trigger box (checkpoint, arena start) is no wall. Bodies do not stop the wave.
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisBladeWave), false, GetInstigator());
	for (int32 I = 0; I < 12 && GetWorld()->LineTraceSingleByChannel(Wall, From, To, ECC_Visibility, Params); ++I)
	{
		if (!Cast<APawn>(Wall.GetActor())) { return true; }
		Params.AddIgnoredActor(Wall.GetActor());
	}
	return false;
}

void AAegisBladeWave::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Data.Range <= 0.f || Flown >= Data.Range)
	{
		Destroy();
		return;
	}
	const FVector Dir = GetActorForwardVector();
	const FVector From = GetActorLocation();
	const float Step = FMath::Min(Data.Speed * DeltaSeconds, Data.Range - Flown);

	// Walls end it, bodies do not.
	FHitResult Wall;
	const bool bWall = FindWall(From, From + Dir * (Step + 10.f), Wall);
	CutEnemies(From, bWall ? Wall.Distance : Step);
	Flown += Step;
	if (bWall)
	{
		if (AAegisWeaponBase* W = Weapon.Get()) { W->PlayStrikeImpact(Wall); }
		Destroy();
		return;
	}
	SetActorLocation(From + Dir * Step);
	const float Fade = FMath::Clamp((Data.Range - Flown) / FMath::Max(1.f, Data.Range * Data.FadeShare), 0.f, 1.f);
	Mesh->SetScalarParameterValueOnMaterials(TEXT("Fade"), Fade);
	Light->SetIntensity(Data.LightIntensity * Fade);
}

void AAegisBladeWave::CutEnemies(const FVector& From, float Step)
{
	const FTransform Frame(GetActorQuat(), From);
	const FVector Dir = GetActorForwardVector();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (!E || E->IsDead() || Cut.Contains(E)) { continue; }
		float Radius, Half;
		E->GetSimpleCollisionCylinder(Radius, Half);
		const FVector Center = E->GetActorLocation();
		// The point of the body's axis nearest to the wave, in the frame of the cut.
		const FVector Near(Center.X, Center.Y, FMath::Clamp(From.Z, Center.Z - Half * 0.8, Center.Z + Half * 0.8));
		const FVector Local = Frame.InverseTransformPosition(Near);
		if (Local.X < -Radius || Local.X > Step + Radius || FMath::Abs(Local.Y) > Data.HalfWidth + Radius || FMath::Abs(Local.Z) > Data.HalfHeight + Radius) { continue; }
		FHitResult Between;
		if (FindWall(From, Near, Between)) { continue; }   // behind a wall or a pillar beside the wave
		Cut.Add(E);
		const FVector Eye = Near - Dir * 90.f;
		E->NoteBladeCut(Eye, Dir, GetActorUpVector(), Data.CutSpread, Data.CutLimbs, 220.f);
		UAegisDamageLibrary::ApplyDamage(GetInstigator(), E, Data.Damage, AegisTags::Damage_Type_Kinetic);
		E->SpawnWoundFX(Near - Dir * Radius * 0.7f, (GetActorUpVector() * 0.6f - Dir * 0.5f).GetSafeNormal(), 1.2f);
		if (!E->IsDead() && Data.StaggerTime > 0.f) { E->ApplyStagger(Data.StaggerTime); }
	}
}
