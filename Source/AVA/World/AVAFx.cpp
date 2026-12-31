#include "World/AVAFx.h"
#include "Components/StaticMeshComponent.h"
#include "Core/AVACore.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

AAVAFx::AAVAFx()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	SetRootComponent(Body);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
}

AAVAFx* AAVAFx::Spawn(const UObject* World, const FVector& Location, const FRotator& Rotation, const FParams& In)
{
	UWorld* W = World ? World->GetWorld() : nullptr;
	UStaticMesh* M = AVA::Mesh(World, In.Mesh);
	if (!W || !M)
	{
		return nullptr;
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AAVAFx* Fx = W->SpawnActor<AAVAFx>(Location, Rotation, SpawnParams);
	if (!Fx)
	{
		return nullptr;
	}
	Fx->P = In;
	Fx->Body->SetStaticMesh(M);
	Fx->Body->SetWorldScale3D(In.ScaleFrom);
	Fx->Body->SetVisibility(In.Delay <= 0.f);
	if (In.bFx)
	{
		if (UMaterialInterface* Mat = AVA::Material(World, TEXT("M_FX")))
		{
			Fx->Dynamic = UMaterialInstanceDynamic::Create(Mat, Fx);
			Fx->Dynamic->SetVectorParameterValue(TEXT("Color"), In.Color);
			Fx->Dynamic->SetScalarParameterValue(TEXT("Intensity"), In.Intensity);
			Fx->Dynamic->SetScalarParameterValue(TEXT("Opacity"), In.Opacity);
			Fx->Body->SetMaterial(0, Fx->Dynamic);
		}
	}
	return Fx;
}

void AAVAFx::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (P.Delay > 0.f)
	{
		P.Delay -= DeltaTime;
		Body->SetVisibility(P.Delay <= 0.f);
		return;
	}
	Age += DeltaTime;
	const float T = FMath::Clamp(Age / FMath::Max(P.Life, 0.01f), 0.f, 1.f);
	if (T >= 1.f)
	{
		Destroy();
		return;
	}
	const float Ease = 1.f - FMath::Pow(1.f - T, 3.f);
	SetActorScale3D(FMath::Lerp(P.ScaleFrom, P.ScaleTo, P.bFx ? Ease : FMath::Square(T)));
	P.Velocity.Z -= P.Gravity * DeltaTime;
	FVector Next = GetActorLocation() + P.Velocity * DeltaTime;
	if (P.Gravity > 0.f && Next.Z < 6.f)
	{
		Next.Z = 6.f;
		P.Velocity *= FVector(0.5f, 0.5f, -0.3f);
		P.Spin *= 0.5f;
	}
	SetActorLocation(Next);
	AddActorLocalRotation(P.Spin * DeltaTime);
	if (Dynamic)
	{
		Dynamic->SetScalarParameterValue(TEXT("Opacity"), P.Opacity * (1.f - T * T));
	}
}

void AAVAFx::Impact(const UObject* World, const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Strength)
{
	const float S = FMath::Clamp(Strength, 0.4f, 2.5f);
	FParams Star;
	Star.Mesh = TEXT("SM_FX_Star");
	Star.Color = FLinearColor(1.f, 0.96f, 0.85f);
	Star.Life = 0.13f + 0.04f * S;
	Star.ScaleFrom = FVector(0.12f * S);
	Star.ScaleTo = FVector(0.75f * S);
	Star.Intensity = 3.f;
	// หันแฉกเข้าหากล้องโดยประมาณ (ตั้งฉากกับทิศตี)
	FRotator Face = Direction.Rotation();
	Face.Roll = FMath::FRandRange(0.f, 360.f);
	Spawn(World, Location, Face, Star);

	FParams Ball;
	Ball.Color = Color;
	Ball.Life = 0.2f;
	Ball.ScaleFrom = FVector(0.08f * S);
	Ball.ScaleTo = FVector(0.42f * S);
	Ball.Opacity = 0.55f;
	Spawn(World, Location, FRotator::ZeroRotator, Ball);

	const int32 Sparks = FMath::RoundToInt(4.f * S);
	for (int32 i = 0; i < Sparks; ++i)
	{
		const FVector Dir = (Direction + FMath::VRand() * 0.75f).GetSafeNormal();
		FParams Spark;
		Spark.Mesh = TEXT("SM_FX_Bolt");
		Spark.Color = Color;
		Spark.Life = FMath::FRandRange(0.16f, 0.32f);
		Spark.ScaleFrom = FVector(0.1f, 0.34f, 0.1f) * S * 0.7f;
		Spark.ScaleTo = FVector(0.01f, 0.1f, 0.01f);
		Spark.Velocity = Dir * FMath::FRandRange(420.f, 1100.f) * S;
		// แกนยาวของ Bolt คือ Y
		Spawn(World, Location, FRotator(0.f, Dir.Rotation().Yaw - 90.f, 0.f), Spark);
	}
}

void AAVAFx::Shockwave(const UObject* World, const FVector& Location, const FLinearColor& Color, float Radius, float Life)
{
	const float R = Radius / 100.f;
	FParams Ring;
	Ring.Mesh = TEXT("SM_FX_Ring");
	Ring.Color = Color;
	Ring.Life = Life;
	Ring.ScaleFrom = FVector(0.3f, 0.3f, 1.f);
	Ring.ScaleTo = FVector(R, R, 1.f);
	Spawn(World, Location + FVector(0, 0, 8.f), FRotator::ZeroRotator, Ring);

	FParams Wall = Ring;
	Wall.Mesh = TEXT("SM_FX_Wall");
	Wall.Life = Life * 0.8f;
	Wall.ScaleFrom = FVector(0.3f, 0.3f, 2.4f);
	Wall.ScaleTo = FVector(R * 0.92f, R * 0.92f, 0.2f);
	Wall.Opacity = 0.5f;
	Spawn(World, Location, FRotator::ZeroRotator, Wall);

	Ring.Delay = 0.07f;
	Ring.Color = FLinearColor(1.f, 0.96f, 0.9f);
	Ring.ScaleTo = FVector(R * 0.7f, R * 0.7f, 1.f);
	Spawn(World, Location + FVector(0, 0, 12.f), FRotator::ZeroRotator, Ring);
}

void AAVAFx::Slash(const UObject* World, const FVector& Location, const FRotator& Rotation, const FLinearColor& Color, float Radius)
{
	const float R = Radius / 100.f;
	FParams S;
	S.Mesh = TEXT("SM_FX_Slash");
	S.Color = Color;
	S.Life = 0.18f;
	S.ScaleFrom = FVector(R * 0.7f);
	S.ScaleTo = FVector(R);
	S.Opacity = 0.75f;
	// ด้านหน้าของ mesh คือ +Y
	Spawn(World, Location, (FQuat(Rotation) * FQuat(FRotator(0.f, -90.f, 0.f))).Rotator(), S);
}

void AAVAFx::Debris(const UObject* World, const FVector& Location, int32 Count, float Size, float Force)
{
	for (int32 i = 0; i < Count; ++i)
	{
		FVector Dir = FMath::VRand();
		Dir.Z = FMath::Abs(Dir.Z) + 0.4f;
		FParams D;
		D.Mesh = TEXT("SM_FX_Shard");
		D.bFx = false;
		D.Life = FMath::FRandRange(0.9f, 1.7f);
		const float S = Size * FMath::FRandRange(0.4f, 1.1f);
		D.ScaleFrom = FVector(S);
		D.ScaleTo = FVector(S * 0.05f);
		D.Velocity = Dir * Force * FMath::FRandRange(0.5f, 1.1f);
		D.Spin = FRotator(FMath::FRandRange(-600.f, 600.f), FMath::FRandRange(-600.f, 600.f), 0.f);
		D.Gravity = 1500.f;
		Spawn(World, Location, FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f), D);
	}
}

void AAVAFx::Telegraph(const UObject* World, const FVector& Location, const FLinearColor& Color, float Radius, float Life)
{
	const float R = Radius / 100.f;
	FParams T;
	T.Mesh = TEXT("SM_FX_Ring");
	T.Color = Color;
	T.Life = Life;
	T.ScaleFrom = FVector(R * 1.7f, R * 1.7f, 1.f);
	T.ScaleTo = FVector(R, R, 1.f);
	T.Opacity = 0.8f;
	Spawn(World, Location + FVector(0, 0, 6.f), FRotator::ZeroRotator, T);
}
