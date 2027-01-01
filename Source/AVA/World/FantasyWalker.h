#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "GameFramework/GameModeBase.h"
#include "FantasyWalker.generated.h"

class UCameraComponent;

/** ตัวละครเดินสำรวจเมืองแฟนตาซี (มุมมองบุคคลที่หนึ่ง): WASD เดิน, เมาส์มอง, Shift วิ่ง, Space กระโดด */
UCLASS()
class AFantasyWalker : public ACharacter
{
	GENERATED_BODY()

public:
	AFantasyWalker();
	virtual void Tick(float DeltaTime) override;

private:
	UPROPERTY() TObjectPtr<UCameraComponent> Eye;
};

/** ใช้กับแผนที่ /Game/FantasyCity/L_FantasyCity แยกจากเกมหลักทั้งหมด */
UCLASS()
class AFantasyCityGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AFantasyCityGameMode();
};
