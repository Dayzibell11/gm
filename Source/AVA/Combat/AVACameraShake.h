#pragma once

#include "Camera/CameraShakeBase.h"
#include "AVACameraShake.generated.h"

/** สั่นสั้น ๆ ค่อย ๆ จาง ใช้กับจังหวะกระทบ (ไม่พึ่งปลั๊กอิน EngineCameras) */
UCLASS()
class UAVAShakePattern : public UCameraShakePattern
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, Category = "Combat|Camera") float Duration = 0.28f;
	UPROPERTY(EditAnywhere, Category = "Combat|Camera") float LocationAmplitude = 7.f;
	UPROPERTY(EditAnywhere, Category = "Combat|Camera") float RotationAmplitude = 0.9f;
	UPROPERTY(EditAnywhere, Category = "Combat|Camera") float Frequency = 26.f;

private:
	virtual void GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const override;
	virtual void StartShakePatternImpl(const FCameraShakePatternStartParams& Params) override;
	virtual void UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult) override;
	virtual bool IsFinishedImpl() const override;

	float Elapsed = 0.f;
	float Seed = 0.f;
};

UCLASS()
class UAVAHitShake : public UCameraShakeBase
{
	GENERATED_BODY()

public:
	UAVAHitShake(const FObjectInitializer& ObjectInitializer);
};
