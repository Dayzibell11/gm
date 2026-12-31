#pragma once

#include "Core/AVACore.h"
#include "GameFramework/Pawn.h"
#include "AVADrone.generated.h"

class USphereComponent;
class UStaticMeshComponent;

/** โดรนยิงไกล ลอยวนรอบเป้า เล็งด้วยเส้นแดงก่อนยิงเสมอ */
UCLASS()
class AAVADrone : public APawn, public IAVAHittable
{
	GENERATED_BODY()

public:
	AAVADrone();
	virtual void Tick(float DeltaTime) override;
	void SetupDrone(float Difficulty);

	virtual bool ReceiveHit(const FAVAHit& InHit) override;
	virtual EAVATeam GetTeam() const override { return EAVATeam::Machines; }
	virtual bool IsTargetable() const override { return Health > 0.f; }
	virtual FVector GetAimPoint() const override { return GetActorLocation(); }
	virtual float GetHealthRatio() const override { return MaxHealth > 0.f ? Health / MaxHealth : 0.f; }

private:
	void Fire();

	UPROPERTY(VisibleAnywhere, Category = "Combat|Components") TObjectPtr<USphereComponent> Shell;
	UPROPERTY(VisibleAnywhere, Category = "Combat|Components") TObjectPtr<UStaticMeshComponent> Body;
	UPROPERTY(VisibleAnywhere, Category = "Combat|Components") TArray<TObjectPtr<UStaticMeshComponent>> Rotors;
	UPROPERTY(EditAnywhere, Category = "Combat|Stats") float MaxHealth = 30.f;

	TWeakObjectPtr<AActor> Target;
	FVector Velocity = FVector::ZeroVector;
	float Health = 30.f;
	float DamageScale = 1.f;
	float Orbit = 0.f;
	float Cooldown = 2.f;
	float Aim = -1.f;
	int32 BurstLeft = 0;
	float Wobble = 0.f;
	float Dead = -1.f;
};
