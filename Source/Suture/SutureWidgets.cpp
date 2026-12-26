#include "SutureWidgets.h"
#include "SutureGame.h"
#include "SutureSettings.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/Input/SEditableText.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

using namespace SutureUI;

/** The mouse moves the focus with it, so that only one choice is lit. A text being typed keeps the focus. */
static void AimAt(const TSharedRef<SWidget>& W)
{
	FSlateApplication& App = FSlateApplication::Get();
	const TSharedPtr<SWidget> Now = App.GetUserFocusedWidget(0);
	if (Now == W || (Now && Now->GetType().ToString().Contains(TEXT("EditableText")))) return;
	App.SetAllUserFocus(W, EFocusCause::Mouse);
}

static bool IsAccept(const FKey& K) { return K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom; }

// --- Button ----------------------------------------------------------------

void SSutureButton::Construct(const FArguments& A)
{
	static const FButtonStyle Plain = []() { FButtonStyle S; const FSlateNoResource N; S.SetNormal(N).SetHovered(N).SetPressed(N).SetDisabled(N).SetNormalPadding(FMargin(0)).SetPressedPadding(FMargin(1, 1, -1, -1)); return S; }();
	static int32 Count = 0;
	Back = MakeShared<FInk>(TEXT("M_UI_Button"));
	Back->Set("Seed", FMath::Frac(++Count * 0.377f));
	Back->Set("Both", A._Both ? 1.f : 0.f);
	Selected = A._Selected; OnAim = A._OnAim; World = A._World; Accent = A._Accent; Icon = A._Icon; Mark = A._Mark; bMouseAims = A._MouseAims;
	const TFunction<void()> Pick = A._OnPick;
	const TCHAR* Sound = A._Sound;
	const TWeakObjectPtr<const UObject> W = World;
	const TAttribute<FString> Label = A._Label, Note = A._Note;
	auto Ink = [this]() { return FSlateColor(!IsEnabled() ? Dim * 0.75f : FMath::Lerp(Selected.Get() ? FLinearColor(1.f, 0.74f, 0.42f) : Bone, FLinearColor(1.f, 0.93f, 0.78f), Heat)); };
	TSharedRef<SHorizontalBox> Line = SNew(SHorizontalBox);
	if ((Icon >= 0 || Mark) && !A._Both) Line->AddSlot().AutoWidth()[ SNew(SBox).WidthOverride(A._Height * 0.72f + 12.f) ];
	Line->AddSlot().FillWidth(1.f).VAlign(VAlign_Center).HAlign(A._Both ? HAlign_Center : HAlign_Left)[ SNew(STextBlock).Font(Title(A._FontSize)).Text_Lambda([Label]() { return FText::FromString(Label.Get()); }).ColorAndOpacity_Lambda(Ink).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.8f)) ];
	if (Note.IsSet()) Line->AddSlot().AutoWidth().VAlign(VAlign_Center)[ SNew(STextBlock).Font(Body(A._FontSize - 2, EFace::Medium)).Text_Lambda([Note]() { return FText::FromString(Note.Get()); }).ColorAndOpacity_Lambda([this]() { return FSlateColor(FMath::Lerp(Dim * 1.35f, Bone, Heat)); }) ];
	SButton::Construct(SButton::FArguments().ButtonStyle(&Plain).ContentPadding(FMargin(0)).IsEnabled(A._Enabled).ClickMethod(EButtonClickMethod::DownAndUp).OnClicked_Lambda([Pick, Sound, W]() { PlayUi(W.Get(), Sound); if (Pick) Pick(); return FReply::Handled(); })
	[ SNew(SBox).MinDesiredWidth(A._Width).HeightOverride(A._Height).Padding(FMargin(A._Both ? 14 : 20, 0, 18, 2))[ Line ] ]);
	SetCanTick(true);
}

void SSutureButton::Tick(const FGeometry& G, const double Now, const float Dt)
{
	SButton::Tick(G, Now, Dt);
	const float Want = IsHot() ? 1.f : Selected.Get() ? 0.45f : 0.f;
	if (FMath::IsNearlyEqual(Heat, Want, 0.002f)) { Heat = Want; return; }
	Heat = FMath::FInterpTo(Heat, Want, Dt, 11.f);
	Invalidate(EInvalidateWidgetReason::Paint);
}

int32 SSutureButton::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Tint, bool bParent) const
{
	const float A = Tint.GetColorAndOpacityTint().A * (IsEnabled() ? 1.f : 0.55f);
	FPen Pen{ Out, G, Layer };
	const FVector2f S = FVector2f(G.GetLocalSize());
	Pen.Brush(Back->Brush(Pen.Unit()), 0, 0, S.X, S.Y, FLinearColor(Accent.R, Accent.G, Accent.B, Heat * A));
	Pen.Alpha = A;
	if (Icon >= 0) { const float D = S.Y * 0.62f; Pen.Icon(Icon, 16.f, (S.Y - D) * 0.5f - 1.f, D, FMath::Lerp(Selected.Get() ? Accent : Dim * 1.5f, Accent * 0.7f + FLinearColor(0.3f, 0.3f, 0.3f), Heat)); }
	if (Mark) { const float D = S.Y * 0.62f; Mark(Pen, 17.f, (S.Y - D) * 0.5f - 1.f, D); }
	return SButton::OnPaint(Args, G, Cull, Out, Pen.Layer, Tint, bParent);
}

void SSutureButton::OnMouseEnter(const FGeometry& G, const FPointerEvent& E)
{
	SButton::OnMouseEnter(G, E);
	// A page that opens under a mouse at rest does not take the focus away from the keyboard.
	if (IsEnabled() && !E.GetCursorDelta().IsNearlyZero()) AimAt(AsShared());
}

FReply SSutureButton::OnFocusReceived(const FGeometry& G, const FFocusEvent& E)
{
	if (E.GetCause() != EFocusCause::SetDirectly) PlayUi(World.Get(), TEXT("Hover"));
	if (OnAim && (bMouseAims || E.GetCause() != EFocusCause::Mouse)) OnAim();
	return SButton::OnFocusReceived(G, E);
}

// --- Sample ----------------------------------------------------------------

void SSutureSample::Construct(const FArguments& A)
{
	Stuff = A._Stuff; Cell = A._Cell; Dye = A._Dye; bOrigin = A._Origin; Selected = A._Selected; OnPick = A._OnPick; OnAim = A._OnAim; World = A._World;
	SetCanTick(true);
	SetClipping(EWidgetClipping::Inherit);
	// The name is written above the samples. Here it stays unseen, for the scripts that click on a text.
	ChildSlot[ SNew(SBox).WidthOverride(A._Size).HeightOverride(A._Size).HAlign(HAlign_Center).VAlign(VAlign_Center)[ SNew(STextBlock).Text(FText::FromString(A._Name)).Font(Body(4)).ColorAndOpacity(FLinearColor(0, 0, 0, 0)) ] ];
}

void SSutureSample::Tick(const FGeometry& G, const double Now, const float Dt)
{
	SCompoundWidget::Tick(G, Now, Dt);
	Heat = FMath::FInterpTo(Heat, HasAnyUserFocus().IsSet() ? 1.f : 0.f, Dt, 13.f);
	Invalidate(EInvalidateWidgetReason::Paint);
}

int32 SSutureSample::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const
{
	FPen Pen{ Out, G, Layer, Style.GetColorAndOpacityTint().A };
	const float S = float(G.GetLocalSize().X), Pad = 6.f - 2.5f * Heat, D = S - Pad * 2.f;
	const bool bMine = Selected.Get();
	if (Heat > 0.01f || bMine)
	{
		const float W = 2.f, E = Pad - 4.f, L = S - E * 2.f;
		const FLinearColor C = FMath::Lerp(Fade(Gold, bMine ? 0.75f : 0.f), FLinearColor(1.f, 0.80f, 0.42f), Heat);
		Pen.Box(E, E, L, W, C); Pen.Box(E, S - E - W, L, W, C); Pen.Box(E, E, W, L, C); Pen.Box(S - E - W, E, W, L, C);
	}
	Pen.Sample(Stuff, Cell, Pad, Pad, D, Dye);
	if (bOrigin) Pen.Icon(IconOf("Thread"), Pad + D * 0.24f, Pad + D * 0.24f, D * 0.52f, FMath::Lerp(Bone * 0.8f, Bone, Heat));
	if (bMine)
	{
		// Wax seal on the sample that is kept.
		const float Q = 17.f, X = S - Q - 1.f, Y = S - Q - 1.f;
		Pen.Brush(White(), X, Y, Q, Q, FLinearColor(0.02f, 0.004f, 0.003f), 45.f);
		Pen.Brush(White(), X + 1.5f, Y + 1.5f, Q - 3.f, Q - 3.f, FLinearColor(0.50f, 0.045f, 0.025f), 45.f);
		Pen.Brush(White(), X + Q * 0.5f - 2.5f, Y + Q * 0.5f - 2.5f, 5.f, 5.f, FLinearColor(1.f, 0.72f, 0.36f), 45.f);
	}
	return SCompoundWidget::OnPaint(Args, G, Cull, Out, Pen.Layer, Style, bParent);
}

FReply SSutureSample::OnKeyDown(const FGeometry& G, const FKeyEvent& E)
{
	if (IsAccept(E.GetKey()) && !E.IsRepeat()) { if (OnPick) OnPick(); return FReply::Handled(); }
	return SCompoundWidget::OnKeyDown(G, E);
}

void SSutureSample::OnMouseEnter(const FGeometry& G, const FPointerEvent& E) { SCompoundWidget::OnMouseEnter(G, E); if (!E.GetCursorDelta().IsNearlyZero()) AimAt(AsShared()); }
FReply SSutureSample::OnMouseButtonUp(const FGeometry&, const FPointerEvent& E) { if (E.GetEffectingButton() == EKeys::LeftMouseButton && OnPick) OnPick(); return FReply::Handled(); }

FReply SSutureSample::OnFocusReceived(const FGeometry&, const FFocusEvent& E)
{
	if (E.GetCause() != EFocusCause::SetDirectly) PlayUi(World.Get(), TEXT("Hover"));
	if (OnAim) OnAim();
	return FReply::Handled();
}

// --- Setting ---------------------------------------------------------------

void SSutureOption::Construct(const FArguments& A)
{
	O = A._Option; OnAim = A._OnAim; World = A._World;
	SetEnabled(O.Enabled);
	SetCanTick(true);
	ChildSlot[ SNew(SBox).WidthOverride(A._Width).HeightOverride(33.f).Padding(FMargin(20, 0, 0, 1)).VAlign(VAlign_Center)
		[ SNew(STextBlock).Text(FText::FromString(O.Name)).Font(Body(15, EFace::Medium)).ColorAndOpacity_Lambda([this]() { return FSlateColor(IsEnabled() ? FMath::Lerp(Bone, FLinearColor(1.f, 0.93f, 0.78f), Heat) : Dim * 0.8f); }) ] ];
}

void SSutureOption::Tick(const FGeometry& G, const double Now, const float Dt)
{
	SCompoundWidget::Tick(G, Now, Dt);
	Heat = FMath::FInterpTo(Heat, HasAnyUserFocus().IsSet() ? 1.f : 0.f, Dt, 11.f);
	Invalidate(EInvalidateWidgetReason::Paint);
}

int32 SSutureOption::OnPaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool bParent) const
{
	const float A = Style.GetColorAndOpacityTint().A;
	FPen Pen{ Out, G, Layer };
	const FVector2f S = FVector2f(G.GetLocalSize());
	Pen.Ink(TEXT("M_UI_Button"), 0, 0, S.X, S.Y, FLinearColor(Gold.R, Gold.G, Gold.B, Heat * A));
	Pen.Alpha = A * (IsEnabled() ? 1.f : 0.4f);
	const float X = Track(G), Y = S.Y * 0.5f - 1.f, V = O.Get();
	const FLinearColor C = FMath::Lerp(Bone, FLinearColor(1.f, 0.93f, 0.78f), Heat);
	if (O.Choices.Num())
	{
		const int32 N = O.Choices.Num(), I = FMath::Clamp(FMath::RoundToInt32(V), 0, N - 1);
		const float W = Part + 44.f;
		Pen.Text(TEXT("‹"), X - 4.f, Y - 15.f, Body(20, EFace::Bold), FMath::Lerp(Dim, Ember, Heat));
		Pen.Text(TEXT("›"), X + W - 4.f, Y - 15.f, Body(20, EFace::Bold), FMath::Lerp(Dim, Ember, Heat));
		Pen.Text(O.Choices[I], X + W * 0.5f, Y - 12.5f, Body(15, EFace::Medium), C, 0.5f);
		if (N < 9) for (int32 i = 0; i < N; ++i) Pen.Box(X + W * 0.5f + (i - (N - 1) * 0.5f) * 13.f - 4.f, S.Y - 6.f, 8.f, 2.f, i == I ? Ember : Fade(Dim, 0.45f));
	}
	else
	{
		const float T = FMath::Clamp((V - O.Min) / FMath::Max(0.0001f, O.Max - O.Min), 0.f, 1.f), W = Part - 30.f;
		Pen.Box(X, Y - 1.f, W, 2.f, FLinearColor(0.09f, 0.08f, 0.07f, 0.9f));
		Pen.Box(X, Y - 1.5f, W * T, 3.f, FMath::Lerp(Gold * 0.65f, Ember, Heat));
		const float D = 9.f + 3.f * Heat;
		Pen.Brush(White(), X + W * T - D * 0.5f, Y - D * 0.5f, D, D, C, 45.f);
		Pen.Text(O.Show ? O.Show(V) : FString::Printf(TEXT("%.0f %%"), V * 100.f), S.X - 18.f, Y - 12.5f, Body(15, EFace::Medium), C, 1.f);
	}
	return SCompoundWidget::OnPaint(Args, G, Cull, Out, Pen.Layer, Style, bParent);
}

void SSutureOption::Put(float Value)
{
	const float Old = O.Get();
	Value = O.Choices.Num() ? Value : FMath::Clamp(O.Min + FMath::RoundToFloat((Value - O.Min) / O.Step) * O.Step, O.Min, O.Max);
	if (FMath::IsNearlyEqual(Old, Value, 0.0001f)) return;
	O.Set(Value);
	const double Now = FSlateApplication::Get().GetCurrentTime();
	if (Now - LastSound > 0.05) { LastSound = Now; PlayUi(World.Get(), TEXT("Tick")); }
}

void SSutureOption::Change(float Steps)
{
	if (const int32 N = O.Choices.Num()) Put(float((FMath::RoundToInt32(O.Get()) + (Steps > 0.f ? 1 : N - 1)) % N));
	else Put(O.Get() + Steps * O.Step);
}

FNavigationReply SSutureOption::OnNavigation(const FGeometry& G, const FNavigationEvent& E)
{
	const EUINavigation D = E.GetNavigationType();
	if (D != EUINavigation::Left && D != EUINavigation::Right) return SCompoundWidget::OnNavigation(G, E);
	Change(D == EUINavigation::Right ? 1.f : -1.f);
	return FNavigationReply::Stop();
}

FReply SSutureOption::OnKeyDown(const FGeometry& G, const FKeyEvent& E)
{
	if (O.Choices.Num() && IsAccept(E.GetKey())) { Change(1.f); return FReply::Handled(); }
	return SCompoundWidget::OnKeyDown(G, E);
}

void SSutureOption::OnMouseEnter(const FGeometry& G, const FPointerEvent& E) { SCompoundWidget::OnMouseEnter(G, E); if (IsEnabled() && !E.GetCursorDelta().IsNearlyZero()) AimAt(AsShared()); }

void SSutureOption::Drag(const FGeometry& G, const FVector2D& Screen)
{
	const float X = float(G.AbsoluteToLocal(Screen).X) - Track(G);
	Put(FMath::Lerp(O.Min, O.Max, FMath::Clamp(X / (Part - 30.f), 0.f, 1.f)));
}

FReply SSutureOption::OnMouseButtonDown(const FGeometry& G, const FPointerEvent& E)
{
	if (E.GetEffectingButton() != EKeys::LeftMouseButton) return FReply::Handled();
	const float X = float(G.AbsoluteToLocal(E.GetScreenSpacePosition()).X) - Track(G);
	if (O.Choices.Num()) { Change(X > -20.f && X < (Part + 44.f) * 0.4f ? -1.f : 1.f); return FReply::Handled(); }
	if (X < -20.f) return FReply::Handled();
	Drag(G, E.GetScreenSpacePosition());
	return FReply::Handled().CaptureMouse(AsShared());
}

FReply SSutureOption::OnMouseMove(const FGeometry& G, const FPointerEvent& E)
{
	if (!HasMouseCapture()) return FReply::Unhandled();
	Drag(G, E.GetScreenSpacePosition());
	return FReply::Handled();
}

FReply SSutureOption::OnMouseButtonUp(const FGeometry&, const FPointerEvent&) { return HasMouseCapture() ? FReply::Handled().ReleaseMouseCapture() : FReply::Handled(); }

FReply SSutureOption::OnFocusReceived(const FGeometry&, const FFocusEvent& E)
{
	if (E.GetCause() != EFocusCause::SetDirectly) PlayUi(World.Get(), TEXT("Hover"));
	if (OnAim) OnAim(O.Help);
	return FReply::Handled();
}

// --- Key -------------------------------------------------------------------

void SSutureKey::Construct(const FArguments& A)
{
	Command = A._Command; Slot = A._Slot; OnAim = A._OnAim; OnPick = A._OnPick; Waiting = A._Waiting; World = A._World;
	SetCanTick(true);
	ChildSlot[ SNew(SBox) ];
}

void SSutureKey::Tick(const FGeometry& G, const double Now, const float Dt)
{
	SCompoundWidget::Tick(G, Now, Dt);
	Heat = FMath::FInterpTo(Heat, HasAnyUserFocus().IsSet() ? 1.f : 0.f, Dt, 11.f);
	Invalidate(EInvalidateWidgetReason::Paint);
}

int32 SSutureKey::OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle& Style, bool) const
{
	FPen Pen{ Out, G, Layer, Style.GetColorAndOpacityTint().A };
	const FVector2f S = FVector2f(G.GetLocalSize());
	const bool bWait = Waiting.Get();
	Pen.Box(4, 1, S.X - 8, S.Y - 2, FLinearColor(0.02f, 0.016f, 0.014f, 0.55f + 0.3f * Heat));
	const float Pulse = bWait ? 0.6f + 0.4f * FMath::Sin(float(FSlateApplication::Get().GetCurrentTime()) * 7.f) : 1.f;
	if (Heat > 0.02f || bWait)
	{
		const FLinearColor C = Fade(bWait ? Ember : Gold, (bWait ? 1.f : Heat) * Pulse);
		Pen.Box(4, S.Y - 3, S.X - 8, 2, C); Pen.Box(4, 1, S.X - 8, 1, Fade(C, 0.6f)); Pen.Box(4, 1, 1, S.Y - 2, Fade(C, 0.6f)); Pen.Box(S.X - 5, 1, 1, S.Y - 2, Fade(C, 0.6f));
	}
	if (bWait) { Pen.Text(Slot == 2 ? TEXT("bouton ?") : TEXT("touche ?"), S.X * 0.5f, S.Y * 0.5f - 9.f, Body(14, EFace::Italic), Fade(Ember, Pulse), 0.5f); return Pen.Layer; }
	const USutureGameInstance* GI = World.IsValid() ? USutureGameInstance::Get(World.Get()) : nullptr;
	const FKey K = GI ? FSutureKeys::Get(GI->Save, Command).At(Slot) : FKey();
	if (K.IsValid()) { const float W = FPen::KeyWidth(K, 27.f); Pen.Key(K, (S.X - W) * 0.5f, S.Y * 0.5f, 27.f); }
	else Pen.Text(TEXT("—"), S.X * 0.5f, S.Y * 0.5f - 10.f, Body(14), Dim, 0.5f);
	return Pen.Layer;
}

FReply SSutureKey::OnKeyDown(const FGeometry& G, const FKeyEvent& E)
{
	if (IsAccept(E.GetKey()) && !E.IsRepeat()) { if (OnPick) OnPick(); return FReply::Handled(); }
	return SCompoundWidget::OnKeyDown(G, E);
}

void SSutureKey::OnMouseEnter(const FGeometry& G, const FPointerEvent& E) { SCompoundWidget::OnMouseEnter(G, E); if (!FSutureInput::Get()->IsListening() && !E.GetCursorDelta().IsNearlyZero()) AimAt(AsShared()); }
FReply SSutureKey::OnMouseButtonUp(const FGeometry&, const FPointerEvent& E) { if (E.GetEffectingButton() == EKeys::LeftMouseButton && OnPick) OnPick(); return FReply::Handled(); }

FReply SSutureKey::OnFocusReceived(const FGeometry&, const FFocusEvent& E)
{
	if (E.GetCause() != EFocusCause::SetDirectly) PlayUi(World.Get(), TEXT("Hover"));
	if (OnAim) OnAim();
	return FReply::Handled();
}
