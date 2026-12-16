// GDD §14.2 Modules · AegisAI

#include "AegisAI.h"
#include "AegisAIController.h"
#include "Engine/World.h"
#include "Modules/ModuleManager.h"

DEFINE_LOG_CATEGORY(LogAegisAI);

class FAegisAIModule : public FDefaultModuleImpl
{
public:
	virtual void StartupModule() override
	{
		// GDD §14.6: aegis.AI.Freeze is a cheat for one play session. Its flag is static, so without this it outlived
		// PIE and every later session started with frozen enemies (no detection, no attacks) (Nebil 14.12.2026).
		CleanupHandle = FWorldDelegates::OnWorldCleanup.AddLambda([](UWorld* World, bool, bool)
		{
			if (World && World->WorldType == EWorldType::PIE && AAegisAIController::bFreezeAll)
			{
				AAegisAIController::bFreezeAll = false;
				UE_LOG(LogAegisAI, Log, TEXT("aegis.AI.Freeze reset at the end of PIE."));
			}
		});
	}

	virtual void ShutdownModule() override
	{
		FWorldDelegates::OnWorldCleanup.Remove(CleanupHandle);
	}

private:
	FDelegateHandle CleanupHandle;
};

IMPLEMENT_MODULE(FAegisAIModule, AegisAI);
