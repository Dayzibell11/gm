#include "UI/SAVAHud.h"
#include "Characters/AVADrone.h"
#include "Characters/AVAHero.h"
#include "Characters/AVARobot.h"
#include "Core/AVACore.h"
#include "Core/AVAGameMode.h"
#include "Core/AVASaveGame.h"
#include "Core/AVATags.h"
#include "Fonts/CompositeFont.h"
#include "GameFramework/PlayerController.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCanvas.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
	const FLinearColor Navy(0.008f, 0.014f, 0.032f, 0.88f);
	const FLinearColor White(0.95f, 0.97f, 1.f, 1.f);
	const FLinearColor Dim(0.55f, 0.62f, 0.72f, 1.f);

	const FSlateBrush* Plain()
	{
		return FCoreStyle::Get().GetBrush(TEXT("GenericWhiteBox"));
	}

	FLinearColor Alpha(const FLinearColor& C, float A)
	{
		return FLinearColor(C.R, C.G, C.B, C.A * A);
	}

	/** ข้อความไทย: เปิด full shaping เสมอ */
	TSharedRef<STextBlock> Label(TAttribute<FText> Text, const FString& Weight, float Size, TAttribute<FSlateColor> Color, int32 Outline = 0)
	{
		return SNew(STextBlock)
			.Text(Text)
			.Font(SAVAHud::Font(Weight, Size, Outline))
			.ColorAndOpacity(Color)
			.TextShapingMethod(ETextShapingMethod::FullShaping);
	}

	FText T(const FString& S)
	{
		return FText::FromString(S);
	}

	/** ตัวช่วยวาดในพิกัดของจอ (หน่วย Slate) */
	struct FPainter
	{
		const FGeometry& Geometry;
		FSlateWindowElementList& Out;
		int32 Layer;

		void Box(float X, float Y, float W, float H, const FLinearColor& Color, int32 Up = 0) const
		{
			if (W > 0.f && H > 0.f)
			{
				FSlateDrawElement::MakeBox(Out, Layer + Up, Geometry.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))), Plain(), ESlateDrawEffect::None, Color);
			}
		}
		void Bar(float X, float Y, float W, float H, float Ratio, const FLinearColor& Color) const
		{
			Box(X - 2.f, Y - 2.f, W + 4.f, H + 4.f, FLinearColor(0.f, 0.f, 0.f, 0.72f));
			Box(X, Y, W * FMath::Clamp(Ratio, 0.f, 1.f), H, Color, 1);
			Box(X, Y, W * FMath::Clamp(Ratio, 0.f, 1.f), H * 0.35f, FLinearColor(1.f, 1.f, 1.f, 0.18f), 2);
		}
		void Line(const TArray<FVector2f>& Points, const FLinearColor& Color, float Thick, int32 Up = 0) const
		{
			FSlateDrawElement::MakeLines(Out, Layer + Up, Geometry.ToPaintGeometry(), Points, ESlateDrawEffect::None, Color, true, Thick);
		}
		void Circle(const FVector2f& C, float R, const FLinearColor& Color, float Thick, float Part = 1.f, int32 Up = 0) const
		{
			TArray<FVector2f> P;
			const int32 N = FMath::Max(2, FMath::CeilToInt(40.f * Part));
			for (int32 i = 0; i <= N; ++i)
			{
				const float A = -HALF_PI + 2.f * PI * Part * i / N;
				P.Add(C + FVector2f(FMath::Cos(A), FMath::Sin(A)) * R);
			}
			Line(P, Color, Thick, Up);
		}
		void Diamond(const FVector2f& C, float R, const FLinearColor& Color, float Thick, int32 Up = 0) const
		{
			Line({ C + FVector2f(0, -R), C + FVector2f(R, 0), C + FVector2f(0, R), C + FVector2f(-R, 0), C + FVector2f(0, -R) }, Color, Thick, Up);
		}
		/** ข้อความสั้น จัดกึ่งกลางโดยประมาณ */
		void Text(const FVector2f& At, const FString& S, float Size, const FLinearColor& Color, bool bCenter, int32 Up = 0) const
		{
			const float X = bCenter ? At.X - S.Len() * Size * 0.36f : At.X;
			FSlateDrawElement::MakeText(Out, Layer + Up, Geometry.ToPaintGeometry(FVector2f(800.f, Size * 2.f), FSlateLayoutTransform(FVector2f(X, At.Y))), S, SAVAHud::Font(TEXT("Bold"), Size, 2), ESlateDrawEffect::None, Color);
		}
	};
}

// ------------------------------------------------------------------ ฟอนต์
FSlateFontInfo SAVAHud::Font(const FString& Weight, float Size, int32 Outline)
{
	static TMap<FString, TSharedPtr<const FCompositeFont>> Cache;
	TSharedPtr<const FCompositeFont>& Found = Cache.FindOrAdd(Weight);
	if (!Found.IsValid())
	{
		const FString File = FPaths::ProjectContentDir() / TEXT("Fonts") / FString::Printf(TEXT("Kanit-%s.ttf"), *Weight);
		Found = MakeShared<FStandaloneCompositeFont>(FName(*Weight), File, EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
	}
	FFontOutlineSettings Edge;
	Edge.OutlineSize = Outline;
	Edge.OutlineColor = FLinearColor(0.f, 0.f, 0.f, 0.85f);
	return FSlateFontInfo(Found, Size, FName(*Weight), Edge);
}

// ------------------------------------------------------------------ แถบและเครื่องหมาย
void SAVACanvas::Construct(const FArguments& InArgs)
{
	Controller = InArgs._Controller;
	ForceVolatile(true);
	SetVisibility(EVisibility::HitTestInvisible);
}

int32 SAVACanvas::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const APlayerController* PC = Controller.Get();
	const AAVAGameMode* GM = AAVAGameMode::Get(PC);
	if (!GM || !PC)
	{
		return LayerId;
	}
	const FPainter P{ AllottedGeometry, OutDrawElements, LayerId };
	const float W = (float)AllottedGeometry.GetLocalSize().X;
	const float H = (float)AllottedGeometry.GetLocalSize().Y;
	const float Time = (float)FPlatformTime::Seconds();
	const float Scale = FMath::Max(0.01f, (float)AllottedGeometry.Scale);

	auto Project = [PC, Scale](const FVector& World, FVector2f& Out)
	{
		FVector2D Pixel;
		if (!PC->ProjectWorldLocationToScreen(World, Pixel, true))
		{
			return false;
		}
		Out = FVector2f((float)Pixel.X / Scale, (float)Pixel.Y / Scale);
		return true;
	};

	const AAVAHero* Me = GM->GetPlayerHero();
	if (GM->IsPlayable() && Me)
	{
		// ---- เส้นขอบแดงตอนเจ็บ
		if (GM->HurtFlash > 0.f)
		{
			const FLinearColor Red = Alpha(AVA::Red, 0.35f * GM->HurtFlash);
			P.Box(0, 0, W, 26, Red); P.Box(0, H - 26, W, 26, Red); P.Box(0, 0, 26, H, Red); P.Box(W - 26, 0, 26, H, Red);
		}
		// ---- สถานะตัวละคร (ซ้ายล่าง) ชื่ออยู่ในชั้น widget
		const float X = 48.f;
		const float Y = H - 118.f;
		P.Box(X - 16.f, Y - 46.f, 372.f, 136.f, Alpha(Navy, 0.75f));
		const FLinearColor Mine = Me->Hero == EAVAHero::Pokpong ? AVA::Orange : AVA::Cyan;
		P.Box(X - 16.f, Y - 46.f, 5.f, 136.f, Mine, 1);
		P.Bar(X, Y, 340.f, 16.f, Me->GetHealthRatio(), Me->GetHealthRatio() < 0.3f ? AVA::Red : FLinearColor(0.12f, 0.85f, 0.35f));
		P.Bar(X, Y + 25.f, 240.f, 8.f, Me->Combat->Stamina / FMath::Max(1.f, Me->Combat->MaxStamina), FLinearColor(0.95f, 0.8f, 0.2f));
		const float Recoil = Me->Recoil / 100.f;
		FLinearColor Heat = FMath::Lerp(AVA::Cyan, AVA::Orange, FMath::Clamp(Recoil * 1.5f, 0.f, 1.f));
		if (Recoil > 0.7f)
		{
			Heat = Alpha(AVA::Red, 0.7f + 0.3f * FMath::Sin(Time * 14.f));
		}
		P.Bar(X + 70.f, Y + 45.f, 170.f, 9.f, Recoil, Heat);
		P.Box(X + 70.f + 170.f * 0.7f, Y + 42.f, 2.f, 15.f, White, 3);
		if (Me->Hero == EAVAHero::Pokpong)
		{
			P.Bar(X + 70.f, Y + 66.f, 170.f, 9.f, Me->Charge / 100.f, AVA::Gold);
		}
		// ---- เกจซิงก์
		const FVector2f Ring(X + 298.f, Y + 50.f);
		P.Circle(Ring, 27.f, FLinearColor(0, 0, 0, 0.7f), 8.f);
		if (GM->Sync > 1.f)
		{
			P.Circle(Ring, 27.f, GM->Sync >= 100.f ? Alpha(AVA::Gold, 0.75f + 0.25f * FMath::Sin(Time * 9.f)) : AVA::Cyan, 6.f, GM->Sync / 100.f, 1);
		}
		P.Text(Ring - FVector2f(0.f, 13.f), GM->Sync >= 100.f ? FString(TEXT("X")) : FString::FromInt(FMath::FloorToInt(GM->Sync)), 14.f, White, true, 3);

		// ---- คู่หู
		if (const AAVAHero* Mate = GM->GetPartner(Me))
		{
			P.Bar(X, Y - 82.f, 170.f, 9.f, Mate->GetHealthRatio(), Mate->Combat->IsAlive() ? FLinearColor(0.12f, 0.75f, 0.35f) : AVA::Red);
			P.Bar(X, Y - 66.f, 170.f, 4.f, Mate->Recoil / 100.f, AVA::Orange);
		}

		if (GM->IsFighting())
		{
			// ---- คะแนนสด (ขวาบน)
			const float RX = W - 288.f;
			P.Box(RX - 18.f, 26.f, 270.f, 124.f, Alpha(Navy, 0.7f));
			P.Bar(RX + 100.f, 48.f, 130.f, 8.f, GM->Trust / 100.f, AVA::Cyan);
			P.Bar(RX + 100.f, 78.f, 130.f, 8.f, GM->Teamwork / 100.f, FLinearColor(0.12f, 0.85f, 0.35f));

			// ---- บอส
			if (IsValid(GM->Boss) && GM->Boss->Combat->IsAlive())
			{
				const float BW = FMath::Min(760.f, W * 0.5f);
				const float BX = (W - BW) * 0.5f;
				P.Bar(BX, H - 74.f, BW, 14.f, GM->Boss->GetHealthRatio(), AVA::Red);
				P.Box(BX + BW * 0.5f, H - 78.f, 2.f, 22.f, White, 3);
				P.Bar(BX, H - 52.f, BW, 5.f, GM->Boss->IsStunned() ? 1.f : GM->Boss->GetPoiseRatio(), GM->Boss->IsStunned() ? AVA::Gold : FLinearColor(0.75f, 0.8f, 0.9f));
			}

			// ---- พลังชีวิตเหนือหัวศัตรู
			for (const AActor* A : GM->Enemies)
			{
				const IAVAHittable* E = IsValid(A) ? Cast<IAVAHittable>(A) : nullptr;
				FVector2f S;
				if (!E || !E->IsTargetable() || A == GM->Boss || E->GetHealthRatio() >= 1.f || !Project(A->GetActorLocation() + FVector(0, 0, A->IsA<AAVADrone>() ? 70.f : 125.f), S))
				{
					continue;
				}
				P.Bar(S.X - 34.f, S.Y, 68.f, 6.f, E->GetHealthRatio(), AVA::Red);
				if (const AAVARobot* R = Cast<AAVARobot>(A))
				{
					P.Bar(S.X - 34.f, S.Y + 9.f, 68.f, 3.f, R->IsStunned() ? 1.f : R->GetPoiseRatio(), AVA::Gold);
				}
			}
			// ---- เป้าที่ล็อก
			FVector2f L;
			if (const IAVAHittable* E = Cast<IAVAHittable>(Me->GetLockTarget()))
			{
				if (Project(E->GetAimPoint(), L))
				{
					P.Diamond(L, 20.f + 2.f * FMath::Sin(Time * 6.f), White, 2.5f, 1);
					P.Diamond(L, 5.f, AVA::Red, 3.f, 1);
				}
			}
			// ---- คอมโบ
			if (GM->ComboHits > 1)
			{
				P.Text(FVector2f(W - 200.f, H * 0.4f), FString::FromInt(GM->ComboHits), 46.f, GM->ComboHits > 20 ? AVA::Gold : White, false, 2);
				P.Text(FVector2f(W - 196.f, H * 0.4f + 62.f), TEXT("HITS"), 17.f, Mine, false, 2);
				P.Box(W - 196.f, H * 0.4f + 92.f, 110.f * GM->ComboTime / 2.6f, 4.f, Mine, 2);
			}
		}

		// ---- จุดหมาย: ถ้าอยู่นอกจอให้เกาะขอบ
		const FVector Eye = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		const FVector Fwd = PC->PlayerCameraManager ? PC->PlayerCameraManager->GetCameraRotation().Vector() : FVector::ForwardVector;
		for (const FVector& M : GM->Markers)
		{
			FVector2f S;
			const FVector To = M - Eye;
			const bool bFront = FVector::DotProduct(To, Fwd) > 0.0;
			if (!bFront || !Project(M, S))
			{
				const float Side = (float)FVector::DotProduct(To, FVector::CrossProduct(FVector::UpVector, Fwd));
				S = FVector2f(Side > 0.f ? W : 0.f, H * 0.5f);
			}
			S.X = FMath::Clamp(S.X, 46.f, W - 46.f);
			S.Y = FMath::Clamp(S.Y, 90.f, H - 180.f);
			P.Diamond(S, 13.f, AVA::Gold, 4.f, 1);
			P.Diamond(S, 4.f, White, 3.f, 1);
			const float Metres = (float)FVector::Dist2D(Me->GetActorLocation(), M) / 100.f;
			P.Text(S + FVector2f(0.f, 16.f), FString::Printf(TEXT("%d m"), FMath::RoundToInt(Metres)), 11.f, White, true, 1);
		}
		if (GM->PromptProgress > 0.f)
		{
			P.Circle(FVector2f(W * 0.5f, H * 0.62f), 30.f, FLinearColor(0, 0, 0, 0.6f), 9.f);
			P.Circle(FVector2f(W * 0.5f, H * 0.62f), 30.f, AVA::Cyan, 7.f, GM->PromptProgress, 1);
		}
	}

	// ---- แถบดำแบบภาพยนตร์ตอนสนทนา
	if (GM->Menu == EAVAMenu::Dialogue)
	{
		P.Box(0, 0, W, H * 0.085f, FLinearColor::Black, 3);
	}
	if (GM->Fade > 0.f)
	{
		P.Box(0, 0, W, H, FLinearColor(0.f, 0.f, 0.f, FMath::Clamp(GM->Fade, 0.f, 1.f)), 8);
	}
	return LayerId + 9;
}

// ------------------------------------------------------------------ ตัวเลข/คำลอย
/** ใช้ STextBlock จริงเพราะมีคำไทย (การวาดข้อความตรง ๆ ไม่จัดวรรณยุกต์ให้) */
class SAVAFloaters : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAVAFloaters) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Controller)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs)
	{
		Controller = InArgs._Controller;
		SetVisibility(EVisibility::HitTestInvisible);
		TSharedRef<SCanvas> Canvas = SNew(SCanvas);
		for (int32 i = 0; i < 24; ++i)
		{
			Canvas->AddSlot()
				.Position(TAttribute<FVector2D>::CreateLambda([this, i]() { return Place(i); }))
				.Size(FVector2D(420.0, 70.0))
				.HAlign(HAlign_Center)
				.VAlign(VAlign_Center)
				[
					SNew(STextBlock)
					.Justification(ETextJustify::Center)
					.TextShapingMethod(ETextShapingMethod::FullShaping)
					.Text_Lambda([this, i]() { const FAVAFloater* F = Find(i); return F ? FText::FromString(F->Text) : FText::GetEmpty(); })
					.Font_Lambda([this, i]() { const FAVAFloater* F = Find(i); return SAVAHud::Font(TEXT("Bold"), F ? FMath::RoundToFloat(20.f * F->Size) : 20.f, 2); })
					.ColorAndOpacity_Lambda([this, i]()
					{
						const FAVAFloater* F = Find(i);
						return FSlateColor(F ? Alpha(F->Color, FMath::Clamp((F->Life - F->Age) * 4.f, 0.f, 1.f)) : FLinearColor::Transparent);
					})
				];
		}
		ChildSlot[ Canvas ];
	}

private:
	const FAVAFloater* Find(int32 Index) const
	{
		const AAVAGameMode* G = AAVAGameMode::Get(Controller.Get());
		return G && G->IsPlayable() && G->Floaters.IsValidIndex(Index) ? &G->Floaters[Index] : nullptr;
	}

	FVector2D Place(int32 Index) const
	{
		const FAVAFloater* F = Find(Index);
		FVector2D Pixel;
		if (!F || !Controller->ProjectWorldLocationToScreen(F->World, Pixel, true))
		{
			return FVector2D(-2000.0, -2000.0);
		}
		const float K = F->Age / F->Life;
		const double Scale = FMath::Max(0.01, (double)GetCachedGeometry().Scale);
		return FVector2D(Pixel.X / Scale + F->Drift * K, Pixel.Y / Scale - 70.0 * (1.0 - FMath::Square(1.0 - K)));
	}

	TWeakObjectPtr<APlayerController> Controller;
};

// ------------------------------------------------------------------ HUD หลัก
AAVAGameMode* SAVAHud::GM() const
{
	return AAVAGameMode::Get(Controller.Get());
}

void SAVAHud::Construct(const FArguments& InArgs)
{
	Controller = InArgs._Controller;
	SetVisibility(EVisibility::SelfHitTestInvisible);
	ChildSlot
	[
		SNew(SOverlay)
		+ SOverlay::Slot()
		[
			SNew(SAVACanvas).Controller(Controller)
		]
		+ SOverlay::Slot()
		[
			MakeInfo()
		]
		+ SOverlay::Slot()
		[
			SAssignNew(MenuHost, SBox)
		]
	];
}

/** ข้อความระหว่างเล่น */
TSharedRef<SWidget> SAVAHud::MakeInfo()
{
	auto Show = [this](TFunction<bool(const AAVAGameMode&)> Test)
	{
		return TAttribute<EVisibility>::CreateLambda([this, Test]()
		{
			const AAVAGameMode* G = GM();
			return G && Test(*G) ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
		});
	};
	auto Read = [this](TFunction<FString(const AAVAGameMode&)> Fn)
	{
		return TAttribute<FText>::CreateLambda([this, Fn]()
		{
			const AAVAGameMode* G = GM();
			return G ? FText::FromString(Fn(*G)) : FText::GetEmpty();
		});
	};
	auto Playing = [](const AAVAGameMode& G) { return G.IsPlayable() && G.GetPlayerHero() != nullptr; };
	auto Fighting = [](const AAVAGameMode& G) { return G.IsFighting(); };

	const TAttribute<FSlateColor> FadeColor = TAttribute<FSlateColor>::CreateLambda([this]()
	{
		const AAVAGameMode* G = GM();
		return FSlateColor(Alpha(White, G ? FMath::Clamp(FMath::Min(G->BannerTime * 2.f, (G->BannerLife - G->BannerTime) * 5.f), 0.f, 1.f) : 0.f));
	});

	TSharedRef<SVerticalBox> ChatBox = SNew(SVerticalBox);
	for (int32 i = 0; i < 5; ++i)
	{
		ChatBox->AddSlot().AutoHeight().Padding(0.f, 2.f)
		[
			Label(Read([i](const AAVAGameMode& G)
			{
				return G.ChatLines.IsValidIndex(i) ? G.ChatLines[i].User + TEXT("  ") + G.ChatLines[i].Text : FString();
			}), TEXT("Regular"), 12.f, FLinearColor(0.85f, 0.9f, 1.f, 0.9f), 1)
		];
	}

	return SNew(SOverlay)
		.Visibility(EVisibility::HitTestInvisible)
		// เป้าหมาย
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Top).Padding(44.f, 34.f)
		[
			SNew(SVerticalBox).Visibility(Show(Playing))
			+ SVerticalBox::Slot().AutoHeight()
			[
				Label(T(TEXT("ภารกิจ")), TEXT("SemiBold"), 12.f, AVA::Gold, 1)
			]
			+ SVerticalBox::Slot().AutoHeight()
			[
				Label(Read([](const AAVAGameMode& G) { return G.Objective; }), TEXT("SemiBold"), 19.f, White, 2)
			]
		]
		// คะแนนสด
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0.f, 34.f, 52.f, 0.f)
		[
			SNew(SBox).WidthOverride(236.f).Visibility(Show(Fighting))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)[ Label(T(TEXT("ความเชื่อมั่น")), TEXT("Regular"), 13.f, White) ]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 8.f)[ Label(T(TEXT("ทีมเวิร์ก")), TEXT("Regular"), 13.f, White) ]
				+ SVerticalBox::Slot().AutoHeight()
				[
					Label(Read([](const AAVAGameMode& G) { return TEXT("ค่าเสียหาย  ฿") + FString::FormatAsNumber(G.CollateralCost); }), TEXT("SemiBold"), 14.f, AVA::Gold)
				]
			]
		]
		// แชตผู้ชม
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(0.f, 166.f, 44.f, 0.f)
		[
			SNew(SBox).WidthOverride(290.f).Visibility(Show(Fighting))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 0.f, 0.f, 4.f)
				[
					Label(Read([](const AAVAGameMode& G) { return TEXT("LIVE  ") + FString::FormatAsNumber(G.Viewers) + TEXT(" คนกำลังดู"); }), TEXT("SemiBold"), 12.f, AVA::Red, 1)
				]
				+ SVerticalBox::Slot().AutoHeight()[ ChatBox ]
			]
		]
		// ชื่อ + ป้ายแถบ
		+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Bottom).Padding(48.f, 0.f, 0.f, 24.f)
		[
			SNew(SBox).HeightOverride(208.f).Visibility(Show(Playing))
			[
				SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()
				[
					Label(Read([](const AAVAGameMode& G)
					{
						const AAVAHero* Mate = G.GetPartner(G.GetPlayerHero());
						const FString Name = Mate && Mate->Hero == EAVAHero::Pokpong ? TEXT("ปกป้อง") : TEXT("มิน");
						return Mate && !Mate->Combat->IsAlive() ? Name + TEXT("  ล้มอยู่!") : Name + TEXT("  · Tab สลับ");
					}), TEXT("Regular"), 11.f, Dim, 1)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 34.f, 0.f, 0.f)
				[
					Label(Read([](const AAVAGameMode& G)
					{
						const AAVAHero* Me = G.GetPlayerHero();
						const FString Name = Me && Me->Hero == EAVAHero::Pokpong ? TEXT("ปกป้อง") : TEXT("มิน");
						return Me && Me->bUnleashed ? Name + TEXT("  · ปลดปลอก") : Name;
					}), TEXT("Bold"), 18.f, White, 1)
				]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 54.f, 0.f, 0.f)[ Label(T(TEXT("Recoil")), TEXT("Regular"), 11.f, White) ]
				+ SVerticalBox::Slot().AutoHeight().Padding(0.f, 4.f, 0.f, 0.f)
				[
					Label(Read([](const AAVAGameMode& G) { return G.GetPlayerHero() && G.GetPlayerHero()->Hero == EAVAHero::Pokpong ? FString(TEXT("แรงสะสม")) : FString(); }), TEXT("Regular"), 11.f, White)
				]
			]
		]
		// ปุ่มสกิล
		+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 44.f, 34.f)
		[
			SNew(SBox).Visibility(Show(Fighting))
			[
				Label(Read([](const AAVAGameMode& G)
				{
					return G.GetPlayerHero() && G.GetPlayerHero()->Hero == EAVAHero::Pokpong
						? FString(TEXT("Q พุ่งชน     R ปล่อยแรง     X ถล่มปฐพี     F การ์ด"))
						: FString(TEXT("Q กระสุนลม     R คลื่นลม     X พายุหมุน     F การ์ด"));
				}), TEXT("Regular"), 13.f, White, 1)
			]
		]
		// ปุ่มโต้ตอบ
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 190.f)
		[
			SNew(SBorder).BorderImage(Plain()).BorderBackgroundColor(Navy).Padding(FMargin(18.f, 8.f))
			.Visibility(Show([](const AAVAGameMode& G) { return G.IsPlayable() && !G.Prompt.IsEmpty(); }))
			[
				Label(Read([](const AAVAGameMode& G) { return G.Prompt; }), TEXT("SemiBold"), 16.f, White)
			]
		]
		// ชื่อบอส
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 80.f)
		[
			SNew(SBox).Visibility(Show([](const AAVAGameMode& G) { return G.IsFighting() && IsValid(G.Boss) && G.Boss->Combat->IsAlive(); }))
			[
				Label(Read([](const AAVAGameMode& G) { return IsValid(G.Boss) && G.Boss->IsStunned() ? FString(TEXT("KERBEROS  เสียหลัก! ดาเมจแรงขึ้น")) : FString(TEXT("KERBEROS")); }), TEXT("Bold"), 16.f, White, 2)
			]
		]
		// ป้ายใหญ่
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Top).Padding(0.f, 150.f, 0.f, 0.f)
		[
			SNew(SVerticalBox).Visibility(Show([](const AAVAGameMode& G) { return G.IsPlayable() && G.BannerTime > 0.f; }))
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Label(Read([](const AAVAGameMode& G) { return G.BannerTitle; }), TEXT("Bold"), 42.f, FadeColor, 3) ]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)[ Label(Read([](const AAVAGameMode& G) { return G.BannerSub; }), TEXT("Regular"), 18.f, FadeColor, 2) ]
		]
		// ข้อความแจ้งสั้น
		+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.f, 0.f, 0.f, 250.f)
		[
			SNew(SBox).Visibility(Show([](const AAVAGameMode& G) { return G.ToastTime > 0.f && G.IsPlayable(); }))
			[
				Label(Read([](const AAVAGameMode& G) { return G.ToastText; }), TEXT("SemiBold"), 16.f, AVA::Gold, 2)
			]
		]
		// ตัวเลขดาเมจและคำสั้น ๆ ลอยเหนือเป้า
		+ SOverlay::Slot()
		[
			SNew(SAVAFloaters).Controller(Controller)
		];
}

TSharedRef<SWidget> SAVAHud::MakeItems(bool bLarge)
{
	AAVAGameMode* G = GM();
	TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
	if (!G)
	{
		return List;
	}
	static const FButtonStyle Flat = FButtonStyle()
		.SetNormal(FSlateNoResource()).SetHovered(FSlateNoResource()).SetPressed(FSlateNoResource()).SetDisabled(FSlateNoResource())
		.SetNormalPadding(FMargin(0.f)).SetPressedPadding(FMargin(0.f));
	for (int32 i = 0; i < G->MenuItems.Num(); ++i)
	{
		const FAVAMenuItem& Item = G->MenuItems[i];
		const bool bEnabled = Item.bEnabled;
		auto Selected = [this, i]() { const AAVAGameMode* Now = GM(); return Now && Now->MenuIndex == i; };
		TSharedRef<SVerticalBox> Texts = SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()
			[
				Label(T(Item.Text), TEXT("SemiBold"), bLarge ? 22.f : 17.f, TAttribute<FSlateColor>::CreateLambda([Selected, bEnabled]()
				{
					return FSlateColor(!bEnabled ? Dim : Selected() ? FLinearColor(0.01f, 0.02f, 0.05f) : White);
				}))
			];
		if (!Item.Detail.IsEmpty())
		{
			Texts->AddSlot().AutoHeight()
			[
				Label(T(Item.Detail), TEXT("Regular"), 12.f, TAttribute<FSlateColor>::CreateLambda([Selected, bEnabled]()
				{
					return FSlateColor(bEnabled && Selected() ? FLinearColor(0.05f, 0.08f, 0.14f) : Dim);
				}))
			];
		}
		List->AddSlot().AutoHeight().Padding(0.f, 3.f)
		[
			SNew(SButton)
			.ButtonStyle(&Flat)
			.IsFocusable(false)
			.OnHovered_Lambda([this, i]() { if (AAVAGameMode* Now = GM()) { Now->MenuIndex = i; } })
			.OnClicked_Lambda([this, i]()
			{
				if (AAVAGameMode* Now = GM())
				{
					Now->MenuPick(i);
				}
				return FReply::Handled();
			})
			[
				SNew(SBorder)
				.BorderImage(Plain())
				.Padding(FMargin(18.f, bLarge ? 8.f : 6.f))
				.BorderBackgroundColor(TAttribute<FSlateColor>::CreateLambda([Selected, bEnabled]()
				{
					return FSlateColor(Selected() ? (bEnabled ? AVA::Cyan : FLinearColor(0.1f, 0.12f, 0.16f, 0.9f)) : FLinearColor(0.01f, 0.02f, 0.045f, 0.72f));
				}))
				[
					Texts
				]
			]
		];
	}
	return List;
}

void SAVAHud::Rebuild()
{
	const AAVAGameMode* G = GM();
	TSharedRef<SWidget> Content = SNullWidget::NullWidget;
	if (G && G->Menu != EAVAMenu::None)
	{
		if (G->Menu == EAVAMenu::Dialogue)
		{
			Content = SNew(SVerticalBox)
				+ SVerticalBox::Slot().FillHeight(1.f)
				+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Right).Padding(0.f, 0.f, 90.f, 14.f)
				[
					SNew(SBox).WidthOverride(560.f)
					.Visibility(TAttribute<EVisibility>::CreateLambda([this]()
					{
						const AAVAGameMode* Now = GM();
						return Now && Now->MenuItems.Num() > 1 && Now->SpeechShown >= Now->SpeechFull.Len() ? EVisibility::Visible : EVisibility::Hidden;
					}))
					[
						MakeItems(false)
					]
				]
				+ SVerticalBox::Slot().AutoHeight()
				[
					SNew(SBorder).BorderImage(Plain()).BorderBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.9f)).Padding(FMargin(120.f, 20.f, 120.f, 30.f))
					.OnMouseButtonDown_Lambda([this](const FGeometry&, const FPointerEvent&)
					{
						AAVAGameMode* Now = GM();
						if (Now && Now->MenuItems.Num() == 1)
						{
							Now->MenuPick(0);
						}
						return FReply::Handled();
					})
					[
						SNew(SBox).HeightOverride(132.f)
						[
							SNew(SVerticalBox)
							+ SVerticalBox::Slot().AutoHeight()[ Label(T(G->Speaker), TEXT("Bold"), 19.f, AVA::Gold) ]
							+ SVerticalBox::Slot().FillHeight(1.f).Padding(0.f, 4.f, 0.f, 0.f)
							[
								SNew(STextBlock)
								.Text_Lambda([this]() { const AAVAGameMode* Now = GM(); return Now ? FText::FromString(Now->SpeechFull.Left(FMath::FloorToInt(Now->SpeechShown))) : FText::GetEmpty(); })
								.Font(Font(TEXT("Regular"), 20.f))
								.ColorAndOpacity(FSlateColor(White))
								.AutoWrapText(true)
								.TextShapingMethod(ETextShapingMethod::FullShaping)
							]
						]
					]
				];
		}
		else if (G->Menu == EAVAMenu::Title)
		{
			Content = SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(96.f, 0.f)
				[
					SNew(SBox).WidthOverride(470.f)
					[
						SNew(SVerticalBox)
						+ SVerticalBox::Slot().AutoHeight()[ Label(T(TEXT("AVA")), TEXT("Bold"), 96.f, White, 3) ]
						+ SVerticalBox::Slot().AutoHeight().Padding(4.f, -22.f, 0.f, 0.f)[ Label(T(TEXT("FIRST PULSE")), TEXT("SemiBold"), 30.f, AVA::Cyan, 2) ]
						+ SVerticalBox::Slot().AutoHeight().Padding(4.f, 0.f, 0.f, 30.f)[ Label(T(G->MenuBody), TEXT("Regular"), 17.f, White, 2) ]
						+ SVerticalBox::Slot().AutoHeight()[ MakeItems(true) ]
					]
				];
		}
		else
		{
			TSharedRef<SVerticalBox> Panel = SNew(SVerticalBox)
				+ SVerticalBox::Slot().AutoHeight()[ Label(T(G->MenuTitle), TEXT("Bold"), 32.f, White) ];
			if (!G->MenuBody.IsEmpty())
			{
				Panel->AddSlot().AutoHeight().Padding(0.f, 6.f, 0.f, 16.f)
				[
					SNew(STextBlock).Text(T(G->MenuBody)).Font(Font(TEXT("Regular"), 15.f)).ColorAndOpacity(FSlateColor(FLinearColor(0.8f, 0.86f, 0.95f)))
					.AutoWrapText(true).TextShapingMethod(ETextShapingMethod::FullShaping)
				];
			}
			if (G->Menu == EAVAMenu::Result)
			{
				const FAVAResult& R = G->Result;
				auto Row = [&Panel](const FString& Name, const FString& Value, const FLinearColor& Color)
				{
					Panel->AddSlot().AutoHeight().Padding(0.f, 3.f)
					[
						SNew(SHorizontalBox)
						+ SHorizontalBox::Slot().FillWidth(1.f)[ Label(T(Name), TEXT("Regular"), 17.f, White) ]
						+ SHorizontalBox::Slot().AutoWidth()[ Label(T(Value), TEXT("SemiBold"), 18.f, Color) ]
					];
				};
				Panel->AddSlot().AutoHeight().HAlign(HAlign_Center)[ Label(T(R.Rank), TEXT("Bold"), 110.f, R.Total >= 75 ? AVA::Gold : AVA::Cyan) ];
				Row(TEXT("ควบคุมความเสียหาย"), FString::Printf(TEXT("%d   (฿%s)"), R.Collateral, *FString::FormatAsNumber(G->CollateralCost)), White);
				Row(TEXT("ทีมเวิร์ก"), FString::FromInt(R.Teamwork), White);
				Row(TEXT("ความเชื่อมั่นของผู้ชม"), FString::FromInt(R.Trust), White);
				Row(TEXT("คะแนนรวม"), FString::FromInt(R.Total), AVA::Gold);
				Row(TEXT("เครดิต Gear Lab"), FString::Printf(TEXT("+%d"), R.Reward), AVA::Cyan);
				Row(TEXT("บทสรุป"), R.Ending == TEXT("end_public") ? TEXT("ความจริงออกอากาศ") : R.Ending == TEXT("end_keep") ? TEXT("ไพ่ที่ยังไม่เปิด") : TEXT("ตามกฎหมาย"), Dim);
				Panel->AddSlot().AutoHeight().Padding(0.f, 8.f)[ SNew(SBox).HeightOverride(4.f) ];
			}
			Panel->AddSlot().AutoHeight()[ MakeItems(false) ];
			const bool bSide = G->Menu == EAVAMenu::Result;
			Content = SNew(SOverlay)
				+ SOverlay::Slot().HAlign(bSide ? HAlign_Left : HAlign_Center).VAlign(VAlign_Center).Padding(bSide ? 80.f : 0.f, 0.f)
				[
					SNew(SBox).WidthOverride(bSide ? 520.f : 760.f)
					[
						SNew(SBorder).BorderImage(Plain()).BorderBackgroundColor(Navy).Padding(FMargin(34.f, 26.f))[ Panel ]
					]
				];
		}
	}
	MenuHost->SetContent(Content);
}

void SAVAHud::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SCompoundWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	const AAVAGameMode* G = GM();
	if (G && G->MenuRevision != Revision)
	{
		Revision = G->MenuRevision;
		Rebuild();
	}
}
