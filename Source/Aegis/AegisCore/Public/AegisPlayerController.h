// GDD §4.1 Controls (Enhanced Input) · adds the default mapping context for the local player

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "AegisPlayerController.generated.h"

class UInputMappingContext;

UCLASS()
class AEGISCORE_API AAegisPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:
	virtual void BeginPlay() override;

	/** IMC_Default: walking / combat context (GDD §4.1). */
	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	TObjectPtr<UInputMappingContext> DefaultMappingContext;

	UPROPERTY(EditDefaultsOnly, Category = "Aegis|Input")
	int32 DefaultMappingPriority = 0;
};
