#pragma once

#include "Characters/AVACharacterBase.h"
#include "AVARobot.generated.h"

/** หุ่นฝึก Sentinel และบอส KERBEROS — ท่าโจมตีเป็น montage + AnimNotifyState เช่นเดียวกับนักเรียน */
UCLASS()
class AAVARobot : public AAVACharacterBase
{
	GENERATED_BODY()

public:
	AAVARobot();
	virtual void Tick(float DeltaTime) override;
	virtual bool ReceiveHit(const FAVAHit& InHit) override;
	virtual float GetHealthRatio() const override { return Super::GetHealthRatio(); }

	void SetupRobot(bool bInBoss, int32 Rank, float Difficulty);
	/** ลดความทรงตัว ครบแล้วเสียหลัก */
	void Stagger(float Amount);
	void Roar();
	void SetPhaseTwo();

	bool IsBoss() const { return bBoss; }
	bool IsTelegraphing() const { return bTelegraph; }
	bool IsStunned() const { return StunTime > 0.f; }
	float GetPoiseRatio() const { return PoiseMax > 0.f ? Poise / PoiseMax : 0.f; }

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|AI") float ChaseSpeed = 260.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|AI") float AttackInterval = 1.7f;

protected:
	virtual void UpdateBaseAnimation() override;
	virtual void HandleAnimEvent(FName EventName) override;
	virtual void HandleHitLanded(const FAVAHit& InHit, AActor* HitTarget) override;
	virtual void HandleDeath() override;

private:
	void Think(float DeltaTime);
	AActor* PickTarget() const;
	FVector Steer(const FVector& Wish) const;
	void StartAttack(UAVAAttackData* Attack, bool bRed);
	void Volley();

	TWeakObjectPtr<AActor> Target;
	bool bBoss = false;
	bool bPhaseTwo = false;
	bool bTelegraph = false;
	bool bUnblockable = false;
	float Poise = 60.f;
	float PoiseMax = 60.f;
	float StunTime = 0.f;
	float Cooldown = 1.f;
	float Retarget = 0.f;
	float Side = 1.f;
	float DeadTime = 0.f;
	float Rate = 1.f;
	FLinearColor GlowColor = FLinearColor(0.05f, 0.62f, 1.f);
};
