#include "Core/AVAPlayerController.h"
#include "Core/AVAGameMode.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Framework/Application/SlateApplication.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "UI/SAVAHud.h"
#include "Widgets/SViewport.h"

AAVAPlayerController::AAVAPlayerController()
{
	bAutoManageActiveCameraTarget = true;
}

void AAVAPlayerController::BuildInput()
{
	if (HeroMapping)
	{
		return;
	}
	auto Action = [this](const TCHAR* Name, EInputActionValueType Type = EInputActionValueType::Boolean)
	{
		UInputAction* A = NewObject<UInputAction>(this, Name);
		A->ValueType = Type;
		return A;
	};
	MoveAction = Action(TEXT("IA_Move"), EInputActionValueType::Axis2D);
	LookAction = Action(TEXT("IA_Look"), EInputActionValueType::Axis2D);
	JumpAction = Action(TEXT("IA_Jump"));
	LightAction = Action(TEXT("IA_LightAttack"));
	HeavyAction = Action(TEXT("IA_HeavyAttack"));
	DodgeAction = Action(TEXT("IA_Dodge"));
	Skill1Action = Action(TEXT("IA_Skill1"));
	Skill2Action = Action(TEXT("IA_Skill2"));
	UltimateAction = Action(TEXT("IA_Ultimate"));
	BlockAction = Action(TEXT("IA_Block"));
	SprintAction = Action(TEXT("IA_Sprint"));
	LockAction = Action(TEXT("IA_LockOn"));
	InteractAction = Action(TEXT("IA_Interact"));
	SwapAction = Action(TEXT("IA_Swap"));
	PauseAction = Action(TEXT("IA_Pause"));
	ConfirmAction = Action(TEXT("IA_Confirm"));
	MenuUpAction = Action(TEXT("IA_MenuUp"));
	MenuDownAction = Action(TEXT("IA_MenuDown"));
	for (UInputAction* A : { PauseAction.Get(), ConfirmAction.Get(), MenuUpAction.Get(), MenuDownAction.Get() })
	{
		A->bTriggerWhenPaused = true;
	}

	// ปุ่มเมนูกับปุ่มเล่นใช้ปุ่มซ้ำกันได้ จึงห้ามกลืนอินพุตข้าม context
	for (UInputAction* A : { ConfirmAction.Get(), MenuUpAction.Get(), MenuDownAction.Get(), InteractAction.Get(), JumpAction.Get(), MoveAction.Get(), LightAction.Get(), SwapAction.Get(), PauseAction.Get() })
	{
		A->bConsumeInput = false;
	}

	HeroMapping = NewObject<UInputMappingContext>(this, TEXT("IMC_Hero"));
	MenuMapping = NewObject<UInputMappingContext>(this, TEXT("IMC_Menu"));

	auto Negate = [](UInputMappingContext* Context) { return NewObject<UInputModifierNegate>(Context); };
	auto Swizzle = [](UInputMappingContext* Context)
	{
		UInputModifierSwizzleAxis* S = NewObject<UInputModifierSwizzleAxis>(Context);
		S->Order = EInputAxisSwizzle::YXZ;
		return S;
	};

	// WASD → แกน 2D (X = ขวา, Y = หน้า)
	HeroMapping->MapKey(MoveAction, EKeys::W).Modifiers.Add(Swizzle(HeroMapping));
	{
		FEnhancedActionKeyMapping& S = HeroMapping->MapKey(MoveAction, EKeys::S);
		S.Modifiers.Add(Swizzle(HeroMapping));
		S.Modifiers.Add(Negate(HeroMapping));
	}
	HeroMapping->MapKey(MoveAction, EKeys::A).Modifiers.Add(Negate(HeroMapping));
	HeroMapping->MapKey(MoveAction, EKeys::D);
	{
		FEnhancedActionKeyMapping& Stick = HeroMapping->MapKey(MoveAction, EKeys::Gamepad_Left2D);
		Stick.Modifiers.Add(NewObject<UInputModifierDeadZone>(HeroMapping));
	}
	{
		FEnhancedActionKeyMapping& Mouse = HeroMapping->MapKey(LookAction, EKeys::Mouse2D);
		UInputModifierScalar* Scale = NewObject<UInputModifierScalar>(HeroMapping);
		// InputPitchScale เริ่มต้นของ UE เป็นลบ จึงกลับแกน Y ที่นี่ให้เลื่อนเมาส์ขึ้น = มองขึ้น
		Scale->Scalar = FVector(0.85f, -0.7f, 1.f);
		Mouse.Modifiers.Add(Scale);
	}
	{
		FEnhancedActionKeyMapping& Stick = HeroMapping->MapKey(LookAction, EKeys::Gamepad_Right2D);
		Stick.Modifiers.Add(NewObject<UInputModifierDeadZone>(HeroMapping));
		UInputModifierScalar* Scale = NewObject<UInputModifierScalar>(HeroMapping);
		Scale->Scalar = FVector(75.f, -50.f, 1.f);
		Stick.Modifiers.Add(Scale);
		Stick.Modifiers.Add(NewObject<UInputModifierScaleByDeltaTime>(HeroMapping));
	}

	auto Bind = [](UInputMappingContext* Context, UInputAction* A, std::initializer_list<FKey> Keys)
	{
		for (const FKey& Key : Keys)
		{
			Context->MapKey(A, Key);
		}
	};
	Bind(HeroMapping, JumpAction, { EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom });
	Bind(HeroMapping, LightAction, { EKeys::LeftMouseButton, EKeys::Gamepad_FaceButton_Left });
	Bind(HeroMapping, HeavyAction, { EKeys::RightMouseButton, EKeys::Gamepad_FaceButton_Top });
	Bind(HeroMapping, DodgeAction, { EKeys::LeftControl, EKeys::C, EKeys::Gamepad_FaceButton_Right });
	Bind(HeroMapping, BlockAction, { EKeys::F, EKeys::Gamepad_LeftShoulder });
	Bind(HeroMapping, SprintAction, { EKeys::LeftShift, EKeys::Gamepad_LeftThumbstick });
	Bind(HeroMapping, Skill1Action, { EKeys::Q, EKeys::Gamepad_LeftTrigger });
	Bind(HeroMapping, Skill2Action, { EKeys::R, EKeys::Gamepad_RightTrigger });
	Bind(HeroMapping, UltimateAction, { EKeys::X, EKeys::Gamepad_RightShoulder });
	Bind(HeroMapping, LockAction, { EKeys::MiddleMouseButton, EKeys::T, EKeys::Gamepad_RightThumbstick });
	Bind(HeroMapping, InteractAction, { EKeys::E, EKeys::Gamepad_DPad_Up });
	Bind(HeroMapping, SwapAction, { EKeys::Tab, EKeys::Gamepad_DPad_Right });

	Bind(MenuMapping, PauseAction, { EKeys::Escape, EKeys::P, EKeys::Gamepad_Special_Right });
	Bind(MenuMapping, ConfirmAction, { EKeys::Enter, EKeys::E, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom });
	Bind(MenuMapping, MenuUpAction, { EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up });
	Bind(MenuMapping, MenuDownAction, { EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down });
}

void AAVAPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	BuildInput();
	if (UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent))
	{
		Input->BindAction(InteractAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnInteractStart);
		Input->BindAction(InteractAction, ETriggerEvent::Completed, this, &AAVAPlayerController::OnInteractEnd);
		Input->BindAction(SwapAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnSwap);
		Input->BindAction(PauseAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnPause);
		Input->BindAction(ConfirmAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnConfirm);
		Input->BindAction(MenuUpAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnMenuUp);
		Input->BindAction(MenuDownAction, ETriggerEvent::Started, this, &AAVAPlayerController::OnMenuDown);
	}
}

void AAVAPlayerController::BeginPlay()
{
	Super::BeginPlay();
	BuildInput();
	if (!IsLocalController())
	{
		return;
	}
	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Subsystem->AddMappingContext(MenuMapping, 1);
		if (!Subsystem->HasMappingContext(HeroMapping))
		{
			Subsystem->AddMappingContext(HeroMapping, 0);
		}
	}
	if (PlayerCameraManager)
	{
		PlayerCameraManager->ViewPitchMin = -55.f;
		PlayerCameraManager->ViewPitchMax = 35.f;
	}
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		SAssignNew(Hud, SAVAHud).Controller(this);
		Viewport->AddViewportWidgetContent(Hud.ToSharedRef(), 5);
	}
	bMenuMode = false;
	SetMenuMode(true);
}

void AAVAPlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Hud.IsValid())
	{
		if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
		{
			Viewport->RemoveViewportWidgetContent(Hud.ToSharedRef());
		}
		Hud.Reset();
	}
	Super::EndPlay(Reason);
}

void AAVAPlayerController::SetMenuMode(bool bMenu)
{
	if (bMenuMode == bMenu)
	{
		return;
	}
	bMenuMode = bMenu;
	SetShowMouseCursor(bMenu);
	if (bMenu)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
		{
			Mode.SetWidgetToFocus(Viewport->GetGameViewportWidget()); // ให้ปุ่มลูกศร/Enter ใช้ได้ทันที
		}
		SetInputMode(Mode);
	}
	else
	{
		SetInputMode(FInputModeGameOnly());
	}
	FlushPressedKeys();
}

void AAVAPlayerController::OnInteractStart()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->SetInteract(true);
	}
}

void AAVAPlayerController::OnInteractEnd()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->SetInteract(false);
	}
}

void AAVAPlayerController::OnSwap()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->SwapHero(false);
	}
}

void AAVAPlayerController::OnPause()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->TogglePause();
	}
}

void AAVAPlayerController::OnConfirm()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->MenuConfirm();
	}
}

void AAVAPlayerController::OnMenuUp()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->MenuMove(-1);
	}
}

void AAVAPlayerController::OnMenuDown()
{
	if (AAVAGameMode* GM = AAVAGameMode::Get(this))
	{
		GM->MenuMove(1);
	}
}
