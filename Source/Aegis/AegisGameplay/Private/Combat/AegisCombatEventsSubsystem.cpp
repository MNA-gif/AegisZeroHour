// GDD §4.5 / §4.7 · world combat events

#include "Combat/AegisCombatEventsSubsystem.h"

void UAegisCombatEventsSubsystem::NotifyEnemyKilled(AAegisEnemyBase* Enemy, AActor* Killer, EAegisKillType KillType, bool bHeadshot)
{
	++KillCount;
	OnEnemyKilled.Broadcast(Enemy, Killer, KillType, bHeadshot);
}
