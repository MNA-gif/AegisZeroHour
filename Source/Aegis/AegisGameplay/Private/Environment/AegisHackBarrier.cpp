// GDD §4.13 Hack points / §7.2 Chapter 2 · AAegisHackBarrier

#include "Environment/AegisHackBarrier.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisGoreSubsystem.h"
#include "EngineUtils.h"
#include "Enemies/AegisEnemyBase.h"
#include "GAS/AegisDamageLibrary.h"
#include "Interaction/AegisHackTerminal.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"

namespace AegisBarrier
{
	static const TCHAR* Cube = TEXT("/Engine/BasicShapes/Cube.Cube");
	static const TCHAR* Cylinder = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	static const TCHAR* DoorMaterial = TEXT("/Game/Aegis/Materials/Ch2/MI_HackDoor.MI_HackDoor");
	static const TCHAR* LaserMaterial = TEXT("/Game/Aegis/Materials/Ch2/M_LaserBeam.M_LaserBeam");
	static const TCHAR* DoorSound = TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Door_Open.SFX_Door_Open");
	static const TCHAR* LaserOffSound = TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Laser_Off.SFX_Laser_Off");
	static constexpr float BeamSpacing = 45.f;
}

AAegisHackBarrier::AAegisHackBarrier()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Tags.Add(TEXT("HackBarrier"));
	ObjectiveText = FText::FromString(TEXT("EMRE'Y\u0130 KORU \u2014 LAZER \u015EER\u0130D\u0130"));
	StripDownText = FText::FromString(TEXT("\u015EER\u0130T KAPANDI"));
	AllDownText = FText::FromString(TEXT("LAZER DUVARI \u0130ND\u0130"));
}

void AAegisHackBarrier::BeginPlay()
{
	Super::BeginPlay();
	BuildParts();
	if (bCables && Style == EAegisBarrierStyle::Laser) { BuildCables(); }
}

void AAegisHackBarrier::BuildParts()
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, AegisBarrier::Cube);
	UStaticMesh* Cylinder = LoadObject<UStaticMesh>(nullptr, AegisBarrier::Cylinder);
	UMaterialInterface* DoorMat = LoadObject<UMaterialInterface>(nullptr, AegisBarrier::DoorMaterial);
	UMaterialInterface* LaserMat = LoadObject<UMaterialInterface>(nullptr, AegisBarrier::LaserMaterial);
	const bool bLaser = Style == EAegisBarrierStyle::Laser;
	OpenAlpha.Init(0.f, Segments.Num());
	bOpen.Init(false, Segments.Num());

	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		const FAegisBarrierSegment& Seg = Segments[i];
		UBoxComponent* Box = NewObject<UBoxComponent>(this, *FString::Printf(TEXT("Blocker_%d"), i));
		Box->SetupAttachment(Root);
		Box->SetRelativeLocation(Seg.Center);
		Box->SetBoxExtent(Seg.Extent);
		Box->SetCollisionProfileName(TEXT("BlockAll"));   // pawns and bullets (Visibility)
		Box->SetCanEverAffectNavigation(true);
		Box->RegisterComponent();
		Blockers.Add(Box);

		UMaterialInstanceDynamic* MID = nullptr;
		if (bLaser)
		{
			MID = LaserMat ? UMaterialInstanceDynamic::Create(LaserMat, this) : nullptr;
			// Horizontal beams across the opening (the engine cylinder is 100 cm tall, 50 cm radius, along Z).
			const int32 Beams = FMath::Max(2, FMath::FloorToInt(2.f * Seg.Extent.Z / AegisBarrier::BeamSpacing));
			for (int32 b = 0; b < Beams; ++b)
			{
				UStaticMeshComponent* Beam = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Beam_%d_%d"), i, b));
				Beam->SetupAttachment(Root);
				Beam->SetStaticMesh(Cylinder);
				const float Z = Seg.Center.Z - Seg.Extent.Z + (b + 0.5f) * (2.f * Seg.Extent.Z / Beams);
				Beam->SetRelativeLocation(FVector(Seg.Center.X, Seg.Center.Y, Z));
				Beam->SetRelativeRotation(FRotator(0.f, 0.f, 90.f));   // lie along Y
				Beam->SetRelativeScale3D(FVector(0.025f, 0.025f, 2.f * Seg.Extent.Y / 100.f));
				Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				Beam->SetCastShadow(false);
				Beam->SetCanEverAffectNavigation(false);
				if (MID) { Beam->SetMaterial(0, MID); }
				Beam->RegisterComponent();
				Visuals.Add(Beam);
				Beam->ComponentTags.Add(*FString::Printf(TEXT("Seg%d"), i));
			}
			UPointLightComponent* L = NewObject<UPointLightComponent>(this, *FString::Printf(TEXT("Light_%d"), i));
			L->SetupAttachment(Root);
			L->SetRelativeLocation(Seg.Center);
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(40.f);
			L->SetLightColor(FLinearColor(1.f, 0.08f, 0.05f));
			L->SetAttenuationRadius(FMath::Max(Seg.Extent.Y, Seg.Extent.Z) * 1.6f);
			L->SetCastShadows(false);
			L->RegisterComponent();
			Lights.Add(L);
		}
		else
		{
			UStaticMeshComponent* Panel = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Panel_%d"), i));
			Panel->SetupAttachment(Root);
			Panel->SetStaticMesh(Cube);
			Panel->SetRelativeLocation(Seg.Center);
			Panel->SetRelativeScale3D(Seg.Extent / 50.f);
			Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Panel->SetCanEverAffectNavigation(false);
			if (DoorMat) { MID = UMaterialInstanceDynamic::Create(DoorMat, this); Panel->SetMaterial(0, MID); }
			Panel->RegisterComponent();
			Panel->ComponentTags.Add(*FString::Printf(TEXT("Seg%d"), i));
			Visuals.Add(Panel);
			UPointLightComponent* L = NewObject<UPointLightComponent>(this, *FString::Printf(TEXT("Light_%d"), i));
			L->SetupAttachment(Root);
			L->SetRelativeLocation(Seg.Center + FVector(-Seg.Extent.X - 60.f, 0.f, Seg.Extent.Z * 0.8f));
			L->SetIntensityUnits(ELightUnits::Candelas);
			L->SetIntensity(30.f);
			L->SetLightColor(FLinearColor(1.f, 0.12f, 0.05f));   // red = locked, green = open
			L->SetAttenuationRadius(700.f);
			L->SetCastShadows(false);
			L->RegisterComponent();
			Lights.Add(L);
		}
		MIDs.Add(MID);
	}
}

void AAegisHackBarrier::OpenSegment(int32 Index)
{
	if (!bOpen.IsValidIndex(Index) || bOpen[Index]) { return; }
	bOpen[Index] = true;
	if (UBoxComponent* Box = Blockers.IsValidIndex(Index) ? Blockers[Index].Get() : nullptr)
	{
		Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Box->SetCanEverAffectNavigation(false);
	}
	if (UPointLightComponent* L = Lights.IsValidIndex(Index) ? Lights[Index].Get() : nullptr)
	{
		L->SetLightColor(FLinearColor(0.1f, 1.f, 0.25f));
		if (Style == EAegisBarrierStyle::Laser) { L->SetIntensity(0.f); }
	}
	const FVector At = GetActorTransform().TransformPosition(Segments[Index].Center);
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, Style == EAegisBarrierStyle::Laser ? AegisBarrier::LaserOffSound : AegisBarrier::DoorSound))
	{
		UGameplayStatics::PlaySoundAtLocation(this, S, At);
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: segment %d open (%d / %d)"), *GetName(), Index, GetOpenCount(), Segments.Num());
	if (bObjective) { LastStrip = GetWorld()->GetTimeSeconds(); }
	if (Style == EAegisBarrierStyle::Laser) { SparkSegment(Index); }
	OnSegmentOpened.Broadcast(Index);
	if (IsFullyOpen()) { OnFullyOpen.Broadcast(); }
}

void AAegisHackBarrier::OpenAll()
{
	for (int32 i = 0; i < Segments.Num(); ++i) { OpenSegment(i); }
}

void AAegisHackBarrier::ResetBarrier()
{
	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		bOpen[i] = false;
		OpenAlpha[i] = 0.f;
		if (UBoxComponent* Box = Blockers[i]) { Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics); Box->SetCanEverAffectNavigation(true); }
		if (Lights.IsValidIndex(i) && Lights[i])
		{
			Lights[i]->SetLightColor(FLinearColor(1.f, 0.1f, 0.05f));
			Lights[i]->SetIntensity(Style == EAegisBarrierStyle::Laser ? 40.f : 30.f);
		}
	}
}

bool AAegisHackBarrier::IsSegmentOpen(int32 Index) const
{
	return bOpen.IsValidIndex(Index) && bOpen[Index];
}

int32 AAegisHackBarrier::GetOpenCount() const
{
	int32 N = 0;
	for (const bool b : bOpen) { N += b ? 1 : 0; }
	return N;
}

void AAegisHackBarrier::SetObjectiveActive(bool bActive)
{
	bObjective = bActive;
	if (!bActive) { Current = nullptr; }
}

float AAegisHackBarrier::GetTimeSinceStrip() const
{
	return GetWorld() ? float(GetWorld()->GetTimeSeconds() - LastStrip) : 1000.f;
}

AAegisHackBarrier* AAegisHackBarrier::GetObjectiveBarrier(const UObject* WorldContext)
{
	const UWorld* W = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!W) { return nullptr; }
	for (TActorIterator<AAegisHackBarrier> It(W); It; ++It)
	{
		if (It->bObjective && (!It->IsFullyOpen() || It->GetTimeSinceStrip() < 5.f)) { return *It; }
	}
	return nullptr;
}

void AAegisHackBarrier::PickTerminal()
{
	AAegisHackTerminal* Cur = Current.Get();
	if (Cur && Cur->IsDone()) { Cur = nullptr; }
	if (Cur && Cur->IsHacking()) { return; }
	const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
	if (!P) { return; }
	// The one the player stands next to; a new pick must be clearly nearer, so Emre does not turn round half-way.
	float Best = Cur ? FVector::Dist2D(P->GetActorLocation(), Cur->GetActorLocation()) - 1200.f : TNumericLimits<float>::Max();
	AAegisHackTerminal* Pick = Cur;
	for (const FAegisBarrierSegment& Seg : Segments)
	{
		AAegisHackTerminal* T = Seg.Terminal;
		if (!T || T == Cur || T->IsDone()) { continue; }
		const float D = FVector::Dist2D(P->GetActorLocation(), T->GetActorLocation());
		if (T->IsHacking()) { Pick = T; break; }
		if (D < Best) { Best = D; Pick = T; }
	}
	Current = Pick;
	for (const FAegisBarrierSegment& Seg : Segments) { if (Seg.Terminal) { Seg.Terminal->SetCalled(Seg.Terminal == Pick, Pick != nullptr); } }
}

void AAegisHackBarrier::SparkSegment(int32 Index) const
{
	UAegisGoreSubsystem* Gore = GetWorld()->GetSubsystem<UAegisGoreSubsystem>();
	if (!Gore) { return; }
	const FAegisBarrierSegment& Seg = Segments[Index];
	// Both posts and a few points along the strip spit sparks.
	for (int32 i = 0; i < 10; ++i)
	{
		const float Y = i < 4 ? (i % 2 ? 1.f : -1.f) * Seg.Extent.Y : FMath::FRandRange(-Seg.Extent.Y, Seg.Extent.Y);
		const FVector At = GetActorTransform().TransformPosition(Seg.Center + FVector(0.f, Y, FMath::FRandRange(-0.9f, -0.1f) * Seg.Extent.Z));
		Gore->SpawnSparks(At, FVector(FMath::FRandRange(-0.6f, 0.6f), 0.f, 0.7f).GetSafeNormal(), 1.6f);
	}
}

void AAegisHackBarrier::BuildCables()
{
	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, AegisBarrier::Cube);
	UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, AegisBarrier::LaserMaterial);
	if (!Cube || !Mat) { return; }
	CableDone = UMaterialInstanceDynamic::Create(Mat, this);
	CableDone->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.08f, 0.9f, 1.f));
	CableDone->SetScalarParameterValue(TEXT("Glow"), 0.6f);
	CableShown.Init(-1.f, Segments.Num());
	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		const AAegisHackTerminal* T = Segments[i].Terminal;
		UMaterialInstanceDynamic* Rest = UMaterialInstanceDynamic::Create(Mat, this);
		CableRest.Add(Rest);
		const FVector To = GetActorTransform().TransformPosition(Segments[i].Center - FVector(0.f, 0.f, Segments[i].Extent.Z));
		const FVector From = T ? FVector(T->GetActorLocation().X, T->GetActorLocation().Y, To.Z) : To;
		CablePoints.Add(From + FVector(0, 0, 3.f));
		CablePoints.Add(FVector(To.X + (From.X < To.X ? -140.f : 140.f), From.Y, To.Z + 3.f));
		CablePoints.Add(FVector(To.X + (From.X < To.X ? -140.f : 140.f), To.Y, To.Z + 3.f));
		for (int32 p = 0; p < 4; ++p)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Cable_%d_%d"), i, p));
			C->SetupAttachment(Root);
			C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
			C->SetStaticMesh(Cube);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCanEverAffectNavigation(false);
			C->SetCastShadow(false);
			C->SetMaterial(0, p % 2 ? Rest : CableDone.Get());
			C->SetVisibility(T != nullptr);
			C->RegisterComponent();
			Cables.Add(C);
		}
	}
	UpdateCables();
}

void AAegisHackBarrier::UpdateCables()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 i = 0; i < Segments.Num() && Cables.IsValidIndex(i * 4 + 3); ++i)
	{
		const AAegisHackTerminal* T = Segments[i].Terminal;
		if (!T) { continue; }
		// The next terminal's cable pulses, the others glow faintly.
		const bool bCur = bObjective && Current.Get() == T && !bOpen[i];
		CableRest[i]->SetVectorParameterValue(TEXT("Color"), bCur ? FLinearColor(1.f, 0.45f, 0.05f) : FLinearColor(1.f, 0.06f, 0.03f));
		CableRest[i]->SetScalarParameterValue(TEXT("Glow"), bCur ? 0.35f + 0.3f * FMath::Sin(float(Now) * 5.f) : 0.12f);
		const float F = bOpen[i] ? 1.f : T->GetProgress();
		if (FMath::IsNearlyEqual(F, CableShown[i], 0.002f)) { continue; }
		CableShown[i] = F;
		const FVector* P = &CablePoints[i * 3];
		const float L0 = FVector::Dist(P[0], P[1]), L1 = FVector::Dist(P[1], P[2]);
		const float Done = F * (L0 + L1);
		const auto Lay = [this](UStaticMeshComponent* C, const FVector& A, const FVector& B)
		{
			const float L = FVector::Dist(A, B);
			C->SetVisibility(L > 2.f);
			if (L <= 2.f) { return; }
			C->SetWorldLocationAndRotation((A + B) * 0.5f, (B - A).Rotation());
			C->SetWorldScale3D(FVector(L / 100.f, 0.09f, 0.03f));
		};
		const FVector M0 = FMath::Lerp(P[0], P[1], L0 > 1.f ? FMath::Clamp(Done / L0, 0.f, 1.f) : 1.f);
		const FVector M1 = FMath::Lerp(P[1], P[2], L1 > 1.f ? FMath::Clamp((Done - L0) / L1, 0.f, 1.f) : 1.f);
		Lay(Cables[i * 4], P[0], M0); Lay(Cables[i * 4 + 1], M0, P[1]);
		Lay(Cables[i * 4 + 2], P[1], M1); Lay(Cables[i * 4 + 3], M1, P[2]);
	}
}

void AAegisHackBarrier::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (IsObjectiveActive()) { PickTerminal(); }
	if (Cables.Num() > 0) { UpdateCables(); }

	// Terminals open their segments; a segment with no terminal opens with the first done terminal.
	bool bAnyDone = false;
	for (const FAegisBarrierSegment& Seg : Segments) { if (Seg.Terminal && Seg.Terminal->IsDone()) { bAnyDone = true; break; } }
	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		const AAegisHackTerminal* T = Segments[i].Terminal;
		if (!bOpen[i] && ((T && T->IsDone()) || (!T && bAnyDone))) { OpenSegment(i); }
	}

	// Animate: door panels sink into the floor, laser beams fade out.
	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		const float Target = bOpen[i] ? 1.f : 0.f;
		if (FMath::IsNearlyEqual(OpenAlpha[i], Target)) { continue; }
		OpenAlpha[i] = FMath::FInterpConstantTo(OpenAlpha[i], Target, DeltaSeconds, 1.f / FMath::Max(OpenSeconds, 0.05f));
		const FName SegTag(*FString::Printf(TEXT("Seg%d"), i));
		for (UStaticMeshComponent* V : Visuals)
		{
			if (!V || !V->ComponentHasTag(SegTag)) { continue; }
			if (Style == EAegisBarrierStyle::Door)
			{
				const FAegisBarrierSegment& Seg = Segments[i];
				V->SetRelativeLocation(Seg.Center - FVector(0.f, 0.f, 2.f * Seg.Extent.Z * FMath::SmoothStep(0.f, 1.f, OpenAlpha[i])));
				V->SetVisibility(OpenAlpha[i] < 0.99f);
			}
			else
			{
				V->SetVisibility(OpenAlpha[i] < 0.99f && FMath::FRand() > OpenAlpha[i] * 0.6f);   // flicker off
			}
		}
		if (MIDs.IsValidIndex(i) && MIDs[i]) { MIDs[i]->SetScalarParameterValue(TEXT("Glow"), 1.f - OpenAlpha[i]); }
	}

	// Lasers burn whoever touches them (player and enemies; twice a second).
	if (Style != EAegisBarrierStyle::Laser || LaserDamagePerSecond <= 0.f) { return; }
	DamageTick += DeltaSeconds;
	if (DamageTick < 0.5f) { return; }
	const float Dmg = LaserDamagePerSecond * DamageTick;
	DamageTick = 0.f;
	for (int32 i = 0; i < Segments.Num(); ++i)
	{
		if (bOpen[i]) { continue; }
		const FAegisBarrierSegment& Seg = Segments[i];
		TArray<FOverlapResult> Overlaps;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisLaser), false, this);
		GetWorld()->OverlapMultiByObjectType(Overlaps, GetActorTransform().TransformPosition(Seg.Center), GetActorQuat(),
			FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeBox(Seg.Extent + FVector(30.f, 0.f, 0.f)), Params);
		TSet<AActor*> Done;
		for (const FOverlapResult& O : Overlaps)
		{
			AActor* A = O.GetActor();
			if (!A || Done.Contains(A)) { continue; }
			Done.Add(A);
			const AAegisEnemyBase* E = Cast<AAegisEnemyBase>(A);
			if ((E && !E->IsDead() && !E->GetBoss()) || Cast<AAegisPlayerCharacter>(A))
			{
				UAegisDamageLibrary::ApplyDamage(this, A, Dmg, AegisTags::Damage_Type_Energy);
			}
		}
	}
}

int32 AAegisHackBarrier::GetOpenMask() const
{
	int32 Mask = 0;
	for (int32 i = 0; i < bOpen.Num() && i < 31; ++i) { if (bOpen[i]) { Mask |= 1 << i; } }
	return Mask;
}

void AAegisHackBarrier::RestoreProgressState(int32 State)
{
	for (int32 i = 0; i < bOpen.Num(); ++i)
	{
		if (!(State & (1 << i)) || bOpen[i]) { continue; }
		bOpen[i] = true;
		if (Blockers.IsValidIndex(i) && Blockers[i]) { Blockers[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision); Blockers[i]->SetCanEverAffectNavigation(false); }
		if (Lights.IsValidIndex(i) && Lights[i]) { Lights[i]->SetLightColor(FLinearColor(0.1f, 1.f, 0.25f)); if (Style == EAegisBarrierStyle::Laser) { Lights[i]->SetIntensity(0.f); } }
	}
}
