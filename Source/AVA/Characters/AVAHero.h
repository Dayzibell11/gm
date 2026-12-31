#pragma once

#include "Characters/AVACharacterBase.h"
#include "AVAHero.generated.h"

class AAIController;
class AAVAPlayerController;
class UCameraComponent;
class USpringArmComponent;
struct FInputActionValue;

/** นักเรียนที่เล่นได้: ปกป้อง (รับแรง/สะสมแรง) และมิน (ควบคุมลม) */
UCLASS()
class AAVAHero : public AAVACharacterBase
{
	GENERATED_BODY()

public:
	AAVAHero();
	virtual void Tick(float DeltaTime) override;
	virtual void NotifyControllerChanged() override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;
	virtual bool ReceiveHit(const FAVAHit& InHit) override;

	void SetupHero(EAVAHero InHero);
	/** เตรียมเข้าด่าน: ฟื้นเต็ม + ล็อก/ปลดปลอกข้อมือ */
	void ResetFor(bool bBandLocked);
	void ReviveFrom(AAVAHero* Helper);
	/** เรียกตัวช่วย AI กลับมาหลังสลับตัว */
	void BecomeCompanion();
	/** ปลดปลอก: ดาเมจ x1.45 แลกกับ Recoil x1.7 */
	void SetUnleashed(bool bOn);
	/** ว่างพอจะช่วยคนอื่นไหม */
	bool CanAssist() const;
	void Warp(const FVector& Location, float Yaw);

	bool IsPlayer() const;
	bool IsUnderControl() const;
	AActor* GetLockTarget() const { return LockTarget.Get(); }
	void ClearLock();

	// ---- ปรับแต่ง
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Movement") float RunSpeed = 430.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Movement") float SprintSpeed = 720.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Movement") float StrafeSpeed = 235.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Block") float PerfectBlockWindow = 0.2f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Block") float BlockDamageTaken = 0.18f;

	// ---- ทรัพยากรพลัง
	/** ผลสะท้อนจากการใช้พลัง เต็ม 100 = Overload */
	UPROPERTY(BlueprintReadOnly, Category = "Combat|Imprint") float Recoil = 0.f;
	/** ปกป้อง: แรงที่ซับไว้จากการรับการ์ด 0-100 */
	UPROPERTY(BlueprintReadOnly, Category = "Combat|Imprint") float Charge = 0.f;
	UPROPERTY(BlueprintReadOnly, Category = "Combat|Imprint") bool bUnleashed = false;
	UPROPERTY(BlueprintReadOnly, Category = "Combat|Imprint") EAVAHero Hero = EAVAHero::Pokpong;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera|Components") TObjectPtr<USpringArmComponent> SpringArm;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Camera|Components") TObjectPtr<UCameraComponent> Camera;

	float DownedTime = 0.f;
	float ReviveProgress = 0.f;

protected:
	virtual void UpdateBaseAnimation() override;
	virtual bool WantsCombatStance() const override;
	virtual void HandleAnimEvent(FName EventName) override;
	virtual void HandleHitLanded(const FAVAHit& InHit, AActor* Target) override;
	virtual void HandleDeath() override;
	virtual void HandleBufferedAction(EAVAAction Action) override;

private:
	// อินพุต
	void OnMove(const FInputActionValue& Value);
	void OnMoveEnd(const FInputActionValue& Value);
	void OnLook(const FInputActionValue& Value);
	void OnJump();
	void OnLight();
	void OnHeavy();
	void OnDodge();
	void OnSkill1();
	void OnSkill2();
	void OnUltimate();
	void OnBlockStart();
	void OnBlockEnd();
	void OnSprintStart() { bSprint = true; }
	void OnSprintEnd() { bSprint = false; }
	void OnLock();

	void Press(EAVAAction Action);
	bool Execute(EAVAAction Action);
	bool UsePower(UAVAAttackData* Attack);
	void AddRecoil(float Amount);
	void Overload();
	void AimAssist();
	AActor* FindTarget(float Range, const FVector& Prefer) const;
	FAVAHit MakeHit(float Damage) const;
	void Release();
	void ShootWind();
	void WindDeflect(float Range);

	void TickPlayer(float DeltaTime);
	void TickCompanion(float DeltaTime);
	void TickPower(float DeltaTime);

	TWeakObjectPtr<AActor> LockTarget;
	FVector MoveInput = FVector::ZeroVector;
	bool bSprint = false;
	bool bWantsBlock = false;
	double BlockStart = -10.0;
	double LastAttackAt = -10.0;
	double LastPerfect = -10.0;
	int32 ComboIndex = 0;
	bool bLastWasLight = false;
	bool bUltimateRunning = false;
	float ExhaustTime = 0.f;
	float ChargeAtRelease = 0.f;

	// สมองคู่หู
	TWeakObjectPtr<AActor> AiTarget;
	float AiThink = 0.f;
	float AiPause = 0.f;
	float AiStrafe = 1.f;
};
