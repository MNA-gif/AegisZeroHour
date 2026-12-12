// GDD §4.7 / §4.4 pickups

#include "Loot/AegisPickup.h"
#include "Data/AegisModStore.h"
#include "Economy/AegisEconomySubsystem.h"
#include "Loot/AegisLootSubsystem.h"
#include "AegisPlayerCharacter.h"
#include "AegisGameplayTags.h"
#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AAegisPickup::AAegisPickup()
{
	PrimaryActorTick.bCanEverTick = true;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // collected by distance, never blocks anything
	Mesh->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sphere.Succeeded())
	{
		Mesh->SetStaticMesh(Sphere.Object);
	}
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
	Mesh->SetWorldScale3D(FVector(Look.Scale));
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
