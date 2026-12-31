#include "World/AVAProjectile.h"
#include "Characters/AVAHero.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AVAGameMode.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "World/AVAFx.h"

AAVAProjectile::AAVAProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
}

AAVAProjectile* AAVAProjectile::Launch(AActor* From, const FVector& Location, const FVector& Direction, const FAVAHit& InHit, float InSpeed, const FLinearColor& Color, float Scale, AActor* Homing)
{
	UWorld* W = From ? From->GetWorld() : nullptr;
	if (!W)
	{
		return nullptr;
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAVAProjectile* P = W->SpawnActor<AAVAProjectile>(Location, FRotator(0.f, Direction.Rotation().Yaw - 90.f, 0.f), SpawnParams);
	if (!P)
	{
		return nullptr;
	}
	P->Hit = InHit;
	P->Hit.Attacker = From;
	P->Velocity = Direction.GetSafeNormal() * InSpeed;
	P->Tint = Color;
	P->Radius = 26.f * Scale;
	P->HomingTarget = Homing;
	P->Body->SetStaticMesh(AVA::Mesh(From, TEXT("SM_FX_Bolt")));
	P->SetActorScale3D(FVector(0.7f * Scale));
	if (UMaterialInterface* Mat = AVA::Material(From, TEXT("M_FX")))
	{
		P->Dynamic = UMaterialInstanceDynamic::Create(Mat, P);
		P->Dynamic->SetVectorParameterValue(TEXT("Color"), Color);
		P->Dynamic->SetScalarParameterValue(TEXT("Intensity"), 3.f);
		P->Dynamic->SetScalarParameterValue(TEXT("Opacity"), 0.85f);
		P->Body->SetMaterial(0, P->Dynamic);
	}
	return P;
}

void AAVAProjectile::Deflect(AActor* NewOwner, const FVector& Direction)
{
	Hit.Team = EAVATeam::Students;
	Hit.Attacker = NewOwner;
	Hit.Damage *= 2.f;
	Velocity = Direction.GetSafeNormal() * FMath::Max((float)Velocity.Size() * 1.5f, 1600.f);
	HomingTarget = nullptr;
	Age = 0.f;
	Tint = AVA::Cyan;
	if (Dynamic)
	{
		Dynamic->SetVectorParameterValue(TEXT("Color"), Tint);
	}
}

void AAVAProjectile::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Age += DeltaTime;
	if (Age > 3.2f)
	{
		Destroy();
		return;
	}
	if (HomingTarget.IsValid() && Age < 0.6f)
	{
		const IAVAHittable* H = Cast<IAVAHittable>(HomingTarget.Get());
		const FVector Goal = H ? H->GetAimPoint() : HomingTarget->GetActorLocation();
		const float Speed = (float)Velocity.Size();
		Velocity = FMath::VInterpNormalRotationTo(Velocity.GetSafeNormal(), (Goal - GetActorLocation()).GetSafeNormal(), DeltaTime, 170.f) * Speed;
	}
	const FVector From = GetActorLocation();
	const FVector To = From + Velocity * DeltaTime;
	SetActorRotation(FRotator(0.f, Velocity.Rotation().Yaw - 90.f, 0.f));

	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	Objects.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Query(FName(TEXT("AVAProjectile")), false, Hit.Attacker);
	TArray<FHitResult> Results;
	GetWorld()->SweepMultiByObjectType(Results, From, To, FQuat::Identity, Objects, FCollisionShape::MakeSphere(Radius), Query);
	for (const FHitResult& R : Results)
	{
		AActor* A = R.GetActor();
		IAVAHittable* H = Cast<IAVAHittable>(A);
		if (H && H->GetTeam() == Hit.Team)
		{
			continue;
		}
		if (H)
		{
			FAVAHit Out = Hit;
			Out.Point = R.bStartPenetrating ? From : FVector(R.ImpactPoint);
			Out.Knockback = Velocity.GetSafeNormal2D() * Hit.Knockback.Size();
			if (!H->ReceiveHit(Out))
			{
				continue; // หลบทัน: กระสุนทะลุไป
			}
			AAVAHero* Shooter = Cast<AAVAHero>(Hit.Attacker);
			AAVAGameMode* GM = AAVAGameMode::Get(this);
			if (Shooter && GM)
			{
				AVA::PlayAt(this, TEXT("hit_light"), From, 0.7f);
				if (A->IsA<APawn>())
				{
					GM->NotifyHeroHit(Shooter, A, Out.Damage, 1);
				}
			}
		}
		Burst(R.bStartPenetrating ? From : FVector(R.ImpactPoint));
		Destroy();
		return;
	}
	SetActorLocation(To);
}

void AAVAProjectile::Burst(const FVector& Location)
{
	AAVAFx::Impact(this, Location, -Velocity.GetSafeNormal(), Tint, Radius / 26.f);
}
