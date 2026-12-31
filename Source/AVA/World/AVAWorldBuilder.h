#pragma once

#include "GameFramework/Actor.h"
#include "AVAWorldBuilder.generated.h"

struct FAVAAreaItem
{
	FString Mesh;
	FTransform Transform;
	float Health = 0.f;
	int32 Cost = 0;
};

struct FAVAArea
{
	FVector Origin = FVector::ZeroVector;
	TMap<FString, FTransform> Marks;
	TArray<FAVAAreaItem> Items;
};

/** สร้างฉากทั้งสามจาก Content/AVAData/level.json พร้อมแสงและท้องฟ้า */
UCLASS(NotBlueprintable)
class AAVAWorldBuilder : public AActor
{
	GENERATED_BODY()

public:
	AAVAWorldBuilder();
	bool Build();
	/** ซ่อมของที่พังในพื้นที่ (เริ่มด่านใหม่) */
	void RestoreProps(const FString& Area);
	/** อารมณ์แสงของแต่ละช่วง: 0 = บ่าย, 1 = เย็น/ถูกแฮ็ก */
	void SetMood(float Danger);

	FTransform GetMark(const FString& Area, const FString& Mark) const;
	FVector GetOrigin(const FString& Area) const;

private:
	void BuildSky();
	void BuildStatic(const FAVAArea& Area);
	bool LoadLayout();

	TMap<FString, FAVAArea> Areas;
	UPROPERTY() TObjectPtr<class ADirectionalLight> Sun;
	UPROPERTY() TObjectPtr<class AExponentialHeightFog> Fog;
	UPROPERTY() TObjectPtr<class APostProcessVolume> Post;
	TMap<FString, TArray<TWeakObjectPtr<AActor>>> Props;
};
