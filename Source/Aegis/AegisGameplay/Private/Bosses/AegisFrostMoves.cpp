// GDD §21.8 Warden Frost (see header)

#include "Bosses/AegisFrostMoves.h"
#include "AegisGameplayTags.h"
#include "AegisPlayerCharacter.h"
#include "Combat/AegisPlayerFreezeComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Enemies/AegisBossComponent.h"
#include "Enemies/AegisEnemyBase.h"
#include "Environment/AegisBreakableProp.h"
#include "Environment/AegisPuffFX.h"
#include "Environment/AegisShockwaveFX.h"
#include "Materials/MaterialInstanceDynamic.h"

// ---------------------------------------------------------------- ice

void UAegisIceField::Setup(const TArray<TObjectPtr<UStaticMesh>>& Meshes, UMaterialInterface* Material)
{
	for (UStaticMesh* M : Meshes)
	{
		if (!M) { continue; }
		UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(GetOwner());
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(M);
		if (Material) { C->SetMaterial(0, Material); }
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetUsingAbsoluteLocation(true); C->SetUsingAbsoluteRotation(true); C->SetUsingAbsoluteScale(true);
		C->SetupAttachment(this);
		C->RegisterComponent();
		C->SetWorldTransform(FTransform::Identity);
		Comps.Add(C);
	}
}

void UAegisIceField::Add(const FVector& At, float Height, float Width, const FVector& Lean, float Hold)
{
	if (Comps.Num() == 0) { return; }
	FCrystal C;
	C.At = At - FVector(0, 0, 6);
	C.Q = FRotationMatrix::MakeFromZX((FVector::UpVector + Lean).GetSafeNormal(), FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector()).ToQuat();
	C.Height = Height; C.Width = Width; C.Hold = Hold; C.Age = 0.f;
	C.Mesh = FMath::RandRange(0, Comps.Num() - 1);
	C.Slot = Comps[C.Mesh]->AddInstance(FTransform(C.Q, C.At, FVector(0.01f)), true);
	Crystals.Add(C);
}

void UAegisIceField::Update(float Dt)
{
	for (FCrystal& C : Crystals)
	{
		C.Age += Dt;
		if (C.Age > C.Hold + 1.2f) { continue; }
		// Shoots up a little too far, settles, and sinks away in the end.
		const float U = FMath::Clamp(C.Age / 0.13f, 0.f, 1.f);
		const float Up = U < 1.f ? U * 1.12f : 1.f + 0.12f * FMath::Exp(-(C.Age - 0.13f) * 14.f);
		const float Out = 1.f - FMath::SmoothStep(C.Hold, C.Hold + 1.1f, C.Age);
		const float H = FMath::Max(0.001f, Up * Out), W = FMath::Max(0.001f, FMath::Min(1.f, 0.35f + 0.65f * U) * (0.4f + 0.6f * Out));
		Comps[C.Mesh]->UpdateInstanceTransform(C.Slot, FTransform(C.Q, C.At, FVector(C.Width * W, C.Width * W, C.Height * H) / 100.f), true, false, true);
	}
	for (UInstancedStaticMeshComponent* C : Comps) { C->MarkRenderStateDirty(); }
}

// ---------------------------------------------------------------- the wave

void AAegisFrostWave::Begin()
{
	const UAegisFrostMoveData* Q = D();
	Ice = NewObject<UAegisIceField>(this);
	Ice->SetupAttachment(RootComponent);
	Ice->RegisterComponent();
	if (Q) { Ice->Setup(Q->Crystals, Q->CrystalMaterial); Sound(Q->ChargeSound, Boss()->GetActorLocation()); }
	Body(TEXT("Wave"), Attack.Telegraph + 0.85f);
}

void AAegisFrostWave::Abort()
{
	Super::Abort();
	if (!bGo) { SetLifeSpan(0.2f); } else { bPassed = true; }
}

void AAegisFrostWave::Step(float Dt)
{
	const UAegisFrostMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	AAegisPuffFX* FX = Puffs();
	if (!Q || !P) { bBusy = false; return; }
	Ice->Update(Dt);
	if (!bGo)
	{
		if (!Boss()) { return; }
		// The cold is pulled in from all around him: mist runs over the floor to his feet.
		if (Clock < Attack.Telegraph - 0.25f) { Face(P->GetActorLocation(), Dt, 200.f); }
		const FVector Feet = Boss()->GetActorLocation() - FVector(0, 0, Boss()->GetSimpleCollisionHalfHeight());
		if (FX && FMath::Fmod(Clock, 0.05f) < Dt)
		{
			const FVector R = FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector();
			for (int32 i = 0; i < 3; ++i)
			{
				const FVector W = FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector();
				FAegisPuff M; M.P = Feet + W * FMath::FRandRange(380.f, 640.f) + FVector(0, 0, 18); M.V = -W * 900.f + FVector(0, 0, 25); M.Size0 = 120.f; M.Size1 = 50.f; M.Life = 0.55f; M.Drag = 0.2f; M.Opacity = 0.13f; M.Color = Q->MistColor;
				FX->Puff(M);
				FX->Sparks(Feet + W * 420.f + FVector(0, 0, FMath::FRandRange(20.f, 260.f)), -W, 1, 900.f, 8.f, FLinearColor(1.0f, 2.2f, 3.4f), 14.f, 0.42f);
			}
			FX->Sparks(Boss()->GetActorLocation() + FVector(0, 0, 90) + R * 60.f, FVector::UpVector, 1, 260.f, 60.f, FLinearColor(1.2f, 2.6f, 4.f), 16.f, 0.5f);
		}
		if (Clock < Attack.Telegraph) { return; }
		bGo = true;
		Dir = Boss()->GetActorForwardVector().GetSafeNormal2D();
		Origin = Floor(Boss()->GetActorLocation());
		Front = NextRow = 130.f;
		Sound(Q->WaveSound, Origin);
		Sound(Q->SlamSound, Origin, 0.8f);
		Shake(Origin, 3.4f);
		if (FX) { FX->Burst(Origin + Dir * 150.f, 14, 120.f, 900.f, 160.f, 90.f, 380.f, 1.3f, Q->MistColor, 0.22f); }
		return;
	}
	if (Front < Attack.Range)
	{
		const float Was = Front;
		Front += Attack.Speed * Dt;
		const float Half = FMath::DegreesToRadians(Q->WaveHalfAngle);
		while (NextRow < FMath::Min(Front, Attack.Range))
		{
			// One row of the wall: crystals lean forward, higher in the middle, with gaps.
			const int32 N = FMath::Clamp(FMath::RoundToInt(NextRow * 2.f * Half / 105.f), 3, 26);
			const float Fade = 1.f - 0.35f * NextRow / Attack.Range;
			for (int32 i = 0; i < N; ++i)
			{
				const float A = FMath::Lerp(-Half, Half, (i + FMath::FRandRange(0.2f, 0.8f)) / N);
				const FVector Out = Dir.RotateAngleAxisRad(A, FVector::UpVector);
				const FVector At = Origin + Out * (NextRow + FMath::FRandRange(-45.f, 45.f));
				const float H = FMath::FRandRange(55.f, 150.f) * Fade * (1.f - 0.35f * FMath::Square(A / Half));
				if (FMath::FRand() < 0.82f) { Ice->Add(Floor(At, 160.f, 260.f), H, H * FMath::FRandRange(0.42f, 0.62f), Out * FMath::FRandRange(0.25f, 0.65f), 0.45f + 1.5f * FMath::FRand() * FMath::FRand()); }
				if (FX && i % 2 == 0)
				{
					FAegisPuff M; M.P = At + FVector(0, 0, 40); M.V = Out * Attack.Speed * 0.55f + FVector(0, 0, FMath::FRandRange(40.f, 170.f)); M.Size0 = 110.f; M.Size1 = 280.f; M.Life = 0.8f; M.Drag = 2.4f; M.Opacity = 0.17f * Fade; M.Color = Q->MistColor;
					FX->Puff(M);
					if (i % 4 == 0) { FX->Chunks(At, 1, 40.f, 180.f, 380.f, 0.05f, 0.14f, 1.8f, Out * 300.f); }
				}
			}
			NextRow += 95.f;
		}
		const FVector To = P->GetActorLocation() - Origin;
		const float R = To.Size2D(), Off = FMath::Acos(FMath::Clamp((float)FVector::DotProduct(To.GetSafeNormal2D(), Dir), -1.f, 1.f));
		if (!bPassed && R > Was - 70.f && R < Front + 70.f && Off < Half + 0.03f)
		{
			const float Over = P->GetActorLocation().Z - P->GetSimpleCollisionHalfHeight() - Floor(FVector(P->GetActorLocation().X, P->GetActorLocation().Y, Origin.Z)).Z;
			if (Over < Q->WaveHeight)
			{
				bPassed = true;
				if (Hurt(Attack.Damage, FVector::ZeroVector, AegisTags::Damage_Type_Cryo)) { bFroze = UAegisPlayerFreezeComponent::FreezePlayer(P, Boss()); }
			}
		}
		AAegisBreakableProp::DamageInRadius(this, Origin + Dir * Front, 160.f, 60.f);
	}
	else if (Ice->Num() && Clock > Attack.Telegraph + Attack.Range / Attack.Speed + 3.4f) { Destroy(); return; }
	if (bBusy && Clock > Attack.Telegraph + 0.75f)
	{
		bBusy = false;
		if (!bFroze && BossComp() && Attack.WeakWindow > 0.f) { BossComp()->OpenWeakWindow(Attack.WeakWindow); }
	}
}

// ---------------------------------------------------------------- the spikes

void AAegisFrostSpikes::Begin()
{
	const UAegisFrostMoveData* Q = D();
	Ice = NewObject<UAegisIceField>(this);
	Ice->SetupAttachment(RootComponent);
	Ice->RegisterComponent();
	if (Q) { Ice->Setup(Q->Crystals, Q->CrystalMaterial); }
	Body(TEXT("Spikes"), Attack.Telegraph + 0.95f);
}

void AAegisFrostSpikes::Abort()
{
	Super::Abort();
	if (!bGo) { for (FAegisFloorMark& M : Cracks) { M.Hide(); } SetLifeSpan(0.2f); }
	bHit = true;
}

void AAegisFrostSpikes::Step(float Dt)
{
	const UAegisFrostMoveData* Q = D();
	AAegisPlayerCharacter* P = Player();
	AAegisPuffFX* FX = Puffs();
	if (!Q || !P) { bBusy = false; return; }
	Ice->Update(Dt);
	const float Fist = 0.45f;   // his fist hits the floor: the cracks start
	if (!bGo)
	{
		if (!Boss()) { return; }
		if (Clock < Fist) { Face(P->GetActorLocation(), Dt, 420.f); return; }
		if (Dirs.Num() == 0)
		{
			Origin = Floor(Boss()->GetActorLocation());
			// Ahead of a running player: one line leads, the others fan out around it.
			const FVector Lead = P->GetActorLocation() + P->GetVelocity() * 0.35f;
			const FVector Mid = (Lead - Origin).GetSafeNormal2D();
			const int32 N = FMath::Max(1, Attack.Count);
			for (int32 i = 0; i < N; ++i)
			{
				const FVector Out = Mid.RotateAngleAxis((i - (N - 1) * 0.5f) * Q->SpikeFan, FVector::UpVector);
				Dirs.Add(Out);
				FAegisFloorMark M = Mark(Origin + Out * (Attack.Range * 0.5f + 60.f), 60.f, Attack.Color, Q->CrackMaterial);
				if (M.Decal) { M.Decal->DecalSize = FVector(220.f, 80.f, Attack.Range * 0.5f); M.Decal->SetWorldRotation(FRotationMatrix::MakeFromXZ(FVector::DownVector, Out).Rotator()); M.Decal->MarkRenderStateDirty(); }
				Cracks.Add(M);
			}
			Sound(Q->SlamSound, Origin);
			Shake(Origin, 2.4f);
			if (FX) { FX->Burst(Origin + Mid * 110.f, 8, 50.f, 420.f, 90.f, 50.f, 200.f, 1.0f, Q->MistColor, 0.22f); FX->Chunks(Origin + Mid * 90.f, 10, 60.f, 260.f, 420.f, 0.06f, 0.2f, 2.5f); }
		}
		for (const FAegisFloorMark& M : Cracks) { M.Set((Clock - Fist) / FMath::Max(0.1f, Attack.Telegraph - Fist)); }
		if (Clock < Attack.Telegraph) { return; }
		bGo = true;
		Run = NextRow = 230.f;   // not on top of himself
	}
	if (Run < Attack.Range)
	{
		Run += Attack.Speed * Dt;
		while (NextRow < FMath::Min(Run, Attack.Range))
		{
			Side = 1 - Side;
			for (int32 k = 0; k < Dirs.Num(); ++k)
			{
				const FVector Across = FVector::CrossProduct(FVector::UpVector, Dirs[k]);
				const FVector At = Floor(Origin + Dirs[k] * NextRow + Across * FMath::FRandRange(-18.f, 18.f), 160.f, 260.f);
				const float H = Q->SpikeHeight * FMath::FRandRange(0.72f, 1.1f);
				Ice->Add(At, H, H * 0.42f, Across * (Side ? 0.22f : -0.22f) + Dirs[k] * 0.18f, 1.5f);
				for (int32 s = 0; s < 2; ++s) { const float h = H * FMath::FRandRange(0.28f, 0.5f); Ice->Add(At + Across * FMath::FRandRange(-60.f, 60.f) + Dirs[k] * FMath::FRandRange(-40.f, 40.f), h, h * 0.55f, Across * FMath::FRandRange(-0.6f, 0.6f), 1.4f); }
				if (FX) { FX->Burst(At, 1, 30.f, 120.f, 260.f, 60.f, 200.f, 0.8f, Q->MistColor, 0.24f); FX->Chunks(At, 2, 40.f, 170.f, 520.f, 0.05f, 0.17f, 2.f); }
				if (k == Dirs.Num() / 2 && FMath::Fmod(NextRow, 330.f) < 110.f) { Sound(Q->SpikeSound, At, 0.8f); Shake(At, 1.6f, 1400.f); }
				const FVector To = P->GetActorLocation() - At;
				if (!bHit && To.Size2D() < Attack.Radius && FeetOver(At.Z) < Q->SpikeHeight * 0.75f && FeetOver(At.Z) > -120.f)
				{
					bHit = true;
					Hurt(Attack.Damage, Dirs[k] * 220.f + FVector(0, 0, 640.f), AegisTags::Damage_Type_Cryo);
				}
			}
			NextRow += 110.f;
		}
	}
	else { for (FAegisFloorMark& M : Cracks) { M.Hide(); } }
	if (bBusy && Clock > Attack.Telegraph + 0.6f) { bBusy = false; if (!bHit && BossComp() && Attack.WeakWindow > 0.f) { BossComp()->OpenWeakWindow(Attack.WeakWindow); } }
	if (Clock > Attack.Telegraph + Attack.Range / Attack.Speed + 3.2f) { Destroy(); }
}
