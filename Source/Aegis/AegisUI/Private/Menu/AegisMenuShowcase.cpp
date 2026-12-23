// GDD §21.12 Main menu · the executions behind the menu (see AegisMenuGameMode.h, UAegisMenuShowData).

#include "Menu/AegisMenuGameMode.h"

#include "Animation/AnimSequence.h"
#include "Combat/AegisGoreSubsystem.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisGoreSettings.h"
#include "Data/AegisAccessibilitySettings.h"
#include "Enemies/AegisGib.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkeletalMesh.h"
#include "ReferenceSkeleton.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AAegisMenuShowcase::AAegisMenuShowcase()
{
	PrimaryActorTick.bCanEverTick = true;
	Floor = CreateDefaultSubobject<USceneComponent>(TEXT("Floor"));
	RootComponent = Floor;
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Suit"));
	Mesh->SetupAttachment(Floor);
	Victim = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Victim"));
	Victim->SetupAttachment(Mesh);
	Prop = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Prop"));
	Prop->SetupAttachment(Mesh);
	Prop->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	for (USkeletalMeshComponent* M : { Mesh.Get(), Victim.Get() })
	{
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetReceivesDecals(false);
		M->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		M->SetForcedLOD(1);
		M->bCastDynamicShadow = true;
	}
	Victim->SetVisibility(false);
}

const FAegisMenuExecution* AAegisMenuShowcase::Current() const
{
	return !Data ? nullptr : (Data->Executions.IsValidIndex(Index) ? &Data->Executions[Index] : &Data->Alone);
}

void AAegisMenuShowcase::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ShowExecution(-1);
}

void AAegisMenuShowcase::BeginPlay()
{
	Super::BeginPlay();
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		TArray<ULightComponent*> Lights;
		It->GetComponents(Lights);
		for (ULightComponent* L : Lights)
		{
			if (Cast<UDirectionalLightComponent>(L)) { if (It->ActorHasTag(TEXT("Menu")) && It->IsA<ADirectionalLight>()) { Moon = { L, L->Intensity }; } }
			else if (It->ActorHasTag(TEXT("Menu"))) { Stage.Add({ L, L->Intensity }); }
		}
	}
	ShowExecution(-1);
}

void AAegisMenuShowcase::SetExecutions(bool bOn)
{
	bOn = bOn && Data && Data->Executions.Num() > 0 && !UAegisAccessibilityLibrary::Get()->bViolenceFilter;
	if (bOn == bExecutions) { return; }
	bExecutions = bOn;
	ShowExecution(bOn ? 0 : -1);
}

void AAegisMenuShowcase::ClearPieces()
{
	for (USceneComponent* P : Pieces) { if (P) { P->DestroyComponent(); } }
	Pieces.Reset();
	Held = nullptr;
	for (const FName B : Hidden) { Victim->UnHideBoneByName(B); }
	Hidden.Reset();
}

void AAegisMenuShowcase::ShowExecution(int32 InIndex)
{
	Index = InIndex;
	Clock = 0.f;
	ClearPieces();
	const FAegisMenuExecution* E = Current();
	if (!E) { return; }
	Done.Init(false, E->Cues.Num());
	auto Start = [](USkeletalMeshComponent* M, UAnimSequence* A)
	{
		M->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		M->SetAnimation(A);
		M->Stop();
	};
	Mesh->SetRelativeRotation(FRotator(0.f, E->Yaw, 0.f));
	if (E->KillerAnim) { Start(Mesh, E->KillerAnim); }
	Victim->SetVisibility(E->VictimMesh && E->VictimAnim);
	if (E->VictimMesh && E->VictimAnim)
	{
		if (Victim->GetSkeletalMeshAsset() != E->VictimMesh) { Victim->SetSkeletalMeshAsset(E->VictimMesh); }
		Victim->SetRelativeTransform(E->VictimAt);
		Start(Victim, E->VictimAnim);
	}
	Prop->SetVisibility(E->Prop != nullptr);
	if (E->Prop)
	{
		Prop->SetStaticMesh(E->Prop);
		Prop->AttachToComponent(Mesh, FAttachmentTransformRules::KeepRelativeTransform, E->PropBone);
		Prop->SetRelativeTransform(E->PropAt);
	}
	Pose();
}

void AAegisMenuShowcase::Pose()
{
	const FAegisMenuExecution* E = Current();
	if (!E) { return; }
	auto At = [this](USkeletalMeshComponent* M, const UAnimSequence* A, bool bLoop)
	{
		const float L = A ? A->GetPlayLength() : 0.f;
		if (L <= 0.f) { return; }
		M->SetPosition(bLoop ? FMath::Fmod(Clock, L) : FMath::Min(Clock, L - 0.001f), false);
	};
	At(Mesh, E->KillerAnim, Index < 0);
	if (Victim->IsVisible()) { At(Victim, E->VictimAnim, false); }
}

void AAegisMenuShowcase::PlayCue(USoundBase* Sound, const FVector& At) const
{
	// The camera stands close: a 2D sound, or the ear of the menu (the spectator pawn) decides how loud it is.
	if (Sound && Data) { UGameplayStatics::PlaySound2D(this, Sound, Data->SoundVolume); }
}

void AAegisMenuShowcase::Fire(const FAegisMenuCueData& C)
{
	UAegisGoreSubsystem* Gore = UAegisGoreSubsystem::Get(this, Data->Gore);
	const UAegisGoreSettings* GS = Data->Gore;
	const FTransform Bone = Victim->GetSocketTransform(C.Bone, RTS_World);
	const FVector At = C.Bone.IsNone() ? Victim->GetComponentLocation() : Bone.GetLocation();
	const FVector Dir = Mesh->GetComponentQuat().RotateVector(C.Dir).GetSafeNormal();
	PlayCue(C.Sound, At);

	auto Throw = [this, GS](UStaticMesh* Piece, const FVector& From, const FRotator& Rot, const FVector& Scale, const FVector& Velocity, float Spin)
	{
		FActorSpawnParameters P;
		P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		if (AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), From, Rot, P))
		{
			Gib->Launch(Piece, Scale, Velocity, FMath::VRand() * Spin, 14.f);
			return Gib;
		}
		return (AAegisGib*)nullptr;
	};
	auto Cap = [this, GS](USceneComponent* Parent, FName Socket, const FVector& Where, const FVector& Normal, bool bNeck) -> UStaticMeshComponent*
	{
		UStaticMesh* M = bNeck && GS->NeckCap ? GS->NeckCap.Get() : GS->StumpCap.Get();
		if (!M || !Parent) { return nullptr; }
		UStaticMeshComponent* K = NewObject<UStaticMeshComponent>(this);
		K->SetStaticMesh(M);
		K->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		K->SetWorldLocationAndRotation(Where, FRotationMatrix::MakeFromZ(Normal).ToQuat());
		K->SetWorldScale3D(FVector((bNeck ? GS->NeckCapRadius : GS->ArmCapRadius) / FMath::Max(1.f, M->GetBounds().BoxExtent.X)));
		K->AttachToComponent(Parent, FAttachmentTransformRules::KeepWorldTransform, Socket);
		K->RegisterComponent();
		Pieces.Add(K);
		return K;
	};
	auto Chunks = [&](int32 Num, float Speed)
	{
		for (int32 i = 0; GS && i < Num && GS->FleshChunks.Num() > 0; ++i)
		{
			Throw(GS->FleshChunks[FMath::RandHelper(GS->FleshChunks.Num())], At + FMath::VRand() * 5.f, FRotator(FMath::FRand() * 360.f, FMath::FRand() * 360.f, 0.f),
				FVector(FMath::FRandRange(0.6f, 1.2f)), FMath::VRandCone(Dir, 1.3f) * Speed * FMath::FRandRange(0.35f, 1.f), 700.f);
		}
	};

	switch (C.Kind)
	{
	case EAegisMenuCue::Blood:
		if (Gore) { Gore->SpawnBurst(At, Dir, C.Strength, 0.f); }
		break;
	case EAegisMenuCue::Stream:
		if (Gore) { Gore->StartStream(Victim, C.Bone, Dir, true, C.Seconds, C.Strength, 0.f); }
		break;
	case EAegisMenuCue::Pool:
		if (Gore) { Gore->SpawnPool(FVector(At.X, At.Y, GetActorLocation().Z + 5.f), C.Strength); }
		break;
	case EAegisMenuCue::Shake:
		ShakeLeft = FMath::Max(ShakeLeft, C.Strength);
		break;
	case EAegisMenuCue::HeadBurst:
	case EAegisMenuCue::Sever:
	{
		const FName Parent = Victim->GetParentBone(C.Bone);
		const bool bNeck = C.Bone.ToString().Contains(TEXT("head"));
		Victim->HideBoneByName(C.Bone, PBO_Term);
		Hidden.Add(C.Bone);
		if (GS)
		{
			const FVector Out = bNeck ? (At - Victim->GetSocketLocation(Parent)).GetSafeNormal() : (Victim->GetSocketLocation(Victim->GetBoneName(Victim->GetBoneIndex(C.Bone) + 1)) - At).GetSafeNormal();
			UStaticMeshComponent* Stump = Cap(Victim, Parent, At - Out * 1.5f, Out, bNeck);
			if (Stump && Gore) { Gore->StartStream(Stump, NAME_None, FVector::UpVector, false, C.Seconds, C.Strength, 0.f); }
			if (C.Kind == EAegisMenuCue::Sever && C.Piece)
			{
				if (C.HoldBone.IsNone()) { Throw(C.Piece, At, Bone.Rotator(), Bone.GetScale3D(), Dir * 320.f + FVector::UpVector * 200.f, 400.f); }
				else
				{
					Held = NewObject<UStaticMeshComponent>(this);
					Held->SetStaticMesh(C.Piece);
					Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					Held->SetReceivesDecals(false);
					Held->SetWorldTransform(Bone);
					Held->AttachToComponent(Mesh, FAttachmentTransformRules::KeepWorldTransform, C.HoldBone);
					Held->RegisterComponent();
					Pieces.Add(Held);
					// The poses only nearly meet: the piece slides the last centimetres into the fist.
					HeldFrom = Held->GetRelativeTransform();
					HeldTo = HeldFrom;
					HeldTime = 0.f;
					FVector End = At + Out * 0.5f;
					if (!C.GripBone.IsNone())
					{
						// The piece was cut from the reference pose (straight arm): its wrist and elbow come from there, not from the posed victim.
						const FReferenceSkeleton& Ref = Victim->GetSkeletalMeshAsset()->GetRefSkeleton();
						auto InPiece = [&Ref, &C](FName Bone)
						{
							FTransform X = FTransform::Identity;
							const int32 Root = Ref.FindBoneIndex(C.Bone);
							for (int32 b = Ref.FindBoneIndex(Bone); b != INDEX_NONE && b != Root; b = Ref.GetParentIndex(b)) { X = X * Ref.GetRefBonePose()[b]; }
							return X.GetLocation();
						};
						const FVector Wrist = InPiece(C.GripBone), Elbow = InPiece(Ref.GetBoneName(Ref.GetParentIndex(Ref.FindBoneIndex(C.GripBone))));
						const FVector Palm(0.f, -5.5f, -2.2f);
						// A fist holds along its X axis; the arm hangs out on the side it is already on.
						const FVector Along = HeldFrom.TransformVectorNoScale((Elbow - Wrist).GetSafeNormal());
						const FQuat Turn = FQuat::FindBetweenNormals(Along, FVector(Along.X >= 0.f ? 1.f : -1.f, 0.f, 0.f));
						HeldTo.SetRotation(Turn * HeldFrom.GetRotation());
						HeldTo.SetLocation(FVector::ZeroVector);
						HeldTo.SetLocation(Palm - HeldTo.TransformPosition(FMath::Lerp(Wrist, Elbow, 0.12f)));
						// The torn end: where the mesh really begins on the line of the upper arm.
						const FVector Axis = Elbow.GetSafeNormal();
						const FBox Box = C.Piece->GetBoundingBox();
						const float Begin = FVector::DotProduct(Box.GetCenter(), Axis) - FVector::DotProduct(Box.GetExtent(), Axis.GetAbs());
						End = Bone.TransformPosition(Axis * (FMath::Max(0.f, Begin) + 4.f));
					}
					if (UStaticMeshComponent* Raw = Cap(Held, NAME_None, End, -Out, bNeck)) { if (Gore) { Gore->StartStream(Raw, NAME_None, FVector::UpVector, false, C.Seconds, C.Strength * 0.7f, 0.f); } }
				}
			}
		}
		if (Gore)
		{
			Gore->SpawnBurst(At, Dir, C.Strength * 2.f, 0.f);
			if (C.Kind == EAegisMenuCue::HeadBurst)
			{
				Gore->SpawnBurst(At, FVector::UpVector + Dir * 0.3f, C.Strength * 1.6f, 0.f);
				for (int32 i = 0; i < 3; ++i) { Gore->SpawnExitSplatter(At, (Dir + FMath::VRand() * 0.5f - FVector::UpVector * 0.5f).GetSafeNormal(), C.Strength, 0.f, this); }
			}
		}
		Chunks(C.Kind == EAegisMenuCue::HeadBurst ? 14 : 4, C.Kind == EAegisMenuCue::HeadBurst ? 520.f : 300.f);
		break;
	}
	case EAegisMenuCue::DropPiece:
		if (Held)
		{
			Throw(Held->GetStaticMesh(), Held->GetComponentLocation(), Held->GetComponentRotation(), Held->GetComponentScale(), Dir * 120.f * C.Strength, 120.f);
			Held->SetVisibility(false, true);
			Held = nullptr;
		}
		break;
	default:
		break;
	}
}

void AAegisMenuShowcase::Lamps(float Dt)
{
	float Level = 1.f;
	if (Dark >= 0.f)
	{
		const float Was = Dark;
		Dark += Dt;
		const float On = Data->DarkSeconds + 0.12f;
		if (Was == 0.f) { PlayCue(Data->LampFailSound, GetActorLocation()); }
		// They stutter, die, and come back with a stutter after the lightning.
		if (Dark < 0.14f) { Level = FMath::Frac(Dark * 21.f) < 0.5f ? 0.25f : 1.f; }
		else if (Dark < On) { Level = 0.f; }
		else if (Dark < On + Data->FlickerSeconds) { Level = FMath::Frac(Dark * 17.f) < 0.4f ? 0.15f : FMath::GetRangePct(On, On + Data->FlickerSeconds, Dark); }
		else { Dark = -1.f; }
		if (!bSwapped && Dark > Data->DarkSeconds * 0.6f)
		{
			bSwapped = true;
			ShowExecution(Next);
		}
		if (Was < Data->DarkSeconds && Dark >= Data->DarkSeconds)
		{
			Flash = 1.f;
			PlayCue(Data->ThunderSound, GetActorLocation());
		}
	}
	for (const FLamp& L : Stage) { if (L.Light.IsValid()) { L.Light->SetIntensity(L.Intensity * Level); } }
	if (Flash > 0.f || Moon.Light.IsValid())
	{
		Flash = FMath::Max(0.f, Flash - Dt * 1.6f);
		const float F = Flash > 0.f ? Flash * Flash * (FMath::Frac(Flash * 5.f) < 0.3f ? 0.35f : 1.f) : 0.f;
		const float Calm = UAegisAccessibilityLibrary::Get()->bReduceFlicker ? 0.25f : 1.f;
		if (Moon.Light.IsValid()) { Moon.Light->SetIntensity(Moon.Intensity + Data->LightningIntensity * F * Calm); }
	}
}

void AAegisMenuShowcase::Tick(float Dt)
{
	Super::Tick(Dt);
	Shake = FVector::ZeroVector;
	const FAegisMenuExecution* E = Current();
	if (!E || !Data) { return; }
	Dt = FMath::Min(Dt, 0.1f);
	// In the dark the new one waits for the lightning.
	if (Dark < 0.f || Dark >= Data->DarkSeconds || !bSwapped) { Clock += Dt; }
	Pose();
	if (Held && HeldTime < 0.3f)
	{
		HeldTime = FMath::Min(0.3f, HeldTime + Dt);
		FTransform T;
		T.Blend(HeldFrom, HeldTo, FMath::SmoothStep(0.f, 0.3f, HeldTime));
		Held->SetRelativeTransform(T);
	}
	for (int32 i = 0; i < E->Cues.Num() && Index >= 0; ++i)
	{
		if (!Done[i] && Clock >= E->Cues[i].Time) { Done[i] = true; Fire(E->Cues[i]); }
	}
	if (ShakeLeft > 0.f)
	{
		ShakeLeft = FMath::Max(0.f, ShakeLeft - Dt * 2.6f);
		const float A = FMath::Square(ShakeLeft) * Data->ShakeSize * UAegisAccessibilityLibrary::Get()->CameraShakeScale;
		Shake = FVector(0.f, FMath::PerlinNoise1D(Clock * 19.f), FMath::PerlinNoise1D(Clock * 23.f + 40.f)) * A * 2.f;
	}
	if (bExecutions && !bHold && Dark < 0.f && Clock >= E->Seconds)
	{
		Next = (Index + 1) % Data->Executions.Num();
		Dark = 0.f;
		bSwapped = false;
	}
	Lamps(Dt);
}
