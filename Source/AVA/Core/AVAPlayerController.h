#pragma once

#include "GameFramework/PlayerController.h"
#include "AVAPlayerController.generated.h"

class SAVAHud;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** สร้าง Input Action / Mapping Context ของ Enhanced Input และรับปุ่มเมนู */
UCLASS()
class AAVAPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	AAVAPlayerController();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void SetupInputComponent() override;

	/** โหมดเมนู = แสดงเมาส์, โหมดเล่น = จับเมาส์ */
	void SetMenuMode(bool bMenu);

	UPROPERTY() TObjectPtr<UInputMappingContext> HeroMapping;
	UPROPERTY() TObjectPtr<UInputMappingContext> MenuMapping;
	UPROPERTY() TObjectPtr<UInputAction> MoveAction;
	UPROPERTY() TObjectPtr<UInputAction> LookAction;
	UPROPERTY() TObjectPtr<UInputAction> JumpAction;
	UPROPERTY() TObjectPtr<UInputAction> LightAction;
	UPROPERTY() TObjectPtr<UInputAction> HeavyAction;
	UPROPERTY() TObjectPtr<UInputAction> DodgeAction;
	UPROPERTY() TObjectPtr<UInputAction> Skill1Action;
	UPROPERTY() TObjectPtr<UInputAction> Skill2Action;
	UPROPERTY() TObjectPtr<UInputAction> UltimateAction;
	UPROPERTY() TObjectPtr<UInputAction> BlockAction;
	UPROPERTY() TObjectPtr<UInputAction> SprintAction;
	UPROPERTY() TObjectPtr<UInputAction> LockAction;
	UPROPERTY() TObjectPtr<UInputAction> InteractAction;
	UPROPERTY() TObjectPtr<UInputAction> SwapAction;
	UPROPERTY() TObjectPtr<UInputAction> PauseAction;
	UPROPERTY() TObjectPtr<UInputAction> ConfirmAction;
	UPROPERTY() TObjectPtr<UInputAction> MenuUpAction;
	UPROPERTY() TObjectPtr<UInputAction> MenuDownAction;

private:
	void BuildInput();
	void OnInteractStart();
	void OnInteractEnd();
	void OnSwap();
	void OnPause();
	void OnConfirm();
	void OnMenuUp();
	void OnMenuDown();

	TSharedPtr<SAVAHud> Hud;
	bool bMenuMode = false;
};
