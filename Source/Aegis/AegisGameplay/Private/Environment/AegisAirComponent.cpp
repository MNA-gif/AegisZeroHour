// GDD §7 chapter atmosphere, §19.7 (Karahan 22.12.2026) · UAegisAirComponent (see header).

#include "Environment/AegisAirComponent.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/MeshComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisAirTuning.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	FLinearColor ToColor(const FVector& V, float A = 0.f) { return FLinearColor(float(V.X), float(V.Y), float(V.Z), A); }
	float Step(float Value, float Goal, float Dt, float Seconds) { return FMath::FInterpConstantTo(Value, Goal, Dt, 1.f / FMath::Max(Seconds, 0.05f)); }
}

UAegisAirComponent::UAegisAirComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;   // after the camera moved
}

UAegisAirComponent* UAegisAirComponent::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return nullptr; }
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (UAegisAirComponent* Air = It->FindComponentByClass<UAegisAirComponent>()) { if (Air->Tuning) { return Air; } }
	}
	return nullptr;
}

UStaticMeshComponent* UAegisAirComponent::MakeVolume(UStaticMesh* Mesh, UMaterialInterface* Material, float Box)
{
	if (!Mesh || !Material) { return nullptr; }
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(GetOwner(), NAME_None, RF_Transient);
	C->SetStaticMesh(Mesh);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetGenerateOverlapEvents(false);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(false);
	C->bReceivesDecals = false;
	C->SetUsingAbsoluteLocation(true);
	C->SetUsingAbsoluteRotation(true);
	C->SetUsingAbsoluteScale(true);
	C->SetupAttachment(this);
	C->RegisterComponent();
	C->SetWorldScale3D(FVector(Box / 1200.0));   // the mesh is a 12 m cube; the quads themselves are placed by the material
	C->SetBoundsScale(1.6f);
	UMaterialInstanceDynamic* MID = C->CreateDynamicMaterialInstance(0, Material);
	MID->SetScalarParameterValue(TEXT("Box"), Box);
	Volumes.Add(C);
	VolumeMIDs.Add(MID);
	return C;
}

void UAegisAirComponent::BeginPlay()
{
	Super::BeginPlay();
	if (Tuning) { Setup(Tuning); }
}

void UAegisAirComponent::Setup(UAegisAirTuning* InTuning)
{
	Tuning = InTuning;
	if (!Tuning || Volumes.Num() > 0) { return; }
	for (const FAegisAirLayer& L : Tuning->Layers)
	{
		if (MakeVolume(Tuning->VolumeMesh, L.Material, L.Box)) { FBlown& B = Blown.AddDefaulted_GetRef(); B.Share = L.WindShare; B.Box = L.Box; B.From = L.FromAmount; }
	}
	if (MakeVolume(Tuning->SplashMesh, Tuning->SplashMaterial, Tuning->SplashBox)) { Blown.AddDefaulted_GetRef().Box = Tuning->SplashBox; }
	if (Tuning->LensMaterial)
	{
		Screen = NewObject<UPostProcessComponent>(GetOwner(), NAME_None, RF_Transient);
		Screen->bUnbound = true;
		Screen->Priority = 50.f;
		Screen->SetupAttachment(this);
		Screen->RegisterComponent();
		LensMID = UMaterialInstanceDynamic::Create(Tuning->LensMaterial, this);
	}
	if (Tuning->BodyMaterial) { BodyMID = UMaterialInstanceDynamic::Create(Tuning->BodyMaterial, this); }
	Velocity = Tuning->Wind;
}

void UAegisAirComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Undress();
	Super::EndPlay(Reason);
}

void UAegisAirComponent::SetAmount(float NewAmount, float BlendTime)
{
	AmountGoal = FMath::Max(NewAmount, 0.f);
	AmountRate = FMath::Abs(AmountGoal - Amount) / FMath::Max(BlendTime, 0.05f);
}

void UAegisAirComponent::SetDownwash(FVector Center, float Strength)
{
	Wash = FVector4(Center, FMath::Max(Strength, 0.f));
}

void UAegisAirComponent::SetIndoors(bool bInside)
{
	if (bIndoors == bInside) { return; }
	bIndoors = bInside;
	NextRoof = 0.f;
	if (bInside) { LensWet = 0.f; }
	Open = bInside ? 0.f : 1.f;
}

void UAegisAirComponent::Undress()
{
	for (const TWeakObjectPtr<UMeshComponent>& M : WetMeshes)
	{
		if (M.IsValid() && M->GetOverlayMaterial() == BodyMID) { M->SetOverlayMaterial(nullptr); }
	}
	WetMeshes.Reset();
}

void UAegisAirComponent::DressFirstPerson(APawn* Pawn)
{
	TArray<AActor*> Actors;
	Pawn->GetAttachedActors(Actors, true, true);
	Actors.Add(Pawn);
	WetMeshes.RemoveAll([](const TWeakObjectPtr<UMeshComponent>& M) { return !M.IsValid(); });
	for (const AActor* A : Actors)
	{
		TInlineComponentArray<UMeshComponent*> Meshes(A);
		for (UMeshComponent* M : Meshes)
		{
			// Only what is drawn for the player's own eyes; an overlay someone else set stays.
			if (M->FirstPersonPrimitiveType != EFirstPersonPrimitiveType::FirstPerson || M->GetOverlayMaterial()) { continue; }
			M->SetOverlayMaterial(BodyMID);
			WetMeshes.AddUnique(M);
		}
	}
}

void UAegisAirComponent::TickComponent(float Dt, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(Dt, TickType, ThisTickFunction);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam || !Tuning || Dt <= 0.f) { return; }
	Clock += Dt;
	const FVector Eye = Cam->GetCameraLocation();
	const FVector Look = Cam->GetCameraRotation().Vector();
	Amount = FMath::FInterpConstantTo(Amount, AmountGoal, Dt, AmountRate);

	// Roof over the head: a short look straight up, a few times a second.
	if (Clock >= NextRoof)
	{
		NextRoof = Clock + 0.15f;
		FHitResult Hit;
		FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisAirRoof), false, Cam->GetViewTarget());
		bRoof = GetWorld()->LineTraceSingleByChannel(Hit, Eye, Eye + FVector(0.0, 0.0, Tuning->RoofHeight), ECC_Visibility, Params);
	}
	bRoof |= bIndoors;
	Open = bFirst ? (bRoof ? 0.f : 1.f) : Step(Open, bRoof ? 0.f : 1.f, Dt, 0.6f);

	// Wind: the world's, plus one that turns after the player and blows into their eyes, both in gusts.
	const FVector Face = -Look.GetSafeNormal2D() * Tuning->TowardPlayer;
	FaceWind = bFirst ? Face : FMath::Lerp(FaceWind, Face, 1.f - FMath::Exp(-Dt / Tuning->TurnTime));
	const float W = 2.f * PI * Clock / Tuning->GustPeriod;
	const float Gust = 1.f + Tuning->GustShare * (0.6f * FMath::Sin(W) + 0.4f * FMath::Sin(W * 2.63f + 1.7f));
	Velocity = FVector((Tuning->Wind.X + FaceWind.X) * Gust, (Tuning->Wind.Y + FaceWind.Y) * Gust, Tuning->Wind.Z);

	const FVector Moved = (Eye - LastCam) / Dt;
	CamVelocity = bFirst || Moved.Size() > 6000.0 ? FVector::ZeroVector : FMath::Lerp(CamVelocity, Moved, 1.f - FMath::Exp(-Dt * 14.f));
	LastCam = Eye;

	const float Shown = bIndoors ? 0.f : Amount * (Tuning->bFadeUnderRoof ? Open : 1.f);
	for (int32 i = 0; i < Volumes.Num(); ++i)
	{
		FBlown& B = Blown[i];
		const FVector Vel = Velocity * B.Share;
		// Kept small for the shader; it only ever needs the rest after dividing by the box.
		B.Offset += Vel * Dt;
		B.Offset = FVector(FMath::Fmod(B.Offset.X, double(B.Box)), FMath::Fmod(B.Offset.Y, double(B.Box)), FMath::Fmod(B.Offset.Z, double(B.Box)));
		const float Here = B.From > 0.f ? FMath::Clamp((Shown - B.From) / FMath::Max(1.f - B.From, 0.1f), 0.f, 2.f) : Shown;
		Volumes[i]->SetVisibility(Here > 0.005f);
		Volumes[i]->SetWorldLocation(Eye);
		UMaterialInstanceDynamic* M = VolumeMIDs[i];
		M->SetVectorParameterValue(TEXT("Eye"), ToColor(Eye));
		M->SetVectorParameterValue(TEXT("Velocity"), ToColor(Vel));
		M->SetVectorParameterValue(TEXT("EyeVelocity"), ToColor(CamVelocity));
		M->SetVectorParameterValue(TEXT("Offset"), ToColor(B.Offset));
		M->SetVectorParameterValue(TEXT("Wash"), FLinearColor(Wash.X, Wash.Y, Wash.Z, Wash.W));
		M->SetScalarParameterValue(TEXT("Amount"), Here);
		M->SetScalarParameterValue(TEXT("Clock"), FMath::Fmod(Clock, 600.f));
	}

	// Screen: wetter when looking up and while running into it, dries under a roof.
	if (LensMID && Screen)
	{
		const float Up = FMath::Clamp(float(Look.Z) * 1.6f + 0.15f, 0.f, 1.f);
		const float Into = FMath::Clamp(float(FVector::DotProduct(CamVelocity, Look)) / 900.f, 0.f, 1.f);
		const float Goal = bRoof ? 0.f : FMath::Clamp((Tuning->LensAmount + Tuning->LensLookUp * FMath::Max(Up, 0.6f * Into)) * FMath::Min(Amount, 1.5f), 0.f, 1.f);
		LensWet = Step(LensWet, Goal, Dt, Goal > LensWet ? Tuning->LensInTime : Tuning->LensDryTime);
		LensClock += Dt * (1.f + 0.6f * Into);
		LensMID->SetScalarParameterValue(TEXT("Wet"), LensWet);
		LensMID->SetScalarParameterValue(TEXT("Clock"), FMath::Fmod(LensClock, 3600.f));
		Screen->AddOrUpdateBlendable(LensMID, LensWet > 0.01f ? 1.f : 0.f);
	}
	if (BodyMID)
	{
		const float Goal = bRoof ? 0.f : FMath::Min(Amount, 1.f);
		BodyWet = Step(BodyWet, Goal, Dt, Goal > BodyWet ? Tuning->BodyInTime : Tuning->BodyDryTime);
		BodyClock += Dt;
		BodyMID->SetScalarParameterValue(TEXT("Wet"), BodyWet);
		BodyMID->SetScalarParameterValue(TEXT("Clock"), FMath::Fmod(BodyClock, 3600.f));
		if (Clock >= NextDress)
		{
			NextDress = Clock + 0.25f;
			APawn* Pawn = UGameplayStatics::GetPlayerPawn(this, 0);
			if (BodyWet <= 0.01f || !Pawn) { Undress(); }
			else { DressFirstPerson(Pawn); }
		}
	}
	bFirst = false;
}

AAegisAirActor::AAegisAirActor()
{
	Air = CreateDefaultSubobject<UAegisAirComponent>(TEXT("Air"));
	RootComponent = Air;
}
