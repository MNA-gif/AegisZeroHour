// GDD §21.12 Effects · AegisShotFX (see header)

#include "Environment/AegisShotFX.h"
#include "AegisGameplaySettings.h"
#include "Combat/AegisBulletHoleSubsystem.h"
#include "Data/AegisShotFXData.h"
#include "Environment/AegisPuffFX.h"
#include "Components/SceneComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

const FAegisMuzzleLook* UAegisShotFXData::FindMuzzle(FName Id) const
{
	const FAegisMuzzleLook* L = Muzzles.FindByPredicate([Id](const FAegisMuzzleLook& X) { return X.Id == Id; });
	static const FName Enemy(TEXT("Enemy"));
	if (!L && Id != Enemy && Id.ToString().StartsWith(TEXT("Enemy"))) { return FindMuzzle(Enemy); }   // Enemy_<damage type>
	return L ? L : (Muzzles.Num() ? &Muzzles[0] : nullptr);
}

const FAegisSurfaceLook* UAegisShotFXData::FindSurface(FName Name) const
{
	const FAegisSurfaceLook* L = Surfaces.FindByPredicate([Name](const FAegisSurfaceLook& X) { return X.Name == Name; });
	return L ? L : (Surfaces.Num() ? &Surfaces[0] : nullptr);
}

const FAegisBurstLook* UAegisShotFXData::FindBurst(FName Name) const
{
	return Bursts.FindByPredicate([Name](const FAegisBurstLook& X) { return X.Name == Name; });
}

const UAegisShotFXData* AegisShotFX::Data()
{
	return GetDefault<UAegisGameplaySettings>()->ShotFX.LoadSynchronous();
}

AAegisPuffFX* AegisShotFX::Pool(UWorld* World)
{
	const UAegisShotFXData* D = Data();
	AAegisPuffFX* FX = D ? AAegisPuffFX::Get(World, D->Puffs) : nullptr;
	if (FX) { FX->Looks = D; }   // the setting is a soft pointer: without a holder the package drops the looks at every garbage collection
	return FX;
}

int32 AegisShotFX::Muzzle(UWorld* World, FName Id, const FVector& At, const FVector& Dir, USceneComponent* Follow, bool bSuppressed, float Scale)
{
	const UAegisShotFXData* D = Data();
	AAegisPuffFX* FX = Pool(World);
	const FAegisMuzzleLook* L = D ? D->FindMuzzle(Id) : nullptr;
	if (!FX || !L) { return 0; }
	int32 Layers = 0;
	const float K = Scale * (bSuppressed ? D->SuppressedFlash : 1.f);
	// Chrono-Reflex: the player fires at normal speed in a slow world; the flash of the own weapon keeps the player's time.
	const float Own = Follow && Follow->GetOwner() ? FMath::Max(1.f, Follow->GetOwner()->CustomTimeDilation) : 1.f;
	const FTransform Space = Follow ? Follow->GetComponentTransform() : FTransform::Identity;
	auto Add = [&](EAegisGlow Kind, const FVector& P, const FVector& Axis, float Size0, float Size1, float Length, float Life, const FLinearColor& C)
	{
		FAegisGlow G;
		G.Kind = Kind; G.Size0 = Size0; G.Size1 = Size1; G.Length = Length; G.Life = Life / Own; G.Color = C;
		G.Follow = Follow;
		G.P = Follow ? Space.InverseTransformPosition(P) : P;
		G.Axis = Follow ? Space.InverseTransformVectorNoScale(Axis) : Axis;
		FX->Glow(G);
		++Layers;
	};
	const float J = FMath::FRandRange(0.8f, 1.2f);
	const FVector Fwd = At + Dir * L->Size * 0.12f * K;
	Add(EAegisGlow::Star, Fwd, FVector::ZeroVector, L->Size * 0.8f * J * K, L->Size * 1.25f * J * K, 0.f, L->Life * FMath::FRandRange(0.8f, 1.15f), L->Core);
	Add(EAegisGlow::Soft, Fwd, FVector::ZeroVector, L->Size * 2.3f * K, L->Size * 2.7f * K, 0.f, L->Life * 1.5f, L->Flame * 0.075f);
	if (L->Tongue > 0.f)
	{
		Add(EAegisGlow::Tongue, At, Dir, L->Size * 0.75f * K, L->Size * 0.95f * K, L->Tongue * J * K, L->Life, L->Flame);
	}
	// A muzzle brake blows to its sides, slightly forward.
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector Up = FVector::CrossProduct(Dir, Right);
	for (int32 i = 0; i < L->SideJets; ++i)
	{
		const float A = UE_TWO_PI * i / FMath::Max(1, L->SideJets) + FMath::FRandRange(-0.12f, 0.12f);
		const FVector Out = (Right * FMath::Cos(A) + Up * FMath::Sin(A) + Dir * 0.45f).GetSafeNormal();
		Add(EAegisGlow::Tongue, At, Out, L->Size * 0.42f * K, L->Size * 0.5f * K, L->SideJet * FMath::FRandRange(0.75f, 1.2f) * K, L->Life * 0.9f, L->Flame);
	}
	if (L->Arcs > 0.f) { Add(EAegisGlow::Arcs, Fwd, FVector::ZeroVector, L->Arcs * K, L->Arcs * 1.2f * K, 0.f, L->Life * 2.2f, L->Core); }
	if (L->Ring > 0.f) { Add(EAegisGlow::Ring, At + Dir * 6.f, Dir, L->Ring * K, L->Ring * K, 0.f, L->Life * 3.f, L->Flame * 0.5f); }
	if (!bSuppressed && L->Sparks > 0)
	{
		FX->Sparks(At + Dir * 12.f, Dir, FMath::Max(1, FMath::RoundToInt(L->Sparks * FMath::FRandRange(0.5f, 1.3f))), L->SparkSpeed, L->SparkCone, L->Flame, 16.f, 0.22f);
		++Layers;
	}
	const float SmokeK = bSuppressed ? D->SuppressedSmoke : 1.f;
	for (int32 i = 0; i < L->Smoke; ++i)
	{
		FAegisPuff P;
		P.P = At + Dir * (8.f + 10.f * i);
		P.V = Dir * FMath::FRandRange(90.f, 260.f) + FMath::VRand() * 26.f;
		P.Size0 = L->SmokeSize * 0.4f * Scale; P.Size1 = L->SmokeSize * FMath::FRandRange(1.f, 1.6f) * Scale;
		P.Life = FMath::FRandRange(0.35f, 0.7f); P.Drag = 4.f; P.Lift = 70.f;
		P.Opacity = L->SmokeOpacity * SmokeK; P.Color = L->SmokeColor; P.Delay = 0.012f * i;
		FX->Puff(P);
		++Layers;
	}
	if (L->Light > 0.f)
	{
		// In first person the left hand is a few centimetres from the muzzle and burnt white (seen in the package, 23.12.2026):
		// the light goes ahead of the hands, and is weaker when a wall leaves no room for that.
		float Ahead = 20.f, Share = 1.f;
		if (Follow)
		{
			constexpr float Clear = 110.f;
			FHitResult Hit;
			FCollisionQueryParams Params(SCENE_QUERY_STAT(AegisMuzzleLight), false, Follow->GetOwner());
			const bool bWall = World->LineTraceSingleByChannel(Hit, At, At + Dir * (Clear + 15.f), ECC_Visibility, Params);
			Ahead = bWall ? FMath::Max(10.f, Hit.Distance - 15.f) : Clear;
			Share = FMath::Square(FMath::Clamp(Ahead / Clear, 0.15f, 1.f));
		}
		FX->Light(At + Dir * Ahead, L->Flame, L->Light * K * Share, 900.f, 0.07f / Own);
	}
	return Layers;
}

int32 AegisShotFX::Tracer(UWorld* World, FName Id, const FVector& From, const FVector& To)
{
	const UAegisShotFXData* D = Data();
	AAegisPuffFX* FX = Pool(World);
	const FAegisMuzzleLook* L = D ? D->FindMuzzle(Id) : nullptr;
	if (!FX || !L || L->TracerSpeed <= 0.f) { return 0; }
	FX->Tracer(From, To, L->TracerSpeed, L->TracerLength, L->TracerWidth, L->TracerColor);
	return 1;
}

int32 AegisShotFX::Impact(UWorld* World, const FHitResult& Hit, const FVector& ShotDir, FName Id, float Share)
{
	if (!Hit.GetComponent()) { return 0; }
	const UAegisBulletHoleSubsystem* Holes = UAegisBulletHoleSubsystem::Get(World);
	return ImpactOn(World, Holes ? Holes->SurfaceOf(Hit) : NAME_None, Hit.ImpactPoint, Hit.ImpactNormal, ShotDir, Id, Share);
}

int32 AegisShotFX::ImpactOn(UWorld* World, FName Surface, const FVector& Point, const FVector& N, const FVector& ShotDir, FName Id, float Share)
{
	const UAegisShotFXData* D = Data();
	AAegisPuffFX* FX = Pool(World);
	const FAegisSurfaceLook* L = D ? D->FindSurface(Surface) : nullptr;
	if (!FX || !L) { return 0; }
	const FVector At = Point + N * 2.f;
	// Things leave between the normal and the mirrored way of the bullet: a flat shot throws them forward.
	const FVector Out = (N * 1.5f + FMath::GetReflectionVector(ShotDir, N)).GetSafeNormal(UE_SMALL_NUMBER, N);
	auto Some = [Share](int32 Count) { const float C = Count * Share; return FMath::FloorToInt(C) + (FMath::FRand() < FMath::Frac(C) ? 1 : 0); };
	int32 Layers = 0;
	if (L->FlashSize > 0.f)
	{
		FAegisGlow G;
		G.Kind = EAegisGlow::Star; G.P = At + N * 3.f; G.Size0 = L->FlashSize * 0.7f; G.Size1 = L->FlashSize * FMath::FRandRange(0.9f, 1.4f); G.Life = 0.06f; G.Color = L->Flash;
		FX->Glow(G);
		G.Kind = EAegisGlow::Soft; G.Size0 = G.Size1 = L->FlashSize * 2.4f; G.Life = 0.1f; G.Color = L->Flash * 0.12f;
		FX->Glow(G);
		++Layers;
	}
	for (int32 i = 0, Count = FMath::Max(1, Some(L->DustCount)); i < Count; ++i)
	{
		// A plume: the fast ones make its narrow, far-reaching front, the slow ones hang at the hole.
		const float Far = Count > 1 ? 1.f - static_cast<float>(i) / (Count - 1) : 0.6f;
		FAegisPuff P;
		P.V = FMath::VRandCone(Far > 0.4f ? Out : N, FMath::DegreesToRadians(L->DustCone * FMath::Lerp(1.6f, 0.45f, Far))) * L->DustSpeed * FMath::Lerp(0.12f, 1.f, Far * Far) * FMath::FRandRange(0.85f, 1.15f);
		P.P = At + P.V * 0.012f;
		P.Size0 = L->DustSize0 * FMath::Lerp(1.3f, 0.7f, Far);
		P.Size1 = L->DustSize1 * FMath::Lerp(0.6f, 1.1f, Far) * FMath::FRandRange(0.75f, 1.2f) * FMath::Lerp(0.75f, 1.f, Share);
		P.Life = L->DustLife * FMath::FRandRange(0.55f, 1.15f); P.Drag = 5.f; P.Lift = L->DustLift;
		P.Opacity = L->DustOpacity * FMath::Lerp(1.15f, 0.8f, Far) * FMath::Lerp(0.8f, 1.f, Share); P.Color = L->Dust * FMath::FRandRange(0.8f, 1.1f);
		FX->Puff(P);
		++Layers;
	}
	if (const int32 C = Some(L->Chips); C > 0) { FX->Chips(At, Out, C, L->ChipSpeed, 42.f, L->ChipMin, L->ChipMax, L->Chip, L->ChipHeat, 2.6f); ++Layers; }
	if (const int32 C = Some(L->Sparks); C > 0) { FX->Sparks(At, Out, C, L->SparkSpeed, 48.f, L->Spark, L->SparkLength, 0.45f); ++Layers; }
	// Eight pellets are one sound: only some of a spread are heard.
	if (L->Sounds.Num() && (Share >= 1.f || FMath::FRand() < 0.3f))
	{
		if (USoundBase* S = L->Sounds[FMath::RandHelper(L->Sounds.Num())]) { UGameplayStatics::PlaySoundAtLocation(World, S, At, L->Volume * FMath::FRandRange(0.8f, 1.f), FMath::FRandRange(0.9f, 1.12f), 0.f, D->ImpactAttenuation); }
	}
	if (L->Light > 0.f) { FX->Light(At + N * 12.f, L->Flash, L->Light * Share, 380.f, 0.09f); }
	const FAegisMuzzleLook* Gun = Id.IsNone() ? nullptr : D->FindMuzzle(Id);
	if (Gun && Gun->HitGlow > 0.f)
	{
		FAegisGlow G;
		G.Kind = EAegisGlow::Arcs; G.P = At + N * 3.f; G.Size0 = Gun->HitGlow * 0.7f; G.Size1 = Gun->HitGlow; G.Life = 0.16f; G.Color = Gun->Core;
		FX->Glow(G);
		G.Kind = EAegisGlow::Ring; G.P = At; G.Axis = N; G.Size0 = G.Size1 = Gun->HitGlow * 1.3f; G.Life = 0.22f; G.Color = Gun->Flame * 0.4f;
		FX->Glow(G);
		++Layers;
	}
	return Layers;
}

int32 AegisShotFX::Burst(UWorld* World, FName Name, const FVector& At, const FVector& Normal, float Radius, const FLinearColor& Tint)
{
	const UAegisShotFXData* D = Data();
	AAegisPuffFX* FX = Pool(World);
	const FAegisBurstLook* L = D ? D->FindBurst(Name) : nullptr;
	if (!FX || !L) { return 0; }
	const FVector N = Normal.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const float R = FMath::Max(10.f, Radius);
	int32 Layers = 0;
	if (L->FlashSize > 0.f)
	{
		FAegisGlow G;
		G.P = At; G.Color = L->Flash * Tint; G.Life = L->FlashLife;
		G.Kind = EAegisGlow::Star; G.Size0 = L->FlashSize * R * 0.6f; G.Size1 = L->FlashSize * R; FX->Glow(G);
		G.Kind = EAegisGlow::Soft; G.Size0 = L->FlashSize * R * 1.2f; G.Size1 = L->FlashSize * R * 1.5f; G.Life = L->FlashLife * 2.f; G.Color = L->Flash * Tint * 0.12f; FX->Glow(G);
		++Layers;
	}
	for (int32 i = 0; i < L->Arcs; ++i)
	{
		FAegisGlow G;
		G.Kind = EAegisGlow::Arcs; G.P = At; G.Color = L->Flash * Tint * 0.8f; G.Life = L->ArcLife * FMath::FRandRange(0.6f, 1.f);
		G.Size0 = R * FMath::FRandRange(0.7f, 1.f); G.Size1 = R * FMath::FRandRange(1.1f, 1.7f); G.Delay = 0.05f * i;
		FX->Glow(G);
		++Layers;
	}
	if (L->RingSize > 0.f)
	{
		FAegisGlow G;
		G.Kind = EAegisGlow::Ring; G.P = At; G.Axis = N; G.Size0 = G.Size1 = L->RingSize * R * 2.f; G.Life = L->RingLife; G.Color = L->Ring * Tint;
		FX->Glow(G);
		++Layers;
	}
	for (int32 i = 0; i < L->Fire; ++i)
	{
		FAegisPuff P;
		P.V = FMath::VRandCone(N, FMath::DegreesToRadians(88.f)) * L->FireSpeed * R * FMath::FRandRange(0.35f, 1.f);
		P.P = At + P.V * 0.04f; P.Size0 = L->FireSize * R * 0.45f; P.Size1 = L->FireSize * R * FMath::FRandRange(0.8f, 1.3f);
		P.Life = L->FireLife * FMath::FRandRange(0.6f, 1.1f); P.Drag = 3.6f; P.Lift = 60.f; P.Opacity = 0.9f; P.Glow = L->FireGlow; P.Color = L->FireColor * Tint;
		FX->Puff(P);
		++Layers;
	}
	for (int32 i = 0; i < L->Smoke; ++i)
	{
		FAegisPuff P;
		P.V = FMath::VRandCone(N, FMath::DegreesToRadians(L->SmokeCone)) * L->SmokeSpeed * R * FMath::FRandRange(0.4f, 1.1f);
		P.P = At + P.V * 0.05f; P.Size0 = L->SmokeSize0 * R; P.Size1 = L->SmokeSize1 * R * FMath::FRandRange(0.75f, 1.25f);
		P.Life = L->SmokeLife * FMath::FRandRange(0.65f, 1.15f); P.Drag = 2.2f; P.Lift = L->SmokeLift; P.Opacity = L->SmokeOpacity;
		P.Color = L->SmokeColor * FMath::FRandRange(0.8f, 1.2f); P.Delay = L->Fire > 0 ? FMath::FRandRange(0.04f, 0.2f) : 0.f;
		FX->Puff(P);
		++Layers;
	}
	if (L->Dust > 0)
	{
		FHitResult Ground;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(AegisBurstGround), false);
		if (World->LineTraceSingleByObjectType(Ground, At + FVector(0, 0, 30), At - FVector(0, 0, FMath::Max(120.f, R * 0.8f)), FCollisionObjectQueryParams(ECC_WorldStatic), Q))
		{
			FX->Burst(Ground.ImpactPoint, L->Dust, R * 0.35f, R * L->DustSpeed, R * 0.22f, R * L->DustSize * 0.45f, R * L->DustSize, L->DustLife, L->DustColor, L->DustOpacity);
			++Layers;
		}
	}
	if (L->Sparks > 0) { FX->Sparks(At, N, L->Sparks, L->SparkSpeed, L->SparkCone, L->SparkColor * Tint, L->SparkLength, 0.8f); ++Layers; }
	if (L->Chips > 0) { FX->Chips(At + N * 8.f, N, L->Chips, L->SparkSpeed * 0.7f, L->SparkCone, 2.f, 11.f, L->ChipColor, L->ChipHeat, 4.f); ++Layers; }
	if (L->Sounds.Num())
	{
		if (USoundBase* S = L->Sounds[FMath::RandHelper(L->Sounds.Num())]) { UGameplayStatics::PlaySoundAtLocation(World, S, At, L->Volume, FMath::FRandRange(0.94f, 1.06f)); }
	}
	if (L->Light > 0.f) { FX->Light(At + N * 30.f, L->LightColor * Tint, L->Light, R * 3.5f, L->LightLife); }
	return Layers;
}

void AegisShotFX::Wave(UWorld* World, const FVector& From, const FVector& Dir, float Range, float HalfAngle, const FLinearColor& Color)
{
	AAegisPuffFX* FX = Pool(World);
	if (!FX) { return; }
	const float Tan = FMath::Tan(FMath::DegreesToRadians(HalfAngle));
	constexpr float Speed = 5200.f;
	const int32 Rings = 6;
	for (int32 i = 0; i < Rings; ++i)
	{
		const float S = Range * FMath::Pow((i + 0.6f) / Rings, 1.3f);
		const float Fade = 1.f - 0.7f * i / Rings;
		FAegisGlow G;
		G.Kind = EAegisGlow::Ring; G.P = From + Dir * S; G.Axis = Dir;
		G.Size0 = S * Tan * 0.9f; G.Size1 = S * Tan * 2.1f; G.Delay = S / Speed; G.Life = 0.26f; G.Color = Color * (3.f * Fade);
		FX->Glow(G);
		G.Kind = EAegisGlow::Swirl; G.Size0 *= 0.7f; G.Size1 *= 0.75f; G.Life = 0.2f; G.Color = Color * Fade;
		FX->Glow(G);
		// Dust off the ground under the wave.
		FHitResult Ground;
		if (World->LineTraceSingleByObjectType(Ground, G.P + FVector(0.f, 0.f, 20.f), G.P - FVector(0.f, 0.f, 320.f), FCollisionObjectQueryParams(ECC_WorldStatic)))
		{
			const FVector Flat = Dir.GetSafeNormal2D();
			for (int32 k = 0; k < 3; ++k)
			{
				FAegisPuff P;
				const FVector Side = FVector::CrossProduct(FVector::UpVector, Flat) * FMath::FRandRange(-1.f, 1.f);
				P.P = Ground.ImpactPoint + Side * S * Tan * 0.6f + FVector(0.f, 0.f, 12.f);
				P.V = (Flat + Side * 0.4f) * FMath::FRandRange(500.f, 1000.f) + FVector(0.f, 0.f, FMath::FRandRange(60.f, 160.f));
				P.Size0 = 26.f; P.Size1 = FMath::FRandRange(110.f, 180.f); P.Life = FMath::FRandRange(0.7f, 1.2f); P.Drag = 4.f; P.Lift = 20.f; P.Opacity = 0.2f; P.Color = FLinearColor(0.36f, 0.34f, 0.38f);
				FX->Puff(P);
			}
		}
	}
	const FVector Right = FVector::CrossProduct(FVector::UpVector, Dir).GetSafeNormal();
	const FVector Up = FVector::CrossProduct(Dir, Right);
	const float Start = FMath::FRand() * TWO_PI;
	for (int32 i = 0; i < 5; ++i)
	{
		const float A = Start + TWO_PI * i / 5.f;
		const FVector Edge = (Dir + (Right * FMath::Cos(A) + Up * FMath::Sin(A)) * Tan * FMath::FRandRange(0.45f, 0.95f)).GetSafeNormal();
		Bolt(World, From + Edge * 30.f, From + Edge * Range * FMath::FRandRange(0.45f, 0.8f), Color, 3.f, 0.14f);
	}
}

void AegisShotFX::Bolt(UWorld* World, const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life)
{
	AAegisPuffFX* FX = Pool(World);
	if (!FX) { return; }
	const FVector D = B - A;
	const float Len = D.Size();
	if (Len < 1.f) { return; }
	const float Top = FMath::Max3(Color.R, Color.G, Color.B);
	const FLinearColor Hue = Color * (1.f / FMath::Max(0.05f, Top));
	// Pieces of about a room's length keep the zigzag the same size on every distance.
	const int32 Pieces = FMath::Clamp(FMath::CeilToInt(Len / 700.f), 1, 8);
	for (int32 i = 0; i < Pieces; ++i)
	{
		FAegisGlow G;
		G.Kind = EAegisGlow::Bolt; G.P = A + D * (float(i) / Pieces); G.Axis = D / Len; G.Length = Len / Pieces;
		G.Size0 = G.Size1 = Width * 12.f; G.Life = Life * 1.6f; G.Color = Hue * 9.f;
		FX->Glow(G);
	}
}
