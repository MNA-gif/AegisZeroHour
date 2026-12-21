// GDD §4.8 Gore rule · AAegisGib (limb piece)

#include "Enemies/AegisGib.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"

AAegisGib::AAegisGib()
{
	PrimaryActorTick.bCanEverTick = false;

	Piece = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Piece"));
	Piece->bReceivesDecals = false;
	RootComponent = Piece;
	Piece->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
	// Bounces off the level, never blocks the player, enemies, the camera or bullets ...
	Piece->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Piece->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Piece->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	// ... nor ragdolls: a piece spawned inside the corpse at the cut would blast it away (depenetration).
	Piece->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Ignore);
	Piece->SetCanEverAffectNavigation(false);
	Piece->SetGenerateOverlapEvents(false);
}

void AAegisGib::Launch(UStaticMesh* Mesh, const FVector& Scale, const FVector& Velocity, const FVector& SpinDegrees, float LifeTime)
{
	Piece->SetStaticMesh(Mesh);
	Piece->SetWorldScale3D(Scale);
	Piece->SetSimulatePhysics(true);
	Piece->SetPhysicsLinearVelocity(Velocity);
	Piece->SetPhysicsAngularVelocityInDegrees(SpinDegrees);
	SetLifeSpan(FMath::Max(0.1f, LifeTime));
}

void AAegisGib::SetTint(const FLinearColor& Color, float Glow)
{
	static UMaterialInterface* Graybox = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Aegis/Materials/M_Graybox.M_Graybox"));
	if (!Graybox || !Piece) { return; }
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Graybox, this);
	M->SetVectorParameterValue(TEXT("Color"), Color);
	M->SetScalarParameterValue(TEXT("Glow"), Glow);
	Piece->SetMaterial(0, M);
}
