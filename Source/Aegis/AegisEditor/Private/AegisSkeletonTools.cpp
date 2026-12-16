// GDD §11 art pipeline · Editor skeleton tools (see header).

#include "AegisSkeletonTools.h"
#include "Animation/Skeleton.h"
#include "Engine/SkeletalMesh.h"

bool UAegisSkeletonTools::UpdateSkeletonRefPoseFromMesh(USkeletalMesh* Mesh)
{
	USkeleton* Skeleton = Mesh ? Mesh->GetSkeleton() : nullptr;
	if (!Skeleton)
	{
		return false;
	}
	Skeleton->Modify();
	Skeleton->UpdateReferencePoseFromMesh(Mesh);
	Skeleton->MarkPackageDirty();
	return true;
}
