// GDD §4.10 Weapon system (general)

#include "Weapons/AegisWeaponInventoryComponent.h"
#include "Weapons/AegisWeaponBase.h"
#include "Data/AegisWeaponRules.h"
#include "AegisGameplay.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

UAegisWeaponInventoryComponent::UAegisWeaponInventoryComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	WeaponClass = AAegisWeaponBase::StaticClass();
}

void UAegisWeaponInventoryComponent::BeginPlay()
{
	Super::BeginPlay();

	Reserve.Add(EAegisAmmoPool::Kinetic, 0);
	Reserve.Add(EAegisAmmoPool::Energy, 0);

	if (!Rules)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: weapon Rules are not set, defaults from UAegisWeaponRules are used."), *GetNameSafe(GetOwner()));
	}

	for (const UAegisWeaponData* WeaponData : StartingWeapons)
	{
		AddWeapon(WeaponData);
	}
	for (const UAegisWeaponData* WeaponData : (Rules ? Rules.Get() : GetDefault<UAegisWeaponRules>())->Sidearms)
	{
		if (AAegisWeaponBase* Weapon = WeaponData ? SpawnWeapon(WeaponData) : nullptr) { SidearmWeapons.Add(Weapon); }
	}
	if (CurrentIndex == INDEX_NONE && SidearmWeapons.Num() > 0) { EquipSlot(SidearmSlot); }
}

void UAegisWeaponInventoryComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (const TArray<TObjectPtr<AAegisWeaponBase>>* List : { &Weapons, &SidearmWeapons })
	{
		for (AAegisWeaponBase* Weapon : *List)
		{
			if (IsValid(Weapon)) { Weapon->Destroy(); }
		}
	}
	Weapons.Reset();
	SidearmWeapons.Reset();
	Super::EndPlay(EndPlayReason);
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::SpawnWeapon(const UAegisWeaponData* WeaponData)
{
	AActor* OwnerActor = GetOwner();
	FActorSpawnParameters SpawnParams;
	SpawnParams.Owner = OwnerActor;
	SpawnParams.Instigator = Cast<APawn>(OwnerActor);
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;

	UClass* ClassToSpawn = WeaponClass ? WeaponClass.Get() : AAegisWeaponBase::StaticClass();
	AAegisWeaponBase* Weapon = GetWorld()->SpawnActor<AAegisWeaponBase>(ClassToSpawn, OwnerActor->GetActorTransform(), SpawnParams);
	if (Weapon)
	{
		Weapon->AttachToActor(OwnerActor, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Weapon->InitWeapon(WeaponData, this);
		Weapon->SetEquipped(false);
	}
	return Weapon;
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::GetAmmoWeapon() const
{
	return CurrentIndex >= SidearmSlot && Weapons.IsValidIndex(LastMainIndex) ? Weapons[LastMainIndex].Get() : GetCurrentWeapon();
}

int32 UAegisWeaponInventoryComponent::KeyToSlot(int32 Key) const
{
	const int32 Side = SidearmWeapons.Num();
	if (Key <= 1) { return Key - 1; }
	return Key <= 1 + Side ? SidearmSlot + Key - 2 : Key - 1 - Side;
}

int32 UAegisWeaponInventoryComponent::SlotToKey(int32 SlotIndex) const
{
	if (SlotIndex >= SidearmSlot) { return SlotIndex - SidearmSlot + 2; }
	return SlotIndex <= 0 ? SlotIndex + 1 : SlotIndex + 1 + SidearmWeapons.Num();
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::AddWeapon(const UAegisWeaponData* WeaponData)
{
	if (!WeaponData)
	{
		return nullptr;
	}

	for (AAegisWeaponBase* Weapon : Weapons)
	{
		if (Weapon && Weapon->GetWeaponData() == WeaponData)
		{
			return Weapon;
		}
	}

	const UAegisWeaponRules* R = Rules ? Rules.Get() : GetDefault<UAegisWeaponRules>();
	if (Weapons.Num() >= R->MaxWeapons)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("AddWeapon %s: all %d slots are full."), *WeaponData->WeaponId.ToString(), R->MaxWeapons);
		return nullptr;
	}

	AAegisWeaponBase* Weapon = SpawnWeapon(WeaponData);
	if (!Weapon)
	{
		return nullptr;
	}
	Weapons.Add(Weapon);

	// A new weapon comes with a full magazine and its reserve.
	AddAmmo(WeaponData->AmmoPool, WeaponData->ReserveMax);

	UE_LOG(LogAegisGameplay, Log, TEXT("Weapon %s in slot %d (mag %d, pool %d/%d)"), *WeaponData->WeaponId.ToString(), Weapons.Num(),
		Weapon->GetAmmoInMagazine(), GetReserve(WeaponData->AmmoPool), GetReserveCap(WeaponData->AmmoPool));

	// The first real weapon goes into the hands, also over the pistol.
	if (CurrentIndex == INDEX_NONE || (CurrentIndex >= SidearmSlot && Weapons.Num() == 1))
	{
		EquipSlot(Weapons.Num() - 1);
	}
	return Weapon;
}

void UAegisWeaponInventoryComponent::GiveAllWeapons()
{
	for (const UAegisWeaponData* WeaponData : AllWeapons)
	{
		AddWeapon(WeaponData);
	}
	for (const EAegisAmmoPool Pool : { EAegisAmmoPool::Kinetic, EAegisAmmoPool::Energy })
	{
		AddAmmo(Pool, GetReserveCap(Pool));
	}
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::AddWeaponById(FName WeaponId)
{
	for (const UAegisWeaponData* WeaponData : AllWeapons)
	{
		if (WeaponData && WeaponData->WeaponId == WeaponId) { return AddWeapon(WeaponData); }
	}
	return nullptr;
}

TArray<FName> UAegisWeaponInventoryComponent::GetWeaponIds() const
{
	TArray<FName> Out;
	for (const AAegisWeaponBase* W : Weapons)
	{
		if (W && W->GetWeaponData()) { Out.Add(W->GetWeaponData()->WeaponId); }
	}
	return Out;
}

void UAegisWeaponInventoryComponent::SetReserve(EAegisAmmoPool Pool, int32 Amount)
{
	Reserve.FindOrAdd(Pool) = FMath::Clamp(Amount, 0, GetReserveCap(Pool));
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::GetCurrentWeapon() const
{
	return GetWeaponInSlot(CurrentIndex);
}

AAegisWeaponBase* UAegisWeaponInventoryComponent::GetWeaponInSlot(int32 SlotIndex) const
{
	if (SlotIndex >= SidearmSlot)
	{
		return SidearmWeapons.IsValidIndex(SlotIndex - SidearmSlot) ? SidearmWeapons[SlotIndex - SidearmSlot].Get() : nullptr;
	}
	return Weapons.IsValidIndex(SlotIndex) ? Weapons[SlotIndex].Get() : nullptr;
}

bool UAegisWeaponInventoryComponent::EquipSlot(int32 SlotIndex)
{
	if (!GetWeaponInSlot(SlotIndex))
	{
		return false;
	}
	if (bSwitching ? SlotIndex == PendingIndex : SlotIndex == CurrentIndex)
	{
		return false;
	}

	if (AAegisWeaponBase* Current = GetCurrentWeapon())
	{
		Current->SetEquipped(false, /*bKeepVisible*/ true);   // the hands lower it, FinishSwitch takes it away
	}

	PendingIndex = SlotIndex;

	// The very first weapon is in hand at once; every later switch takes SwitchTime.
	if (CurrentIndex == INDEX_NONE)
	{
		FinishSwitch();
		return true;
	}

	const UAegisWeaponRules* R = Rules ? Rules.Get() : GetDefault<UAegisWeaponRules>();
	bSwitching = true;
	SwitchEndTime = LocalTime + R->SwitchTime;
	return true;
}

void UAegisWeaponInventoryComponent::FinishSwitch()
{
	bSwitching = false;
	if (AAegisWeaponBase* Old = GetCurrentWeapon()) { Old->SetEquipped(false); }
	CurrentIndex = PendingIndex;
	PendingIndex = INDEX_NONE;
	if (Weapons.IsValidIndex(CurrentIndex)) { LastMainIndex = CurrentIndex; }

	AAegisWeaponBase* Weapon = GetCurrentWeapon();
	if (Weapon)
	{
		Weapon->SetEquipped(true);
	}
	OnWeaponEquipped.Broadcast(Weapon, CurrentIndex);
}

void UAegisWeaponInventoryComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	LocalTime += DeltaTime;
	if (bSwitching && LocalTime >= SwitchEndTime)
	{
		FinishSwitch();
	}
}

void UAegisWeaponInventoryComponent::StartFire()
{
	bFireHeld = true;
	if (AAegisWeaponBase* Weapon = GetCurrentWeapon(); Weapon && !bSwitching)
	{
		Weapon->StartFire();
	}
}

void UAegisWeaponInventoryComponent::StopFire()
{
	bFireHeld = false;
	if (AAegisWeaponBase* Weapon = GetCurrentWeapon())
	{
		Weapon->StopFire();
	}
}

void UAegisWeaponInventoryComponent::Reload()
{
	if (AAegisWeaponBase* Weapon = GetCurrentWeapon(); Weapon && !bSwitching)
	{
		Weapon->StartReload();
	}
}

void UAegisWeaponInventoryComponent::AltFirePressed()
{
	if (AAegisWeaponBase* Weapon = GetCurrentWeapon(); Weapon && !bSwitching)
	{
		Weapon->AltFirePressed();
	}
}

void UAegisWeaponInventoryComponent::AltFireReleased()
{
	if (AAegisWeaponBase* Weapon = GetCurrentWeapon())
	{
		Weapon->AltFireReleased();
	}
}

int32 UAegisWeaponInventoryComponent::GetReserve(EAegisAmmoPool Pool) const
{
	const int32* Found = Reserve.Find(Pool);
	return Found ? *Found : 0;
}

int32 UAegisWeaponInventoryComponent::GetReserveCap(EAegisAmmoPool Pool) const
{
	int32 Cap = 0;
	for (const AAegisWeaponBase* Weapon : Weapons)
	{
		const UAegisWeaponData* WeaponData = Weapon ? Weapon->GetWeaponData() : nullptr;
		if (WeaponData && WeaponData->AmmoPool == Pool)
		{
			Cap = FMath::Max(Cap, WeaponData->ReserveMax);
		}
	}
	return Cap;
}

int32 UAegisWeaponInventoryComponent::AddAmmo(EAegisAmmoPool Pool, int32 Amount)
{
	int32& Current = Reserve.FindOrAdd(Pool);
	const int32 Added = FMath::Clamp(GetReserveCap(Pool) - Current, 0, FMath::Max(0, Amount));
	Current += Added;
	return Added;
}

void UAegisWeaponInventoryComponent::AddUniversalAmmo(int32 Amount)
{
	const UAegisWeaponRules* R = Rules ? Rules.Get() : GetDefault<UAegisWeaponRules>();
	const AAegisWeaponBase* Weapon = GetAmmoWeapon();
	const EAegisAmmoPool HeldPool = (Weapon && Weapon->GetWeaponData()) ? Weapon->GetWeaponData()->AmmoPool : EAegisAmmoPool::Kinetic;
	const EAegisAmmoPool OtherPool = HeldPool == EAegisAmmoPool::Kinetic ? EAegisAmmoPool::Energy : EAegisAmmoPool::Kinetic;

	const int32 HeldShare = FMath::RoundToInt32(Amount * R->UniversalAmmoHeldPoolShare);
	AddAmmo(HeldPool, HeldShare);
	AddAmmo(OtherPool, Amount - HeldShare);
}

int32 UAegisWeaponInventoryComponent::ConsumeReserve(EAegisAmmoPool Pool, int32 Amount)
{
	int32& Current = Reserve.FindOrAdd(Pool);
	const int32 Taken = FMath::Clamp(Amount, 0, Current);
	Current -= Taken;
	return Taken;
}

void UAegisWeaponInventoryComponent::HandleOutOfAmmo(AAegisWeaponBase* Weapon)
{
	OnDryFire.Broadcast(Weapon);

	// Next slot (wrapping) whose weapon still has ammo.
	const int32 From = Weapons.IsValidIndex(CurrentIndex) ? CurrentIndex : 0;
	for (int32 Step = 1; Step < Weapons.Num(); ++Step)
	{
		const int32 Index = (From + Step) % Weapons.Num();
		if (Weapons[Index] && Weapons[Index]->HasAnyAmmo())
		{
			EquipSlot(Index);
			return;
		}
	}
	// Everything is empty: the pistol (it has always got a magazine).
	for (int32 i = 0; i < SidearmWeapons.Num(); ++i)
	{
		if (SidearmWeapons[i] && SidearmWeapons[i] != Weapon && SidearmWeapons[i]->GetWeaponData()->bInfiniteReserve)
		{
			EquipSlot(SidearmSlot + i);
			return;
		}
	}
}

float UAegisWeaponInventoryComponent::GetCurrentAmmoFraction() const
{
	const AAegisWeaponBase* Weapon = GetAmmoWeapon();
	const UAegisWeaponData* WeaponData = Weapon ? Weapon->GetWeaponData() : nullptr;
	if (!WeaponData)
	{
		return 1.f;
	}
	if (WeaponData->bInfiniteReserve || WeaponData->Kind == EAegisWeaponKind::Melee) { return 1.f; }
	const float Max = static_cast<float>(WeaponData->MagazineSize + GetReserveCap(WeaponData->AmmoPool));
	return Max > 0.f ? (Weapon->GetAmmoInMagazine() + GetReserve(WeaponData->AmmoPool)) / Max : 1.f;
}
