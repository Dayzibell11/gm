#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "AVACombatData.generated.h"

class UAnimMontage;
class UAnimSequence;
class UCameraShakeBase;

/** ข้อมูลท่าโจมตีหนึ่งท่า (ปรับสมดุลใน Editor ได้โดยไม่แตะโค้ด) */
UCLASS(BlueprintType)
class AVA_API UAVAAttackData : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	TObjectPtr<UAnimMontage> AttackMontage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float BaseDamage = 10.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float DamageMultiplier = 1.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float StaminaCost = 5.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float RecoilCost = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float KnockbackForce = 300.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float HitstopDuration = 0.06f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	TSubclassOf<UCameraShakeBase> CameraShakeClass;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	float CameraShakeScale = 0.5f;

	/** เสยลอย */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	bool bLaunches = false;

	/** ทำให้ล้ม */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack")
	bool bKnocksDown = false;
};

/** ชุดแอนิเมชันและท่าของตัวละครหนึ่งแบบ */
UCLASS(BlueprintType)
class AVA_API UAVAMoveSet : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Walk;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Run;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Sprint;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Jump;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Fall;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> CombatIdle;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> CombatForward;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> CombatBack;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> CombatLeft;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> CombatRight;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Block;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Exhausted;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Rescue;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") TObjectPtr<UAnimSequence> Talk;

	/** ความเร็ว (cm/s) ที่เท้าไม่ลื่นเมื่อเล่นที่ rate 1.0 — คำนวณมาจากตัวสร้างแอนิเมชัน */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") float WalkRefSpeed = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") float RunRefSpeed = 390.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") float SprintRefSpeed = 700.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") float CombatRefSpeed = 124.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Locomotion") float CombatSideRefSpeed = 93.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Roll;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> DodgeBack;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> DodgeLeft;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> DodgeRight;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Land;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> BlockHit;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> HitFront;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> HitBack;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Knockdown;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> GetUp;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> KO;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Overload;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Victory;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> IdleBand;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Montage") TObjectPtr<UAnimMontage> Point;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TArray<TObjectPtr<UAVAAttackData>> Combo;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TObjectPtr<UAVAAttackData> Heavy;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TObjectPtr<UAVAAttackData> Air;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TObjectPtr<UAVAAttackData> Skill1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TObjectPtr<UAVAAttackData> Skill2;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combat|Attack") TObjectPtr<UAVAAttackData> Ultimate;
};
