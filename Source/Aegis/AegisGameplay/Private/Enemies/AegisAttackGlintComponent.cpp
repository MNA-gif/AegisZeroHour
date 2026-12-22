// GDD §19.2 Attack glint (see AegisAttackGlintComponent.h)

#include "Enemies/AegisAttackGlintComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/SkeletalMeshComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"

UAegisAttackGlintComponent::UAegisAttackGlintComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetCastShadow(false);
	SetVisibility(false);
	bReceivesDecals = false;
}

void UAegisAttackGlintComponent::Flash(USkeletalMeshComponent* Mesh, FName Socket, UMaterialInterface* Material, const FLinearColor& Color, float InSize, float InSeconds)
{
	if (!Mesh || !Material || InSeconds <= 0.f)
	{
		return;
	}
	if (!Dynamic)
	{
		Dynamic = UMaterialInstanceDynamic::Create(Material, this);
		AddElement(Dynamic, nullptr, false, 1.f, 1.f, nullptr);
	}
	AttachToComponent(Mesh, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Socket);
	SetAbsolute(false, false, true);
	SetWorldScale3D(FVector::OneVector);
	Dynamic->SetVectorParameterValue(TEXT("Color"), Color);
	Dynamic->SetScalarParameterValue(TEXT("Spin"), FMath::FRandRange(-0.35f, 0.35f));
	Size = InSize;
	Seconds = InSeconds;
	Age = 0.f;
	++Flashes;
	Apply(0.f);
	SetVisibility(true);
	SetComponentTickEnabled(true);
}

void UAegisAttackGlintComponent::Cancel()
{
	Seconds = 0.f;
	SetVisibility(false);
	SetComponentTickEnabled(false);
}

void UAegisAttackGlintComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Age += DeltaTime;
	if (Seconds <= 0.f || Age >= Seconds)
	{
		Cancel();
		return;
	}
	Apply(Age / Seconds);
}

void UAegisAttackGlintComponent::Apply(float Alpha)
{
	// Fast in (a quarter of the time), slow out.
	const float K = Alpha < 0.25f ? FMath::InterpEaseOut(0.f, 1.f, Alpha / 0.25f, 2.f) : FMath::Square(1.f - (Alpha - 0.25f) / 0.75f);
	if (Dynamic)
	{
		Dynamic->SetScalarParameterValue(TEXT("Intensity"), K);
	}
	// Far enemies: the flare keeps a readable size on screen (up to three times as large in the world).
	float Far = 1.f;
	if (const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		Far = FMath::Clamp(static_cast<float>(FVector::Dist(Cam->GetCameraLocation(), GetComponentLocation())) / 1200.f, 1.f, 3.f);
	}
	if (Elements.Num() > 0)
	{
		Elements[0].BaseSizeX = Elements[0].BaseSizeY = 0.5f * Size * Far * (0.55f + 0.45f * K);
		MarkRenderStateDirty();
	}
}
