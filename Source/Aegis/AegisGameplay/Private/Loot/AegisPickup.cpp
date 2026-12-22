// GDD §4.7 / §4.4 pickups

#include "Loot/AegisPickup.h"
#include "Data/AegisModStore.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Loot/AegisLootSubsystem.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplayTags.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAegisPickup::AAegisPickup()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Root);
	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SpecularScale = 0.f;   // GDD §19.4: its blue highlight on wet blood read as blue blood
	Light->SetupAttachment(Root);
	Light->SetCastShadows(false);
	Light->SetIntensity(0.f);
	Light->SetVisibility(false);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // collected by distance, never blocks anything
	Mesh->SetCastShadow(false);
	Mesh->SetVisibility(false);   // until InitPickup: the bare 1 m sphere was on screen for a frame at every drop
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Fallback = Sphere.Object;      // only for a loot type without a model
}

FGameplayTag AAegisPickup::TagFor(EAegisLootType Type)
{
	switch (Type)
	{
	case EAegisLootType::BioGelSmall:
	case EAegisLootType::BioGelLarge:        return AegisTags::Loot_BioGel;
	case EAegisLootType::AmmoSmall:
	case EAegisLootType::AmmoUniversal:      return AegisTags::Loot_Ammo_Universal;
	case EAegisLootType::ArmorShard:         return AegisTags::Loot_ArmorShard;
	case EAegisLootType::NanoFragment:       return AegisTags::Loot_NanoFragment;
	case EAegisLootType::BioPolymerFragment: return AegisTags::Loot_BioPolymerFragment;
	}
	return FGameplayTag();
}

FGameplayTag AAegisPickup::GetLootTag() const
{
	return TagFor(LootType);
}

void AAegisPickup::InitPickup(EAegisLootType InType, const UAegisLootTuning* InTuning)
{
	LootType = InType;
	Tuning = InTuning;
	if (!Tuning)
	{
		return;
	}

	const FAegisPickupLook Look = Tuning->GetLook(LootType);
	Mesh->SetVisibility(true);
	Phase = FMath::FRandRange(0.f, 2.f * PI);
	SetActorRotation(FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f));
	if (Look.Mesh)
	{
		// Blender model: own materials, the glow slots in the type colour, a small light of the same colour.
		bModel = true;
		Mesh->SetStaticMesh(Look.Mesh);
		Mesh->SetRelativeScale3D(FVector(Look.MeshScale));
		for (int32 i = 0; i < Mesh->GetNumMaterials(); ++i)
		{
			const FName Slot = Look.Mesh->GetStaticMaterials().IsValidIndex(i) ? Look.Mesh->GetStaticMaterials()[i].MaterialSlotName : NAME_None;
			if (!Look.GlowSlotMatch.IsEmpty() && Slot.ToString().Contains(Look.GlowSlotMatch))
			{
				if (UMaterialInstanceDynamic* MID = Mesh->CreateDynamicMaterialInstance(i))
				{
					MID->SetVectorParameterValue(TEXT("EmissiveColor"), Look.Color);
					MID->SetScalarParameterValue(TEXT("EmissiveStrength"), Look.MeshGlow);
					MID->SetVectorParameterValue(TEXT("BaseColor"), Look.Color * 0.25f);
				}
			}
		}
		const float Height = Look.Mesh->GetBounds().BoxExtent.Z * 2.f * Look.MeshScale;
		Light->SetRelativeLocation(FVector(0.f, 0.f, Height * 0.5f));
		Light->SetLightColor(Look.Color);
		Light->SetAttenuationRadius(Tuning->LightRadius);
		Light->SetIntensity(Tuning->LightIntensity);
		Light->SetVisibility(Tuning->LightIntensity > 0.f);
		return;
	}
	Mesh->SetStaticMesh(Fallback);
	Mesh->SetRelativeScale3D(FVector(Look.Scale));
	if (Tuning->GrayboxMaterial)
	{
		if (UMaterialInstanceDynamic* MID = Mesh->CreateDynamicMaterialInstance(0, Tuning->GrayboxMaterial))
		{
			MID->SetVectorParameterValue(TEXT("Color"), Look.Color);
			MID->SetScalarParameterValue(TEXT("Glow"), Look.Glow);
		}
	}
}

bool AAegisPickup::CanBeCollectedBy(const AAegisPlayerCharacter* Player) const
{
	if (!Player || Player->IsDead())
	{
		return false;
	}
	switch (LootType)
	{
	case EAegisLootType::BioGelSmall:
	case EAegisLootType::BioGelLarge:
		return Player->GetHealth() < Player->GetMaxHealth();
	case EAegisLootType::ArmorShard:
		return Player->GetArmor() < Player->GetMaxArmor();
	case EAegisLootType::AmmoSmall:
	case EAegisLootType::AmmoUniversal:
	{
		const UAegisWeaponInventoryComponent* Inv = Player->GetWeaponInventory();
		if (!Inv)
		{
			return false;
		}
		for (EAegisAmmoPool Pool : { EAegisAmmoPool::Kinetic, EAegisAmmoPool::Energy })
		{
			if (Inv->GetReserve(Pool) < Inv->GetReserveCap(Pool))
			{
				return true;
			}
		}
		return false;
	}
	default:
		return true;
	}
}

bool AAegisPickup::Collect(AAegisPlayerCharacter* Player)
{
	if (!Tuning || IsActorBeingDestroyed() || !CanBeCollectedBy(Player))
	{
		return false;
	}

	switch (LootType)
	{
	case EAegisLootType::BioGelSmall:   Player->Heal(Tuning->BioGelSmallHealth * UAegisModSubsystem::GetArmorStatsFor(this).BioGelMultiplier); break;
	case EAegisLootType::BioGelLarge:   Player->Heal(Tuning->BioGelLargeHealth * UAegisModSubsystem::GetArmorStatsFor(this).BioGelMultiplier); break;
	case EAegisLootType::ArmorShard:    Player->AddArmor(Tuning->ArmorShardArmor); break;
	case EAegisLootType::AmmoSmall:     Player->GetWeaponInventory()->AddUniversalAmmo(Tuning->SmallAmmo); break;
	case EAegisLootType::AmmoUniversal: Player->GetWeaponInventory()->AddUniversalAmmo(Tuning->UniversalMagAmmo); break;
	case EAegisLootType::NanoFragment:
	case EAegisLootType::BioPolymerFragment:
		if (UAegisEconomySubsystem* Economy = UAegisEconomySubsystem::Get(this))
		{
			Economy->AddFragment(LootType == EAegisLootType::NanoFragment ? EAegisResourceType::NanoAlloy : EAegisResourceType::BioPolymer);
		}
		break;
	}

	if (UAegisLootSubsystem* Loot = GetWorld()->GetSubsystem<UAegisLootSubsystem>())
	{
		Loot->NotifyCollected(this);
	}
	Destroy();
	return true;
}

void AAegisPickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Age += DeltaSeconds;
	if (bModel && Tuning)
	{
		// Float and turn (Not in GDD: readability).
		Mesh->SetRelativeLocation(FVector(0.f, 0.f, FMath::Sin(Age * Tuning->BobSpeed + Phase) * Tuning->BobHeight));
		AddActorLocalRotation(FRotator(0.f, Tuning->SpinSpeed * DeltaSeconds, 0.f));
	}

	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AAegisPlayerCharacter* Player = PC ? Cast<AAegisPlayerCharacter>(PC->GetPawn()) : nullptr;
	if (!Tuning || !Player || !CanBeCollectedBy(Player))
	{
		bPulled = false;
		return;
	}

	const FVector Target = Player->GetActorLocation();
	const FVector ToPlayer = Target - GetActorLocation();
	const float Dist = ToPlayer.Size();
	if (Dist <= Tuning->CollectRadius)
	{
		Collect(Player);
		return;
	}

	bPulled = Dist <= Tuning->MagnetRadius;
	if (bPulled)
	{
		const float Step = FMath::Min(Dist, Tuning->MagnetSpeed * DeltaSeconds);
		SetActorLocation(GetActorLocation() + ToPlayer / Dist * Step);
	}
}
