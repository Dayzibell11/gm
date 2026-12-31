#include "Combat/AVACameraShake.h"

void UAVAShakePattern::GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const
{
	OutInfo.Duration = FCameraShakeDuration(Duration);
}

void UAVAShakePattern::StartShakePatternImpl(const FCameraShakePatternStartParams& Params)
{
	Elapsed = 0.f;
	Seed = FMath::FRandRange(0.f, 1000.f);
}

void UAVAShakePattern::UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult)
{
	Elapsed += Params.DeltaTime;
	const float Fade = FMath::Square(1.f - FMath::Clamp(Elapsed / FMath::Max(Duration, 0.01f), 0.f, 1.f));
	const float T = Seed + Elapsed * Frequency;
	OutResult.Location = FVector(0.f, FMath::PerlinNoise1D(T), FMath::PerlinNoise1D(T + 71.3f)) * LocationAmplitude * Fade;
	OutResult.Rotation = FRotator(FMath::PerlinNoise1D(T + 13.7f), FMath::PerlinNoise1D(T + 37.1f), 0.f) * RotationAmplitude * Fade;
}

bool UAVAShakePattern::IsFinishedImpl() const
{
	return Elapsed >= Duration;
}

UAVAHitShake::UAVAHitShake(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UAVAShakePattern>(TEXT("RootShakePattern")))
{
}
