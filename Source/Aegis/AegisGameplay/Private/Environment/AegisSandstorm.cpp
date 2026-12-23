// GDD §7.3 dış kazı · AAegisSandstorm

#include "Environment/AegisSandstorm.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisScriptedMusicSubsystem.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Data/AegisTempleData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Environment/AegisAirComponent.h"
#include "Interaction/AegisObjectiveSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "NavigationSystem.h"

#define LOCTEXT_NAMESPACE "AegisTemple"

static TArray<TWeakObjectPtr<AAegisSandstorm>> GStorms;

AAegisSandstorm::AAegisSandstorm()
{
	PrimaryActorTick.bCanEverTick = true;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	RootComponent = Area;
	Area->SetBoxExtent(FVector(7000.f, 6500.f, 2500.f));
	Area->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Wind = CreateDefaultSubobject<UAudioComponent>(TEXT("Wind"));
	Wind->SetupAttachment(Area);
	Wind->bAutoActivate = false;
	Wind->bAllowSpatialization = false;
}

void AAegisSandstorm::BeginPlay()
{
	Super::BeginPlay();
	GStorms.AddUnique(this);
	if (Fog)
	{
		const UExponentialHeightFogComponent* F = Fog->GetComponent();
		BaseDensity = F->FogDensity; BaseColor = F->FogInscatteringLuminance; BaseStart = F->StartDistance;
	}
	if (Sun) { BaseSun = Sun->GetLightComponent()->Intensity; }
	if (Data) { Left = Data->FirstStormAfter; Wind->SetSound(Data->StormSound); }
}

void AAegisSandstorm::EndPlay(const EEndPlayReason::Type Reason)
{
	GStorms.Remove(this);
	Super::EndPlay(Reason);
}

float AAegisSandstorm::GetSightLimit(const UWorld* World, const FVector& At)
{
	for (const TWeakObjectPtr<AAegisSandstorm>& S : GStorms)
	{
		if (S.IsValid() && S->GetWorld() == World && S->Data && S->Strength > 0.35f && S->Area->Bounds.GetBox().IsInsideOrOn(At)) { return S->Data->StormSight; }
	}
	return UE_BIG_NUMBER;
}

void AAegisSandstorm::Enter(EAegisStormState NewState)
{
	State = NewState;
	UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this);
	UAegisAirComponent* Air = UAegisAirComponent::Get(this);
	if (State == EAegisStormState::Warning)
	{
		Left = Data->StormWarning;
		if (Data->StormWarningSound) { UGameplayStatics::PlaySound2D(this, Data->StormWarningSound); }
		if (Subs) { Subs->SayOnce(TEXT("Valkyrie"), TEXT("Ch3.StormWarning"), LOCTEXT("StormWarning", "Kum f\u0131rt\u0131nas\u0131 yakla\u015F\u0131yor. G\u00F6r\u00FC\u015F on metreye d\u00FC\u015Fecek."), 3.5f, 60.f); }
		if (Air) { Air->SetAmount(FMath::Lerp(1.f, Data->StormAir, 0.4f), Data->StormWarning); }
		if (Wind->Sound) { Wind->FadeIn(Data->StormWarning, 1.f); }
		if (UAegisScriptedMusicSubsystem* M = Data->StormMusic ? UAegisScriptedMusicSubsystem::Get(this) : nullptr)
		{
			if (M->GetSound() == Data->StormMusic) { M->SetVolume(Data->StormMusicVolume, Data->StormWarning * 0.5f); }
			else if (!M->IsHolding()) { M->Play(Data->StormMusic, Data->StormMusicVolume, 1.5f); }
		}
	}
	else if (State == EAegisStormState::Storm)
	{
		Left = Data->StormLength;
		++Storms;
		HuntersLeft = Data->HuntersPerStorm;
		NextHunter = 2.5f;
		if (Air) { Air->SetAmount(Data->StormAir, 1.5f); }
		if (Subs && Storms == 1) { Subs->Push(TEXT("Emre"), LOCTEXT("StormSand", "Abi, kumun alt\u0131nda bir \u015Fey k\u0131p\u0131rdad\u0131! Top\u00E7ular k\u00F6r, ama yaln\u0131z de\u011Filiz!"), 3.8f); }
	}
	else
	{
		Left = Data->StormInterval;
		if (Air) { Air->SetAmount(1.f, 5.f); }
		if (Wind->IsPlaying()) { Wind->FadeOut(5.f, 0.f); }
		UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this);
		if (M && Data->StormMusic && M->GetSound() == Data->StormMusic) { M->SetVolume(Data->StormMusicCalmVolume, 6.f); }
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Sandstorm: %s"), *UEnum::GetValueAsString(State));
}

void AAegisSandstorm::SendHunter(const FVector& PlayerAt)
{
	Hunters.RemoveAll([](const TWeakObjectPtr<AAegisEnemyBase>& H) { return !H.IsValid() || H->IsDead(); });
	UNavigationSystemV1* Nav = FNavigationSystem::GetCurrent<UNavigationSystemV1>(GetWorld());
	if (!Data->HunterClass || !Nav || Hunters.Num() >= Data->MaxHuntersAlive) { return; }
	for (int32 i = 0; i < 10; ++i)
	{
		const FVector At = PlayerAt + FVector(FMath::FRandRange(Data->HunterMinDistance, Data->HunterMaxDistance), 0.f, 0.f).RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
		FNavLocation L;
		if (!Nav->ProjectPointToNavigation(At, L, FVector(150.f, 150.f, 300.f)) || !Area->Bounds.GetBox().IsInsideOrOn(L.Location)) { continue; }
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		if (AAegisEnemyBase* E = GetWorld()->SpawnActor<AAegisEnemyBase>(Data->HunterClass, L.Location + FVector(0.f, 0.f, 100.f), (PlayerAt - L.Location).GetSafeNormal2D().Rotation(), Params))
		{
			Hunters.Add(E);
			--HuntersLeft;
			++HuntersSent;
			if (AActor* P = UGameplayStatics::GetPlayerPawn(this, 0)) { E->Alert(P); }   // buried at first: its ambush brings it up
		}
		return;
	}
}

void AAegisSandstorm::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0));
	if (!P || !Data) { return; }
	const bool bInside = Area->Bounds.GetBox().IsInsideOrOn(P->GetActorLocation());
	if (bInside || bForced)
	{
		Left -= DeltaSeconds;
		if (Left <= 0.f)
		{
			Enter(State == EAegisStormState::Calm ? EAegisStormState::Warning : State == EAegisStormState::Warning ? EAegisStormState::Storm : EAegisStormState::Calm);
			bForced = false;
		}
	}
	else if (State != EAegisStormState::Calm)
	{
		Enter(EAegisStormState::Calm);                     // the temple door closes behind the player
	}

	// The song belongs to the dig: it goes with the player's last step out of it.
	Outside = bInside ? 0.f : Outside + DeltaSeconds;
	if (Outside > 1.5f && Data->StormMusic)
	{
		UAegisScriptedMusicSubsystem* M = UAegisScriptedMusicSubsystem::Get(this);
		if (M && M->GetSound() == Data->StormMusic) { M->Stop(5.f); }
	}

	if (State == EAegisStormState::Storm && HuntersLeft > 0)
	{
		NextHunter -= DeltaSeconds;
		if (NextHunter <= 0.f) { NextHunter = 3.6f; SendHunter(P->GetActorLocation()); }
	}

	const float Goal = State == EAegisStormState::Storm ? 1.f : (State == EAegisStormState::Warning ? 0.18f : 0.f);
	Strength = FMath::FInterpConstantTo(Strength, Goal, DeltaSeconds, Goal > Strength ? 0.55f : 0.28f);
	const float K = Strength * Strength * (3.f - 2.f * Strength);
	if (Fog)
	{
		UExponentialHeightFogComponent* F = Fog->GetComponent();
		F->SetFogDensity(FMath::Lerp(BaseDensity, Data->StormFogDensity, K * K));
		F->SetFogInscatteringColor(FMath::Lerp(BaseColor, Data->StormFogColor, K));
		F->SetStartDistance(FMath::Lerp(BaseStart, 0.f, FMath::Min(1.f, K * 3.f)));
	}
	if (Sun) { Sun->GetLightComponent()->SetIntensity(BaseSun * FMath::Lerp(1.f, Data->StormSun, K)); }

	if (State != EAegisStormState::Calm)
	{
		FAegisObjective O;
		O.Line = State == EAegisStormState::Warning ? LOCTEXT("StormComing", "KUM FIRTINASI YAKLA\u015EIYOR") : LOCTEXT("StormOn", "KUM FIRTINASI");
		O.State = State == EAegisStormState::Warning ? FText::GetEmpty() : LOCTEXT("StormState", "TOP\u00C7ULAR K\u00D6R  //  KUMUN ALTINA D\u0130KKAT");
		O.Progress = State == EAegisStormState::Warning ? 1.f - Left / Data->StormWarning : Left / Data->StormLength;
		O.Color = FLinearColor(1.f, 0.58f, 0.18f, 1.f);
		UAegisObjectiveSubsystem::Show(this, TEXT("Storm"), O);
	}
}

#undef LOCTEXT_NAMESPACE
