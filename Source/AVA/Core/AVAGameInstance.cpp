#include "Core/AVAGameInstance.h"
#include "Core/AVACore.h"
#include "Core/AVASaveGame.h"
#include "Dom/JsonObject.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	const FString SaveSlot(TEXT("AVA_Save"));

	void ReadStrings(const TArray<TSharedPtr<FJsonValue>>& In, TArray<FString>& Out)
	{
		for (const TSharedPtr<FJsonValue>& V : In)
		{
			Out.Add(V->AsString());
		}
	}
}

void UAVAGameInstance::Init()
{
	Super::Init();
	// อักษรไทยต้องใช้ full shaping
	if (IConsoleVariable* Shaping = IConsoleManager::Get().FindConsoleVariable(TEXT("Slate.DefaultTextShapingMethod")))
	{
		Shaping->Set(2);
	}
	Save = Cast<UAVASaveGame>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	if (!Save)
	{
		NewSave();
	}
	LoadStory();
}

void UAVAGameInstance::NewSave()
{
	Save = Cast<UAVASaveGame>(UGameplayStatics::CreateSaveGameObject(UAVASaveGame::StaticClass()));
}

void UAVAGameInstance::SaveNow()
{
	if (Save)
	{
		UGameplayStatics::SaveGameToSlot(Save, SaveSlot, 0);
	}
}

bool UAVAGameInstance::HasSave() const
{
	return Save && Save->bIntroSeen;
}

int32 UAVAGameInstance::UpgradeLevel(const FString& Id) const
{
	const int32* Level = Save ? Save->Upgrades.Find(Id) : nullptr;
	return Level ? *Level : 0;
}

void UAVAGameInstance::LoadStory()
{
	FString Raw;
	const FString Path = FPaths::ProjectContentDir() / TEXT("AVAData/story.json");
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Raw, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Raw), Root) || !Root.IsValid())
	{
		UE_LOG(LogAVA, Error, TEXT("อ่าน %s ไม่ได้"), *Path);
		return;
	}
	for (const auto& Pair : Root->GetObjectField(TEXT("dialogues"))->Values)
	{
		TArray<FAVALine>& Lines = Dialogues.Add(FString(*Pair.Key));
		for (const TSharedPtr<FJsonValue>& LineValue : Pair.Value->AsArray())
		{
			const TSharedPtr<FJsonObject> L = LineValue->AsObject();
			FAVALine Line;
			Line.Who = L->GetStringField(TEXT("who"));
			Line.Text = L->GetStringField(TEXT("text"));
			Line.Next = L->GetStringField(TEXT("next"));
			for (const TSharedPtr<FJsonValue>& ChoiceValue : L->GetArrayField(TEXT("choices")))
			{
				const TSharedPtr<FJsonObject> C = ChoiceValue->AsObject();
				FAVAChoice Choice;
				Choice.Text = C->GetStringField(TEXT("text"));
				Choice.Next = C->GetStringField(TEXT("next"));
				for (const auto& Fx : C->GetObjectField(TEXT("fx"))->Values)
				{
					Choice.Effects.Emplace(FString(*Fx.Key), Fx.Value->AsString());
				}
				Line.Choices.Add(MoveTemp(Choice));
			}
			Lines.Add(MoveTemp(Line));
		}
	}
	for (const auto& Pair : Root->GetObjectField(TEXT("chat"))->Values)
	{
		ReadStrings(Pair.Value->AsArray(), Chat.Add(FString(*Pair.Key)));
	}
	ReadStrings(Root->GetArrayField(TEXT("users")), ChatUsers);
}
