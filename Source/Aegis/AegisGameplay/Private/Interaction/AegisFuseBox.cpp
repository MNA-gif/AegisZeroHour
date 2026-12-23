// GDD §4.9 Stealth · fuse box

#include "Interaction/AegisFuseBox.h"
#include "Enemies/AegisLightVolume.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisDetectionComponent.h"
#include "Data/AegisDetectionTuning.h"
#include "Data/AegisCombatTuning.h"
#include "Components/StaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "UObject/ConstructorHelpers.h"

AAegisFuseBox::AAegisFuseBox()
{
	PrimaryActorTick.bCanEverTick = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Mesh->SetStaticMesh(Cube.Object);
	}
	// Gray box size 60 x 30 x 90 cm (Not in GDD; a real model comes with the art).
	Mesh->SetRelativeScale3D(FVector(0.3f, 0.6f, 0.9f));
	Mesh->SetCollisionProfileName(TEXT("BlockAll"));
	Stream.Initialize(TEXT("AegisFuseBox"));
}

static const UAegisDetectionTuning* AegisFuseTuning()
{
	// The DA is reached through any enemy's DA_CombatTuning; without enemies the C++ defaults are used.
	return GetDefault<UAegisDetectionTuning>();
}

float AAegisFuseBox::GetInteractHoldTime(const AAegisPlayerCharacter* Player) const
{
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (const UAegisDetectionComponent* D = It->GetDetection())
		{
			return D->GetTuning()->FuseHoldTime;
		}
	}
	return AegisFuseTuning()->FuseHoldTime;
}

FVector AAegisFuseBox::GetCheckPoint() const
{
	return GetActorLocation() + GetActorForwardVector() * 120.f;
}

TArray<AAegisEnemyBase*> AAegisFuseBox::GetLastCheckers() const
{
	TArray<AAegisEnemyBase*> Out;
	for (const TWeakObjectPtr<AAegisEnemyBase>& E : LastCheckers)
	{
		if (E.IsValid())
		{
			Out.Add(E.Get());
		}
	}
	return Out;
}

TArray<AAegisEnemyBase*> AAegisFuseBox::SetLightsOn(bool bOn)
{
	TArray<AAegisEnemyBase*> Sent;
	if (bOn == bLightsOn)
	{
		return Sent;
	}
	bLightsOn = bOn;

	// Tuning from the first enemy that has one (all share DA_CombatTuning -> DA_DetectionTuning).
	const UAegisDetectionTuning* T = AegisFuseTuning();
	for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
	{
		if (It->GetDetection())
		{
			T = It->GetDetection()->GetTuning();
			break;
		}
	}

	for (AAegisLightVolume* Volume : LightVolumes)
	{
		if (!Volume)
		{
			continue;
		}
		if (!bOn)
		{
			SavedLevels.Add(Volume, Volume->LightLevel);
			Volume->SetLightLevel(T->FuseOffLightLevel);
		}
		else if (const float* Saved = SavedLevels.Find(Volume))
		{
			Volume->SetLightLevel(*Saved);
		}
	}
	for (AActor* LightActor : Lights)
	{
		if (!LightActor)
		{
			continue;
		}
		TArray<ULightComponent*> Comps;
		LightActor->GetComponents(Comps);
		for (ULightComponent* Light : Comps)
		{
			Light->SetVisibility(bOn);
		}
	}

	LastCheckers.Reset();
	if (!bOn && !bRestoring)
	{
		// GDD §4.9: 1-2 enemies that turn Suspicious come to check the box.
		TArray<AAegisEnemyBase*> Candidates;
		for (TActorIterator<AAegisEnemyBase> It(GetWorld()); It; ++It)
		{
			const UAegisDetectionComponent* D = It->GetDetection();
			if (!It->IsDead() && D && D->GetAlarmState() != EAegisAlarmState::Combat
				&& FVector::Dist(It->GetActorLocation(), GetActorLocation()) <= T->FuseCheckRadius)
			{
				Candidates.Add(*It);
			}
		}
		Candidates.Sort([this](const AAegisEnemyBase& A, const AAegisEnemyBase& B)
		{
			return FVector::DistSquared(A.GetActorLocation(), GetActorLocation()) < FVector::DistSquared(B.GetActorLocation(), GetActorLocation());
		});
		const int32 Count = FMath::Min(Candidates.Num(), Stream.RandRange(T->FuseCheckersMin, FMath::Max(T->FuseCheckersMin, T->FuseCheckersMax)));
		for (int32 i = 0; i < Count; ++i)
		{
			if (Candidates[i]->GetDetection()->Investigate(GetCheckPoint()))
			{
				LastCheckers.Add(Candidates[i]);
				Sent.Add(Candidates[i]);
			}
		}
	}
	OnSwitched.Broadcast(bLightsOn);
	return Sent;
}
