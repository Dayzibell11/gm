#include "World/AVAWorldBuilder.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Core/AVACore.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "World/AVADestructible.h"

AAVAWorldBuilder::AAVAWorldBuilder()
{
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	GetRootComponent()->SetMobility(EComponentMobility::Static);
}

bool AAVAWorldBuilder::LoadLayout()
{
	FString Raw;
	const FString Path = FPaths::ProjectContentDir() / TEXT("AVAData/level.json");
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Raw, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) || !Root.IsValid())
	{
		UE_LOG(LogAVA, Error, TEXT("อ่าน %s ไม่ได้"), *Path);
		return false;
	}
	auto Vec = [](const TArray<TSharedPtr<FJsonValue>>& V) { return FVector(V[0]->AsNumber(), V[1]->AsNumber(), V[2]->AsNumber()); };
	for (const auto& Pair : Root->Values)
	{
		const TSharedPtr<FJsonObject> Src = Pair.Value->AsObject();
		FAVAArea& Area = Areas.Add(FString(*Pair.Key));
		Area.Origin = Vec(Src->GetArrayField(TEXT("origin")));
		for (const auto& M : Src->GetObjectField(TEXT("marks"))->Values)
		{
			const TArray<TSharedPtr<FJsonValue>>& V = M.Value->AsArray(); // [x, y, yaw]
			Area.Marks.Add(FString(*M.Key), FTransform(FRotator(0.0, V[2]->AsNumber(), 0.0), FVector(V[0]->AsNumber(), V[1]->AsNumber(), 0.0)));
		}
		for (const TSharedPtr<FJsonValue>& ItemValue : Src->GetArrayField(TEXT("items")))
		{
			const TSharedPtr<FJsonObject> O = ItemValue->AsObject();
			FAVAAreaItem Item;
			Item.Mesh = O->GetStringField(TEXT("m"));
			Item.Transform = FTransform(FRotator(0.0, O->GetNumberField(TEXT("yaw")), 0.0),
				FVector(O->GetNumberField(TEXT("x")), O->GetNumberField(TEXT("y")), O->GetNumberField(TEXT("z"))), Vec(O->GetArrayField(TEXT("s"))));
			Item.Health = (float)O->GetNumberField(TEXT("hp"));
			Item.Cost = (int32)O->GetNumberField(TEXT("cost"));
			Area.Items.Add(MoveTemp(Item));
		}
	}
	return Areas.Num() == 3;
}

bool AAVAWorldBuilder::Build()
{
	if (!LoadLayout())
	{
		return false;
	}
	BuildSky();
	for (const TPair<FString, FAVAArea>& Pair : Areas)
	{
		BuildStatic(Pair.Value);
		RestoreProps(Pair.Key);
	}
	return AVA::Mesh(this, TEXT("SM_Ground")) != nullptr;
}

void AAVAWorldBuilder::BuildStatic(const FAVAArea& Area)
{
	TMap<FString, UInstancedStaticMeshComponent*> Groups;
	for (const FAVAAreaItem& Item : Area.Items)
	{
		if (Item.Health > 0.f)
		{
			continue;
		}
		UInstancedStaticMeshComponent*& Group = Groups.FindOrAdd(Item.Mesh);
		if (!Group)
		{
			UStaticMesh* M = AVA::Mesh(this, Item.Mesh);
			if (!M)
			{
				continue;
			}
			Group = NewObject<UInstancedStaticMeshComponent>(this);
			Group->SetMobility(EComponentMobility::Static);
			Group->SetStaticMesh(M);
			Group->SetCollisionProfileName(TEXT("BlockAll"));
			Group->SetupAttachment(GetRootComponent());
			Group->RegisterComponent();
			AddInstanceComponent(Group);
		}
		Group->AddInstance(Item.Transform, true);
	}
}

void AAVAWorldBuilder::RestoreProps(const FString& Area)
{
	const FAVAArea* Found = Areas.Find(Area);
	if (!Found)
	{
		return;
	}
	TArray<TWeakObjectPtr<AActor>>& List = Props.FindOrAdd(Area);
	for (const TWeakObjectPtr<AActor>& A : List)
	{
		if (A.IsValid())
		{
			A->Destroy();
		}
	}
	List.Reset();
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (const FAVAAreaItem& Item : Found->Items)
	{
		UStaticMesh* M = Item.Health > 0.f ? AVA::Mesh(this, Item.Mesh) : nullptr;
		if (!M)
		{
			continue;
		}
		if (AAVADestructible* D = GetWorld()->SpawnActor<AAVADestructible>(Item.Transform.GetLocation(), Item.Transform.Rotator(), SpawnParams))
		{
			D->SetActorScale3D(Item.Transform.GetScale3D());
			D->Setup(M, Item.Health, Item.Cost);
			List.Add(D);
		}
	}
}

void AAVAWorldBuilder::BuildSky()
{
	UWorld* W = GetWorld();
	W->SpawnActor<ASkyAtmosphere>();

	Sun = W->SpawnActor<ADirectionalLight>();
	if (Sun)
	{
		// ทิศเดียวกับ SunDir ในวัสดุ M_Toon เงาบนตัวกับเงาบนพื้นจึงตรงกัน
		Sun->SetMobility(EComponentMobility::Movable);
		Sun->SetActorRotation(FVector(0.45, -0.62, -0.64).Rotation());
		if (UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(Sun->GetLightComponent()))
		{
			L->SetIntensity(3.8f);
			L->SetLightColor(FLinearColor(1.f, 0.93f, 0.82f));
			L->SetAtmosphereSunLight(true);
			L->SetDynamicShadowDistanceMovableLight(9000.f);
		}
	}
	Fog = W->SpawnActor<AExponentialHeightFog>();
	if (Fog)
	{
		UExponentialHeightFogComponent* F = Fog->GetComponent();
		F->SetFogDensity(0.006f);
		F->SetFogHeightFalloff(0.12f);
		F->SetStartDistance(3500.f);
		F->SetFogMaxOpacity(0.75f);
	}
	if (ASkyLight* Sky = W->SpawnActor<ASkyLight>())
	{
		USkyLightComponent* L = Sky->GetLightComponent();
		L->SetMobility(EComponentMobility::Movable);
		L->SetRealTimeCapture(true);
		L->SetIntensity(1.1f);
	}
	Post = W->SpawnActor<APostProcessVolume>();
	if (Post)
	{
		Post->bUnbound = true;
		FPostProcessSettings& S = Post->Settings;
		// ค่าแสงคงที่: ตัวละครเป็นวัสดุ unlit จึงห้ามให้ auto exposure ขยับ
		S.bOverride_AutoExposureMethod = true;
		S.AutoExposureMethod = AEM_Manual;
		S.bOverride_AutoExposureApplyPhysicalCameraExposure = true;
		S.AutoExposureApplyPhysicalCameraExposure = false;
		S.bOverride_AutoExposureBias = true;
		S.AutoExposureBias = 0.f;
		S.bOverride_ToneCurveAmount = true;
		S.ToneCurveAmount = 0.f;
		S.bOverride_BloomIntensity = true;
		S.BloomIntensity = 0.45f;
		S.bOverride_VignetteIntensity = true;
		S.VignetteIntensity = 0.25f;
		S.bOverride_MotionBlurAmount = true;
		S.MotionBlurAmount = 0.f;
		S.bOverride_ColorSaturation = true;
		S.ColorSaturation = FVector4(1.08, 1.08, 1.08, 1.0);
		S.bOverride_SceneColorTint = true;
		S.SceneColorTint = FLinearColor::White;
	}
}

void AAVAWorldBuilder::SetMood(float Danger)
{
	if (Sun)
	{
		if (UDirectionalLightComponent* L = Cast<UDirectionalLightComponent>(Sun->GetLightComponent()))
		{
			L->SetIntensity(FMath::Lerp(3.8f, 2.2f, Danger));
			L->SetLightColor(FMath::Lerp(FLinearColor(1.f, 0.93f, 0.82f), FLinearColor(1.f, 0.5f, 0.38f), Danger));
		}
	}
	if (Post)
	{
		Post->Settings.SceneColorTint = FMath::Lerp(FLinearColor::White, FLinearColor(1.f, 0.82f, 0.8f), Danger);
		Post->Settings.VignetteIntensity = FMath::Lerp(0.25f, 0.6f, Danger);
	}
}

FTransform AAVAWorldBuilder::GetMark(const FString& Area, const FString& Mark) const
{
	const FAVAArea* A = Areas.Find(Area);
	const FTransform* T = A ? A->Marks.Find(Mark) : nullptr;
	return T ? *T : FTransform(GetOrigin(Area));
}

FVector AAVAWorldBuilder::GetOrigin(const FString& Area) const
{
	const FAVAArea* A = Areas.Find(Area);
	return A ? A->Origin : FVector::ZeroVector;
}
