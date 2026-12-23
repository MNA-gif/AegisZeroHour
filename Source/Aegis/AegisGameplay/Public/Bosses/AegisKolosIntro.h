// GDD §21.9 KOLOS · AAegisKolosIntro: the two scenes of the colossus. Awakening (39.6 s, timed to the horn; later tries show only its last
// seconds, any key skips them) and fall. The camera runs over DA_Kolos "Awaken Shots" / "Fall Shots".

#pragma once

#include "CoreMinimal.h"
#include "Enemies/AegisBossIntro.h"
#include "AegisKolosIntro.generated.h"

class AAegisKolos;
struct FAegisKolosShot;

UCLASS(NotPlaceable)
class AEGISGAMEPLAY_API AAegisKolosIntro : public AAegisBossIntro
{
	GENERATED_BODY()

public:
	static AAegisKolosIntro* BeginFall(AAegisKolos* Kolos);
	virtual float GetCardAlpha() const override;
	bool IsFall() const { return bFall; }

protected:
	virtual void OnBegin() override;
	virtual void UpdateCamera(float Dt) override;
	virtual void UpdateBeats() override {}
	virtual void FaceBoss(float Dt) override {}
	virtual void OnFinish() override;

private:
	AAegisKolos* Kolos() const;
	float SceneTime() const { return From + GetElapsed(); }

	float From = 0.f;
	bool bFall = false;
	bool bSaid = false;
};
