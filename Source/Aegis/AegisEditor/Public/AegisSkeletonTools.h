// GDD §11 art pipeline · Editor tool for imported characters (Tripo cast, docs/art/ART_PIPELINE.md).
// Tripo FBX exports carry a root bone scaled x100 (metre units). After the bone fix (unreal.SkeletonModifier in
// Tools/Content/setup_tripo_enemies.py) the skeleton asset still holds the old reference pose; this refreshes it.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisSkeletonTools.generated.h"

class USkeletalMesh;

UCLASS()
class AEGISEDITOR_API UAegisSkeletonTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Copies the mesh's reference pose into its skeleton asset (editor "Update Skeleton RefPose"). Marks it dirty. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Editor")
	static bool UpdateSkeletonRefPoseFromMesh(USkeletalMesh* Mesh);
};
