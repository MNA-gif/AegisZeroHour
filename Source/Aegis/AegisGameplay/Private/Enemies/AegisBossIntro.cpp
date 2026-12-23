// GDD §18.2 Boss intro · AAegisBossIntro (see header)

#include "Enemies/AegisBossIntro.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Data/AegisBossData.h"
#include "Data/AegisSaveSubsystem.h"
#include "Data/AegisSlamFXSettings.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisShockwaveFX.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SpotLightComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"

AAegisBossIntro::AAegisBossIntro()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;   // after the boss moved and posed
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
	Key->SetInnerConeAngle(12.f);
	Key->SetOuterConeAngle(30.f);
	Key->SetAttenuationRadius(1600.f);
	Key->SetSourceRadius(25.f);
}

AAegisBossIntro* AAegisBossIntro::GetActive(const UObject* WorldContext)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisBossIntro> It(World); It; ++It) { if (!It->bFinished) { return *It; } }
	return nullptr;
}

bool AAegisBossIntro::CanBegin(const UAegisBossComponent* InBoss)
{
	const AAegisPlayerCharacter* P = InBoss ? Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(InBoss, 0)) : nullptr;
	return P && !P->IsDead() && !P->IsActionLocked() && Cast<APlayerController>(P->GetController());
}

AAegisBossIntro* AAegisBossIntro::Begin(UAegisBossComponent* InBoss)
{
	AAegisEnemyBase* E = InBoss ? Cast<AAegisEnemyBase>(InBoss->GetOwner()) : nullptr;
	if (!E || !InBoss->GetData() || !CanBegin(InBoss)) { return nullptr; }
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(E, 0));
	AAegisBossIntro* I = E->GetWorld()->SpawnActor<AAegisBossIntro>(InBoss->GetData()->IntroClass ? InBoss->GetData()->IntroClass.Get() : AAegisBossIntro::StaticClass(), E->GetActorLocation(), FRotator::ZeroRotator);
	if (!I) { return nullptr; }
	I->Boss = InBoss;
	I->BossPawn = E;
	I->Player = P;
	I->Data = InBoss->GetData();
	UAegisSaveSubsystem* Save = UAegisSaveSubsystem::Get(E);
	I->bShort = Save && Save->MarkBossIntroSeen(E->GetFName());
	I->Length = I->bShort ? I->Data->IntroShortSeconds : I->Data->IntroSeconds;
	I->CardAt = I->bShort ? 0.15f : I->Data->IntroCardTime;
	I->BaseYaw = (P->GetActorLocation() - E->GetActorLocation()).Rotation().Yaw;
	I->Ground = E->GetActorLocation();
	I->OnBegin();
	I->SetHold(true);
	I->bDropping = !I->bShort && I->Data->IntroDropHeight > 0.f;
	I->UpdateDrop();
	I->UpdateCamera(0.f);
	if (APlayerController* PC = Cast<APlayerController>(P->GetController())) { PC->SetViewTargetWithBlend(I, 0.35f, VTBlend_EaseInOut, 2.f); }
	UE_LOG(LogAegisGameplay, Log, TEXT("Boss intro: %s (%s)"), *E->GetName(), I->bShort ? TEXT("short") : TEXT("full"));
	return I;
}

float AAegisBossIntro::ImpactTime() const
{
	for (const FAegisBossIntroBeat& B : Data->IntroBeats) { if (B.bImpact) { return FMath::Max(0.3f, B.Time); } }
	return 1.f;
}

void AAegisBossIntro::UpdateDrop()
{
	AAegisEnemyBase* E = BossPawn.Get();
	if (!E || !bDropping) { return; }
	const float Fall = FMath::Sqrt(2.f * Data->IntroDropHeight / 2600.f);   // a heavy, fast fall
	const float Left = FMath::Clamp((ImpactTime() - Elapsed) / Fall, 0.f, 1.f);
	E->GetCharacterMovement()->StopMovementImmediately();
	E->SetActorLocation(Ground + FVector(0, 0, Data->IntroDropHeight * (1.f - FMath::Square(1.f - Left))), false, nullptr, ETeleportType::TeleportPhysics);
	if (Elapsed >= ImpactTime()) { bDropping = false; }
}

void AAegisBossIntro::SetHold(bool bHold)
{
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { It->SetCinematicHold(bHold); }
	if (AAegisPlayerCharacter* P = Player.Get())
	{
		if (bHold)
		{
			P->GetCharacterMovement()->StopMovementImmediately();
			if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); }
		}
		P->SetSceneHidesRig(bHold);   // the arms of the first person view would hang in the air
		if (UAegisPlayerAssistComponent* A = P->GetAssist())
		{
			A->SetCinematicLock(bHold);
			if (!bHold) { A->AddInvulnerability(0.8f); }   // the fight starts fair
		}
	}
}

bool AAegisBossIntro::WantsSkip() const
{
	const APlayerController* PC = Player.IsValid() ? Cast<APlayerController>(Player->GetController()) : nullptr;
	if (!PC || !bShort || Elapsed < 0.2f) { return false; }
	for (const FKey& K : { EKeys::SpaceBar, EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::E, EKeys::F, EKeys::Enter, EKeys::W,
		EKeys::LeftShift, EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_FaceButton_Left, EKeys::Gamepad_RightTrigger })
	{
		if (PC->WasInputKeyJustPressed(K)) { return true; }
	}
	return false;
}

float AAegisBossIntro::GetLetterbox() const
{
	const float In = FMath::Clamp(Elapsed / 0.3f, 0.f, 1.f);
	const float Out = ReturnAt >= 0.f ? 1.f - FMath::Clamp((Elapsed - ReturnAt) / 0.5f, 0.f, 1.f) : 1.f;
	return FMath::SmoothStep(0.f, 1.f, FMath::Min(In, Out));
}

float AAegisBossIntro::GetCardAlpha() const
{
	if (Elapsed < CardAt) { return 0.f; }
	const float In = FMath::Clamp((Elapsed - CardAt) / 0.28f, 0.f, 1.f);
	const float Out = ReturnAt >= 0.f ? 1.f - FMath::Clamp((Elapsed - ReturnAt) / 0.35f, 0.f, 1.f) : 1.f;
	return FMath::Min(1.f - FMath::Pow(1.f - In, 3.f), Out);
}

void AAegisBossIntro::UpdateBeats()
{
	AAegisEnemyBase* E = BossPawn.Get();
	if (!E) { return; }
	// The short cut plays the last beat only (the impact).
	if (bShort && NextBeat < Data->IntroBeats.Num() - 1) { NextBeat = Data->IntroBeats.Num() - 1; }
	while (Data->IntroBeats.IsValidIndex(NextBeat) && Elapsed >= (bShort ? 0.25f : Data->IntroBeats[NextBeat].Time))
	{
		const FAegisBossIntroBeat& B = Data->IntroBeats[NextBeat++];
		UAnimInstance* Anim = E->GetMesh() ? E->GetMesh()->GetAnimInstance() : nullptr;
		if (B.Montage && Anim) { Anim->Montage_Play(B.Montage, B.PlayRate, EMontagePlayReturnType::MontageLength, B.StartAt); }
		if (B.Sound) { UGameplayStatics::PlaySound2D(this, B.Sound, B.Volume, B.Pitch); }
		if (B.bImpact)
		{
			Trauma = 1.f;
			if (Data->IntroImpactFX)
			{
				const FVector Foot = E->GetActorLocation() - FVector(0, 0, E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
				AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->IntroImpactFX, Foot + E->GetActorForwardVector() * 60.f, Data->IntroImpactRadius, 1.f, E);
			}
		}
	}
}

void AAegisBossIntro::UpdateCamera(float Dt)
{
	const AAegisEnemyBase* E = BossPawn.Get();
	if (!E) { return; }
	const float H = E->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector At = Ground;
	const float Up = E->GetActorLocation().Z - Ground.Z;   // still falling
	FVector Head = At + FVector(0, 0, H * 0.8f);
	if (E->GetMesh() && E->GetMesh()->DoesSocketExist(TEXT("head"))) { Head = E->GetMesh()->GetSocketLocation(TEXT("head")); }
	// One slow move for the whole shot: from the knees up to the face, a little around him.
	const float A = FMath::Clamp(Elapsed / FMath::Max(0.1f, Length), 0.f, 1.f);
	const float Ease = FMath::InterpEaseOut(0.f, 1.f, A, 2.2f);
	const float Start = bShort ? 0.6f : 0.f;                       // the short cut starts close
	const float K = FMath::Lerp(Start, 1.f, Ease);
	const FVector Dir = FRotator(0.f, BaseYaw + FMath::Lerp(-Data->IntroOrbit, Data->IntroOrbit * 0.35f, K), 0.f).Vector();
	float Dist = H * FMath::Lerp(Data->IntroStartDistance, Data->IntroEndDistance, K);
	const FVector Look = FMath::Lerp(At + FVector(0, 0, H * 0.15f), Head - FVector(0, 0, H * 0.08f), FMath::Clamp(K * 1.3f, 0.f, 1.f));
	const FVector LookUp(0, 0, FMath::Min(Up, H * 1.2f));   // the lens looks up for him and comes down with him
	const float Z = At.Z + H * FMath::Lerp(Data->IntroStartHeight, Data->IntroEndHeight, K);
	const FVector Want = FVector(At.X, At.Y, Z) + Dir * Dist;
	// Never behind a crate: come closer until the boss is in view.
	FCollisionQueryParams Q(SCENE_QUERY_STAT(BossIntroCam), false, E);
	for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Q.AddIgnoredActor(*It); }
	FHitResult Hit;
	const FVector Pivot(At.X, At.Y, Z);
	if (GetWorld()->SweepSingleByChannel(Hit, Pivot, Want, FQuat::Identity, ECC_Visibility, FCollisionShape::MakeSphere(16.f), Q) && !Hit.bStartPenetrating)
	{
		Dist = FMath::Max(H * 1.3f, Hit.Distance - 10.f);
	}
	CamDistance = CamDistance < 0.f ? Dist : FMath::FInterpTo(CamDistance, Dist, Dt, 6.f);
	const FVector Loc = Pivot + Dir * CamDistance;
	// Hand-held breath plus the ground impact.
	Trauma = FMath::Max(0.f, Trauma - Dt / 0.7f);
	const float T = Elapsed;
	const float Hand = 0.35f, Shake = 3.2f * Trauma * Trauma;
	FRotator R = (FMath::Lerp(Look, FVector(Look.X, Look.Y, At.Z + H * 0.15f), FMath::Clamp(Up / H, 0.f, 1.f)) + LookUp - Loc).Rotation();
	R.Pitch += Hand * FMath::PerlinNoise1D(T * 0.9f) + Shake * FMath::PerlinNoise1D(T * 23.f);
	R.Yaw += Hand * FMath::PerlinNoise1D(T * 0.8f + 50.f) + Shake * FMath::PerlinNoise1D(T * 21.f + 70.f);
	R.Roll = 1.5f * (1.f - K) + Shake * 0.8f * FMath::PerlinNoise1D(T * 19.f + 90.f);
	SetActorLocationAndRotation(Loc, R);
	Camera->SetFieldOfView(FMath::Lerp(Data->IntroStartFov, Data->IntroEndFov, K));
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	PP.bOverride_DepthOfFieldFocalDistance = true;
	PP.DepthOfFieldFocalDistance = FVector::Dist(Loc, Head);
	PP.bOverride_DepthOfFieldFstop = true;
	PP.DepthOfFieldFstop = Data->IntroFstop;
	const float Dark = FMath::Lerp(1.f, Data->IntroExposureGain, GetLetterbox());
	PP.bOverride_ColorGain = true;
	PP.ColorGain = FVector4(1.f, 1.f, 1.f, Dark);
	PP.bOverride_BloomIntensity = true;
	PP.BloomIntensity = 0.45f;
	const FVector KeyAt = At + FRotator(0.f, BaseYaw - 48.f, 0.f).Vector() * H * 4.2f + FVector(0, 0, H * 2.2f);
	Key->SetWorldLocationAndRotation(KeyAt, (At + FVector(0, 0, H * 0.45f) - KeyAt).Rotation());
	Key->SetLightColor(Data->IntroKeyColor);
	Key->SetIntensity(Data->IntroKeyLight * GetLetterbox());
	PP.bOverride_MotionBlurAmount = true;
	PP.MotionBlurAmount = 0.25f;
}

void AAegisBossIntro::BeginReturn()
{
	ReturnAt = Elapsed;
	AAegisPlayerCharacter* P = Player.Get();
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	if (!PC) { return; }
	if (const AAegisEnemyBase* E = BossPawn.Get())
	{
		// The player comes back looking at the boss.
		FRotator R = (E->GetActorLocation() - P->GetPawnViewLocation()).Rotation();
		R.Roll = 0.f;
		PC->SetControlRotation(R);
	}
	PC->SetViewTargetWithBlend(P, 0.5f, VTBlend_EaseInOut, 2.f);
}

void AAegisBossIntro::Finish()
{
	if (bFinished) { return; }
	bFinished = true;
	if (bDropping && BossPawn.IsValid()) { BossPawn->SetActorLocation(Ground, false, nullptr, ETeleportType::TeleportPhysics); bDropping = false; }
	Key->SetIntensity(0.f);
	SetHold(false);
	if (UAegisBossComponent* B = Boss.Get()) { B->FinishIntro(); }
	OnFinish();
	SetLifeSpan(0.2f);
	SetActorTickEnabled(false);
}

void AAegisBossIntro::EndPlay(const EEndPlayReason::Type Reason)
{
	if (!bFinished && Reason == EEndPlayReason::Destroyed) { Finish(); }   // never leave the world on hold
	Super::EndPlay(Reason);
}

void AAegisBossIntro::FaceBoss(float Dt)
{
	AAegisEnemyBase* E = BossPawn.Get();
	if (!E) { return; }
	E->SetActorRotation(FMath::RInterpTo(E->GetActorRotation(), FRotator(0.f, BaseYaw, 0.f), Dt, 8.f));
	if (AController* C = E->GetController()) { C->SetControlRotation(E->GetActorRotation()); }
}

void AAegisBossIntro::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished) { return; }
	Elapsed += DeltaSeconds;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { It->SetCinematicHold(true); }   // also the ones that spawn meanwhile
	AAegisEnemyBase* E = BossPawn.Get();
	if (!E || E->IsDead() || !Player.IsValid() || Player->IsDead())
	{
		if (ReturnAt < 0.f) { BeginReturn(); }
		Finish();
		return;
	}
	FaceBoss(DeltaSeconds);
	UpdateDrop();
	UpdateBeats();
	UpdateCamera(DeltaSeconds);
	if (ReturnAt < 0.f && (Elapsed >= Length - 0.5f || WantsSkip() || SkipKey.Tick(Cast<APlayerController>(Player->GetController()), DeltaSeconds))) { BeginReturn(); }
	if (ReturnAt >= 0.f && Elapsed >= ReturnAt + 0.5f) { Finish(); }
}
