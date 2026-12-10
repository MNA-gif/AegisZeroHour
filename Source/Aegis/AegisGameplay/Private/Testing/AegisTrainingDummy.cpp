// Not in GDD: weapon test target (M0 step 5), damage through GDD §4.4

#include "Testing/AegisTrainingDummy.h"
#include "GAS/AegisAttributeSet_Vitals.h"
#include "Data/AegisVitalsTuning.h"
#include "AegisGameplay.h"
#include "AbilitySystemComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "TimerManager.h"
#include "UObject/ConstructorHelpers.h"

AAegisTrainingDummy::AAegisTrainingDummy()
{
	PrimaryActorTick.bCanEverTick = false;

	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));

	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));

	// Basic shapes are 100 cm and centred: body 0..150 cm, head 150..190 cm.
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(RootComponent);
	Body->SetStaticMesh(CylinderMesh.Object);
	Body->SetRelativeLocation(FVector(0.f, 0.f, 75.f));
	Body->SetRelativeScale3D(FVector(0.6f, 0.6f, 1.5f));
	Body->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);

	Head = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Head"));
	Head->SetupAttachment(RootComponent);
	Head->SetStaticMesh(SphereMesh.Object);
	Head->SetRelativeLocation(FVector(0.f, 0.f, 170.f));
	Head->SetRelativeScale3D(FVector(0.4f));
	Head->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Head->ComponentTags.Add(TEXT("Head"));

	AbilitySystem = CreateDefaultSubobject<UAbilitySystemComponent>(TEXT("AbilitySystem"));
	VitalsSet = CreateDefaultSubobject<UAegisAttributeSet_Vitals>(TEXT("VitalsSet"));
}

void AAegisTrainingDummy::BeginPlay()
{
	Super::BeginPlay();
	AbilitySystem->InitAbilityActorInfo(this, this);
	ResetVitals();
}

void AAegisTrainingDummy::ResetVitals()
{
	if (!VitalsTuning)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("%s: VitalsTuning is not set."), *GetName());
		return;
	}
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxHealthAttribute(), VitalsTuning->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetMaxArmorAttribute(), VitalsTuning->MaxArmor);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetHealthAttribute(), VitalsTuning->MaxHealth);
	AbilitySystem->SetNumericAttributeBase(UAegisAttributeSet_Vitals::GetArmorAttribute(), VitalsTuning->MaxArmor);
}

float AAegisTrainingDummy::GetHealth() const
{
	return AbilitySystem ? AbilitySystem->GetNumericAttribute(UAegisAttributeSet_Vitals::GetHealthAttribute()) : 0.f;
}

void AAegisTrainingDummy::ClearStats()
{
	TotalDamage = 0.f;
	LastDamage = 0.f;
	HitCount = 0;
}

void AAegisTrainingDummy::HandleDamageResult(const FAegisDamageResult& Result)
{
	LastDamage = Result.IncomingDamage;
	TotalDamage += Result.IncomingDamage;
	++HitCount;
	OnDamaged.Broadcast(Result);

	if (Result.bKilled && !GetWorldTimerManager().IsTimerActive(ResetTimer))
	{
		GetWorldTimerManager().SetTimer(ResetTimer, this, &AAegisTrainingDummy::ResetVitals, FMath::Max(ResetDelay, 0.01f), false);
	}
}
