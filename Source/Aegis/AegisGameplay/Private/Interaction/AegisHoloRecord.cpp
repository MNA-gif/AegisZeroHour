// GDD §7.3 · AAegisHoloRecord, AAegisHoloMap (see header).

#include "Interaction/AegisHoloRecord.h"

#include "AegisGameplay.h"
#include "Animation/AnimSequence.h"
#include "Arena/AegisServerDefense.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Companion/AegisCompanion.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

namespace
{
	/** Turns a bone (component space) so that the line from it to Tip points at Goal. */
	void AimBone(UPoseableMeshComponent* C, FName Bone, FName Tip, const FVector& GoalWorld)
	{
		const FVector A = C->GetBoneLocationByName(Bone, EBoneSpaces::WorldSpace), B = C->GetBoneLocationByName(Tip, EBoneSpaces::WorldSpace);
		const FQuat Turn = FQuat::FindBetweenVectors(B - A, GoalWorld - A);
		C->SetBoneRotationByName(Bone, (Turn * C->GetBoneRotationByName(Bone, EBoneSpaces::WorldSpace).Quaternion()).Rotator(), EBoneSpaces::WorldSpace);
	}
}

AAegisHoloRecord::AAegisHoloRecord()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetupAttachment(RootComponent);
	Trigger->SetBoxExtent(FVector(300.f, 250.f, 200.f));
	Trigger->SetCollisionResponseToAllChannels(ECR_Ignore);
	Trigger->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Trigger->SetGenerateOverlapEvents(true);
	Trigger->SetCanEverAffectNavigation(false);
	auto MakeSource = [this](const TCHAR* Name)
	{
		USkeletalMeshComponent* C = CreateDefaultSubobject<USkeletalMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetVisibility(false);
		C->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		return C;
	};
	auto MakeFigure = [this](const TCHAR* Name)
	{
		UPoseableMeshComponent* C = CreateDefaultSubobject<UPoseableMeshComponent>(Name);
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetVisibility(false);
		return C;
	};
	SourceA = MakeSource(TEXT("SourceA"));
	SourceB = MakeSource(TEXT("SourceB"));
	FigureA = MakeFigure(TEXT("FigureA"));
	FigureB = MakeFigure(TEXT("FigureB"));
	Title = CreateDefaultSubobject<UTextRenderComponent>(TEXT("Title"));
	Title->SetupAttachment(RootComponent);
	Title->SetRelativeLocation(FVector(20.f, 40.f, 214.f));
	Title->SetHorizontalAlignment(EHTA_Center);
	Title->SetWorldSize(11.f);
	Title->SetTextRenderColor(FColor(120, 190, 255));
	Title->SetVisibility(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(RootComponent);
	Light->SetRelativeLocation(FVector(60.f, 40.f, 130.f));
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(650.f);
	Light->SetLightColor(FLinearColor(0.25f, 0.6f, 1.f));
	Light->SpecularScale = 0.f;
	Light->SetCastShadows(false);
	Tags.Add(TEXT("StoryTrigger"));
}

void AAegisHoloRecord::BeginPlay()
{
	Super::BeginPlay();
	auto Dress = [this](USkeletalMeshComponent* Source, UPoseableMeshComponent* Figure, USkeletalMesh* Mesh, UAnimSequence* Idle, const FVector& At, float Scale)
	{
		if (!Mesh) { return; }
		const FTransform X(FRotator(0.f, MeshYaw, 0.f), At, FVector(Scale));
		Source->SetRelativeTransform(X);
		Figure->SetRelativeTransform(X);
		Source->SetSkeletalMesh(Mesh);
		Figure->SetSkinnedAssetAndUpdate(Mesh);
		if (Idle) { Source->PlayAnimation(Idle, true); }
		if (Material) { for (int32 i = 0; i < Mesh->GetMaterials().Num(); ++i) { Figure->SetMaterial(i, Material); } }
	};
	Dress(SourceA, FigureA, MeshA, IdleA, FVector::ZeroVector, ScaleA);
	Dress(SourceB, FigureB, MeshB, IdleB, OffsetB, ScaleB);
	Title->SetText(Label);
}

void AAegisHoloRecord::Show(bool bOn)
{
	FigureA->SetVisibility(bOn);
	FigureB->SetVisibility(bOn);
	Title->SetVisibility(bOn);
}

void AAegisHoloRecord::Play()
{
	if (bPlayed) { return; }
	bPlayed = true;
	Age = 0.f;
	if (Sound) { UGameplayStatics::PlaySoundAtLocation(this, Sound, GetActorLocation() + FVector(0.f, 0.f, 120.f)); }
}

void AAegisHoloRecord::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bPlayed)
	{
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		if (P && Trigger->IsOverlappingActor(P)) { Play(); }
		return;
	}
	Age += DeltaSeconds;
	if (Age < Seconds)
	{
		// The picture comes in torn, holds, and is cut.
		const float Beat = FMath::Frac(FMath::Sin(FMath::FloorToFloat(Age * 14.f) * 78.233f) * 43758.5453f);
		const bool bOn = Age > 0.12f && !(Age < 0.7f && Beat < 0.35f) && !(Age > Seconds - 0.35f && Beat < 0.5f);
		Show(bOn);
		Light->SetIntensity(bOn ? 5.f + 2.f * Beat : 0.4f);
		FigureA->CopyPoseFromSkeletalComponent(SourceA);
		FigureB->CopyPoseFromSkeletalComponent(SourceB);
		// The models stand with their arms out: let them hang, with a little life in the body.
		for (UPoseableMeshComponent* F : { FigureA.Get(), FigureB.Get() })
		{
			const FVector Up = FVector::UpVector, Front = GetActorForwardVector();
			const float Sway = 1.5f * FMath::Sin(Age * 1.9f + (F == FigureA ? 0.f : 1.4f));
			for (const TCHAR* Side : { TEXT("_l"), TEXT("_r") })
			{
				const FName U(FString(TEXT("upperarm")) + Side), D(FString(TEXT("lowerarm")) + Side), H(FString(TEXT("hand")) + Side);
				if (F->GetBoneIndex(U) == INDEX_NONE) { continue; }
				const FVector A = F->GetBoneLocationByName(U, EBoneSpaces::WorldSpace);
				const FVector Out = (A - F->GetBoneLocationByName(TEXT("spine_03"), EBoneSpaces::WorldSpace)).GetSafeNormal2D();
				const FVector E = A - Up * 30.f + Out * 6.f - Front * 4.f + Front * Sway * 0.3f;
				AimBone(F, U, D, E);
				AimBone(F, D, H, E - Up * 30.f + Out * 2.f + Front * (7.f + Sway));
			}
		}
		if (FigureA->GetBoneIndex(ArmUpper) != INDEX_NONE && FigureB->GetBoneIndex(ShoulderB) != INDEX_NONE)
		{
			const FVector Goal = FigureB->GetBoneLocationByName(ShoulderB, EBoneSpaces::WorldSpace) + FVector(0.f, 0.f, 9.f);
			const FVector From = FigureA->GetBoneLocationByName(ArmUpper, EBoneSpaces::WorldSpace);
			AimBone(FigureA, ArmUpper, ArmLower, FMath::Lerp(From, Goal, 0.5f) - FVector(0.f, 0.f, 15.f));
			AimBone(FigureA, ArmLower, ArmHand, Goal);
		}
		return;
	}
	Show(false);
	Light->SetIntensity(0.f);
	if (Age > Seconds + 1.4f && !bSaid)
	{
		bSaid = true;
		const APawn* P = UGameplayStatics::GetPlayerPawn(this, 0);
		for (TActorIterator<AAegisCompanion> It(GetWorld()); It && !EmreLine.IsEmpty() && P; ++It)
		{
			if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > EmreDistance) { continue; }
			if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Emre"), EmreLine, 4.2f); }
			break;
		}
		SetActorTickEnabled(false);
	}
}

AAegisHoloMap::AAegisHoloMap()
{
	PrimaryActorTick.bCanEverTick = true;
	Map = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Map"));
	RootComponent = Map;
	Map->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Map->SetCanEverAffectNavigation(false);
	Map->SetCastShadow(false);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Map);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetAttenuationRadius(1100.f);
	Light->SetLightColor(FLinearColor(0.25f, 0.6f, 1.f));
	Light->SpecularScale = 0.f;
	Light->SetCastShadows(false);
}

void AAegisHoloMap::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Shown = FMath::FInterpConstantTo(Shown, !After || After->IsDone() ? 1.f : 0.f, DeltaSeconds, 0.6f);
	const float K = Shown * Shown * (3.f - 2.f * Shown);
	Map->SetVisibility(K > 0.01f);
	Map->SetRelativeScale3D(FVector(1.f, 1.f, FMath::Max(0.02f, K)));   // it is drawn from the table up
	AddActorWorldRotation(FRotator(0.f, DegreesPerSecond * DeltaSeconds, 0.f));
	Light->SetIntensity(14.f * K);
}
