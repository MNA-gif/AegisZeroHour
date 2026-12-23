// GDD §21.10 · AAegisBossRig (see header)

#include "Bosses/AegisBossRig.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"

void AAegisBossRig::Init(UAegisBossComponent* InComp, UDataAsset* InData)
{
	Comp = InComp;
	BossPawn = InComp ? Cast<AAegisEnemyBase>(InComp->GetOwner()) : nullptr;
	Setup(InData);
}

AAegisBossRig* AAegisBossRig::Of(const AActor* Boss)
{
	const UAegisBossComponent* C = Boss ? Boss->FindComponentByClass<UAegisBossComponent>() : nullptr;
	return C ? C->GetRig() : nullptr;
}
