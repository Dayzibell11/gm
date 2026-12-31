#pragma once

#include "Engine/GameInstance.h"
#include "AVAGameInstance.generated.h"

class UAVASaveGame;

struct FAVAChoice
{
	FString Text;
	FString Next;
	TArray<TPair<FString, FString>> Effects;
};

struct FAVALine
{
	FString Who;
	FString Text;
	FString Next;
	TArray<FAVAChoice> Choices;
};

/** แคช asset, เซฟ และบทสนทนาที่อ่านจาก Content/AVAData/story.json */
UCLASS()
class UAVAGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;

	UPROPERTY() TMap<FString, TObjectPtr<UObject>> AssetCache;
	UPROPERTY() TObjectPtr<UAVASaveGame> Save;

	void SaveNow();
	void NewSave();
	bool HasSave() const;
	int32 UpgradeLevel(const FString& Id) const;

	TMap<FString, TArray<FAVALine>> Dialogues;
	TMap<FString, TArray<FString>> Chat;
	TArray<FString> ChatUsers;

private:
	void LoadStory();
};
