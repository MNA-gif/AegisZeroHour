// GDD §7.2 Türbin Galerisi · AAegisRotatingHazard

#include "Environment/AegisRotatingHazard.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "GAS/AegisDamageLibrary.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Character.h"
#include "UObject/ConstructorHelpers.h"

AAegisRotatingHazard::AAegisRotatingHazard()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Rotor = CreateDefaultSubobject<USceneComponent>(TEXT("Rotor"));
	Rotor->SetupAttachment(Root);
	Hub = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hub"));
	Hub->SetupAttachment(Rotor);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded()) { Hub->SetStaticMesh(Cyl.Object); }
	Hub->SetRelativeRotation(FRotator(90.f, 0.f, 0.f));   // axis along X
	Hub->SetRelativeScale3D(FVector(2.4f, 2.4f, 1.2f));
	Hub->SetCollisionProfileName(TEXT("BlockAll"));
	Hub->SetCanEverAffectNavigation(false);
	Tags.Add(TEXT("Turbine"));
}

void AAegisRotatingHazard::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Angle = StartAngle;
	ApplyAngle();
}

void AAegisRotatingHazard::BeginPlay()
{
	Super::BeginPlay();
	BuildBlades();
	Angle = StartAngle;
	ApplyAngle();
}

void AAegisRotatingHazard::BuildBlades()
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	for (int32 i = 0; i < BladeCount; ++i)
	{
		UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Blade_%d"), i));
		B->SetupAttachment(Rotor);
		B->SetStaticMesh(Cube);
		const float A = 360.f * i / BladeCount;
		const FVector Dir(0.f, FMath::Cos(FMath::DegreesToRadians(A)), FMath::Sin(FMath::DegreesToRadians(A)));
		B->SetRelativeLocation(Dir * (BladeLength * 0.5f + 60.f));
		B->SetRelativeRotation(FRotator(0.f, 0.f, A));   // long side along Dir (Y rolled by A)
		B->SetRelativeScale3D(FVector(BladeThickness, BladeLength, BladeWidth) / 100.f);
		B->SetCollisionResponseToAllChannels(ECR_Ignore);
		B->SetCollisionObjectType(ECC_WorldDynamic);
		B->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
		B->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		B->SetGenerateOverlapEvents(true);
		B->SetCanEverAffectNavigation(false);
		if (BladeMaterial) { B->SetMaterial(0, BladeMaterial); }
		B->RegisterComponent();
		Blades.Add(B);
	}
	if (BladeMaterial) { Hub->SetMaterial(0, BladeMaterial); }
}

void AAegisRotatingHazard::ApplyAngle()
{
	if (Rotor) { Rotor->SetRelativeRotation(FRotator(0.f, 0.f, Angle)); }
}

void AAegisRotatingHazard::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Angle = FMath::Fmod(Angle + DegreesPerSecond * DeltaSeconds, 360.f);
	ApplyAngle();

	ACharacter* P = UGameplayStatics::GetPlayerCharacter(this, 0);
	if (!P) { return; }
	const double Now = GetWorld()->GetTimeSeconds();
	for (UStaticMeshComponent* B : Blades)
	{
		if (!B || !B->IsOverlappingActor(P)) { continue; }
		double& Last = LastHit.FindOrAdd(P);
		if (Now - Last < 1.0) { break; }
		Last = Now;
		++Hits;
		// Push out along the blade's sweep direction and a little down, off the platform.
		const FVector Radial = (P->GetActorLocation() - Rotor->GetComponentLocation()).GetSafeNormal();
		const FVector Sweep = FVector::CrossProduct(GetActorForwardVector() * FMath::Sign(DegreesPerSecond), Radial).GetSafeNormal();
		P->LaunchCharacter(Sweep * KnockSpeed + FVector(0.f, 0.f, 150.f), true, true);
		UAegisDamageLibrary::ApplyDamage(this, P, HitDamage, AegisTags::Damage_Type_Kinetic);
		UE_LOG(LogAegisGameplay, Log, TEXT("%s hit the player"), *GetName());
		break;
	}
}
