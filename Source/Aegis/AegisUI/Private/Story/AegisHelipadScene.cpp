// GDD §7.1 Chapter 1 · "Bölüm geçiş ara sahnesi" · AAegisHelipadScene

#include "Story/AegisHelipadScene.h"
#include "Data/AegisHelipadSceneData.h"
#include "Menu/AegisInGameUISubsystem.h"
#include "Companion/AegisCompanion.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Enemies/AegisEnemyBase.h"
#include "Interaction/AegisStoryTrigger.h"
#include "AegisPlayerCharacter.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
	UStaticMeshComponent* MakeMesh(AActor* Owner, const TCHAR* Name, USceneComponent* Parent)
	{
		UStaticMeshComponent* M = Owner->CreateDefaultSubobject<UStaticMeshComponent>(Name);
		M->SetupAttachment(Parent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetGenerateOverlapEvents(false);
		M->SetCanEverAffectNavigation(false);
		return M;
	}

	float Smooth(float X) { X = FMath::Clamp(X, 0.f, 1.f); return X * X * (3.f - 2.f * X); }
}

AAegisHelipadScene::AAegisHelipadScene()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Pad"));

	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetupAttachment(RootComponent);
	Trigger->SetBoxExtent(FVector(300.f, 500.f, 300.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);   // never stops bullets or sight (see AAegisStoryTrigger)
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->SetCanEverAffectNavigation(false);
	Trigger->ShapeColor = FColor(255, 170, 60);

	Flight = CreateDefaultSubobject<USceneComponent>(TEXT("Flight"));
	Flight->SetupAttachment(RootComponent);
	Body = MakeMesh(this, TEXT("Body"), Flight);
	MainRotorPivot = CreateDefaultSubobject<USceneComponent>(TEXT("MainRotorPivot"));
	MainRotorPivot->SetupAttachment(Flight);
	MainRotor = MakeMesh(this, TEXT("MainRotor"), MainRotorPivot);
	RotorHub = MakeMesh(this, TEXT("RotorHub"), MainRotorPivot);
	TailRotorPivot = CreateDefaultSubobject<USceneComponent>(TEXT("TailRotorPivot"));
	TailRotorPivot->SetupAttachment(Flight);
	TailRotor = MakeMesh(this, TEXT("TailRotor"), TailRotorPivot);

	RotorAudio = CreateDefaultSubobject<UAudioComponent>(TEXT("RotorAudio"));
	RotorAudio->SetupAttachment(Flight);
	RotorAudio->bAutoActivate = false;
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisHelipadScene::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyLook();   // the editor shows it landed on the pad
}

void AAegisHelipadScene::ApplyLook()
{
	if (!Data) { return; }
	const float S = Data->MeshScale;
	const FRotator Yaw(0.f, Data->MeshYaw, 0.f);
	Body->SetStaticMesh(Data->BodyMesh);
	Body->SetRelativeTransform(FTransform(Yaw, FVector::ZeroVector, FVector(S)));
	// The rotor meshes share the body's pivot: hang each one under a pivot at its hub so it spins in place.
	MainRotor->SetStaticMesh(Data->MainRotorMesh);
	RotorHub->SetStaticMesh(Data->RotorHubMesh);
	TailRotor->SetStaticMesh(Data->TailRotorMesh);
	MainRotorPivot->SetRelativeTransform(FTransform(Yaw, Yaw.RotateVector(Data->MainRotorPivot * S), FVector(S)));
	TailRotorPivot->SetRelativeTransform(FTransform(Yaw, Yaw.RotateVector(Data->TailRotorPivot * S), FVector(S)));
	MainRotor->SetRelativeLocation(-Data->MainRotorPivot);
	RotorHub->SetRelativeLocation(-Data->MainRotorPivot);
	TailRotor->SetRelativeLocation(-Data->TailRotorPivot);
}

void AAegisHelipadScene::BeginPlay()
{
	Super::BeginPlay();
	ApplyLook();
	Flight->SetVisibility(false, true);
	if (ChapterExit) { ChapterExit->bLocked = true; }
}

void AAegisHelipadScene::Play()
{
	if (Phase != EAegisHelipadPhase::Waiting || !Data) { return; }
	Flight->SetVisibility(true, true);
	if (Data->RotorSound)
	{
		RotorAudio->SetSound(Data->RotorSound);
		RotorAudio->AttenuationSettings = Data->RotorAttenuation;
		RotorAudio->SetVolumeMultiplier(Data->RotorVolume);
		RotorAudio->FadeIn(Data->RotorFadeIn, 1.f);
	}
	SetPhase(EAegisHelipadPhase::Approach);
	TickFlight(0.f, 0.0);
	UE_LOG(LogTemp, Log, TEXT("%s: helipad scene starts"), *GetName());
}

void AAegisHelipadScene::SetPhase(EAegisHelipadPhase NewPhase)
{
	Phase = NewPhase;
	PhaseStart = GetWorld()->GetTimeSeconds();
}

FVector AAegisHelipadScene::PlayerLocation() const
{
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	return P ? P->GetActorLocation() : GetActorLocation();
}

float AAegisHelipadScene::GetHeightAbovePad() const
{
	return Flight->GetRelativeLocation().Z;
}

void AAegisHelipadScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Phase == EAegisHelipadPhase::Waiting)
	{
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		if (P && Trigger->IsOverlappingActor(P)) { bPlayerInside = true; }
		if (bPlayerInside && (!WaitForDead || WaitForDead->IsDead())) { Play(); }
		return;
	}
	if (!Data) { return; }
	const double T = GetWorld()->GetTimeSeconds() - PhaseStart;

	// Rotors turn the whole time the helicopter is out.
	const float Main = FMath::Fmod(GetWorld()->GetTimeSeconds() * Data->MainRotorSpeed, 360.0);
	const float Tail = FMath::Fmod(GetWorld()->GetTimeSeconds() * Data->TailRotorSpeed, 360.0);
	MainRotorPivot->SetRelativeRotation(FRotator(0.f, Data->MeshYaw + Main, 0.f));
	TailRotorPivot->SetRelativeRotation(FRotator(0.f, Data->MeshYaw, 0.f).Quaternion() * FQuat(FVector::XAxisVector, FMath::DegreesToRadians(Tail)));

	TickFlight(DeltaSeconds, T);
	switch (Phase)
	{
	case EAegisHelipadPhase::EmreOut: TickEmre(T); break;
	case EAegisHelipadPhase::Lines: TickEmre(T); TickLines(T); break;
	case EAegisHelipadPhase::Cut:
	case EAegisHelipadPhase::Done: TickCut(T); break;
	default: break;
	}
}

void AAegisHelipadScene::TickFlight(float Dt, double T)
{
	const FVector Start = Data->ApproachOffset;
	const FVector Hover(0.f, 0.f, Data->HoverHeight);
	FVector Pos = FVector::ZeroVector;
	FQuat Rot = FQuat::Identity;
	if (Phase == EAegisHelipadPhase::Approach)
	{
		const float A = FMath::Clamp(float(T / Data->ApproachTime), 0.f, 1.f);
		const float E = 1.f - FMath::Square(1.f - A);   // fast in, slows down over the pad
		// Curved path: comes in along the coast and turns onto the pad.
		const FVector C(Start.X * 0.25f, Start.Y, Hover.Z + (Start.Z - Hover.Z) * 0.35f);
		Pos = FMath::Square(1.f - E) * Start + 2.f * (1.f - E) * E * C + FMath::Square(E) * Hover;
		const FVector Dir = 2.f * (1.f - E) * (C - Start) + 2.f * E * (Hover - C);
		const FQuat Heading = FRotator(0.f, Dir.Rotation().Yaw, 0.f).Quaternion();
		const FQuat Facing = FQuat::Slerp(Heading, FQuat::Identity, Smooth((A - 0.55f) / 0.45f));
		const float Pitch = FMath::Lerp(Data->ApproachPitch, Data->FlarePitch, Smooth((A - 0.6f) / 0.3f)) * (1.f - Smooth((A - 0.9f) / 0.1f) * 0.5f);
		const float Roll = Data->ApproachBank * FMath::Sin(PI * A);
		Rot = Facing * FRotator(Pitch, 0.f, Roll).Quaternion();
		Pos.Z += Data->HoverBob * FMath::Sin(T * 2.3) * A;
		if (A >= 1.f) { SetPhase(EAegisHelipadPhase::Settle); }
	}
	else if (Phase == EAegisHelipadPhase::Settle)
	{
		const float S = FMath::Clamp(float(T / Data->SettleTime), 0.f, 1.f);
		Pos = FVector(0.f, 0.f, Hover.Z * (1.f - Smooth(S)) + Data->HoverBob * FMath::Sin(T * 2.3) * (1.f - S));
		Rot = FRotator(Data->FlarePitch * 0.5f * (1.f - Smooth(S)), 0.f, 0.f).Quaternion();
		if (S >= 1.f) { SetPhase(EAegisHelipadPhase::EmreOut); }
	}
	Flight->SetRelativeLocationAndRotation(Pos, Rot);
}

void AAegisHelipadScene::SpawnEmre()
{
	if (!Data->EmreClass) { return; }
	const FVector Door = GetActorTransform().TransformPosition(Data->DoorOffset);
	const FVector Jump = GetActorRotation().RotateVector(Data->JumpVelocity);
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	Emre = GetWorld()->SpawnActor<AAegisCompanion>(Data->EmreClass, Door, FRotator(0.f, Jump.Rotation().Yaw, 0.f), Params);
	if (!Emre) { return; }
	Emre->bFollowing = false;
	Emre->bHelpInCombat = false;
	Emre->LaunchCharacter(Jump, true, true);
	UE_LOG(LogTemp, Log, TEXT("%s: Emre jumps out (%s)"), *GetName(), *Emre->GetName());
}

void AAegisHelipadScene::TickEmre(double T)
{
	if (Phase == EAegisHelipadPhase::EmreOut && !Emre && T >= Data->JumpDelay)
	{
		SpawnEmre();
		if (!Emre) { if (StoryClear()) { StartLines(); } return; }
	}
	if (!Emre) { return; }
	const double Now = GetWorld()->GetTimeSeconds();
	const FVector P = PlayerLocation();
	// Landed = back on the ground after the jump arc (or 2 s after the jump if he never left the ground).
	if (Emre->GetCharacterMovement()->IsFalling()) { bEmreAirborne = true; }
	if (!bEmreLanded && Emre->GetCharacterMovement()->IsMovingOnGround() && (bEmreAirborne ? T > Data->JumpDelay + 0.1 : T > Data->JumpDelay + 2.0))
	{
		bEmreLanded = true;
		EmreLandedAt = Now;
		Emre->GetCharacterMovement()->StopMovementImmediately();
		if (Data->SlipMontage) { Emre->PlayAnimMontage(Data->SlipMontage); }
	}
	// Walk order after the slip; aimed again when the player has moved on (he follows a player who walks off).
	// Also again when he stands still short of the player (an order given while he still slid is dropped by the AI).
	const bool bStuckShort = Emre->GetVelocity().Size2D() < 5.f && FVector::Dist2D(Emre->GetActorLocation(), P) > Data->MeetDistance + 90.f;
	const bool bReaim = bEmreWalking && Phase != EAegisHelipadPhase::Cut && Phase != EAegisHelipadPhase::Done
		&& Now - MeetOrderAt > 0.6 && (FVector::Dist2D(P, MeetFrom) > Data->MeetDistance * 0.6f || bStuckShort);
	if (bEmreLanded && (!bEmreWalking || bReaim) && Now - EmreLandedAt >= Data->SlipTime)
	{
		bEmreWalking = true;
		MeetFrom = P;
		MeetOrderAt = Now;
		FVector Away = (Emre->GetActorLocation() - P).GetSafeNormal2D();
		if (Away.IsNearlyZero()) { Away = FVector::ForwardVector; }
		// Off to the side of the player's view, the side that is further from where he looks.
		const APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
		const FVector View = Pawn ? Pawn->GetControlRotation().Vector().GetSafeNormal2D() : Away;
		FVector A = Away.RotateAngleAxis(Data->MeetSideAngle, FVector::UpVector);
		FVector B = Away.RotateAngleAxis(-Data->MeetSideAngle, FVector::UpVector);
		if (FVector::DotProduct(A, View) > FVector::DotProduct(B, View)) { Swap(A, B); }
		// The far side first, then the other side, then straight between him and the player (a narrow jetty).
		if (!Emre->MoveNear(P + A * Data->MeetDistance) && !Emre->MoveNear(P + B * Data->MeetDistance))
		{
			Emre->MoveNear(P + Away * Data->MeetDistance);
		}
	}
	if (Phase == EAegisHelipadPhase::EmreOut && bEmreWalking)
	{
		const bool bThere = FVector::Dist2D(Emre->GetActorLocation(), P) <= Data->MeetDistance + 90.f;
		if (((bThere && Now - EmreLandedAt > Data->SlipTime + 0.4) || Now - EmreLandedAt >= Data->SlipTime + Data->MeetMaxWait) && StoryClear())
		{
			StartLines();
		}
	}
	// Once he has stopped, he looks at the player while he talks.
	if (bEmreWalking && Emre->GetVelocity().Size2D() < 20.f)
	{
		const FRotator Want(0.f, (P - Emre->GetActorLocation()).Rotation().Yaw, 0.f);
		Emre->SetActorRotation(FMath::RInterpTo(Emre->GetActorRotation(), Want, GetWorld()->GetDeltaSeconds(), 6.f));
	}
}

bool AAegisHelipadScene::StoryClear() const
{
	return !WaitForStory || !WaitForStory->HasStarted() || WaitForStory->IsFinished();
}

void AAegisHelipadScene::StartLines()
{
	SetPhase(EAegisHelipadPhase::Lines);
	NextLine = 0;
	NextLineAt = GetWorld()->GetTimeSeconds() + (Data->Lines.Num() ? Data->Lines[0].Delay : 0.f);
}

void AAegisHelipadScene::TickLines(double T)
{
	const double Now = GetWorld()->GetTimeSeconds();
	while (NextLine < Data->Lines.Num() && Now >= NextLineAt)
	{
		const FAegisStoryLine& L = Data->Lines[NextLine];
		float Hold = L.Duration;
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this))
		{
			Subs->Push(L.Speaker, L.Text, L.Duration);
			if (!L.Sound) { Hold = FMath::Max(Hold, Subs->GetVoiceDuration(L.Text)); }	// wait for the voice before the next line
		}
		if (L.Sound) { UGameplayStatics::PlaySound2D(this, L.Sound); }
		++NextLine;
		NextLineAt = Now + Hold + (Data->Lines.IsValidIndex(NextLine) ? Data->Lines[NextLine].Delay : 0.f);
	}
	if (NextLine >= Data->Lines.Num() && Now >= NextLineAt + Data->CutDelay)
	{
		SetPhase(EAegisHelipadPhase::Cut);
		CutStart = Now;
		TypedChars = 0;
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			PC->SetIgnoreMoveInput(true);
			PC->SetIgnoreLookInput(true);
		}
		if (RotorAudio->IsPlaying()) { RotorAudio->AdjustVolume(Data->CutFadeTime, Data->RotorVolumeInCut); }
		UE_LOG(LogTemp, Log, TEXT("%s: cut to Vural"), *GetName());
	}
}

void AAegisHelipadScene::TickCut(double T)
{
	bool bSent = false;
	const int32 Typed = GetCutTyped(bSent).Len();
	if (Typed > TypedChars)
	{
		if (Data->TypeSound) { UGameplayStatics::PlaySound2D(this, Data->TypeSound, Data->TypeVolume, FMath::FRandRange(0.92f, 1.08f)); }
		TypedChars = Typed;
	}
	if (Phase == EAegisHelipadPhase::Cut && T >= Data->CutDuration + Data->ReportDelay)
	{
		SetPhase(EAegisHelipadPhase::Done);
		if (APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0))
		{
			PC->ResetIgnoreMoveInput();
			PC->ResetIgnoreLookInput();
		}
		RotorAudio->Stop();
		if (ChapterExit)
		{
			ChapterExit->bLocked = false;
			ChapterExit->EndChapter();
		}
		else if (UAegisInGameUISubsystem* UI = UAegisInGameUISubsystem::Get(this))
		{
			UI->ShowChapterReport();
		}
		bReportOpened = true;
		UE_LOG(LogTemp, Log, TEXT("%s: helipad scene done, chapter report"), *GetName());
	}
}

float AAegisHelipadScene::GetCutAlpha() const
{
	if (CutStart < 0.0 || !Data) { return 0.f; }
	return FMath::Clamp(float((GetWorld()->GetTimeSeconds() - CutStart) / Data->CutFadeTime), 0.f, 1.f);
}

FString AAegisHelipadScene::GetCutTyped(bool& bOutSent) const
{
	bOutSent = false;
	if (CutStart < 0.0 || !Data) { return FString(); }
	const FString Full = Data->CutMessage.ToString();
	const double Since = GetWorld()->GetTimeSeconds() - CutStart - Data->CutFadeTime - Data->CutTypeDelay;
	if (Since <= 0.0) { return FString(); }
	const int32 N = FMath::Min(Full.Len(), int32(Since * Data->CutTypeRate));
	bOutSent = N >= Full.Len() && Since * Data->CutTypeRate >= Full.Len() + Data->CutTypeRate * 0.6;
	return Full.Left(N);
}

FText AAegisHelipadScene::GetCutSentText() const
{
	return Data ? Data->CutSent : FText::GetEmpty();
}

const AAegisHelipadScene* AAegisHelipadScene::FindActive(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AAegisHelipadScene> It(World); It; ++It)
	{
		if (It->CutStart >= 0.0) { return *It; }
	}
	return nullptr;
}
