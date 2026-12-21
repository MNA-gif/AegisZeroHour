// GDD §18.2 Nobody falls into the sea · AAegisPawnBlocker + AAegisSeaGuard (see header)

#include "Environment/AegisSeaGuard.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Companion/AegisCompanion.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "GAS/AegisDamageLibrary.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/DamageType.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

AAegisPawnBlocker::AAegisPawnBlocker()
{
	Box = CreateDefaultSubobject<UBoxComponent>(TEXT("Box"));
	RootComponent = Box;
	Box->SetBoxExtent(FVector(200.f, 20.f, 600.f));
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldStatic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Box->SetGenerateOverlapEvents(false);
	Box->SetCanEverAffectNavigation(false);
	Box->CanCharacterStepUpOn = ECB_No;
	Box->ShapeColor = FColor(80, 180, 255);
}

AAegisSeaGuard::AAegisSeaGuard()
{
	PrimaryActorTick.bCanEverTick = true;
	Water = CreateDefaultSubobject<UBoxComponent>(TEXT("Water"));
	RootComponent = Water;
	Water->SetBoxExtent(FVector(1000.f, 1000.f, 200.f));
	Water->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Water->SetGenerateOverlapEvents(false);
	Water->SetCanEverAffectNavigation(false);
	Water->ShapeColor = FColor(30, 90, 255);
}

bool AAegisSeaGuard::IsInWater(const FVector& Where) const
{
	const FVector Local = Water->GetComponentTransform().InverseTransformPosition(Where);
	const FVector E = Water->GetUnscaledBoxExtent();
	return FMath::Abs(Local.X) <= E.X && FMath::Abs(Local.Y) <= E.Y && FMath::Abs(Local.Z) <= E.Z;
}

bool AAegisSeaGuard::IsSafeGround(const AAegisPlayerCharacter* P) const
{
	if (!P->GetCharacterMovement()->IsMovingOnGround() || IsInWater(P->GetActorLocation())) { return false; }
	const float Half = P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(SeaGuardGround), false, P);
	for (const FVector& Off : { FVector(90, 0, 0), FVector(-90, 0, 0), FVector(0, 90, 0), FVector(0, -90, 0) })
	{
		const FVector From = P->GetActorLocation() + Off;
		FHitResult Hit;
		if (!GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, Half + 60.f), ECC_Visibility, Q)) { return false; }
	}
	return true;
}

void AAegisSeaGuard::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	NextCheck -= DeltaSeconds;
	if (NextCheck > 0.f) { return; }
	NextCheck = 0.1f;

	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (P && !P->IsDead())
	{
		if (IsSafeGround(P)) { LastSafe = P->GetActorLocation(); bHasSafe = true; }
		else if (bHasSafe && IsInWater(P->GetActorLocation()))
		{
			++PlayerRescues;
			UE_LOG(LogAegisGameplay, Log, TEXT("[Sea] player back to %s"), *LastSafe.ToCompactString());
			P->GetCharacterMovement()->StopMovementImmediately();
			P->TeleportTo(LastSafe + FVector(0, 0, 5.f), P->GetActorRotation(), false, true);
			const float Hurt = FMath::Min(PlayerDamage, P->GetHealth() - 1.f);   // the sea hurts, it never kills
			if (Hurt > 0.f) { UAegisDamageLibrary::ApplyDamage(P, P, Hurt, AegisTags::Damage_Type_Kinetic); }
			if (const APlayerController* PC = Cast<APlayerController>(P->GetController()); PC && PC->PlayerCameraManager)
			{
				PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, FadeTime, FLinearColor::Black);
			}
		}
	}

	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		AAegisEnemyBase* E = *It;
		if (E->IsDead() || !IsInWater(E->GetActorLocation())) { continue; }
		if (UAegisBossComponent* B = E->GetBoss())
		{
			if (B->ReturnToSafeGround()) { ++BossRescues; }
		}
		else
		{
			++Drowned;
			UE_LOG(LogAegisGameplay, Log, TEXT("[Sea] %s drowned"), *E->GetName());
			UAegisDamageLibrary::ApplyDamage(P, E, 1.0e6f, AegisTags::Damage_Type_Kinetic);
		}
	}
	for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It)
	{
		if (IsInWater(It->GetActorLocation())) { It->FellOutOfWorld(*GetDefault<UDamageType>()); }
	}
}
