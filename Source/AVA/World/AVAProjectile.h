#pragma once

#include "Core/AVACore.h"
#include "GameFramework/Actor.h"
#include "AVAProjectile.generated.h"

class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** กระสุนลมของมิน / พลังงานของโดรนและบอส — คลื่นลมปัดกลับได้ */
UCLASS(NotBlueprintable)
class AAVAProjectile : public AActor
{
	GENERATED_BODY()

public:
	AAVAProjectile();
	virtual void Tick(float DeltaTime) override;

	static AAVAProjectile* Launch(AActor* From, const FVector& Location, const FVector& Direction, const FAVAHit& InHit, float InSpeed, const FLinearColor& Color, float Scale, AActor* Homing = nullptr);

	/** ถูกลมปัด: เปลี่ยนทีมแล้วพุ่งกลับ */
	void Deflect(AActor* NewOwner, const FVector& Direction);
	EAVATeam GetProjectileTeam() const { return Hit.Team; }

private:
	void Burst(const FVector& Location);

	UPROPERTY(VisibleAnywhere, Category = "Combat|Projectile") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Dynamic;
	UPROPERTY() FAVAHit Hit;
	TWeakObjectPtr<AActor> HomingTarget;
	FVector Velocity = FVector::ZeroVector;
	FLinearColor Tint = FLinearColor::White;
	float Radius = 26.f;
	float Age = 0.f;
};
