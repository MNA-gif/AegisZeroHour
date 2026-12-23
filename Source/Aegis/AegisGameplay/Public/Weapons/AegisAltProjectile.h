// GDD §6.2 Kodiak shock grenade / ARC-9 singularity sphere · a thrown alt-fire projectile.
// ShockGrenade: explodes on contact with an enemy or after its fuse: damage (centre -> edge) + knock back + stagger, radius 400 cm, 60 damage.
// Singularity: flies, stops on impact (or after a short flight), pulls enemies and physics objects for 3 s, then explodes (250 damage, 600 cm).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "AegisAltProjectile.generated.h"

class UAegisWeaponData;
class USphereComponent;
class UStaticMeshComponent;
class UProjectileMovementComponent;

UENUM(BlueprintType)
enum class EAegisAltProjectileKind : uint8
{
	ShockGrenade,
	Singularity
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAegisAltProjectileExploded, AAegisAltProjectile*, Projectile);

UCLASS(NotBlueprintable)
class AEGISGAMEPLAY_API AAegisAltProjectile : public AActor
{
	GENERATED_BODY()

public:
	AAegisAltProjectile();

	/** Radius / pull radius / durations already include the mods. */
	void Init(AActor* InShooter, EAegisAltProjectileKind InKind, const UAegisWeaponData* InData, float InPullRadius, float InPullDuration, const FVector& Velocity);

	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool IsPulling() const { return bPulling; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") bool HasExploded() const { return bExploded; }
	UFUNCTION(BlueprintPure, Category = "Aegis|Weapon") float GetPullRadius() const { return PullRadius; }
	UPROPERTY(BlueprintAssignable, Category = "Aegis|Weapon") FAegisAltProjectileExploded OnExploded;

	virtual void Tick(float DeltaSeconds) override;

protected:
	UFUNCTION() void HandleHit(UPrimitiveComponent* HitComp, AActor* Other, UPrimitiveComponent* OtherComp, FVector NormalImpulse, const FHitResult& Hit);
	void Explode();
	void StartPull();

	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Collision;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UProjectileMovementComponent> Movement;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UPointLightComponent> Glow;
	void UpdateLook(float DeltaSeconds);
	float NextTrail = 0.f;
	float NextArc = 0.f;
	UPROPERTY(Transient) TObjectPtr<const UAegisWeaponData> Data;
	TWeakObjectPtr<AActor> Shooter;
	EAegisAltProjectileKind Kind = EAegisAltProjectileKind::ShockGrenade;
	float PullRadius = 0.f;
	float PullDuration = 0.f;
	double Age = 0.0;
	double PullStart = 0.0;
	bool bPulling = false;
	bool bExploded = false;
};
