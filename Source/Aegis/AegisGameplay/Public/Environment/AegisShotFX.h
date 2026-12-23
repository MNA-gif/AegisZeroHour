// GDD §21.12 Effects · AegisShotFX: muzzle flash, tracer, surface impact and bursts, one call each, drawn by AAegisPuffFX.
// The looks are in DA_ShotFX (Project Settings > Aegis Gameplay).

#pragma once

#include "CoreMinimal.h"

class AAegisPuffFX;
class UAegisShotFXData;
class USceneComponent;
struct FAegisMuzzleLook;
struct FHitResult;

namespace AegisShotFX
{
	AEGISGAMEPLAY_API const UAegisShotFXData* Data();
	AEGISGAMEPLAY_API AAegisPuffFX* Pool(UWorld* World);
	/** Follow: what the flash is fixed to for its short life (the camera for the player's weapon). Returns the number of layers drawn. */
	AEGISGAMEPLAY_API int32 Muzzle(UWorld* World, FName Id, const FVector& At, const FVector& Dir, USceneComponent* Follow = nullptr, bool bSuppressed = false, float Scale = 1.f);
	AEGISGAMEPLAY_API int32 Tracer(UWorld* World, FName Id, const FVector& From, const FVector& To);
	/** World hits only (bodies bleed through the gore system). Share: less of everything for a pellet of many. */
	AEGISGAMEPLAY_API int32 Impact(UWorld* World, const FHitResult& Hit, const FVector& ShotDir, FName Id = NAME_None, float Share = 1.f);
	/** The same on a named surface of DA_ShotFX. */
	AEGISGAMEPLAY_API int32 ImpactOn(UWorld* World, FName Surface, const FVector& Point, const FVector& Normal, const FVector& ShotDir, FName Id = NAME_None, float Share = 1.f);
	/** Named look from DA_ShotFX. Normal: up for an explosion, the way of the thrust for a thruster. Tint colours everything that glows. */
	AEGISGAMEPLAY_API int32 Burst(UWorld* World, FName Name, const FVector& At, const FVector& Normal, float Radius, const FLinearColor& Tint = FLinearColor::White);
	/** The Vektor's gravity wave: rings that run down the cone, lightning inside it, dust torn off the ground on its way. */
	AEGISGAMEPLAY_API void Wave(UWorld* World, const FVector& From, const FVector& Dir, float Range, float HalfAngle, const FLinearColor& Color);
	/** Lightning between two points. */
	AEGISGAMEPLAY_API void Bolt(UWorld* World, const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life);
}
