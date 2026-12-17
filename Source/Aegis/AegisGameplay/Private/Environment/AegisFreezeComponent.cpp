// GDD §7.2 Chapter 2 "Dondurma ve parçalama" · UAegisFreezeComponent

#include "Environment/AegisFreezeComponent.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Data/AegisBreakableData.h"
#include "Data/AegisEnemyData.h"
#include "Enemies/AegisEnemyBase.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisGib.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"

int32 UAegisFreezeComponent::ShatterCount = 0;

namespace AegisFreeze
{
	// Made by Tools/Content/setup_ch2_mechanics.py.
	static const TCHAR* OverlayPath = TEXT("/Game/Aegis/Materials/Ch2/MI_FrozenOverlay.MI_FrozenOverlay");
	static const TCHAR* ShardsPath = TEXT("/Game/Aegis/Data/DA_Break_IceWall.DA_Break_IceWall");
	static const TCHAR* ShatterSoundPath = TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Ice_Shatter.SFX_Ice_Shatter");
	static const TCHAR* FreezeSoundPath = TEXT("/Game/Aegis/Audio/SFX/Ch2/SFX_Ice_Freeze.SFX_Ice_Freeze");
}

UAegisFreezeComponent::UAegisFreezeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

AAegisEnemyBase* UAegisFreezeComponent::Enemy() const
{
	return Cast<AAegisEnemyBase>(GetOwner());
}

bool UAegisFreezeComponent::FreezeEnemy(AAegisEnemyBase* Target, float Seconds, AActor* Source)
{
	if (!Target || Target->IsDead() || Seconds <= 0.f) { return false; }
	if (Target->GetBoss())
	{
		// GDD §7.2 Frost phase 2: a nitrogen burst next to him freezes his plates; frozen plates shatter, the back tanks show.
		if (Target->GetPlatesLeft() <= 0) { return false; }
		Target->StripArmor();
		UE_LOG(LogAegisGameplay, Log, TEXT("%s: nitrogen burst froze and shattered the armor plates"), *Target->GetName());
		return true;
	}
	const UAegisEnemyData* Data = Target->GetEnemyData();
	if (!Data || !Data->bCanBeStaggered) { return false; }   // Cryo Juggernaut and other heavies shrug the cold off
	UAegisFreezeComponent* Comp = Target->FindComponentByClass<UAegisFreezeComponent>();
	if (!Comp)
	{
		Comp = NewObject<UAegisFreezeComponent>(Target, TEXT("AegisFreeze"));
		Comp->RegisterComponent();
	}
	Comp->Begin(Seconds);
	return Comp->IsFrozen();
}

int32 UAegisFreezeComponent::FreezeInRadius(const UObject* WorldContext, FVector Center, float Radius, float Seconds, AActor* Source)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World) { return 0; }
	int32 N = 0;
	for (TActorIterator<AAegisEnemyBase> It(World); It; ++It)
	{
		if (!It->IsDead() && FVector::Dist(It->GetActorLocation(), Center) <= Radius && FreezeEnemy(*It, Seconds, Source)) { ++N; }
	}
	return N;
}

bool UAegisFreezeComponent::IsEnemyFrozen(const AAegisEnemyBase* Target)
{
	const UAegisFreezeComponent* Comp = Target ? Target->FindComponentByClass<UAegisFreezeComponent>() : nullptr;
	return Comp && Comp->IsFrozen();
}

float UAegisFreezeComponent::GetTimeLeft() const
{
	return bFrozen && GetWorld() ? FMath::Max(0.f, float(FrozenUntil - GetWorld()->GetTimeSeconds())) : 0.f;
}

void UAegisFreezeComponent::Begin(float Seconds)
{
	AAegisEnemyBase* E = Enemy();
	if (!E) { return; }
	// The stagger stops attacks, movement and the AI's chase; the frozen look and the paused animation sit on top.
	E->ApplyStagger(Seconds);
	if (!E->IsStaggered()) { return; }
	FrozenUntil = GetWorld()->GetTimeSeconds() + Seconds;
	if (!bFrozen)
	{
		bFrozen = true;
		if (USkeletalMeshComponent* Mesh = E->GetMesh())
		{
			OldOverlay = Mesh->GetOverlayMaterial();
			if (UMaterialInterface* Ice = LoadObject<UMaterialInterface>(nullptr, AegisFreeze::OverlayPath)) { Mesh->SetOverlayMaterial(Ice); }
			Mesh->bPauseAnims = true;
		}
		if (USoundBase* S = LoadObject<USoundBase>(nullptr, AegisFreeze::FreezeSoundPath)) { UGameplayStatics::PlaySoundAtLocation(this, S, E->GetActorLocation(), 0.8f); }
	}
	if (!bBound)
	{
		if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
		{
			P->OnSlideKick.AddUniqueDynamic(this, &UAegisFreezeComponent::HandlePlayerHit);
			P->OnShockwaveHit.AddUniqueDynamic(this, &UAegisFreezeComponent::HandlePlayerHit);
			bBound = true;
		}
	}
	SetComponentTickEnabled(true);
	UE_LOG(LogAegisGameplay, Log, TEXT("%s frozen for %.1f s"), *E->GetName(), Seconds);
}

void UAegisFreezeComponent::Thaw()
{
	if (!bFrozen) { return; }
	bFrozen = false;
	SetComponentTickEnabled(false);
	if (AAegisEnemyBase* E = Enemy())
	{
		if (USkeletalMeshComponent* Mesh = E->GetMesh())
		{
			Mesh->SetOverlayMaterial(OldOverlay);
			Mesh->bPauseAnims = false;
		}
	}
}

void UAegisFreezeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AAegisEnemyBase* E = Enemy();
	if (!E || E->IsDead() || !E->IsStaggered() || GetWorld()->GetTimeSeconds() >= FrozenUntil)
	{
		Thaw();
	}
}

void UAegisFreezeComponent::HandlePlayerHit(AAegisEnemyBase* Hit)
{
	if (Hit == GetOwner() && bFrozen)
	{
		Shatter(UGameplayStatics::GetPlayerCharacter(this, 0));
	}
}

bool UAegisFreezeComponent::Shatter(AActor* Killer)
{
	AAegisEnemyBase* E = Enemy();
	if (!bFrozen || !E || E->IsDead()) { return false; }
	const FVector At = E->GetActorLocation();
	Thaw();
	if (USkeletalMeshComponent* Mesh = E->GetMesh()) { Mesh->SetVisibility(false, true); }   // the body is now ice chunks
	E->FinishGloryKill(Killer);   // GDD §7.2: same loot as a glory kill
	++ShatterCount;

	if (const UAegisBreakableData* Ice = LoadObject<UAegisBreakableData>(nullptr, AegisFreeze::ShardsPath))
	{
		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		for (int32 i = 0; i < 14 && Ice->Pieces.Num() > 0; ++i)
		{
			UStaticMesh* PieceMesh = Ice->Pieces[i % Ice->Pieces.Num()];
			const FVector Spawn = At + FVector(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-60.f, 70.f));
			if (AAegisGib* Gib = GetWorld()->SpawnActor<AAegisGib>(AAegisGib::StaticClass(), Spawn, FMath::VRand().Rotation(), Params))
			{
				Gib->Tags.Add(TEXT("IceShard"));
				const FVector V = (Spawn - At).GetSafeNormal() * FMath::FRandRange(250.f, 650.f) + FVector(0.f, 0.f, FMath::FRandRange(150.f, 400.f));
				Gib->Launch(PieceMesh, FVector(FMath::FRandRange(0.18f, 0.32f)), V, FMath::VRand() * 540.f, FMath::FRandRange(5.f, 8.f));
			}
		}
	}
	if (USoundBase* S = LoadObject<USoundBase>(nullptr, AegisFreeze::ShatterSoundPath)) { UGameplayStatics::PlaySoundAtLocation(this, S, At); }
	UE_LOG(LogAegisGameplay, Log, TEXT("%s shattered (frozen kill)"), *E->GetName());
	return true;
}

void UAegisFreezeComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerCharacter(this, 0)))
	{
		P->OnSlideKick.RemoveDynamic(this, &UAegisFreezeComponent::HandlePlayerHit);
		P->OnShockwaveHit.RemoveDynamic(this, &UAegisFreezeComponent::HandlePlayerHit);
	}
	Super::EndPlay(Reason);
}
