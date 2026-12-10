// GDD §4.8 Gore rule · AAegisGib (limb piece)

#include "Enemies/AegisGib.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"

AAegisGib::AAegisGib()
{
	PrimaryActorTick.bCanEverTick = false;

	Piece = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Piece"));
	RootComponent = Piece;
	Piece->SetCollisionProfileName(UCollisionProfile::PhysicsActor_ProfileName);
	// Bounces off the level, never blocks the player, enemies, the camera or bullets.
	Piece->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Piece->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Piece->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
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
