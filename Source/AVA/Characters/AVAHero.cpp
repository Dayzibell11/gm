#include "Characters/AVAHero.h"
#include "AIController.h"
#include "Animation/AnimMontage.h"
#include "Camera/CameraComponent.h"
#include "Characters/AVARobot.h"
#include "Combat/AVACombatData.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AVAGameInstance.h"
#include "Core/AVAGameMode.h"
#include "Core/AVAPlayerController.h"
#include "Core/AVATags.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "World/AVAFx.h"
#include "World/AVAProjectile.h"

AAVAHero::AAVAHero()
{
	SpringArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("SpringArm"));
	SpringArm->SetupAttachment(GetCapsuleComponent());
	SpringArm->SetRelativeLocation(FVector(0.f, 0.f, 52.f));
	SpringArm->TargetArmLength = 390.f;
	SpringArm->SocketOffset = FVector(0.f, 48.f, 18.f);
	SpringArm->bUsePawnControlRotation = true;
	SpringArm->bDoCollisionTest = true;
	SpringArm->bEnableCameraLag = true;
	SpringArm->CameraLagSpeed = 14.f;
	SpringArm->CameraLagMaxDistance = 90.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(SpringArm, USpringArmComponent::SocketName);
	Camera->bUsePawnControlRotation = false;
	Camera->SetFieldOfView(72.f);

	Combat->Team = EAVATeam::Students;
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	GetCharacterMovement()->MaxWalkSpeed = RunSpeed;
}

void AAVAHero::SetupHero(EAVAHero InHero)
{
	Hero = InHero;
	const bool bPok = Hero == EAVAHero::Pokpong;
	SetupLook(bPok ? TEXT("SK_Pokpong") : TEXT("SK_Min"), bPok ? TEXT("Pokpong") : TEXT("Min"));
	Combat->MaxHealth = bPok ? 130.f : 100.f;
	Combat->MaxStamina = bPok ? 100.f : 115.f;
	if (const UAVAGameInstance* GI = GetGameInstance<UAVAGameInstance>())
	{
		Combat->MaxHealth += 15.f * GI->UpgradeLevel(TEXT("plate"));
		Combat->MaxStamina += 15.f * GI->UpgradeLevel(TEXT("cell"));
	}
	Combat->Health = Combat->MaxHealth;
	Combat->Stamina = Combat->MaxStamina;
}

void AAVAHero::ResetFor(bool bBandLocked)
{
	const FVector Loc = GetActorLocation();
	SetupHero(Hero);
	Combat->Revive(1.f);
	Combat->SetState(AVATags::Suppressed, bBandLocked);
	Recoil = 0.f;
	Charge = 0.f;
	SetUnleashed(false);
	bUltimateRunning = false;
	ExhaustTime = 0.f;
	DownedTime = 0.f;
	ReviveProgress = 0.f;
	bWantsBlock = false;
	bSprint = false;
	ClearLock();
	AiTarget = nullptr;
	SetActorLocation(Loc);
	GetCharacterMovement()->StopMovementImmediately();
}

void AAVAHero::SetUnleashed(bool bOn)
{
	bUnleashed = bOn;
	Combat->DamageScale = bOn ? 1.45f : 1.f;
}

bool AAVAHero::CanAssist() const
{
	for (const FGameplayTag& Tag : { FGameplayTag(AVATags::Reacting), FGameplayTag(AVATags::Downed), FGameplayTag(AVATags::Overloaded), FGameplayTag(AVATags::Attacking), FGameplayTag(AVATags::Dodging), FGameplayTag(AVATags::Busy), FGameplayTag(AVATags::Dead) })
	{
		if (Combat->HasState(Tag))
		{
			return false;
		}
	}
	return GetCharacterMovement()->IsMovingOnGround();
}

void AAVAHero::Warp(const FVector& Location, float Yaw)
{
	Combat->CancelAction();
	ClearLock();
	const float Half = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	SetActorLocationAndRotation(Location + FVector(0.f, 0.f, Half + 4.f), FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	GetCharacterMovement()->StopMovementImmediately();
	if (IsPlayer())
	{
		GetController()->SetControlRotation(FRotator(-10.f, Yaw, 0.f));
	}
}

bool AAVAHero::IsPlayer() const
{
	return IsPlayerControlled();
}

bool AAVAHero::IsUnderControl() const
{
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	return GM && GM->IsPlayable();
}

// ------------------------------------------------------------------ อินพุต (Enhanced Input เท่านั้น)
void AAVAHero::NotifyControllerChanged()
{
	Super::NotifyControllerChanged();
	const AAVAPlayerController* PC = Cast<AAVAPlayerController>(GetController());
	if (!PC || !PC->GetLocalPlayer())
	{
		return;
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		if (PC->HeroMapping && !Subsystem->HasMappingContext(PC->HeroMapping))
		{
			Subsystem->AddMappingContext(PC->HeroMapping, 0);
		}
	}
}

void AAVAHero::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	const AAVAPlayerController* PC = Cast<AAVAPlayerController>(GetController());
	if (!Input || !PC)
	{
		return;
	}
	Input->BindAction(PC->MoveAction, ETriggerEvent::Triggered, this, &AAVAHero::OnMove);
	Input->BindAction(PC->MoveAction, ETriggerEvent::Completed, this, &AAVAHero::OnMoveEnd);
	Input->BindAction(PC->LookAction, ETriggerEvent::Triggered, this, &AAVAHero::OnLook);
	Input->BindAction(PC->JumpAction, ETriggerEvent::Started, this, &AAVAHero::OnJump);
	Input->BindAction(PC->LightAction, ETriggerEvent::Started, this, &AAVAHero::OnLight);
	Input->BindAction(PC->HeavyAction, ETriggerEvent::Started, this, &AAVAHero::OnHeavy);
	Input->BindAction(PC->DodgeAction, ETriggerEvent::Started, this, &AAVAHero::OnDodge);
	Input->BindAction(PC->Skill1Action, ETriggerEvent::Started, this, &AAVAHero::OnSkill1);
	Input->BindAction(PC->Skill2Action, ETriggerEvent::Started, this, &AAVAHero::OnSkill2);
	Input->BindAction(PC->UltimateAction, ETriggerEvent::Started, this, &AAVAHero::OnUltimate);
	Input->BindAction(PC->BlockAction, ETriggerEvent::Started, this, &AAVAHero::OnBlockStart);
	Input->BindAction(PC->BlockAction, ETriggerEvent::Completed, this, &AAVAHero::OnBlockEnd);
	Input->BindAction(PC->SprintAction, ETriggerEvent::Started, this, &AAVAHero::OnSprintStart);
	Input->BindAction(PC->SprintAction, ETriggerEvent::Completed, this, &AAVAHero::OnSprintEnd);
	Input->BindAction(PC->LockAction, ETriggerEvent::Started, this, &AAVAHero::OnLock);
}

void AAVAHero::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (!GetController() || !IsUnderControl())
	{
		MoveInput = FVector::ZeroVector;
		return;
	}
	const FRotator Yaw(0.f, GetController()->GetControlRotation().Yaw, 0.f);
	const FVector Forward = FRotationMatrix(Yaw).GetUnitAxis(EAxis::X);
	const FVector Right = FRotationMatrix(Yaw).GetUnitAxis(EAxis::Y);
	MoveInput = (Forward * Axis.Y + Right * Axis.X).GetClampedToMaxSize(1.f);

	const bool bFree = !Combat->IsLocked() && !Combat->HasState(AVATags::Attacking) && !Combat->HasState(AVATags::Dodging) && !Combat->HasState(AVATags::Rescuing);
	if (bFree)
	{
		AddMovementInput(MoveInput);
	}
}

void AAVAHero::OnMoveEnd(const FInputActionValue& Value)
{
	MoveInput = FVector::ZeroVector;
}

void AAVAHero::OnLook(const FInputActionValue& Value)
{
	if (IsUnderControl())
	{
		const FVector2D Axis = Value.Get<FVector2D>();
		AddControllerYawInput((float)Axis.X);
		AddControllerPitchInput((float)Axis.Y);
	}
}

void AAVAHero::OnJump() { Press(EAVAAction::Jump); }
void AAVAHero::OnLight() { Press(EAVAAction::Light); }
void AAVAHero::OnHeavy() { Press(EAVAAction::Heavy); }
void AAVAHero::OnDodge() { Press(EAVAAction::Dodge); }
void AAVAHero::OnSkill1() { Press(EAVAAction::Skill1); }
void AAVAHero::OnSkill2() { Press(EAVAAction::Skill2); }
void AAVAHero::OnUltimate() { Press(EAVAAction::Ultimate); }

void AAVAHero::OnBlockStart()
{
	bWantsBlock = true;
	BlockStart = GetWorld()->GetTimeSeconds();
}

void AAVAHero::OnBlockEnd()
{
	bWantsBlock = false;
}

void AAVAHero::OnLock()
{
	if (!IsUnderControl())
	{
		return;
	}
	if (LockTarget.IsValid())
	{
		ClearLock();
		return;
	}
	LockTarget = FindTarget(1900.f, Camera->GetForwardVector());
	if (LockTarget.IsValid())
	{
		AVA::PlayUI(this, TEXT("lock"), 0.5f);
	}
}

void AAVAHero::ClearLock()
{
	LockTarget = nullptr;
}

void AAVAHero::Press(EAVAAction Action)
{
	if (IsUnderControl() && Combat->IsAlive() && Combat->RequestAction(Action))
	{
		Execute(Action);
	}
}

void AAVAHero::HandleBufferedAction(EAVAAction Action)
{
	if (!IsPlayer() || IsUnderControl())
	{
		Execute(Action);
	}
}

// ------------------------------------------------------------------ การกระทำ
bool AAVAHero::Execute(EAVAAction Action)
{
	const UAVAMoveSet* M = Combat->MoveSet;
	if (!M)
	{
		return false;
	}
	const bool bAir = GetCharacterMovement()->IsFalling();
	const double Now = GetWorld()->GetTimeSeconds();
	bool bDone = false;
	switch (Action)
	{
	case EAVAAction::Light:
		if (bAir)
		{
			AimAssist();
			bDone = Combat->PlayAttack(M->Air);
			if (bDone)
			{
				// ลอยค้างเล็กน้อยแล้วพุ่งลงเข้าหาเป้า
				LaunchCharacter(FVector(GetActorForwardVector().X * 260.f, GetActorForwardVector().Y * 260.f, 140.f), true, true);
			}
			bLastWasLight = false;
		}
		else if (M->Combo.Num() > 0)
		{
			const bool bChain = bLastWasLight && Now - LastAttackAt < 1.05;
			const int32 Next = bChain ? (ComboIndex + 1) % M->Combo.Num() : 0;
			AimAssist();
			bDone = Combat->PlayAttack(M->Combo[Next], Hero == EAVAHero::Min ? 1.08f : 1.f);
			if (bDone)
			{
				ComboIndex = Next;
				bLastWasLight = true;
			}
		}
		if (bDone)
		{
			AVA::PlayAt(this, TEXT("whoosh1"), GetActorLocation(), 0.5f, 1.f + 0.06f * ComboIndex);
		}
		break;

	case EAVAAction::Heavy:
		if (bAir)
		{
			return Execute(EAVAAction::Light);
		}
		AimAssist();
		bDone = Combat->PlayAttack(M->Heavy);
		bLastWasLight = false;
		if (bDone)
		{
			AVA::PlayAt(this, TEXT("whoosh2"), GetActorLocation(), 0.6f, 0.9f);
		}
		break;

	case EAVAAction::Skill1:
		bDone = !bAir && UsePower(M->Skill1);
		break;

	case EAVAAction::Skill2:
		bDone = !bAir && UsePower(M->Skill2);
		break;

	case EAVAAction::Ultimate:
	{
		AAVAGameMode* GM = AAVAGameMode::Get(this);
		if (!bAir && GM && !Combat->HasState(AVATags::Suppressed))
		{
			if (GM->Sync < 100.f)
			{
				GM->Toast(TEXT("เกจซิงก์ยังไม่เต็ม"));
			}
			else if (UsePower(M->Ultimate))
			{
				GM->Sync = 0.f;
				bUltimateRunning = true;
				bDone = true;
			}
		}
		else if (Combat->HasState(AVATags::Suppressed))
		{
			bDone = UsePower(M->Ultimate);
		}
		break;
	}

	case EAVAAction::Dodge:
	{
		if (bAir || !Combat->SpendStamina(16.f))
		{
			break;
		}
		const FVector Wish = MoveInput.GetSafeNormal2D();
		UAnimMontage* Montage = M->Roll;
		Combat->ActionDirection = FVector::ZeroVector;
		if (Wish.IsNearlyZero())
		{
			Montage = M->DodgeBack;
		}
		else if (LockTarget.IsValid() || !IsPlayer())
		{
			const float Side = (float)FVector::DotProduct(Wish, GetActorRightVector());
			const float Fwd = (float)FVector::DotProduct(Wish, GetActorForwardVector());
			if (FMath::Abs(Side) > 0.6f)
			{
				Montage = Side > 0.f ? M->DodgeRight : M->DodgeLeft;
			}
			else if (Fwd < 0.f)
			{
				Montage = M->DodgeBack;
			}
		}
		if (Montage == M->Roll)
		{
			FaceDirection(Wish, 0.f, 0.f);
			Combat->ActionDirection = Wish;
		}
		Combat->LungeTarget = nullptr;
		bDone = Combat->PlayAction(Montage, AVATags::Dodging);
		bLastWasLight = false;
		AVA::PlayAt(this, TEXT("roll"), GetActorLocation(), 0.5f);
		return bDone;
	}

	case EAVAAction::Jump:
		if (!bAir && !Combat->HasState(AVATags::Blocking))
		{
			if (Combat->HasState(AVATags::Attacking) || Combat->HasState(AVATags::Busy) || Combat->HasState(AVATags::Dodging))
			{
				Combat->CancelAction();
			}
			Jump();
			AVA::PlayAt(this, TEXT("jump"), GetActorLocation(), 0.4f);
			return true;
		}
		break;

	default:
		break;
	}
	if (bDone)
	{
		LastAttackAt = Now;
	}
	return bDone;
}

/** ใช้พลังอิมพรินต์: ติดปลอกในที่สาธารณะ = เสียงเตือนแทน */
bool AAVAHero::UsePower(UAVAAttackData* Attack)
{
	if (!IsValid(Attack))
	{
		return false;
	}
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (Combat->HasState(AVATags::Suppressed))
	{
		AVA::PlayAt(this, TEXT("band_alarm"), GetActorLocation(), 0.8f);
		SetGlow(AVA::Red, 6.f);
		FlashColor(AVA::Red, 0.5f);
		if (Combat->MoveSet && !Combat->HasState(AVATags::Busy))
		{
			Combat->PlayAction(Combat->MoveSet->IdleBand, AVATags::Busy);
		}
		if (GM)
		{
			GM->BandAlarm();
		}
		return false;
	}
	if (ExhaustTime > 0.f)
	{
		return false;
	}
	AimAssist();
	if (!Combat->PlayAttack(Attack))
	{
		return false;
	}
	ChargeAtRelease = Charge;
	bLastWasLight = false;
	AddRecoil(Attack->RecoilCost);
	return true;
}

void AAVAHero::AddRecoil(float Amount)
{
	float Scale = bUnleashed ? 1.7f : 1.f;
	if (const UAVAGameInstance* GI = GetGameInstance<UAVAGameInstance>())
	{
		Scale *= 1.f - 0.12f * GI->UpgradeLevel(TEXT("vent"));
	}
	Recoil = FMath::Clamp(Recoil + Amount * Scale, 0.f, 100.f);
}

/** Recoil เต็ม: ปลอกข้อมือช็อตเจ้าของ แรงที่ค้างอยู่ระเบิดออกรอบตัว ทำของพังด้วย */
void AAVAHero::Overload()
{
	Recoil = 35.f;
	AVA::PlayAt(this, TEXT("overload"), GetActorLocation(), 1.f);
	AAVAFx::Shockwave(this, GetActorLocation() - FVector(0, 0, 86.f), AVA::Orange, 420.f, 0.6f);
	FAVAHit H = MakeHit(16.f + Charge * 0.25f);
	H.bKnockdown = true;
	AVA::RadialHit(this, GetActorLocation(), 420.f, H, 900.f);
	Charge = 0.f;
	Combat->Heal(-12.f);
	bUltimateRunning = false;
	if (Hero == EAVAHero::Pokpong)
	{
		if (Combat->MoveSet && Combat->IsAlive())
		{
			Combat->PlayAction(Combat->MoveSet->Overload, AVATags::Overloaded);
		}
	}
	else
	{
		ExhaustTime = 4.5f; // มินไม่ช็อตค้าง แต่หมดลมจนเดินแทบไม่ไหว
	}
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->NotifyOverload(this);
	}
}

AActor* AAVAHero::FindTarget(float Range, const FVector& Prefer) const
{
	TArray<AActor*> Found;
	AVA::GatherTargets(this, EAVATeam::Students, Found);
	AActor* Best = nullptr;
	float BestScore = -MAX_flt;
	const FVector Dir = Prefer.GetSafeNormal2D();
	for (AActor* A : Found)
	{
		const FVector To = A->GetActorLocation() - GetActorLocation();
		const float Dist = (float)To.Size2D();
		if (Dist > Range)
		{
			continue;
		}
		const float Facing = Dir.IsNearlyZero() ? 0.f : (float)FVector::DotProduct(To.GetSafeNormal2D(), Dir);
		const float Score = Facing * 0.9f - Dist / Range;
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = A;
		}
	}
	return Best;
}

/** หันเข้าหาเป้าที่ใกล้และตรงทิศที่กด ก่อนเริ่มท่า */
void AAVAHero::AimAssist()
{
	const FVector Wish = MoveInput.IsNearlyZero() ? GetActorForwardVector() : MoveInput;
	AActor* T = LockTarget.IsValid() ? LockTarget.Get() : (IsPlayer() ? FindTarget(480.f, Wish) : AiTarget.Get());
	if (IsPlayer() && !LockTarget.IsValid() && T && !MoveInput.IsNearlyZero())
	{
		// ผู้เล่นตั้งใจกดไปทางอื่น: เคารพทิศที่กด
		const FVector To = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		if (FVector::DotProduct(To, Wish.GetSafeNormal2D()) < 0.2f)
		{
			T = nullptr;
		}
	}
	Combat->LungeTarget = T;
	const FVector Dir = T ? T->GetActorLocation() - GetActorLocation() : Wish;
	FaceDirection(Dir, 0.f, 0.f);
	Combat->ActionDirection = GetActorForwardVector();
}

FAVAHit AAVAHero::MakeHit(float Damage) const
{
	FAVAHit H;
	H.Damage = Damage * Combat->DamageScale;
	H.Hitstop = 0.08f;
	H.Team = EAVATeam::Students;
	H.Attacker = const_cast<AAVAHero*>(this);
	return H;
}

// ------------------------------------------------------------------ จังหวะปล่อยพลังจาก AN_AVAEvent
void AAVAHero::HandleAnimEvent(FName EventName)
{
	const FVector Feet = GetActorLocation() - FVector(0, 0, 86.f);
	const FLinearColor Color = Hero == EAVAHero::Pokpong ? AVA::Orange : AVA::Cyan;
	if (EventName == TEXT("SkillStart"))
	{
		// พุ่งชน: แรงที่ซับไว้เพิ่มดาเมจ
		AVA::PlayAt(this, TEXT("whoosh2"), GetActorLocation(), 0.8f, 0.75f);
		AAVAFx::Shockwave(this, Feet, Color, 160.f, 0.3f);
	}
	else if (EventName == TEXT("Charge"))
	{
		AVA::PlayAt(this, TEXT("charge"), GetActorLocation(), 0.9f);
		AAVAFx::Telegraph(this, Feet, Color, 90.f, 0.45f);
		FlashColor(Color, 0.8f);
	}
	else if (EventName == TEXT("Shoot"))
	{
		ShootWind();
	}
	else if (EventName == TEXT("AirBurst"))
	{
		AVA::PlayAt(this, TEXT("wave"), GetActorLocation(), 0.5f, 1.3f);
		AAVAFx::Slash(this, GetActorLocation(), GetActorRotation(), Color, 230.f);
		WindDeflect(260.f);
	}
	else if (EventName == TEXT("Release"))
	{
		Release();
	}
}

void AAVAHero::Release()
{
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	const UAVAAttackData* Attack = Combat->GetCurrentAttack();
	if (!Attack)
	{
		return;
	}
	const FVector Feet = GetActorLocation() - FVector(0, 0, 86.f);
	const FVector Fwd = GetActorForwardVector();
	const bool bPok = Hero == EAVAHero::Pokpong;
	FAVAHit H = MakeHit(Attack->BaseDamage * Attack->DamageMultiplier);
	H.Hitstop = Attack->HitstopDuration;
	int32 Hits = 0;

	if (bUltimateRunning)
	{
		bUltimateRunning = false;
		const float R = bPok ? 760.f : 900.f;
		H.bKnockdown = bPok;
		H.bLaunch = !bPok;
		if (bPok)
		{
			H.Damage += Charge * 0.9f;
			Charge = 0.f;
		}
		AVA::PlayAt(this, TEXT("ult"), GetActorLocation(), 1.f);
		AAVAFx::Shockwave(this, Feet, bPok ? AVA::Orange : AVA::Cyan, R, 0.8f);
		if (bPok)
		{
			AAVAFx::Debris(this, Feet, 16, 0.6f, 800.f);
		}
		else
		{
			for (int32 i = 0; i < 6; ++i)
			{
				AAVAFx::Slash(this, Feet + FVector(0, 0, 30.f + 55.f * i), FRotator(0.f, i * 67.f, 0.f), AVA::Cyan, R * (0.35f + 0.1f * i));
			}
			WindDeflect(R);
		}
		Hits = AVA::RadialHit(this, GetActorLocation(), R, H, Attack->KnockbackForce);
		if (GM)
		{
			GM->SlowMotion(0.25f, 0.45f);
		}
	}
	else if (bPok)
	{
		// ทุบพื้น: ปล่อยแรงที่สะสมจากการรับการ์ด
		const float K = Charge / 100.f;
		const float R = FMath::Lerp(300.f, 540.f, K);
		H.Damage += 46.f * K;
		H.bKnockdown = true;
		Charge = 0.f;
		AVA::PlayAt(this, TEXT("slam"), GetActorLocation(), 1.f, FMath::Lerp(1.1f, 0.8f, K));
		AAVAFx::Shockwave(this, Feet + Fwd * 60.f, AVA::Orange, R, 0.5f);
		AAVAFx::Debris(this, Feet + Fwd * 60.f, 6 + FMath::RoundToInt(8.f * K), 0.4f, 620.f);
		Hits = AVA::RadialHit(this, GetActorLocation() + Fwd * 60.f, R, H, Attack->KnockbackForce);
	}
	else
	{
		// คลื่นลม: ผลักเป็นกรวยด้านหน้า ปัดกระสุน และเติมแรงให้ปกป้องที่ตั้งการ์ดอยู่
		AVA::PlayAt(this, TEXT("wave"), GetActorLocation(), 0.9f);
		for (int32 i = 0; i < 3; ++i)
		{
			AAVAFx::Slash(this, GetActorLocation() + Fwd * (70.f + 130.f * i) - FVector(0, 0, 25.f), GetActorRotation(), AVA::Cyan, 200.f + 110.f * i);
		}
		WindDeflect(620.f);
		Hits = AVA::RadialHit(this, GetActorLocation(), 620.f, H, Attack->KnockbackForce, Fwd, 0.45f);
		if (AAVAHero* Partner = GM ? GM->GetPartner(this) : nullptr)
		{
			const FVector To = Partner->GetActorLocation() - GetActorLocation();
			if (Partner->Combat->HasState(AVATags::Blocking) && To.Size2D() < 620.f && FVector::DotProduct(To.GetSafeNormal2D(), Fwd) > 0.45f)
			{
				Partner->Charge = FMath::Min(100.f, Partner->Charge + 45.f);
				Partner->FlashColor(AVA::Orange, 0.8f);
				GM->AddTeamwork(8.f, TEXT("ลมส่งแรง!"), Partner->GetAimPoint());
			}
		}
	}
	Combat->ShakeCamera(Attack);
	if (Hits > 0)
	{
		Combat->Hitstop(Attack->HitstopDuration);
	}
	if (GM && Hits > 0)
	{
		GM->NotifyHeroHit(this, nullptr, H.Damage, Hits);
	}
}

void AAVAHero::ShootWind()
{
	const UAVAAttackData* Attack = Combat->GetCurrentAttack();
	if (!Attack)
	{
		return;
	}
	const FVector From = GetMesh()->GetSocketLocation(TEXT("hand_r")) + GetActorForwardVector() * 25.f;
	AActor* T = LockTarget.IsValid() ? LockTarget.Get() : (IsPlayer() ? FindTarget(2600.f, Camera->GetForwardVector()) : AiTarget.Get());
	FVector Dir = GetActorForwardVector();
	if (const IAVAHittable* H = Cast<IAVAHittable>(T))
	{
		Dir = H->GetAimPoint() - From;
		FaceDirection(Dir, 0.f, 0.f);
	}
	FAVAHit H = MakeHit(Attack->BaseDamage * Attack->DamageMultiplier);
	H.Knockback = Dir.GetSafeNormal() * Attack->KnockbackForce;
	H.Hitstop = Attack->HitstopDuration;
	AAVAProjectile::Launch(this, From, Dir, H, 2700.f, AVA::Cyan, 1.f, T);
	AVA::PlayAt(this, TEXT("shoot"), From, 0.6f);
}

void AAVAHero::WindDeflect(float Range)
{
	for (TActorIterator<AAVAProjectile> It(GetWorld()); It; ++It)
	{
		if (It->GetProjectileTeam() == EAVATeam::Machines && FVector::Dist(It->GetActorLocation(), GetActorLocation()) < Range)
		{
			AActor* T = FindTarget(2600.f, GetActorForwardVector());
			It->Deflect(this, T ? T->GetActorLocation() - It->GetActorLocation() : GetActorForwardVector());
		}
	}
}

void AAVAHero::HandleHitLanded(const FAVAHit& InHit, AActor* Target)
{
	const bool bProp = !Cast<APawn>(Target);
	const FLinearColor Color = Hero == EAVAHero::Pokpong ? AVA::Orange : AVA::Cyan;
	AAVAFx::Impact(this, InHit.Point, InHit.Knockback.GetSafeNormal(), Color, InHit.Damage / 16.f);
	AVA::PlayAt(this, InHit.Damage > 17.f ? TEXT("hit_heavy") : TEXT("hit_light"), InHit.Point, 0.8f);
	Combat->ShakeCamera(Combat->GetCurrentAttack());
	if (const UAVAMoveSet* M = Combat->MoveSet)
	{
		// พุ่งชนใช้แรงสะสม: ตัวแรกที่โดนรับดาเมจเพิ่ม
		if (Hero == EAVAHero::Pokpong && Charge > 5.f && Combat->GetCurrentAttack() == M->Skill1)
		{
			FAVAHit Extra = MakeHit(Charge * 0.4f);
			Extra.Point = InHit.Point;
			Extra.Knockback = InHit.Knockback;
			Extra.bKnockdown = true;
			Charge = 0.f;
			if (IAVAHittable* H = Cast<IAVAHittable>(Target))
			{
				H->ReceiveHit(Extra);
			}
			AAVAFx::Shockwave(this, InHit.Point - FVector(0, 0, 80.f), AVA::Orange, 260.f, 0.35f);
		}
	}
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (GM && !bProp)
	{
		GM->NotifyHeroHit(this, Target, InHit.Damage, 1);
	}
}

// ------------------------------------------------------------------ รับการโจมตี
bool AAVAHero::ReceiveHit(const FAVAHit& InHit)
{
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (!Combat->IsAlive() || !GM || !GM->IsFighting())
	{
		return false;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Combat->HasState(AVATags::Invincible))
	{
		if (Combat->HasState(AVATags::Dodging) && Now - LastPerfect > 0.6)
		{
			LastPerfect = Now;
			GM->AddSync(10.f);
			GM->Float(GetAimPoint() + FVector(0, 0, 60.f), TEXT("หลบเฉียด!"), AVA::Cyan, 1.1f);
			if (IsPlayer())
			{
				GM->SlowMotion(0.3f, 0.35f);
			}
		}
		return false;
	}
	const AActor* From = InHit.Attacker;
	const FVector ToAttacker = From ? (From->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : -InHit.Knockback.GetSafeNormal2D();
	const bool bFacing = FVector::DotProduct(GetActorForwardVector(), ToAttacker) > 0.2f;
	if (Combat->HasState(AVATags::Blocking) && bFacing && !InHit.bUnblockable)
	{
		const bool bPerfect = Now - BlockStart < PerfectBlockWindow;
		const float Absorb = InHit.Damage * (Hero == EAVAHero::Pokpong ? 1.7f : 0.6f) * (bPerfect ? 1.8f : 1.f);
		if (Hero == EAVAHero::Pokpong)
		{
			Charge = FMath::Min(100.f, Charge + Absorb);
		}
		AVA::PlayAt(this, TEXT("block"), GetActorLocation(), 0.9f, bPerfect ? 1.35f : 1.f);
		AAVAFx::Impact(this, InHit.Point, ToAttacker, bPerfect ? FLinearColor::White : AVA::Gold, bPerfect ? 1.8f : 1.f);
		Combat->Hitstop(bPerfect ? 0.12f : 0.05f);
		if (bPerfect)
		{
			GM->AddSync(8.f);
			GM->Float(GetAimPoint() + FVector(0, 0, 60.f), TEXT("การ์ดเป๊ะ!"), AVA::Gold, 1.2f);
			if (AAVARobot* R = Cast<AAVARobot>(InHit.Attacker))
			{
				R->Stagger(45.f);
			}
			return true;
		}
		Combat->Heal(-InHit.Damage * BlockDamageTaken);
		if (Combat->SpendStamina(InHit.Damage * 1.1f))
		{
			if (Combat->MoveSet && Combat->IsAlive())
			{
				Combat->PlayAction(Combat->MoveSet->BlockHit, AVATags::Busy);
			}
			LaunchCharacter(InHit.Knockback * 0.35f, true, false);
			return true;
		}
		// stamina หมด: การ์ดแตก
		Combat->Stamina = 0.f;
		Combat->SetState(AVATags::Blocking, false);
		bWantsBlock = false;
		GM->Float(GetAimPoint(), TEXT("การ์ดแตก"), AVA::Red, 1.1f);
	}
	const float Taken = InHit.Damage * (bUnleashed ? 1.15f : 1.f) * (IsPlayer() ? 1.f : 0.55f);
	if (!Combat->ApplyHit(InHit, Taken))
	{
		return false;
	}
	FlashColor(AVA::Red, 0.8f);
	bUltimateRunning = false;
	Combat->SetState(AVATags::Blocking, false);
	if (Hero == EAVAHero::Pokpong)
	{
		Charge = FMath::Min(100.f, Charge + InHit.Damage * 0.4f);
	}
	AVA::PlayAt(this, TEXT("hit_heavy"), GetActorLocation(), 0.7f, 0.85f);
	GM->NotifyHeroHurt(this, Taken);
	return true;
}

void AAVAHero::HandleDeath()
{
	ClearLock();
	DownedTime = 0.f;
	ReviveProgress = 0.f;
	bUltimateRunning = false;
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->NotifyHeroDown(this);
	}
}

void AAVAHero::ReviveFrom(AAVAHero* Helper)
{
	Combat->Revive(0.45f);
	Recoil = FMath::Min(Recoil, 40.f);
	ReviveProgress = 0.f;
	if (Combat->MoveSet)
	{
		Combat->PlayAction(Combat->MoveSet->GetUp, AVATags::Downed);
	}
	AVA::PlayAt(this, TEXT("rescue"), GetActorLocation(), 0.9f);
	AAVAFx::Shockwave(this, GetActorLocation() - FVector(0, 0, 86.f), AVA::Cyan, 200.f, 0.5f);
}

// ------------------------------------------------------------------ Tick
void AAVAHero::BecomeCompanion()
{
	MoveInput = FVector::ZeroVector;
	bWantsBlock = false;
	bSprint = false;
	Combat->SetState(AVATags::Blocking, false);
	ClearLock();
	if (!GetController())
	{
		SpawnDefaultController();
	}
}

bool AAVAHero::WantsCombatStance() const
{
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	return LockTarget.IsValid() || AiTarget.IsValid() || (GM && GM->IsFighting() && GM->EnemiesAlive() > 0);
}

void AAVAHero::UpdateBaseAnimation()
{
	const UAVAMoveSet* M = Combat->MoveSet;
	if (M && ExhaustTime > 0.f && GetCharacterMovement()->IsMovingOnGround() && GetVelocity().Size2D() < 25.f)
	{
		Base(M->Exhausted);
		return;
	}
	Super::UpdateBaseAnimation();
}

void AAVAHero::TickPower(float DeltaTime)
{
	const bool bQuiet = GetWorld()->GetTimeSeconds() - LastAttackAt > 1.2;
	if (Recoil >= 100.f && Combat->IsAlive() && !bUltimateRunning)
	{
		Overload();
	}
	Recoil = FMath::Max(0.f, Recoil - DeltaTime * (bQuiet ? 9.f : 3.f));
	Charge = FMath::Max(0.f, Charge - DeltaTime * 1.2f);
	ExhaustTime = FMath::Max(0.f, ExhaustTime - DeltaTime);

	// ไฟปลอกข้อมือบอกระดับ Recoil: ฟ้า → ส้ม → แดงกะพริบ
	const float K = Recoil / 100.f;
	FLinearColor Band = FMath::Lerp(AVA::Cyan, AVA::Orange, FMath::Clamp(K * 1.6f, 0.f, 1.f));
	float Strength = 2.5f + 2.f * K + 3.f * Charge / 100.f;
	if (K > 0.7f)
	{
		Band = AVA::Red;
		Strength = 4.f + 3.f * FMath::Sin((float)GetWorld()->GetTimeSeconds() * 14.f);
	}
	if (Combat->HasState(AVATags::Suppressed) && !Combat->HasState(AVATags::Busy))
	{
		Band = FLinearColor(0.1f, 0.35f, 0.5f);
		Strength = 1.f;
	}
	if (!(Combat->HasState(AVATags::Suppressed) && Combat->HasState(AVATags::Busy)))
	{
		SetGlow(Band, Strength);
	}
}

void AAVAHero::Tick(float DeltaTime)
{
	TickPower(DeltaTime);
	if (!Combat->IsAlive())
	{
		DownedTime += DeltaTime;
		Super::Tick(DeltaTime);
		return;
	}
	if (LockTarget.IsValid())
	{
		const IAVAHittable* H = Cast<IAVAHittable>(LockTarget.Get());
		if (!H || !H->IsTargetable() || DistanceTo2D(LockTarget.Get()) > 2600.f)
		{
			LockTarget = FindTarget(1300.f, GetActorForwardVector());
		}
	}
	const bool bCanGuard = bWantsBlock && (!IsPlayer() || IsUnderControl()) && !Combat->IsLocked() && !Combat->HasState(AVATags::Attacking)
		&& !Combat->HasState(AVATags::Dodging) && GetCharacterMovement()->IsMovingOnGround();
	const bool bKeep = bWantsBlock && Combat->HasState(AVATags::Blocking) && Combat->HasState(AVATags::Busy);
	Combat->SetState(AVATags::Blocking, bCanGuard || bKeep);

	if (IsPlayer())
	{
		TickPlayer(DeltaTime);
	}
	else
	{
		TickCompanion(DeltaTime);
	}

	UCharacterMovementComponent* Move = GetCharacterMovement();
	const AActor* Focus = IsPlayer() ? LockTarget.Get() : AiTarget.Get();
	const bool bStrafe = Focus && !bSprint && !Combat->HasState(AVATags::Dodging);
	Move->bOrientRotationToMovement = !bStrafe && !Combat->HasState(AVATags::Attacking) && !Combat->HasState(AVATags::Dodging);
	if (bStrafe && !Combat->HasState(AVATags::Attacking) && !Combat->IsLocked())
	{
		FaceDirection(Focus->GetActorLocation() - GetActorLocation(), DeltaTime, 720.f);
	}
	float Speed = bSprint && Combat->Stamina > 1.f ? SprintSpeed : (bStrafe ? StrafeSpeed : RunSpeed);
	if (Combat->HasState(AVATags::Blocking))
	{
		Speed = 95.f;
	}
	if (ExhaustTime > 0.f)
	{
		Speed = 110.f;
	}
	Move->MaxWalkSpeed = Speed;
	Super::Tick(DeltaTime);
}

void AAVAHero::TickPlayer(float DeltaTime)
{
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (bSprint && GM && GM->IsFighting() && GetVelocity().Size2D() > 500.f)
	{
		Combat->Stamina = FMath::Max(0.f, Combat->Stamina - DeltaTime * 32.f);
	}
	if (LockTarget.IsValid() && GetController())
	{
		// กล้องตามเป้าแบบนุ่ม ๆ
		const FVector Eye = SpringArm->GetComponentLocation();
		const IAVAHittable* H = Cast<IAVAHittable>(LockTarget.Get());
		FRotator Goal = ((H ? H->GetAimPoint() : LockTarget->GetActorLocation()) - Eye).Rotation();
		Goal.Pitch = FMath::Clamp(Goal.Pitch - 9.f, -35.f, 18.f);
		Goal.Roll = 0.f;
		GetController()->SetControlRotation(FMath::RInterpTo(GetController()->GetControlRotation(), Goal, DeltaTime, 7.f));
	}
	// วิ่งเร็ว = มุมกว้างขึ้นนิด, อัลติ = ถอยกล้อง
	const float Fov = (bSprint && GetVelocity().Size2D() > 560.f) ? 79.f : 72.f;
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Fov, DeltaTime, 5.f));
	float Arm = bUltimateRunning ? 560.f : 390.f;
	if (const AAVACharacterBase* Big = Cast<AAVACharacterBase>(LockTarget.Get()))
	{
		Arm += 190.f * FMath::Max(0.f, (float)Big->GetActorScale3D().X - 1.2f);
	}
	SpringArm->TargetArmLength = FMath::FInterpTo(SpringArm->TargetArmLength, Arm, DeltaTime, 5.f);
}

/** คู่หู AI: ตามผู้เล่น ช่วยสู้ หลบท่าง้าง ช่วยชุบ และไม่ใช้พลังจน Overload */
void AAVAHero::TickCompanion(float DeltaTime)
{
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	AAVAHero* Lead = GM ? GM->GetPartner(this) : nullptr;
	if (!Lead || !GM->IsPlayable())
	{
		bWantsBlock = false;
		return;
	}
	AiThink -= DeltaTime;
	AiPause -= DeltaTime;
	bSprint = false;

	if (!Lead->Combat->IsAlive())
	{
		// วิ่งไปชุบ (ตัวนับอยู่ที่ GameMode)
		AiTarget = nullptr;
		bSprint = DistanceTo2D(Lead) > 260.f;
		if (DistanceTo2D(Lead) > 105.f && !Combat->IsLocked())
		{
			AddMovementInput((Lead->GetActorLocation() - GetActorLocation()).GetSafeNormal2D());
		}
		return;
	}
	if (AiThink <= 0.f)
	{
		AiThink = FMath::FRandRange(0.3f, 0.6f);
		AiStrafe = FMath::RandBool() ? 1.f : -1.f;
		AActor* T = GM->IsFighting() ? FindTarget(1500.f, Lead->GetActorLocation() - GetActorLocation()) : nullptr;
		// ช่วยรุมเป้าที่ผู้เล่นล็อกไว้
		if (Lead->GetLockTarget() && FMath::FRand() < 0.7f)
		{
			T = Lead->GetLockTarget();
		}
		AiTarget = (T && FVector::Dist2D(T->GetActorLocation(), Lead->GetActorLocation()) < 1700.f) ? T : nullptr;
	}

	if (!AiTarget.IsValid())
	{
		bWantsBlock = false;
		const FVector Slot = Lead->GetActorLocation() - Lead->GetActorForwardVector() * 130.f + Lead->GetActorRightVector() * 150.f;
		const FVector To = Slot - GetActorLocation();
		const float Dist = (float)To.Size2D();
		if (Dist > 2800.f)
		{
			Warp(Slot - FVector(0, 0, 86.f), (float)Lead->GetActorRotation().Yaw);
			return;
		}
		if (Dist > 130.f && !Combat->IsLocked())
		{
			bSprint = Dist > 700.f;
			AddMovementInput(To.GetSafeNormal2D(), FMath::Clamp(Dist / 320.f, 0.35f, 1.f));
		}
		return;
	}

	AActor* T = AiTarget.Get();
	const FVector To = T->GetActorLocation() - GetActorLocation();
	const float Dist = (float)To.Size2D();
	const AAVARobot* Robot = Cast<AAVARobot>(T);
	const bool bThreat = Robot && Robot->IsTelegraphing() && Robot->DistanceTo2D(this) < 330.f * (float)Robot->GetActorScale3D().X;
	bWantsBlock = bThreat && Hero == EAVAHero::Pokpong && !Robot->IsBoss();
	if (bWantsBlock && !Combat->HasState(AVATags::Blocking))
	{
		BlockStart = GetWorld()->GetTimeSeconds() - 1.0; // AI ไม่ได้การ์ดเป๊ะฟรี ๆ
	}
	if (Combat->IsLocked() || bWantsBlock)
	{
		return;
	}
	if (bThreat && AiPause < 0.25f)
	{
		MoveInput = (-To.GetSafeNormal2D() + GetActorRightVector() * AiStrafe).GetSafeNormal2D();
		Execute(EAVAAction::Dodge);
		MoveInput = FVector::ZeroVector;
		AiPause = 0.8f;
		return;
	}
	const bool bAttacking = Combat->HasState(AVATags::Attacking);
	const float Reach = 150.f + 60.f * (float)T->GetActorScale3D().X;
	const bool bRanged = Hero == EAVAHero::Min || (T->GetActorLocation().Z - GetActorLocation().Z) > 130.f;
	if (AiPause <= 0.f)
	{
		if (Hero == EAVAHero::Min && Dist > 320.f && Dist < 1300.f && Recoil < 60.f)
		{
			Execute(EAVAAction::Skill1);
			AiPause = FMath::FRandRange(0.7f, 1.5f);
			return;
		}
		if (Dist < Reach)
		{
			if (Recoil < 45.f && FMath::FRand() < 0.16f)
			{
				Execute(EAVAAction::Skill2);
				AiPause = 1.6f;
			}
			else
			{
				Execute(ComboIndex == 2 && FMath::FRand() < 0.4f ? EAVAAction::Heavy : EAVAAction::Light);
				AiPause = ComboIndex == 3 ? FMath::FRandRange(0.9f, 1.6f) : 0.05f;
			}
			return;
		}
		if (Hero == EAVAHero::Pokpong && Dist > 380.f && Dist < 620.f && Recoil < 50.f && !bRanged)
		{
			Execute(EAVAAction::Skill1);
			AiPause = 1.8f;
			return;
		}
	}
	if (!bAttacking)
	{
		const float Want = Hero == EAVAHero::Min && AiPause > 0.f ? 520.f : Reach * 0.8f;
		if (Dist > Want)
		{
			bSprint = Dist > 750.f;
			AddMovementInput(To.GetSafeNormal2D());
		}
		else if (AiPause > 0.2f)
		{
			AddMovementInput(GetActorRightVector() * AiStrafe, 0.7f);
		}
	}
}
