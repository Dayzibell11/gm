#include "Combat/AVAAnimInstance.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"

namespace
{
	const FName DefaultSlot(TEXT("DefaultSlot"));
}

void FAVAAnimProxy::Initialize(UAnimInstance* InAnimInstance)
{
	FAnimInstanceProxy::Initialize(InAnimInstance);
	RegisterSlotNodeWithAnimInstance(DefaultSlot);
}

void FAVAAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	Layers.Reset();
	if (const UAVAAnimInstance* Inst = Cast<UAVAAnimInstance>(InAnimInstance))
	{
		for (const FAVABaseLayer& L : Inst->Layers)
		{
			if (L.Sequence && L.Weight > KINDA_SMALL_NUMBER)
			{
				Layers.Add(L);
			}
		}
	}
}

void FAVAAnimProxy::Update(float DeltaSeconds)
{
	FAnimInstanceProxy::Update(DeltaSeconds);
	// เหมือนที่ FAnimNode_Slot ทำ: อ่านน้ำหนัก montage แล้วแจ้งว่า slot นี้ถูกใช้งานอยู่
	GetSlotWeight(DefaultSlot, SlotWeight, SourceWeight, TotalWeight);
	UpdateSlotNodeWeight(DefaultSlot, SlotWeight, 1.f);
}

bool FAVAAnimProxy::Evaluate(FPoseContext& Output)
{
	FPoseContext Base(Output);
	Base.ResetToRefPose();
	float Accumulated = 0.f;
	for (const FAVABaseLayer& L : Layers)
	{
		FPoseContext Sample(Output);
		FAnimationPoseData SampleData(Sample);
		const FAnimExtractContext Context(static_cast<double>(L.Time), false, FDeltaTimeRecord(), L.bLoop);
		L.Sequence->GetAnimationPose(SampleData, Context);
		if (Accumulated <= 0.f)
		{
			Base = Sample;
		}
		else
		{
			FPoseContext Mixed(Output);
			const FAnimationPoseData A(Base);
			const FAnimationPoseData B(Sample);
			FAnimationPoseData Out(Mixed);
			FAnimationRuntime::BlendTwoPosesTogether(A, B, Accumulated / (Accumulated + L.Weight), Out);
			Base = Mixed;
		}
		Accumulated += L.Weight;
	}

	if (SlotWeight > ZERO_ANIMWEIGHT_THRESH)
	{
		const FAnimationPoseData SourceData(Base);
		FAnimationPoseData OutputData(Output);
		SlotEvaluatePose(DefaultSlot, SourceData, SourceWeight, OutputData, SlotWeight, TotalWeight);
	}
	else
	{
		Output = Base;
	}
	return true;
}

void UAVAAnimInstance::SetBase(UAnimSequence* Sequence, float Rate, float BlendTime, bool bLoop)
{
	if (!Sequence)
	{
		return;
	}
	FadeTime = FMath::Max(BlendTime, 0.01f);
	if (Layers.Num() > 0 && Layers.Last().Sequence == Sequence)
	{
		Layers.Last().Rate = Rate;
		return;
	}
	FAVABaseLayer New;
	New.Sequence = Sequence;
	New.Rate = Rate;
	New.bLoop = bLoop;
	New.Weight = Layers.Num() == 0 ? 1.f : 0.f;
	// คงเฟสเท้าเวลาเปลี่ยนระหว่างเดิน/วิ่ง
	if (Layers.Num() > 0 && bLoop && Layers.Last().bLoop && Layers.Last().Sequence)
	{
		const float OldLength = Layers.Last().Sequence->GetPlayLength();
		New.Time = OldLength > 0.f ? Layers.Last().Time / OldLength * Sequence->GetPlayLength() : 0.f;
	}
	Layers.Add(New);
	while (Layers.Num() > 4)
	{
		Layers.RemoveAt(0);
	}
}

void UAVAAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	const float Step = DeltaSeconds / FadeTime;
	for (int32 i = Layers.Num() - 1; i >= 0; --i)
	{
		FAVABaseLayer& L = Layers[i];
		const bool bTop = i == Layers.Num() - 1;
		L.Weight = FMath::Clamp(L.Weight + (bTop ? Step : -Step), 0.f, 1.f);
		const float Length = L.Sequence ? L.Sequence->GetPlayLength() : 0.f;
		if (Length > 0.f)
		{
			L.Time += DeltaSeconds * L.Rate;
			L.Time = L.bLoop ? FMath::Fmod(L.Time, Length) : FMath::Min(L.Time, Length);
		}
		if (!bTop && L.Weight <= 0.f)
		{
			Layers.RemoveAt(i);
		}
	}
}
