// GDD §21.9 KOLOS · AAegisKolos (see header): body, moves, brain, look. The attacks are in AegisKolosAttacks.cpp.

#include "Bosses/AegisKolos.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Bosses/AegisKolosIntro.h"
#include "Combat/AegisScriptedMusicSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Environment/AegisPuffFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"

namespace
{
	FVector LerpDir(const FVector& A, const FVector& B, float K) { return FMath::Lerp(A, B, K).GetSafeNormal(UE_SMALL_NUMBER, B); }

	FAegisKolosPose Blend(const FAegisKolosPose& A, const FAegisKolosPose& B, float K)
	{
		FAegisKolosPose P = B;
		P.Waist = FMath::Lerp(A.Waist, B.Waist, K);
		auto Rot = [K](const FRotator& X, const FRotator& Y) { return FRotator(FMath::Lerp(X.Pitch, Y.Pitch, K), FMath::Lerp(X.Yaw, Y.Yaw, K), FMath::Lerp(X.Roll, Y.Roll, K)); };
		P.Hip = Rot(A.Hip, B.Hip); P.Chest = Rot(A.Chest, B.Chest); P.Head = Rot(A.Head, B.Head);
		P.HandR = FMath::Lerp(A.HandR, B.HandR, K); P.HandL = FMath::Lerp(A.HandL, B.HandL, K);
		P.AimR = FMath::Lerp(A.AimR, B.AimR, K); P.AimL = FMath::Lerp(A.AimL, B.AimL, K);
		P.FingersR = LerpDir(A.FingersR, B.FingersR, K); P.FingersL = LerpDir(A.FingersL, B.FingersL, K);
		P.BackR = LerpDir(A.BackR, B.BackR, K); P.BackL = LerpDir(A.BackL, B.BackL, K);
		P.CurlR = FMath::Lerp(A.CurlR, B.CurlR, K); P.CurlL = FMath::Lerp(A.CurlL, B.CurlL, K);
		P.Jaw = FMath::Lerp(A.Jaw, B.Jaw, K); P.Eyes = FMath::Lerp(A.Eyes, B.Eyes, K); P.Heat = FMath::Lerp(A.Heat, B.Heat, K);
		P.Power = FMath::Lerp(A.Power, B.Power, K); P.Spike = FMath::Lerp(A.Spike, B.Spike, K); P.Sand = FMath::Lerp(A.Sand, B.Sand, K); P.Track = FMath::Lerp(A.Track, B.Track, K);
		return P;
	}

	FAegisKolosPose Mirror(const FAegisKolosPose& A)
	{
		auto Y = [](const FVector& V) { return FVector(V.X, -V.Y, V.Z); };
		auto R = [](const FRotator& V) { return FRotator(V.Pitch, -V.Yaw, -V.Roll); };
		FAegisKolosPose P = A;
		P.Waist = Y(A.Waist); P.Hip = R(A.Hip); P.Chest = R(A.Chest); P.Head = R(A.Head);
		P.HandR = Y(A.HandL); P.HandL = Y(A.HandR); P.AimR = A.AimL; P.AimL = A.AimR;
		P.FingersR = Y(A.FingersL); P.FingersL = Y(A.FingersR); P.BackR = Y(A.BackL); P.BackL = Y(A.BackR);
		P.CurlR = A.CurlL; P.CurlL = A.CurlR;
		return P;
	}

	float Ease(EAegisKolosEase E, float A)
	{
		switch (E)
		{
		case EAegisKolosEase::In: return FMath::Pow(A, 2.8f);
		case EAegisKolosEase::Out: return 1.f - FMath::Pow(1.f - A, 2.8f);
		case EAegisKolosEase::Linear: return A;
		default: return A * A * A * (A * (A * 6.f - 15.f) + 10.f);
		}
	}

	template <typename T> void Spring(T& X, T& V, const T& To, const FVector2D& S, float Dt)
	{
		const float W = UE_TWO_PI * S.X;
		const int32 N = FMath::Clamp(FMath::CeilToInt(Dt * 120.f), 1, 8);
		const float H = Dt / N;
		for (int32 i = 0; i < N; ++i) { V += ((To - X) * (W * W) - V * (2.f * S.Y * W)) * H; X += V * H; }
	}

	FVector AsVector(const FRotator& R) { return FVector(R.Pitch, R.Yaw, R.Roll); }
	FQuat AsQuat(const FVector& V) { return FRotator(V.X, V.Y, V.Z).Quaternion(); }
}

AAegisKolos::AAegisKolos()
{
	GetCapsuleComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetCapsuleComponent()->SetCanEverAffectNavigation(false);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Head->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetVisibility(false);
	Head->SetVisibility(false);
	Body->SetHiddenInGame(true);
	Head->SetHiddenInGame(true);
	GetCharacterMovement()->GravityScale = 0.f;
	GetCharacterMovement()->DefaultLandMovementMode = MOVE_None;
	GetCharacterMovement()->bUseRVOAvoidance = false;
	GetCharacterMovement()->PrimaryComponentTick.bStartWithTickEnabled = false;
	AutoPossessAI = EAutoPossessAI::Disabled;
	AIControllerClass = nullptr;
	bUseControllerRotationYaw = false;

	Rig = CreateDefaultSubobject<USceneComponent>(TEXT("Rig"));
	Rig->SetupAttachment(GetCapsuleComponent());
	auto Light = [this](const TCHAR* Name, const FLinearColor& Color, float Range)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(Name);
		L->SetupAttachment(Rig);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		L->SetLightColor(Color);
		L->SetAttenuationRadius(Range);
		L->SetCastShadows(false);
		return L;
	};
	EyeLight = Light(TEXT("EyeLight"), FLinearColor(1.f, 0.04f, 0.01f), 2600.f);
	FurnaceLight = Light(TEXT("FurnaceLight"), FLinearColor(1.f, 0.33f, 0.07f), 3000.f);
	CoreLight = Light(TEXT("CoreLight"), FLinearColor(1.f, 0.28f, 0.05f), 3600.f);
}

AAegisPlayerCharacter* AAegisKolos::Player() const { return Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)); }
AAegisPuffFX* AAegisKolos::Puffs() const { return Data ? AAegisPuffFX::Get(GetWorld(), Data->Puffs) : nullptr; }
int32 AAegisKolos::Phase() const { return GetBoss() ? FMath::Max(0, GetBoss()->GetPhaseIndex()) : 0; }
FVector AAegisKolos::ToWorld(const FVector& V) const { return GetActorTransform().TransformPosition(V - FVector(0.f, 0.f, Data ? Data->ActorHeight : 0.f)); }
FVector AAegisKolos::ToRig(const FVector& V) const { return GetActorTransform().InverseTransformPosition(V) + FVector(0.f, 0.f, Data ? Data->ActorHeight : 0.f); }

FVector AAegisKolos::PartWorld(FName Name, const FVector& Local) const
{
	const int32* I = Index.Find(Name);
	return I ? ToWorld(Parts[*I].World.TransformPosition(Local)) : GetActorLocation();
}

FVector AAegisKolos::GetFace() const { return PartWorld(TEXT("Head"), FVector(330.f, 0.f, 520.f)); }
FVector AAegisKolos::GetCore() const { return PartWorld(TEXT("Core")); }
FVector AAegisKolos::GetHand(bool bLeft) const { return PartWorld(bLeft ? TEXT("HandL") : TEXT("HandR"), FVector(0.f, 0.f, -450.f)); }
bool AAegisKolos::IsCoreOpen() const { return Pose.Spike > 0.6f && !bFalling; }

void AAegisKolos::BeginPlay()
{
	Super::BeginPlay();
	SetActorTickEnabled(true);
	GetCharacterMovement()->SetMovementMode(MOVE_None);
	if (!Data) { UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no Kolos data"), *GetName()); return; }
	Far = NewObject<USoundAttenuation>(this);
	Far->Attenuation.AttenuationShapeExtents = FVector(2600.f, 0.f, 0.f);
	Far->Attenuation.FalloffDistance = 15000.f;

	Rig->SetRelativeLocation(FVector(0.f, 0.f, -Data->ActorHeight));
	for (const FAegisKolosPart& D : Data->Parts)
	{
		FPart P;
		P.Pivot = D.Pivot;
		P.bFlip = D.bFlip;
		const FString N = D.Name.ToString();
		P.bLeft = N.EndsWith(TEXT("L"));
		static const TPair<const TCHAR*, EKind> Named[] = { { TEXT("Hips"), EKind::Hips }, { TEXT("Belly"), EKind::Belly }, { TEXT("Chest"), EKind::Chest }, { TEXT("Turbine"), EKind::Turbine },
			{ TEXT("Bellows"), EKind::Bellows }, { TEXT("Head"), EKind::Head }, { TEXT("Jaw"), EKind::Jaw }, { TEXT("Eyes"), EKind::Eyes }, { TEXT("Pauldron"), EKind::Pauldron }, { TEXT("Flywheel"), EKind::Flywheel },
			{ TEXT("Gear"), EKind::Gear }, { TEXT("Piston"), EKind::Piston }, { TEXT("Spike1"), EKind::Spike1 }, { TEXT("Spike2"), EKind::Spike2 }, { TEXT("Spike3"), EKind::Spike3 },
			{ TEXT("Claw"), EKind::Claw }, { TEXT("Core"), EKind::Core }, { TEXT("Upper"), EKind::Upper }, { TEXT("Fore"), EKind::Fore }, { TEXT("Hand"), EKind::Hand },
			{ TEXT("T1"), EKind::ThumbA }, { TEXT("T2"), EKind::ThumbB }, { TEXT("F"), EKind::FingerA }, { TEXT("G"), EKind::FingerB } };
		for (const TPair<const TCHAR*, EKind>& K : Named) { if (N.StartsWith(K.Key, ESearchCase::CaseSensitive)) { P.Kind = K.Value; break; } }
		if (P.Kind == EKind::Piston || P.Kind == EKind::FingerA || P.Kind == EKind::FingerB)
		{
			for (const TCHAR C : N) { if (FChar::IsDigit(C)) { P.N = C - TEXT('0'); } }
		}
		if (const int32* Up = Index.Find(D.Parent)) { P.Parent = *Up; }
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this, *FString::Printf(TEXT("Part_%s"), *N));
		C->SetMobility(EComponentMobility::Movable);
		C->SetupAttachment(Rig);
		C->SetStaticMesh(D.Mesh);
		C->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		C->SetCollisionObjectType(ECC_WorldDynamic);
		C->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		C->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
		C->SetGenerateOverlapEvents(false);
		C->SetCanEverAffectNavigation(false);
		C->bReceivesDecals = false;
		if (P.Kind == EKind::Head || P.Kind == EKind::Eyes || P.Kind == EKind::Jaw) { C->ComponentTags.Add(TEXT("Face")); }
		if (P.Kind == EKind::Core || P.Kind == EKind::Claw || P.Kind == EKind::Spike3) { C->ComponentTags.Add(TEXT("KolosCore")); }
		C->RegisterComponent();
		P.Comp = C;
		PartComps.Add(C);
		Index.Add(D.Name, Parts.Add(P));
	}

	BeamCore = NewObject<UStaticMeshComponent>(this, TEXT("Beam"));
	BeamCore->SetMobility(EComponentMobility::Movable);
	BeamCore->SetupAttachment(Rig);
	BeamCore->SetStaticMesh(Data->BeamMesh);
	if (Data->BeamMaterial) { BeamCore->SetMaterial(0, Data->BeamMaterial); }
	BeamCore->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	BeamCore->SetCastShadow(false);
	BeamCore->SetVisibility(false);
	BeamCore->RegisterComponent();

	EngineAudio = MakeLoop(Data->EngineLoop, EyeLight);
	CoreAudio = MakeLoop(Data->CoreLoop, CoreLight);
	BeamAudio = MakeLoop(Data->BeamLoop, EyeLight);

	OnDied.AddDynamic(this, &AAegisKolos::HandleGone);
	if (UAegisBossComponent* B = GetBoss()) { B->OnPhaseChanged.AddDynamic(this, &AAegisKolos::HandlePhase); }

	StartMove(TEXT("Dormant"));
	if (Move)
	{
		Pose = Evaluate(*Move, 0.f, false);
		ResolveAim(Pose);
		From = Pose;
		SWaist.X = Pose.Waist; SHip.X = AsVector(Pose.Hip); SChest.X = AsVector(Pose.Chest); SHead.X = AsVector(Pose.Head); SHand[0].X = Pose.HandR; SHand[1].X = Pose.HandL;
		SWaist.V = SHip.V = SChest.V = SHead.V = SHand[0].V = SHand[1].V = FVector::ZeroVector;
		SandNow = Pose.Sand;
	}
	SKick.X = SKick.V = 0.f;
	SolveRig(0.f);
	ApplyLook(0.f);
}

void AAegisKolos::EndPlay(const EEndPlayReason::Type Reason)
{
	ClearAttacks();
	Super::EndPlay(Reason);
}

UAudioComponent* AAegisKolos::MakeLoop(USoundBase* Sound, USceneComponent* On)
{
	if (!Sound) { return nullptr; }
	UAudioComponent* A = NewObject<UAudioComponent>(this);
	A->SetupAttachment(On);
	A->SetSound(Sound);
	A->AttenuationSettings = Far;
	A->bAutoActivate = false;
	A->bAutoDestroy = false;
	A->SetVolumeMultiplier(0.001f);
	A->RegisterComponent();
	return A;
}

void AAegisKolos::PlayAt(USoundBase* Sound, const FVector& At, float Volume, float Pitch) const
{
	if (Sound) { UGameplayStatics::PlaySoundAtLocation(this, Sound, At, Volume, Pitch * FMath::FRandRange(0.96f, 1.04f), 0.f, Far); }
}

// ---------------------------------------------------------------- pose

FAegisKolosPose AAegisKolos::Evaluate(const FAegisKolosMove& M, float T, bool bMirror) const
{
	if (M.Keys.IsEmpty()) { return Pose; }
	auto Key = [this, &M, bMirror](int32 i) { FAegisKolosPose P = bMirror ? Mirror(M.Keys[i].Pose) : M.Keys[i].Pose; ResolveAim(P); return P; };
	int32 i = 0;
	while (i + 1 < M.Keys.Num() && M.Keys[i + 1].Time <= T) { ++i; }
	if (i + 1 >= M.Keys.Num()) { return Key(M.Keys.Num() - 1); }
	const float Span = FMath::Max(0.001f, M.Keys[i + 1].Time - M.Keys[i].Time);
	const float A = FMath::Clamp((T - M.Keys[i].Time) / Span, 0.f, 1.f);
	return Blend(Key(i), Key(i + 1), Ease(M.Keys[i + 1].Ease, A));
}

void AAegisKolos::ResolveAim(FAegisKolosPose& P) const
{
	P.HandR += AimRig * P.AimR; P.AimR = 0.f;
	P.HandL += AimRig * P.AimL; P.AimL = 0.f;
}

void AAegisKolos::UpdateSprings(const FAegisKolosPose& Want, float Dt)
{
	if (const int32 *UR = Index.Find(TEXT("UpperR")), *UL = Index.Find(TEXT("UpperL")); UR && UL && Dt > 0.f)
	{
		const float Reach = (Data->UpperLength + Data->ForeLength) * 0.95f;
		FVector Need = FVector::ZeroVector;
		float Slack = 1.e6f;
		for (int32 i = 0; i < 2; ++i)
		{
			const FVector D = (i ? Want.HandL : Want.HandR) - Parts[i ? *UL : *UR].World.GetLocation();
			const float Short = D.Size() - Reach;
			Slack = FMath::Min(Slack, -Short);
			if (Short > 0.f && Want.Track > 0.01f) { Need += D.GetSafeNormal() * FVector(1.f, 0.55f, 0.5f) * Short; }
		}
		ReachShift += Need * FMath::Min(1.f, Dt * 7.f);
		if (Slack > 150.f) { ReachShift *= FMath::Exp(-Dt * 1.6f); }
		ReachShift = ReachShift.GetClampedToMaxSize(Data->MaxReachShift);
	}
	Spring(SWaist.X, SWaist.V, Want.Waist + ReachShift, Data->BodySpring, Dt);
	Spring(SHip.X, SHip.V, AsVector(Want.Hip), Data->BodySpring, Dt);
	Spring(SChest.X, SChest.V, AsVector(Want.Chest), Data->BodySpring, Dt);
	Spring(SHead.X, SHead.V, AsVector(Want.Head), Data->BodySpring * FVector2D(0.8f, 1.f), Dt);
	Spring(SHand[0].X, SHand[0].V, Want.HandR, Data->HandSpring, Dt);
	Spring(SHand[1].X, SHand[1].V, Want.HandL, Data->HandSpring, Dt);
	Spring(SKick.X, SKick.V, 0.f, FVector2D(3.1f, 0.16f), Dt);
	Pose = Want;
	Pose.Waist = SWaist.X;
	Pose.HandR = SHand[0].X;
	Pose.HandL = SHand[1].X;
}

void AAegisKolos::SolveRig(float Dt)
{
	if (Parts.IsEmpty()) { return; }
	Clock += Dt;
	const float Power = FMath::Max(0.f, Pose.Power);
	SpinA += Dt * Power; SpinB += Dt * Power; Pump += Dt * Power * 5.2f; Breath += Dt * (0.35f + 0.5f * Power) * (Power > 0.01f ? 1.f : 0.f);
	const float Live = FMath::Clamp(Power, 0.f, 1.f);
	const float BreathS = FMath::Sin(Breath * 2.3f);
	// The machine shivers when it runs hot.
	const float Shiver = Live * (0.05f + 0.35f * FMath::Max(0.f, Power - 1.f));
	const FVector Rattle(FMath::PerlinNoise1D(Clock * 17.f), FMath::PerlinNoise1D(Clock * 19.f + 40.f), FMath::PerlinNoise1D(Clock * 23.f + 80.f));

	// The head looks at the player on its own, within its neck.
	FVector2D Look = FVector2D::ZeroVector;
	if (Pose.Track > 0.01f)
	{
		const AAegisPlayerCharacter* P = Player();
		const FVector To = P ? ToRig(P->GetActorLocation()) : AimRig;
		const int32* H = Index.Find(TEXT("Head"));
		const FVector Eye = H ? Parts[*H].World.TransformPosition(FVector(0.f, 0.f, 500.f)) : FVector(0.f, 0.f, 3500.f);
		const FRotator Dir = (To - Eye).Rotation();
		const float Lean = SHip.X.X + SChest.X.X;
		Look.X = FMath::Clamp(FRotator::NormalizeAxis(Dir.Pitch) - Lean, -42.f, 24.f) * Pose.Track;
		Look.Y = FMath::Clamp(FRotator::NormalizeAxis(Dir.Yaw) - Turn * Pose.Track, -34.f, 34.f) * Pose.Track;
	}
	const float Yaw = Turn;

	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		FPart& P = Parts[i];
		if (P.Kind == EKind::Upper || P.Kind == EKind::Fore || P.Kind == EKind::Hand) { if (P.Kind == EKind::Upper) { SolveArm(P.bLeft); } }
		else
		{
			FQuat Q = FQuat::Identity;
			FVector L = P.Pivot, S = FVector::OneVector;
			const float Side = P.bFlip ? -1.f : 1.f;
			switch (P.Kind)
			{
			case EKind::Hips:
				L += SWaist.X + FVector(0.f, 0.f, BreathS * 7.f * Live + SKick.X * 26.f);
				Q = FRotator(0.f, Yaw * 0.35f, 0.f).Quaternion() * AsQuat(SHip.X * 0.4f);
				break;
			case EKind::Belly:
				Q = FRotator(0.f, Yaw * 0.25f, 0.f).Quaternion() * AsQuat(SHip.X * 0.6f);
				break;
			case EKind::Chest:
				Q = FRotator(0.f, Yaw * 0.40f, 0.f).Quaternion() * AsQuat(SChest.X + FVector(BreathS * 0.7f * Live + SKick.X * 2.2f, 0.f, FMath::Sin(Breath * 1.15f) * 0.5f * Live) + Rattle * Shiver);
				break;
			case EKind::Head:
				Q = AsQuat(SHead.X + FVector(Look.X - BreathS * 0.8f * Live + SKick.X * 3.f, Look.Y, 0.f) + Rattle * Shiver * 2.2f);
				break;
			case EKind::Jaw: Q = FRotator(-Pose.Jaw * 24.f - FMath::Abs(Rattle.X) * Shiver * 3.f, 0.f, 0.f).Quaternion(); break;
			case EKind::Turbine: Q = FQuat(FVector::XAxisVector, SpinA * 9.5f); break;
			case EKind::Bellows: S.Z = 1.f + BreathS * 0.09f * Live; break;
			case EKind::Flywheel: Q = FQuat(FVector::XAxisVector, SpinB * 2.6f); break;
			case EKind::Gear: Q = FQuat(FVector::XAxisVector, -SpinB * 5.4f); break;
			case EKind::Piston:
			{
				const float A = FMath::Sin(Pump + P.N * 1.7f);
				L.Z += (A > 0.f ? FMath::Pow(A, 0.6f) : -FMath::Pow(-A, 1.6f)) * 95.f * Live - 60.f;
				break;
			}
			case EKind::Pauldron:
			{
				// The shoulder follows the raised arm a little.
				const FVector Hand = P.bLeft ? Pose.HandL : Pose.HandR;
				const FVector Sh = P.Parent != INDEX_NONE ? Parts[P.Parent].World.TransformPosition(P.Pivot) : P.Pivot;
				const float Up = FMath::Clamp((Hand.Z - Sh.Z + 1600.f) / 3000.f, 0.f, 1.f);
				Q = FRotator(0.f, 0.f, (P.bLeft ? 1.f : -1.f) * Up * -16.f).Quaternion() * FRotator(FMath::Clamp((Hand.X - Sh.X) / 3000.f, -1.f, 1.f) * 9.f, 0.f, 0.f).Quaternion();
				break;
			}
			case EKind::Spike1:
			{
				const float A = FMath::Clamp(Pose.Spike * 2.2f, 0.f, 1.f);
				Q = FRotator(Data->SpikePitch, 0.f, 0.f).Quaternion() * FRotator(0.f, 0.f, Data->SpikeRoll).Quaternion();
				L -= Q.GetUpVector() * 760.f * (1.f - A);
				break;
			}
			case EKind::Spike2: L.Z *= FMath::Clamp(Pose.Spike * 2.4f - 0.55f, 0.f, 1.f); break;
			case EKind::Spike3: L.Z *= FMath::Clamp(Pose.Spike * 2.4f - 0.95f, 0.f, 1.f); break;
			case EKind::Claw: L.Z *= FMath::Clamp(Pose.Spike * 2.4f - 1.3f, 0.05f, 1.f); break;
			case EKind::Core:
				Q = FQuat(FVector::ZAxisVector, Clock * 1.6f);
				S *= (0.92f + 0.10f * FMath::Sin(Clock * 9.f) + HitFlash * 0.18f) * FMath::Clamp(Pose.Spike * 3.f - 1.6f, 0.1f, 1.f);
				break;
			case EKind::FingerA:
			case EKind::FingerB:
			{
				const float Curl = FMath::Clamp((P.bLeft ? Pose.CurlL : Pose.CurlR) + (P.N - 2.5f) * 0.05f, 0.f, 1.05f);
				Q = FQuat(FVector::XAxisVector, -Side * FMath::DegreesToRadians((P.Kind == EKind::FingerA ? 78.f : 98.f) * Curl));
				if (P.Kind == EKind::FingerA) { Q = FQuat(FVector::YAxisVector, FMath::DegreesToRadians((P.N - 2.5f) * 7.f * (1.f - Curl))) * Q; }   // open hand: the fingers spread
				break;
			}
			case EKind::ThumbA:
			{
				const float Curl = P.bLeft ? Pose.CurlL : Pose.CurlR;
				Q = FQuat(FVector::XAxisVector, -Side * FMath::DegreesToRadians(20.f + 48.f * Curl)) * FQuat(FVector::YAxisVector, -FMath::DegreesToRadians(FMath::Lerp(38.f, -22.f, Curl)));
				break;
			}
			case EKind::ThumbB: Q = FQuat(FVector::XAxisVector, -Side * FMath::DegreesToRadians(12.f + 50.f * (P.bLeft ? Pose.CurlL : Pose.CurlR))); break;
			default: break;
			}
			const FTransform Up = P.Parent != INDEX_NONE ? Parts[P.Parent].World : FTransform::Identity;
			// Scale stays with the piece itself.
			P.World = FTransform(Up.GetRotation() * Q, Up.TransformPositionNoScale(L), S);
		}
	}
	for (FPart& P : Parts)
	{
		if (!P.Comp) { continue; }
		FTransform X = P.World;
		if (P.bFlip) { X.SetScale3D(X.GetScale3D() * FVector(1.f, -1.f, 1.f)); }
		P.Comp->SetRelativeTransform(X, false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void AAegisKolos::SolveArm(bool bLeft)
{
	const TCHAR* C = bLeft ? TEXT("L") : TEXT("R");
	const int32* U = Index.Find(*FString::Printf(TEXT("Upper%s"), C));
	const int32* F = Index.Find(*FString::Printf(TEXT("Fore%s"), C));
	const int32* H = Index.Find(*FString::Printf(TEXT("Hand%s"), C));
	if (!U || !F || !H || Parts[*U].Parent == INDEX_NONE) { return; }
	const float A = Data->UpperLength, B = Data->ForeLength;
	const FVector S = Parts[Parts[*U].Parent].World.TransformPositionNoScale(Parts[*U].Pivot);
	FVector W = bLeft ? Pose.HandL : Pose.HandR;
	FVector D = W - S;
	const float Len = FMath::Clamp(D.Size(), FMath::Abs(A - B) + 80.f, (A + B) * 0.997f);
	D = D.GetSafeNormal(UE_SMALL_NUMBER, FVector(0.f, 0.f, -1.f));
	W = S + D * Len;
	FVector Pole = Data->ElbowPole;
	if (bLeft) { Pole.Y = -Pole.Y; }
	Pole = Parts[Parts[*U].Parent].World.GetRotation().RotateVector(Pole);
	const FVector Out = (Pole - D * FVector::DotProduct(Pole, D)).GetSafeNormal(UE_SMALL_NUMBER, FVector(0.f, bLeft ? -1.f : 1.f, 0.f));
	const float X = (A * A - B * B + Len * Len) / (2.f * Len);
	const FVector E = S + D * X + Out * FMath::Sqrt(FMath::Max(0.f, A * A - X * X));
	auto Bone = [&Out](const FVector& From, const FVector& To)
	{
		// The bone runs along local -z, the elbow bends towards local +x.
		return FRotationMatrix::MakeFromZX((From - To).GetSafeNormal(), -Out).ToQuat();
	};
	Parts[*U].World = FTransform(Bone(S, E), S);
	Parts[*F].World = FTransform(Bone(E, W), E);
	const FVector Fingers = (bLeft ? Pose.FingersL : Pose.FingersR), Back = (bLeft ? Pose.BackL : Pose.BackR);
	// Fingers along local -z, the back of the hand along +y (right) or -y (mirrored).
	Parts[*H].World = FTransform(FRotationMatrix::MakeFromZY(-Fingers.GetSafeNormal(UE_SMALL_NUMBER, D), bLeft ? -Back : Back).ToQuat(), W);
}

void AAegisKolos::ApplyLook(float Dt)
{
	HitFlash = FMath::Max(0.f, HitFlash - Dt * 6.f);
	EyeFlare = FMath::Max(0.f, EyeFlare - Dt * 0.9f);
	SceneShake = FMath::Max(0.f, SceneShake - Dt * 1.3f);
	const float Charge = Data && Data->AttacksPerHeat.Num() ? FMath::Clamp(static_cast<float>(SinceHeat) / FMath::Max(1, UAegisKolosData::At(Data->AttacksPerHeat, Phase(), 3)), 0.f, 1.f) : 0.f;
	const float WantHeat = FMath::Max(Pose.Heat, Charge * 0.42f) + 0.12f * Phase() * FMath::Min(1.f, Pose.Power);
	HeatNow = FMath::FInterpTo(HeatNow, WantHeat, Dt, 1.6f);
	SandNow = FMath::FInterpTo(SandNow, Pose.Sand, Dt, 1.2f);
	const float Flick = 0.9f + 0.1f * FMath::PerlinNoise1D(Clock * 8.f);
	const float Eyes = FMath::Max(0.f, Pose.Eyes) * Flick + EyeFlare * 1.6f;
	const UAegisBossComponent* B = GetBoss();
	Soot = B && bAwake ? FMath::Clamp(1.f - B->GetHealthFraction(), 0.f, 1.f) * 0.85f : 0.f;
	// The furnace is in the chest: the further a piece hangs from it, the colder it stays.
	auto PartHeat = [](EKind K)
	{
		if (K == EKind::Chest || K == EKind::Turbine || (K >= EKind::Spike1 && K <= EKind::Claw)) { return 1.f; }
		if (K >= EKind::Fore) { return 0.25f; }
		return K == EKind::Belly || K == EKind::Bellows ? 0.85f : 0.55f;
	};
	for (const FPart& P : Parts)
	{
		if (!P.Comp) { continue; }
		const bool bCore = P.Kind == EKind::Core;
		P.Comp->SetCustomPrimitiveDataFloat(0, P.Kind == EKind::Eyes ? Eyes : bCore ? 1.25f + HitFlash * 2.f : HeatNow * PartHeat(P.Kind) + (P.Kind >= EKind::Spike1 && P.Kind <= EKind::Claw ? 0.55f + HitFlash * 0.5f : 0.f)
			+ (P.Kind == EKind::Turbine || P.Kind == EKind::Chest ? 0.25f * FMath::Min(1.f, Pose.Power) : 0.f));
		P.Comp->SetCustomPrimitiveDataFloat(1, SandNow);
		P.Comp->SetCustomPrimitiveDataFloat(2, Soot);
		if (P.Kind >= EKind::Spike1 && P.Kind <= EKind::Core)
		{
			const bool bShow = Pose.Spike > 0.03f;
			if (P.Comp->IsVisible() != bShow) { P.Comp->SetVisibility(bShow); P.Comp->SetCollisionEnabled(bShow ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision); }
		}
	}
	if (Data)
	{
		EyeLight->SetWorldLocation(PartWorld(TEXT("Head"), FVector(620.f, 0.f, 520.f)));
		EyeLight->SetIntensity(Data->EyeLight * Eyes);
		FurnaceLight->SetWorldLocation(PartWorld(TEXT("Turbine"), FVector(420.f, 0.f, 0.f)));
		FurnaceLight->SetIntensity(Data->FurnaceLight * FMath::Min(1.f, Pose.Power) * (0.35f + HeatNow) * Flick);
		CoreLight->SetWorldLocation(GetCore());
		CoreLight->SetIntensity(Data->CoreLight * FMath::Clamp(Pose.Spike * 2.f - 1.f, 0.f, 1.f) * (Flick + HitFlash * 1.5f));
	}
	auto Loop = [](UAudioComponent* A, float Volume, float Pitch)
	{
		if (!A) { return; }
		if (Volume > 0.01f) { if (!A->IsPlaying()) { A->Play(FMath::FRandRange(0.f, 2.f)); } A->SetVolumeMultiplier(Volume); A->SetPitchMultiplier(Pitch); }
		else if (A->IsPlaying()) { A->Stop(); }
	};
	Loop(EngineAudio, FMath::Min(1.f, Pose.Power) * 0.8f, 0.55f + 0.45f * FMath::Clamp(Pose.Power, 0.f, 1.6f));
	Loop(CoreAudio, FMath::Clamp(Pose.Spike * 1.6f - 0.6f, 0.f, 1.f), 1.f);
	Loop(BeamAudio, bBeam ? 1.f : 0.f, 1.f);
}

// ---------------------------------------------------------------- moves

bool AAegisKolos::StartMove(FName Name, bool bMirror, float FromTime)
{
	const FAegisKolosMove* M = Data ? Data->FindMove(Name) : nullptr;
	if (!M) { UE_LOG(LogAegisGameplay, Warning, TEXT("%s: no move %s"), *GetName(), *Name.ToString()); return false; }
	if (bSweeping) { bSweeping = false; }
	if (bBeam) { SetBeam(false); }
	for (int32 i = Rocks.Num() - 1; i >= 0; --i) { if (Rocks[i].bHeld) { if (UStaticMeshComponent* C = Rocks[i].Comp.Get()) { C->DestroyComponent(); } Rocks.RemoveAt(i); } }
	Move = M;
	MoveTime = FromTime;
	BlendAge = 0.f;
	bMirrored = bMirror;
	bLocked = false;
	bSweepAim = false;
	From = Pose;
	NextCue = 0;
	while (M->Cues.IsValidIndex(NextCue) && M->Cues[NextCue].Time < FromTime - 0.001f) { ++NextCue; }
	return true;
}

bool AAegisKolos::ForceMove(FName Name, bool bMirror, float FromTime)
{
	bForced = true;
	if (!bAwake && Name != TEXT("Dormant") && Name != TEXT("Awaken")) { bAwake = true; }
	return StartMove(Name, bMirror, FromTime);
}

void AAegisKolos::AdvanceMove(float Dt)
{
	if (!Move) { return; }
	const bool bScene = bAwakening || bFalling;
	const float Rate = bScene ? 1.f : UAegisKolosData::At(Data->Rate, Phase(), 1.f);
	if (HoldLeft > 0.f) { HoldLeft -= Dt; }
	else { MoveTime += Dt * Rate; }
	const FAegisKolosMove* Now = Move;
	while (Move == Now && Move->Cues.IsValidIndex(NextCue) && Move->Cues[NextCue].Time <= MoveTime) { const FAegisKolosCue C = Move->Cues[NextCue++]; FireCue(C); }
	if (Move != Now) { return; }
	const float End = Move->Keys.Num() ? Move->Keys.Last().Time : 0.f;
	if (MoveTime < End) { return; }
	if (Move->bLoop) { MoveTime = End > 0.01f ? FMath::Fmod(MoveTime, End) : 0.f; NextCue = 0; }
	else { MoveEnded(Move->Name); }
}

void AAegisKolos::MoveEnded(FName Name)
{
	if (Name == TEXT("Fall"))
	{
		bFalling = false;
		Die(FallKiller.Get(), EAegisKillType::Normal);
		return;
	}
	if (Name == TEXT("Awaken")) { EndAwakening(); return; }
	if (Name == TEXT("CoreOut")) { CoreLeft = Data->CoreUntouched; bCoreTouched = false; StartMove(TEXT("CoreHold")); return; }
	if (Name == TEXT("CoreIn")) { SinceHeat = 0; }
	StartMove(TEXT("Idle"));
	PauseLeft = UAegisKolosData::At(Data->Pause, Phase(), 1.2f) * FMath::FRandRange(0.85f, 1.2f);
}

void AAegisKolos::BeginAwakening(float FromTime)
{
	bAwake = true;
	bAwakening = true;
	StartMove(TEXT("Awaken"), false, FromTime);
	if (FromTime > 0.5f && Move)
	{
		// The short version starts in the middle: no slow blend out of the sleep.
		Pose = Evaluate(*Move, FromTime, false);
		From = Pose;
		SWaist.X = Pose.Waist; SHip.X = AsVector(Pose.Hip); SChest.X = AsVector(Pose.Chest); SHead.X = AsVector(Pose.Head); SHand[0].X = Pose.HandR; SHand[1].X = Pose.HandL;
		SWaist.V = SHip.V = SChest.V = SHead.V = SHand[0].V = SHand[1].V = FVector::ZeroVector;
		SandNow = Pose.Sand;
	}
	if (UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this)) { M->Play(Data->Horn, Data->HornVolume, FromTime > 0.5f ? 0.15f : 0.f, FromTime); }
}

void AAegisKolos::EndAwakening()
{
	if (!bAwakening) { return; }
	bAwakening = false;
	BeginFight();
}

void AAegisKolos::BeginFight()
{
	bAwake = true;
	if (UAegisDetectionComponent* D = GetDetection()) { D->ForceAlarmState(EAegisAlarmState::Combat); }
	StartMove(TEXT("Idle"));
	PauseLeft = 0.7f;
	UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this);
	if (M && Data->Song && M->GetSound() != Data->Song) { M->Play(Data->Song, Data->SongVolume); }
}

void AAegisKolos::HandlePhase(int32 NewPhase)
{
	if (NewPhase <= 0 || bFalling || !bAwake || bAwakening) { return; }
	bRage = true;
}

void AAegisKolos::Think(float Dt)
{
	UAegisBossComponent* B = GetBoss();
	if (!B || IsDead() || bFalling || bAwakening) { return; }
	if (!bAwake)
	{
		if (B->IsEngaged() && !B->IsInIntro()) { BeginFight(); }   // no scene (tests, a second scene in one session)
		return;
	}
	if (bForced || B->IsInIntro()) { return; }
	const FName Now = GetMove();
	if (bRage && Now != TEXT("Rage"))
	{
		bRage = false;
		ClearAttacks();
		SinceHeat = 0;
		StartMove(TEXT("Rage"));
		return;
	}
	if (Now == TEXT("CoreHold"))
	{
		CoreLeft -= Dt;
		if (CoreLeft <= 0.f) { StartMove(TEXT("CoreIn")); }
		return;
	}
	if (Now != TEXT("Idle")) { return; }
	const AAegisPlayerCharacter* P = Player();
	if (!P || P->IsDead()) { return; }
	PauseLeft -= Dt;
	if (PauseLeft > 0.f) { return; }
	if (SinceHeat >= UAegisKolosData::At(Data->AttacksPerHeat, Phase(), 3)) { StartMove(TEXT("CoreOut")); return; }
	ChooseAttack();
}

void AAegisKolos::ChooseAttack()
{
	const AAegisPlayerCharacter* P = Player();
	const FVector At = ToRig(P->GetActorLocation());
	float Sum = 0.f;
	TArray<TPair<const FAegisKolosAttack*, float>, TInlineAllocator<12>> Pool;
	for (const FAegisKolosAttack& A : Data->Attacks)
	{
		if (A.MinPhase > Phase() || At.X < A.MinX || At.X > A.MaxX || A.Move == LastAttack || !Data->FindMove(A.Move)) { continue; }
		const float W = A.Weight * (A.Move == BeforeLast ? 0.45f : 1.f);
		Pool.Emplace(&A, W);
		Sum += W;
	}
	if (Pool.IsEmpty()) { LastAttack = NAME_None; PauseLeft = 0.3f; return; }
	float R = FMath::FRand() * Sum;
	const FAegisKolosAttack* Pick = Pool.Last().Key;
	for (const TPair<const FAegisKolosAttack*, float>& X : Pool) { R -= X.Value; if (R <= 0.f) { Pick = X.Key; break; } }
	BeforeLast = LastAttack;
	LastAttack = Pick->Move;
	++SinceHeat;
	++AttacksDone;
	StartMove(Pick->Move, Pick->bMirror && At.Y < 0.f);
}

// ---------------------------------------------------------------- damage

float AAegisKolos::ProcessPelletHit(const FHitResult& Hit, const FVector& ShotDirection, float Damage)
{
	const bool bCore = IsCoreOpen() && Hit.GetComponent() && Hit.GetComponent()->ComponentHasTag(TEXT("KolosCore"));
	const FVector Off = (Hit.ImpactNormal - ShotDirection * 0.35f).GetSafeNormal();
	if (AAegisPuffFX* FX = Puffs())
	{
		// Iron: sparks and a breath of dust, never blood.
		FX->Sparks(Hit.ImpactPoint, Off, bCore ? 9 : 4, bCore ? 1500.f : 900.f, 42.f, bCore ? FLinearColor(1.f, 0.36f, 0.06f) * 6.f : FLinearColor(1.f, 0.62f, 0.28f) * 4.f, bCore ? 85.f : 45.f, bCore ? 0.8f : 0.45f);
		if (bCore) { FX->Jet(Hit.ImpactPoint, Off, 1, 420.f, 60.f, 260.f, 0.9f, FLinearColor(1.f, 0.55f, 0.3f), 0.4f); }
	}
	if (!bCore)
	{
		if (CreakClock <= 0.f) { CreakClock = 0.07f; PlayAt(Data ? Data->ClangSound.Get() : nullptr, Hit.ImpactPoint, 0.55f, FMath::FRandRange(0.85f, 1.2f)); }
		SetPendingHitKind(EAegisHitKind::Normal);
		return Damage;
	}
	HitFlash = 1.f;
	++CoreHits;
	if (!bCoreTouched) { bCoreTouched = true; CoreLeft = FMath::Min(CoreLeft, Data->CoreAfterHit); }
	PlayAt(Data->CoreHitSound, Hit.ImpactPoint, 0.8f);
	SetPendingHitKind(EAegisHitKind::WeakPoint);
	return Damage * Data->CoreMultiplier;
}

void AAegisKolos::HandleDamageResult(const FAegisDamageResult& Result)
{
	const bool bWasDead = IsDead();
	Super::HandleDamageResult(Result);
	if (!bWasDead && !bFalling && Data && GetMaxHealth() > 0.f && Cast<AAegisPlayerCharacter>(Result.Instigator)) { DropBank += Result.HealthDamage / GetMaxHealth(); }
}

bool AAegisKolos::TryPreventDeath(const FAegisDamageResult& Result)
{
	if (IsDead()) { return false; }
	if (bFalling) { return true; }
	static const IConsoleVariable* Scene = IConsoleManager::Get().FindConsoleVariable(TEXT("aegis.Boss.DeathScene"));
	if (!Data || !Data->FindMove(TEXT("Fall")) || (Scene && Scene->GetInt() == 0)) { return false; }
	bFalling = true;
	bForced = false;
	FallKiller = Result.Instigator;
	ClearAttacks();
	SetExternalDamageMultiplier(this, 0.f);
	StartMove(TEXT("Fall"));
	if (UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this)) { M->Stop(1.2f); M->HoldSilence(true); }
	AAegisKolosIntro::BeginFall(this);
	return true;
}

void AAegisKolos::HandleGone(AAegisEnemyBase*, AActor*, EAegisKillType)
{
	ClearAttacks();
	if (UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this)) { M->Stop(2.5f); }
	for (UAudioComponent* A : { EngineAudio.Get(), CoreAudio.Get(), BeamAudio.Get() }) { if (A) { A->FadeOut(0.6f, 0.f); } }
	for (const FPart& P : Parts) { if (P.Comp) { P.Comp->SetVisibility(false); P.Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision); } }
	EyeLight->SetIntensity(0.f); FurnaceLight->SetIntensity(0.f); CoreLight->SetIntensity(0.f);
}

// ---------------------------------------------------------------- tick

void AAegisKolos::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Data || Parts.IsEmpty() || IsDead()) { return; }
	const float Dt = FMath::Min(DeltaSeconds, 0.1f);
	CreakClock -= Dt;

	// Where he looks and strikes: the player, a little ahead of the feet; it stays from the Lock cue on.
	const AAegisPlayerCharacter* P = Player();
	if (P && !bLocked)
	{
		FVector To = ToRig(P->GetActorLocation() + P->GetVelocity() * FVector(0.28f, 0.28f, 0.f));
		To.X = FMath::Clamp(To.X, Data->AimMin.X, Data->AimMax.X);
		To.Y = bSweepAim ? 0.f : FMath::Clamp(To.Y, Data->AimMin.Y, Data->AimMax.Y);
		To.Z = 0.f;
		AimRig = FMath::VInterpTo(AimRig, To, Dt, 7.f);
	}
	if (P)
	{
		const FVector To = bLocked ? AimRig : ToRig(P->GetActorLocation());
		const float Want = FMath::Clamp(FMath::RadiansToDegrees(FMath::Atan2(To.Y, FMath::Max(600.f, To.X))), -Data->MaxTurn, Data->MaxTurn) * Pose.Track;
		Turn = FMath::FInterpConstantTo(Turn, Want, Dt, Data->TurnSpeed * FMath::Clamp(FMath::Abs(Want - Turn) / 9.f, 0.1f, 1.f));
	}

	Think(Dt);
	AdvanceMove(Dt);
	if (IsDead()) { return; }
	if (Move)
	{
		FAegisKolosPose Want = Evaluate(*Move, MoveTime, bMirrored);
		BlendAge += Dt;
		if (BlendAge < Move->BlendIn) { Want = Blend(From, Want, Ease(EAegisKolosEase::Smooth, FMath::Clamp(BlendAge / FMath::Max(0.01f, Move->BlendIn), 0.f, 1.f))); }
		if (HoldLeft <= 0.f) { UpdateSprings(Want, Dt); }
	}
	SolveRig(Dt);
	UpdateSweep(Dt);
	UpdateBeam(Dt);
	UpdateRocks(Dt);
	UpdateRings(Dt);
	UpdateMarks(Dt);
	UpdateDrops(Dt);
	ApplyLook(Dt);

	// Steam out of the stacks while he runs, sand that still runs off him, embers from the core.
	if (AAegisPuffFX* FX = Puffs())
	{
		SteamClock -= Dt * (0.25f + Pose.Power * 0.8f + HeatNow * 2.2f);
		if (Pose.Power > 0.25f && SteamClock <= 0.f)
		{
			SteamClock = 0.34f;
			const int32 S = FMath::RandRange(0, 3);
			const FVector At = PartWorld(TEXT("Chest"), FVector(-560.f, (S - 1.5f) * 330.f, 2150.f));
			FX->Jet(At, FVector(0.f, 0.f, 1.f), 2, 760.f, 210.f, 820.f, 3.0f, FMath::Lerp(Data->SteamColor, FLinearColor(0.12f, 0.10f, 0.09f), FMath::Clamp(HeatNow * 0.9f, 0.f, 0.8f)), 0.34f, 150.f);
		}
		SandClock -= Dt * SandNow * FMath::Clamp(SWaist.V.Size() / 160.f + SChest.V.Size() / 8.f, 0.f, 3.f);
		if (SandNow > 0.06f && SandClock <= 0.f)
		{
			SandClock = 0.05f;
			const FVector At = PartWorld(TEXT("Chest"), FVector(FMath::FRandRange(100.f, 800.f), FMath::FRandRange(-1700.f, 1700.f), FMath::FRandRange(1300.f, 2100.f)));
			FAegisPuff Q; Q.P = At; Q.V = FVector(0.f, 0.f, -260.f); Q.Size0 = 190.f; Q.Size1 = 520.f; Q.Life = 2.4f; Q.Drag = 0.3f; Q.Lift = -420.f; Q.Opacity = 0.42f; Q.Color = Data->DustColor;
			FX->Puff(Q);
		}
		if (IsCoreOpen())
		{
			SandClock -= Dt;
			if (SandClock <= 0.f)
			{
				SandClock = 0.07f;
				FX->Jet(GetCore(), FVector(FMath::FRandRange(-0.5f, 0.5f), FMath::FRandRange(-0.5f, 0.5f), 1.f), 1, 520.f, 90.f, 520.f, 1.5f, FLinearColor(1.f, 0.72f, 0.55f), 0.4f, 260.f);
				FX->Sparks(PartWorld(TEXT("Claw")), FVector(0.f, 0.f, 1.f), 2, 620.f, 60.f, FLinearColor(1.f, 0.30f, 0.05f) * 7.f, 55.f, 1.5f);   // dripping, glowing metal
			}
		}
	}
}
