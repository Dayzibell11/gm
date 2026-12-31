#pragma once

#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AVAAnimInstance.generated.h"

class UAnimSequence;

/** หนึ่งชั้นของการ cross-fade ท่าพื้นฐาน */
USTRUCT()
struct FAVABaseLayer
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UAnimSequence> Sequence = nullptr;
	float Time = 0.f;
	float Rate = 1.f;
	float Weight = 0.f;
	bool bLoop = true;
};

/** ประเมินท่า: เบลนด์ท่าพื้นฐาน แล้วทับด้วย montage ผ่าน DefaultSlot */
USTRUCT()
struct FAVAAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FAVAAnimProxy() {}
	explicit FAVAAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void Initialize(UAnimInstance* InAnimInstance) override;
	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual void Update(float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	TArray<FAVABaseLayer, TInlineAllocator<4>> Layers;
	float SlotWeight = 0.f;
	float SourceWeight = 1.f;
	float TotalWeight = 0.f;
};

/**
 * AnimInstance แบบ C++ ล้วน ไม่ต้องมี Animation Blueprint
 * SetBase() = ท่าเดิน/ยืน (cross-fade อัตโนมัติ), ท่าโจมตีเล่นด้วย Montage_Play ตามปกติ
 */
UCLASS(Transient)
class AVA_API UAVAAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintCallable, Category = "Combat|Animation")
	void SetBase(UAnimSequence* Sequence, float Rate = 1.f, float BlendTime = 0.16f, bool bLoop = true);

	UPROPERTY(Transient) TArray<FAVABaseLayer> Layers;

protected:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FAVAAnimProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete static_cast<FAVAAnimProxy*>(InProxy); }

private:
	float FadeTime = 0.16f;
};
