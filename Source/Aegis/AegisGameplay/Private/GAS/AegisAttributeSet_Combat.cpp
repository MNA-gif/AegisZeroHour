// GDD §14.3 Core classes · UAegisAttributeSet_Combat

#include "GAS/AegisAttributeSet_Combat.h"

void UAegisAttributeSet_Combat::PreAttributeChange(const FGameplayAttribute& Attribute, float& NewValue)
{
	Super::PreAttributeChange(Attribute, NewValue);

	if (Attribute == GetChronoEnergyAttribute())
	{
		NewValue = FMath::Clamp(NewValue, 0.f, 100.f);   // the bar is a percentage
	}
	else if (Attribute == GetDashChargesAttribute() || Attribute == GetStyleScoreAttribute())
	{
		NewValue = FMath::Max(NewValue, 0.f);
	}
}
