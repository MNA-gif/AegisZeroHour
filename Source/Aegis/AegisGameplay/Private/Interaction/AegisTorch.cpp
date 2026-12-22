// GDD §7.3 katakomplar · AAegisTorch (see header).

#include "Interaction/AegisTorch.h"

#include "AegisGameplay.h"
#include "Components/StaticMeshComponent.h"
#include "Data/AegisDetectionTuning.h"
#include "Data/AegisFireData.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisLightVolume.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Environment/AegisFireFX.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundBase.h"

AAegisTorch::AAegisTorch()
{
	Tags.Add(TEXT("Torch"));
}

void AAegisTorch::BeginPlay()
{
	Super::BeginPlay();
	if (Volume) { FullLevel = Volume->LightLevel; }
	if (!FireData) { return; }
	const FTransform At(GetActorRotation(), GetActorTransform().TransformPosition(FlameOffset));
	Fire = GetWorld()->SpawnActorDeferred<AAegisFireFX>(AAegisFireFX::StaticClass(), At, this, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Fire)
	{
		Fire->Data = FireData;
		Fire->Scale = FlameScale;
		Fire->bSmoke = false;
		Fire->Seed = GetUniqueID();
		Fire->FinishSpawning(At);
	}
}

bool AAegisTorch::ApplyBreakDamage(float Damage, FVector From, float Force)
{
	if (!bLit || Damage <= 0.f) { return false; }
	PutOut();
	return true;
}

void AAegisTorch::PutOut()
{
	if (!bLit) { return; }
	bLit = false;
	if (Fire) { Fire->BurnOut(0.35f); }
	if (OutSound) { UGameplayStatics::PlaySoundAtLocation(this, OutSound, GetActorTransform().TransformPosition(FlameOffset)); }

	const UAegisDetectionTuning* T = GetDefault<UAegisDetectionTuning>();
	TArray<AAegisEnemyBase*> Near;
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		const UAegisDetectionComponent* D = It->GetDetection();
		if (!D) { continue; }
		T = D->GetTuning();
		if (!It->IsDead() && D->GetAlarmState() != EAegisAlarmState::Combat) { Near.Add(*It); }
	}
	if (Volume)
	{
		int32 All = 0, Burning = 0;
		for (TActorIterator<AAegisTorch> It(GetWorld()); It; ++It)
		{
			if (It->Volume != Volume) { continue; }
			++All;
			Burning += It->bLit ? 1 : 0;
		}
		Volume->SetLightLevel(FMath::Lerp(T->FuseOffLightLevel, FullLevel, All > 0 ? float(Burning) / All : 0.f));
	}
	const FVector At = GetActorLocation();
	Near.RemoveAll([&](const AAegisEnemyBase* E) { return FVector::Dist(E->GetActorLocation(), At) > T->FuseCheckRadius; });
	Near.Sort([&](const AAegisEnemyBase& A, const AAegisEnemyBase& B) { return FVector::DistSquared(A.GetActorLocation(), At) < FVector::DistSquared(B.GetActorLocation(), At); });
	const int32 Count = FMath::Min(Near.Num(), FMath::Max(1, T->FuseCheckersMin));
	for (int32 i = 0; i < Count; ++i)
	{
		if (Near[i]->GetDetection()->Investigate(At + GetActorForwardVector() * 130.f - FVector(0.f, 0.f, 150.f))) { ++Checkers; }
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("%s: torch out, %d guards look"), *GetName(), Checkers);
}
