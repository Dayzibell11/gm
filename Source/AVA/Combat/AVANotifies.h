#pragma once

#include "Animation/AnimNotifies/AnimNotify.h"
#include "Animation/AnimNotifies/AnimNotifyState.h"
#include "AVANotifies.generated.h"

/** ฐานของทุกหน้าต่างเวลาใน montage: ทำงานแบบ Branching Point เพื่อให้ตรงเฟรมบน game thread */
UCLASS(Abstract)
class UAVAWindowBase : public UAnimNotifyState
{
	GENERATED_BODY()

public:
	UAVAWindowBase();
};

/** Active Frames: เปิด sweep จากกระดูกที่กำหนด */
UCLASS(meta = (DisplayName = "ANS Hitbox Window"))
class UANS_HitboxWindow : public UAVAWindowBase
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Hitbox") FName BoneName = TEXT("hand_r");
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Hitbox") float Radius = 40.f;

	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyTick(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float FrameDeltaTime, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
};

/** ช่วงต่อคอมโบ/ยกเลิกเป็นหลบ และเป็นจังหวะปล่อย Input Buffer */
UCLASS(meta = (DisplayName = "ANS Combo Window"))
class UANS_ComboWindow : public UAVAWindowBase
{
	GENERATED_BODY()

public:
	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
};

/** i-frame: แปะแท็ก State.Invincible */
UCLASS(meta = (DisplayName = "ANS Invincibility Frame"))
class UANS_InvincibilityFrame : public UAVAWindowBase
{
	GENERATED_BODY()

public:
	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
};

/** แรงพุ่งของท่า (แอนิเมชันเป็นแบบอยู่กับที่) */
UCLASS(meta = (DisplayName = "ANS Move Window"))
class UANS_MoveWindow : public UAVAWindowBase
{
	GENERATED_BODY()

public:
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Movement") float Speed = 400.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Movement") bool bSideways = false;

	virtual void NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference) override;
	virtual void NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
};

/** เหตุการณ์จุดเดียว เช่น Release, Shoot, Slam */
UCLASS(meta = (DisplayName = "AN AVA Event"))
class UAN_AVAEvent : public UAnimNotify
{
	GENERATED_BODY()

public:
	UAN_AVAEvent();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Combat|Event") FName EventName;

	virtual void Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference) override;
};
