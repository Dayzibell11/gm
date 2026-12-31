#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/AVACore.h"
#include "GameplayTagContainer.h"
#include "AVACombatComponent.generated.h"

class ACharacter;
class UAnimMontage;
class UAnimSequenceBase;
class UAVAMoveSet;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAVAOnValueChanged, float, Current, float, Maximum);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FAVAOnHitLanded, const FAVAHit&, Hit, AActor*, Target);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAVAOnDamaged, const FAVAHit&, Hit);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAVAOnActionInput, EAVAAction, Action);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FAVAOnAnimEvent, FName, EventName);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FAVAOnSimple);

/**
 * หัวใจของระบบต่อสู้ ใช้ร่วมกันทั้งนักเรียนและหุ่น
 * - จังหวะดาเมจ/คอมโบ/i-frame มาจาก AnimNotifyState ใน montage เท่านั้น ไม่มี Timer/Delay
 * - สถานะเก็บเป็น Gameplay Tag
 */
UCLASS(ClassGroup = (Combat), meta = (BlueprintSpawnableComponent))
class AVA_API UAVACombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UAVACombatComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// ---- ข้อมูล
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Data") TObjectPtr<UAVAMoveSet> MoveSet;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") float MaxHealth = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") float MaxStamina = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") float StaminaRegen = 26.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") float DamageScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") EAVATeam Team = EAVATeam::Neutral;
	/** ระยะเวลาที่คำสั่งค้างใน buffer ได้ (วินาที) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Input") float BufferLifetime = 0.45f;
	/** ทนไม่ชะงักจากการโจมตีเบา (บอส) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Stats") bool bSuperArmor = false;

	UPROPERTY(BlueprintReadOnly, Category = "Combat|Stats") float Health = 100.f;
	UPROPERTY(BlueprintReadOnly, Category = "Combat|Stats") float Stamina = 100.f;

	// ---- สัญญาณถึง UI / VFX / เกมเพลย์
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnValueChanged OnHealthChanged;
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnHitLanded OnHitLanded;
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnDamaged OnDamaged;
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnActionInput OnBufferedAction;
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnAnimEvent OnAnimEvent;
	UPROPERTY(BlueprintAssignable, Category = "Combat|Events") FAVAOnSimple OnDeath;

	// ---- สถานะ
	UFUNCTION(BlueprintPure, Category = "Combat|State") bool HasState(FGameplayTag Tag) const { return State.HasTagExact(Tag); }
	UFUNCTION(BlueprintCallable, Category = "Combat|State") void SetState(FGameplayTag Tag, bool bOn);
	UFUNCTION(BlueprintPure, Category = "Combat|State") bool IsAlive() const;
	/** กำลังเล่นท่าที่ห้ามแทรก (ยังไม่ถึง Combo Window) */
	UFUNCTION(BlueprintPure, Category = "Combat|State") bool IsLocked() const;

	// ---- การกระทำ
	/** ถ้าทำได้เลยคืน true, ถ้าติดท่าอยู่เก็บเข้า buffer แล้วคืน false */
	UFUNCTION(BlueprintCallable, Category = "Combat|Input") bool RequestAction(EAVAAction Action);
	UFUNCTION(BlueprintCallable, Category = "Combat|Actions") bool PlayAttack(UAVAAttackData* Attack, float Rate = 1.f);
	UFUNCTION(BlueprintCallable, Category = "Combat|Actions") bool PlayAction(UAnimMontage* Montage, FGameplayTag Tag, float Rate = 1.f);
	UFUNCTION(BlueprintCallable, Category = "Combat|Actions") void CancelAction();
	UFUNCTION(BlueprintCallable, Category = "Combat|Stats") bool SpendStamina(float Amount);
	UFUNCTION(BlueprintCallable, Category = "Combat|Stats") void Heal(float Amount);
	UFUNCTION(BlueprintCallable, Category = "Combat|Stats") void Revive(float Ratio);

	/** คิดดาเมจ + ท่าโดนตี คืน true ถ้าเข้าจริง */
	bool ApplyHit(const FAVAHit& InHit, float DamageTaken);
	void Hitstop(float Seconds);
	void ShakeCamera(const UAVAAttackData* Attack, float Scale = 1.f) const;

	// ---- เรียกจาก AnimNotify
	void BeginHitbox(const UAnimSequenceBase* Source, FName Bone, float Radius);
	void SweepHitbox(const UAnimSequenceBase* Source);
	void EndHitbox(const UAnimSequenceBase* Source);
	void SetComboWindow(const UAnimSequenceBase* Source, bool bOpen);
	void SetInvincible(const UAnimSequenceBase* Source, bool bOn);
	void BeginLunge(const UAnimSequenceBase* Source, float Speed, bool bSideways);
	void EndLunge(const UAnimSequenceBase* Source);
	void FireEvent(FName EventName);

	UAVAAttackData* GetCurrentAttack() const { return CurrentAttack; }
	/** ทิศที่ใช้พุ่ง/ผลัก; เจ้าของตั้งได้ก่อนเล่นท่า */
	FVector ActionDirection = FVector::ZeroVector;
	/** หยุดพุ่งเมื่อถึงระยะนี้จากเป้า */
	TWeakObjectPtr<AActor> LungeTarget;

private:
	UFUNCTION() void HandleMontageEnded(UAnimMontage* Montage, bool bInterrupted);
	void ClearWindows();
	void SetLungeFriction(bool bLunging);
	bool IsCurrent(const UAnimSequenceBase* Source) const;

	UPROPERTY() TObjectPtr<ACharacter> Character;
	UPROPERTY() TObjectPtr<UAVAAttackData> CurrentAttack;
	UPROPERTY() TObjectPtr<UAnimMontage> CurrentMontage;
	/** กันศัตรูตัวเดียวโดนซ้ำใน swing เดียว */
	UPROPERTY() TSet<TObjectPtr<AActor>> HitActors;

	FGameplayTagContainer State;
	FGameplayTag CurrentTag;
	EAVAAction Buffered = EAVAAction::None;
	double BufferedAt = 0.0;
	FName HitBone;
	float HitRadius = 0.f;
	FVector LastHitPos = FVector::ZeroVector;
	bool bHitboxOpen = false;
	float LungeSpeed = 0.f;
	bool bLungeSide = false;
	float HitstopLeft = 0.f;
	float RegenDelay = 0.f;
	float DownTime = 0.f;
	bool bFrictionOff = false;
	float SavedFriction = 8.f;
	float SavedBraking = 2400.f;
};
