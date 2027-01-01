#include "World/FantasyWalker.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"

AFantasyWalker::AFantasyWalker()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(33.f, 88.f);
	bUseControllerRotationYaw = true;

	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(GetCapsuleComponent());
	Eye->SetRelativeLocation(FVector(0.f, 0.f, 70.f));
	Eye->bUsePawnControlRotation = true;
	Eye->SetFieldOfView(85.f);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = 380.f;
	Move->MaxStepHeight = 45.f;
	Move->SetWalkableFloorAngle(50.f);
	Move->JumpZVelocity = 420.f;
	Move->AirControl = 0.3f;
}

void AFantasyWalker::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const APlayerController* Input = Cast<APlayerController>(GetController());
	if (!Input)
	{
		return;
	}

	float MouseX = 0.f;
	float MouseY = 0.f;
	Input->GetInputMouseDelta(MouseX, MouseY);
	AddControllerYawInput(MouseX);
	AddControllerPitchInput(-MouseY);

	const auto Axis = [Input](const FKey& Plus, const FKey& Minus)
	{
		return (Input->IsInputKeyDown(Plus) ? 1.f : 0.f) - (Input->IsInputKeyDown(Minus) ? 1.f : 0.f);
	};
	GetCharacterMovement()->MaxWalkSpeed = Input->IsInputKeyDown(EKeys::LeftShift) ? 720.f : 380.f;
	AddMovementInput(GetActorForwardVector(), Axis(EKeys::W, EKeys::S));
	AddMovementInput(GetActorRightVector(), Axis(EKeys::D, EKeys::A));
	if (Input->WasInputKeyJustPressed(EKeys::SpaceBar))
	{
		Jump();
	}
	else if (!Input->IsInputKeyDown(EKeys::SpaceBar))
	{
		StopJumping();
	}
}

AFantasyCityGameMode::AFantasyCityGameMode()
{
	DefaultPawnClass = AFantasyWalker::StaticClass();
}
