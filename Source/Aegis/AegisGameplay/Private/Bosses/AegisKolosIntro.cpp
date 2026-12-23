// GDD §21.9 KOLOS · AAegisKolosIntro (see header)

#include "Bosses/AegisKolosIntro.h"
#include "AegisGameplay.h"
#include "AegisPlayerCharacter.h"
#include "Bosses/AegisKolos.h"
#include "Camera/CameraComponent.h"
#include "Components/SpotLightComponent.h"
#include "Combat/AegisSubtitleSubsystem.h"
#include "Data/AegisBossData.h"
#include "Enemies/AegisBossComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"

#define LOCTEXT_NAMESPACE "AegisKolos"

AAegisKolos* AAegisKolosIntro::Kolos() const { return Cast<AAegisKolos>(BossPawn.Get()); }

void AAegisKolosIntro::OnBegin()
{
	AAegisKolos* K = Kolos();
	if (!K || !K->Data) { return; }
	const FAegisKolosMove* M = K->Data->FindMove(TEXT("Awaken"));
	const float Full = M && M->Keys.Num() ? M->Keys.Last().Time : 10.f;
	From = bShort ? FMath::Min(K->Data->ShortFrom, Full - 1.f) : 0.f;
	Length = Full - From;
	CardAt = FMath::Max(0.1f, K->Data->CardTime - From);
	K->BeginAwakening(From);
}

AAegisKolosIntro* AAegisKolosIntro::BeginFall(AAegisKolos* K)
{
	AAegisPlayerCharacter* P = K ? Cast<AAegisPlayerCharacter>(UGameplayStatics::GetPlayerPawn(K, 0)) : nullptr;
	APlayerController* PC = P ? Cast<APlayerController>(P->GetController()) : nullptr;
	const FAegisKolosMove* M = K && K->Data ? K->Data->FindMove(TEXT("Fall")) : nullptr;
	if (!PC || !M || M->Keys.IsEmpty() || K->Data->FallShots.IsEmpty() || P->IsDead() || !K->GetBoss()) { return nullptr; }
	AAegisKolosIntro* I = K->GetWorld()->SpawnActor<AAegisKolosIntro>(K->GetActorLocation(), FRotator::ZeroRotator);
	if (!I) { return nullptr; }
	I->bFall = true;
	I->Boss = K->GetBoss();
	I->BossPawn = K;
	I->Player = P;
	I->Data = K->GetBoss()->GetData();
	I->Length = M->Keys.Last().Time - 0.15f;
	I->Ground = K->GetActorLocation();
	I->SetHold(true);
	I->UpdateCamera(0.f);
	PC->SetViewTargetWithBlend(I, 0.45f, VTBlend_EaseInOut, 2.f);
	return I;
}

float AAegisKolosIntro::GetCardAlpha() const { return bFall ? 0.f : Super::GetCardAlpha(); }

void AAegisKolosIntro::UpdateCamera(float Dt)
{
	AAegisKolos* K = Kolos();
	if (!K || !K->Data) { return; }
	const TArray<FAegisKolosShot>& S = bFall ? K->Data->FallShots : K->Data->AwakenShots;
	if (S.IsEmpty()) { return; }
	const float T = SceneTime();
	int32 i = 0;
	while (i + 1 < S.Num() && S[i + 1].Time <= T) { ++i; }
	FAegisKolosShot A = S[i];
	if (S.IsValidIndex(i + 1) && !S[i + 1].bCut)
	{
		const FAegisKolosShot& B = S[i + 1];
		float U = FMath::Clamp((T - A.Time) / FMath::Max(0.01f, B.Time - A.Time), 0.f, 1.f);
		// Soft at the ends of a shot, even in the middle of a longer one.
		const bool bFirst = i == 0 || A.bCut, bLast = !S.IsValidIndex(i + 2) || S[i + 2].bCut;
		if (bFirst && bLast) { U = FMath::Lerp(U, FMath::SmoothStep(0.f, 1.f, U), 0.6f); }
		else if (bFirst) { U = FMath::Lerp(U, U * U * (2.f - U), 0.7f); }
		else if (bLast) { U = FMath::Lerp(U, U * (1.f + U - U * U), 0.7f); }
		A.Eye = FMath::Lerp(A.Eye, B.Eye, U); A.Look = FMath::Lerp(A.Look, B.Look, U); A.Face = FMath::Lerp(A.Face, B.Face, U);
		A.Fov = FMath::Lerp(A.Fov, B.Fov, U); A.Roll = FMath::Lerp(A.Roll, B.Roll, U); A.Sway = FMath::Lerp(A.Sway, B.Sway, U); A.Lamp = FMath::Lerp(A.Lamp, B.Lamp, U);
	}
	const FVector Eye = K->ToWorld(A.Eye);
	const FVector Look = FMath::Lerp(K->ToWorld(A.Look), K->GetFace(), A.Face);
	const float Shake = FMath::Square(FMath::Min(1.4f, K->GetSceneShake())) * 2.4f;
	const float N = GetElapsed();
	FRotator R = (Look - Eye).Rotation();
	R.Pitch += A.Sway * FMath::PerlinNoise1D(N * 0.7f) + Shake * FMath::PerlinNoise1D(N * 21.f);
	R.Yaw += A.Sway * FMath::PerlinNoise1D(N * 0.6f + 50.f) + Shake * FMath::PerlinNoise1D(N * 19.f + 70.f);
	R.Roll = A.Roll + Shake * 0.7f * FMath::PerlinNoise1D(N * 17.f + 90.f);
	SetActorLocationAndRotation(Eye + FVector(0.f, 0.f, Shake * 14.f * FMath::PerlinNoise1D(N * 23.f + 11.f)), R);
	Camera->SetFieldOfView(A.Fov);
	const float D = FVector::Dist(Eye, Look);
	const FVector Lamp = Eye + (R.Quaternion().GetRightVector() * -0.55f + FVector(0.f, 0.f, 0.35f)) * D;
	Key->SetWorldLocationAndRotation(Lamp, (Look - Lamp).Rotation());
	Key->SetAttenuationRadius(D * 3.f);
	Key->SetOuterConeAngle(48.f);
	Key->SetLightColor(FLinearColor(1.f, 0.80f, 0.60f));
	Key->SetIntensity(A.Lamp * FMath::Square(D * 0.0115f));
	FPostProcessSettings& PP = Camera->PostProcessSettings;
	PP.bOverride_ColorGain = true;
	const float G = FMath::Lerp(1.f, K->Data->ExposureGain, GetLetterbox());
	PP.ColorGain = FVector4(1.f, 1.f, 1.f, G);
	PP.bOverride_DepthOfFieldFstop = true;
	PP.DepthOfFieldFstop = 4.f;   // the level exposes like a real camera: another aperture would change the brightness
	PP.bOverride_DepthOfFieldFocalDistance = true;
	PP.DepthOfFieldFocalDistance = FVector::Dist(Eye, Look);
	PP.bOverride_MotionBlurAmount = true;
	PP.MotionBlurAmount = 0.3f;
	if (bFall && !bSaid && N >= K->Data->LastWordsAt)
	{
		bSaid = true;
		// His recorded last line, now through the voice of the machine.
		if (UAegisSubtitleSubsystem* Subs = UAegisSubtitleSubsystem::Get(this)) { Subs->Push(TEXT("Haddad"), LOCTEXT("HaddadEnd", "\u00C7ok ge\u00E7 kald\u0131n Aegis k\u00F6pe\u011Fi. O zaten gitti."), 4.f); }
	}
}

void AAegisKolosIntro::OnFinish()
{
	if (AAegisKolos* K = Kolos(); K && !bFall) { K->EndAwakening(); }
}

#undef LOCTEXT_NAMESPACE
