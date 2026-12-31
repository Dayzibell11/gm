#include "Core/AVACore.h"
#include "Camera/PlayerCameraManager.h"
#include "Core/AVAGameInstance.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Sound/SoundBase.h"

UObject* AVA::LoadCached(const UObject* World, const FString& Path)
{
	UAVAGameInstance* GI = World ? Cast<UAVAGameInstance>(UGameplayStatics::GetGameInstance(World)) : nullptr;
	if (!GI)
	{
		return nullptr;
	}
	if (const TObjectPtr<UObject>* Found = GI->AssetCache.Find(Path))
	{
		return Found->Get();
	}
	UObject* Loaded = StaticLoadObject(UObject::StaticClass(), nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Loaded)
	{
		UE_LOG(LogAVA, Warning, TEXT("ไม่พบ asset %s (รัน ava_setup แล้วหรือยัง)"), *Path);
	}
	GI->AssetCache.Add(Path, Loaded);
	return Loaded;
}

UStaticMesh* AVA::Mesh(const UObject* World, const FString& Name)
{
	return Cast<UStaticMesh>(LoadCached(World, FString::Printf(TEXT("/Game/AVA/Env/%s.%s"), *Name, *Name)));
}

USoundBase* AVA::Sound(const UObject* World, const FString& Name)
{
	return Cast<USoundBase>(LoadCached(World, FString::Printf(TEXT("/Game/AVA/Audio/S_%s.S_%s"), *Name, *Name)));
}

UMaterialInterface* AVA::Material(const UObject* World, const FString& Name)
{
	return Cast<UMaterialInterface>(LoadCached(World, FString::Printf(TEXT("/Game/AVA/Materials/%s.%s"), *Name, *Name)));
}

void AVA::PlayAt(const UObject* World, const FString& Name, const FVector& Location, float Volume, float Pitch)
{
	if (USoundBase* S = Sound(World, Name))
	{
		// ลดเสียงตามระยะเองแบบง่าย เพื่อไม่ต้องพึ่ง attenuation asset
		float Gain = Volume;
		if (const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(World, 0))
		{
			Gain *= FMath::Clamp(1.f - (float)FVector::Dist(Cam->GetCameraLocation(), Location) / 5200.f, 0.f, 1.f);
		}
		if (Gain > 0.02f)
		{
			UGameplayStatics::PlaySound2D(World, S, Gain, Pitch * FMath::FRandRange(0.95f, 1.05f));
		}
	}
}

void AVA::PlayUI(const UObject* World, const FString& Name, float Volume)
{
	if (USoundBase* S = Sound(World, Name))
	{
		UGameplayStatics::PlaySound2D(World, S, Volume);
	}
}

void AVA::GatherTargets(const UObject* World, EAVATeam EnemyOf, TArray<AActor*>& Out)
{
	Out.Reset();
	const UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W)
	{
		return;
	}
	for (TActorIterator<APawn> It(W); It; ++It)
	{
		const IAVAHittable* H = Cast<IAVAHittable>(*It);
		if (H && H->IsTargetable() && H->GetTeam() != EnemyOf && H->GetTeam() != EAVATeam::Neutral)
		{
			Out.Add(*It);
		}
	}
}

int32 AVA::RadialHit(const UObject* World, const FVector& Center, float Radius, const FAVAHit& Template, float Force, const FVector& ConeDir, float ConeDot)
{
	UWorld* W = World ? World->GetWorld() : nullptr;
	if (!W)
	{
		return 0;
	}
	FCollisionObjectQueryParams Objects;
	Objects.AddObjectTypesToQuery(ECC_Pawn);
	Objects.AddObjectTypesToQuery(ECC_WorldDynamic);
	TArray<FOverlapResult> Overlaps;
	W->OverlapMultiByObjectType(Overlaps, Center, FQuat::Identity, Objects, FCollisionShape::MakeSphere(Radius));

	TSet<AActor*> Done;
	int32 Count = 0;
	for (const FOverlapResult& O : Overlaps)
	{
		AActor* A = O.GetActor();
		IAVAHittable* H = Cast<IAVAHittable>(A);
		if (!H || Done.Contains(A) || A == Template.Attacker || (H->GetTeam() == Template.Team && Template.Team != EAVATeam::Neutral))
		{
			continue;
		}
		Done.Add(A);
		FVector Dir = H->GetAimPoint() - Center;
		Dir.Z = 0.f;
		const float Dist = (float)Dir.Size();
		Dir = Dir.GetSafeNormal();
		if (!ConeDir.IsNearlyZero() && FVector::DotProduct(Dir, ConeDir) < ConeDot)
		{
			continue;
		}
		const float Falloff = FMath::Lerp(1.f, 0.55f, FMath::Clamp(Dist / FMath::Max(Radius, 1.f), 0.f, 1.f));
		FAVAHit Out = Template;
		Out.Damage *= Falloff;
		Out.Knockback = Dir * Force * Falloff;
		Out.Point = H->GetAimPoint();
		Count += H->ReceiveHit(Out) ? 1 : 0;
	}
	return Count;
}
