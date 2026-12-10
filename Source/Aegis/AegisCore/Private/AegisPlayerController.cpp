// GDD §4.1 Controls (Enhanced Input)

#include "AegisPlayerController.h"
#include "AegisCore.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "InputMappingContext.h"

void AAegisPlayerController::BeginPlay()
{
	Super::BeginPlay();

	if (!IsLocalController())
	{
		return;
	}

	if (!DefaultMappingContext)
	{
		UE_LOG(LogAegisCore, Warning, TEXT("%s: DefaultMappingContext is not set, no input will work."), *GetName());
		return;
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(DefaultMappingContext, DefaultMappingPriority);
		UE_LOG(LogAegisCore, Log, TEXT("Added mapping context %s"), *DefaultMappingContext->GetName());
	}
}
