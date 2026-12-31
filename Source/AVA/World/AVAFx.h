#pragma once

#include "GameFramework/Actor.h"
#include "AVAFx.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** เอฟเฟกต์ชิ้นเดียว: mesh แบนที่ขยาย/หมุน/จางหายเอง (ไม่ต้องมี Niagara asset) */
UCLASS(NotBlueprintable)
class AAVAFx : public AActor
{
	GENERATED_BODY()

public:
	AAVAFx();
	virtual void Tick(float DeltaTime) override;

	struct FParams
	{
		FString Mesh = TEXT("SM_FX_Sphere");
		FLinearColor Color = FLinearColor::White;
		float Life = 0.35f;
		FVector ScaleFrom = FVector(0.1f);
		FVector ScaleTo = FVector(1.f);
		FVector Velocity = FVector::ZeroVector;
		FRotator Spin = FRotator::ZeroRotator;
		float Gravity = 0.f;
		float Intensity = 2.2f;
		float Opacity = 0.9f;
		float Delay = 0.f;
		bool bFx = true;
	};

	static AAVAFx* Spawn(const UObject* World, const FVector& Location, const FRotator& Rotation, const FParams& In);

	// ชุดสำเร็จรูป
	static void Impact(const UObject* World, const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Strength);
	static void Shockwave(const UObject* World, const FVector& Location, const FLinearColor& Color, float Radius, float Life = 0.5f);
	static void Slash(const UObject* World, const FVector& Location, const FRotator& Rotation, const FLinearColor& Color, float Radius);
	static void Debris(const UObject* World, const FVector& Location, int32 Count, float Size, float Force);
	static void Telegraph(const UObject* World, const FVector& Location, const FLinearColor& Color, float Radius, float Life);

private:
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Dynamic;
	FParams P;
	float Age = 0.f;
};
