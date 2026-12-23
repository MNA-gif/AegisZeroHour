// GDD §21.9 KOLOS / §21.12 effects · AAegisPuffFX (see header)

#include "Environment/AegisPuffFX.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

AAegisPuffFX::AAegisPuffFX()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;   // the camera has moved
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Rng.Initialize(7331);
}

AAegisPuffFX* AAegisPuffFX::Get(UWorld* World, const UAegisPuffData* InData)
{
	if (!World || !InData) { return nullptr; }
	for (TActorIterator<AAegisPuffFX> It(World); It; ++It) { if (It->Data == InData) { return *It; } }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	AAegisPuffFX* A = World->SpawnActor<AAegisPuffFX>(FVector::ZeroVector, FRotator::ZeroRotator, Params);
	if (A) { A->Init(InData); }
	return A;
}

UInstancedStaticMeshComponent* AAegisPuffFX::MakeComp(const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Material, int32 Floats, bool bShadow)
{
	UInstancedStaticMeshComponent* C = NewObject<UInstancedStaticMeshComponent>(this, Name);
	C->SetMobility(EComponentMobility::Movable);
	C->SetupAttachment(RootComponent);
	C->SetStaticMesh(Mesh);
	if (Material) { for (int32 i = 0; i < FMath::Max(1, C->GetNumMaterials()); ++i) { C->SetMaterial(i, Material); } }
	C->SetNumCustomDataFloats(Floats);
	C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	C->SetCanEverAffectNavigation(false);
	C->SetCastShadow(bShadow);
	C->bReceivesDecals = false;
	C->bAffectDistanceFieldLighting = false;
	C->SetTranslucentSortPriority(4);
	C->RegisterComponent();
	return C;
}

void AAegisPuffFX::Init(const UAegisPuffData* InData)
{
	Data = InData;
	if (Data->Card && Data->CloudMaterial) { CloudComp = MakeComp(TEXT("Clouds"), Data->Card, Data->CloudMaterial, 7, false); }
	if (Data->Card && Data->SparkMaterial) { SparkComp = MakeComp(TEXT("Sparks"), Data->Card, Data->SparkMaterial, 4, false); }
	for (int32 i = 0; i < Data->ChunkMeshes.Num(); ++i)
	{
		if (Data->ChunkMeshes[i]) { StoneComps.Add(MakeComp(*FString::Printf(TEXT("Stones%d"), i), Data->ChunkMeshes[i], Data->ChunkMaterial, 0, true)); }
	}
}

void AAegisPuffFX::Puff(const FAegisPuff& In)
{
	if (!CloudComp) { return; }
	if (Clouds.Num() >= Data->MaxClouds) { Clouds.RemoveAt(0, 1, EAllowShrinking::No); }
	FAegisPuff& C = Clouds.Add_GetRef(In);
	C.Age = 0.f;
	C.Seed = Rng.FRand();
	C.Roll = Rng.FRandRange(-180.f, 180.f);
	C.Spin = Rng.FRandRange(-14.f, 14.f);
}

void AAegisPuffFX::Burst(const FVector& At, int32 Count, float Radius, float Out, float Up, float Size0, float Size1, float Life, const FLinearColor& Color, float Opacity)
{
	for (int32 i = 0; i < Count; ++i)
	{
		const float A = UE_TWO_PI * (i + Rng.FRandRange(-0.4f, 0.4f)) / FMath::Max(1, Count);
		const FVector D(FMath::Cos(A), FMath::Sin(A), 0.f);
		const float S = Rng.FRandRange(0.65f, 1.25f);
		FAegisPuff P;
		P.P = At + D * Radius * Rng.FRandRange(0.4f, 1.f) + FVector(0.f, 0.f, Size0 * 0.3f);
		P.V = D * Out * Rng.FRandRange(0.5f, 1.15f) + FVector(0.f, 0.f, Up * Rng.FRandRange(0.4f, 1.2f));
		P.Size0 = Size0 * S; P.Size1 = Size1 * S; P.Life = Life * Rng.FRandRange(0.7f, 1.2f);
		P.Drag = 1.9f; P.Lift = 18.f; P.Opacity = Opacity; P.Color = Color * Rng.FRandRange(0.82f, 1.12f);
		Puff(P);
	}
}

void AAegisPuffFX::Jet(const FVector& At, const FVector& Dir, int32 Count, float Speed, float Size0, float Size1, float Life, const FLinearColor& Color, float Opacity, float Lift, float Cone)
{
	const FVector D = Dir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	for (int32 i = 0; i < Count; ++i)
	{
		const float S = Rng.FRandRange(0.7f, 1.2f);
		FAegisPuff P;
		P.P = At;
		P.V = Rng.VRandCone(D, FMath::DegreesToRadians(Cone)) * Speed * Rng.FRandRange(0.7f, 1.1f);
		P.Size0 = Size0 * S; P.Size1 = Size1 * S; P.Life = Life * Rng.FRandRange(0.75f, 1.2f);
		P.Drag = 1.5f; P.Lift = Lift; P.Opacity = Opacity; P.Color = Color; P.Delay = Count > 1 ? 0.05f * i : 0.f;
		Puff(P);
	}
}

void AAegisPuffFX::Sparks(const FVector& At, const FVector& Dir, int32 Count, float Speed, float Cone, const FLinearColor& Color, float Length, float Life)
{
	if (!SparkComp) { return; }
	const FVector D = Dir.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	for (int32 i = 0; i < Count; ++i)
	{
		if (Bits.Num() >= Data->MaxSparks) { Bits.RemoveAtSwap(0, 1, EAllowShrinking::No); }
		FSpark S;
		S.P = At; S.V = Rng.VRandCone(D, FMath::DegreesToRadians(Cone)) * Speed * Rng.FRandRange(0.35f, 1.15f);
		S.Life = Life * Rng.FRandRange(0.5f, 1.3f); S.Age = 0.f; S.Length = Length * Rng.FRandRange(0.6f, 1.4f); S.Color = Color;
		Bits.Add(S);
	}
}

void AAegisPuffFX::Chunks(const FVector& At, int32 Count, float Spread, float Out, float Up, float ScaleMin, float ScaleMax, float Life, const FVector& Push)
{
	if (StoneComps.IsEmpty()) { return; }
	for (int32 i = 0; i < Count; ++i)
	{
		if (Stones.Num() >= Data->MaxChunks) { Stones.RemoveAt(0, 1, EAllowShrinking::No); }
		FStone S;
		const FVector D = FVector(1.f, 0.f, 0.f).RotateAngleAxis(Rng.FRandRange(0.f, 360.f), FVector::UpVector);
		S.P = At + D * Spread * FMath::Sqrt(Rng.FRand());
		S.V = D * Out * Rng.FRandRange(0.25f, 1.f) + FVector(0.f, 0.f, Up * Rng.FRandRange(0.4f, 1.f)) + Push;
		S.Q = FQuat(Rng.VRand(), Rng.FRandRange(0.f, UE_TWO_PI)); S.Axis = Rng.VRand(); S.Spin = Rng.FRandRange(2.f, 9.f);
		const float K = Rng.FRand();
		S.Scale = FMath::Lerp(ScaleMin, ScaleMax, K * K * K);   // many small ones, a few big ones
		S.Life = Life * Rng.FRandRange(0.7f, 1.2f); S.Age = 0.f; S.Mesh = Rng.RandHelper(StoneComps.Num()); S.bRest = false;
		// The ground where it comes down (flat flight for the first look; the deep has none).
		const float T = (S.V.Z + FMath::Sqrt(FMath::Max(0.f, S.V.Z * S.V.Z + 2.f * 1500.f * 100.f))) / 1500.f;
		const FVector Land = S.P + FVector(S.V.X, S.V.Y, 0.f) * T;
		FHitResult Hit;
		FCollisionObjectQueryParams Solid(ECC_WorldStatic);
		const bool bFloor = GetWorld()->LineTraceSingleByObjectType(Hit, FVector(Land.X, Land.Y, FMath::Max(S.P.Z, At.Z) + 60.f), FVector(Land.X, Land.Y, At.Z - 9000.f), Solid);
		S.Ground = bFloor ? Hit.ImpactPoint.Z : -1.e6f;
		Stones.Add(S);
	}
}

void AAegisPuffFX::SpawnDust(const UObject* WorldContext, const UAegisPuffData* InData, FVector At, float Radius)
{
	if (AAegisPuffFX* FX = Get(WorldContext ? WorldContext->GetWorld() : nullptr, InData))
	{
		FX->Burst(At, 18, Radius * 0.3f, Radius * 1.4f, Radius * 0.3f, Radius * 0.4f, Radius * 1.1f, 2.4f, FLinearColor(0.55f, 0.36f, 0.2f));
	}
}

void AAegisPuffFX::DrawClouds(const FVector& Eye)
{
	if (!CloudComp) { return; }
	// Far ones first: the cards of one component are drawn in this order.
	TArray<TPair<float, int32>, TInlineAllocator<448>> Order;
	for (int32 i = 0; i < Clouds.Num(); ++i) { if (Clouds[i].Delay <= 0.f) { Order.Emplace(FVector::DistSquared(Clouds[i].P, Eye), i); } }
	Order.Sort([](const TPair<float, int32>& A, const TPair<float, int32>& B) { return A.Key > B.Key; });
	TArray<FTransform> Xf;
	TArray<float> Custom;
	Xf.Reserve(Order.Num());
	Custom.Reserve(Order.Num() * 7);
	for (const TPair<float, int32>& O : Order)
	{
		const FAegisPuff& C = Clouds[O.Value];
		const float A = FMath::Clamp(C.Age / C.Life, 0.f, 1.f);
		const float Size = FMath::Lerp(C.Size0, C.Size1, 1.f - FMath::Square(1.f - A));
		const FVector To = (Eye - C.P).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FQuat Face = FRotationMatrix::MakeFromZX(To, FVector::UpVector).ToQuat() * FQuat(FVector::UpVector, FMath::DegreesToRadians(C.Roll + C.Spin * C.Age));
		Xf.Emplace(Face, C.P, FVector(Size / 100.f));
		// A card right in front of the lens fades, or it pops through the view.
		const float Near = FMath::Clamp((FMath::Sqrt(O.Key) - Size * 0.35f) / (Size * 0.6f + 60.f), 0.f, 1.f);
		Custom.Append({ A, C.Seed, C.Color.R, C.Color.G, C.Color.B, C.Opacity * Near, C.Glow });
	}
	CloudComp->ClearInstances();
	if (Xf.Num())
	{
		CloudComp->AddInstances(Xf, false, true, false);
		for (int32 i = 0; i < Xf.Num(); ++i) { CloudComp->SetCustomData(i, MakeArrayView(&Custom[i * 7], 7), i == Xf.Num() - 1); }
	}
}

void AAegisPuffFX::DrawSparks(const FVector& Eye)
{
	if (!SparkComp) { return; }
	TArray<FTransform> Xf;
	Xf.Reserve(Bits.Num());
	for (const FSpark& S : Bits)
	{
		const FVector X = S.V.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector To = (Eye - S.P).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const float Dist = FVector::Dist(Eye, S.P);
		const float Width = FMath::Max(S.Length * 0.10f, Dist * 0.0016f);   // never thinner than a pixel or so
		Xf.Emplace(FRotationMatrix::MakeFromXZ(X, To).ToQuat(), S.P, FVector(S.Length / 100.f * FMath::Clamp(S.V.Size() / 700.f, 0.3f, 1.6f), Width / 100.f, 1.f));
	}
	SparkComp->ClearInstances();
	if (Xf.Num())
	{
		SparkComp->AddInstances(Xf, false, true, false);
		for (int32 i = 0; i < Xf.Num(); ++i)
		{
			const float K = 1.f - FMath::Clamp(Bits[i].Age / Bits[i].Life, 0.f, 1.f);
			const float F[4] = { Bits[i].Color.R, Bits[i].Color.G * FMath::Lerp(0.35f, 1.f, K), Bits[i].Color.B * K, K };
			SparkComp->SetCustomData(i, MakeArrayView(F, 4), i == Xf.Num() - 1);
		}
	}
}

void AAegisPuffFX::DrawStones()
{
	TArray<TArray<FTransform>> Xf;
	Xf.SetNum(StoneComps.Num());
	for (const FStone& S : Stones)
	{
		const float End = FMath::Clamp((S.Life - S.Age) / 0.8f, 0.f, 1.f);   // sinks away at the end
		// Scale 1 = a stone of one metre, whatever the size of the mesh.
		const UStaticMesh* M = StoneComps[S.Mesh]->GetStaticMesh();
		const FBoxSphereBounds B = M ? M->GetBounds() : FBoxSphereBounds(ForceInit);
		const float K = S.Scale * End * 50.f / FMath::Max(1.f, B.SphereRadius);
		Xf[S.Mesh].Emplace(S.Q, S.P - S.Q.RotateVector(B.Origin * K), FVector(K));
	}
	for (int32 i = 0; i < StoneComps.Num(); ++i)
	{
		StoneComps[i]->ClearInstances();
		if (Xf[i].Num()) { StoneComps[i]->AddInstances(Xf[i], false, true, false); }
	}
}

void AAegisPuffFX::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, 0.05f);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector Eye = Cam ? Cam->GetCameraLocation() : FVector::ZeroVector;

	const bool bClouds = Clouds.Num() > 0, bBits = Bits.Num() > 0, bStones = Stones.Num() > 0;
	for (int32 i = Clouds.Num() - 1; i >= 0; --i)
	{
		FAegisPuff& C = Clouds[i];
		if (C.Delay > 0.f) { C.Delay -= Dt; continue; }
		C.Age += Dt;
		if (C.Age >= C.Life) { Clouds.RemoveAt(i, 1, EAllowShrinking::No); continue; }
		C.V *= FMath::Exp(-C.Drag * Dt);
		C.V.Z += C.Lift * Dt;
		C.P += C.V * Dt;
	}
	for (int32 i = Bits.Num() - 1; i >= 0; --i)
	{
		FSpark& S = Bits[i];
		S.Age += Dt;
		if (S.Age >= S.Life) { Bits.RemoveAtSwap(i, 1, EAllowShrinking::No); continue; }
		S.V *= FMath::Exp(-0.7f * Dt);
		S.V.Z -= 980.f * Dt;
		S.P += S.V * Dt;
	}
	for (int32 i = Stones.Num() - 1; i >= 0; --i)
	{
		FStone& S = Stones[i];
		S.Age += Dt;
		if (S.Age >= S.Life || S.P.Z < Eye.Z - 9000.f) { Stones.RemoveAt(i, 1, EAllowShrinking::No); continue; }
		if (S.bRest) { continue; }
		S.V.Z -= 1500.f * Dt;
		S.P += S.V * Dt;
		S.Q = FQuat(S.Axis, S.Spin * Dt) * S.Q;
		const float R = S.Scale * 32.f;
		if (S.P.Z < S.Ground + R && S.V.Z < 0.f)
		{
			S.P.Z = S.Ground + R;
			S.V = FVector(S.V.X * 0.5f, S.V.Y * 0.5f, -S.V.Z * 0.28f);
			S.Spin *= 0.55f;
			if (S.V.Z < 70.f) { S.bRest = true; }
		}
	}
	// One more draw after the last one is gone clears the component.
	if (bClouds) { DrawClouds(Eye); }
	if (bBits) { DrawSparks(Eye); }
	if (bStones) { DrawStones(); }
}
