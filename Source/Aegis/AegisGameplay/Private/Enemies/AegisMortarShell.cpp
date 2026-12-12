// GDD §5.3 Mortar / Death blast · AAegisMortarShell

#include "Enemies/AegisMortarShell.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "AegisGameplay.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/GameplayStatics.h"
#include "UObject/ConstructorHelpers.h"

AAegisMortarShell::AAegisMortarShell()
{
	PrimaryActorTick.bCanEverTick = true;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Mat(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Ring = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ring"));
	Fill = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Fill"));
	for (UStaticMeshComponent* C : { Ring.Get(), Fill.Get() })
	{
		C->SetupAttachment(Root);
		if (Cyl.Succeeded()) { C->SetStaticMesh(Cyl.Object); }
		if (Mat.Succeeded()) { C->SetMaterial(0, Mat.Object); }
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
	}
}

void AAegisMortarShell::Init(AActor* InSource, const FVector& Where, float InDelay, float InRadius, float InDamage, FGameplayTag InDamageType, const FLinearColor& Color)
{
	Source = InSource;
	Delay = FMath::Max(0.05f, InDelay);
	Radius = InRadius;
	Damage = InDamage;
	DamageType = InDamageType;
	Tint = Color;
	SetActorLocation(Where + FVector(0.f, 0.f, 4.f));
	// ring = full radius thin disc, fill = grows to the ring over Delay
	Ring->SetRelativeScale3D(FVector(Radius / 50.f, Radius / 50.f, 0.02f));
	Fill->SetRelativeScale3D(FVector(0.01f, 0.01f, 0.03f));
	RingMat = Ring->CreateDynamicMaterialInstance(0);
	FillMat = Fill->CreateDynamicMaterialInstance(0);
	if (RingMat) { RingMat->SetVectorParameterValue(TEXT("Color"), Color * 0.6f); }
	if (FillMat) { FillMat->SetVectorParameterValue(TEXT("Color"), Color); }
}

void AAegisMortarShell::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bExploded) { return; }
	Age += Dt;
	const float A = FMath::Clamp(Age / Delay, 0.f, 1.f);
	Fill->SetRelativeScale3D(FVector(FMath::Max(0.01f, A * Radius / 50.f), FMath::Max(0.01f, A * Radius / 50.f), 0.03f));
	if (Age < Delay) { return; }
	bExploded = true;
	if (const AAegisEnemyBase* Src = Cast<AAegisEnemyBase>(Source.Get())) { UAegisSubtitleSubsystem::CaptionSound(this, Src->GetCombatTuning(), TEXT("Explosion")); }
	if (const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		const FVector D = P->GetActorLocation() - GetActorLocation();
		if (FVector(D.X, D.Y, 0.f).Size() <= Radius && FMath::Abs(D.Z) <= 250.f)
		{
			bHitPlayer = UAegisDamageLibrary::ApplyDamage(Source.IsValid() ? Source.Get() : this, const_cast<AAegisPlayerCharacter*>(P), Damage, DamageType);
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Mortar shell exploded (radius %.0f, hit player %d)"), Radius, bHitPlayer ? 1 : 0);
	Ring->SetVisibility(false);
	Fill->SetVisibility(false);
	SetLifeSpan(0.5f);
}
