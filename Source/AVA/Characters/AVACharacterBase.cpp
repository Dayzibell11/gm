#include "Characters/AVACharacterBase.h"
#include "Animation/AnimSequence.h"
#include "Combat/AVAAnimInstance.h"
#include "Combat/AVACombatData.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AVATags.h"
#include "Engine/HitResult.h"
#include "Engine/SkeletalMesh.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/AVAFx.h"

AAVACharacterBase::AAVACharacterBase()
{
	PrimaryActorTick.bCanEverTick = true;
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);

	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetAnimInstanceClass(UAVAAnimInstance::StaticClass());
	// hitbox อ่านตำแหน่งกระดูก จึงต้องอัปเดตกระดูกเสมอแม้อยู่นอกจอ
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;

	Outline = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Outline"));
	Outline->SetupAttachment(GetMesh());
	Outline->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Outline->SetCastShadow(false);

	Combat = CreateDefaultSubobject<UAVACombatComponent>(TEXT("Combat"));

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->bOrientRotationToMovement = true;
	Move->RotationRate = FRotator(0.f, 720.f, 0.f);
	Move->MaxAcceleration = 2600.f;
	Move->BrakingDecelerationWalking = 2400.f;
	Move->GroundFriction = 8.f;
	Move->GravityScale = 1.9f;
	Move->JumpZVelocity = 720.f;
	Move->AirControl = 0.45f;
	Move->MaxStepHeight = 48.f;
}

void AAVACharacterBase::BeginPlay()
{
	Super::BeginPlay();
	Combat->OnAnimEvent.AddDynamic(this, &AAVACharacterBase::HandleAnimEvent);
	Combat->OnHitLanded.AddDynamic(this, &AAVACharacterBase::HandleHitLanded);
	Combat->OnDeath.AddDynamic(this, &AAVACharacterBase::HandleDeath);
	Combat->OnBufferedAction.AddDynamic(this, &AAVACharacterBase::HandleBufferedAction);
}

void AAVACharacterBase::SetupLook(const FString& MeshName, const FString& MoveSetName, float InkThickness)
{
	USkeletalMesh* Asset = Cast<USkeletalMesh>(AVA::LoadCached(this, FString::Printf(TEXT("/Game/AVA/Characters/%s.%s"), *MeshName, *MeshName)));
	Combat->MoveSet = Cast<UAVAMoveSet>(AVA::LoadCached(this, FString::Printf(TEXT("/Game/AVA/Data/DA_MoveSet_%s.DA_MoveSet_%s"), *MoveSetName, *MoveSetName)));
	if (!IsValid(Asset))
	{
		return;
	}
	GetMesh()->SetSkeletalMeshAsset(Asset);
	Materials.Reset();
	SlotNames.Reset();
	const TArray<FName> Slots = GetMesh()->GetMaterialSlotNames();
	for (int32 i = 0; i < GetMesh()->GetNumMaterials(); ++i)
	{
		Materials.Add(GetMesh()->CreateDynamicMaterialInstance(i));
		SlotNames.Add(Slots.IsValidIndex(i) ? Slots[i].ToString() : FString());
	}

	UMaterialInterface* Ink = AVA::Material(this, TEXT("M_Ink"));
	Outline->SetSkeletalMeshAsset(Asset);
	Outline->SetLeaderPoseComponent(GetMesh());
	if (Ink)
	{
		UMaterialInstanceDynamic* InkMat = UMaterialInstanceDynamic::Create(Ink, this);
		InkMat->SetScalarParameterValue(TEXT("Thickness"), InkThickness);
		for (int32 i = 0; i < Outline->GetNumMaterials(); ++i)
		{
			Outline->SetMaterial(i, InkMat);
		}
	}
	else
	{
		Outline->SetVisibility(false);
	}
	if (Combat->MoveSet)
	{
		Base(Combat->MoveSet->Idle);
	}
}

void AAVACharacterBase::TintSlots(const FString& Prefix, const FLinearColor& Color)
{
	for (int32 i = 0; i < Materials.Num(); ++i)
	{
		if (Materials[i] && SlotNames[i].StartsWith(Prefix))
		{
			Materials[i]->SetVectorParameterValue(TEXT("Tint"), Color);
		}
	}
}

void AAVACharacterBase::SetGlow(const FLinearColor& Color, float Strength)
{
	for (int32 i = 0; i < Materials.Num(); ++i)
	{
		if (Materials[i] && SlotNames[i].Contains(TEXT("Glow")))
		{
			Materials[i]->SetVectorParameterValue(TEXT("BaseColor"), Color);
			Materials[i]->SetVectorParameterValue(TEXT("ShadeColor"), Color);
			Materials[i]->SetScalarParameterValue(TEXT("Glow"), Strength);
		}
	}
}

void AAVACharacterBase::FlashColor(const FLinearColor& Color, float Strength)
{
	FlashTint = Color;
	Flash = Strength;
}

UAVAAnimInstance* AAVACharacterBase::GetAvaAnim() const
{
	return Cast<UAVAAnimInstance>(GetMesh()->GetAnimInstance());
}

void AAVACharacterBase::Base(UAnimSequence* Sequence, float RefSpeed, float Speed, float Blend, bool bLoop)
{
	if (UAVAAnimInstance* Anim = GetAvaAnim())
	{
		const float Size = (float)GetActorScale3D().X;
		const float Rate = RefSpeed > 0.f ? FMath::Clamp(Speed / (RefSpeed * FMath::Max(Size, 0.1f)), 0.55f, 2.2f) : 1.f;
		Anim->SetBase(Sequence, Rate, Blend, bLoop);
	}
}

void AAVACharacterBase::FaceDirection(const FVector& Direction, float DeltaTime, float Speed)
{
	const FVector Flat = Direction.GetSafeNormal2D();
	if (Flat.IsNearlyZero())
	{
		return;
	}
	const FRotator Goal(0.f, Flat.Rotation().Yaw, 0.f);
	SetActorRotation(Speed <= 0.f ? Goal : FMath::RInterpConstantTo(GetActorRotation(), Goal, DeltaTime, Speed));
}

float AAVACharacterBase::DistanceTo2D(const AActor* Other) const
{
	return Other ? (float)FVector::Dist2D(GetActorLocation(), Other->GetActorLocation()) : MAX_flt;
}

FVector AAVACharacterBase::GetAimPoint() const
{
	return GetActorLocation() + FVector(0, 0, 28.f * GetActorScale3D().Z);
}

float AAVACharacterBase::GetHealthRatio() const
{
	return Combat && Combat->MaxHealth > 0.f ? Combat->Health / Combat->MaxHealth : 0.f;
}

bool AAVACharacterBase::ReceiveHit(const FAVAHit& InHit)
{
	if (!Combat->ApplyHit(InHit, InHit.Damage))
	{
		return false;
	}
	FlashColor(FLinearColor::White, 0.85f);
	return true;
}

void AAVACharacterBase::HandleHitLanded(const FAVAHit& InHit, AActor* Target)
{
	AAVAFx::Impact(this, InHit.Point, InHit.Knockback.GetSafeNormal(), AVA::Gold, InHit.Damage / 18.f);
	Combat->ShakeCamera(Combat->GetCurrentAttack());
}

void AAVACharacterBase::Landed(const FHitResult& Hit)
{
	Super::Landed(Hit);
	AVA::PlayAt(this, TEXT("land"), GetActorLocation(), 0.5f);
	if (GetCharacterMovement()->Velocity.Z < -650.f && Combat->MoveSet && !Combat->IsLocked() && !Combat->HasState(AVATags::Attacking))
	{
		Combat->PlayAction(Combat->MoveSet->Land, AVATags::Busy);
		Combat->SetState(AVATags::ComboWindow, true); // แทรกท่าอื่นได้ทันที
	}
}

void AAVACharacterBase::UpdateBaseAnimation()
{
	const UAVAMoveSet* M = Combat->MoveSet;
	if (!M)
	{
		return;
	}
	const FVector V = GetVelocity();
	const float Speed = (float)V.Size2D();
	if (GetCharacterMovement()->IsFalling())
	{
		if (V.Z > 60.f)
		{
			Base(M->Jump, 0.f, 0.f, 0.08f, false);
		}
		else
		{
			Base(M->Fall, 0.f, 0.f, 0.22f);
		}
		return;
	}
	if (Combat->HasState(AVATags::Rescuing))
	{
		Base(M->Rescue);
		return;
	}
	if (Combat->HasState(AVATags::Blocking))
	{
		Base(M->Block, 0.f, 0.f, 0.08f);
		return;
	}
	const bool bStance = WantsCombatStance();
	if (Speed < 25.f)
	{
		Base(bStance ? M->CombatIdle : M->Idle);
		return;
	}
	// ถ้าไม่ได้หันตามทิศเดิน (ล็อกเป้า) ใช้ท่า strafe
	const FVector Dir = V.GetSafeNormal2D();
	const float Fwd = (float)FVector::DotProduct(Dir, GetActorForwardVector());
	const float Side = (float)FVector::DotProduct(Dir, GetActorRightVector());
	if (bStance && !GetCharacterMovement()->bOrientRotationToMovement)
	{
		if (FMath::Abs(Side) > 0.72f)
		{
			Base(Side > 0.f ? M->CombatRight : M->CombatLeft, M->CombatSideRefSpeed, Speed);
		}
		else
		{
			Base(Fwd > 0.f ? M->CombatForward : M->CombatBack, M->CombatRefSpeed, Speed);
		}
		return;
	}
	const float Size = (float)GetActorScale3D().X;
	if (Speed < 230.f * Size)
	{
		Base(M->Walk, M->WalkRefSpeed, Speed);
	}
	else if (Speed < 560.f * Size)
	{
		Base(M->Run, M->RunRefSpeed, Speed);
	}
	else
	{
		Base(M->Sprint, M->SprintRefSpeed, Speed);
	}
}

void AAVACharacterBase::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	UpdateBaseAnimation();

	if (Flash > 0.f)
	{
		Flash = FMath::Max(0.f, Flash - DeltaTime * 6.f);
		for (UMaterialInstanceDynamic* M : Materials)
		{
			if (M)
			{
				M->SetVectorParameterValue(TEXT("FlashColor"), FlashTint);
				M->SetScalarParameterValue(TEXT("Flash"), Flash);
			}
		}
	}

	// เสียงเท้าตามระยะทาง
	const float Speed = (float)GetVelocity().Size2D();
	if (Speed > 90.f && GetCharacterMovement()->IsMovingOnGround() && !Combat->HasState(AVATags::Dodging) && !Combat->HasState(AVATags::Attacking))
	{
		StepTimer += Speed * DeltaTime;
		const float Stride = (Speed > 560.f ? 165.f : (Speed > 230.f ? 117.f : 62.f)) * (float)GetActorScale3D().X;
		if (StepTimer > Stride)
		{
			StepTimer = 0.f;
			AVA::PlayAt(this, TEXT("step"), GetActorLocation(), 0.28f);
		}
	}
}
