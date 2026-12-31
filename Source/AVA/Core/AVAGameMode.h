#pragma once

#include "Core/AVACore.h"
#include "Core/AVAGameInstance.h"
#include "GameFramework/GameModeBase.h"
#include "AVAGameMode.generated.h"

class AAVAHero;
class AAVANpc;
class AAVAPlayerController;
class AAVARobot;
class AAVAWorldBuilder;
class ACameraActor;
class UAudioComponent;

enum class EAVAStage : uint8
{
	Title,
	Campus,
	Rescue,
	Waves,
	Boss,
	Result
};

enum class EAVAMenu : uint8
{
	None,
	Title,
	Dialogue,
	Shop,
	Pause,
	Help,
	Fail,
	Result
};

struct FAVAMenuItem
{
	FString Text;
	FString Detail;
	TFunction<void()> Pick;
	bool bEnabled = true;
};

struct FAVAFloater
{
	FVector World = FVector::ZeroVector;
	FString Text;
	FLinearColor Color = FLinearColor::White;
	float Size = 1.f;
	float Age = 0.f;
	float Life = 0.9f;
	float Drift = 0.f;
};

struct FAVAChatLine
{
	FString User;
	FString Text;
	float Age = 0.f;
};

struct FAVAGroundWave
{
	FVector Center = FVector::ZeroVector;
	float Radius = 0.f;
	float Speed = 0.f;
	float Age = 0.f;
	FAVAHit Hit;
	TSet<const AActor*> Done;
};

struct FAVAResult
{
	int32 Collateral = 0;
	int32 Teamwork = 0;
	int32 Trust = 0;
	int32 Total = 0;
	int32 Reward = 0;
	FString Rank;
	FString Ending;
};

/** ผู้กำกับเกม: ลำดับด่าน คะแนนสามด้าน เมนู บทสนทนา และการสู้ */
UCLASS()
class AAVAGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AAVAGameMode();
	virtual void StartPlay() override;
	virtual void Tick(float DeltaTime) override;

	static AAVAGameMode* Get(const UObject* Context);

	// ---- สถานะที่ตัวละครถาม
	bool IsPlayable() const;
	bool IsFighting() const;
	int32 EnemiesAlive() const;
	float AggroRange() const { return Stage == EAVAStage::Rescue ? 1700.f : 100000.f; }
	bool RequestAttackTurn(const AActor* Who) const;
	AAVAHero* GetPartner(const AAVAHero* Of) const;
	AAVAHero* GetPlayerHero() const { return Player; }
	APawn* GetPlayerPawn() const;

	// ---- เหตุการณ์จากการต่อสู้
	void NotifyHeroHit(AAVAHero* Hero, AActor* Target, float Damage, int32 Hits);
	void NotifyHeroHurt(AAVAHero* Hero, float Damage);
	void NotifyHeroDown(AAVAHero* Hero);
	void NotifyOverload(AAVAHero* Hero);
	void NotifyEnemyDown(AActor* Enemy);
	void AddCollateral(int32 Cost, const AActor* By, const FVector& At);
	void AddTeamwork(float Points, const FString& Label, const FVector& At);
	void AddSync(float Amount);
	void AddTrust(float Amount);
	void BandAlarm();
	void GroundWave(const FVector& Center, float Radius, const FAVAHit& Hit, float Speed);
	void SlowMotion(float Scale, float RealSeconds);

	// ---- ข้อความบนจอ
	void Float(const FVector& At, const FString& Text, const FLinearColor& Color, float Size = 1.f);
	void FloatDamage(const FVector& At, float Damage, bool bBig);
	void Toast(const FString& Text);
	void Banner(const FString& Title, const FString& Sub, float Seconds = 2.8f);
	void Chat(const FString& Category, bool bForce = false);

	// ---- อินพุตจาก PlayerController / HUD
	void SetInteract(bool bHeld);
	void SwapHero(bool bForced);
	void TogglePause();
	void MenuMove(int32 Delta);
	void MenuConfirm();
	void MenuPick(int32 Index);

	// ---- ข้อมูลให้ HUD อ่าน
	EAVAStage Stage = EAVAStage::Title;
	EAVAMenu Menu = EAVAMenu::None;
	TArray<FAVAMenuItem> MenuItems;
	int32 MenuIndex = 0;
	int32 MenuRevision = 0;
	FString MenuTitle;
	FString MenuBody;
	FString Speaker;
	FString SpeechFull;
	float SpeechShown = 0.f;

	float Sync = 0.f;
	float Trust = 50.f;
	float Teamwork = 0.f;
	int32 CollateralCost = 0;
	int32 RunMistakes = 0;
	int32 ComboHits = 0;
	float ComboTime = 0.f;
	int32 Rescued = 0;
	int32 Wave = 0;
	int32 Viewers = 1204000;
	float Fade = 1.f;
	FString Objective;
	TArray<FVector> Markers;
	FString Prompt;
	float PromptProgress = 0.f;
	FString ToastText;
	float ToastTime = 0.f;
	FString BannerTitle;
	FString BannerSub;
	float BannerTime = 0.f;
	float BannerLife = 1.f;
	float HurtFlash = 0.f;
	TArray<FAVAFloater> Floaters;
	TArray<FAVAChatLine> ChatLines;
	FAVAResult Result;

	UPROPERTY() TArray<TObjectPtr<AAVAHero>> Heroes;
	UPROPERTY() TObjectPtr<AAVAHero> Player;
	UPROPERTY() TArray<TObjectPtr<AActor>> Enemies;
	UPROPERTY() TObjectPtr<AAVARobot> Boss;

private:
	struct FLinkMark
	{
		const AAVAHero* Hero = nullptr;
		double Time = -100.0;
		double LinkedAt = -100.0;
	};

	UAVAGameInstance* GI() const;
	AAVAPlayerController* PC() const;

	// ลำดับเรื่อง
	void ShowTitle();
	void EnterCampus();
	void StartExam();
	void StartWave(int32 Index);
	void StartBoss();
	void BossMid();
	void BossFinished();
	void ShowResult();
	void Fail();
	void Retry();

	// เครื่องมือ
	void FadeThen(TFunction<void()> Middle);
	void ClearActors();
	void PlaceHeroes(const FString& Area, bool bBandLocked);
	void Control(AAVAHero* Hero);
	void SpawnSentinel(const FVector& At, int32 Rank);
	void SpawnDrone(const FVector& At);
	FVector Spot(const FString& Area, const FString& Mark, float Spread) const;
	void PlayMusic(const FString& Name, float Volume = 0.55f);
	float DifficultyScale() const;
	void KeepInside(AActor* A) const;

	// เมนู + บทสนทนา
	void OpenMenu(EAVAMenu Kind, const FString& Title, const FString& Body, TArray<FAVAMenuItem> Items, int32 Index = 0);
	void CloseMenu();
	void OpenShop();
	void OpenPause();
	void OpenHelp(EAVAMenu Back);
	void Talk(const FString& Id, TFunction<void()> Done);
	void ShowLine();
	void AdvanceLine();
	void Choose(const FAVAChoice Choice);
	void ApplyEffect(const FString& Key, const FString& Value);
	void FrameSpeaker(const FString& Who);
	void EndCinematic(float Blend);
	bool HasFlag(const FString& Flag) const;
	void SetFlag(const FString& Flag);

	void TickInteract(float DeltaTime);
	void TickRevive(float DeltaTime);
	void TickFlow(float DeltaTime);
	void TickWaves(float DeltaTime);

	UPROPERTY() TObjectPtr<AAVAWorldBuilder> Builder;
	UPROPERTY() TArray<TObjectPtr<AAVANpc>> Npcs;
	UPROPERTY() TArray<TObjectPtr<AAVANpc>> Civilians;
	UPROPERTY() TObjectPtr<ACameraActor> CineCamera;
	UPROPERTY() TObjectPtr<UAudioComponent> Music;
	FString MusicName;

	TArray<FAVALine> Lines;
	int32 LineIndex = 0;
	FString DialogueId;
	TFunction<void()> DialogueDone;

	TFunction<void()> FadeMiddle;
	int32 FadeDir = 0;
	TArray<FAVAGroundWave> Waves;
	TMap<TWeakObjectPtr<AActor>, FLinkMark> Links;
	TWeakObjectPtr<AActor> InteractTarget;
	bool bInteractHeld = false;
	bool bCine = false;
	bool bBossMidDone = false;
	bool bAssetsReady = false;
	float SlowLeft = 0.f;
	float FlowTimer = 0.f;
	float ChatCooldown = 0.f;
	float IdleChat = 6.f;
	float TitleOrbit = 0.f;
	double MenuChangedAt = -10.0;
};
