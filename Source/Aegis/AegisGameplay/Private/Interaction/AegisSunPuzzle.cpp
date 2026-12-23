// GDD §7.3 Mühür salonu · AAegisSunMirror, AAegisSunPuzzle

#include "Interaction/AegisSunPuzzle.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisTempleData.h"
#include "Engine/World.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

#define LOCTEXT_NAMESPACE "AegisTemple"

// ---------------------------------------------------------------- mirror

AAegisSunMirror::AAegisSunMirror()
{
	PrimaryActorTick.bCanEverTick = true;
	Base = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Base"));
	RootComponent = Base;
	Base->SetCollisionProfileName(TEXT("BlockAll"));
	Disc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Disc"));
	Disc->SetupAttachment(Base);
	Disc->SetMobility(EComponentMobility::Movable);
	Disc->SetCollisionProfileName(TEXT("BlockAll"));
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Base);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetLightColor(FLinearColor(1.f, 0.72f, 0.32f));
	Glow->SetAttenuationRadius(900.f);
	Glow->SetCastShadows(false);
}

void AAegisSunMirror::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Disc->SetRelativeLocation(FVector(0.f, 0.f, DiscHeight));
	Disc->SetWorldRotation(FRotator(0.f, StartYaw, 0.f));
	Glow->SetRelativeLocation(FVector(0.f, 0.f, DiscHeight));
}

void AAegisSunMirror::BeginPlay()
{
	Super::BeginPlay();
	Yaw = Goal = StartYaw;
}

float AAegisSunMirror::GetInteractHoldTime(const AAegisPlayerCharacter*) const { return Data ? Data->MirrorHold : 0.15f; }
FText AAegisSunMirror::GetInteractPrompt(const AAegisPlayerCharacter*) const { return LOCTEXT("TurnMirror", "Turn the mirror"); }

void AAegisSunMirror::Turn()
{
	if (bLocked || IsTurning() || !Data) { return; }
	Goal = Yaw + Data->MirrorStep;
	if (Data->MirrorTurnSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->MirrorTurnSound, GetDisc()); }
}

void AAegisSunMirror::SetLit(bool bOn)
{
	if (bOn && !bLit && Data && Data->MirrorLitSound && GetGameTimeSinceCreation() > 1.f) { UGameplayStatics::PlaySoundAtLocation(this, Data->MirrorLitSound, GetDisc()); }
	bLit = bOn;
}

void AAegisSunMirror::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Data && IsTurning())
	{
		Yaw = FMath::FInterpConstantTo(Yaw, Goal, DeltaSeconds, Data->MirrorStep / Data->MirrorTurnTime);
		if (!IsTurning()) { Yaw = Goal = FRotator::NormalizeAxis(Goal); }
		Disc->SetWorldRotation(FRotator(0.f, Yaw, 0.f));
	}
	Glow->SetIntensity(FMath::FInterpTo(Glow->Intensity, bLit ? 60.f : 0.f, DeltaSeconds, 6.f));
}

// ---------------------------------------------------------------- light and seal

AAegisSunPuzzle::AAegisSunPuzzle()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Eye = CreateDefaultSubobject<UPointLightComponent>(TEXT("Eye"));
	Eye->SetupAttachment(Root);
	Eye->SetIntensityUnits(ELightUnits::Candelas);
	Eye->SetIntensity(0.f);
	Eye->SetLightColor(FLinearColor(1.f, 0.62f, 0.2f));
	Eye->SetAttenuationRadius(1800.f);
}

void AAegisSunPuzzle::BeginPlay()
{
	Super::BeginPlay();
	for (AActor* D : Doors) { DoorStarts.Add(D ? D->GetActorLocation() : FVector::ZeroVector); }
}

void AAegisSunPuzzle::SetBeam(int32 Index, const FVector& From, const FVector& To, bool bOn)
{
	while (Beams.Num() <= Index)
	{
		UStaticMeshComponent* B = NewObject<UStaticMeshComponent>(this);
		B->SetupAttachment(Root);
		B->SetUsingAbsoluteLocation(true); B->SetUsingAbsoluteRotation(true); B->SetUsingAbsoluteScale(true);
		B->SetStaticMesh(Data->BeamMesh);
		B->SetMaterial(0, Data->BeamMaterial);
		B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		B->SetCastShadow(false);
		B->RegisterComponent();
		Beams.Add(B);
	}
	Beams[Index]->SetVisibility(bOn);
	if (!bOn) { return; }
	// The mesh is a tube of 100 cm along +X, radius 50.
	const FVector D = To - From;
	Beams[Index]->SetWorldTransform(FTransform(D.Rotation(), From, FVector(FMath::Max(1.f, D.Size()) / 100.f, 0.34f, 0.34f)));
}

void AAegisSunPuzzle::TraceLight()
{
	const FVector Seal = GetActorLocation();
	TArray<AAegisSunMirror*> Done;
	int32 Beam = 0;
	bool bAtSeal = false;
	AAegisSunMirror* M = Mirrors.Num() ? Mirrors[0] : nullptr;
	if (M) { SetBeam(Beam++, SunHole, M->GetDisc(), true); }
	while (M && !Done.Contains(M))
	{
		Done.Add(M);
		const FVector From = M->GetDisc(), Dir = FRotator(0.f, M->GetYaw(), 0.f).Vector();
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisSunBeam), false, M);
		for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Params.AddIgnoredActor(*It); }   // nobody casts a shadow on the puzzle (Emre stands in the way otherwise)
		FHitResult Hit;
		const FVector End = From + Dir * 9000.f;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, From + Dir * 60.f, End, ECC_Visibility, Params);
		FVector To = bHit ? FVector(Hit.ImpactPoint) : End;
		AAegisSunMirror* Next = nullptr;
		for (AAegisSunMirror* O : Mirrors)
		{
			if (!O || O == M) { continue; }
			const float Along = FVector::DotProduct(O->GetDisc() - From, Dir);
			if (Along > 0.f && Along < (Hit.GetActor() == O ? 1.e6f : FVector::Dist(From, To) + 90.f) && FMath::PointDistToLine(O->GetDisc(), Dir, From) < 45.f) { Next = O; To = O->GetDisc(); break; }
		}
		if (!Next && !M->IsTurning() && FMath::PointDistToLine(Seal, Dir, From) < 60.f && FVector::DotProduct(Seal - From, Dir) > 0.f && FVector::Dist(From, To) > FVector::Dist(From, Seal) - 120.f) { bAtSeal = true; To = Seal; }
		SetBeam(Beam++, From, To, true);
		M = Next;
	}
	for (int32 i = Beam; i < Beams.Num(); ++i) { SetBeam(i, FVector::ZeroVector, FVector::ZeroVector, false); }
	for (AAegisSunMirror* O : Mirrors) { if (O) { O->SetLit(Done.Contains(O)); } }
	Lit = Done.Num();
	if (bAtSeal) { SolvedFor = FMath::Max(SolvedFor, 0.001f); }
}

void AAegisSunPuzzle::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data || !Data->BeamMesh) { return; }
	const AActor* P = UGameplayStatics::GetPlayerPawn(this, 0);
	FVector Mid = GetActorLocation();                         // the hall lies round the mirrors, not round the seal
	int32 Num = 0;
	for (const AAegisSunMirror* M : Mirrors) { if (M) { Mid = Num++ ? Mid + M->GetActorLocation() : M->GetActorLocation(); } }
	Mid /= FMath::Max(Num, 1);
	const bool bNear = P && (P->GetActorLocation() - Mid).GetAbs().X < HallRadius && (P->GetActorLocation() - Mid).GetAbs().Y < HallRadius && FMath::Abs(P->GetActorLocation().Z - GetActorLocation().Z) < 1500.f;
	TraceLight();
	if (SolvedFor <= 0.f)
	{
		// Not in GDD (Karahan 22.12.2026): "3 / 3" means done. Once every mirror has light the last one swings round to the seal by itself.
		AAegisSunMirror* Last = Mirrors.Num() ? Mirrors.Last().Get() : nullptr;
		if (Last && Lit >= Mirrors.Num())
		{
			AllLitFor += DeltaSeconds;
			if (AllLitFor > Data->LastMirrorDelay) { Last->Turn(); }   // does nothing while it still turns
		}
		else if (!Last || !Last->IsTurning()) { AllLitFor = 0.f; }
		if (!bNear) { return; }
		Inside += DeltaSeconds;
		if (!bHinted && Inside > Data->MirrorHintAfter)
		{
			bHinted = true;
			if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Emre"), LOCTEXT("MirrorHint", "Abi, \u0131\u015F\u0131\u011F\u0131 aynadan aynaya ta\u015F\u0131. Sonuncusu kap\u0131daki g\u00F6ze baks\u0131n."), 4.f); }
		}
		FAegisObjective O;
		O.Line = LOCTEXT("MirrorGoal", "I\u015EI\u011EI M\u00DCHRE TA\u015EI");
		O.State = FText::Format(LOCTEXT("MirrorState", "AYNA {0} / {1}"), FText::AsNumber(FMath::Max(0, Lit)), FText::AsNumber(Mirrors.Num()));
		O.Color = FLinearColor(1.f, 0.72f, 0.3f, 1.f);
		UAegisObjectiveSubsystem::Show(this, TEXT("Mirrors"), O);
		return;
	}

	for (AAegisSunMirror* M : Mirrors) { if (M) { M->bLocked = true; } }
	SolvedFor += DeltaSeconds;
	Eye->SetIntensity(FMath::FInterpTo(Eye->Intensity, 260.f, DeltaSeconds, 2.f));
	if (SolvedFor < Data->SealDelay || bOpen) { return; }
	if (!bRumble)
	{
		bRumble = true;
		if (Data->SealSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->SealSound, GetActorLocation()); }
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: the light is on the seal, the door opens"), *GetName());
	}
	Opening = FMath::Min(1.f, Opening + DeltaSeconds / FMath::Max(0.1f, Data->SealOpenTime));
	const float K = Opening * Opening * (3.f - 2.f * Opening);
	for (int32 i = 0; i < Doors.Num(); ++i)
	{
		if (Doors[i] && DoorMoves.IsValidIndex(i)) { Doors[i]->SetActorLocation(DoorStarts[i] + DoorMoves[i] * K); }
	}
	if (AAegisPlayerCharacter* Pl = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)); Pl && bNear) { Pl->AddCameraShake(1.1f * DeltaSeconds); }
	if (Opening >= 1.f) { bOpen = true; OnOpened.Broadcast(); }
}

void AAegisSunPuzzle::RestoreProgressState(int32 State)
{
	SolvedFor = 1000.f;
	Opening = 1.f;
	bOpen = bRumble = bHinted = true;
	for (int32 i = 0; i < Doors.Num(); ++i) { if (Doors[i] && DoorMoves.IsValidIndex(i) && DoorStarts.IsValidIndex(i)) { Doors[i]->SetActorLocation(DoorStarts[i] + DoorMoves[i]); } }
}

#undef LOCTEXT_NAMESPACE
