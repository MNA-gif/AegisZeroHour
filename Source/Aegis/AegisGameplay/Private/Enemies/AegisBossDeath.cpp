// GDD §7.1 Boss death scene · AAegisBossDeath (see header)

#include "Enemies/AegisBossDeath.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Data/AegisBossData.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisBossIntro.h"
#include "Enemies/AegisEnemyBase.h"
#include "Weapons/AegisWeaponBase.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr float BlendIn = 0.35f;
	constexpr float BlendOut = 0.7f;   // from the last close-up up to the player's eyes
	constexpr float LetterboxTime = 0.4f;
}

AAegisBossDeath::AAegisBossDeath()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;   // after he is posed
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	RootComponent = Camera;
	Camera->bConstrainAspectRatio = false;
	Key = CreateDefaultSubobject<USpotLightComponent>(TEXT("Key"));
	Key->SetupAttachment(Camera);
	Key->SetUsingAbsoluteLocation(true);
	Key->SetUsingAbsoluteRotation(true);
	Key->SetMobility(EComponentMobility::Movable);
	Key->SetIntensityUnits(ELightUnits::Candelas);
	Key->SetIntensity(0.f);
	Key->SetInnerConeAngle(14.f);
	Key->SetOuterConeAngle(38.f);
	Key->SetAttenuationRadius(1200.f);
	Key->SetSourceRadius(25.f);
}

AAegisBossDeath* AAegisBossDeath::GetActive(const UObject* WorldContext)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisBossDeath> It(World); It; ++It) { if (!It->bFinished) { return *It; } }
	return nullptr;
}

AAegisBossDeath* AAegisBossDeath::Begin(UAegisBossComponent* InBoss)
{
	AAegisEnemyBase* E = InBoss ? Cast<AAegisEnemyBase>(InBoss->GetOwner()) : nullptr;
	if (!E || E->IsDead() || !InBoss->GetData() || !AAegisBossIntro::CanBegin(InBoss)) { return nullptr; }
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(E, 0));
	AAegisBossDeath* D = E->GetWorld()->SpawnActor<AAegisBossDeath>(E->GetActorLocation(), FRotator::ZeroRotator);
	if (!D) { return nullptr; }
	D->Boss = InBoss;
	D->BossPawn = E;
	D->Player = P;
	D->Data = InBoss->GetData();
	D->SetHold(true);
	D->FallYaw = D->FindFallYaw((P->GetActorLocation() - E->GetActorLocation()).Rotation().Yaw);
	E->SetActorRotation(FRotator(0.f, D->FallYaw, 0.f));
	E->FallDying(D->Data->DeathFallSeconds, D->Data->DeathBodyBlood, D->Data->DeathWoundBlood);
	D->UpdateCamera(0.f);
	if (APlayerController* PC = Cast<APlayerController>(P->GetController())) { PC->SetViewTargetWithBlend(D, BlendIn, VTBlend_EaseInOut, 2.f); }
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss death scene: %s"), *E->GetName());
	return D;
}

void AAegisBossDeath::SetPhase(EAegisBossDeathPhase To)
{
	Phase = To;
	PhaseTime = 0.f;
}

void AAegisBossDeath::SetHold(bool bHold)
{
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { It->SetCinematicHold(bHold); }
	AAegisPlayerCharacter* P = Player.Get();
	if (!P) { return; }
	P->SetSceneHidesRig(bHold);
	if (bHold)
	{
		P->GetCharacterMovement()->StopMovementImmediately();
		if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); Inv->AltFireReleased(); Inv->AimReleased(); }
	}
	if (UAegisPlayerAssistComponent* A = P->GetAssist())
	{
		A->SetCinematicLock(bHold);
		if (!bHold) { A->AddInvulnerability(0.8f); }   // the ones he called in may still be there
	}
}

FVector AAegisBossDeath::HeadLocation() const
{
	const AAegisEnemyBase* E = BossPawn.Get();
	if (!E) { return GetActorLocation(); }
	const FName Bone(TEXT("head"));
	return E->GetMesh() && E->GetMesh()->GetBoneIndex(Bone) != INDEX_NONE ? E->GetMesh()->GetBoneLocation(Bone) : E->GetActorLocation();
}

FVector AAegisBossDeath::FeetDirection() const
{
	const AAegisEnemyBase* E = BossPawn.Get();
	const FName Pelvis(TEXT("pelvis"));
	if (E && E->GetMesh() && E->GetMesh()->GetBoneIndex(Pelvis) != INDEX_NONE)
	{
		const FVector D = (E->GetMesh()->GetBoneLocation(Pelvis) - HeadLocation()).GetSafeNormal2D();
		if (!D.IsNearlyZero()) { return D; }
	}
	return FRotator(0.f, FallYaw, 0.f).Vector();
}

float AAegisBossDeath::FindFallYaw(float Wanted) const
{
	const AAegisEnemyBase* E = BossPawn.Get();
	const float Half = E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector At = E->GetActorLocation();
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BossDeathFall), false, E);
	for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	for (const float Off : { 0.f, 40.f, -40.f, 80.f, -80.f, 120.f, -120.f, 160.f, -160.f })
	{
		// He falls away from where he faces: his head comes down behind him.
		const FVector Back = -FRotator(0.f, Wanted + Off, 0.f).Vector();
		const FVector Low = At - FVector(0, 0, Half - 45.f);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, Low, Low + Back * Data->DeathBodyLength, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeSphere(25.f), Q)) { continue; }
		bool bFloor = true;
		for (const float K : { 0.5f, 1.f })
		{
			const FVector Over = Low + Back * Data->DeathBodyLength * K;
			bFloor &= GetWorld()->LineTraceSingleByChannel(Hit, Over, Over - FVector(0, 0, 75.f), ECC_Visibility, Q);
		}
		if (bFloor) { return Wanted + Off; }
	}
	return Wanted;
}

bool AAegisBossDeath::FindStandSpot(FVector& Out) const
{
	const AAegisEnemyBase* E = BossPawn.Get();
	const AAegisPlayerCharacter* P = Player.Get();
	if (!E || !P) { return false; }
	const UCapsuleComponent* Cap = P->GetCapsuleComponent();
	const float R = Cap->GetScaledCapsuleRadius(), Half = Cap->GetScaledCapsuleHalfHeight();
	const float FeetZ = E->GetActorLocation().Z - E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Head = HeadLocation();
	const float FeetYaw = FeetDirection().Rotation().Yaw;
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BossDeathStand), false, E);
	for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	for (const float Off : { 0.f, 180.f, 25.f, -25.f, 205.f, 155.f, 50.f, 230.f })
	{
		const FVector Dir = FRotator(0.f, FeetYaw + Data->DeathStandAngle + Off, 0.f).Vector();
		const FVector Flat(Head.X + Dir.X * Data->DeathStandDistance, Head.Y + Dir.Y * Data->DeathStandDistance, FeetZ);
		FHitResult Floor;
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Flat + FVector(0, 0, 60.f), Flat - FVector(0, 0, 60.f), ECC_Pawn, Q)) { continue; }
		const FVector Stand = Floor.ImpactPoint + FVector(0, 0, Half + 3.f);
		if (GetWorld()->OverlapBlockingTestByChannel(Stand, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(R, Half), Q)) { continue; }
		Out = Stand;
		return true;
	}
	return false;
}

float AAegisBossDeath::GetLetterbox() const
{
	const float In = FMath::Clamp(Elapsed / LetterboxTime, 0.f, 1.f);
	const float Out = Phase == EAegisBossDeathPhase::Shot && Data ? 1.f - FMath::Clamp((PhaseTime - Data->DeathAfterShot + LetterboxTime) / LetterboxTime, 0.f, 1.f) : 1.f;
	return FMath::SmoothStep(0.f, 1.f, FMath::Min(In, Out));
}

bool AAegisBossDeath::IsWaitingForShot() const { return Phase == EAegisBossDeathPhase::Aim && PhaseTime >= BlendOut; }

void AAegisBossDeath::FirePressed()
{
	if (IsWaitingForShot()) { Shoot(); }
}

bool AAegisBossDeath::WantsSkip() const
{
	const APlayerController* PC = Player.IsValid() ? Cast<APlayerController>(Player->GetController()) : nullptr;
	if (!PC || LineTime < 0.5f) { return false; }
	// Not the trigger: the player is still shooting when he goes down.
	for (const FKey& K : { EKeys::SpaceBar, EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom })
	{
		if (PC->WasInputKeyJustPressed(K)) { return true; }
	}
	return false;
}

void AAegisBossDeath::StartLine(int32 Index)
{
	LineIndex = Index;
	LineTime = 0.f;
	bSaid = false;
	const FAegisBossDeathLine& L = Data->DeathLines[Index];
	const UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this);
	LineLength = L.Delay + FMath::Max(L.Duration, Sub ? Sub->GetVoiceDuration(L.Text) : 0.f);
}

void AAegisBossDeath::StartAim()
{
	SetPhase(EAegisBossDeathPhase::Aim);
	AAegisPlayerCharacter* P = Player.Get();
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	if (!PC) { return; }
	FVector Stand;
	if (FindStandSpot(Stand))
	{
		P->GetCharacterMovement()->StopMovementImmediately();
		P->SetActorLocation(Stand, false, nullptr, ETeleportType::TeleportPhysics);
	}
	else
	{
		UE_LOG(LogAegisGameplay, Log, TEXT("Boss death scene: no free spot next to %s, the player shoots from where he is"), *GetNameSafe(BossPawn.Get()));
	}
	P->SetSceneHidesRig(false);
	UpdateAim(0.f);
	PC->SetViewTargetWithBlend(P, BlendOut, VTBlend_EaseInOut, 2.f);
}

void AAegisBossDeath::UpdateAim(float Dt)
{
	AAegisPlayerCharacter* P = Player.Get();
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	if (!PC || !P->GetFirstPersonCamera()) { return; }
	const FVector Eye = P->GetPawnViewLocation();
	FRotator R = (HeadLocation() - Eye).Rotation();
	R.Roll = 0.f;
	PC->SetControlRotation(R);
}

void AAegisBossDeath::Shoot()
{
	AAegisEnemyBase* E = BossPawn.Get();
	AAegisPlayerCharacter* P = Player.Get();
	if (!E || !P) { return; }
	UpdateAim(0.f);
	const FVector Dir = (HeadLocation() - P->GetPawnViewLocation()).GetSafeNormal();
	AAegisWeaponBase* W = P->GetWeaponInventory() ? P->GetWeaponInventory()->GetCurrentWeapon() : nullptr;
	const bool bFired = W && W->FireSceneShot();
	if (UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this)) { Sub->StopVoice(Data->DeathSpeaker); }
	E->FinishDying(P, Dir);
	P->AddCameraShake(Data->DeathShotShake);
	SetPhase(EAegisBossDeathPhase::Shot);
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss death scene: %s shot in the head (weapon fired %d)"), *E->GetName(), bFired ? 1 : 0);
}

void AAegisBossDeath::Finish()
{
	if (bFinished) { return; }
	bFinished = true;
	Phase = EAegisBossDeathPhase::Done;
	Key->SetIntensity(0.f);
	AAegisPlayerCharacter* P = Player.Get();
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	if (PC && PC->GetViewTarget() == this) { PC->SetViewTarget(P); }
	SetHold(false);
	SetLifeSpan(0.2f);
	SetActorTickEnabled(false);
}

void AAegisBossDeath::EndPlay(const EEndPlayReason::Type Reason)
{
	if (!bFinished && Reason == EEndPlayReason::Destroyed) { Finish(); }   // never leave the world on hold
	Super::EndPlay(Reason);
}

void AAegisBossDeath::UpdateCamera(float Dt)
{
	const AAegisEnemyBase* E = BossPawn.Get();
	if (!E) { return; }
	const float Half = E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float FloorZ = E->GetActorLocation().Z - Half;
	const FVector Head = HeadLocation();
	FVector Pivot, Want, Look;
	float Fov;
	if (Phase == EAegisBossDeathPhase::Fall)
	{
		// Low and wide from the side: he goes down through the frame.
		const FVector Dir = FRotator(0.f, FallYaw + Data->DeathFallCamAngle, 0.f).Vector();
		Pivot = E->GetActorLocation() - FRotator(0.f, FallYaw, 0.f).Vector() * Data->DeathBodyLength * 0.4f;
		Pivot.Z = FloorZ + Data->DeathFallCamHeight;
		Want = Pivot + Dir * Data->DeathFallCamDistance;
		Look = FVector(Pivot.X, Pivot.Y, FMath::Max(FloorZ + 40.f, FMath::Lerp(Pivot.Z, Head.Z, 0.6f)));
		Fov = 55.f;
	}
	else
	{
		const FAegisBossDeathLine& L = Data->DeathLines[LineIndex];
		const float A = FMath::Clamp(LineTime / FMath::Max(0.1f, LineLength), 0.f, 1.f);
		const FVector Dir = FRotator(0.f, FeetDirection().Rotation().Yaw + L.CamAngle + L.CamOrbit * (A - 0.5f), 0.f).Vector();
		Pivot = FVector(Head.X, Head.Y, FloorZ + L.CamHeight);
		Want = Pivot + Dir * L.CamDistance * FMath::Lerp(1.f, Data->DeathPushIn, A);   // a slow push in while he talks
		Look = Head + FeetDirection() * L.LookToFeet;
		Fov = L.CamFov;
	}
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BossDeathCam), false, E);
	for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	FHitResult Hit;
	if (GetWorld()->SweepSingleByChannel(Hit, Pivot, Want, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(12.f), Q) && !Hit.bStartPenetrating) { Want = Hit.Location; }
	FRotator R = (Look - Want).Rotation();
	const float T = Elapsed;
	R.Pitch += 0.5f * FMath::PerlinNoise1D(T * 0.9f);
	R.Yaw += 0.5f * FMath::PerlinNoise1D(T * 0.8f + 50.f);
	R.Roll = 0.8f * FMath::PerlinNoise1D(T * 0.6f + 90.f);
	SetActorLocationAndRotation(Want, R);
	Camera->SetFieldOfView(Fov);
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	PP.bOverride_DepthOfFieldFocalDistance = true;
	PP.DepthOfFieldFocalDistance = FMath::Max(20.f, FVector::Dist(Want, Phase == EAegisBossDeathPhase::Fall ? Look : Head));
	PP.bOverride_DepthOfFieldFstop = true;
	PP.DepthOfFieldFstop = Data->DeathFstop;
	PP.bOverride_ColorGain = true;
	PP.ColorGain = FVector4(1.f, 1.f, 1.f, FMath::Lerp(1.f, Data->DeathExposureGain, GetLetterbox()));
	PP.bOverride_BloomIntensity = true;
	PP.BloomIntensity = 0.45f;
	// The key stands on the camera's side, a little higher: the face is never a black shape.
	const FVector Side = FRotator(0.f, (Want - Head).Rotation().Yaw + 50.f, 0.f).Vector();
	const FVector KeyAt = Head + Side * 260.f + FVector(0, 0, 220.f);
	Key->SetWorldLocationAndRotation(KeyAt, (Head - KeyAt).Rotation());
	Key->SetLightColor(Data->IntroKeyColor);
	Key->SetIntensity(Data->DeathKeyLight * GetLetterbox());
}

void AAegisBossDeath::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished) { return; }
	Elapsed += DeltaSeconds;
	PhaseTime += DeltaSeconds;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { It->SetCinematicHold(true); }   // also the ones that spawn meanwhile
	AAegisEnemyBase* E = BossPawn.Get();
	const bool bBossGone = !E || (E->IsDead() && Phase != EAegisBossDeathPhase::Shot);
	if (bBossGone || !Player.IsValid() || Player->IsDead()) { Finish(); return; }
	if (Phase != EAegisBossDeathPhase::Shot) { E->RestOnFloor(DeltaSeconds); }

	if (Phase == EAegisBossDeathPhase::Fall)
	{
		UpdateCamera(DeltaSeconds);
		if (PhaseTime >= Data->DeathFallSeconds + 0.6f)
		{
			E->PlayDyingLoop(Data->DeathLoopMontage);
			SetPhase(EAegisBossDeathPhase::Lines);
			StartLine(0);
			UpdateCamera(0.f);
		}
		return;
	}
	if (Phase == EAegisBossDeathPhase::Lines)
	{
		LineTime += DeltaSeconds;
		const FAegisBossDeathLine& L = Data->DeathLines[LineIndex];
		UAegisSubtitleSubsystem* Sub = UAegisSubtitleSubsystem::Get(this);
		if (!bSaid && LineTime >= L.Delay)
		{
			bSaid = true;
			if (Sub) { Sub->Push(Data->DeathSpeaker, L.Text, L.Duration); }
			E->PlayFaceAnim(L.FaceAnim);
			if (L.CoughBlood > 0.f) { E->SpawnWoundFX(HeadLocation() + FVector(0, 0, 12.f), FVector::UpVector, L.CoughBlood); }
		}
		UpdateCamera(DeltaSeconds);
		const bool bSkip = WantsSkip();
		if (bSkip)
		{
			if (Sub) { Sub->StopVoice(Data->DeathSpeaker); }
			E->PlayFaceAnim(nullptr);
		}
		if (LineTime >= LineLength || bSkip)
		{
			if (Data->DeathLines.IsValidIndex(LineIndex + 1)) { StartLine(LineIndex + 1); UpdateCamera(0.f); }
			else { StartAim(); }
		}
		return;
	}
	Key->SetIntensity(Data->DeathKeyLight * GetLetterbox());
	if (Phase == EAegisBossDeathPhase::Aim)
	{
		UpdateAim(DeltaSeconds);
		if (PhaseTime >= BlendOut + Data->DeathAimWait) { Shoot(); }
		return;
	}
	if (PhaseTime >= Data->DeathAfterShot) { Finish(); }
}
