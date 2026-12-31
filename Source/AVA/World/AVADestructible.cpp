#include "World/AVADestructible.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AVAGameMode.h"
#include "Engine/StaticMesh.h"
#include "World/AVAFx.h"

AAVADestructible::AAVADestructible()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Body->SetCanEverAffectNavigation(false);
}

void AAVADestructible::Setup(UStaticMesh* InMesh, float InHealth, int32 InCost)
{
	Body->SetStaticMesh(InMesh);
	Durability = InHealth;
	Cost = InCost;
	Rest = GetActorTransform();
}

FVector AAVADestructible::GetAimPoint() const
{
	return Body->Bounds.Origin;
}

bool AAVADestructible::ReceiveHit(const FAVAHit& InHit)
{
	if (BreakAge >= 0.f)
	{
		return false;
	}
	Durability -= InHit.Damage;
	ShakeDir = InHit.Knockback.GetSafeNormal2D();
	Shake = 1.f;
	SetActorTickEnabled(true);
	if (Durability <= 0.f)
	{
		Break(InHit);
	}
	return true;
}

void AAVADestructible::Break(const FAVAHit& InHit)
{
	BreakAge = 0.f;
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const FVector Extent = Body->Bounds.BoxExtent;
	const float Size = FMath::Clamp((float)Extent.GetMax() / 160.f, 0.25f, 1.3f);
	AAVAFx::Debris(this, GetAimPoint(), FMath::RoundToInt(6.f + 8.f * Size), Size * 0.55f, 480.f + 260.f * Size);
	AAVAFx::Shockwave(this, GetActorLocation(), FLinearColor(0.9f, 0.8f, 0.65f), 120.f + (float)Extent.Size2D(), 0.35f);
	AVA::PlayAt(this, TEXT("break"), GetActorLocation(), FMath::Lerp(0.5f, 1.f, Size), FMath::Lerp(1.25f, 0.85f, Size));
	const FVector Push = InHit.Knockback.GetSafeNormal2D();
	FallAxis = Push.IsNearlyZero() ? FVector::RightVector : FVector::CrossProduct(FVector::UpVector, Push);
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->AddCollateral(Cost, InHit.Attacker, GetAimPoint());
	}
}

void AAVADestructible::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (BreakAge >= 0.f)
	{
		// ล้มตามแรง แล้วยุบหาย
		BreakAge += DeltaTime;
		const float Fall = FMath::Clamp(BreakAge / 0.45f, 0.f, 1.f);
		const float Sink = FMath::Clamp((BreakAge - 0.5f) / 0.6f, 0.f, 1.f);
		const FQuat Tilt(FallAxis, FMath::DegreesToRadians(78.f * Fall * Fall));
		SetActorTransform(FTransform(Tilt * Rest.GetRotation(), Rest.GetLocation() - FVector(0, 0, 60.f * Sink), Rest.GetScale3D() * FMath::Max(0.02f, 1.f - Sink)));
		if (Sink >= 1.f)
		{
			Destroy();
		}
		return;
	}
	Shake = FMath::Max(0.f, Shake - DeltaTime * 4.f);
	SetActorLocation(Rest.GetLocation() + ShakeDir * FMath::Sin(Shake * 26.f) * Shake * 5.f);
	if (Shake <= 0.f)
	{
		SetActorTransform(Rest);
		SetActorTickEnabled(false);
	}
}
