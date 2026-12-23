// GDD §21.9 / §21.11 · UAegisScriptedMusicSubsystem: one piece of music that a scene or a boss plays over the chapter music (the horn and
// the song of KOLOS, the sandstorm). While it holds, the chapter music (UAegisMusicSubsystem, UI module) steps back.

#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "AegisScriptedMusicSubsystem.generated.h"

class UAudioComponent;
class USoundBase;

UCLASS()
class AEGISGAMEPLAY_API UAegisScriptedMusicSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintPure, Category = "Aegis|Music", meta = (WorldContext = "WorldContext")) static UAegisScriptedMusicSubsystem* Get(const UObject* WorldContext);
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Deinitialize() override;

	/** Replaces what plays now (cross fade). StartAt = second of the piece. */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void Play(USoundBase* Sound, float Volume = 1.f, float FadeIn = 0.f, float StartAt = 0.f);
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void Stop(float FadeOut = 2.f);
	/** Louder or quieter while it plays (between two storms). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void SetVolume(float Volume, float Time = 2.f);
	/** Steps back under a voice line or a menu (set every frame by the chapter music). */
	void SetDuck(float Gain);
	/** The chapter music is silent although nothing plays yet (a held breath before the horn). */
	UFUNCTION(BlueprintCallable, Category = "Aegis|Music") void HoldSilence(bool bHold) { bSilence = bHold; }
	/** True: the chapter music is quiet. */
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") bool IsHolding() const;
	UFUNCTION(BlueprintPure, Category = "Aegis|Music") USoundBase* GetSound() const;

private:
	UPROPERTY(Transient) TObjectPtr<UAudioComponent> Comp;
	float Base = 1.f;
	bool bSilence = false;
};
