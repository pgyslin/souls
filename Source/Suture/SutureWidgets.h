#pragma once

#include "CoreMinimal.h"
#include "SutureStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"

/** A picture painted by a function, redrawn each frame. */
class SSuturePaint : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSuturePaint) : _Size(FVector2D::ZeroVector) {}
		SLATE_ARGUMENT(FVector2D, Size)
		SLATE_ARGUMENT(TFunction<void(SutureUI::FPen&, const FVector2f&)>, Draw)
	SLATE_END_ARGS()

	void Construct(const FArguments& A) { Wanted = A._Size; Draw = A._Draw; SetVisibility(EVisibility::HitTestInvisible); SetCanTick(true); }
	virtual FVector2D ComputeDesiredSize(float) const override { return Wanted; }
	virtual void Tick(const FGeometry&, const double, const float) override { Invalidate(EInvalidateWidgetReason::Paint); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const override
	{
		SutureUI::FPen Pen{ Out, G, Layer, Style.GetColorAndOpacityTint().A };
		if (Draw) Draw(Pen, FVector2f(G.GetLocalSize()));
		return Pen.Layer;
	}

private:
	FVector2D Wanted;
	TFunction<void(SutureUI::FPen&, const FVector2f&)> Draw;
};

/** A choice on a stroke of ink. The thread runs under it when it is aimed at, by the mouse, the keyboard or the gamepad. */
class SSutureButton : public SButton
{
public:
	SLATE_BEGIN_ARGS(SSutureButton) : _FontSize(16), _Icon(-1), _Width(330.f), _Height(38.f), _Both(false), _Accent(SutureUI::Gold), _Enabled(true), _Selected(false), _Sound(TEXT("Click")), _MouseAims(true) {}
		SLATE_ATTRIBUTE(FString, Label)
		/** Second text, on the right side. */
		SLATE_ATTRIBUTE(FString, Note)
		SLATE_ARGUMENT(int32, FontSize)
		SLATE_ARGUMENT(int32, Icon)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(float, Height)
		/** The label is centred. */
		SLATE_ARGUMENT(bool, Both)
		SLATE_ARGUMENT(FLinearColor, Accent)
		SLATE_ATTRIBUTE(bool, Enabled)
		SLATE_ATTRIBUTE(bool, Selected)
		SLATE_ARGUMENT(const TCHAR*, Sound)
		SLATE_ARGUMENT(const UObject*, World)
		SLATE_ARGUMENT(TFunction<void()>, OnPick)
		SLATE_ARGUMENT(TFunction<void()>, OnAim)
		/** Drawn at the place of the icon: position and size. */
		SLATE_ARGUMENT(TFunction<void(SutureUI::FPen&, float, float, float)>, Mark)
		/** False: OnAim waits for the keys, or for a click, so that a mouse on its way elsewhere changes nothing. */
		SLATE_ARGUMENT(bool, MouseAims)
	SLATE_END_ARGS()

	void Construct(const FArguments& A);
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const override;
	virtual void OnMouseEnter(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnFocusReceived(const FGeometry& G, const FFocusEvent& E) override;
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }

private:
	bool IsHot() const { return IsEnabled() && HasAnyUserFocus().IsSet(); }
	TSharedPtr<SutureUI::FInk> Back;
	TAttribute<bool> Selected;
	TFunction<void()> OnAim;
	TFunction<void(SutureUI::FPen&, float, float, float)> Mark;
	TWeakObjectPtr<const UObject> World;
	FLinearColor Accent;
	int32 Icon = -1;
	bool bMouseAims = true;
	float Heat = 0.f;
};

/** Sample of a dye, a metal or an emblem. Aiming at it tries it, picking it keeps it. */
class SSutureSample : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureSample) : _Stuff(SutureUI::EStuff::Cloth), _Cell(0), _Origin(false), _Size(60.f) {}
		SLATE_ARGUMENT(FString, Name)
		SLATE_ARGUMENT(SutureUI::EStuff, Stuff)
		SLATE_ARGUMENT(int32, Cell)
		SLATE_ARGUMENT(FLinearColor, Dye)
		/** The look the class was made with. */
		SLATE_ARGUMENT(bool, Origin)
		SLATE_ARGUMENT(float, Size)
		SLATE_ATTRIBUTE(bool, Selected)
		SLATE_ARGUMENT(const UObject*, World)
		SLATE_ARGUMENT(TFunction<void()>, OnPick)
		SLATE_ARGUMENT(TFunction<void()>, OnAim)
	SLATE_END_ARGS()

	void Construct(const FArguments& A);
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& G, const FKeyEvent& E) override;
	virtual void OnMouseEnter(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnFocusReceived(const FGeometry& G, const FFocusEvent& E) override;
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }

private:
	SutureUI::EStuff Stuff = SutureUI::EStuff::Cloth;
	int32 Cell = 0;
	FLinearColor Dye;
	bool bOrigin = false;
	TAttribute<bool> Selected;
	TFunction<void()> OnPick, OnAim;
	TWeakObjectPtr<const UObject> World;
	float Heat = 0.f;
};

/** One setting. */
struct FSutureOption
{
	FString Name;
	FString Help;
	float Min = 0.f;
	float Max = 1.f;
	float Step = 0.05f;
	/** Names of the choices. Empty: a slider. */
	TArray<FString> Choices;
	TFunction<float()> Get;
	TFunction<void(float)> Set;
	TFunction<FString(float)> Show;
	TAttribute<bool> Enabled = true;
};

/** Line of a setting: left and right change it, the mouse drags it. */
class SSutureOption : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureOption) : _Width(700.f) {}
		SLATE_ARGUMENT(FSutureOption, Option)
		SLATE_ARGUMENT(float, Width)
		SLATE_ARGUMENT(const UObject*, World)
		SLATE_ARGUMENT(TFunction<void(const FString&)>, OnAim)
	SLATE_END_ARGS()

	void Construct(const FArguments& A);
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const override;
	virtual bool SupportsKeyboardFocus() const override { return IsEnabled(); }
	virtual FNavigationReply OnNavigation(const FGeometry& G, const FNavigationEvent& E) override;
	virtual FReply OnKeyDown(const FGeometry& G, const FKeyEvent& E) override;
	virtual void OnMouseEnter(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& G, const FPointerEvent& E) override { return OnMouseButtonDown(G, E); }
	virtual FReply OnMouseMove(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnFocusReceived(const FGeometry& G, const FFocusEvent& E) override;
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }

private:
	static constexpr float Part = 250.f;
	float Track(const FGeometry& G) const { return float(G.GetLocalSize().X) - Part - 64.f; }
	void Change(float Steps);
	void Drag(const FGeometry& G, const FVector2D& Screen);
	void Put(float Value);
	FSutureOption O;
	TFunction<void(const FString&)> OnAim;
	TWeakObjectPtr<const UObject> World;
	float Heat = 0.f;
	double LastSound = 0.0;
};

/** Key of one command. Picking it waits for a new key. */
class SSutureKey : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureKey) : _Slot(0) {}
		SLATE_ARGUMENT(FName, Command)
		SLATE_ARGUMENT(int32, Slot)
		SLATE_ARGUMENT(const UObject*, World)
		SLATE_ARGUMENT(TFunction<void()>, OnAim)
		SLATE_ARGUMENT(TFunction<void()>, OnPick)
		SLATE_ATTRIBUTE(bool, Waiting)
	SLATE_END_ARGS()

	void Construct(const FArguments& A);
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(150, 34); }
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnKeyDown(const FGeometry& G, const FKeyEvent& E) override;
	virtual void OnMouseEnter(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry& G, const FPointerEvent& E) override;
	virtual FReply OnFocusReceived(const FGeometry& G, const FFocusEvent& E) override;
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }

private:
	FName Command;
	int32 Slot = 0;
	TFunction<void()> OnAim, OnPick;
	TAttribute<bool> Waiting;
	TWeakObjectPtr<const UObject> World;
	float Heat = 0.f;
};
