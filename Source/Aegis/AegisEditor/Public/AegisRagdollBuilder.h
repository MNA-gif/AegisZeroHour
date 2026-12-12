// GDD §4.11 Gore & death feel · Editor tool: builds a proper ragdoll physics asset (bodies on the main bones only,
// human joint limits, one-way knees/elbows). The Paragon "_Physics/_Extents" assets have no joints, so bodies fell
// apart on death and limbs stretched.

#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "AegisRagdollBuilder.generated.h"

class USkeletalMesh;
class UPhysicsAsset;

/** One body of the ragdoll and its joint to the nearest body above it. */
USTRUCT(BlueprintType)
struct FAegisRagdollJoint
{
	GENERATED_BODY()

	/** Bone that gets a body. Bones not listed give their vertices to the nearest listed bone above them. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") FName Bone;
	/** Limits in degrees (constraint frame = the bone's reference frame; X along the bone). Swing1 = about Z, Swing2 = about Y, Twist = about X. 0 = locked. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") float Swing1 = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") float Swing2 = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") float Twist = 20.f;
	/** Neutral pose of the joint (rotation of the parent frame, local). Puts a one-way hinge (knee 0..140) in the middle of a +-70 limit. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") FRotator Neutral = FRotator::ZeroRotator;
	/** Mass scale of the body. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") float MassScale = 1.f;
	/** Capsule radius scale (fitted radius * this). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Ragdoll") float RadiusScale = 1.f;
};

UCLASS()
class AEGISEDITOR_API UAegisRagdollBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Creates (or rebuilds) a physics asset at AssetPath ("/Game/.../PA_Name") with one capsule per joint entry.
	 * Bones whose name contains one of ExcludeKeywords (weapons, props) give no vertices. Returns the asset; Report says what was made.
	 */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Editor")
	static UPhysicsAsset* BuildRagdoll(USkeletalMesh* Mesh, const FString& AssetPath, const TArray<FAegisRagdollJoint>& Joints,
		const TArray<FString>& ExcludeKeywords, float LinearDamping, float AngularDamping, FString& Report);
};
