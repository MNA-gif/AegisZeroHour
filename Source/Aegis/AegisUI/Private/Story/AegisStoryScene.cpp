// AAegisStoryScene (see header).

#include "Story/AegisStoryScene.h"

#include "AegisPlayerCharacter.h"
#include "AegisUI.h"
#include "Animation/AnimSequence.h"
#include "BrainComponent.h"
#include "AIController.h"
#include "Camera/CameraComponent.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisCompanion.h"
#include "Companion/AegisPlayerAssistComponent.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/World.h"
#include "Environment/AegisElevator.h"
#include "Environment/AegisWeatherController.h"
#include "Animation/SkeletalMeshActor.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Menu/AegisFrontEndSubsystem.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "Weapons/AegisWeaponInventoryComponent.h"

namespace { float Soft(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); } }

AAegisStoryScene::AAegisStoryScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetupAttachment(RootComponent);
	Trigger->SetBoxExtent(FVector(200.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
	Trigger->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Trigger->SetCanEverAffectNavigation(false);
	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(RootComponent);
	Camera->bConstrainAspectRatio = false;
	auto Light = [this](const TCHAR* Name, USceneComponent* Parent)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(Name);
		L->SetupAttachment(Parent);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetCastShadows(false);
		L->SetAttenuationRadius(1400.f);
		return L;
	};
	Key = Light(TEXT("Key"), Camera);
	Key->SetRelativeLocation(FVector(20.f, -90.f, 70.f));
	Key->SetSourceRadius(40.f);
	FlashLight = Light(TEXT("Flash"), RootComponent);
	FlashLight->SetAttenuationRadius(2600.f);
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisStoryScene::BeginPlay()
{
	Super::BeginPlay();
	if (Sleeper) { Sleep(true); }
	for (TActorIterator<ASkeletalMeshActor> It(GetWorld()); It; ++It) { AAegisCompanion::UpgradeBody(It->GetSkeletalMeshComponent()); }
}

void AAegisStoryScene::Sleep(bool bAsleep)
{
	if (!Sleeper) { return; }
	if (!bSleeperActs) { Sleeper->SetStandby(bAsleep); return; }
	if (UAegisBossComponent* C = Sleeper->FindComponentByClass<UAegisBossComponent>())
	{
		if (bAsleep) { Seat(); }
		C->SetOnStage(bAsleep);
		C->StageCue(bAsleep ? TEXT("Seat") : TEXT("Fight"), 0.f);
	}
}

void AAegisStoryScene::Seat()
{
	const FTransform T = SleeperSeat * GetActorTransform();
	if (!Sleeper->GetActorLocation().Equals(T.GetLocation(), 0.5f)) { Sleeper->SetActorLocationAndRotation(T.GetLocation(), T.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics); }
}

void AAegisStoryScene::HoldWorld(bool bHold)
{
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It) { if (*It != Sleeper) { It->SetCinematicHold(bHold); } }
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		if (bHold)
		{
			P->GetCharacterMovement()->StopMovementImmediately();
			if (UAegisWeaponInventoryComponent* Inv = P->GetWeaponInventory()) { Inv->StopFire(); }
		}
		if (UAegisPlayerAssistComponent* A = P->GetAssist()) { A->SetCinematicLock(bHold); if (!bHold) { A->AddInvulnerability(1.2f); } }
	}
	for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It)
	{
		if (It->IsScriptedDead()) { continue; }
		It->SetActorHiddenInGame(bHold);
		It->bHelpInCombat = !bHold;
	}
}

void AAegisStoryScene::Play()
{
	if (bRunning || bDone || !Data || !UGameplayStatics::GetPlayerPawn(this, 0)) { return; }
	bRunning = true;
	Clock = -FMath::Max(Data->FadeOut, 0.01f);
	if (Lift) { Lift->bLocked = true; }
	HoldWorld(true);
	UE_LOG(LogAegisUI, Log, TEXT("%s: story scene starts"), *GetName());
}

USceneComponent* AAegisStoryScene::Find(FName Id) const
{
	const TObjectPtr<USceneComponent>* C = People.Find(Id);
	return C ? C->Get() : nullptr;
}

void AAegisStoryScene::BuildCast()
{
	bOnStage = true;
	for (AActor* A : HideDuring) { if (A) { A->SetActorHiddenInGame(true); } }
	for (const FAegisSceneActor& C : Data->Cast)
	{
		USceneComponent* New = nullptr;
		if (C.Mesh)
		{
			USkeletalMeshComponent* M = NewObject<USkeletalMeshComponent>(this);
			M->SetSkeletalMesh(C.Mesh);
			AAegisCompanion::UpgradeBody(M);
			M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			M->bCastDynamicShadow = true;
			New = M;
		}
		else if (C.Prop)
		{
			UStaticMeshComponent* M = NewObject<UStaticMeshComponent>(this);
			M->SetMobility(EComponentMobility::Movable);
			M->SetStaticMesh(C.Prop);
			New = M;
		}
		if (!New) { continue; }
		UPrimitiveComponent* Prim = CastChecked<UPrimitiveComponent>(New);
		Prim->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Prim->SetCanEverAffectNavigation(false);
		USceneComponent* Holder = C.HeldBy.IsNone() ? nullptr : Find(C.HeldBy);
		New->SetupAttachment(Holder ? Holder : RootComponent.Get(), Holder ? C.Bone : NAME_None);
		New->RegisterComponent();
		New->SetRelativeTransform(FTransform(C.Turn, C.At, FVector(C.Scale)));
		if (C.Mesh && !Holder)
		{
			// A pivot under the mesh: it moves and turns, the mesh only makes up for how its animation was recorded.
			USceneComponent* Pivot = NewObject<USceneComponent>(this);
			Pivot->SetupAttachment(RootComponent);
			Pivot->RegisterComponent();
			Pivot->SetRelativeTransform(FTransform(C.Turn, C.At));
			New->AttachToComponent(Pivot, FAttachmentTransformRules::KeepRelativeTransform);
			New->SetRelativeTransform(FTransform(FRotator(0.f, C.AnimYaw, 0.f), FVector::ZeroVector, FVector(C.Scale)));
			Pivots.Add(C.Id, Pivot);
		}
		if (C.Material) { for (int32 i = 0; i < Prim->GetNumMaterials(); ++i) { Prim->SetMaterial(i, C.Material); } }
		if (USkeletalMeshComponent* M = Cast<USkeletalMeshComponent>(New)) { if (C.Anim) { M->PlayAnimation(C.Anim, true); } }
		if (C.LightCd > 0.f)
		{
			UPointLightComponent* Lamp = NewObject<UPointLightComponent>(this);
			Lamp->SetupAttachment(New);
			Lamp->SetRelativeLocation(C.LightAt);
			Lamp->SetIntensityUnits(ELightUnits::Candelas);
			Lamp->SetIntensity(C.LightCd);
			Lamp->SetLightColor(C.LightColor);
			Lamp->SetAttenuationRadius(C.LightRadius);
			Lamp->SetSourceRadius(20.f);
			Lamp->SetCastShadows(false);
			Lamp->RegisterComponent();
			Lamps.Add(Lamp);
		}
		New->SetVisibility(!C.bHidden, true);
		People.Add(C.Id, New);
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->SetViewTarget(this); }
	Key->SetLightColor(Data->KeyColor);
	Key->SetIntensity(Data->KeyLight);
}

void AAegisStoryScene::DoBeat(const FAegisSceneBeat& B)
{
	USceneComponent* Who = Find(B.Who);
	switch (B.Type)
	{
	case EAegisSceneEvent::Anim:
		if (USkeletalMeshComponent* M = Cast<USkeletalMeshComponent>(Who)) { if (B.Anim) { M->PlayAnimation(B.Anim, B.bLoop); M->SetRelativeRotation(FRotator(0.f, B.AnimYaw, 0.f)); } }
		break;
	case EAegisSceneEvent::Move:
		if (const TObjectPtr<USceneComponent>* Pivot = Pivots.Find(B.Who)) { Who = Pivot->Get(); }
		if (Who)
		{
			Moves.RemoveAll([Who](const FMove& X) { return X.Who == Who; });
			// No time to take: there at once, and a move in the same moment starts from here.
			if (B.Seconds <= 0.f) { Who->SetRelativeLocationAndRotation(B.To, B.Turn.Quaternion()); break; }
			FMove& X = Moves.AddDefaulted_GetRef();
			X.Who = Who; X.From = Who->GetRelativeLocation(); X.To = B.To; X.FromQ = Who->GetRelativeRotation().Quaternion(); X.ToQ = B.Turn.Quaternion(); X.Start = B.At; X.Seconds = B.Seconds; X.bSoft = B.bLoop;
		}
		break;
	case EAegisSceneEvent::Show: if (Who) { Who->SetVisibility(true, true); } break;
	case EAegisSceneEvent::Hide: if (Who) { Who->SetVisibility(false, true); } break;
	case EAegisSceneEvent::Sound:
		if (B.Sound)
		{
			const float Pitch = B.Seconds > 0.f ? B.Seconds : 1.f;
			UAudioComponent* C = UGameplayStatics::SpawnSound2D(this, B.Sound, B.Value, Pitch);
			if (!C) { break; }
			Sounds.Add(C);
			// A looping sound plays once: a hum or a gust that nobody stops lay under the whole chapter (24.12.2026).
			if (const USoundWave* W = Cast<USoundWave>(B.Sound); W && W->bLooping) { C->StopDelayed(W->Duration / FMath::Max(Pitch, 0.1f)); }
		}
		break;
	case EAegisSceneEvent::Music:
		if (Music) { Music->FadeOut(1.5f, 0.f); Music = nullptr; }
		if (B.Sound) { Music = UGameplayStatics::SpawnSound2D(this, B.Sound, 1.f, 1.f, 0.f, nullptr, true); if (Music) { Music->FadeIn(FMath::Max(B.Seconds, 0.1f), B.Value); } }
		break;
	case EAegisSceneEvent::Flash:
		FlashLight->SetWorldLocation(Who ? Who->Bounds.Origin + GetActorRotation().RotateVector(B.To) : GetActorTransform().TransformPosition(B.To));
		FlashLight->SetLightColor(B.Color);
		FlashLeft = FlashFor = FMath::Max(B.Seconds, 0.05f);
		FlashPower = B.Value;
		break;
	case EAegisSceneEvent::Cue: if (UAegisBossComponent* C = Sleeper ? Sleeper->FindComponentByClass<UAegisBossComponent>() : nullptr) { C->StageCue(B.Cue, B.Seconds); } break;
	case EAegisSceneEvent::Lightning: for (TActorIterator<AAegisWeatherController> It(GetWorld()); It; ++It) { It->TriggerLightning(); } break;
	case EAegisSceneEvent::Shake: Shake = FMath::Max(Shake, B.Value); break;
	}
}

void AAegisStoryScene::PlaceCamera(float Dt)
{
	if (Data->Shots.Num() == 0) { return; }
	int32 i = 0;
	while (Data->Shots.IsValidIndex(i + 1) && Clock >= Data->Shots[i + 1].At) { ++i; }
	const FAegisSceneShot& S = Data->Shots[i];
	const float Until = Data->Shots.IsValidIndex(i + 1) ? Data->Shots[i + 1].At : Data->End;
	const float Raw = FMath::Clamp((Clock - S.At) / FMath::Max(Until - S.At, 0.1f), 0.f, 1.f), K = S.bEven ? Raw : Soft(Raw);
	Shake = FMath::FInterpTo(Shake, 0.f, Dt, 4.f);
	const float U = S.Unrest;
	const FVector Hand(U * FMath::Sin(Clock * 1.7f), U * FMath::Sin(Clock * 1.31f + 2.f), U * FMath::Sin(Clock * 2.3f + 1.f));
	const FVector Jolt(Shake * FMath::Sin(Clock * 47.f), Shake * FMath::Sin(Clock * 39.f + 1.f), Shake * FMath::Sin(Clock * 53.f + 2.f));
	const TObjectPtr<USceneComponent>* RidePivot = Pivots.Find(S.Ride);
	const USceneComponent* Carrier = S.Ride.IsNone() ? nullptr : RidePivot ? RidePivot->Get() : Find(S.Ride);
	const FVector Base = Carrier ? Carrier->GetRelativeLocation() : FVector::ZeroVector;
	const FVector At = Base + FMath::Lerp(S.From, S.To, K) + Hand + Jolt, Look = Base + FMath::Lerp(S.LookFrom, S.LookTo, K) + Hand * 0.6f;
	Camera->SetRelativeLocationAndRotation(At, (Look - At).Rotation());
	Camera->SetFieldOfView(S.Fov);
	FPostProcessSettings& P = Camera->PostProcessSettings;
	P.bOverride_DepthOfFieldFstop = P.bOverride_DepthOfFieldFocalDistance = P.bOverride_DepthOfFieldSensorWidth = true;
	P.DepthOfFieldSensorWidth = 24.f;
	P.DepthOfFieldFstop = S.Fstop > 0.f ? S.Fstop : 32.f;
	// The exposure is manual and counts the aperture (level: f/4, ISO 100): the film speed takes it back, every shot is as bright as the level.
	P.bOverride_CameraISO = true;
	P.CameraISO = 100.f * FMath::Square(P.DepthOfFieldFstop / 4.f);
	P.DepthOfFieldFocalDistance = S.Fstop > 0.f ? FVector::Dist(At, Look) : 0.f;
	P.bOverride_MotionBlurAmount = true;
	P.MotionBlurAmount = 0.15f;
}

void AAegisStoryScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data || bDone) { return; }
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	if (!P) { return; }
	if (!bRunning)
	{
		if (Sleeper && bSleeperActs)
		{
			// His boss component comes with his own BeginPlay, after ours.
			const UAegisBossComponent* C = Sleeper->FindComponentByClass<UAegisBossComponent>();
			if (C && !C->IsOnStage()) { Sleep(true); }
			// He drops until his legs know that he sits.
			else { Seat(); }
		}
		else if (IsValid(Sleeper) && !Sleeper->IsDead() && !(Sleeper->IsCinematicHold() && Sleeper->IsHidden() && !Sleeper->IsActorTickEnabled()))
		{
			// His own BeginPlay comes after ours and starts him again: nobody meets him before the scene (24.12.2026).
			Sleep(true);
		}
		const FVector Local = GetActorTransform().InverseTransformPosition(P->GetActorLocation());
		if (SeenBeyond > 0.f && SeenCheck > 0.f)
		{
			SeenCheck -= DeltaSeconds;
			if (SeenCheck <= 0.f && Local.X > SeenBeyond)
			{
				// Loaded behind it: what it changed stays changed.
				bDone = true;
				if (Sleeper) { Sleeper->Destroy(); }
				for (AActor* A : HideAfter) { if (A) { A->SetActorHiddenInGame(true); } }
				if (bEmreDies) { for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { It->ScriptedDeath(); } P->EndOverdrive(); }
				return;
			}
		}
		const FVector D = (Trigger->GetComponentTransform().InverseTransformPosition(P->GetActorLocation())).GetAbs(), E = Trigger->GetUnscaledBoxExtent();
		bInside = D.X <= E.X && D.Y <= E.Y && D.Z <= E.Z;
		// With somebody waiting for his entry the scene cannot be missed: also behind the box, also in a jump.
		const bool bMustPlay = Sleeper && !Lift && SeenBeyond > 0.f;
		if (bMustPlay && !bInside)
		{
			const FVector At = Trigger->GetComponentTransform().InverseTransformPosition(P->GetActorLocation());
			bInside = At.X > -E.X && Local.X < SeenBeyond && D.Y <= E.Y * 1.6f && D.Z <= E.Z * 2.f;
		}
		if (WaitForDead || Waited > 0.f)
		{
			// The body may be gone from the level by now.
			if (IsValid(WaitForDead) && !WaitForDead->IsDead()) { return; }
			Waited += DeltaSeconds;
			if (Waited < WaitAfter) { return; }
		}
		if (Lift && (Lift->bLocked || Lift->HasArrived())) { return; }
		if (bInside && !P->IsDead() && !P->IsInGloryKill() && (bMustPlay || P->GetCharacterMovement()->IsMovingOnGround())) { Play(); }
		return;
	}
	Clock += DeltaSeconds;
	if (Clock < 0.f) { return; }
	if (const APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
	{
		if (SkipKey.Tick(PC, DeltaSeconds)) { Skip(); }
	}
	if (!bOnStage) { BuildCast(); }
	while (Data->Beats.IsValidIndex(NextBeat) && Clock >= Data->Beats[NextBeat].At) { DoBeat(Data->Beats[NextBeat++]); }
	for (const FMove& M : Moves)
	{
		if (USceneComponent* C = M.Who.Get())
		{
			const float K = M.Seconds <= 0.f ? 1.f : M.bSoft ? Soft((Clock - M.Start) / M.Seconds) : FMath::Clamp((Clock - M.Start) / M.Seconds, 0.f, 1.f);
			C->SetRelativeLocationAndRotation(FMath::Lerp(M.From, M.To, K), FQuat::Slerp(M.FromQ, M.ToQ, K));
		}
	}
	while (Data->Lines.IsValidIndex(NextLine) && Clock >= Data->Lines[NextLine].At)
	{
		const FAegisSceneLine& L = Data->Lines[NextLine++];
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(L.Speaker, L.Text, L.Duration); }
	}
	FlashLeft = FMath::Max(0.f, FlashLeft - DeltaSeconds);
	FlashLight->SetIntensity(FlashPower * FMath::Square(FlashLeft / FlashFor));
	PlaceCamera(DeltaSeconds);
	if (Clock >= Data->End) { Finish(); }
}

void AAegisStoryScene::Skip()
{
	if (!bRunning || bDone || !Data || Clock < 0.f) { return; }
	if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { for (const FAegisSceneLine& L : Data->Lines) { Subs->StopVoice(L.Speaker); } }
	// Only the fade is left; Finish() puts everybody where the scene ends.
	NextBeat = Data->Beats.Num();
	NextLine = Data->Lines.Num();
	Clock = FMath::Max(Clock, Data->End - FMath::Max(Data->EndFade, 0.05f));
	SkipKey.Reset();
}

void AAegisStoryScene::Finish()
{
	bDone = true;
	bRunning = false;
	for (const TWeakObjectPtr<UAudioComponent>& C : Sounds) { if (C.IsValid() && C->IsPlaying()) { C->FadeOut(0.6f, 0.f); } }
	Sounds.Empty();
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0));
	UE_LOG(LogAegisUI, Log, TEXT("%s: story scene done"), *GetName());
	if (bCredits)
	{
		// The picture stays black; the credits run in the menu level.
		bRunning = true;
		if (Music) { Music->FadeOut(0.5f, 0.f); }
		if (UAegisFrontEndSubsystem* FE = UAegisFrontEndSubsystem::Get(this)) { FE->FinishGame(); }
		return;
	}
	for (const TPair<FName, TObjectPtr<USceneComponent>>& C : People) { if (C.Value) { C.Value->DestroyComponent(); } }
	People.Empty();
	for (UPointLightComponent* Lamp : Lamps) { if (Lamp) { Lamp->DestroyComponent(); } }
	Lamps.Empty();
	if (Lift) { Lift->RestoreProgressState(1); }
	for (const TPair<FName, TObjectPtr<USceneComponent>>& C : Pivots) { if (C.Value) { C.Value->DestroyComponent(); } }
	Pivots.Empty();
	Key->SetIntensity(0.f);
	FlashLight->SetIntensity(0.f);
	if (Music) { Music->FadeOut(3.f, 0.f); Music = nullptr; }
	for (AActor* A : HideDuring) { if (A) { A->SetActorHiddenInGame(false); } }
	for (AActor* A : HideAfter) { if (A) { A->SetActorHiddenInGame(true); A->SetActorEnableCollision(false); } }
	if (P && bMovePlayer)
	{
		P->TeleportTo(GetActorTransform().TransformPosition(PlayerAfter), FRotator(0.f, GetActorRotation().Yaw + PlayerYaw, 0.f), false, true);
		if (AController* C = P->GetController()) { C->SetControlRotation(FRotator(0.f, GetActorRotation().Yaw + PlayerYaw, 0.f)); }
	}
	if (Lift && bMovePlayer)
	{
		// Emre rode with him: he steps out at his side.
		for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { It->TeleportTo(GetActorTransform().TransformPosition(PlayerAfter + FVector(-90.f, 150.f, 0.f)), FRotator(0.f, GetActorRotation().Yaw + PlayerYaw, 0.f), false, true); }
	}
	if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0)) { PC->SetViewTarget(P); }
	HoldWorld(false);
	if (bEmreDies) { for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { It->ScriptedDeath(); } }
	if (Sleeper)
	{
		Sleep(false);
		Sleeper->Alert(P);
	}
}

float AAegisStoryScene::GetBlack() const
{
	if (!Data || !bRunning) { return 0.f; }
	if (bDone) { return 1.f; }
	if (Clock < 0.f) { return 1.f - FMath::Clamp(-Clock / FMath::Max(Data->FadeOut, 0.01f), 0.f, 1.f); }
	const float In = Data->FadeIn > 0.f ? 1.f - FMath::Clamp(Clock / Data->FadeIn, 0.f, 1.f) : 0.f;
	return FMath::Max(In, Data->EndFade > 0.f ? 1.f - FMath::Clamp((Data->End - Clock) / Data->EndFade, 0.f, 1.f) : 0.f);
}

bool AAegisStoryScene::HasOwnMusic() const
{
	return Data && Data->Beats.ContainsByPredicate([](const FAegisSceneBeat& B) { return B.Type == EAegisSceneEvent::Music && B.Sound; });
}

const AAegisStoryScene* AAegisStoryScene::FindActive(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisStoryScene> It(World); It; ++It) { if (It->bRunning) { return *It; } }
	return nullptr;
}

void AAegisStoryScene::RestoreProgressState(int32 State)
{
	bDone = true;
	if (Sleeper) { Sleep(false); }
	for (AActor* A : HideAfter) { if (A) { A->SetActorHiddenInGame(true); A->SetActorEnableCollision(false); } }
	if (bEmreDies) { for (TActorIterator<AAegisCompanion> It(GetWorld()); It; ++It) { It->ScriptedDeath(); } }
}
