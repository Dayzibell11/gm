#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

class AAVAGameMode;
class APlayerController;
class SVerticalBox;

/** ชั้นวาดแถบพลัง เครื่องหมาย และตัวเลข (วาดตรง ไม่สร้าง widget ย่อย) */
class SAVACanvas : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SAVACanvas) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Controller)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(64.0, 64.0); }
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	TWeakObjectPtr<APlayerController> Controller;
};

/** HUD และเมนูทั้งหมดของเกม */
class SAVAHud : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SAVAHud) {}
		SLATE_ARGUMENT(TWeakObjectPtr<APlayerController>, Controller)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

	/** ฟอนต์ Kanit จาก Content/Fonts */
	static FSlateFontInfo Font(const FString& Weight, float Size, int32 Outline = 0);

private:
	AAVAGameMode* GM() const;
	void Rebuild();
	TSharedRef<SWidget> MakeItems(bool bLarge);
	TSharedRef<SWidget> MakeInfo();

	TWeakObjectPtr<APlayerController> Controller;
	TSharedPtr<class SBox> MenuHost;
	int32 Revision = -1;
};
