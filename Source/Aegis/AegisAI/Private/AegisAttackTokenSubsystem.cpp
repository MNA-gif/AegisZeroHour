// GDD §5.2 Attack token system, GDD §14.6 aegis.AI.ShowTokens

#include "AegisAttackTokenSubsystem.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarAegisShowTokens(
	TEXT("aegis.AI.ShowTokens"), 0,
	TEXT("aegis.AI.ShowTokens 0|1 - red sphere over melee token holders, yellow over ranged."),
	ECVF_Cheat);

void UAegisAttackTokenSubsystem::RemoveInvalid()
{
	for (auto It = Holders.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

int32 UAegisAttackTokenSubsystem::GetHolderCount(EAegisAttackToken Type) const
{
	int32 Count = 0;
	for (const auto& Pair : Holders)
	{
		if (Pair.Key.IsValid() && Pair.Value == Type)
		{
			++Count;
		}
	}
	return Count;
}

bool UAegisAttackTokenSubsystem::HasToken(const AActor* Holder) const
{
	return Holder && Holders.Contains(TWeakObjectPtr<AActor>(const_cast<AActor*>(Holder)));
}

bool UAegisAttackTokenSubsystem::CanAcquire(EAegisAttackToken Type, const AActor* Holder, int32 MaxHolders) const
{
	return HasToken(Holder) || GetHolderCount(Type) < MaxHolders;
}

bool UAegisAttackTokenSubsystem::TryAcquire(EAegisAttackToken Type, AActor* Holder, int32 MaxHolders)
{
	if (!Holder)
	{
		return false;
	}
	RemoveInvalid();
	if (const EAegisAttackToken* Existing = Holders.Find(Holder))
	{
		if (*Existing == Type)
		{
			return true;
		}
		Holders.Remove(Holder);
	}
	if (GetHolderCount(Type) >= MaxHolders)
	{
		return false;
	}
	Holders.Add(Holder, Type);
	return true;
}

void UAegisAttackTokenSubsystem::Release(AActor* Holder)
{
	Holders.Remove(Holder);
}

void UAegisAttackTokenSubsystem::Tick(float DeltaTime)
{
	RemoveInvalid();

	if (CVarAegisShowTokens.GetValueOnGameThread() > 0)
	{
		for (const auto& Pair : Holders)
		{
			if (const AActor* Actor = Pair.Key.Get())
			{
				const FColor Color = Pair.Value == EAegisAttackToken::Melee ? FColor::Red : FColor::Yellow;
				DrawDebugSphere(GetWorld(), Actor->GetActorLocation() + FVector(0.f, 0.f, 140.f), 18.f, 8, Color, false, -1.f, 0, 2.f);
			}
		}
	}
}

TStatId UAegisAttackTokenSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UAegisAttackTokenSubsystem, STATGROUP_Tickables);
}
