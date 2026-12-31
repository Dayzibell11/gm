#include "Combat/AVACombatComponent.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Camera/CameraShakeBase.h"
#include "Combat/AVACombatData.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AVATags.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"

UAVACombatComponent::UAVACombatComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UAVACombatComponent::BeginPlay()
{
	Super::BeginPlay();
	Character = Cast<ACharacter>(GetOwner());
	Health = MaxHealth;
	Stamina = MaxStamina;
}

void UAVACombatComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// hitstop นับด้วยเวลาจริง เพราะเวลาในตัวละครถูกชะลออยู่
	if (HitstopLeft > 0.f)
	{
		HitstopLeft -= (float)FApp::GetDeltaTime();
		if (HitstopLeft <= 0.f && GetOwner())
		{
			GetOwner()->CustomTimeDilation = 1.f;
		}
	}

	RegenDelay = FMath::Max(0.f, RegenDelay - DeltaTime);
	if (RegenDelay <= 0.f && IsAlive())
	{
		const float Factor = HasState(AVATags::Blocking) ? 0.35f : 1.f;
		Stamina = FMath::Min(MaxStamina, Stamina + StaminaRegen * Factor * DeltaTime);
	}

	// ล้มถึงพื้นแล้วค้างครู่หนึ่งก่อนลุก (montage Knockdown ตั้งให้ค้างเฟรมสุดท้าย)
	if (MoveSet && CurrentMontage && CurrentMontage == MoveSet->Knockdown && IsAlive() && IsValid(Character))
	{
		const UAnimInstance* Anim = Character->GetMesh()->GetAnimInstance();
		if (Anim && Anim->Montage_GetPosition(CurrentMontage) >= CurrentMontage->GetPlayLength() - 0.05f && Character->GetCharacterMovement()->IsMovingOnGround())
		{
			DownTime += DeltaTime;
			if (DownTime > 0.3f)
			{
				PlayAction(MoveSet->GetUp, AVATags::Downed);
			}
		}
	}

	if (LungeSpeed != 0.f && IsValid(Character))
	{
		const FVector Face = Character->GetActorForwardVector();
		FVector Dir = bLungeSide ? -Character->GetActorRightVector() : (ActionDirection.IsNearlyZero() ? Face : ActionDirection);
		if (LungeSpeed < 0.f && !bLungeSide)
		{
			Dir = Face;
		}
		float Speed = LungeSpeed;
		if (LungeTarget.IsValid() && HasState(AVATags::Attacking) && Speed > 0.f)
		{
			// ไม่พุ่งทะลุเป้า
			const float Gap = (float)FVector::Dist2D(LungeTarget->GetActorLocation(), Character->GetActorLocation());
			const float Stop = 78.f + 34.f * (float)LungeTarget->GetActorScale3D().X;
			Speed *= FMath::Clamp((Gap - Stop) / 60.f, 0.f, 1.f);
			if (Team == EAVATeam::Students)
			{
				Speed *= FMath::Clamp(Gap / 150.f, 1.f, 2.6f); // เป้าไกลหน่อยก้าวยาวขึ้น หมัดแรกไม่วืด
			}
		}
		UCharacterMovementComponent* Move = Character->GetCharacterMovement();
		Move->Velocity = FVector(Dir.X * Speed, Dir.Y * Speed, Move->Velocity.Z);
	}
}

// ------------------------------------------------------------------ สถานะ
void UAVACombatComponent::SetState(FGameplayTag Tag, bool bOn)
{
	if (bOn)
	{
		State.AddTag(Tag);
	}
	else
	{
		State.RemoveTag(Tag);
	}
}

bool UAVACombatComponent::IsAlive() const
{
	return !HasState(AVATags::Dead);
}

bool UAVACombatComponent::IsLocked() const
{
	if (HasState(AVATags::Dead) || HasState(AVATags::Downed) || HasState(AVATags::Reacting) || HasState(AVATags::Overloaded) || HasState(AVATags::Rescuing))
	{
		return true;
	}
	const bool bActing = HasState(AVATags::Attacking) || HasState(AVATags::Dodging) || HasState(AVATags::Busy);
	return bActing && !HasState(AVATags::ComboWindow);
}

// ------------------------------------------------------------------ การกระทำ
bool UAVACombatComponent::RequestAction(EAVAAction Action)
{
	if (IsLocked())
	{
		Buffered = Action;
		BufferedAt = GetWorld()->GetTimeSeconds();
		return false;
	}
	Buffered = EAVAAction::None;
	return true;
}

bool UAVACombatComponent::PlayAttack(UAVAAttackData* Attack, float Rate)
{
	if (!IsValid(Attack) || !Attack->AttackMontage)
	{
		return false;
	}
	// ต้องเสียค่าใช้จ่ายก่อน แต่ไม่ปล่อยให้กดแล้วเงียบ: ขาด stamina ได้เล็กน้อย
	if (Attack->StaminaCost > 0.f && Stamina < Attack->StaminaCost * 0.5f)
	{
		return false;
	}
	if (!PlayAction(Attack->AttackMontage, AVATags::Attacking, Rate))
	{
		return false;
	}
	Stamina = FMath::Max(0.f, Stamina - Attack->StaminaCost);
	RegenDelay = 0.55f;
	CurrentAttack = Attack;
	return true;
}

bool UAVACombatComponent::PlayAction(UAnimMontage* Montage, FGameplayTag Tag, float Rate)
{
	UAnimInstance* Anim = IsValid(Character) ? Character->GetMesh()->GetAnimInstance() : nullptr;
	if (!Anim || !IsValid(Montage))
	{
		return false;
	}
	ClearWindows();
	DownTime = 0.f;
	if (CurrentTag.IsValid())
	{
		State.RemoveTag(CurrentTag);
	}
	CurrentAttack = nullptr;
	CurrentMontage = Montage; // ตั้งก่อนเล่น เพื่อให้ End ของท่าเก่าไม่มาล้างหน้าต่างของท่าใหม่
	CurrentTag = Tag;
	State.AddTag(Tag);
	if (Anim->Montage_Play(Montage, Rate) <= 0.f)
	{
		State.RemoveTag(Tag);
		CurrentMontage = nullptr;
		CurrentTag = FGameplayTag();
		return false;
	}
	FOnMontageEnded EndDelegate;
	EndDelegate.BindUObject(this, &UAVACombatComponent::HandleMontageEnded);
	Anim->Montage_SetEndDelegate(EndDelegate, Montage);
	return true;
}

void UAVACombatComponent::CancelAction()
{
	ClearWindows();
	if (CurrentTag.IsValid())
	{
		State.RemoveTag(CurrentTag);
	}
	CurrentTag = FGameplayTag();
	CurrentAttack = nullptr;
	UAnimMontage* Old = CurrentMontage;
	CurrentMontage = nullptr;
	if (Old && IsValid(Character) && Character->GetMesh()->GetAnimInstance())
	{
		Character->GetMesh()->GetAnimInstance()->Montage_Stop(0.12f, Old);
	}
}

void UAVACombatComponent::HandleMontageEnded(UAnimMontage* Montage, bool bInterrupted)
{
	// ท่าใหม่แทรกท่าเดิม (ต่อคอมโบ): ปล่อยให้ท่าใหม่คุมสถานะ
	if (Montage != CurrentMontage || (bInterrupted && IsValid(Character) && Character->GetMesh()->GetAnimInstance() && Character->GetMesh()->GetAnimInstance()->Montage_IsActive(Montage)))
	{
		return;
	}
	ClearWindows();
	if (CurrentTag.IsValid())
	{
		State.RemoveTag(CurrentTag);
	}
	CurrentTag = FGameplayTag();
	CurrentMontage = nullptr;
	CurrentAttack = nullptr;
	if (Buffered != EAVAAction::None && GetWorld()->GetTimeSeconds() - BufferedAt < BufferLifetime && IsAlive() && !IsLocked())
	{
		const EAVAAction Next = Buffered;
		Buffered = EAVAAction::None;
		OnBufferedAction.Broadcast(Next);
	}
}

void UAVACombatComponent::ClearWindows()
{
	bHitboxOpen = false;
	HitActors.Reset();
	LungeSpeed = 0.f;
	SetLungeFriction(false);
	State.RemoveTag(AVATags::ComboWindow);
	State.RemoveTag(AVATags::Invincible);
}

bool UAVACombatComponent::IsCurrent(const UAnimSequenceBase* Source) const
{
	return CurrentMontage && Source == CurrentMontage;
}

bool UAVACombatComponent::SpendStamina(float Amount)
{
	if (Stamina < Amount * 0.5f)
	{
		return false;
	}
	Stamina = FMath::Max(0.f, Stamina - Amount);
	RegenDelay = 0.6f;
	return true;
}

void UAVACombatComponent::Heal(float Amount)
{
	if (IsAlive())
	{
		Health = FMath::Clamp(Health + Amount, 0.f, MaxHealth);
		OnHealthChanged.Broadcast(Health, MaxHealth);
	}
}

void UAVACombatComponent::Revive(float Ratio)
{
	State.Reset();
	CancelAction();
	Health = MaxHealth * Ratio;
	Stamina = MaxStamina;
	OnHealthChanged.Broadcast(Health, MaxHealth);
}

// ------------------------------------------------------------------ รับดาเมจ
bool UAVACombatComponent::ApplyHit(const FAVAHit& InHit, float DamageTaken)
{
	// นักเรียนล้มแล้วไม่โดนซ้ำ ส่วนหุ่นที่ลอย/ล้มยังต่อคอมโบได้
	const bool bSafeDown = HasState(AVATags::Downed) && Team == EAVATeam::Students;
	if (!IsAlive() || HasState(AVATags::Invincible) || bSafeDown || !IsValid(Character))
	{
		return false;
	}
	Health = FMath::Clamp(Health - DamageTaken, 0.f, MaxHealth);
	RegenDelay = 0.8f;
	OnHealthChanged.Broadcast(Health, MaxHealth);
	OnDamaged.Broadcast(InHit);
	Hitstop(InHit.Hitstop);

	if (Health <= 0.f)
	{
		State.Reset();
		if (MoveSet)
		{
			PlayAction(MoveSet->KO, AVATags::Busy);
		}
		State.AddTag(AVATags::Dead);
		OnDeath.Broadcast();
		return true;
	}

	const bool bHeavy = InHit.bKnockdown || InHit.bLaunch;
	if (bSuperArmor || !MoveSet)
	{
		return true;
	}
	FVector Push = InHit.Knockback;
	Push.Z = InHit.bLaunch ? 560.f : (InHit.bKnockdown ? 260.f : 40.f);
	Character->LaunchCharacter(Push, true, true);
	if (bHeavy)
	{
		PlayAction(MoveSet->Knockdown, AVATags::Downed);
	}
	else
	{
		const bool bFront = FVector::DotProduct(Character->GetActorForwardVector(), InHit.Knockback) <= 0.f;
		PlayAction(bFront ? MoveSet->HitFront : MoveSet->HitBack, AVATags::Reacting);
	}
	return true;
}

void UAVACombatComponent::Hitstop(float Seconds)
{
	if (Seconds > 0.f && GetOwner())
	{
		HitstopLeft = FMath::Max(HitstopLeft, Seconds);
		GetOwner()->CustomTimeDilation = 0.04f;
	}
}

void UAVACombatComponent::ShakeCamera(const UAVAAttackData* Attack, float Scale) const
{
	APlayerController* PC = UGameplayStatics::GetPlayerController(this, 0);
	if (PC && Attack && Attack->CameraShakeClass)
	{
		PC->ClientStartCameraShake(Attack->CameraShakeClass, Attack->CameraShakeScale * Scale);
	}
}

// ------------------------------------------------------------------ หน้าต่างเวลาจาก AnimNotify
void UAVACombatComponent::BeginHitbox(const UAnimSequenceBase* Source, FName Bone, float Radius)
{
	if (!IsCurrent(Source) || !IsValid(Character))
	{
		return;
	}
	HitActors.Reset();
	HitBone = Bone;
	HitRadius = Radius * (float)Character->GetActorScale3D().X;
	LastHitPos = Character->GetMesh()->GetSocketLocation(Bone);
	bHitboxOpen = true;
	SweepHitbox(Source);
}

void UAVACombatComponent::SweepHitbox(const UAnimSequenceBase* Source)
{
	if (!bHitboxOpen || !IsCurrent(Source) || !CurrentAttack || !IsValid(Character))
	{
		return;
	}
	const FVector Now = Character->GetMesh()->GetSocketLocation(HitBone);
	TArray<TEnumAsByte<EObjectTypeQuery>> Types;
	Types.Add(UEngineTypes::ConvertToObjectType(ECC_Pawn));
	Types.Add(UEngineTypes::ConvertToObjectType(ECC_WorldDynamic));
	TArray<AActor*> Ignore;
	Ignore.Add(Character);
	TArray<FHitResult> Hits;
	UKismetSystemLibrary::SphereTraceMultiForObjects(this, LastHitPos, Now, HitRadius, Types, false, Ignore, EDrawDebugTrace::None, Hits, true);
	LastHitPos = Now;

	// ท่าอาจถูกยกเลิกระหว่างส่งดาเมจ (เช่นอีกฝ่ายสวน) จึงเก็บค่าไว้ก่อน
	UAVAAttackData* Attack = CurrentAttack;
	for (const FHitResult& H : Hits)
	{
		AActor* Target = H.GetActor();
		IAVAHittable* Victim = Cast<IAVAHittable>(Target);
		if (!Victim || HitActors.Contains(Target) || (Victim->GetTeam() == Team && Team != EAVATeam::Neutral))
		{
			continue;
		}
		HitActors.Add(Target);

		FVector Dir = Target->GetActorLocation() - Character->GetActorLocation();
		Dir.Z = 0.f;
		Dir = Dir.IsNearlyZero() ? Character->GetActorForwardVector() : Dir.GetSafeNormal();

		FAVAHit Out;
		Out.Damage = Attack->BaseDamage * Attack->DamageMultiplier * DamageScale;
		Out.Knockback = Dir * Attack->KnockbackForce;
		Out.Point = H.bStartPenetrating ? FMath::Lerp(Now, Victim->GetAimPoint(), 0.4f) : FVector(H.ImpactPoint);
		Out.Hitstop = Attack->HitstopDuration;
		Out.bLaunch = Attack->bLaunches;
		Out.bKnockdown = Attack->bKnocksDown;
		Out.Team = Team;
		Out.Attacker = Character;
		if (Victim->ReceiveHit(Out))
		{
			Hitstop(Out.Hitstop);
			OnHitLanded.Broadcast(Out, Target);
		}
	}
}

void UAVACombatComponent::EndHitbox(const UAnimSequenceBase* Source)
{
	if (IsCurrent(Source))
	{
		bHitboxOpen = false;
		HitActors.Reset();
	}
}

void UAVACombatComponent::SetComboWindow(const UAnimSequenceBase* Source, bool bOpen)
{
	if (!IsCurrent(Source))
	{
		return;
	}
	SetState(AVATags::ComboWindow, bOpen);
	if (bOpen && Buffered != EAVAAction::None)
	{
		const EAVAAction Next = Buffered;
		Buffered = EAVAAction::None;
		if (GetWorld()->GetTimeSeconds() - BufferedAt < BufferLifetime)
		{
			OnBufferedAction.Broadcast(Next);
		}
	}
}

void UAVACombatComponent::SetInvincible(const UAnimSequenceBase* Source, bool bOn)
{
	if (IsCurrent(Source))
	{
		SetState(AVATags::Invincible, bOn);
	}
}

void UAVACombatComponent::BeginLunge(const UAnimSequenceBase* Source, float Speed, bool bSideways)
{
	if (IsCurrent(Source))
	{
		LungeSpeed = Speed;
		bLungeSide = bSideways;
		SetLungeFriction(true);
	}
}

void UAVACombatComponent::EndLunge(const UAnimSequenceBase* Source)
{
	if (IsCurrent(Source) && LungeSpeed != 0.f)
	{
		LungeSpeed = 0.f;
		SetLungeFriction(false);
		if (IsValid(Character))
		{
			UCharacterMovementComponent* Move = Character->GetCharacterMovement();
			Move->Velocity = FVector(Move->Velocity.X * 0.25f, Move->Velocity.Y * 0.25f, Move->Velocity.Z);
		}
	}
}

/** ระหว่างพุ่งต้องไม่มีแรงเสียดทาน ไม่งั้นระยะพุ่งจะขึ้นกับเฟรมเรต */
void UAVACombatComponent::SetLungeFriction(bool bLunging)
{
	if (bFrictionOff == bLunging || !IsValid(Character))
	{
		return;
	}
	bFrictionOff = bLunging;
	UCharacterMovementComponent* Move = Character->GetCharacterMovement();
	if (bLunging)
	{
		SavedFriction = Move->GroundFriction;
		SavedBraking = Move->BrakingDecelerationWalking;
		Move->GroundFriction = 0.f;
		Move->BrakingDecelerationWalking = 0.f;
	}
	else
	{
		Move->GroundFriction = SavedFriction;
		Move->BrakingDecelerationWalking = SavedBraking;
	}
}

void UAVACombatComponent::FireEvent(FName EventName)
{
	OnAnimEvent.Broadcast(EventName);
}
