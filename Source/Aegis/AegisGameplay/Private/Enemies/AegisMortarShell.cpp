// GDD §5.3 Mortar / Death blast · AAegisMortarShell

#include "Enemies/AegisMortarShell.h"
#include "Environment/AegisBreakableProp.h"
#include "GAS/AegisDamageLibrary.h"
#include "AegisPlayerCharacter.h"
#include "Enemies/AegisEnemyBase.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisCombatTuning.h"
#include "Data/AegisTelegraphFXSettings.h"
#include "AegisGameplay.h"
#include "Components/DecalComponent.h"
#include "Components/AudioComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "Data/AegisExplosiveData.h"
#include "Data/AegisFireData.h"
#include "Environment/AegisFireballFX.h"
#include "Environment/AegisFireFX.h"

AAegisMortarShell::AAegisMortarShell()
{
	PrimaryActorTick.bCanEverTick = true;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	// projects straight down (decal X axis = projection direction)
	Warning = CreateDefaultSubobject<UDecalComponent>(TEXT("Warning"));
	Warning->SetupAttachment(Root);
	Warning->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
	Warning->SetVisibility(false);
}

void AAegisMortarShell::Init(AActor* InSource, const FVector& Where, float InDelay, float InRadius, float InDamage, FGameplayTag InDamageType, const FLinearColor& Color, bool bInLeavesFire)
{
	Source = InSource;
	Delay = FMath::Max(0.05f, InDelay);
	Radius = InRadius;
	Damage = InDamage;
	DamageType = InDamageType;
	Tint = Color;
	bLeavesFire = bInLeavesFire;
	SetActorLocation(Where);
	if (const AAegisEnemyBase* Src = Cast<AAegisEnemyBase>(InSource))
	{
		if (const UAegisCombatTuning* T = Src->GetCombatTuning()) { FX = T->TelegraphFX; }
	}
	if (!FX || !FX->DecalMaterial)
	{
		UE_LOG(LogAegisGameplay, Warning, TEXT("Mortar shell from %s: no TelegraphFX / decal material in the combat tuning, no ground warning"), *GetNameSafe(InSource));
		return;
	}
	Warning->DecalSize = FVector(FX->DecalDepth, Radius, Radius);
	Warning->SetDecalMaterial(FX->DecalMaterial);
	WarningMat = Warning->CreateDynamicMaterialInstance();
	if (WarningMat)
	{
		WarningMat->SetVectorParameterValue(TEXT("Color"), Color);
		WarningMat->SetScalarParameterValue(TEXT("Glow"), FX->Glow);
		WarningMat->SetScalarParameterValue(TEXT("Progress"), 0.f);
		WarningMat->SetScalarParameterValue(TEXT("Blink"), 0.f);
	}
	Warning->MarkRenderStateDirty();
	Warning->SetVisibility(true);
}

bool AAegisMortarShell::IsWarningVisible() const
{
	return Warning && Warning->IsVisible() && WarningMat != nullptr;
}

int32 AAegisMortarShell::GetFireCount() const
{
	int32 N = 0;
	for (const UNiagaraComponent* F : Fires) { if (F && F->IsActive()) { ++N; } }
	if (OwnFire.IsValid()) { N += OwnFire->GetFlameCount(); }
	return N;
}

void AAegisMortarShell::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bExploded) { return; }
	Age += Dt;
	if (WarningMat && FX)
	{
		WarningMat->SetScalarParameterValue(TEXT("Progress"), FMath::Clamp(Age / Delay, 0.f, 1.f));
		const float Left = Delay - Age;
		const float Blink = (Left <= FX->BlinkSeconds) ? (FMath::Sin(Age * FX->BlinkRate * UE_TWO_PI) > 0.f ? 1.f : 0.f) : 0.f;
		WarningMat->SetScalarParameterValue(TEXT("Blink"), Blink);
	}
	if (Age >= Delay) { Explode(); }
}

void AAegisMortarShell::Explode()
{
	bExploded = true;
	AAegisBreakableProp::DamageInRadius(this, GetActorLocation(), Radius, Damage, true);
	if (const AAegisEnemyBase* Src = Cast<AAegisEnemyBase>(Source.Get())) { UAegisSubtitleSubsystem::CaptionSound(this, Src->GetCombatTuning(), TEXT("Explosion")); }
	if (const AAegisPlayerCharacter* P = Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
	{
		const FVector D = P->GetActorLocation() - GetActorLocation();
		if (FVector(D.X, D.Y, 0.f).Size() <= Radius && FMath::Abs(D.Z) <= 250.f)
		{
			bHitPlayer = UAegisDamageLibrary::ApplyDamage(Source.IsValid() ? Source.Get() : this, const_cast<AAegisPlayerCharacter*>(P), Damage, DamageType);
		}
	}
	Warning->SetVisibility(false);
	float Life = 0.5f;
	if (FX)
	{
		if (FX->BlastSystem)
		{
			if (UNiagaraComponent* B = UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, FX->BlastSystem, GetActorLocation(), FRotator::ZeroRotator, FVector::OneVector, true, false))
			{
				B->SetVariableFloat(TEXT("User.FlameDistance"), Radius * FX->BlastSizePerRadius);
				B->SetVariableFloat(TEXT("User.BurnDuration"), FX->BlastSeconds);
				const float Grey = Tint.GetLuminance();
				const FLinearColor Sat = FLinearColor(FMath::Max(0.f, Grey + (Tint.R - Grey) * FX->BlastSaturation), FMath::Max(0.f, Grey + (Tint.G - Grey) * FX->BlastSaturation),
					FMath::Max(0.f, Grey + (Tint.B - Grey) * FX->BlastSaturation), FX->BlastColorAlpha);
				B->SetVariableLinearColor(TEXT("User.FlameColor"), Sat);
				B->Activate(true);
			}
		}
		else if (const UAegisExplosiveData* Own = FX->OwnBlast.LoadSynchronous())
		{
			// Orange attacks burn as fire; other colours (ice, plasma) burn in their own hue (squared: pale colours stay visible as a colour).
			const float Top = FMath::Max3(Tint.R, Tint.G, Tint.B);
			const FLinearColor Hue = Top > 0.f ? Tint * (1.f / Top) : FLinearColor::White;
			const bool bFireLike = Hue.R >= Hue.G && Hue.G >= Hue.B;
			AAegisFireballFX::SpawnFireball(GetWorld(), Own, GetActorLocation() + FVector(0.f, 0.f, 50.f), Radius / FX->OwnBlastRadius,
				bFireLike ? FLinearColor::White : FLinearColor(Hue.R * Hue.R * 0.9f, Hue.G * Hue.G * 0.9f, Hue.B * Hue.B * 0.9f));
		}
		if (FX->BlastSound) { UGameplayStatics::PlaySoundAtLocation(this, FX->BlastSound, GetActorLocation(), FX->BlastVolume); }
		UAegisFireData* OwnLook = (bLeavesFire && !FX->FireSystem) ? FX->OwnFire.LoadSynchronous() : nullptr;
		if (OwnLook)
		{
			const FTransform Xf(FRotator::ZeroRotator, GetActorLocation());
			if (AAegisFireFX* F = GetWorld()->SpawnActorDeferred<AAegisFireFX>(AAegisFireFX::StaticClass(), Xf, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn))
			{
				F->Data = OwnLook;
				F->Radius = Radius * FX->FireSpread;
				F->Seed = FMath::Rand();
				F->FinishSpawning(Xf);
				F->BurnOut(FX->FireSeconds + 1.5f);
				OwnFire = F;
				Life = FX->FireSeconds + 2.5f;
			}
		}
		if (bLeavesFire && FX->FireSystem && FX->FireCount > 0)
		{
			const int32 Ring = FX->FireCount - 1;
			for (int32 i = 0; i < FX->FireCount; ++i)
			{
				FVector Off = FVector::ZeroVector;
				if (i > 0)
				{
					const float Ang = (float(i - 1) / float(FMath::Max(1, Ring))) * UE_TWO_PI + FMath::FRandRange(-0.4f, 0.4f);
					Off = FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * Radius * FX->FireSpread * FMath::FRandRange(0.7f, 1.f);
				}
				if (UNiagaraComponent* F = UNiagaraFunctionLibrary::SpawnSystemAttached(FX->FireSystem, RootComponent, NAME_None, Off, FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f),
					FVector(FX->FireScale), EAttachLocation::KeepRelativeOffset, true, ENCPoolMethod::None, true, true))
				{
					Fires.Add(F);
				}
			}
			if (FX->FireSound)
			{
				FireAudio = UGameplayStatics::SpawnSoundAttached(FX->FireSound, RootComponent, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, FX->FireVolume, 1.f, 0.f, FX->FireAttenuation);
			}
			GetWorldTimerManager().SetTimer(FireTimer, this, &AAegisMortarShell::PutOutFire, FMath::Max(0.1f, FX->FireSeconds), false);
			Life = FX->FireSeconds + 2.5f;   // flames fade after PutOutFire
		}
	}
	UE_LOG(LogAegisGameplay, Log, TEXT("Mortar shell exploded (radius %.0f, hit player %d, fires %d)"), Radius, bHitPlayer ? 1 : 0, Fires.Num());
	SetLifeSpan(Life);
}

void AAegisMortarShell::PutOutFire()
{
	for (UNiagaraComponent* F : Fires) { if (F) { F->Deactivate(); } }
	if (FireAudio) { FireAudio->FadeOut(1.5f, 0.f); }
}
