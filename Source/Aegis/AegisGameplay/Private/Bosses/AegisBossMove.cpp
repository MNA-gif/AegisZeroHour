// GDD §21.8 Boss signatures · AAegisBossMove (see header)

#include "Bosses/AegisBossMove.h"
#include "AegisPlayerCharacter.h"
#include "Animation/AegisLocomotionAnim.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisPuffFX.h"
#include "GAS/AegisDamageLibrary.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

// ---------------------------------------------------------------- floor mark

void FAegisFloorMark::Set(float Progress, bool bBlink) const
{
	if (!Mat) { return; }
	Mat->SetScalarParameterValue(TEXT("Progress"), FMath::Clamp(Progress, 0.f, 1.f));
	Mat->SetScalarParameterValue(TEXT("Blink"), bBlink && FMath::Fmod(Progress * 14.f, 1.f) > 0.5f ? 1.f : 0.f);
}

void FAegisFloorMark::MoveTo(const FVector& At) const { if (Decal) { Decal->SetWorldLocation(At); } }

void FAegisFloorMark::Hide()
{
	if (Decal) { Decal->DestroyComponent(); }
	Decal = nullptr; Mat = nullptr;
}

// ---------------------------------------------------------------- chain

void UAegisChainComponent::Setup(UStaticMesh* Link, UMaterialInterface* Material, float InLength, float InScale)
{
	Scale = InScale;
	Length = FMath::Max(2.f, InLength * Scale);
	if (Links || !Link) { return; }
	Links = NewObject<UInstancedStaticMeshComponent>(GetOwner());
	Links->SetMobility(EComponentMobility::Movable);
	Links->SetStaticMesh(Link);
	if (Material) { Links->SetMaterial(0, Material); }
	Links->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Links->SetCanEverAffectNavigation(false);
	Links->SetUsingAbsoluteLocation(true); Links->SetUsingAbsoluteRotation(true); Links->SetUsingAbsoluteScale(true);
	Links->SetupAttachment(this);
	Links->RegisterComponent();
	Links->SetWorldTransform(FTransform::Identity);
}

void UAegisChainComponent::Draw(const FVector& From, const FVector& To, float Sag, float Wave)
{
	if (!Links) { return; }
	const float Dist = FVector::Dist(From, To);
	const int32 N = FMath::Clamp(FMath::CeilToInt((Dist + Sag * 1.2f) / Length), 1, 220);
	const FVector Side = FVector::CrossProduct((To - From).GetSafeNormal(), FVector::UpVector).GetSafeNormal();
	auto At = [&](float U) { return FMath::Lerp(From, To, U) - FVector(0, 0, Sag * 4.f * U * (1.f - U)) + Side * (Wave * FMath::Sin(U * UE_TWO_PI) * (1.f - U)); };
	TArray<FTransform> T;
	T.Reserve(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FVector A = At(float(i) / N), B = At(float(i + 1) / N);
		// Every second link stands across, like a real chain.
		const FQuat Q = FRotationMatrix::MakeFromX((B - A).GetSafeNormal()).ToQuat() * FQuat(FVector::ForwardVector, i % 2 ? UE_HALF_PI : 0.f);
		T.Add(FTransform(Q, (A + B) * 0.5f, FVector(FMath::Max(0.4f, (B - A).Size() / Length), 1.f, 1.f) * Scale));
	}
	if (Links->GetInstanceCount() != N) { Links->ClearInstances(); Links->AddInstances(T, false, true); }
	else { Links->BatchUpdateInstancesTransforms(0, T, true, true, true); }
	Links->SetVisibility(true);
	Shown = N;
	if (Tip)
	{
		const FVector Dir = (To - At(0.96f)).GetSafeNormal(UE_SMALL_NUMBER, FVector::DownVector);
		Tip->SetWorldLocationAndRotation(To, FRotationMatrix::MakeFromXZ(Dir, FVector::UpVector).ToQuat());
		Tip->SetVisibility(true);
	}
}

void UAegisChainComponent::SetTip(UStaticMesh* Mesh)
{
	if (Tip || !Mesh) { return; }
	Tip = NewObject<UStaticMeshComponent>(GetOwner());
	Tip->SetMobility(EComponentMobility::Movable);
	Tip->SetStaticMesh(Mesh);
	Tip->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tip->SetCanEverAffectNavigation(false);
	Tip->SetUsingAbsoluteLocation(true); Tip->SetUsingAbsoluteRotation(true); Tip->SetUsingAbsoluteScale(true);
	Tip->SetupAttachment(this);
	Tip->SetVisibility(false);
	Tip->RegisterComponent();
}

void UAegisChainComponent::Clear() { if (Tip) { Tip->SetVisibility(false); } if (Links) { Links->SetVisibility(false); } Shown = 0; }

// ---------------------------------------------------------------- move

AAegisBossMove::AAegisBossMove()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void AAegisBossMove::Init(UAegisBossComponent* InBoss, const FAegisBossAttack& InAttack)
{
	Comp = InBoss;
	BossPawn = InBoss ? Cast<AAegisEnemyBase>(InBoss->GetOwner()) : nullptr;
	Attack = InAttack;
	BaseData = Cast<UAegisBossMoveData>(InAttack.MoveData);
	bReady = BossPawn.IsValid() && Player() != nullptr;
	if (!bReady) { bBusy = false; SetLifeSpan(0.1f); return; }
	Begin();
}

void AAegisBossMove::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bReady || Dt <= 0.f) { return; }
	Last = Clock;
	Clock += Dt;
	Step(Dt);
}

void AAegisBossMove::Abort() { bBusy = false; }

AAegisPlayerCharacter* AAegisBossMove::Player() const { return Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)); }
AAegisPuffFX* AAegisBossMove::Puffs() const { return BaseData ? AAegisPuffFX::Get(GetWorld(), BaseData->Puffs) : nullptr; }

bool AAegisBossMove::Hurt(float Damage, const FVector& Launch, const FGameplayTag& Type)
{
	AAegisPlayerCharacter* P = Player();
	if (!P || P->IsDead() || Damage <= 0.f) { return false; }
	++Hits;
	const float Mult = Comp.IsValid() ? Comp->GetDamageMultiplier() : 1.f;
	AActor* From = BossPawn.IsValid() ? static_cast<AActor*>(BossPawn.Get()) : this;
	const bool bHit = UAegisDamageLibrary::ApplyDamage(From, P, Damage * Mult, Type);
	if (bHit && !Launch.IsNearlyZero() && !P->IsActionLocked()) { P->LaunchCharacter(Launch, true, true); }
	return bHit;
}

bool AAegisBossMove::Body(FName Move, float Time) const
{
	const AAegisEnemyBase* B = Boss();
	UAegisLocomotionAnim* A = B && B->GetMesh() ? Cast<UAegisLocomotionAnim>(B->GetMesh()->GetAnimInstance()) : nullptr;
	return A && A->PlayMove(Move, Time);
}

void AAegisBossMove::Shake(const FVector& At, float Degrees, float Reach) const
{
	if (AAegisPlayerCharacter* P = Player())
	{
		const float F = FMath::GetMappedRangeValueClamped(FVector2D(300.f, Reach), FVector2D(1.f, 0.f), FVector::Dist(At, P->GetActorLocation()));
		if (F > 0.02f) { P->AddCameraShake(Degrees * F); }
	}
}

void AAegisBossMove::Sound(USoundBase* S, const FVector& At, float Volume, float Pitch) const
{
	if (S) { UGameplayStatics::PlaySoundAtLocation(this, S, At, Volume, Pitch * FMath::FRandRange(0.96f, 1.04f)); }
}

FVector AAegisBossMove::Floor(const FVector& At, float Up, float Down) const
{
	FHitResult H;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BossMoveFloor), false, this);
	if (GetWorld()->LineTraceSingleByObjectType(H, At + FVector(0, 0, Up), At - FVector(0, 0, Down), FCollisionObjectQueryParams(ECC_WorldStatic), Q)) { return H.ImpactPoint; }
	return At;
}

FAegisFloorMark AAegisBossMove::Mark(const FVector& At, float Radius, const FLinearColor& Color, UMaterialInterface* Other)
{
	FAegisFloorMark M;
	UMaterialInterface* Look = Other ? Other : (BaseData ? BaseData->MarkMaterial.Get() : nullptr);
	if (!Look) { return M; }
	M.Decal = NewObject<UDecalComponent>(this);
	M.Decal->SetupAttachment(RootComponent);
	M.Decal->SetUsingAbsoluteLocation(true); M.Decal->SetUsingAbsoluteRotation(true); M.Decal->SetUsingAbsoluteScale(true);
	M.Decal->DecalSize = FVector(160.f, Radius, Radius);
	M.Decal->RegisterComponent();
	M.Decal->SetWorldLocationAndRotation(At, FRotator(-90.f, 0.f, 0.f));
	M.Mat = UMaterialInstanceDynamic::Create(Look, this);
	M.Mat->SetVectorParameterValue(TEXT("Color"), Color);
	M.Mat->SetScalarParameterValue(TEXT("Glow"), BaseData ? BaseData->MarkGlow : 6.f);
	M.Decal->SetDecalMaterial(M.Mat);
	M.Set(0.f);
	return M;
}

void AAegisBossMove::Face(const FVector& At, float Dt, float Speed) const
{
	AAegisEnemyBase* B = Boss();
	if (!B) { return; }
	const FVector D = At - B->GetActorLocation();
	if (D.SizeSquared2D() < 1.f) { return; }
	B->SetActorRotation(FMath::RInterpConstantTo(B->GetActorRotation(), FRotator(0.f, D.Rotation().Yaw, 0.f), Dt, Speed));
}

void AAegisBossMove::Drive(const FVector& Velocity) const
{
	AAegisEnemyBase* B = Boss();
	if (!B || !B->GetCharacterMovement()->IsMovingOnGround()) { return; }
	B->GetCharacterMovement()->Velocity = FVector(Velocity.X, Velocity.Y, B->GetCharacterMovement()->Velocity.Z);
}

float AAegisBossMove::FeetOver(float FloorZ) const
{
	const AAegisPlayerCharacter* P = Player();
	return P ? P->GetActorLocation().Z - P->GetSimpleCollisionHalfHeight() - FloorZ : 1.e6f;
}
