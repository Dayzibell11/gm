#include "Characters/AVADrone.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AVAGameMode.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "World/AVAFx.h"
#include "World/AVAProjectile.h"

AAVADrone::AAVADrone()
{
	PrimaryActorTick.bCanEverTick = true;
	Shell = CreateDefaultSubobject<USphereComponent>(TEXT("Shell"));
	SetRootComponent(Shell);
	Shell->InitSphereRadius(52.f);
	Shell->SetCollisionProfileName(TEXT("Pawn"));
	Shell->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Shell);
	Body->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	for (int32 i = 0; i < 4; ++i)
	{
		UStaticMeshComponent* R = CreateDefaultSubobject<UStaticMeshComponent>(*FString::Printf(TEXT("Rotor%d"), i));
		R->SetupAttachment(Body);
		R->SetRelativeLocation(FVector((i & 1) ? 55.f : -55.f, (i & 2) ? 50.f : -50.f, 14.f));
		R->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rotors.Add(R);
	}
}

void AAVADrone::SetupDrone(float Difficulty)
{
	Body->SetStaticMesh(AVA::Mesh(this, TEXT("SM_Drone")));
	for (UStaticMeshComponent* R : Rotors)
	{
		R->SetStaticMesh(AVA::Mesh(this, TEXT("SM_Rotor")));
	}
	MaxHealth = Health = 30.f * Difficulty;
	DamageScale = FMath::Sqrt(Difficulty);
	Orbit = FMath::FRandRange(0.f, 2.f * PI);
	Cooldown = FMath::FRandRange(1.5f, 3.f);
}

bool AAVADrone::ReceiveHit(const FAVAHit& InHit)
{
	if (Health <= 0.f)
	{
		return false;
	}
	Health -= InHit.Damage;
	Velocity += InHit.Knockback * 0.8f;
	Wobble = 1.f;
	Aim = -1.f;
	BurstLeft = 0;
	Cooldown = FMath::Max(Cooldown, 1.2f);
	AVA::PlayAt(this, TEXT("robot_hit"), GetActorLocation(), 0.5f, 1.4f);
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->FloatDamage(InHit.Point, InHit.Damage, false);
		if (Health <= 0.f)
		{
			Dead = 0.f;
			GM->NotifyEnemyDown(this);
		}
	}
	return true;
}

void AAVADrone::Fire()
{
	if (!Target.IsValid())
	{
		return;
	}
	const FVector From = GetActorLocation() + GetActorForwardVector() * 60.f - FVector(0, 0, 20.f);
	FAVAHit H;
	H.Damage = 7.f * DamageScale;
	H.Knockback = GetActorForwardVector() * 260.f;
	H.Hitstop = 0.03f;
	H.Team = EAVATeam::Machines;
	AAVAProjectile::Launch(this, From, Target->GetActorLocation() - From, H, 1150.f, AVA::Red, 0.8f);
	AVA::PlayAt(this, TEXT("drone_fire"), From, 0.55f);
}

void AAVADrone::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	for (UStaticMeshComponent* R : Rotors)
	{
		R->AddLocalRotation(FRotator(0.f, 2200.f * DeltaTime, 0.f));
	}
	if (Dead >= 0.f)
	{
		Dead += DeltaTime;
		Velocity.Z -= 1300.f * DeltaTime;
		FHitResult Block;
		AddActorWorldOffset(Velocity * DeltaTime, true, &Block);
		AddActorLocalRotation(FRotator(320.f * DeltaTime, 560.f * DeltaTime, 0.f));
		if (Block.bBlockingHit || Dead > 1.6f)
		{
			AAVAFx::Impact(this, GetActorLocation(), FVector::UpVector, AVA::Orange, 2.2f);
			AAVAFx::Debris(this, GetActorLocation(), 6, 0.25f, 460.f);
			AVA::PlayAt(this, TEXT("explode"), GetActorLocation(), 0.8f);
			Destroy();
		}
		return;
	}
	const AAVAGameMode* GM = AAVAGameMode::Get(this);
	if (!GM || !GM->IsPlayable())
	{
		return;
	}
	const IAVAHittable* H = Cast<IAVAHittable>(Target.Get());
	if (!H || !H->IsTargetable())
	{
		TArray<AActor*> Found;
		AVA::GatherTargets(this, EAVATeam::Machines, Found);
		Target = Found.Num() > 0 ? Found[FMath::RandRange(0, Found.Num() - 1)] : nullptr;
		if (!Target.IsValid())
		{
			return;
		}
	}
	if (Health >= MaxHealth && FVector::Dist2D(Target->GetActorLocation(), GetActorLocation()) > GM->AggroRange())
	{
		return;
	}
	Orbit += DeltaTime * 0.35f;
	Wobble = FMath::Max(0.f, Wobble - DeltaTime * 1.6f);
	const FVector T = Target->GetActorLocation();
	const FVector Goal = T + FVector(FMath::Cos(Orbit) * 620.f, FMath::Sin(Orbit) * 620.f, 235.f + 35.f * FMath::Sin(Orbit * 5.f));
	Velocity = FMath::VInterpTo(Velocity, ((Goal - GetActorLocation()) * 1.6f).GetClampedToMaxSize(Aim >= 0.f ? 90.f : 520.f), DeltaTime, 2.6f);
	FHitResult Block;
	AddActorWorldOffset(Velocity * DeltaTime, true, &Block);
	if (Block.bBlockingHit)
	{
		Orbit += 0.6f;
		Velocity = FVector::VectorPlaneProject(Velocity, Block.Normal) + Block.Normal * 80.f;
	}
	FRotator Look = (T - GetActorLocation()).Rotation();
	Look.Roll = Wobble * 30.f * FMath::Sin(Wobble * 20.f);
	SetActorRotation(FMath::RInterpTo(GetActorRotation(), Look, DeltaTime, 6.f));

	Cooldown -= DeltaTime;
	if (Aim >= 0.f)
	{
		Aim -= DeltaTime;
		if (Aim < 0.f)
		{
			Fire();
			Aim = --BurstLeft > 0 ? 0.16f : -1.f;
		}
	}
	else if (Cooldown <= 0.f && FVector::Dist(T, GetActorLocation()) < 1200.f)
	{
		Cooldown = FMath::FRandRange(3.f, 4.6f);
		Aim = 0.75f;
		BurstLeft = 3;
		AVA::PlayAt(this, TEXT("telegraph"), GetActorLocation(), 0.45f, 1.5f);
		AAVAFx::FParams L;
		L.Color = AVA::Red;
		L.Life = 0.75f;
		L.ScaleFrom = FVector(0.32f);
		L.ScaleTo = FVector(0.05f);
		L.Intensity = 4.f;
		AAVAFx::Spawn(this, GetActorLocation() + GetActorForwardVector() * 45.f, FRotator::ZeroRotator, L);
	}
}
