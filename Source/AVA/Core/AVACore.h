#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "AVACore.generated.h"

DECLARE_LOG_CATEGORY_EXTERN(LogAVA, Log, All);

class UAVAAttackData;
class UStaticMesh;
class USoundBase;
class UMaterialInterface;

UENUM(BlueprintType)
enum class EAVAHero : uint8
{
	Pokpong UMETA(DisplayName = "ปกป้อง"),
	Min UMETA(DisplayName = "มิน")
};

/** คำสั่งที่เก็บลง Input Buffer ได้ */
UENUM(BlueprintType)
enum class EAVAAction : uint8
{
	None,
	Light,
	Heavy,
	Skill1,
	Skill2,
	Ultimate,
	Dodge,
	Jump
};

UENUM(BlueprintType)
enum class EAVATeam : uint8
{
	Neutral,
	Students,
	Machines
};

/** ข้อมูลการโจมตีหนึ่งครั้งที่ส่งถึงเป้าหมาย */
USTRUCT(BlueprintType)
struct FAVAHit
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	float Damage = 0.f;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	FVector Knockback = FVector::ZeroVector;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	FVector Point = FVector::ZeroVector;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	float Hitstop = 0.f;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	bool bLaunch = false;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	bool bKnockdown = false;

	/** ทะลุการ์ด (ท่าทุบของบอส) */
	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	bool bUnblockable = false;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	EAVATeam Team = EAVATeam::Neutral;

	UPROPERTY(BlueprintReadWrite, Category = "Combat|Hit")
	TObjectPtr<AActor> Attacker = nullptr;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class UAVAHittable : public UInterface
{
	GENERATED_BODY()
};

class IAVAHittable
{
	GENERATED_BODY()

public:
	/** คืน true ถ้าโดนจริง (ไม่ได้อยู่ใน i-frame / ตายแล้ว) */
	virtual bool ReceiveHit(const FAVAHit& InHit) = 0;
	virtual EAVATeam GetTeam() const { return EAVATeam::Neutral; }
	virtual bool IsTargetable() const { return false; }
	virtual FVector GetAimPoint() const = 0;
	virtual float GetHealthRatio() const { return 0.f; }
};

/** ตัวช่วยโหลด asset ที่ ava_setup.py ติดตั้งไว้ (มีแคชใน GameInstance) */
namespace AVA
{
	UObject* LoadCached(const UObject* World, const FString& Path);
	UStaticMesh* Mesh(const UObject* World, const FString& Name);
	USoundBase* Sound(const UObject* World, const FString& Name);
	UMaterialInterface* Material(const UObject* World, const FString& Name);
	void PlayAt(const UObject* World, const FString& Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f);
	void PlayUI(const UObject* World, const FString& Name, float Volume = 1.f);

	/** ศัตรู/เป้าหมายที่เล็งได้ของทีมตรงข้าม */
	void GatherTargets(const UObject* World, EAVATeam EnemyOf, TArray<AActor*>& Out);
	/** ส่งดาเมจเป็นวงกลม คืนจำนวนที่โดน */
	int32 RadialHit(const UObject* World, const FVector& Center, float Radius, const FAVAHit& Template, float Force, const FVector& ConeDir = FVector::ZeroVector, float ConeDot = -1.f);

	const FLinearColor Cyan(0.05f, 0.62f, 1.f);
	const FLinearColor Orange(1.f, 0.25f, 0.015f);
	const FLinearColor Red(1.f, 0.045f, 0.03f);
	const FLinearColor Gold(1.f, 0.55f, 0.06f);
	const FLinearColor Ink(0.012f, 0.016f, 0.03f);
}
