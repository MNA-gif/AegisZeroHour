// GDD §4.12 Mods · FAegisModStats::Combine

#include "Data/AegisModData.h"

void FAegisModStats::Combine(const FAegisModStats& O)
{
	DamageMultiplier *= O.DamageMultiplier;
	ArmoredDamageMultiplier *= O.ArmoredDamageMultiplier;
	PierceEnemies += O.PierceEnemies;
	bPierceThinCover |= O.bPierceThinCover;
	Ricochets += O.Ricochets;
	SpreadMultiplier *= O.SpreadMultiplier;
	RecoilMultiplier *= O.RecoilMultiplier;
	AimTimeMultiplier *= O.AimTimeMultiplier;
	AimZoomOverride = FMath::Max(AimZoomOverride, O.AimZoomOverride);
	bThermalVision |= O.bThermalVision;
	MagazineSizeOverride = FMath::Max(MagazineSizeOverride, O.MagazineSizeOverride);
	ReloadTimeMultiplier *= O.ReloadTimeMultiplier;
	ReloadTimeOverride = FMath::Max(ReloadTimeOverride, O.ReloadTimeOverride);
	FastReloadEvery = FMath::Max(FastReloadEvery, O.FastReloadEvery);
	if (O.FastReloadEvery > 0) { FastReloadTime = O.FastReloadTime; }
	BurnDPS = FMath::Max(BurnDPS, O.BurnDPS);
	BurnDuration = FMath::Max(BurnDuration, O.BurnDuration);
	StaggerPelletThreshold = StaggerPelletThreshold > 0 ? FMath::Min(StaggerPelletThreshold, O.StaggerPelletThreshold > 0 ? O.StaggerPelletThreshold : StaggerPelletThreshold) : O.StaggerPelletThreshold;
	StaggerTime = FMath::Max(StaggerTime, O.StaggerTime);
	GravityWaveStun = FMath::Max(GravityWaveStun, O.GravityWaveStun);
	bGravityHook |= O.bGravityHook;
	ChainExtraTargets += O.ChainExtraTargets;
	SingularityRadiusMultiplier *= O.SingularityRadiusMultiplier;
	SingularityDurationOverride = FMath::Max(SingularityDurationOverride, O.SingularityDurationOverride);
	CapacitorBlastDamage = FMath::Max(CapacitorBlastDamage, O.CapacitorBlastDamage);
	CapacitorBlastRadius = FMath::Max(CapacitorBlastRadius, O.CapacitorBlastRadius);
	ChronoDurationBonus += O.ChronoDurationBonus;
	ChronoGainBonus += O.ChronoGainBonus;
	ExtraArmor += O.ExtraArmor;
	ShockwaveRadiusMultiplier *= O.ShockwaveRadiusMultiplier;
	ShockwaveDamageMultiplier *= O.ShockwaveDamageMultiplier;
	MovementNoiseMultiplier *= O.MovementNoiseMultiplier;
	BioGelMultiplier *= O.BioGelMultiplier;
	ExtraDashCharges += O.ExtraDashCharges;
}
