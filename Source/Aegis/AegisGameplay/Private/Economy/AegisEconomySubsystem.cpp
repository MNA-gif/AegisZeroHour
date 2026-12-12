// GDD §4.12 Workbench economy · UAegisEconomySubsystem

#include "Economy/AegisEconomySubsystem.h"
#include "Economy/AegisStash.h"
#include "AegisGameplaySettings.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"

UAegisEconomySubsystem* UAegisEconomySubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GI = World ? World->GetGameInstance() : nullptr;
	return GI ? GI->GetSubsystem<UAegisEconomySubsystem>() : nullptr;
}

const UAegisEconomyTuning* UAegisEconomySubsystem::GetTuning() const
{
	const UAegisEconomyTuning* T = GetDefault<UAegisGameplaySettings>()->EconomyTuning.LoadSynchronous();
	return T ? T : GetDefault<UAegisEconomyTuning>();
}

int32 UAegisEconomySubsystem::GetUnits(EAegisResourceType Type) const { return Units[(int32)Type]; }
int32 UAegisEconomySubsystem::GetFragments(EAegisResourceType Type) const { return Fragments[(int32)Type]; }
int32 UAegisEconomySubsystem::GetFragmentsCollected(EAegisResourceType Type) const { return FragmentsCollected[(int32)Type]; }

void UAegisEconomySubsystem::AddFragment(EAegisResourceType Type)
{
	const int32 I = (int32)Type;
	++FragmentsCollected[I];
	if (++Fragments[I] >= GetTuning()->FragmentsPerUnit)
	{
		Fragments[I] = 0;
		++Units[I];
		OnUnitCompleted.Broadcast(Type);
	}
	Broadcast();
}

void UAegisEconomySubsystem::AddUnits(int32 NanoAlloy, int32 BioPolymer)
{
	Units[0] = FMath::Max(0, Units[0] + NanoAlloy);
	Units[1] = FMath::Max(0, Units[1] + BioPolymer);
	Broadcast();
}

bool UAegisEconomySubsystem::CanAfford(int32 NanoAlloy, int32 BioPolymer) const
{
	return Units[0] >= NanoAlloy && Units[1] >= BioPolymer;
}

bool UAegisEconomySubsystem::Spend(int32 NanoAlloy, int32 BioPolymer)
{
	if (NanoAlloy < 0 || BioPolymer < 0 || !CanAfford(NanoAlloy, BioPolymer))
	{
		return false;
	}
	Units[0] -= NanoAlloy;
	Units[1] -= BioPolymer;
	Broadcast();
	return true;
}

void UAegisEconomySubsystem::ResetEconomy()
{
	for (int32 I = 0; I < 2; ++I)
	{
		Units[I] = Fragments[I] = FragmentsCollected[I] = 0;
	}
	StashesOpened = 0;
	OpenedStashIds.Reset();
	Broadcast();
}

void UAegisEconomySubsystem::NotifyStashOpened(AAegisStash* Stash)
{
	++StashesOpened;
	if (Stash) { OpenedStashIds.Add(Stash->GetFName()); }
	OnStashOpened.Broadcast(Stash);
}

void UAegisEconomySubsystem::RestoreState(const int32 InUnits[2], const int32 InFragments[2], const int32 InCollected[2], int32 InStashesOpened, const TArray<FName>& InOpenedStashIds)
{
	for (int32 I = 0; I < 2; ++I)
	{
		Units[I] = InUnits[I]; Fragments[I] = InFragments[I]; FragmentsCollected[I] = InCollected[I];
	}
	StashesOpened = InStashesOpened;
	OpenedStashIds = TSet<FName>(InOpenedStashIds);
	Broadcast();
}

void UAegisEconomySubsystem::CaptureState(int32 OutUnits[2], int32 OutFragments[2], int32 OutCollected[2], int32& OutStashesOpened) const
{
	for (int32 I = 0; I < 2; ++I)
	{
		OutUnits[I] = Units[I]; OutFragments[I] = Fragments[I]; OutCollected[I] = FragmentsCollected[I];
	}
	OutStashesOpened = StashesOpened;
}

void UAegisEconomySubsystem::Broadcast()
{
	OnResourcesChanged.Broadcast(Units[0], Units[1]);
}

FString UAegisEconomySubsystem::BuildReport(const UObject* WorldContext, int32 Chapter)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return TEXT("aegis.Economy.Report: no world.");
	}
	const UAegisEconomySubsystem* Self = Get(WorldContext);
	const UAegisEconomyTuning* T = Self ? Self->GetTuning() : GetDefault<UAegisEconomyTuning>();

	FString Out = FString::Printf(TEXT("Economy report - %s - chapter %d\n"), *World->GetMapName(), Chapter);
	int32 Sum[2] = { 0, 0 };
	int32 Count = 0, Hidden = 0;
	for (TActorIterator<AAegisStash> It(World); It; ++It)
	{
		const AAegisStash* S = *It;
		++Count;
		Sum[(int32)S->Resource] += S->Units;
		Hidden += S->Route != EAegisStashRoute::Storm ? 1 : 0;
		const FVector L = S->GetActorLocation();
		Out += FString::Printf(TEXT("  %-28s %-11s x%d  %-11s (%.0f, %.0f, %.0f)%s\n"), *S->GetActorNameOrLabel(),
			S->Resource == EAegisResourceType::NanoAlloy ? TEXT("Nano-Alloy") : TEXT("Bio-Polymer"), S->Units,
			*StaticEnum<EAegisStashRoute>()->GetNameStringByValue((int64)S->Route), L.X, L.Y, L.Z, S->IsOpened() ? TEXT("  [opened]") : TEXT(""));
	}
	const float HiddenShare = Count > 0 ? (float)Hidden / Count : 0.f;
	Out += FString::Printf(TEXT("  Stashes %d: Nano-Alloy %d, Bio-Polymer %d; Shadow/Exploration %d (%.0f %%, GDD >= %.0f %%) %s\n"),
		Count, Sum[0], Sum[1], Hidden, HiddenShare * 100.f, T->MinHiddenStashShare * 100.f,
		Count == 0 || HiddenShare + KINDA_SMALL_NUMBER >= T->MinHiddenStashShare ? TEXT("OK") : TEXT("TOO FEW HIDDEN"));
	if (T->ChapterBudgets.IsValidIndex(Chapter - 1))
	{
		const FAegisChapterBudget& B = T->ChapterBudgets[Chapter - 1];
		const float StashPart = 1.f - T->FragmentShareOfBudget;
		const float WantNano = B.NanoAlloy * StashPart, WantBio = B.BioPolymer * StashPart;
		Out += FString::Printf(TEXT("  GDD budget: Nano-Alloy %d, Bio-Polymer %d (stashes ~%.1f / ~%.1f, fragments the rest) -> %s / %s\n"),
			B.NanoAlloy, B.BioPolymer, WantNano, WantBio,
			FMath::Abs(Sum[0] - WantNano) <= 1.f ? TEXT("Nano OK") : (Sum[0] < WantNano ? TEXT("Nano TOO FEW") : TEXT("Nano TOO MANY")),
			FMath::Abs(Sum[1] - WantBio) <= 1.f ? TEXT("Bio OK") : (Sum[1] < WantBio ? TEXT("Bio TOO FEW") : TEXT("Bio TOO MANY")));
	}
	else
	{
		Out += FString::Printf(TEXT("  No GDD budget for chapter %d (after T5 no resources are placed).\n"), Chapter);
	}
	if (Self)
	{
		Out += FString::Printf(TEXT("  Player: Nano-Alloy %d (+%d/%d fragments), Bio-Polymer %d (+%d/%d), stashes opened %d\n"),
			Self->Units[0], Self->Fragments[0], T->FragmentsPerUnit, Self->Units[1], Self->Fragments[1], T->FragmentsPerUnit, Self->StashesOpened);
	}
	return Out;
}
