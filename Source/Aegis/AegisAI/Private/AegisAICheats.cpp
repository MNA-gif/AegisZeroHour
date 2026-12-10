// GDD §14.6 Debug console commands · aegis.AI.Freeze 0|1 (aegis.AI.ShowTokens is a cvar in AegisAttackTokenSubsystem.cpp)

#include "AegisAI.h"
#include "AegisAIController.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

static FAutoConsoleCommandWithWorldAndArgs GAegisAIFreezeCommand(
	TEXT("aegis.AI.Freeze"),
	TEXT("aegis.AI.Freeze 0|1 - freeze all enemy AI (logic, movement, own clock). No argument toggles."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		const bool bFreeze = Args.Num() > 0 ? FCString::Atoi(*Args[0]) != 0 : !AAegisAIController::bFreezeAll;
		AAegisAIController::bFreezeAll = bFreeze;

		int32 Count = 0;
		if (World)
		{
			for (TActorIterator<AAegisAIController> It(World); It; ++It)
			{
				It->SetFrozen(bFreeze);
				++Count;
			}
		}
		UE_LOG(LogAegisAI, Log, TEXT("aegis.AI.Freeze %d (%d controllers)"), bFreeze ? 1 : 0, Count);
	}),
	ECVF_Cheat);
