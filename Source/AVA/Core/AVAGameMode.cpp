#include "Core/AVAGameMode.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Characters/AVADrone.h"
#include "Characters/AVAHero.h"
#include "Characters/AVANpc.h"
#include "Characters/AVARobot.h"
#include "Combat/AVACombatData.h"
#include "Components/AudioComponent.h"
#include "Core/AVAPlayerController.h"
#include "Core/AVASaveGame.h"
#include "Core/AVATags.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/App.h"
#include "Sound/SoundBase.h"
#include "World/AVADestructible.h"
#include "World/AVAFx.h"
#include "World/AVAProjectile.h"
#include "World/AVAWorldBuilder.h"

namespace
{
	const float RepairBudget = 420000.f; // ค่าเสียหายที่ทำให้คะแนนด้านนี้เหลือศูนย์
	const int32 LastWave = 3;

	FString Money(int32 Value)
	{
		return FString::FormatAsNumber(Value);
	}

	struct FNpcRow
	{
		const TCHAR* Id;
		const TCHAR* Mark;
		const TCHAR* Name;
		bool bMin;
		FLinearColor Hair;
		FLinearColor Shirt;
		float Height;
	};

	const FNpcRow NpcRows[] = {
		{ TEXT("gear"), TEXT("npc_gear"), TEXT("ไออุ่น · Gear Lab"), true, FLinearColor(2.6f, 0.9f, 0.7f), FLinearColor(1.f, 0.82f, 0.55f), 0.97f },
		{ TEXT("intel"), TEXT("npc_intel"), TEXT("ธีร์ · Intel"), false, FLinearColor(0.55f, 0.6f, 0.9f), FLinearColor(0.72f, 0.82f, 1.f), 0.98f },
		{ TEXT("media"), TEXT("npc_media"), TEXT("ภูมิ · Media"), false, FLinearColor(2.2f, 1.6f, 0.7f), FLinearColor(1.f, 0.75f, 0.85f), 1.03f },
		{ TEXT("zero"), TEXT("npc_zero"), TEXT("เก้า · Zero Pulse"), true, FLinearColor(0.35f, 0.35f, 0.4f), FLinearColor(0.62f, 0.62f, 0.66f), 1.02f },
		{ TEXT("gate"), TEXT("gate"), TEXT("ครูวายุ · ผู้คุมสอบ"), false, FLinearColor(1.9f, 2.f, 2.2f), FLinearColor(0.4f, 0.45f, 0.6f), 1.08f },
	};

	struct FUpgradeRow
	{
		const TCHAR* Id;
		const TCHAR* Name;
		const TCHAR* Text;
	};

	const FUpgradeRow UpgradeRows[] = {
		{ TEXT("vent"), TEXT("ตัวระบายคลื่น"), TEXT("Recoil สะสมช้าลง 12% ต่อระดับ") },
		{ TEXT("plate"), TEXT("แผ่นรับแรง"), TEXT("พลังชีวิต +15 ทั้งคู่") },
		{ TEXT("cell"), TEXT("แบตเตอรี่ความอึด"), TEXT("ความอึด +15 ทั้งคู่") },
		{ TEXT("chip"), TEXT("ชิปประสาน"), TEXT("เกจซิงก์ขึ้นเร็วขึ้น 20% ต่อระดับ") },
	};

	const TCHAR* HelpText = TEXT(
		"เดิน  W A S D      มอง  เมาส์      วิ่งเร็ว  Shift ค้าง      กระโดด  Space\n"
		"โจมตีเบา  คลิกซ้าย (ต่อได้ 4 จังหวะ)      โจมตีหนัก  คลิกขวา\n"
		"หลบ  Ctrl หรือ C      การ์ด  F ค้าง      ล็อกเป้า  คลิกกลาง หรือ T\n"
		"สกิล 1  Q      สกิล 2  R      ท่าไม้ตาย  X (เกจซิงก์เต็ม)\n"
		"สลับตัว  Tab      คุย / ช่วยเหลือ  E      พักเกม  Esc\n\n"
		"ปกป้อง: ตั้งการ์ดเพื่อเก็บแรง แล้วปล่อยคืนด้วยสกิล 2\n"
		"มิน: ยิงลมจากไกล คลื่นลมปัดกระสุนกลับ และเติมแรงให้ปกป้องที่ตั้งการ์ดอยู่\n"
		"วงส้ม = การ์ดหรือหลบได้      วงแดง = ต้องหลบเท่านั้น\n"
		"Recoil เต็ม ปลอกข้อมือจะช็อตและทำของรอบตัวพัง ของทุกชิ้นหักคะแนน");
}

AAVAGameMode::AAVAGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	DefaultPawnClass = nullptr;
	HUDClass = nullptr;
	PlayerControllerClass = AAVAPlayerController::StaticClass();
}

AAVAGameMode* AAVAGameMode::Get(const UObject* Context)
{
	const UWorld* W = Context ? Context->GetWorld() : nullptr;
	return W ? W->GetAuthGameMode<AAVAGameMode>() : nullptr;
}

UAVAGameInstance* AAVAGameMode::GI() const
{
	return GetGameInstance<UAVAGameInstance>();
}

AAVAPlayerController* AAVAGameMode::PC() const
{
	return Cast<AAVAPlayerController>(UGameplayStatics::GetPlayerController(this, 0));
}

APawn* AAVAGameMode::GetPlayerPawn() const
{
	return Player;
}

void AAVAGameMode::StartPlay()
{
	Super::StartPlay();
	Builder = GetWorld()->SpawnActor<AAVAWorldBuilder>();
	bAssetsReady = Builder && Builder->Build();
	CineCamera = GetWorld()->SpawnActor<ACameraActor>();
	if (CineCamera)
	{
		CineCamera->GetCameraComponent()->SetConstraintAspectRatio(false);
		CineCamera->GetCameraComponent()->SetFieldOfView(48.f);
	}
	if (!bAssetsReady)
	{
		Fade = 0.f;
		TArray<FAVAMenuItem> Items;
		Items.Add({ TEXT("ออก"), TEXT(""), [this]() { UKismetSystemLibrary::QuitGame(this, PC(), EQuitPreference::Quit, false); } });
		OpenMenu(EAVAMenu::Help, TEXT("ยังไม่ได้ติดตั้ง asset"),
			TEXT("เปิดโปรเจกต์ใน Unreal Editor แล้วรอหน้าต่าง \"AVA: ติดตั้ง asset ครั้งแรก\" ทำงานจนเสร็จ\nหรือพิมพ์ในช่อง Cmd ของ Editor:  py import ava_setup; ava_setup.run(True)"), MoveTemp(Items));
		return;
	}
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (const EAVAHero Who : { EAVAHero::Pokpong, EAVAHero::Min })
	{
		const FVector At = Builder->GetMark(TEXT("campus"), TEXT("start")).GetLocation() + FVector(200.f * (int32)Who, 0.f, 95.f);
		AAVAHero* H = GetWorld()->SpawnActor<AAVAHero>(At, FRotator(0.f, -90.f, 0.f), SpawnParams);
		H->SetupHero(Who);
		Heroes.Add(H);
	}
	Trust = GI() && GI()->Save ? GI()->Save->Trust : 50.f;
	PlaceHeroes(TEXT("campus"), true);
	ShowTitle();
}

// ------------------------------------------------------------------ คำถามสถานะ
bool AAVAGameMode::IsPlayable() const
{
	return Menu == EAVAMenu::None && FadeDir == 0 && Stage != EAVAStage::Title && Stage != EAVAStage::Result;
}

bool AAVAGameMode::IsFighting() const
{
	return IsPlayable() && Stage != EAVAStage::Campus;
}

int32 AAVAGameMode::EnemiesAlive() const
{
	int32 Count = 0;
	for (const AActor* A : Enemies)
	{
		const IAVAHittable* H = IsValid(A) ? Cast<IAVAHittable>(A) : nullptr;
		Count += H && H->IsTargetable() ? 1 : 0;
	}
	return Count;
}

bool AAVAGameMode::RequestAttackTurn(const AActor* Who) const
{
	if (Who == Boss)
	{
		return true;
	}
	int32 Busy = 0;
	for (const AActor* A : Enemies)
	{
		const AAVARobot* R = IsValid(A) ? Cast<AAVARobot>(A) : nullptr;
		if (R && R != Who && R->Combat->HasState(AVATags::Attacking))
		{
			++Busy;
		}
	}
	return Busy < (Stage == EAVAStage::Boss ? 1 : 2);
}

AAVAHero* AAVAGameMode::GetPartner(const AAVAHero* Of) const
{
	for (AAVAHero* H : Heroes)
	{
		if (H != Of)
		{
			return H;
		}
	}
	return nullptr;
}

float AAVAGameMode::DifficultyScale() const
{
	return 1.f + 0.28f * (GI() && GI()->Save ? GI()->Save->Difficulty : 0);
}

// ------------------------------------------------------------------ เครื่องมือ
void AAVAGameMode::FadeThen(TFunction<void()> Middle)
{
	FadeMiddle = MoveTemp(Middle);
	FadeDir = 1;
}

void AAVAGameMode::ClearActors()
{
	for (AActor* A : Enemies)
	{
		if (IsValid(A))
		{
			A->Destroy();
		}
	}
	for (AAVANpc* N : Npcs)
	{
		if (IsValid(N))
		{
			N->Destroy();
		}
	}
	for (AAVANpc* N : Civilians)
	{
		if (IsValid(N))
		{
			N->Destroy();
		}
	}
	for (TActorIterator<AAVAProjectile> It(GetWorld()); It; ++It)
	{
		It->Destroy();
	}
	Enemies.Reset();
	Npcs.Reset();
	Civilians.Reset();
	Links.Reset();
	Waves.Reset();
	Markers.Reset();
	Boss = nullptr;
	ComboHits = 0;
	Prompt.Reset();
}

void AAVAGameMode::Control(AAVAHero* Hero)
{
	AAVAPlayerController* Controller = PC();
	if (!Controller || !Hero || Controller->GetPawn() == Hero)
	{
		Player = Hero;
		return;
	}
	AAVAHero* Old = Player;
	const FRotator View = Controller->GetControlRotation();
	AController* Brain = Hero->GetController();
	Controller->Possess(Hero);
	Controller->SetControlRotation(View);
	if (Brain && Brain != Controller)
	{
		Brain->Destroy();
	}
	Player = Hero;
	if (Old && Old != Hero)
	{
		Old->BecomeCompanion();
	}
}

void AAVAGameMode::PlaceHeroes(const FString& Area, bool bBandLocked)
{
	if (Heroes.Num() < 2)
	{
		return;
	}
	const FTransform A = Builder->GetMark(Area, TEXT("start"));
	const FTransform B = Builder->GetMark(Area, TEXT("partner"));
	for (AAVAHero* H : Heroes)
	{
		H->ResetFor(bBandLocked);
	}
	Control(Heroes[0]);
	Heroes[0]->Warp(A.GetLocation(), (float)A.Rotator().Yaw);
	Heroes[1]->Warp(B.GetLocation(), (float)B.Rotator().Yaw);
}

FVector AAVAGameMode::Spot(const FString& Area, const FString& Mark, float Spread) const
{
	const FVector2D R = FMath::RandPointInCircle(Spread);
	return Builder->GetMark(Area, Mark).GetLocation() + FVector(R.X, R.Y, 0.f);
}

void AAVAGameMode::SpawnSentinel(const FVector& At, int32 Rank)
{
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FRotator Face = Player ? FRotator(0.f, (Player->GetActorLocation() - At).Rotation().Yaw, 0.f) : FRotator::ZeroRotator;
	if (AAVARobot* R = GetWorld()->SpawnActor<AAVARobot>(At + FVector(0, 0, 130.f), Face, SpawnParams))
	{
		R->SetupRobot(false, Rank, DifficultyScale());
		Enemies.Add(R);
		AAVAFx::Shockwave(this, At, AVA::Cyan, 190.f, 0.5f);
	}
}

void AAVAGameMode::SpawnDrone(const FVector& At)
{
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	if (AAVADrone* D = GetWorld()->SpawnActor<AAVADrone>(At + FVector(0, 0, 420.f), FRotator::ZeroRotator, SpawnParams))
	{
		D->SetupDrone(DifficultyScale());
		Enemies.Add(D);
	}
}

void AAVAGameMode::PlayMusic(const FString& Name, float Volume)
{
	if (MusicName == Name && Music && Music->IsPlaying())
	{
		return;
	}
	MusicName = Name;
	if (Music)
	{
		Music->FadeOut(1.f, 0.f);
	}
	Music = nullptr;
	if (USoundBase* S = AVA::Sound(this, Name))
	{
		Music = UGameplayStatics::SpawnSound2D(this, S, Volume, 1.f, 0.f, nullptr, false, true);
		if (Music)
		{
			Music->FadeIn(1.2f, Volume);
		}
	}
}

void AAVAGameMode::KeepInside(AActor* A) const
{
	if (!IsValid(A) || !Builder)
	{
		return;
	}
	const FString Area = Stage == EAVAStage::Boss ? TEXT("stadium") : (Stage == EAVAStage::Rescue || Stage == EAVAStage::Waves ? TEXT("town") : TEXT("campus"));
	const FVector Origin = Builder->GetOrigin(Area);
	FVector P = A->GetActorLocation() - Origin;
	const FVector Before = P;
	if (Area == TEXT("stadium"))
	{
		const FVector Flat = FVector(P.X, P.Y, 0.0).GetClampedToMaxSize(2430.0);
		P = FVector(Flat.X, Flat.Y, P.Z);
	}
	else if (Area == TEXT("town"))
	{
		P.X = FMath::Clamp(P.X, -6300.0, 6300.0);
		P.Y = FMath::Clamp(P.Y, -6300.0, 6300.0);
	}
	else
	{
		P.X = FMath::Clamp(P.X, -5850.0, 5850.0);
		P.Y = FMath::Clamp(P.Y, -3600.0, 5000.0);
	}
	if (P.Z < -400.0)
	{
		P.Z = 200.0;
	}
	if (!P.Equals(Before, 0.5))
	{
		A->SetActorLocation(Origin + P);
	}
}

bool AAVAGameMode::HasFlag(const FString& Flag) const
{
	return GI() && GI()->Save && GI()->Save->Flags.Contains(Flag);
}

void AAVAGameMode::SetFlag(const FString& Flag)
{
	if (GI() && GI()->Save)
	{
		GI()->Save->Flags.AddUnique(Flag);
	}
}

// ------------------------------------------------------------------ ลำดับเรื่อง
void AAVAGameMode::ShowTitle()
{
	Stage = EAVAStage::Title;
	bCine = true;
	FadeDir = -1;
	PlayMusic(TEXT("bgm_campus"));
	if (AAVAPlayerController* Controller = PC())
	{
		Controller->SetViewTarget(CineCamera);
	}
	TArray<FAVAMenuItem> Items;
	const bool bSave = GI() && GI()->HasSave();
	if (bSave)
	{
		Items.Add({ TEXT("เล่นต่อ"), TEXT(""), [this]() { CloseMenu(); FadeThen([this]() { EnterCampus(); }); } });
	}
	Items.Add({ TEXT("เริ่มใหม่"), bSave ? TEXT("ลบเซฟเดิม") : TEXT(""), [this]()
	{
		if (UAVAGameInstance* G = GI())
		{
			G->NewSave();
			Trust = G->Save->Trust;
		}
		CloseMenu();
		FadeThen([this]() { EnterCampus(); });
	} });
	if (GI() && GI()->Save && GI()->Save->bCleared)
	{
		Items.Add({ TEXT("ท้าสอบสนาม 07"), TEXT("ระดับ ") + FString::FromInt(GI()->Save->Difficulty + 1), [this]() { CloseMenu(); FadeThen([this]() { StartExam(); }); } });
	}
	Items.Add({ TEXT("วิธีเล่น"), TEXT(""), [this]() { OpenHelp(EAVAMenu::Title); } });
	Items.Add({ TEXT("ออกจากเกม"), TEXT(""), [this]() { UKismetSystemLibrary::QuitGame(this, PC(), EQuitPreference::Quit, false); } });
	OpenMenu(EAVAMenu::Title, TEXT("AVA: FIRST PULSE"), TEXT("โรงเรียนเตรียมผู้พิทักษ์อารยะ"), MoveTemp(Items));
}

void AAVAGameMode::EnterCampus()
{
	ClearActors();
	Stage = EAVAStage::Campus;
	Builder->SetMood(0.f);
	Builder->RestoreProps(TEXT("campus"));
	PlaceHeroes(TEXT("campus"), true);
	PlayMusic(TEXT("bgm_campus"));
	Trust = GI()->Save->Trust;
	EndCinematic(0.f);

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (const FNpcRow& Row : NpcRows)
	{
		const FTransform T = Builder->GetMark(TEXT("campus"), Row.Mark);
		const bool bTeacher = FString(Row.Id) == TEXT("gate");
		const FVector At = T.GetLocation() + (bTeacher ? FVector(-240.f, -120.f, 0.f) : FVector::ZeroVector);
		const FRotator Face = bTeacher ? FRotator(0.f, -60.f, 0.f) : T.Rotator();
		if (AAVANpc* N = GetWorld()->SpawnActor<AAVANpc>(At + FVector(0, 0, 95.f), Face, SpawnParams))
		{
			N->SetupNpc(Row.Id, Row.Name, Row.bMin, Row.Hair, Row.Shirt, Row.Height);
			Npcs.Add(N);
			if (bTeacher)
			{
				Markers.Add(At + FVector(0, 0, 230.f));
			}
		}
	}
	Objective = GI()->Save->bCleared ? TEXT("คุยกับครูวายุที่ประตูสนามซ้อมเพื่อสอบซ้ำ") : TEXT("ไปหาครูวายุที่ประตูสนามซ้อม (แวะคุยกับคนอื่นก่อนได้)");
	if (!GI()->Save->bIntroSeen)
	{
		Talk(TEXT("intro"), [this]()
		{
			GI()->Save->bIntroSeen = true;
			GI()->SaveNow();
			Banner(TEXT("โรงเรียน AVA"), TEXT("ปลอกข้อมือยังล็อกอยู่ ห้ามใช้พลังนอกสนามซ้อม"));
		});
	}
	else
	{
		Banner(TEXT("โรงเรียน AVA"), TEXT("ปลอกข้อมือยังล็อกอยู่ ห้ามใช้พลังนอกสนามซ้อม"));
	}
}

void AAVAGameMode::StartExam()
{
	ClearActors();
	Stage = EAVAStage::Rescue;
	Rescued = 0;
	Wave = 0;
	Sync = 25.f;
	Teamwork = 20.f;
	CollateralCost = 0;
	bBossMidDone = false;
	Trust = GI()->Save->Trust;
	GI()->Save->Flags.Remove(TEXT("unleashed"));
	GI()->Save->Flags.Remove(TEXT("together"));
	Result = FAVAResult();
	Builder->SetMood(0.f);
	Builder->RestoreProps(TEXT("town"));
	PlaceHeroes(TEXT("town"), false);
	PlayMusic(TEXT("bgm_town"), 0.5f);
	EndCinematic(0.f);

	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	for (int32 i = 1; i <= 4; ++i)
	{
		const FTransform T = Builder->GetMark(TEXT("town"), FString::Printf(TEXT("civ%d"), i));
		if (AAVANpc* N = GetWorld()->SpawnActor<AAVANpc>(T.GetLocation() + FVector(0, 0, 95.f), T.Rotator(), SpawnParams))
		{
			N->SetupCivilian(i);
			Civilians.Add(N);
		}
		// หุ่นเฝ้าอยู่ฝั่งที่หันเข้าหากลางเมือง
		const FVector In = (Builder->GetOrigin(TEXT("town")) - T.GetLocation()).GetSafeNormal2D();
		SpawnSentinel(T.GetLocation() + In * 420.f + FVector(In.Y, -In.X, 0.f) * 120.f, i == 4 ? 1 : 0);
		if (i == 2 || i == 3)
		{
			SpawnDrone(T.GetLocation() + In * 500.f);
		}
	}
	Objective = TEXT("อพยพพลเรือนจำลอง  0/4");
	Talk(TEXT("exam_start"), [this]() { Banner(TEXT("สนาม 07 · เมืองร้างจำลอง"), TEXT("ปลอกข้อมือปลดล็อก — อพยพพลเรือน 4 ราย")); });
}

void AAVAGameMode::StartWave(int32 Index)
{
	Stage = EAVAStage::Waves;
	Wave = Index;
	Objective = FString::Printf(TEXT("คุมพื้นที่สี่แยก  ระลอก %d/%d"), Index, LastWave);
	Banner(FString::Printf(TEXT("ระลอก %d"), Index), Index == LastWave ? TEXT("หุ่นชั้นสูงกำลังมา") : TEXT("คุมพื้นที่ อย่าให้ทีมแตก"), 2.f);
	const FString Town = TEXT("town");
	auto Bot = [this, &Town](int32 Gate, int32 Rank) { SpawnSentinel(Spot(Town, FString::Printf(TEXT("e%d"), Gate), 200.f), Rank); };
	auto Fly = [this, &Town](int32 Gate) { SpawnDrone(Spot(Town, FString::Printf(TEXT("e%d"), Gate), 200.f)); };
	if (Index == 1)
	{
		Bot(1, 0); Bot(2, 0); Bot(4, 0);
	}
	else if (Index == 2)
	{
		Bot(1, 0); Bot(3, 1); Fly(2); Fly(4);
	}
	else
	{
		Bot(1, 2); Bot(2, 0); Bot(4, 1); Fly(3);
	}
}

void AAVAGameMode::StartBoss()
{
	ClearActors();
	Stage = EAVAStage::Boss;
	bBossMidDone = false;
	Builder->SetMood(1.f);
	Builder->RestoreProps(TEXT("stadium"));
	const float KeepSync = Sync;
	PlaceHeroes(TEXT("stadium"), false);
	Sync = FMath::Max(KeepSync, 40.f);
	PlayMusic(TEXT("bgm_boss"), 0.6f);
	EndCinematic(0.f);

	const FTransform T = Builder->GetMark(TEXT("stadium"), TEXT("boss"));
	FActorSpawnParameters SpawnParams;
	SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Boss = GetWorld()->SpawnActor<AAVARobot>(T.GetLocation() + FVector(0, 0, 190.f), T.Rotator(), SpawnParams);
	if (Boss)
	{
		Boss->SetupRobot(true, 3, DifficultyScale());
		Enemies.Add(Boss);
		Boss->Roar();
	}
	Objective = TEXT("หยุด KERBEROS ก่อนมันพังอัฒจันทร์");
	Banner(TEXT("KERBEROS"), TEXT("อาวุธที่สร้างจากข้อมูลปลอกข้อมือของนักเรียนทุกรุ่น"), 3.4f);
	Chat(TEXT("boss"), true);
}

void AAVAGameMode::BossMid()
{
	bBossMidDone = true;
	Talk(TEXT("boss_mid"), [this]()
	{
		if (HasFlag(TEXT("unleashed")))
		{
			Heroes[0]->SetUnleashed(true);
			Heroes[0]->Charge = 100.f;
			Heroes[0]->Combat->SetState(AVATags::Suppressed, false);
			Banner(TEXT("ปลดปลอก"), TEXT("แรงขึ้นมาก แต่ Recoil พุ่งเกือบสองเท่า"));
		}
		else
		{
			Sync = 100.f;
			for (AAVAHero* H : Heroes)
			{
				H->Recoil = 0.f;
				if (H->Combat->IsAlive())
				{
					H->Combat->Heal(H->Combat->MaxHealth * 0.4f);
				}
			}
			Banner(TEXT("ซิงก์เต็ม"), TEXT("กด X ปล่อยท่าไม้ตายพร้อมคู่หู"));
		}
		if (Boss)
		{
			Boss->SetPhaseTwo();
		}
		SpawnSentinel(Spot(TEXT("stadium"), TEXT("e1"), 80.f), 0);
		SpawnDrone(Spot(TEXT("stadium"), TEXT("e2"), 80.f));
	});
}

void AAVAGameMode::BossFinished()
{
	Talk(TEXT("boss_end"), [this]() { ShowResult(); });
}

void AAVAGameMode::ShowResult()
{
	Stage = EAVAStage::Result;
	Builder->SetMood(0.f);
	UAVASaveGame* S = GI()->Save;
	Result.Collateral = FMath::RoundToInt(100.f * FMath::Clamp(1.f - CollateralCost / RepairBudget, 0.f, 1.f));
	Result.Teamwork = FMath::RoundToInt(FMath::Clamp(Teamwork, 0.f, 100.f));
	Result.Trust = FMath::RoundToInt(FMath::Clamp(Trust, 0.f, 100.f));
	Result.Total = FMath::RoundToInt(Result.Collateral * 0.34f + Result.Teamwork * 0.33f + Result.Trust * 0.33f);
	Result.Rank = Result.Total >= 88 ? TEXT("S") : Result.Total >= 75 ? TEXT("A") : Result.Total >= 60 ? TEXT("B") : Result.Total >= 45 ? TEXT("C") : TEXT("D");
	Result.Reward = 150 + Result.Total * 5;
	Result.Ending = S->Ending;
	S->Credits += Result.Reward;
	S->Trust = FMath::Clamp(FMath::Lerp(S->Trust, Trust, 0.6f), 20.f, 85.f);
	S->bCleared = true;
	const FString Order = TEXT("DCBAS");
	int32 OldRank = -1, NewRank = -1;
	if (!S->BestRank.IsEmpty())
	{
		Order.FindChar(S->BestRank[0], OldRank);
	}
	Order.FindChar(Result.Rank[0], NewRank);
	if (NewRank > OldRank)
	{
		S->BestRank = Result.Rank;
	}
	GI()->SaveNow();
	AVA::PlayUI(this, TEXT("cheer"), 0.8f);

	PlaceHeroes(TEXT("stadium"), false);
	for (AAVAHero* H : Heroes)
	{
		if (H->Combat->MoveSet)
		{
			H->Combat->PlayAction(H->Combat->MoveSet->Victory, AVATags::Busy);
		}
	}
	FrameSpeaker(TEXT("ทั้งคู่"));
	TArray<FAVAMenuItem> Items;
	Items.Add({ TEXT("กลับโรงเรียน"), TEXT(""), [this]() { CloseMenu(); FadeThen([this]() { EnterCampus(); }); } });
	Items.Add({ TEXT("สอบซ้ำ ระดับยากขึ้น"), TEXT(""), [this]()
	{
		GI()->Save->Difficulty = FMath::Min(GI()->Save->Difficulty + 1, 5);
		GI()->SaveNow();
		CloseMenu();
		FadeThen([this]() { StartExam(); });
	} });
	OpenMenu(EAVAMenu::Result, TEXT("ผลการสอบภาคสนาม"), TEXT(""), MoveTemp(Items));
}

void AAVAGameMode::Fail()
{
	AVA::PlayUI(this, TEXT("fail"), 0.9f);
	TArray<FAVAMenuItem> Items;
	Items.Add({ TEXT("ลองช่วงนี้อีกครั้ง"), TEXT(""), [this]() { CloseMenu(); FadeThen([this]() { Retry(); }); } });
	Items.Add({ TEXT("กลับโรงเรียน"), TEXT(""), [this]() { CloseMenu(); FadeThen([this]() { EnterCampus(); }); } });
	OpenMenu(EAVAMenu::Fail, TEXT("ทีมล้มทั้งคู่"), TEXT("ครูวายุสั่งหยุดหุ่นทั้งสนาม พักหายใจแล้วเริ่มช่วงนี้ใหม่ได้"), MoveTemp(Items));
}

void AAVAGameMode::Retry()
{
	Trust = FMath::Max(20.f, Trust - 4.f);
	if (Stage == EAVAStage::Boss)
	{
		StartBoss();
	}
	else if (Stage == EAVAStage::Waves)
	{
		ClearActors();
		PlaceHeroes(TEXT("town"), false);
		StartWave(FMath::Max(1, Wave));
	}
	else
	{
		StartExam();
	}
}

// ------------------------------------------------------------------ เหตุการณ์จากการต่อสู้
void AAVAGameMode::NotifyHeroHit(AAVAHero* Hero, AActor* Target, float Damage, int32 Hits)
{
	AddSync(Damage * 0.16f);
	if (Hero == Player)
	{
		ComboHits += Hits;
		ComboTime = 2.6f;
		if (ComboHits > 0 && ComboHits % 12 == 0)
		{
			AddTrust(1.f);
			Chat(TEXT("good"));
		}
	}
	if (!Target)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	FLinkMark& Mark = Links.FindOrAdd(Target);
	if (Mark.Hero && Mark.Hero != Hero && Now - Mark.Time < 1.5 && Now - Mark.LinkedAt > 4.0)
	{
		Mark.LinkedAt = Now;
		AddTeamwork(4.f, TEXT("ประสาน!"), Target->GetActorLocation() + FVector(0, 0, 130.f));
	}
	Mark.Hero = Hero;
	Mark.Time = Now;
}

void AAVAGameMode::NotifyHeroHurt(AAVAHero* Hero, float Damage)
{
	if (Hero == Player)
	{
		HurtFlash = 1.f;
		ComboHits = 0;
		if (Damage > 14.f)
		{
			Chat(TEXT("hurt"));
		}
	}
}

void AAVAGameMode::NotifyHeroDown(AAVAHero* Hero)
{
	AddTrust(-4.f);
	Chat(TEXT("hurt"), true);
	const AAVAHero* Partner = GetPartner(Hero);
	if (Hero == Player && Partner && Partner->Combat->IsAlive())
	{
		SwapHero(true);
		Toast(TEXT("คู่หูล้ม! เข้าไปใกล้แล้วกด E ค้างเพื่อช่วย"));
	}
}

void AAVAGameMode::NotifyOverload(AAVAHero* Hero)
{
	AddTrust(-5.f);
	Teamwork = FMath::Max(0.f, Teamwork - 4.f);
	Float(Hero->GetAimPoint() + FVector(0, 0, 70.f), TEXT("OVERLOAD"), AVA::Red, 1.5f);
	Chat(TEXT("overload"), true);
	if (Hero == Player)
	{
		Toast(TEXT("Recoil เต็ม ปลอกข้อมือช็อต — พักการใช้สกิลเมื่อแถบเป็นสีแดง"));
	}
}

void AAVAGameMode::NotifyEnemyDown(AActor* Enemy)
{
	AddTrust(0.8f);
	AddSync(6.f);
	Chat(TEXT("good"));
	if (Enemy == Boss)
	{
		SlowMotion(0.2f, 1.4f);
		Banner(TEXT("KERBEROS หยุดทำงาน"), TEXT(""), 3.f);
		for (AActor* A : Enemies)
		{
			if (IsValid(A) && A != Boss)
			{
				A->Destroy();
			}
		}
		Enemies.Reset();
		Enemies.Add(Enemy);
		FlowTimer = 3.6f;
	}
	else if (EnemiesAlive() == 0 && Stage == EAVAStage::Waves)
	{
		SlowMotion(0.3f, 0.6f);
		FlowTimer = 2.2f;
	}
}

void AAVAGameMode::AddCollateral(int32 Cost, const AActor* By, const FVector& At)
{
	if (Stage == EAVAStage::Campus)
	{
		AddTrust(-2.f);
		Float(At, FString::Printf(TEXT("-฿%s"), *Money(Cost)), AVA::Red, 1.1f);
		return;
	}
	// ของที่หุ่นทำพังคิดครึ่งเดียว เพราะผู้พิทักษ์ยังมีหน้าที่ล่อมันออกมา
	const bool bMine = By && By->IsA<AAVAHero>();
	const int32 Charged = bMine ? Cost : Cost / 2;
	CollateralCost += Charged;
	AddTrust(-FMath::Clamp(Charged / 12000.f, 0.f, 4.f));
	Float(At, FString::Printf(TEXT("-฿%s"), *Money(Charged)), AVA::Red, Charged > 20000 ? 1.5f : 1.f);
	if (Charged > 8000)
	{
		Chat(TEXT("damage"));
	}
}

void AAVAGameMode::AddTeamwork(float Points, const FString& Label, const FVector& At)
{
	Teamwork = FMath::Clamp(Teamwork + Points, 0.f, 100.f);
	AddSync(Points * 1.2f);
	AddTrust(Points * 0.15f);
	Float(At, Label, AVA::Cyan, 1.2f);
}

void AAVAGameMode::AddSync(float Amount)
{
	const float Scale = 1.f + 0.2f * (GI() ? GI()->UpgradeLevel(TEXT("chip")) : 0);
	const float Old = Sync;
	Sync = FMath::Clamp(Sync + Amount * Scale, 0.f, 100.f);
	if (Old < 100.f && Sync >= 100.f)
	{
		AVA::PlayUI(this, TEXT("charge"), 0.6f);
		Toast(TEXT("ซิงก์เต็ม — กด X"));
	}
}

void AAVAGameMode::AddTrust(float Amount)
{
	Trust = FMath::Clamp(Trust + Amount, 0.f, 100.f);
	Viewers = FMath::Max(300000, Viewers + FMath::RoundToInt(Amount * 9000.f));
}

void AAVAGameMode::BandAlarm()
{
	AddTrust(-2.f);
	Toast(TEXT("ปลอกข้อมือล็อกอยู่! ใช้พลังในที่สาธารณะไม่ได้"));
	Chat(TEXT("band"), true);
}

void AAVAGameMode::GroundWave(const FVector& Center, float Radius, const FAVAHit& Hit, float Speed)
{
	FAVAGroundWave W;
	W.Center = Center;
	W.Radius = Radius;
	W.Speed = Speed;
	W.Hit = Hit;
	Waves.Add(W);
	for (TActorIterator<AAVADestructible> It(GetWorld()); It; ++It)
	{
		const FVector To = It->GetActorLocation() - Center;
		if (To.Size2D() < Radius * 0.6f)
		{
			FAVAHit H = Hit;
			H.Damage *= 2.f;
			H.Knockback = To.GetSafeNormal2D() * 600.f;
			It->ReceiveHit(H);
		}
	}
}

void AAVAGameMode::SlowMotion(float Scale, float RealSeconds)
{
	SlowLeft = FMath::Max(SlowLeft, RealSeconds);
	UGameplayStatics::SetGlobalTimeDilation(this, Scale);
}

// ------------------------------------------------------------------ ข้อความบนจอ
void AAVAGameMode::Float(const FVector& At, const FString& Text, const FLinearColor& Color, float Size)
{
	FAVAFloater F;
	F.World = At;
	F.Text = Text;
	F.Color = Color;
	F.Size = Size;
	F.Life = 1.2f;
	Floaters.Add(F);
	if (Floaters.Num() > 24)
	{
		Floaters.RemoveAt(0);
	}
}

void AAVAGameMode::FloatDamage(const FVector& At, float Damage, bool bBig)
{
	FAVAFloater F;
	F.World = At + FMath::VRand() * 18.f;
	F.Text = FString::FromInt(FMath::Max(1, FMath::RoundToInt(Damage)));
	F.Color = bBig ? AVA::Gold : FLinearColor::White;
	F.Size = bBig ? 1.35f : 0.95f;
	F.Life = 0.7f;
	F.Drift = FMath::FRandRange(-46.f, 46.f);
	Floaters.Add(F);
	if (Floaters.Num() > 24)
	{
		Floaters.RemoveAt(0);
	}
}

void AAVAGameMode::Toast(const FString& Text)
{
	ToastText = Text;
	ToastTime = 3.f;
}

void AAVAGameMode::Banner(const FString& Title, const FString& Sub, float Seconds)
{
	BannerTitle = Title;
	BannerSub = Sub;
	BannerTime = BannerLife = Seconds;
}

void AAVAGameMode::Chat(const FString& Category, bool bForce)
{
	const UAVAGameInstance* G = GI();
	const TArray<FString>* Texts = G ? G->Chat.Find(Category) : nullptr;
	if (!Texts || Texts->Num() == 0 || G->ChatUsers.Num() == 0 || (ChatCooldown > 0.f && !bForce))
	{
		return;
	}
	ChatCooldown = 1.6f;
	FAVAChatLine L;
	L.User = G->ChatUsers[FMath::RandRange(0, G->ChatUsers.Num() - 1)];
	L.Text = (*Texts)[FMath::RandRange(0, Texts->Num() - 1)];
	ChatLines.Add(L);
	if (ChatLines.Num() > 5)
	{
		ChatLines.RemoveAt(0);
	}
}

// ------------------------------------------------------------------ เมนู
void AAVAGameMode::OpenMenu(EAVAMenu Kind, const FString& Title, const FString& Body, TArray<FAVAMenuItem> Items, int32 Index)
{
	Menu = Kind;
	MenuTitle = Title;
	MenuBody = Body;
	MenuItems = MoveTemp(Items);
	MenuIndex = FMath::Clamp(Index, 0, FMath::Max(0, MenuItems.Num() - 1));
	++MenuRevision;
	MenuChangedAt = FPlatformTime::Seconds();
	bInteractHeld = false;
	if (AAVAPlayerController* Controller = PC())
	{
		Controller->SetMenuMode(true);
	}
}

void AAVAGameMode::CloseMenu()
{
	Menu = EAVAMenu::None;
	MenuItems.Reset();
	++MenuRevision;
	MenuChangedAt = FPlatformTime::Seconds();
	UGameplayStatics::SetGamePaused(this, false);
	if (AAVAPlayerController* Controller = PC())
	{
		Controller->SetMenuMode(false);
	}
}

void AAVAGameMode::MenuMove(int32 Delta)
{
	if (Menu == EAVAMenu::None || MenuItems.Num() < 2)
	{
		return;
	}
	MenuIndex = (MenuIndex + Delta + MenuItems.Num()) % MenuItems.Num();
	AVA::PlayUI(this, TEXT("ui_move"), 0.4f);
}

void AAVAGameMode::MenuConfirm()
{
	if (Menu != EAVAMenu::None && FPlatformTime::Seconds() - MenuChangedAt > 0.2)
	{
		MenuPick(MenuIndex);
	}
}

void AAVAGameMode::MenuPick(int32 Index)
{
	if (Menu == EAVAMenu::None || !MenuItems.IsValidIndex(Index) || FadeDir > 0)
	{
		return;
	}
	if (Menu == EAVAMenu::Dialogue && SpeechShown < SpeechFull.Len())
	{
		SpeechShown = (float)SpeechFull.Len(); // กดครั้งแรก = แสดงข้อความให้ครบ
		return;
	}
	if (!MenuItems[Index].bEnabled)
	{
		AVA::PlayUI(this, TEXT("ui_back"), 0.5f);
		return;
	}
	AVA::PlayUI(this, TEXT("ui_ok"), 0.45f);
	// คัดลอกก่อน เพราะคำสั่งอาจสร้างเมนูใหม่ทับรายการเดิม
	const TFunction<void()> Pick = MenuItems[Index].Pick;
	if (Pick)
	{
		Pick();
	}
}

void AAVAGameMode::TogglePause()
{
	if (Menu == EAVAMenu::Pause)
	{
		CloseMenu();
	}
	else if (IsPlayable())
	{
		OpenPause();
	}
}

void AAVAGameMode::OpenPause()
{
	TArray<FAVAMenuItem> Items;
	Items.Add({ TEXT("เล่นต่อ"), TEXT(""), [this]() { CloseMenu(); } });
	Items.Add({ TEXT("วิธีเล่น"), TEXT(""), [this]() { OpenHelp(EAVAMenu::Pause); } });
	if (Stage != EAVAStage::Campus)
	{
		Items.Add({ TEXT("เริ่มช่วงนี้ใหม่"), TEXT(""), [this]() { CloseMenu(); FadeThen([this]() { Retry(); }); } });
		Items.Add({ TEXT("กลับโรงเรียน"), TEXT("ผลสอบรอบนี้จะหาย"), [this]() { CloseMenu(); FadeThen([this]() { EnterCampus(); }); } });
	}
	Items.Add({ TEXT("บันทึกและออก"), TEXT(""), [this]()
	{
		GI()->SaveNow();
		UKismetSystemLibrary::QuitGame(this, PC(), EQuitPreference::Quit, false);
	} });
	OpenMenu(EAVAMenu::Pause, TEXT("พักเกม"), TEXT(""), MoveTemp(Items));
	UGameplayStatics::SetGamePaused(this, true);
}

void AAVAGameMode::OpenHelp(EAVAMenu Back)
{
	TArray<FAVAMenuItem> Items;
	Items.Add({ TEXT("กลับ"), TEXT(""), [this, Back]()
	{
		if (Back == EAVAMenu::Pause)
		{
			OpenPause();
		}
		else
		{
			ShowTitle();
		}
	} });
	OpenMenu(EAVAMenu::Help, TEXT("วิธีเล่น"), HelpText, MoveTemp(Items));
}

void AAVAGameMode::OpenShop()
{
	const int32 Keep = Menu == EAVAMenu::Shop ? MenuIndex : 0;
	TArray<FAVAMenuItem> Items;
	UAVASaveGame* S = GI()->Save;
	for (const FUpgradeRow& Row : UpgradeRows)
	{
		const FString Id = Row.Id;
		const int32 Level = GI()->UpgradeLevel(Id);
		const int32 Price = 200 * (Level + 1);
		FAVAMenuItem Item;
		Item.Text = FString::Printf(TEXT("%s  ระดับ %d/3"), Row.Name, Level);
		Item.Detail = Level >= 3 ? FString(TEXT("เต็มแล้ว")) : FString::Printf(TEXT("%s  ·  %d เครดิต"), Row.Text, Price);
		Item.bEnabled = Level < 3 && S->Credits >= Price;
		Item.Pick = [this, Id, Price]()
		{
			UAVASaveGame* Save = GI()->Save;
			Save->Credits -= Price;
			Save->Upgrades.FindOrAdd(Id) += 1;
			GI()->SaveNow();
			for (AAVAHero* H : Heroes)
			{
				H->SetupHero(H->Hero);
			}
			OpenShop();
		};
		Items.Add(MoveTemp(Item));
	}
	Items.Add({ TEXT("พอแค่นี้"), TEXT(""), [this]() { EndCinematic(0.35f); CloseMenu(); } });
	OpenMenu(EAVAMenu::Shop, TEXT("Gear Lab"), FString::Printf(TEXT("เครดิต  %s"), *Money(S->Credits)), MoveTemp(Items), Keep);
}

// ------------------------------------------------------------------ บทสนทนา
void AAVAGameMode::Talk(const FString& Id, TFunction<void()> Done)
{
	const TArray<FAVALine>* Found = GI() ? GI()->Dialogues.Find(Id) : nullptr;
	if (!Found || Found->Num() == 0)
	{
		if (Done)
		{
			Done();
		}
		return;
	}
	Lines = *Found;
	LineIndex = 0;
	DialogueId = Id;
	DialogueDone = MoveTemp(Done);
	for (AAVAHero* H : Heroes)
	{
		H->Combat->SetState(AVATags::Blocking, false);
		H->GetCharacterMovement()->StopMovementImmediately();
	}
	ShowLine();
}

void AAVAGameMode::ShowLine()
{
	const FAVALine Line = Lines[LineIndex];
	Speaker = Line.Who;
	SpeechFull = Line.Text;
	SpeechShown = 0.f;
	TArray<FAVAMenuItem> Items;
	for (const FAVAChoice& C : Line.Choices)
	{
		Items.Add({ C.Text, TEXT(""), [this, C]() { Choose(C); } });
	}
	if (Items.Num() == 0)
	{
		Items.Add({ TEXT("ต่อไป"), TEXT(""), [this]() { AdvanceLine(); } });
	}
	FrameSpeaker(Line.Who);
	for (AAVANpc* N : Npcs)
	{
		if (IsValid(N))
		{
			N->bTalking = N->DisplayName == Line.Who;
		}
	}
	OpenMenu(EAVAMenu::Dialogue, TEXT(""), TEXT(""), MoveTemp(Items));
}

void AAVAGameMode::AdvanceLine()
{
	if (++LineIndex < Lines.Num())
	{
		ShowLine();
		return;
	}
	SetFlag(TEXT("talk_") + DialogueId);
	for (AAVANpc* N : Npcs)
	{
		if (IsValid(N))
		{
			N->bTalking = false;
		}
	}
	CloseMenu();
	EndCinematic(0.45f);
	const TFunction<void()> Done = MoveTemp(DialogueDone);
	DialogueDone = nullptr;
	if (Done)
	{
		Done();
	}
}

void AAVAGameMode::Choose(const FAVAChoice Choice)
{
	// คุยซ้ำได้ แต่ผลด้านคะแนน/เครดิตให้ครั้งเดียว
	const bool bRepeat = Stage == EAVAStage::Campus && HasFlag(TEXT("talk_") + DialogueId);
	for (const TPair<FString, FString>& E : Choice.Effects)
	{
		if (!bRepeat || E.Key == TEXT("flag"))
		{
			ApplyEffect(E.Key, E.Value);
		}
	}
	if (Choice.Next == TEXT("@shop"))
	{
		SetFlag(TEXT("talk_") + DialogueId);
		GI()->Save->Trust = Trust;
		OpenShop();
		return;
	}
	if (Choice.Next == TEXT("@exam"))
	{
		if (DialogueId == TEXT("after"))
		{
			GI()->Save->Difficulty = FMath::Min(GI()->Save->Difficulty + 1, 5);
		}
		GI()->Save->Trust = Trust;
		GI()->SaveNow();
		CloseMenu();
		FadeThen([this]() { StartExam(); });
		return;
	}
	if (!Choice.Next.IsEmpty())
	{
		if (Choice.Next.StartsWith(TEXT("end_")) && GI()->Save)
		{
			GI()->Save->Ending = Choice.Next;
		}
		SetFlag(TEXT("talk_") + DialogueId);
		TFunction<void()> Done = MoveTemp(DialogueDone);
		DialogueDone = nullptr;
		Talk(Choice.Next, MoveTemp(Done));
		return;
	}
	AdvanceLine();
}

void AAVAGameMode::ApplyEffect(const FString& Key, const FString& Value)
{
	UAVASaveGame* S = GI()->Save;
	const int32 Amount = FCString::Atoi(*Value);
	if (Key == TEXT("trust"))
	{
		AddTrust((float)Amount);
		Toast(FString::Printf(TEXT("ความเชื่อมั่น %+d"), Amount));
	}
	else if (Key == TEXT("credits"))
	{
		S->Credits += Amount;
		Toast(FString::Printf(TEXT("เครดิต %+d"), Amount));
	}
	else if (Key == TEXT("flag"))
	{
		SetFlag(Value);
	}
	else
	{
		S->Factions.FindOrAdd(Key) += Amount;
	}
}

/** วางกล้องหน้าคนพูด ถ้าเป็นเสียงประกาศใช้ภาพกว้างของทั้งคู่ */
void AAVAGameMode::FrameSpeaker(const FString& Who)
{
	AAVAPlayerController* Controller = PC();
	if (!CineCamera || !Controller || Heroes.Num() < 2)
	{
		return;
	}
	const AActor* Focus = nullptr;
	if (Who == TEXT("ปกป้อง"))
	{
		Focus = Heroes[0];
	}
	else if (Who == TEXT("มิน"))
	{
		Focus = Heroes[1];
	}
	else if (Who == TEXT("เสียงปริศนา") && IsValid(Boss))
	{
		Focus = Boss;
	}
	for (const AAVANpc* N : Npcs)
	{
		if (IsValid(N) && N->DisplayName == Who)
		{
			Focus = N;
		}
	}
	FVector LookAt;
	FVector From;
	if (Focus)
	{
		const float Size = (float)Focus->GetActorScale3D().X;
		const FVector F = Focus->GetActorForwardVector();
		const FVector R = Focus->GetActorRightVector();
		LookAt = Focus->GetActorLocation() + FVector(0, 0, 48.f * Size) - R * 26.f;
		From = Focus->GetActorLocation() + F * 205.f * Size + R * 62.f * Size + FVector(0, 0, 44.f * Size);
	}
	else
	{
		const FVector Mid = (Heroes[0]->GetActorLocation() + Heroes[1]->GetActorLocation()) * 0.5;
		const FVector F = Heroes[0]->GetActorForwardVector();
		LookAt = Mid + FVector(0, 0, 18.f);
		From = Mid + F * 470.f + Heroes[0]->GetActorRightVector() * 120.f + FVector(0, 0, 20.f);
	}
	FCollisionQueryParams Query(FName(TEXT("AVACine")), false);
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, LookAt, From, FCollisionObjectQueryParams(ECC_WorldStatic), Query))
	{
		From = Hit.ImpactPoint + (LookAt - From).GetSafeNormal() * 20.f;
	}
	CineCamera->SetActorLocationAndRotation(From, (LookAt - From).Rotation());
	Controller->SetViewTarget(CineCamera);
	bCine = true;
}

void AAVAGameMode::EndCinematic(float Blend)
{
	bCine = false;
	AAVAPlayerController* Controller = PC();
	if (Controller && Player)
	{
		Controller->SetViewTargetWithBlend(Player, Blend, VTBlend_Cubic);
	}
}

// ------------------------------------------------------------------ สลับตัว / โต้ตอบ
void AAVAGameMode::SwapHero(bool bForced)
{
	if (!Player || (!bForced && !IsPlayable()))
	{
		return;
	}
	AAVAHero* Next = GetPartner(Player);
	if (!Next || !Next->Combat->IsAlive())
	{
		return;
	}
	if (!bForced && (Player->Combat->HasState(AVATags::Rescuing) || Next->Combat->HasState(AVATags::Rescuing)))
	{
		return;
	}
	Control(Next);
	AVA::PlayUI(this, TEXT("ui_move"), 0.6f);
	Next->FlashColor(Next->Hero == EAVAHero::Pokpong ? AVA::Orange : AVA::Cyan, 0.7f);
}

void AAVAGameMode::SetInteract(bool bHeld)
{
	bInteractHeld = bHeld && IsPlayable() && FPlatformTime::Seconds() - MenuChangedAt > 0.35;
	if (!bInteractHeld || !InteractTarget.IsValid())
	{
		return;
	}
	const AAVANpc* N = Cast<AAVANpc>(InteractTarget.Get());
	if (N && !N->bCivilian && Player && !Player->Combat->IsLocked())
	{
		const FString Id = N->Id == TEXT("gate") && GI()->Save->bCleared ? FString(TEXT("after")) : N->Id;
		Talk(Id, [this]() { GI()->Save->Trust = Trust; GI()->SaveNow(); });
	}
}

void AAVAGameMode::TickInteract(float DeltaTime)
{
	Prompt.Reset();
	PromptProgress = 0.f;
	InteractTarget = nullptr;
	if (!Player || !IsPlayable() || !Player->Combat->IsAlive())
	{
		return;
	}
	const AAVAHero* Partner = GetPartner(Player);
	if (Partner && !Partner->Combat->IsAlive() && Player->DistanceTo2D(Partner) < 160.f)
	{
		Prompt = TEXT("E ค้าง  ช่วยคู่หู");
		PromptProgress = Partner->ReviveProgress;
		return; // ความคืบหน้าอยู่ใน TickRevive
	}
	AAVANpc* Best = nullptr;
	float BestDist = 230.f;
	for (const TArray<TObjectPtr<AAVANpc>>* List : { &Npcs, &Civilians })
	{
		for (AAVANpc* N : *List)
		{
			if (IsValid(N) && !N->bEvacuated && Player->DistanceTo2D(N) < BestDist)
			{
				Best = N;
				BestDist = Player->DistanceTo2D(N);
			}
		}
	}
	if (!Best)
	{
		Player->Combat->SetState(AVATags::Rescuing, false);
		return;
	}
	InteractTarget = Best;
	if (!Best->bCivilian)
	{
		Prompt = TEXT("E  คุยกับ") + Best->DisplayName;
		return;
	}
	const bool bHold = bInteractHeld && Player->CanAssist();
	Player->Combat->SetState(AVATags::Rescuing, bHold);
	Best->Progress = FMath::Clamp(Best->Progress + (bHold ? DeltaTime / 1.7f : -DeltaTime * 0.5f), 0.f, 1.f);
	Prompt = TEXT("E ค้าง  อพยพพลเรือน");
	PromptProgress = Best->Progress;
	if (bHold)
	{
		Player->GetCharacterMovement()->StopMovementImmediately();
		Player->FaceDirection(Best->GetActorLocation() - Player->GetActorLocation(), DeltaTime, 540.f);
	}
	if (Best->Progress >= 1.f)
	{
		Player->Combat->SetState(AVATags::Rescuing, false);
		Best->Evacuate();
		++Rescued;
		AddTrust(5.f);
		AddSync(12.f);
		Teamwork = FMath::Min(100.f, Teamwork + 4.f);
		Chat(TEXT("rescue"), true);
		Objective = FString::Printf(TEXT("อพยพพลเรือนจำลอง  %d/4"), Rescued);
		Toast(FString::Printf(TEXT("อพยพแล้ว %d จาก 4"), Rescued));
		if (Rescued >= 4)
		{
			FlowTimer = 1.8f;
		}
	}
}

void AAVAGameMode::TickRevive(float DeltaTime)
{
	if (Heroes.Num() < 2 || !IsFighting())
	{
		return;
	}
	for (int32 i = 0; i < 2; ++i)
	{
		AAVAHero* Down = Heroes[i];
		AAVAHero* Helper = Heroes[1 - i];
		if (Down->Combat->IsAlive())
		{
			continue;
		}
		if (!Helper->Combat->IsAlive())
		{
			Fail();
			return;
		}
		const bool bNear = Helper->DistanceTo2D(Down) < 160.f;
		const bool bHelping = bNear && Helper->CanAssist() && (Helper != Player || bInteractHeld);
		Helper->Combat->SetState(AVATags::Rescuing, bHelping);
		Down->ReviveProgress = FMath::Clamp(Down->ReviveProgress + (bHelping ? DeltaTime / 2.2f : -DeltaTime * 0.25f), 0.f, 1.f);
		if (bHelping)
		{
			Helper->GetCharacterMovement()->StopMovementImmediately();
			Helper->FaceDirection(Down->GetActorLocation() - Helper->GetActorLocation(), DeltaTime, 540.f);
		}
		if (Down->ReviveProgress >= 1.f)
		{
			Helper->Combat->SetState(AVATags::Rescuing, false);
			Down->ReviveFrom(Helper);
			AddTeamwork(12.f, TEXT("ไม่ทิ้งกัน!"), Down->GetAimPoint() + FVector(0, 0, 60.f));
			Chat(TEXT("rescue"), true);
		}
	}
}

void AAVAGameMode::TickWaves(float DeltaTime)
{
	for (int32 i = Waves.Num() - 1; i >= 0; --i)
	{
		FAVAGroundWave& W = Waves[i];
		W.Age += DeltaTime;
		const float R = W.Speed * W.Age;
		for (AAVAHero* H : Heroes)
		{
			const float D = (float)FVector::Dist2D(H->GetActorLocation(), W.Center);
			const float FeetHeight = (float)(H->GetActorLocation().Z - 88.0 - W.Center.Z);
			if (!W.Done.Contains(H) && D < R + 25.f && D > R - 90.f && D < W.Radius && FeetHeight < 45.f)
			{
				W.Done.Add(H);
				FAVAHit Hit = W.Hit;
				Hit.Knockback = (H->GetActorLocation() - W.Center).GetSafeNormal2D() * 520.f;
				Hit.Point = H->GetActorLocation() - FVector(0, 0, 50.f);
				H->ReceiveHit(Hit);
			}
		}
		if (R > W.Radius)
		{
			Waves.RemoveAt(i);
		}
	}
}

void AAVAGameMode::TickFlow(float DeltaTime)
{
	// เครื่องหมายเป้าหมาย
	if (Stage == EAVAStage::Rescue)
	{
		Markers.Reset();
		for (const AAVANpc* N : Civilians)
		{
			if (IsValid(N) && !N->bEvacuated)
			{
				Markers.Add(N->GetActorLocation() + FVector(0, 0, 150.f));
			}
		}
	}
	else if (Stage == EAVAStage::Waves)
	{
		Markers.Reset();
		if (EnemiesAlive() > 0 && EnemiesAlive() <= 3)
		{
			for (const AActor* A : Enemies)
			{
				const IAVAHittable* H = IsValid(A) ? Cast<IAVAHittable>(A) : nullptr;
				if (H && H->IsTargetable())
				{
					Markers.Add(A->GetActorLocation() + FVector(0, 0, 150.f));
				}
			}
		}
	}

	if (Stage == EAVAStage::Boss && Boss && !bBossMidDone && Boss->Combat->IsAlive() && Boss->GetHealthRatio() < 0.5f && Player && Player->Combat->IsAlive())
	{
		BossMid();
		return;
	}
	if (FlowTimer <= 0.f)
	{
		return;
	}
	FlowTimer -= DeltaTime;
	if (FlowTimer > 0.f)
	{
		return;
	}
	if (Stage == EAVAStage::Rescue && Rescued >= 4)
	{
		// ใครล้มอยู่ให้ลุกก่อนเข้าช่วงต่อไป
		for (AAVAHero* H : Heroes)
		{
			if (!H->Combat->IsAlive())
			{
				H->ReviveFrom(nullptr);
			}
		}
		Talk(TEXT("phase2"), [this]() { StartWave(1); });
	}
	else if (Stage == EAVAStage::Waves && EnemiesAlive() == 0)
	{
		for (AAVAHero* H : Heroes)
		{
			if (!H->Combat->IsAlive())
			{
				H->ReviveFrom(nullptr);
			}
			else
			{
				H->Combat->Heal(H->Combat->MaxHealth * 0.25f);
			}
		}
		if (Wave < LastWave)
		{
			StartWave(Wave + 1);
		}
		else
		{
			Builder->SetMood(0.7f);
			AVA::PlayUI(this, TEXT("band_alarm"), 0.7f);
			Talk(TEXT("hack"), [this]() { FadeThen([this]() { StartBoss(); }); });
		}
	}
	else if (Stage == EAVAStage::Boss && (!IsValid(Boss) || !Boss->Combat->IsAlive()))
	{
		for (AAVAHero* H : Heroes)
		{
			if (!H->Combat->IsAlive())
			{
				H->ReviveFrom(nullptr);
			}
		}
		BossFinished();
	}
}

// ------------------------------------------------------------------ Tick
void AAVAGameMode::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Real = FMath::Min((float)FApp::GetDeltaTime(), 0.1f);

	if (SlowLeft > 0.f)
	{
		SlowLeft -= Real;
		if (SlowLeft <= 0.f)
		{
			UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
		}
	}
	if (FadeDir > 0)
	{
		Fade = FMath::Min(1.f, Fade + Real / 0.35f);
		if (Fade >= 1.f)
		{
			FadeDir = -1;
			const TFunction<void()> Middle = MoveTemp(FadeMiddle);
			FadeMiddle = nullptr;
			if (Middle)
			{
				Middle();
			}
		}
	}
	else if (FadeDir < 0)
	{
		Fade = FMath::Max(0.f, Fade - Real / 0.55f);
		FadeDir = Fade <= 0.f ? 0 : -1;
	}

	if (Menu == EAVAMenu::Dialogue)
	{
		SpeechShown = FMath::Min((float)SpeechFull.Len(), SpeechShown + Real * 46.f);
	}
	if (Stage == EAVAStage::Title && CineCamera && Heroes.Num() == 2)
	{
		// กล้องหน้าไตเติลโยกช้า ๆ รอบทั้งคู่
		TitleOrbit += Real;
		const FVector Mid = (Heroes[0]->GetActorLocation() + Heroes[1]->GetActorLocation()) * 0.5;
		const FVector F = Heroes[0]->GetActorForwardVector().RotateAngleAxis(18.f * FMath::Sin(TitleOrbit * 0.18f), FVector::UpVector);
		const FVector From = Mid + F * 400.f + FVector(0, 0, 8.f);
		// เว้นที่ด้านซ้ายจอให้เมนู
		const FVector Look = Mid + FVector::CrossProduct(FVector::UpVector, F) * 105.f + FVector(0, 0, 30.f);
		CineCamera->SetActorLocationAndRotation(From, (Look - From).Rotation());
	}

	ToastTime = FMath::Max(0.f, ToastTime - Real);
	BannerTime = FMath::Max(0.f, BannerTime - Real);
	HurtFlash = FMath::Max(0.f, HurtFlash - Real * 2.f);
	ChatCooldown = FMath::Max(0.f, ChatCooldown - Real);
	ComboTime = FMath::Max(0.f, ComboTime - DeltaTime);
	if (ComboTime <= 0.f)
	{
		ComboHits = 0;
	}
	for (int32 i = Floaters.Num() - 1; i >= 0; --i)
	{
		Floaters[i].Age += Real;
		if (Floaters[i].Age > Floaters[i].Life)
		{
			Floaters.RemoveAt(i);
		}
	}
	for (int32 i = ChatLines.Num() - 1; i >= 0; --i)
	{
		ChatLines[i].Age += Real;
		if (ChatLines[i].Age > 9.f)
		{
			ChatLines.RemoveAt(i);
		}
	}

	if (!IsPlayable())
	{
		return;
	}
	IdleChat -= Real;
	if (IdleChat <= 0.f && IsFighting())
	{
		IdleChat = FMath::FRandRange(6.f, 11.f);
		Chat(Stage == EAVAStage::Boss ? TEXT("boss") : TEXT("good"));
		Viewers += FMath::RandRange(500, 9000);
	}
	for (AAVAHero* H : Heroes)
	{
		KeepInside(H);
	}
	if (IsFighting())
	{
		for (AActor* A : Enemies)
		{
			KeepInside(A);
		}
		TickWaves(DeltaTime);
	}
	TickInteract(DeltaTime);
	TickRevive(DeltaTime);
	if (IsPlayable())
	{
		TickFlow(DeltaTime);
	}
}
