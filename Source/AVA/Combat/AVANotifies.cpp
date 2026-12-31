#include "Combat/AVANotifies.h"
#include "Combat/AVACombatComponent.h"
#include "Components/SkeletalMeshComponent.h"

namespace
{
	UAVACombatComponent* FindCombat(const USkeletalMeshComponent* MeshComp)
	{
		const AActor* A = MeshComp ? MeshComp->GetOwner() : nullptr;
		return A ? A->FindComponentByClass<UAVACombatComponent>() : nullptr;
	}
}

UAVAWindowBase::UAVAWindowBase()
{
	bIsNativeBranchingPoint = true;
}

void UANS_HitboxWindow::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->BeginHitbox(Animation, BoneName, Radius);
	}
}

void UANS_HitboxWindow::NotifyTick(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float FrameDeltaTime, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->SweepHitbox(Animation);
	}
}

void UANS_HitboxWindow::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->EndHitbox(Animation);
	}
}

void UANS_ComboWindow::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->SetComboWindow(Animation, true);
	}
}

void UANS_ComboWindow::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->SetComboWindow(Animation, false);
	}
}

void UANS_InvincibilityFrame::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->SetInvincible(Animation, true);
	}
}

void UANS_InvincibilityFrame::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->SetInvincible(Animation, false);
	}
}

void UANS_MoveWindow::NotifyBegin(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, float TotalDuration, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->BeginLunge(Animation, Speed, bSideways);
	}
}

void UANS_MoveWindow::NotifyEnd(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->EndLunge(Animation);
	}
}

UAN_AVAEvent::UAN_AVAEvent()
{
	bIsNativeBranchingPoint = true;
}

void UAN_AVAEvent::Notify(USkeletalMeshComponent* MeshComp, UAnimSequenceBase* Animation, const FAnimNotifyEventReference& EventReference)
{
	if (UAVACombatComponent* C = FindCombat(MeshComp))
	{
		C->FireEvent(EventName);
	}
}
