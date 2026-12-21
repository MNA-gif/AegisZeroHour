// GDD §18.5 Explosive red barrels · UAegisExplosiveData: every number of a barrel explosion (Not in GDD §4: Karahan 21.12.2026).

#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AegisExplosiveData.generated.h"

class UNiagaraSystem;
class USoundBase;
class UMaterialInterface;
class UAegisSlamFXSettings;
class UAegisFireData;

UCLASS(BlueprintType)
class AEGISGAMEPLAY_API UAegisExplosiveData : public UDataAsset
{
	GENERATED_BODY()

public:
	/** First hit -> explosion. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0", Units = "s")) float FuseSeconds = 0.15f;
	/** A barrel set off by another one waits this long. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fuse", meta = (ClampMin = "0", Units = "s")) float ChainDelay = 0.25f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "1", Units = "cm")) float Radius = 650.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float DamageCenter = 450.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float DamageEdge = 120.f;
	/** Damage behind a wall. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", ClampMax = "1")) float BehindWallScale = 0.3f;
	/** Rusher, Support and Glass Cannon die at once inside this share of the radius (not behind a wall, not elites). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", ClampMax = "1")) float LethalShare = 0.667f;
	/** ... and with at most this much full health: heavy bodies survive one barrel. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float LethalMaxHealth = 320.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float BossScale = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float PlayerMaxDamage = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float PlayerPush = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0", Units = "s")) float StaggerSeconds = 1.2f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Damage", meta = (ClampMin = "0")) float EnemyPush = 650.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) int32 LimbsMin = 2;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) int32 LimbsMax = 4;
	/** Speed of the torn-off limbs (x the enemy's own gib speed). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) float LimbSpeed = 1.7f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) float BloodStrength = 2.2f;
	/** Blood thrown on the walls and the floor around the body. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Gore", meta = (ClampMin = "0")) int32 WallSplatters = 5;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UNiagaraSystem> ExplosionFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0.1")) float ExplosionFXScale = 2.2f;
	/** Shock ring, debris, flash and floor mark. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UAegisSlamFXSettings> ShockFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> ScorchDecal;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0", Units = "cm")) float ScorchSize = 260.f;
	/** The fireball: boiling fire cards (M_Fireball) that burst open, cool down to black smoke and rise for FireballSeconds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UMaterialInterface> FireballMaterial;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) int32 FireballCards = 8;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0", Units = "cm")) float FireballSize = 380.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0.05", Units = "s")) float FireballSeconds = 1.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) float FireballIntensity = 3.2f;
	/** What burns on the spot afterwards (flames + black smoke column). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look") TObjectPtr<UAegisFireData> AfterFire;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0", Units = "s")) float AfterFireSeconds = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) float LightIntensity = 900.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0.05", Units = "s")) float LightSeconds = 0.6f;
	/** Camera shake in degrees right next to it; fades to 0 at 3 x Radius. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Look", meta = (ClampMin = "0")) float Shake = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> ExplosionSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> MetalSound;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Sound") TObjectPtr<USoundBase> FuseSound;
};
