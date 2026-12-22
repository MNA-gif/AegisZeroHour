// GDD §7.3 Boss: Rourke Haddad · AAegisPitScaffold, AAegisPitCooler, AAegisDrillPit

#include "Arena/AegisDrillPit.h"
#include "AegisGameplay.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Arena/AegisArenaDoor.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisTempleData.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisMortarShell.h"
#include "Environment/AegisFireFX.h"
#include "Environment/AegisFireballFX.h"
#include "Environment/AegisQuicksand.h"
#include "Environment/AegisShockwaveFX.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GAS/AegisDamageLibrary.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"

#define LOCTEXT_NAMESPACE "AegisTemple"

// ---------------------------------------------------------------- scaffold

AAegisPitScaffold::AAegisPitScaffold()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	for (int32 i = 0; i < 3; ++i)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Storey%d"), i + 1));
		C->SetupAttachment(RootComponent);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionProfileName(TEXT("BlockAll"));
		Storeys.Add(C);
	}
	Wreck = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wreck"));
	Wreck->SetupAttachment(RootComponent);
	Wreck->SetMobility(EComponentMobility::Movable);
	Wreck->SetVisibility(false);
	Wreck->SetCollisionProfileName(TEXT("NoCollision"));
	Wreck->SetCanEverAffectNavigation(false);
}

void AAegisPitScaffold::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	for (int32 i = 0; i < Storeys.Num(); ++i) { Storeys[i]->SetRelativeLocation(FVector(0.f, 0.f, StoreyHeight * i)); }
}

void AAegisPitScaffold::BeginPlay()
{
	Super::BeginPlay();
	Rng.Initialize(GetFName());
}

void AAegisPitScaffold::Collapse()
{
	if (bDown) { return; }
	bDown = true;
	Age = 0.f;
	for (UStaticMeshComponent* C : Storeys)
	{
		Tilt.Add(FRotator(Rng.FRandRange(-34.f, 34.f), Rng.FRandRange(-14.f, 14.f), Rng.FRandRange(-34.f, 34.f)));
		C->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		C->SetCanEverAffectNavigation(false);
	}
	SetActorTickEnabled(true);
}

void AAegisPitScaffold::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bDown) { return; }
	Age += DeltaSeconds;
	bool bMoving = false;
	for (int32 i = 0; i < Storeys.Num(); ++i)
	{
		const float T = FMath::Max(0.f, Age - 0.10f * i), Fall = 490.f * T * T, Room = StoreyHeight * (i + 1);
		const float K = FMath::Min(1.f, Fall / Room);
		bMoving |= K < 1.f;
		Storeys[i]->SetRelativeLocationAndRotation(FVector(0.f, 0.f, StoreyHeight * i - Room * K), Tilt[i] * K);
		if (K >= 1.f) { Storeys[i]->SetVisibility(false); Storeys[i]->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
		if (i == 0 && K > 0.55f) { Wreck->SetVisibility(true); }
	}
	if (!bMoving) { SetActorTickEnabled(false); }
}

// ---------------------------------------------------------------- cooler

AAegisPitCooler::AAegisPitCooler()
{
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(RootComponent);
	Glow->SetIntensityUnits(ELightUnits::Candelas);
	Glow->SetIntensity(0.f);
	Glow->SetLightColor(FLinearColor(1.f, 0.32f, 0.06f));
	Glow->SetAttenuationRadius(500.f);
	Glow->SetCastShadows(false);
}

void AAegisPitCooler::SetOpen(bool bOn, float NewHealth)
{
	bOpen = bOn && !bBurst;
	Left = NewHealth;
	Mesh->SetVisibility(bOpen);
	Mesh->SetCollisionEnabled(bOpen ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
	Glow->SetIntensity(bOpen ? 30.f : 0.f);
}

bool AAegisPitCooler::ApplyBreakDamage(float Damage, FVector, float)
{
	if (!bOpen || Damage <= 0.f) { return false; }
	Left -= Damage;
	Glow->SetIntensity(30.f + 70.f * FMath::FRand());
	if (Left > 0.f) { return false; }
	bBurst = true;
	SetOpen(false, 0.f);
	if (AAegisDrillPit* P = Pit.Get()) { P->HandleCoolerBurst(GetActorLocation()); }
	return true;
}

// ---------------------------------------------------------------- pit

AAegisDrillPit::AAegisDrillPit()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Wave = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Wave"));
	Wave->SetupAttachment(RootComponent);
	Wave->SetMobility(EComponentMobility::Movable);
	Wave->SetCollisionProfileName(TEXT("NoCollision"));
	Wave->SetCanEverAffectNavigation(false);
	Wave->SetVisibility(false);
	Rumble = CreateDefaultSubobject<UAudioComponent>(TEXT("Rumble"));
	Rumble->SetupAttachment(Wave);
	Rumble->bAutoActivate = false;
	FireClass = AAegisFireFX::StaticClass();
}

void AAegisDrillPit::BeginPlay()
{
	Super::BeginPlay();
	SetBig(false);
	if (Data) { Rumble->SetSound(Data->WaveSound); }
	if (!Boss || !Data) { return; }
	const FVector Size = Boss->GetCapsuleComponent()->GetScaledCapsuleRadius() * FVector::OneVector;
	for (int32 i = 0; i < 2; ++i)
	{
		AAegisPitCooler* C = GetWorld()->SpawnActor<AAegisPitCooler>(AAegisPitCooler::StaticClass(), Boss->GetActorTransform());
		if (!C) { continue; }
		C->Pit = this;
		C->GetMesh()->SetMobility(EComponentMobility::Movable);
		C->GetMesh()->SetStaticMesh(Data->CoolerMesh);
		C->GetMesh()->SetCollisionResponseToAllChannels(ECR_Ignore);
		C->GetMesh()->SetCollisionResponseToChannel(ECC_Visibility, ECR_Block);
		C->AttachToComponent(Boss->GetCapsuleComponent(), FAttachmentTransformRules::KeepRelativeTransform);
		C->SetActorRelativeLocation(FVector(-Size.X * 1.05f, (i ? 1.f : -1.f) * Size.X * 0.55f, Boss->GetSimpleCollisionHalfHeight() * 0.35f));
		C->SetActorRelativeRotation(FRotator(0.f, 180.f, 0.f));
		C->SetOpen(false, 0.f);
		Coolers.Add(C);
	}
}

TArray<AAegisPitCooler*> AAegisDrillPit::GetCoolers() const { TArray<AAegisPitCooler*> Out; for (AAegisPitCooler* C : Coolers) { Out.Add(C); } return Out; }

FVector AAegisDrillPit::GetCockpit() const
{
	if (!Boss) { return GetActorLocation(); }
	const USkeletalMeshComponent* M = Boss->GetMesh();
	for (const TCHAR* N : { TEXT("Head"), TEXT("head") })
	{
		if (M && M->GetBoneIndex(N) != INDEX_NONE) { return M->GetBoneLocation(N); }
	}
	return Boss->GetActorLocation() + FVector(0.f, 0.f, Boss->GetSimpleCollisionHalfHeight() * 0.6f);
}

void AAegisDrillPit::SetBig(bool bOn)
{
	bBig = bOn;
	auto Show = [](AActor* A, bool bShown) { if (A) { A->SetActorHiddenInGame(!bShown); A->SetActorEnableCollision(bShown); } };
	Show(SmallSand, !bOn); Show(SmallFloor, !bOn);
	Show(BigSand, bOn); Show(BigFloor, bOn);
	if (SmallSand) { SmallSand->SetRunning(!bOn); }
	if (BigSand) { BigSand->SetRunning(bOn); }
}

AAegisPitScaffold* AAegisDrillPit::ScaffoldUnder(const FVector& At, float Extra) const
{
	for (AAegisPitScaffold* S : Scaffolds)
	{
		if (S && !S->IsDown() && FVector::Dist2D(S->GetActorLocation(), At) < 480.f + Extra) { return S; }
	}
	return nullptr;
}

void AAegisDrillPit::HandleCoolerBurst(const FVector& At)
{
	++Bursts;
	if (Data->CoolerBlast) { AAegisFireballFX::SpawnFireball(GetWorld(), Data->CoolerBlast, At, 0.7f); }
	if (Boss && !Boss->IsDead())
	{
		const float Mult = FMath::Max(0.05f, Boss->GetDamageTakenMultiplier());
		UAegisDamageLibrary::ApplyDamage(UGameplayStatics::GetPlayerPawn(this, 0), Boss, Boss->GetMaxHealth() * Data->CoolerShare / Mult, AegisTags::Damage_Type_Fire);
	}
	if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this); Subs && Bursts == 1) { Subs->Push(TEXT("Emre"), LOCTEXT("Cooler", "So\u011Futucu patlad\u0131! Biri daha var, s\u0131rt\u0131na bak!"), 3.f); }
}

void AAegisDrillPit::Emerge()
{
	Dive = EAegisDiveState::Surface;
	SurfaceLeft = Data->SurfaceSeconds;
	Wave->SetVisibility(false);
	if (Rumble->IsPlaying()) { Rumble->FadeOut(0.4f, 0.f); }
	if (AAegisPitScaffold* S = ScaffoldUnder(StrikeAt, Data->EmergeRadius * 0.4f))
	{
		S->Collapse();
		if (Data->ScaffoldSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->ScaffoldSound, S->GetActorLocation()); }
	}
	const float Half = Boss->GetSimpleCollisionHalfHeight();
	const AActor* P = UGameplayStatics::GetPlayerPawn(this, 0);
	Boss->SetActorLocationAndRotation(StrikeAt + FVector(0.f, 0.f, Half + 20.f), P ? (P->GetActorLocation() - StrikeAt).GetSafeNormal2D().Rotation() : FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
	Boss->SetBuried(false);
	Boss->LaunchCharacter(FVector(0.f, 0.f, 520.f), true, true);
	if (Data->SandBurstFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->SandBurstFX, StrikeAt, Data->EmergeRadius, 1.f, Boss); }
	CoolersLeft = Data->CoolerSeconds;
	// Overheated: the player gets the time to run round to his back.
	Boss->GetBoss()->Stall(Data->OverheatSeconds);
	for (AAegisPitCooler* C : Coolers) { C->SetOpen(true, Data->CoolerHealth); }
}

void AAegisDrillPit::TickDive(float Dt, AAegisPlayerCharacter* P)
{
	const FVector C = GetActorLocation();
	UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this);
	if (Dive == EAegisDiveState::Surface)
	{
		SurfaceLeft -= Dt;
		if (SurfaceLeft > 0.f || CoolersLeft > 0.f || Boss->GetBoss()->IsAttackAnimating() || !Boss->GetCharacterMovement()->IsMovingOnGround()) { return; }
		++Dives;
		Dive = EAegisDiveState::Wave;
		DiveAge = 0.f;
		WaveAt = FVector(Boss->GetActorLocation().X, Boss->GetActorLocation().Y, C.Z);
		if (Data->SandBurstFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->SandBurstFX, WaveAt, 420.f, 0.8f, Boss); }
		if (Data->DiveSound) { UGameplayStatics::PlaySoundAtLocation(this, Data->DiveSound, WaveAt); }
		Boss->SetBuried(true);
		Wave->SetVisibility(true);
		if (Rumble->Sound) { Rumble->FadeIn(0.5f); }
		if (Subs) { Subs->SayOnce(TEXT("Emre"), TEXT("Ch3.Dive"), LOCTEXT("Dive", "Kumun alt\u0131na dald\u0131! \u0130skeleye \u00E7\u0131k abi, \u00E7abuk!"), 3.f, 20.f); }
		return;
	}
	if (Dive == EAegisDiveState::Wave)
	{
		DiveAge += Dt;
		FVector To = P->GetActorLocation();
		const AAegisPitScaffold* On = To.Z > C.Z + 230.f ? ScaffoldUnder(To, 0.f) : nullptr;
		if (On) { To = On->GetActorLocation(); }
		To.Z = C.Z;
		To = C + (To - C).GetClampedToMaxSize2D(PitRadius);
		const FVector Dir = (To - WaveAt).GetSafeNormal2D();
		WaveAt += Dir * FMath::Min(Data->WaveSpeed * FMath::Min(1.f, 0.35f + DiveAge * 0.4f) * Dt, FVector::Dist2D(To, WaveAt));
		const float Rise = FMath::Min(1.f, DiveAge * 1.6f);
		Wave->SetWorldLocationAndRotation(WaveAt + FVector(0.f, 0.f, -90.f * (1.f - Rise) + 10.f * FMath::Sin(DiveAge * 17.f)), Dir.IsNearlyZero() ? Wave->GetComponentRotation() : Dir.Rotation());
		const float D = FVector::Dist2D(P->GetActorLocation(), WaveAt);
		P->AddCameraShake(2.2f * Dt * FMath::Clamp(1.f - D / 2200.f, 0.1f, 1.f));
		FAegisObjective O;
		O.Line = LOCTEXT("WaveGoal", "KUMUN ALTINDA // \u0130SKELEYE \u00C7IK");
		O.State = FText::Format(LOCTEXT("WaveState", "{0} m"), FText::AsNumber(FMath::RoundToInt(D / 100.f)));
		O.Color = FLinearColor(1.f, 0.55f, 0.15f, 1.f);
		O.bAlarm = D < 900.f;
		O.Priority = 6;
		UAegisObjectiveSubsystem::Show(this, TEXT("Pit"), O);
		if (FVector::Dist2D(To, WaveAt) < 140.f || DiveAge > Data->DiveMaxSeconds)
		{
			Dive = EAegisDiveState::Strike;
			StrikeAt = WaveAt;
			// Not in the drill hole: he comes up on firm sand.
			if (SmallSand && FVector::Dist2D(StrikeAt, C) < 1000.f) { StrikeAt = C + (StrikeAt - C).GetSafeNormal2D() * 1000.f; if (StrikeAt.Equals(C, 1.f)) { StrikeAt = C + FVector(1000.f, 0.f, 0.f); } }
			StrikeLeft = Data->EmergeTelegraph;
			if (AAegisMortarShell* S = GetWorld()->SpawnActor<AAegisMortarShell>(AAegisMortarShell::StaticClass(), StrikeAt, FRotator::ZeroRotator))
			{
				S->Init(Boss, StrikeAt, StrikeLeft, Data->EmergeRadius, Data->EmergeDamage, AegisTags::Damage_Type_Kinetic, FLinearColor(1.f, 0.35f, 0.05f));
			}
		}
		return;
	}
	StrikeLeft -= Dt;
	P->AddCameraShake(3.f * Dt);
	Wave->SetWorldLocation(StrikeAt + FVector(0.f, 0.f, 26.f * FMath::Sin(StrikeLeft * 40.f)));
	if (StrikeLeft <= 0.f) { Emerge(); }
}

void AAegisDrillPit::TickEnd(float Dt, AAegisPlayerCharacter* P)
{
	DeadFor += Dt;
	if (!Pilot && DeadFor > Data->PilotAfter)
	{
		if (!Data->PilotClass) { bOver = true; if (ExitDoor) { ExitDoor->SetOpen(true); } return; }
		FVector At = Boss->GetActorLocation() + (P->GetActorLocation() - Boss->GetActorLocation()).GetSafeNormal2D() * 260.f;
		FNavLocation L;
		if (UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld()); Nav && Nav->ProjectPointToNavigation(At, L, FVector(900.f, 900.f, 900.f))) { At = L.Location; }
		// Never in the drill hole.
		if (FVector::Dist2D(At, GetActorLocation()) < 2850.f && bBig) { At = GetActorLocation() + (At - GetActorLocation()).GetSafeNormal2D() * 2950.f; At.Z = GetActorLocation().Z; }
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Pilot = GetWorld()->SpawnActor<AAegisEnemyBase>(Data->PilotClass, At + FVector(0.f, 0.f, 100.f), (P->GetActorLocation() - At).GetSafeNormal2D().Rotation(), Params);
		if (!Pilot) { bOver = true; return; }
		return;
	}
	if (Pilot && !Pilot->IsDead())
	{
		Pilot->HoldForExecution(30.f);
		if (!bSaid && FVector::Dist(P->GetActorLocation(), Pilot->GetActorLocation()) < 1100.f)
		{
			bSaid = true;
			if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Haddad"), LOCTEXT("HaddadEnd", "\u00C7ok ge\u00E7 kald\u0131n Aegis k\u00F6pe\u011Fi. O zaten gitti."), 4.f); }
		}
		FAegisObjective O;
		O.Line = LOCTEXT("PilotGoal", "HADDAD'I SUSTUR");
		O.Color = FLinearColor(1.f, 0.35f, 0.15f, 1.f);
		O.Priority = 6;
		UAegisObjectiveSubsystem::Show(this, TEXT("Pit"), O);
	}
	else if (Pilot)
	{
		bOver = true;
		if (ExitDoor) { ExitDoor->SetOpen(true); }
		if (EntryDoor) { EntryDoor->SetOpen(true); }
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: Haddad is silent, the vault is open"), *GetName());
	}
}

void AAegisDrillPit::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	UAegisBossComponent* BC = Boss ? Boss->GetBoss() : nullptr;
	if (!P || !BC || !Data || bOver) { return; }

	if (Boss->IsDead() || BC->IsDefeated())
	{
		Wave->SetVisibility(false);
		if (Rumble->IsPlaying()) { Rumble->Stop(); }
		for (AAegisPitCooler* C : Coolers) { C->SetOpen(false, 0.f); }
		for (AAegisFireFX* F : Flames) { if (F) { F->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); F->BurnOut(6.f); } }
		Flames.Reset();
		TickEnd(DeltaSeconds, P);
		return;
	}
	if (!BC->IsEngaged()) { return; }
	if (!bLocked)
	{
		bLocked = true;
		if (EntryDoor) { EntryDoor->SetOpen(false); }
	}
	const int32 Phase = BC->GetPhaseIndex();
	Boss->bUseControllerRotationYaw = !BC->IsStalled();
	float Plates = Data->PlateShare.IsValidIndex(Phase) ? Data->PlateShare[Phase] : 1.f;
	if (Phase == 1)
	{
		if (!bDiving) { bDiving = true; SurfaceLeft = 0.f; }   // the phase begins with the first dive
		if (CoolersLeft > 0.f) { Plates = 1.f; }
		if (Dives < Data->MinDives && BC->GetHealthFraction() < BC->GetPhaseThreshold(2) + 0.02f) { Plates = 0.f; }
	}
	if (Phase < 2) { Boss->SetExternalDamageMultiplier(this, Plates); }

	if (CoolersLeft > 0.f)
	{
		CoolersLeft -= DeltaSeconds;
		bool bAny = false;
		for (const AAegisPitCooler* C : Coolers) { bAny |= C->bOpen; }
		if (CoolersLeft <= 0.f || !bAny || Phase >= 2) { CoolersLeft = 0.f; for (AAegisPitCooler* C : Coolers) { C->SetOpen(false, 0.f); } }
		else
		{
			FAegisObjective O;
			O.Line = LOCTEXT("CoolerGoal", "SIRTINDAK\u0130 SO\u011EUTUCULARI VUR");
			O.Progress = CoolersLeft / Data->CoolerSeconds;
			O.Color = FLinearColor(1.f, 0.42f, 0.1f, 1.f);
			O.Priority = 6;
			UAegisObjectiveSubsystem::Show(this, TEXT("Pit"), O);
		}
	}

	if (Phase == 1 && !BC->IsInTransition()) { TickDive(DeltaSeconds, P); }
	else if (Phase != 1 && Dive != EAegisDiveState::Surface) { StrikeAt = WaveAt; Emerge(); }

	if (Phase >= 2)
	{
		if (!bBig)
		{
			SetBig(true);
			P->AddCameraShake(4.f);
			if (Data->SandBurstFX) { AAegisShockwaveFX::SpawnShockwave(GetWorld(), Data->SandBurstFX, GetActorLocation(), 1400.f, 1.f, Boss); }
			if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Emre"), LOCTEXT("Cockpit", "Kokpit cam\u0131 gitti! Adam\u0131n kendisine s\u0131k abi! Ortadan uzak dur, kum yutuyor!"), 4.f); }
			for (int32 i = 0; i < 3 && Data->CockpitFire; ++i)
			{
				const FTransform Xf(FRotator::ZeroRotator, Boss->GetActorLocation());
				AAegisFireFX* F = GetWorld()->SpawnActorDeferred<AAegisFireFX>(FireClass, Xf, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
				if (!F) { continue; }
				F->Data = Data->CockpitFire; F->Scale = 0.75f; F->Seed = 31 + i;
				F->FinishSpawning(Xf);
				// On his back and shoulders, carried by the chest bone; the flames themselves stay upright.
				const float R = Boss->GetSimpleCollisionRadius();
				const FName Chest = Boss->GetMesh()->DoesSocketExist(TEXT("spine_03")) ? FName(TEXT("spine_03")) : NAME_None;
				const FVector At = Boss->GetMesh()->GetSocketLocation(Chest) + Boss->GetActorRotation().RotateVector(FVector(-R * 0.35f, (i - 1) * R * 0.45f, R * (i == 1 ? 0.35f : 0.1f)));
				F->SetActorLocation(At);
				F->GetRootComponent()->SetUsingAbsoluteRotation(true);
				F->AttachToComponent(Boss->GetMesh(), FAttachmentTransformRules::KeepWorldTransform, Chest);
				Flames.Add(F);
			}
		}
		bCockpit = true;
		// Haddad himself is the target: an aim at the open cockpit counts more (on top of the weapon's head shot factor).
		const APlayerController* PC = Cast<APlayerController>(P->GetController());
		FVector Eye; FRotator Look;
		if (PC) { PC->GetPlayerViewPoint(Eye, Look); }
		const bool bAt = PC && FMath::PointDistToLine(GetCockpit(), Look.Vector(), Eye) < Data->CockpitRadius && FVector::DotProduct(GetCockpit() - Eye, Look.Vector()) > 0.f;
		Boss->SetExternalDamageMultiplier(this, Plates * (bAt ? Data->CockpitMultiplier * 0.5f : 1.f));
		HeatClock += DeltaSeconds;
		if (HeatClock > 0.5f)
		{
			HeatClock = 0.f;
			if (!P->IsDead() && FVector::Dist(P->GetActorLocation(), Boss->GetActorLocation()) < Data->HeatRadius) { UAegisDamageLibrary::ApplyDamage(Boss, P, Data->HeatDamagePerSecond * 0.5f, AegisTags::Damage_Type_Fire); }
		}
	}
}

#undef LOCTEXT_NAMESPACE
