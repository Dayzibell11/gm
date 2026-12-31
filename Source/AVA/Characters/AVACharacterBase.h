#pragma once

#include "Combat/AVACombatComponent.h"
#include "Core/AVACore.h"
#include "GameFramework/Character.h"
#include "AVACharacterBase.generated.h"

class UAnimSequence;
class UAVAAnimInstance;
class UMaterialInstanceDynamic;
class USkeletalMeshComponent;

/** ฐานร่วมของนักเรียน หุ่น และ NPC: mesh + เส้นขอบ, แอนิเมชันพื้นฐาน, แฟลช, ระบบต่อสู้ */
UCLASS(Abstract)
class AAVACharacterBase : public ACharacter, public IAVAHittable
{
	GENERATED_BODY()

public:
	AAVACharacterBase();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;
	virtual void Landed(const FHitResult& Hit) override;

	/** โหลด mesh/ชุดท่า/วัสดุ ต้องเรียกก่อน FinishSpawning หรือทันทีหลัง spawn */
	void SetupLook(const FString& MeshName, const FString& MoveSetName, float InkThickness = 0.32f);
	/** ย้อมสีเฉพาะช่องวัสดุที่ชื่อขึ้นต้นด้วย Prefix */
	void TintSlots(const FString& Prefix, const FLinearColor& Color);
	void SetGlow(const FLinearColor& Color, float Strength);
	void FlashColor(const FLinearColor& Color, float Strength);

	/** หันตัวเข้าหาทิศ (Speed = องศา/วินาที, <=0 = ทันที) */
	void FaceDirection(const FVector& Direction, float DeltaTime, float Speed);
	float DistanceTo2D(const AActor* Other) const;

	// IAVAHittable
	virtual bool ReceiveHit(const FAVAHit& InHit) override;
	virtual EAVATeam GetTeam() const override { return Combat ? Combat->Team : EAVATeam::Neutral; }
	virtual bool IsTargetable() const override { return Combat && Combat->IsAlive(); }
	virtual FVector GetAimPoint() const override;
	virtual float GetHealthRatio() const override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat|Components") TObjectPtr<UAVACombatComponent> Combat;
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Combat|Components") TObjectPtr<USkeletalMeshComponent> Outline;

protected:
	/** เลือกท่าพื้นฐานทุกเฟรม */
	virtual void UpdateBaseAnimation();
	void Base(UAnimSequence* Sequence, float RefSpeed = 0.f, float Speed = 0.f, float Blend = 0.16f, bool bLoop = true);
	UAVAAnimInstance* GetAvaAnim() const;
	virtual bool WantsCombatStance() const { return false; }

	UFUNCTION() virtual void HandleAnimEvent(FName EventName) {}
	UFUNCTION() virtual void HandleHitLanded(const FAVAHit& InHit, AActor* Target);
	UFUNCTION() virtual void HandleDeath() {}
	UFUNCTION() virtual void HandleBufferedAction(EAVAAction Action) {}

	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
	TArray<FString> SlotNames;
	FLinearColor FlashTint = FLinearColor::White;
	float Flash = 0.f;
	float StepTimer = 0.f;
};
