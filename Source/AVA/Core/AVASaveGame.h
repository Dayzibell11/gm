#pragma once

#include "GameFramework/SaveGame.h"
#include "AVASaveGame.generated.h"

UCLASS()
class UAVASaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() int32 Credits = 300;
	UPROPERTY() float Trust = 50.f;
	UPROPERTY() TArray<FString> Flags;
	UPROPERTY() TMap<FString, int32> Upgrades;
	UPROPERTY() TMap<FString, int32> Factions;
	UPROPERTY() bool bIntroSeen = false;
	UPROPERTY() bool bCleared = false;
	UPROPERTY() int32 Difficulty = 0;
	UPROPERTY() FString BestRank;
	UPROPERTY() FString Ending;
};
