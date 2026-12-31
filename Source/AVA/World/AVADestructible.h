#pragma once

#include "Core/AVACore.h"
#include "GameFramework/Actor.h"
#include "AVADestructible.generated.h"

class UStaticMeshComponent;

/** ของในฉากที่พังได้ ทุกชิ้นมีราคา และหักจากคะแนนควบคุมความเสียหาย */
UCLASS(NotBlueprintable)
class AAVADestructible : public AActor, public IAVAHittable
{
	GENERATED_BODY()

public:
	AAVADestructible();
	virtual void Tick(float DeltaTime) override;

	void Setup(UStaticMesh* InMesh, float InHealth, int32 InCost);

	virtual bool ReceiveHit(const FAVAHit& InHit) override;
	virtual FVector GetAimPoint() const override;

private:
	void Break(const FAVAHit& InHit);

	UPROPERTY(VisibleAnywhere, Category = "World|Damage") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "World|Damage") float Durability = 40.f;
	UPROPERTY(VisibleAnywhere, Category = "World|Damage") int32 Cost = 1000;

	FTransform Rest;
	FVector ShakeDir = FVector::ZeroVector;
	float Shake = 0.f;
	float BreakAge = -1.f;
	FVector FallAxis = FVector::ForwardVector;
};
