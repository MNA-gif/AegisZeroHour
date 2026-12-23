// GDD §21.11 (§7.3 Mühür salonu) · AAegisSunMirror, AAegisSunEye, AAegisSunPuzzle

#include "Interaction/AegisSunPuzzle.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Camera/CameraComponent.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisTempleData.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/AegisPuffFX.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

#define LOCTEXT_NAMESPACE "AegisTemple"

namespace
{
	const FLinearColor SunColor(1.f, 0.72f, 0.32f);
	const FLinearColor TempleDust(0.52f, 0.34f, 0.2f);

	float FlatAngle(const FVector& A, const FVector& B)
	{
		return FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(static_cast<float>(FVector::DotProduct(A.GetSafeNormal2D(), B.GetSafeNormal2D())), -1.f, 1.f)));
	}
}

// ---------------------------------------------------------------- mirror

AAegisSunMirror::AAegisSunMirror()
{
	PrimaryActorTick.bCanEverTick = true;
	Base = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Base"));
	RootComponent = Base;
	Base->SetMobility(EComponentMobility::Movable);
	Base->SetCollisionProfileName(TEXT("BlockAll"));
	Disc = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Disc"));
	Disc->SetupAttachment(Base);
	Disc->SetMobility(EComponentMobility::Movable);
	Disc->SetCollisionProfileName(TEXT("BlockAll"));
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Base);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetLightColor(SunColor);
	Glow->SetAttenuationRadius(900.f);
	Glow->SetCastShadows(false);
	Grind = CreateDefaultSubobject<UAudioComponent>(TEXT("Grind"));
	Grind->SetupAttachment(Base);
	Grind->bAutoActivate = false;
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
	RestZ = GetActorLocation().Z;
	if (Sunk > 0.f)
	{
		Raised = 0.f;
		SetActorLocation(GetActorLocation() - FVector(0.f, 0.f, Sunk));
		SetActorHiddenInGame(true);
	}
}

float AAegisSunMirror::GetInteractHoldTime(const AAegisPlayerCharacter*) const { return IsHeld() ? 0.f : (Data ? Data->MirrorHold : 0.15f); }
FText AAegisSunMirror::GetInteractPrompt(const AAegisPlayerCharacter*) const { return IsHeld() ? LOCTEXT("LeaveMirror", "Let go") : LOCTEXT("TurnMirror", "Take hold of the mirror"); }

void AAegisSunMirror::Interact(AAegisPlayerCharacter* Player)
{
	if (IsHeld()) { Release(); }
	else { Hold(Player); }
}

void AAegisSunMirror::Hold(AAegisPlayerCharacter* Player)
{
	if (bLocked || !Data || !IsUp()) { return; }
	Holder = Player;
	if (Player) { Player->SetHeldInteractable(this); }
	if (Data->MirrorTurnSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->MirrorTurnSound, GetDisc(), 0.6f, 1.15f); }
}

void AAegisSunMirror::Release()
{
	if (AAegisPlayerCharacter* P = Holder.Get()) { P->SetHeldInteractable(nullptr); }
	Holder.Reset();
	Goal = Yaw;
}

void AAegisSunMirror::SendTo(FVector Point)
{
	const FVector Out = (Point - GetDisc()).GetSafeNormal2D();
	if (Out.IsNearlyZero()) { return; }
	// Straight on when the light comes from the sky; otherwise the face stands half way between the light that comes and the light that goes.
	FVector Face = Out;
	if (!LightFrom.IsNearlyZero())
	{
		Face = (Out - LightFrom).GetSafeNormal2D();
		if (Face.IsNearlyZero()) { return; }          // straight through the mirror: no such angle
	}
	Goal = Yaw + FRotator::NormalizeAxis(static_cast<float>(Face.Rotation().Yaw) - Yaw);
}

void AAegisSunMirror::SetLit(bool bOn, const FVector& From)
{
	if (bOn && !bLit && Data && Data->MirrorLitSound && GetGameTimeSinceCreation() > 1.f) { UGameplayStatics::PlaySoundAtLocation(this, Data->MirrorLitSound, GetDisc()); }
	bLit = bOn;
	LightFrom = bOn ? From.GetSafeNormal2D() : FVector::ZeroVector;
}

void AAegisSunMirror::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data) { return; }
	if (bRise && Raised < 1.f)
	{
		if (Raised <= 0.f)
		{
			SetActorHiddenInGame(false);
			if (Data->SealSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->SealSound, FVector(GetActorLocation().X, GetActorLocation().Y, RestZ), 0.8f, 1.3f); }
		}
		Raised = FMath::Min(1.f, Raised + DeltaSeconds / FMath::Max(0.1f, Data->MirrorRiseTime));
		const float K = FMath::InterpEaseOut(0.f, 1.f, Raised, 2.2f);
		const FVector Floor(GetActorLocation().X, GetActorLocation().Y, RestZ);
		const float Tremble = (1.f - Raised) * 1.2f;
		SetActorLocation(Floor + FVector(FMath::FRandRange(-Tremble, Tremble), FMath::FRandRange(-Tremble, Tremble), -Sunk * (1.f - K)));
		if (AAegisPuffFX* Fx = AAegisPuffFX::Get(GetWorld(), Data->RiseDust); Fx && FMath::FRand() < DeltaSeconds * 26.f) { Fx->Burst(Floor + FVector(0.f, 0.f, 12.f), 3, 95.f, 130.f, 60.f, 50.f, 190.f, 2.2f, TempleDust, 0.4f); }
		if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)); P && P->GetDistanceTo(this) < 2200.f) { P->AddCameraShake(1.3f * DeltaSeconds); }
	}
	if (AAegisPlayerCharacter* P = Holder.Get())
	{
		const UCameraComponent* Eye = P->GetFirstPersonCamera();
		if (bLocked || P->IsDead() || !Eye || FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) > Data->MirrorReach) { Release(); }
		else
		{
			// Where does he look? The light goes there.
			const FVector From = Eye->GetComponentLocation(), Look = Eye->GetForwardVector();
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisMirrorLook), false, this);
			for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Params.AddIgnoredActor(*It); }   // Emre walks through the picture
			FHitResult Hit;
			const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, From, From + Look * 9000.f, ECC_Visibility, Params);
			FVector Point = bHit ? FVector(Hit.ImpactPoint) : From + Look * 9000.f;
			if (FVector::Dist2D(Point, GetDisc()) < 260.f) { Point = GetDisc() + Look * 3000.f; }
			SendTo(Puzzle.IsValid() ? Puzzle->Assist(this, Point) : Point);
		}
	}
	const float Off = FRotator::NormalizeAxis(Goal - Yaw);
	const float Want = FMath::Clamp(Off * Data->MirrorFollow, -Data->MirrorTurnSpeed, Data->MirrorTurnSpeed);
	Speed = FMath::FInterpTo(Speed, Want, DeltaSeconds, 11.f);                       // heavy: it takes a moment to start and to stop
	if (FMath::Abs(Off) < 0.05f && FMath::Abs(Speed) < 1.f) { Yaw = Goal = FRotator::NormalizeAxis(Goal); Speed = 0.f; }
	else { Yaw += FMath::Clamp(Speed * DeltaSeconds, -FMath::Abs(Off), FMath::Abs(Off)); }
	Disc->SetWorldRotation(FRotator(0.f, Yaw, 0.f));
	Glow->SetIntensity(FMath::FInterpTo(Glow->Intensity, bLit ? 60.f : 0.f, DeltaSeconds, 6.f));

	const float Loud = FMath::Clamp(FMath::Abs(Speed) / 45.f, 0.f, 1.f);
	if (Data->GrindSound)
	{
		if (Loud > 0.04f && !Grind->IsPlaying()) { Grind->SetSound(Data->GrindSound); Grind->Play(FMath::FRandRange(0.f, 1.5f)); }
		if (Grind->IsPlaying()) { Grind->SetVolumeMultiplier(FMath::Max(0.01f, Loud)); Grind->SetPitchMultiplier(0.8f + 0.3f * Loud); if (Loud < 0.02f) { Grind->Stop(); } }
	}
}

// ---------------------------------------------------------------- eye

AAegisSunEye::AAegisSunEye()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Iris = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Iris"));
	Iris->SetupAttachment(Mesh);
	Iris->SetMobility(EComponentMobility::Movable);
	Iris->SetCollisionProfileName(TEXT("NoCollision"));
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Mesh);
	Glow->SetRelativeLocation(FVector(70.f, 0.f, 0.f));
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetLightColor(FLinearColor(1.f, 0.62f, 0.2f));
	Glow->SetAttenuationRadius(1100.f);
	Glow->SetCastShadows(false);
}

void AAegisSunEye::BeginPlay()
{
	Super::BeginPlay();
	const int32 Slot = Iris->GetMaterialIndex(TEXT("Glow"));
	IrisLook = Iris->GetStaticMesh() ? Iris->CreateDynamicMaterialInstance(FMath::Max(0, Slot)) : nullptr;
	if (IrisLook) { IrisLook->SetVectorParameterValue(TEXT("Color"), FLinearColor(1.f, 0.55f, 0.14f)); }
}

void AAegisSunEye::Feed(const FVector& Dir, float DeltaSeconds)
{
	if (!Data) { return; }
	Fed = 0.12f;
	const bool bStraight = bAwake && FlatAngle(-Dir, GetActorForwardVector()) < Cone;
	if (bStraight && !bBurning)
	{
		Charge = FMath::Min(1.f, Charge + DeltaSeconds / FMath::Max(0.1f, Data->EyeDrinks));
		if (Charge >= 1.f) { Burn(); }
	}
}

void AAegisSunEye::Burn(bool bAtOnce)
{
	if (bBurning) { return; }
	bBurning = true;
	Charge = 1.f;
	if (Wakes) { Wakes->Rise(); }
	if (bAtOnce || !Data) { return; }
	Flash = 1.f;
	if (Data->EyeSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->EyeSound, GetActorLocation()); }
	if (AAegisPuffFX* Fx = AAegisPuffFX::Get(GetWorld(), Data->ScorchSmoke)) { Fx->Sparks(GetActorLocation() + GetActorForwardVector() * 40.f, GetActorForwardVector(), 46, 620.f, 55.f, FLinearColor(1.f, 0.62f, 0.2f), 46.f, 1.1f); }
	UE_LOG(LogAegisGameplay, Log, TEXT("%s burns"), *GetName());
}

void AAegisSunEye::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Fed -= DeltaSeconds;
	if (!bBurning && Fed <= 0.f) { Charge = FMath::Max(0.f, Charge - DeltaSeconds * 0.35f); }   // it forgets slowly
	Flash = FMath::Max(0.f, Flash - DeltaSeconds * 0.8f);
	Look = FMath::FInterpTo(Look, bAwake ? 1.f : 0.f, DeltaSeconds, 2.5f);
	const float T = GetWorld()->GetTimeSeconds();
	const float Breath = 0.5f + 0.5f * FMath::Sin(T * 2.1f);
	const float Light = bBurning ? 1.f + 0.06f * FMath::Sin(T * 7.f) + Flash * 2.5f : 0.05f + Look * (0.09f + 0.07f * Breath) + 0.75f * Charge + (Fed > 0.f ? 0.06f : 0.f);
	if (IrisLook) { IrisLook->SetScalarParameterValue(TEXT("Glow"), 0.9f * Light); }
	Iris->SetRelativeRotation(FRotator(0.f, 0.f, Iris->GetRelativeRotation().Roll + DeltaSeconds * (bBurning ? 14.f : 60.f * Charge)));
	Glow->SetIntensity(90.f * Light * (bAwake || bBurning ? 1.f : 0.1f));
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
	Spot = CreateDefaultSubobject<UPointLightComponent>(TEXT("Spot"));
	Spot->SetupAttachment(Root);
	Spot->SetUsingAbsoluteLocation(true);
	Spot->SetIntensityUnits(ELightUnits::Candelas);
	Spot->SetIntensity(0.f);
	Spot->SetLightColor(FLinearColor(1.f, 0.66f, 0.28f));
	Spot->SetAttenuationRadius(620.f);
	Spot->SetCastShadows(false);
}

void AAegisSunPuzzle::BeginPlay()
{
	Super::BeginPlay();
	for (AActor* D : Doors) { DoorStarts.Add(D ? D->GetActorLocation() : FVector::ZeroVector); }
	for (AAegisSunMirror* M : Mirrors) { if (M) { M->Puzzle = this; } }
}

int32 AAegisSunPuzzle::GetBurning() const
{
	int32 N = 0;
	for (const AAegisSunEye* E : Eyes) { N += E && E->IsBurning() ? 1 : 0; }
	return N;
}

FVector AAegisSunPuzzle::Assist(const AAegisSunMirror* Mirror, const FVector& Point) const
{
	if (!Mirror || !Data) { return Point; }
	const FVector From = Mirror->GetDisc(), Look = Point - From;
	FVector Best = Point;
	float Least = Data->MirrorAssist;
	const auto Try = [&](const FVector& At) { const float A = FlatAngle(Look, At - From); if (A < Least) { Least = A; Best = At; } };
	for (const AAegisSunMirror* M : Mirrors) { if (M && M != Mirror && M->IsUp()) { Try(M->GetDisc()); } }
	for (const AAegisSunEye* E : Eyes) { if (E && E->bAwake && !E->IsBurning()) { Try(E->GetActorLocation()); } }
	if (GetBurning() >= Eyes.Num()) { Try(GetActorLocation()); }
	return Best;
}

void AAegisSunPuzzle::SetBeam(int32 Index, const FVector& From, const FVector& To, bool bOn)
{
	while (Beams.Num() <= Index * 2 + 1)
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
	// The mesh is a tube of 100 cm along +X, radius 50. Two of them: a soft body and a thin bright heart.
	const FVector D = To - From;
	for (int32 k = 0; k < 2; ++k)
	{
		UStaticMeshComponent* B = Beams[Index * 2 + k];
		B->SetVisibility(bOn);
		if (bOn) { const float R = k ? 0.13f : 0.36f; B->SetWorldTransform(FTransform(D.Rotation(), From, FVector(FMath::Max(1.f, D.Size()) / 100.f, R, R))); }
	}
}

void AAegisSunPuzzle::Burnt(const FVector& At, const FVector& Normal, bool bStone, float DeltaSeconds)
{
	const bool bMoved = FVector::Dist(At, SpotAt) > 45.f;
	SpotFor = bMoved ? 0.f : SpotFor + DeltaSeconds;
	if (bMoved) { SpotAt = At; }
	Spot->SetWorldLocation(At + Normal * 26.f);
	Spot->SetIntensity(FMath::FInterpTo(Spot->Intensity, 34.f + 30.f * FMath::Min(1.f, SpotFor), DeltaSeconds, 8.f));
	if (!bStone) { return; }
	// Light that stays on stone: first smoke, then a mark.
	SmokeIn -= DeltaSeconds;
	if (SpotFor > 0.4f && SmokeIn <= 0.f)
	{
		SmokeIn = 0.16f;
		if (AAegisPuffFX* Fx = AAegisPuffFX::Get(GetWorld(), Data->ScorchSmoke)) { Fx->Jet(At + Normal * 8.f, (Normal * 0.6f + FVector(0.f, 0.f, 1.f)).GetSafeNormal(), 1, 70.f, 16.f, 85.f, 2.4f, FLinearColor(0.28f, 0.24f, 0.2f), 0.26f, 60.f, 16.f); }
	}
	if (SpotFor > 0.7f && FVector::Dist(At, ScorchAt) > 60.f)
	{
		ScorchAt = At;
		if (Data->ScorchDecal)
		{
			const float S = FMath::FRandRange(26.f, 36.f);
			if (UDecalComponent* Mark = UGameplayStatics::SpawnDecalAtLocation(this, Data->ScorchDecal, FVector(24.f, S, S), At, (-Normal).Rotation() + FRotator(0.f, 0.f, FMath::FRandRange(0.f, 360.f)), 60.f)) { Mark->SetFadeIn(0.f, 1.2f); Mark->SetFadeOut(45.f, 12.f, false); }
		}
	}
}

void AAegisSunPuzzle::TraceLight(float DeltaSeconds)
{
	const FVector Seal = GetActorLocation();
	const bool bSealAwake = GetBurning() >= Eyes.Num();
	TArray<AAegisSunMirror*, TInlineAllocator<8>> Done;
	int32 Beam = 0;
	bool bAtSeal = false, bOnStone = false;
	AAegisSunMirror* M = Mirrors.Num() ? Mirrors[0].Get() : nullptr;
	FVector In = FVector::ZeroVector;                                             // the sun comes from the sky: the first mirror throws it straight on
	if (M) { SetBeam(Beam++, SunHole, M->GetDisc(), true); }
	FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisSunBeam), false);
	for (TActorIterator<APawn> It(GetWorld()); It; ++It) { Params.AddIgnoredActor(*It); }   // nobody casts a shadow on the puzzle (Emre stands in the way otherwise)
	while (M && !Done.Contains(M))
	{
		Done.Add(M);
		M->SetLit(true, In);
		const FVector From = M->GetDisc(), Face = FRotator(0.f, M->GetYaw(), 0.f).Vector();
		FVector Dir = Face;
		if (!In.IsNearlyZero())
		{
			const float Meets = FVector::DotProduct(In, Face);
			if (Meets > -0.05f) { break; }                                          // on its back or its edge: the light dies there
			Dir = (In - 2.f * Meets * Face).GetSafeNormal2D();
		}
		FCollisionQueryParams Own = Params; Own.AddIgnoredActor(M);
		FHitResult Hit;
		const FVector End = From + Dir * 9000.f;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, From + Dir * 20.f, End, ECC_Visibility, Own);
		FVector To = bHit ? FVector(Hit.ImpactPoint) : End;
		const float Far = FVector::Dist(From, To);
		AAegisSunMirror* Next = nullptr;
		float NextAlong = 1.e9f;
		for (AAegisSunMirror* O : Mirrors)
		{
			if (!O || O == M || !O->IsUp()) { continue; }
			const float Along = FVector::DotProduct(O->GetDisc() - From, Dir);
			if (Along > 0.f && Along < NextAlong && (Hit.GetActor() == O || Along < Far + 40.f) && FMath::PointDistToLine(O->GetDisc(), Dir, From) < 55.f) { Next = O; NextAlong = Along; }
		}
		bool bEye = false;
		if (Next) { To = Next->GetDisc(); }
		else
		{
			for (AAegisSunEye* E : Eyes)
			{
				if (E && (Hit.GetActor() == E || (FMath::PointDistToLine(E->GetActorLocation(), Dir, From) < 60.f && FVector::DotProduct(E->GetActorLocation() - From, Dir) > 0.f && Far > FVector::Dist(From, E->GetActorLocation()) - 90.f)))
				{
					bEye = true; E->Feed(Dir, DeltaSeconds);
				}
			}
			if (bSealAwake && FMath::PointDistToLine(Seal, Dir, From) < 70.f && FVector::DotProduct(Seal - From, Dir) > 0.f && Far > FVector::Dist(From, Seal) - 120.f) { bAtSeal = true; To = Seal; }
			Burnt(To, bHit ? FVector(Hit.ImpactNormal) : -Dir, bHit && !bEye && !bAtSeal, DeltaSeconds);
			bOnStone = true;
		}
		SetBeam(Beam++, From, To, true);
		M = Next;
		In = Dir;
	}
	if (!bOnStone) { Spot->SetIntensity(FMath::FInterpTo(Spot->Intensity, 0.f, DeltaSeconds, 10.f)); }
	for (int32 i = Beam; i * 2 < Beams.Num(); ++i) { SetBeam(i, FVector::ZeroVector, FVector::ZeroVector, false); }
	for (AAegisSunMirror* O : Mirrors) { if (O && !Done.Contains(O)) { O->SetLit(false); } }
	Lit = Done.Num();
	SealCharge = bAtSeal ? SealCharge + DeltaSeconds : 0.f;
	if (SealCharge > 0.35f) { SolvedFor = FMath::Max(SolvedFor, 0.001f); }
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
	bool bNext = true;                                        // the eyes wake one after the other
	for (AAegisSunEye* E : Eyes) { if (E) { E->bAwake = bNext; bNext = bNext && E->IsBurning(); } }
	TraceLight(DeltaSeconds);
	const int32 Burning = GetBurning();
	if (SolvedFor <= 0.f)
	{
		Eye->SetIntensity(FMath::FInterpTo(Eye->Intensity, bNext ? 26.f + 14.f * FMath::Sin(GetWorld()->GetTimeSeconds() * 2.1f) : 0.f, DeltaSeconds, 3.f));
		if (!bNear) { return; }
		Inside += DeltaSeconds;
		// One line per stage, and only when it takes long.
		if (HintStage <= Burning && Inside > Data->MirrorHintAfter * (HintStage == 0 ? 0.5f : 1.f))
		{
			HintStage = Burning + 1;
			Inside = 0.f;
			const FText Lines[3] = {
				LOCTEXT("MirrorHint1", "Abi, aynay\u0131 tut, bakt\u0131\u011F\u0131n yere d\u00F6n\u00FCyor. Duvarda bir g\u00F6z var, \u0131\u015F\u0131\u011F\u0131 ona ver."),
				LOCTEXT("MirrorHint2", "Yerden yeni bir ayna \u00E7\u0131kt\u0131! \u00D6nce \u0131\u015F\u0131\u011F\u0131 ona g\u00F6nder, sonra o aynay\u0131 \u00F6b\u00FCr g\u00F6ze \u00E7evir."),
				LOCTEXT("MirrorHint3", "Son ayna kap\u0131daki g\u00F6z\u00FC g\u00F6r\u00FCyor abi. \u0130kinciden ona, ondan m\u00FChre.")};
			if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Emre"), Lines[FMath::Clamp(Burning, 0, 2)], 5.f); }
		}
		if (HintStage < Burning) { HintStage = Burning; Inside = 0.f; }
		FAegisObjective O;
		O.Line = bNext ? LOCTEXT("SealGoal", "I\u015EI\u011EI M\u00DCHRE TA\u015EI") : LOCTEXT("MirrorGoal", "I\u015EI\u011EI G\u00D6ZE TA\u015EI");
		O.State = FText::Format(LOCTEXT("EyeState", "G\u00D6Z {0} / {1}"), FText::AsNumber(Burning), FText::AsNumber(Eyes.Num() + 1));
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
	if (AAegisPuffFX* Fx = AAegisPuffFX::Get(GetWorld(), Data->RiseDust); Fx && Opening < 0.95f && FMath::FRand() < DeltaSeconds * 14.f) { Fx->Burst(GetActorLocation() + FVector(-60.f, FMath::FRandRange(-330.f, 330.f), -165.f), 3, 60.f, 110.f, 50.f, 60.f, 230.f, 2.6f, TempleDust, 0.38f); }
	if (AAegisPlayerCharacter* Pl = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)); Pl && bNear) { Pl->AddCameraShake(1.1f * DeltaSeconds); }
	if (Opening >= 1.f) { bOpen = true; OnOpened.Broadcast(); }
}

void AAegisSunPuzzle::RestoreProgressState(int32 State)
{
	SolvedFor = 1000.f;
	Opening = 1.f;
	bOpen = bRumble = true;
	for (AAegisSunEye* E : Eyes) { if (E) { E->Burn(true); } }
	for (int32 i = 0; i < Doors.Num(); ++i) { if (Doors[i] && DoorMoves.IsValidIndex(i) && DoorStarts.IsValidIndex(i)) { Doors[i]->SetActorLocation(DoorStarts[i] + DoorMoves[i]); } }
}

#undef LOCTEXT_NAMESPACE
