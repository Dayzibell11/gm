#include "Characters/AVARobot.h"
#include "AIController.h"
#include "Characters/AVAHero.h"
#include "Combat/AVACombatData.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/AVAGameMode.h"
#include "Core/AVATags.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "World/AVAFx.h"
#include "World/AVAProjectile.h"

AAVARobot::AAVARobot()
{
	Combat->Team = EAVATeam::Machines;
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 360.f, 0.f);
	GetCharacterMovement()->MaxAcceleration = 1400.f;
}

void AAVARobot::SetupRobot(bool bInBoss, int32 Rank, float Difficulty)
{
	bBoss = bInBoss;
	SetupLook(bBoss ? TEXT("SK_Kerberos") : TEXT("SK_Sentinel"), TEXT("Robot"), bBoss ? 0.45f : 0.36f);
	SetActorScale3D(FVector(bBoss ? 1.95f : 1.12f + 0.1f * Rank));
	Combat->MaxHealth = (bBoss ? 1150.f : 78.f + 46.f * Rank) * Difficulty;
	Combat->Health = Combat->MaxHealth;
	Combat->DamageScale = (bBoss ? 1.15f : 0.85f + 0.15f * Rank) * FMath::Sqrt(Difficulty);
	Combat->bSuperArmor = bBoss;
	PoiseMax = Poise = bBoss ? 170.f : 45.f + 25.f * Rank;
	ChaseSpeed = bBoss ? 300.f : 235.f + 25.f * Rank;
	AttackInterval = (bBoss ? 1.5f : 2.0f) / FMath::Sqrt(Difficulty);
	Cooldown = FMath::FRandRange(0.4f, 1.5f);
	Side = FMath::RandBool() ? 1.f : -1.f;
	GlowColor = bBoss ? AVA::Red : AVA::Cyan;
	SetGlow(GlowColor, 3.f);
	if (Rank > 0 && !bBoss)
	{
		TintSlots(TEXT("BotAccent"), FLinearColor(1.f, 0.25f, 0.3f));
	}
}

void AAVARobot::Roar()
{
	if (Combat->MoveSet)
	{
		Combat->PlayAction(Combat->MoveSet->Victory, AVATags::Busy);
	}
}

void AAVARobot::SetPhaseTwo()
{
	bPhaseTwo = true;
	Rate = 1.18f;
	AttackInterval *= 0.75f;
	Roar();
}

void AAVARobot::Stagger(float Amount)
{
	if (StunTime > 0.f || !Combat->IsAlive())
	{
		return;
	}
	Poise -= Amount;
	if (Poise > 0.f)
	{
		return;
	}
	Poise = PoiseMax;
	StunTime = bBoss ? 4.2f : 1.8f;
	bTelegraph = false;
	Combat->CancelAction();
	AVA::PlayAt(this, TEXT("break"), GetActorLocation(), 0.9f, 1.3f);
	AAVAFx::Shockwave(this, GetActorLocation() - FVector(0, 0, 80.f * GetActorScale3D().Z), AVA::Gold, 260.f, 0.4f);
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->Float(GetAimPoint(), TEXT("เสียหลัก!"), AVA::Gold, 1.3f);
	}
}

bool AAVARobot::ReceiveHit(const FAVAHit& InHit)
{
	const bool bHeavy = InHit.bKnockdown || InHit.bLaunch || InHit.Damage > 28.f;
	// ท่าเบาไม่ขัดจังหวะหุ่นที่กำลังง้าง ต้องใช้ท่าหนักหรือสกิล
	Combat->bSuperArmor = bBoss || (Combat->HasState(AVATags::Attacking) && !bHeavy) || StunTime > 0.f;
	const float Taken = InHit.Damage * (StunTime > 0.f ? 1.5f : 1.f);
	if (!Combat->ApplyHit(InHit, Taken))
	{
		return false;
	}
	if (bHeavy && !bBoss)
	{
		bTelegraph = false;
	}
	FlashColor(FLinearColor::White, 0.9f);
	AVA::PlayAt(this, TEXT("robot_hit"), GetActorLocation(), 0.55f);
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->FloatDamage(InHit.Point, Taken, StunTime > 0.f || bHeavy);
	}
	Stagger(InHit.Damage * (bHeavy ? 1.2f : 0.6f));
	return true;
}

AActor* AAVARobot::PickTarget() const
{
	TArray<AActor*> Found;
	AVA::GatherTargets(this, EAVATeam::Machines, Found);
	AActor* Best = nullptr;
	float BestDist = MAX_flt;
	for (AActor* A : Found)
	{
		const AAVAHero* H = Cast<AAVAHero>(A);
		// ปกป้องดึงความสนใจได้เล็กน้อยตอนตั้งการ์ด
		const float D = DistanceTo2D(A) - (H && H->Combat->HasState(AVATags::Blocking) ? 350.f : 0.f) - (H && H->IsPlayer() ? 120.f : 0.f);
		if (D < BestDist)
		{
			BestDist = D;
			Best = A;
		}
	}
	return Best;
}

/** เลี่ยงกำแพงและไม่ซ้อนกันเอง (ฉากสร้างตอนรัน จึงไม่ใช้ NavMesh) */
FVector AAVARobot::Steer(const FVector& Wish) const
{
	FVector Out = Wish.GetSafeNormal2D();
	FCollisionQueryParams Query(FName(TEXT("AVASteer")), false, this);
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	const FVector From = GetActorLocation();
	const float Radius = GetCapsuleComponent()->GetScaledCapsuleRadius();
	for (const float Angle : { 0.f, 35.f, -35.f, 70.f, -70.f, 105.f, -105.f })
	{
		const FVector Dir = Out.RotateAngleAxis(Angle * Side, FVector::UpVector);
		FHitResult Hit;
		if (!GetWorld()->SweepSingleByObjectType(Hit, From, From + Dir * (Radius + 190.f), FQuat::Identity, Objects, FCollisionShape::MakeSphere(Radius * 0.8f), Query))
		{
			Out = Dir;
			break;
		}
	}
	TArray<AActor*> Others;
	AVA::GatherTargets(this, EAVATeam::Students, Others);
	for (const AActor* A : Others)
	{
		const FVector Away = From - A->GetActorLocation();
		const float D = (float)Away.Size2D();
		if (A != this && D < 210.f && D > 1.f)
		{
			Out += Away.GetSafeNormal2D() * (1.f - D / 210.f) * 1.2f;
		}
	}
	return Out.GetSafeNormal2D();
}

void AAVARobot::StartAttack(UAVAAttackData* Attack, bool bRed)
{
	if (!Attack)
	{
		return;
	}
	bUnblockable = bRed;
	if (Combat->PlayAttack(Attack, Rate))
	{
		Combat->ActionDirection = FVector::ZeroVector;
		Combat->LungeTarget = Target;
		Cooldown = AttackInterval + FMath::FRandRange(0.f, 0.9f);
	}
}

void AAVARobot::Think(float DeltaTime)
{
	AAVAGameMode* GM = AAVAGameMode::Get(this);
	Retarget -= DeltaTime;
	if (Retarget <= 0.f || !Target.IsValid())
	{
		Retarget = FMath::FRandRange(1.f, 2.2f);
		Target = PickTarget();
	}
	const IAVAHittable* H = Cast<IAVAHittable>(Target.Get());
	if (!H || !H->IsTargetable())
	{
		Target = nullptr;
		return;
	}
	const FVector To = Target->GetActorLocation() - GetActorLocation();
	const float Dist = (float)To.Size2D();
	const float Size = (float)GetActorScale3D().X;
	if (GM && Dist > GM->AggroRange() && Combat->Health >= Combat->MaxHealth)
	{
		return; // ยังไม่เห็นใคร เฝ้าจุดเดิม
	}

	if (Combat->HasState(AVATags::Attacking))
	{
		if (bTelegraph)
		{
			FaceDirection(To, DeltaTime, bBoss ? 150.f : 190.f); // ตามเป้าได้เฉพาะช่วงง้าง
		}
		return;
	}
	if (Combat->IsLocked())
	{
		return;
	}
	FaceDirection(To, DeltaTime, 300.f);
	Cooldown -= DeltaTime;
	const UAVAMoveSet* M = Combat->MoveSet;
	const bool bTurn = GM && GM->RequestAttackTurn(this);
	if (M && Cooldown <= 0.f && bTurn)
	{
		if (Dist < 190.f * Size)
		{
			const bool bSmash = FMath::FRand() < (bBoss ? 0.5f : 0.3f);
			StartAttack(bSmash ? M->Heavy.Get() : (M->Combo.Num() > 0 ? M->Combo[0].Get() : nullptr), bSmash);
			return;
		}
		if (Dist > 380.f && Dist < 900.f && FMath::FRand() < 0.5f)
		{
			StartAttack(M->Skill1, bBoss);
			return;
		}
		if (bBoss && bPhaseTwo && Dist > 420.f)
		{
			Cooldown = AttackInterval + 1.4f;
			Roar(); // ยิงชุดที่เหตุการณ์ Roar
			return;
		}
		Cooldown = 0.25f;
	}
	const float Want = bTurn ? 135.f * Size : 420.f;
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = ChaseSpeed * (Dist > 900.f ? 1.6f : 1.f);
	if (Dist > Want)
	{
		AddMovementInput(Steer(To));
	}
	else if (!bTurn)
	{
		AddMovementInput(Steer(GetActorRightVector() * Side), 0.45f);
	}
}

void AAVARobot::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Combat->IsAlive())
	{
		DeadTime += DeltaTime;
		const float Hold = bBoss ? 6.f : 1.3f;
		if (DeadTime > Hold)
		{
			AAVAFx::Impact(this, GetActorLocation() - FVector(0, 0, 40.f), FVector::UpVector, AVA::Orange, 2.f);
			AAVAFx::Debris(this, GetActorLocation() - FVector(0, 0, 40.f), 7, 0.3f, 500.f);
			AVA::PlayAt(this, TEXT("explode"), GetActorLocation(), 0.5f);
			Destroy();
		}
		return;
	}
	GetCharacterMovement()->bOrientRotationToMovement = false;
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (StunTime > 0.f)
	{
		StunTime -= DeltaTime;
		SetGlow(AVA::Gold, 2.f + 2.f * FMath::Sin(StunTime * 18.f));
		if (StunTime <= 0.f)
		{
			SetGlow(GlowColor, 3.f);
		}
		return;
	}
	Poise = FMath::Min(PoiseMax, Poise + DeltaTime * (bBoss ? 4.f : 6.f));
	if (!Combat->HasState(AVATags::Attacking))
	{
		bTelegraph = false;
	}
	if (GM && GM->IsFighting() && GM->IsPlayable())
	{
		Think(DeltaTime);
	}
}

void AAVARobot::UpdateBaseAnimation()
{
	if (StunTime > 0.f && Combat->MoveSet && Combat->IsAlive())
	{
		Base(Combat->MoveSet->Exhausted, 0.f, 0.f, 0.12f);
		return;
	}
	const UAVAMoveSet* M = Combat->MoveSet;
	if (!M)
	{
		return;
	}
	const float Speed = (float)GetVelocity().Size2D();
	if (GetCharacterMovement()->IsFalling())
	{
		Base(M->Fall);
	}
	else if (Speed > 25.f)
	{
		Base(M->Walk, M->WalkRefSpeed, Speed);
	}
	else
	{
		Base(M->Idle);
	}
}

void AAVARobot::HandleAnimEvent(FName EventName)
{
	const FVector Feet = GetActorLocation() - FVector(0, 0, 86.f * GetActorScale3D().Z);
	if (EventName == TEXT("Telegraph"))
	{
		bTelegraph = true;
		const FLinearColor Color = bUnblockable ? AVA::Red : AVA::Orange;
		FlashColor(Color, 1.f);
		SetGlow(Color, 7.f);
		AVA::PlayAt(this, TEXT("telegraph"), GetActorLocation(), bBoss ? 0.9f : 0.55f, bUnblockable ? 0.8f : 1.f);
		AAVAFx::Telegraph(this, Feet, Color, 150.f * (float)GetActorScale3D().X, 0.55f / Rate);
	}
	else if (EventName == TEXT("Slam"))
	{
		bTelegraph = false;
		AVA::PlayAt(this, TEXT("slam"), GetActorLocation(), bBoss ? 1.f : 0.7f);
		const FVector At = Feet + GetActorForwardVector() * 110.f * GetActorScale3D().X;
		const float R = bBoss ? (bPhaseTwo ? 760.f : 560.f) : 240.f;
		AAVAFx::Shockwave(this, At, bBoss ? AVA::Red : AVA::Orange, R, 0.55f);
		AAVAFx::Debris(this, At, bBoss ? 14 : 5, 0.35f, 520.f);
		FAVAHit H;
		H.Damage = (bBoss ? 17.f : 9.f) * Combat->DamageScale;
		H.Team = EAVATeam::Machines;
		H.Attacker = this;
		H.bKnockdown = bBoss;
		H.Hitstop = 0.06f;
		// คลื่นวิ่งตามพื้น: กระโดดหลบได้ เพราะศูนย์กลางอยู่ต่ำและตรวจความสูงใน GameMode
		if (AAVAGameMode* GM = AAVAGameMode::Get(this))
		{
			GM->GroundWave(At, R, H, 700.f);
		}
		Combat->ShakeCamera(Combat->GetCurrentAttack());
	}
	else if (EventName == TEXT("Roar"))
	{
		AVA::PlayAt(this, TEXT("roar"), GetActorLocation(), 1.f);
		AAVAFx::Shockwave(this, Feet, AVA::Red, 700.f, 0.8f);
		if (bPhaseTwo)
		{
			Volley();
		}
	}
}

void AAVARobot::Volley()
{
	if (!Target.IsValid())
	{
		return;
	}
	const FVector From = GetActorLocation() + FVector(0, 0, 150.f);
	const FVector To = (Target->GetActorLocation() - From).GetSafeNormal();
	for (int32 i = -2; i <= 2; ++i)
	{
		FAVAHit H;
		H.Damage = 9.f * Combat->DamageScale;
		H.Knockback = To * 420.f;
		H.Team = EAVATeam::Machines;
		H.Hitstop = 0.04f;
		AAVAProjectile::Launch(this, From + GetActorRightVector() * 70.f * i, To.RotateAngleAxis(13.f * i, FVector::UpVector), H, 980.f, AVA::Red, 1.3f, Target.Get());
	}
	AVA::PlayAt(this, TEXT("drone_fire"), From, 0.9f, 0.7f);
}

void AAVARobot::HandleHitLanded(const FAVAHit& InHit, AActor* HitTarget)
{
	AAVAFx::Impact(this, InHit.Point, InHit.Knockback.GetSafeNormal(), AVA::Red, InHit.Damage / 16.f);
	Combat->ShakeCamera(Combat->GetCurrentAttack(), 0.7f);
}

void AAVARobot::HandleDeath()
{
	bTelegraph = false;
	SetGlow(FLinearColor(0.03f, 0.03f, 0.04f), 1.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->NotifyEnemyDown(this);
	}
}
