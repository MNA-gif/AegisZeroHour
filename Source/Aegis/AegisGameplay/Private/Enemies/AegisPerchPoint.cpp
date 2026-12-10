// GDD §5.1 Glass Cannon high ground · AAegisPerchPoint

#include "Enemies/AegisPerchPoint.h"
#include "Enemies/AegisEnemyBase.h"
#include "Components/SceneComponent.h"
#include "Components/ArrowComponent.h"

AAegisPerchPoint::AAegisPerchPoint()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
#if WITH_EDITORONLY_DATA
	if (UArrowComponent* Arrow = CreateEditorOnlyDefaultSubobject<UArrowComponent>(TEXT("Arrow")))
	{
		Arrow->SetupAttachment(RootComponent);
		Arrow->SetArrowColor(FLinearColor(1.f, 0.1f, 0.05f));
		Arrow->ArrowSize = 2.f;
	}
#endif
}

AAegisEnemyBase* AAegisPerchPoint::GetClaimer() const
{
	AAegisEnemyBase* Enemy = Claimer.Get();
	return (Enemy && !Enemy->IsDead()) ? Enemy : nullptr;
}

bool AAegisPerchPoint::IsFreeFor(const AAegisEnemyBase* Enemy) const
{
	const AAegisEnemyBase* Current = GetClaimer();
	return !Current || Current == Enemy;
}

void AAegisPerchPoint::Claim(AAegisEnemyBase* Enemy)
{
	Claimer = Enemy;
}

void AAegisPerchPoint::Release(const AAegisEnemyBase* Enemy)
{
	if (Claimer.Get() == Enemy)
	{
		Claimer.Reset();
	}
}
