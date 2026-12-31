#include "Characters/AVANpc.h"
#include "AIController.h"
#include "Combat/AVACombatData.h"
#include "Core/AVAGameMode.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "World/AVAFx.h"

AAVANpc::AAVANpc()
{
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	Combat->Team = EAVATeam::Neutral;
}

void AAVANpc::SetupNpc(const FString& InId, const FString& InName, bool bMinModel, const FLinearColor& HairTint, const FLinearColor& ShirtTint, float Height)
{
	Id = InId;
	DisplayName = InName;
	SetupLook(bMinModel ? TEXT("SK_Min") : TEXT("SK_Pokpong"), bMinModel ? TEXT("Min") : TEXT("Pokpong"));
	TintSlots(TEXT("Hair"), HairTint);
	TintSlots(TEXT("Shirt"), ShirtTint);
	SetGlow(FLinearColor(0.1f, 0.35f, 0.5f), 1.f);
	SetActorScale3D(FVector(Height));
	GetCharacterMovement()->bOrientRotationToMovement = false;
}

void AAVANpc::SetupCivilian(int32 Index)
{
	bCivilian = true;
	SetupNpc(FString::Printf(TEXT("civ%d"), Index), TEXT("พลเรือนจำลอง"), Index % 2 == 0, FLinearColor(0.5f, 1.4f, 1.5f), FLinearColor(0.45f, 0.95f, 1.1f), 0.9f + 0.03f * Index);
}

void AAVANpc::Evacuate()
{
	bEvacuated = true;
	EvacAge = 0.f;
	const FVector Feet = GetActorLocation() - FVector(0, 0, 86.f);
	AVA::PlayAt(this, TEXT("rescue"), GetActorLocation(), 1.f);
	AAVAFx::Shockwave(this, Feet, AVA::Cyan, 260.f, 0.7f);
	AAVAFx::FParams Beam;
	Beam.Mesh = TEXT("SM_FX_Wall");
	Beam.Color = AVA::Cyan;
	Beam.Life = 1.1f;
	Beam.ScaleFrom = FVector(1.f, 1.f, 2.f);
	Beam.ScaleTo = FVector(0.15f, 0.15f, 30.f);
	Beam.Opacity = 0.6f;
	AAVAFx::Spawn(this, Feet, FRotator::ZeroRotator, Beam);
}

void AAVANpc::UpdateBaseAnimation()
{
	const UAVAMoveSet* M = Combat->MoveSet;
	if (!M)
	{
		return;
	}
	if (bCivilian)
	{
		Base(bEvacuated ? M->Idle : M->Exhausted);
	}
	else
	{
		Base(bTalking ? M->Talk : M->Idle);
	}
}

void AAVANpc::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!bHomeSet)
	{
		bHomeSet = true;
		Home = GetActorRotation();
	}
	if (EvacAge >= 0.f)
	{
		EvacAge += DeltaTime;
		FlashColor(AVA::Cyan, 1.f);
		SetActorEnableCollision(false);
		GetCharacterMovement()->DisableMovement();
		AddActorWorldOffset(FVector(0, 0, 420.f * EvacAge * DeltaTime));
		const float K = FMath::Max(0.05f, 1.f - EvacAge);
		SetActorScale3D(FVector(K, K, 1.f + EvacAge));
		if (EvacAge > 0.9f)
		{
			Destroy();
		}
		return;
	}
	if (bCivilian)
	{
		return;
	}
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	const APawn* Player = GM ? GM->GetPlayerPawn() : nullptr;
	if (Player && DistanceTo2D(Player) < 420.f)
	{
		FaceDirection(Player->GetActorLocation() - GetActorLocation(), DeltaTime, 240.f);
	}
	else
	{
		SetActorRotation(FMath::RInterpConstantTo(GetActorRotation(), Home, DeltaTime, 160.f));
	}
}
