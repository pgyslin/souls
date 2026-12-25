#include "SutureUI.h"
#include "SutureCinematic.h"
#include "SutureEnemy.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Brushes/SlateColorBrush.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Styling/CoreStyle.h"
#include "Widgets/Input/SButton.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Input/SSlider.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SCompoundWidget.h"
#include "Widgets/SLeafWidget.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

namespace SutureUI
{
	const FLinearColor Bone(0.86f, 0.80f, 0.68f);
	const FLinearColor Dim(0.52f, 0.47f, 0.39f);
	const FLinearColor Ember(1.f, 0.55f, 0.18f);
	const FLinearColor Ink(0.008f, 0.008f, 0.011f, 0.88f);

	static const FSlateBrush* White() { static const FSlateColorBrush B(FLinearColor::White); return &B; }

	static FSlateFontInfo Title(int32 Size)
	{
		// Cinzel, SIL Open Font License. The file is staged next to the packaged content.
		static const TSharedRef<const FCompositeFont> Font = MakeShared<FStandaloneCompositeFont>(NAME_None, FPaths::ProjectContentDir() / TEXT("UI/Fonts/Cinzel.ttf"), EFontHinting::Default, EFontLoadingPolicy::LazyLoad);
		return FSlateFontInfo(Font, Size);
	}
	static FSlateFontInfo Body(int32 Size) { return FCoreStyle::GetDefaultFontStyle("Regular", Size); }

	static const FButtonStyle& Button()
	{
		static FButtonStyle S = []()
		{
			FButtonStyle B;
			B.SetNormal(FSlateColorBrush(FLinearColor(0.045f, 0.038f, 0.034f, 0.85f)));
			B.SetHovered(FSlateColorBrush(FLinearColor(0.23f, 0.10f, 0.03f, 0.92f)));
			B.SetPressed(FSlateColorBrush(FLinearColor(0.42f, 0.19f, 0.05f, 1.f)));
			B.SetDisabled(FSlateColorBrush(FLinearColor(0.02f, 0.02f, 0.02f, 0.35f)));
			B.SetNormalPadding(FMargin(18, 8));
			B.SetPressedPadding(FMargin(18, 9, 18, 7));
			return B;
		}();
		return S;
	}
}
using namespace SutureUI;

// --- HUD -------------------------------------------------------------------

class SSutureHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureHud) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&, ASuturePlayerController* InPC)
	{
		PC = InPC;
		SetVisibility(EVisibility::HitTestInvisible);
		SetCanTick(true);
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }

	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override
	{
		SLeafWidget::Tick(G, Now, Dt);
		Invalidate(EInvalidateWidgetReason::Paint);
		if (const ASuturePlayer* P = PC.IsValid() ? PC->Body() : nullptr)
		{
			HealthTrail = FMath::Max(P->Health / FMath::Max(1.f, P->MaxHealth), HealthTrail - Dt * 0.35f);
		}
		const ASutureGameState* GS = PC.IsValid() ? PC->GetWorld()->GetGameState<ASutureGameState>() : nullptr;
		if (GS && GS->ActiveBoss) BossTrail = FMath::Max(GS->ActiveBoss->Health / FMath::Max(1.f, GS->ActiveBoss->MaxHealth), BossTrail - Dt * 0.18f);
		else BossTrail = 1.f;
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		if (!PC.IsValid() || PC->GetScreen() == ESutureScreen::Cinematic) return Layer;
		const FVector2D Size = G.GetLocalSize();
		const UWorld* World = PC->GetWorld();
		const ASutureGameState* GS = World->GetGameState<ASutureGameState>();
		const ASuturePlayer* P = PC->Body();
		const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
		const float Now = World->GetTimeSeconds();

		auto Box = [&](float X, float Y, float W, float H, const FLinearColor& C)
		{
			FSlateDrawElement::MakeBox(Out, Layer, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))), White(), ESlateDrawEffect::None, C);
		};
		auto Text = [&](const FString& S, float X, float Y, const FSlateFontInfo& F, const FLinearColor& C, float Align = 0.f)
		{
			const FVector2D M = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, F);
			const FVector2f At(X - M.X * Align, Y);
			FSlateDrawElement::MakeText(Out, Layer + 1, G.ToPaintGeometry(FVector2f(M), FSlateLayoutTransform(At + FVector2f(1.5f, 1.5f))), S, F, ESlateDrawEffect::None, FLinearColor(0, 0, 0, C.A * 0.8f));
			FSlateDrawElement::MakeText(Out, Layer + 2, G.ToPaintGeometry(FVector2f(M), FSlateLayoutTransform(At)), S, F, ESlateDrawEffect::None, C);
		};
		auto Bar = [&](float X, float Y, float W, float H, float Fill, float Trail, const FLinearColor& C)
		{
			Box(X - 2, Y - 2, W + 4, H + 4, FLinearColor(0.32f, 0.27f, 0.19f, 0.8f));
			Box(X, Y, W, H, FLinearColor(0.012f, 0.012f, 0.014f, 0.9f));
			if (Trail > Fill) Box(X, Y, W * FMath::Clamp(Trail, 0.f, 1.f), H, FLinearColor(0.75f, 0.55f, 0.16f, 0.9f));
			Box(X, Y, W * FMath::Clamp(Fill, 0.f, 1.f), H, C);
			Box(X, Y, W * FMath::Clamp(Fill, 0.f, 1.f), H * 0.35f, FLinearColor(1, 1, 1, 0.09f));
		};

		if (PC->HurtFlash > 0.f)
		{
			const float A = PC->HurtFlash * 0.5f;
			for (int32 i = 0; i < 6; ++i)
			{
				const float T = 16.f;
				const FLinearColor C(0.35f, 0.f, 0.f, A * (1.f - i / 6.f));
				Box(0, i * T, Size.X, T, C); Box(0, Size.Y - (i + 1) * T, Size.X, T, C);
				Box(i * T, 0, T, Size.Y, C); Box(Size.X - (i + 1) * T, 0, T, Size.Y, C);
			}
		}

		if (P && PS && P->GetClassRow())
		{
			const FSutureClassRow* Row = P->GetClassRow();
			const float X = 56.f;
			float Y = 46.f;
			Text(FString::Printf(TEXT("%s   Niv. %d"), *Row->DisplayName, PS->Profile.Level()), X, Y - 30.f, Title(15), Bone);
			Bar(X, Y, FMath::Clamp(P->MaxHealth * 1.5f, 200.f, 400.f), 15.f, P->Health / P->MaxHealth, HealthTrail, FLinearColor(0.42f, 0.03f, 0.025f));
			Bar(X, Y + 23.f, FMath::Clamp(P->MaxFocus * 1.2f, 140.f, 340.f), 9.f, P->Focus / P->MaxFocus, 0.f, FLinearColor(0.06f, 0.17f, 0.46f));
			Bar(X, Y + 40.f, FMath::Clamp(P->MaxStamina * 1.4f, 160.f, 370.f), 9.f, P->Stamina / P->MaxStamina, 0.f, FLinearColor(0.13f, 0.34f, 0.10f));

			// Party.
			float My = 130.f;
			for (TActorIterator<ASuturePlayer> It(World); It; ++It)
			{
				const ASuturePlayerState* MS = It->GetPlayerState<ASuturePlayerState>();
				if (*It == P || !MS) continue;
				Text(MS->Profile.Name + (It->IsAlive() ? TEXT("") : TEXT("  - dévoré")), X, My, Body(11), It->IsAlive() ? Bone : FLinearColor(0.6f, 0.15f, 0.1f));
				Bar(X, My + 20.f, 170.f, 7.f, It->Health / FMath::Max(1.f, It->MaxHealth), 0.f, FLinearColor(0.42f, 0.03f, 0.025f));
				My += 42.f;
			}

			// Flask and skills.
			const float By = Size.Y - 132.f;
			auto Slot = [&](float Sx, const FString& Key, const FString& Name, float Cool, float CoolMax, bool bUsable, const FLinearColor& C)
			{
				Box(Sx - 2, By - 2, 154, 54, FLinearColor(0.32f, 0.27f, 0.19f, bUsable ? 0.8f : 0.3f));
				Box(Sx, By, 150, 50, FLinearColor(0.012f, 0.012f, 0.016f, 0.9f));
				Box(Sx, By + 46, 150, 4, C * (bUsable ? 1.f : 0.3f));
				if (Cool > 0.f) Box(Sx, By, 150.f * Cool / FMath::Max(0.1f, CoolMax), 50, FLinearColor(0.25f, 0.22f, 0.18f, 0.6f));
				Text(Name, Sx + 9, By + 5, Body(12), bUsable ? Bone : Dim);
				Text(Cool > 0.f ? FString::Printf(TEXT("%.0f s"), FMath::CeilToFloat(Cool)) : Key, Sx + 9, By + 25, Body(10), Dim);
			};
			Slot(X, TEXT("F / X"), FString::Printf(TEXT("Fiole x%d"), P->Flasks), 0.f, 1.f, P->Flasks > 0, FLinearColor(1.f, 0.55f, 0.15f));
			float Sx = X + 168.f;
			const TCHAR* Keys[2] = { TEXT("A / LT"), TEXT("C / Y") };
			const FName Ids[2] = { Row->SkillA, Row->SkillB };
			for (int32 i = 0; i < 2; ++i)
			{
				if (const FSutureAttackRow* A = USutureData::Get(World)->Attack(Ids[i])) Slot(Sx, Keys[i], A->DisplayName, P->GetCooldown(Ids[i]), A->Cooldown, P->Focus >= A->Focus, A->Color);
				Sx += 168.f;
			}
			Text(FString::Printf(TEXT("%d Éclats"), PS->Profile.Shards), Size.X - 56.f, Size.Y - 92.f, Title(20), Bone, 1.f);

			if (P->IsAlive() && !P->GetLockTarget() && Row->bRanged)
			{
				const float Cx = Size.X * 0.5f, Cy = Size.Y * 0.5f;
				const FLinearColor C(1, 1, 1, 0.65f);
				Box(Cx - 11, Cy - 1, 7, 2, C); Box(Cx + 4, Cy - 1, 7, 2, C); Box(Cx - 1, Cy - 11, 2, 7, C); Box(Cx - 1, Cy + 4, 2, 7, C);
			}
			// Lock-on marker, and small bars above hurt enemies.
			const float Scale = G.Scale > 0.f ? 1.f / G.Scale : 1.f;
			for (TActorIterator<ASutureEnemy> It(World); It; ++It)
			{
				if (!It->IsAlive() || It->bDormant) continue;
				const bool bLocked = P->GetLockTarget() == *It;
				const bool bBoss = It->GetRow() && It->GetRow()->bBoss;
				FVector2D S;
				if (bLocked && PC->ProjectWorldLocationToScreen(It->GetAimLocation(), S))
				{
					S *= Scale;
					Box(S.X - 5, S.Y - 5, 10, 10, FLinearColor(0, 0, 0, 0.7f));
					Box(S.X - 3, S.Y - 3, 6, 6, FLinearColor(1.f, 0.9f, 0.7f, 0.95f));
				}
				if (bBoss || (!bLocked && It->Health >= It->MaxHealth) || FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > 2600.f) continue;
				if (PC->ProjectWorldLocationToScreen(It->GetActorLocation() + FVector(0, 0, It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 24.f), S))
				{
					S *= Scale;
					Bar(S.X - 48, S.Y, 96, 5, It->Health / FMath::Max(1.f, It->MaxHealth), 0.f, FLinearColor(0.5f, 0.04f, 0.03f));
				}
			}
			if (P->IsAlive() && !P->IsBusy() && !(GS && GS->bInCombat)) if (const ASutureAnchor* A = P->FindAnchor())
			{
				Text(FString::Printf(TEXT("E / A   Se reposer : %s"), *A->DisplayName), Size.X * 0.5f, Size.Y * 0.74f, Body(15), Bone, 0.5f);
			}
			if (!P->IsAlive() && GS && GS->PartySize > 1) Text(TEXT("Vous reviendrez à la fin du combat"), Size.X * 0.5f, Size.Y * 0.62f, Body(15), Bone, 0.5f);

			// Compass.
			const float Yaw = PC->GetControlRotation().Yaw;
			const float Cw = 400.f;
			Box(Size.X * 0.5f - Cw * 0.5f, 26, Cw, 1.5f, FLinearColor(0.7f, 0.62f, 0.45f, 0.5f));
			auto Mark = [&](float At, const FString& Label, const FLinearColor& C, int32 Fs)
			{
				const float D = FMath::FindDeltaAngleDegrees(Yaw, At);
				if (FMath::Abs(D) < 60.f) Text(Label, Size.X * 0.5f + D / 60.f * Cw * 0.5f, 30, Body(Fs), C.CopyWithNewOpacity(1.f - FMath::Abs(D) / 75.f), 0.5f);
			};
			Mark(0.f, TEXT("N"), Bone, 12); Mark(90.f, TEXT("E"), Dim, 12); Mark(180.f, TEXT("S"), Dim, 12); Mark(-90.f, TEXT("O"), Dim, 12);
			if (GS && !GS->bVictory) for (TActorIterator<ASutureArena> It(World); It; ++It)
			{
				if (GS->HasSeal(It->Seal) || (It->bNeedsSeals && !GS->AllSeals())) continue;
				Mark((It->GetActorLocation() - P->GetActorLocation()).Rotation().Yaw, TEXT("◆"), Ember, 14);
			}
		}

		if (GS && GS->ActiveBoss && GS->ActiveBoss->GetRow() && GS->ActiveBoss->Health > 0.f)
		{
			const float W = FMath::Min(1000.f, Size.X * 0.56f);
			const float X = (Size.X - W) * 0.5f, Y = Size.Y - 192.f;
			Text(GS->ActiveBoss->GetRow()->DisplayName, X, Y - 34.f, Title(19), Bone);
			Bar(X, Y, W, 13.f, GS->ActiveBoss->Health / FMath::Max(1.f, GS->ActiveBoss->MaxHealth), BossTrail, FLinearColor(0.47f, 0.035f, 0.02f));
		}

		const float Age = Now - PC->BannerStart;
		if (Age < 5.f && !PC->BannerTitle.IsEmpty())
		{
			const float A = FMath::Clamp(Age / 0.6f, 0.f, 1.f) * FMath::Clamp((5.f - Age) / 1.2f, 0.f, 1.f);
			const float Y = Size.Y * 0.36f;
			for (int32 i = 0; i < 10; ++i) Box(0, Y - 26.f + i * 15.f, Size.X, 15.f, FLinearColor(0, 0, 0, A * 0.62f * FMath::Sin((i + 0.5f) / 10.f * PI)));
			Text(PC->BannerTitle, Size.X * 0.5f, Y, Title(46), PC->BannerColor.CopyWithNewOpacity(A), 0.5f);
			if (!PC->BannerSub.IsEmpty()) Text(PC->BannerSub, Size.X * 0.5f, Y + 72.f, Body(17), Bone.CopyWithNewOpacity(A), 0.5f);
		}
		return Layer + 3;
	}

private:
	TWeakObjectPtr<ASuturePlayerController> PC;
	float HealthTrail = 1.f;
	float BossTrail = 1.f;
};

TSharedRef<SWidget> MakeSutureHud(ASuturePlayerController* PC) { return SNew(SSutureHud, PC); }

// --- Introduction ----------------------------------------------------------

class SSutureIntro : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureIntro) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&, ASuturePlayerController* InPC) { PC = InPC; SetCanTick(true); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual bool SupportsKeyboardFocus() const override { return true; }
	// Clicks beside the buttons stop here, or the game view would capture the mouse.
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override { Invalidate(EInvalidateWidgetReason::Paint); }

	virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& E) override
	{
		const FKey K = E.GetKey();
		if (K == EKeys::SpaceBar || K == EKeys::Escape || K == EKeys::Enter || K == EKeys::Gamepad_FaceButton_Bottom || K == EKeys::Gamepad_Special_Right)
		{
			if (PC.IsValid()) PC->OpenScreen(ESutureScreen::Main);
			return FReply::Handled();
		}
		return FReply::Unhandled();
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		const ASutureCinematic* C = PC.IsValid() ? ASutureCinematic::Find(PC.Get()) : nullptr;
		const FVector2D S = G.GetLocalSize();
		auto Box = [&](float X, float Y, float W, float H, const FLinearColor& Col, int32 L)
		{
			FSlateDrawElement::MakeBox(Out, L, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))), White(), ESlateDrawEffect::None, Col);
		};
		if (C) Box(0, 0, S.X, S.Y, FLinearColor(0, 0, 0, C->Fade()), Layer);
		const float H = S.Y * 0.115f;
		Box(0, 0, S.X, H, FLinearColor::Black, Layer + 1);
		Box(0, S.Y - H, S.X, H, FLinearColor::Black, Layer + 1);
		if (C)
		{
			TArray<FString> Lines;
			C->Subtitle().ParseIntoArray(Lines, TEXT("|"));
			const FSlateFontInfo F = Body(18);
			const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
			for (int32 i = 0; i < Lines.Num(); ++i)
			{
				const FVector2D M = Measure->Measure(Lines[i], F);
				FSlateDrawElement::MakeText(Out, Layer + 2, G.ToPaintGeometry(FVector2f(M), FSlateLayoutTransform(FVector2f((S.X - M.X) * 0.5f, S.Y - H + 18.f + i * 30.f))), Lines[i], F, ESlateDrawEffect::None, Bone.CopyWithNewOpacity(1.f - C->Fade() * 0.8f));
			}
		}
		const FString Skip = TEXT("Espace / A : passer");
		FSlateDrawElement::MakeText(Out, Layer + 2, G.ToPaintGeometry(FVector2f(300, 24), FSlateLayoutTransform(FVector2f(S.X - 210.f, 22.f))), Skip, Body(11), ESlateDrawEffect::None, Dim);
		return Layer + 3;
	}

private:
	TWeakObjectPtr<ASuturePlayerController> PC;
};

// --- Menus -----------------------------------------------------------------

class SSutureMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureMenu) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&, ASuturePlayerController* InPC, ESutureScreen InScreen)
	{
		PC = InPC;
		Screen = InScreen;
		GI = USutureGameInstance::Get(InPC);
		ChildSlot[ SAssignNew(Root, SOverlay) ];
		switch (Screen)
		{
		case ESutureScreen::Main: ShowMain(); break;
		case ESutureScreen::Pause: ShowPause(); break;
		case ESutureScreen::Anchor: ShowAnchor(); break;
		case ESutureScreen::Settings: ShowSettings(); break;
		case ESutureScreen::Victory: ShowVictory(); break;
		default: break;
		}
	}

	virtual bool SupportsKeyboardFocus() const override { return true; }
	// Clicks beside the buttons stop here, or the game view would capture the mouse.
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnFocusReceived(const FGeometry&, const FFocusEvent& E) override
	{
		return First.IsValid() ? FReply::Handled().SetUserFocus(First.ToSharedRef(), E.GetCause()) : FReply::Unhandled();
	}
	virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& E) override
	{
		if (E.GetKey() == EKeys::Escape || E.GetKey() == EKeys::Gamepad_FaceButton_Right || E.GetKey() == EKeys::Gamepad_Special_Right)
		{
			Back();
			return FReply::Handled();
		}
		return FReply::Unhandled();
	}

private:
	void Back()
	{
		if (Page != 0) { Page = 0; Construct(FArguments(), PC.Get(), Screen); Refocus(); return; }
		if (Screen != ESutureScreen::Main && PC.IsValid()) PC->CloseScreen();
	}
	void Refocus() { if (First.IsValid()) FSlateApplication::Get().SetAllUserFocus(First, EFocusCause::SetDirectly); }

	TSharedRef<SWidget> Btn(const FString& Label, TFunction<void()> Fn, TAttribute<bool> Enabled = true, bool bSmall = false)
	{
		TSharedPtr<SButton> B;
		TSharedRef<SWidget> W = SNew(SBox).MinDesiredWidth(bSmall ? 320 : 360).Padding(0, bSmall ? 1 : 3)
		[
			SAssignNew(B, SButton).ButtonStyle(&Button()).ContentPadding(bSmall ? FMargin(0, -3) : FMargin(0)).IsEnabled(Enabled).OnClicked_Lambda([Fn]() { Fn(); return FReply::Handled(); })
			[ SNew(STextBlock).Text(FText::FromString(Label)).Font(Title(bSmall ? 14 : 17)).ColorAndOpacity(Bone) ]
		];
		if (!First.IsValid()) First = B;
		return W;
	}
	TSharedRef<SWidget> Label(const FString& S, int32 Size, const FLinearColor& C, bool bTitle = false, float Wrap = 0.f)
	{
		return SNew(STextBlock).Text(FText::FromString(S)).Font(bTitle ? Title(Size) : Body(Size)).ColorAndOpacity(C).WrapTextAt(Wrap).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.8f));
	}
	TSharedRef<SWidget> Slide(const FString& Name, float Min, float Max, TFunction<float()> Get, TFunction<void(float)> Set, TFunction<FString(float)> Show)
	{
		TSharedPtr<SSlider> S;
		TSharedRef<SWidget> W = SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(250)[ Label(Name, 13, Bone) ] ]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(260)[ SAssignNew(S, SSlider).MinValue(Min).MaxValue(Max).StepSize((Max - Min) / 20.f).Value_Lambda([Get]() { return Get(); }).OnValueChanged_Lambda([Set](float V) { Set(V); }).RequiresControllerLock(false).SliderBarColor(Dim).SliderHandleColor(Ember) ] ]
			+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(16, 0)[ SNew(STextBlock).Font(Body(13)).ColorAndOpacity(Bone).Text_Lambda([Get, Show]() { return FText::FromString(Show(Get())); }) ];
		if (!First.IsValid()) First = S;
		return W;
	}
	/** Puts a column of widgets in a dark panel. */
	void Panel(const FString& Header, const FString& Sub, TArray<TSharedRef<SWidget>> Items, EHorizontalAlignment H = HAlign_Center, float Dark = 0.88f)
	{
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
		V->AddSlot().AutoHeight().Padding(0, 0, 0, 4)[ Label(Header, 34, Bone, true) ];
		if (!Sub.IsEmpty()) V->AddSlot().AutoHeight().Padding(0, 0, 0, 14)[ Label(Sub, 13, Dim, false, 620.f) ];
		for (const TSharedRef<SWidget>& I : Items) V->AddSlot().AutoHeight().Padding(0, 3)[ I ];
		Root->ClearChildren();
		Root->AddSlot().HAlign(H).VAlign(VAlign_Center).Padding(90, 40)
		[
			SNew(SBorder).BorderImage(White()).BorderBackgroundColor(FLinearColor(Ink.R, Ink.G, Ink.B, Dark)).Padding(FMargin(38, 30))
			[ SNew(SBox).MaxDesiredHeight(900)[ SNew(SScrollBox) + SScrollBox::Slot()[ V ] ] ]
		];
	}
	void Go(int32 To, TFunction<void()> Fn) { First.Reset(); Page = To; Fn(); Refocus(); }

	void ShowMain()
	{
		First.Reset();
		TArray<TSharedRef<SWidget>> I;
		const bool bProgress = GI->Save->Seals != 0 || !GI->Save->Anchor.IsNone();
		if (!GI->LastError.IsEmpty()) I.Add(Label(GI->LastError, 13, FLinearColor(0.9f, 0.25f, 0.15f), false, 420.f));
		if (bProgress) I.Add(Btn(TEXT("Continuer"), [this]() { GI->Host(false); }));
		I.Add(Btn(TEXT("Nouvelle partie"), [this]() { Go(1, [this]() { ShowClasses(true); }); }));
		I.Add(Btn(TEXT("Rejoindre des amis"), [this]() { Go(2, [this]() { ShowJoin(); }); }));
		I.Add(Btn(TEXT("Personnage"), [this]() { Go(1, [this]() { ShowClasses(false); }); }));
		I.Add(Btn(TEXT("Difficulté"), [this]() { Go(3, [this]() { ShowDifficulty(); }); }));
		I.Add(Btn(TEXT("Réglages"), [this]() { Go(4, [this]() { ShowSettings(); }); }));
		I.Add(Btn(TEXT("Voir l'introduction"), [this]() { PC->OpenScreen(ESutureScreen::Cinematic); }));
		I.Add(Btn(TEXT("Quitter"), [this]() { UKismetSystemLibrary::QuitGame(PC.Get(), PC.Get(), EQuitPreference::Quit, false); }));
		Panel(TEXT("SUTURE"), TEXT("Des mondes avalés, recousus en un seul."), I, HAlign_Left, 0.55f);
		// Used by the automated captures to show a given page.
		int32 Want = 0;
		static bool bShown = false;
		if (!bShown && FParse::Value(FCommandLine::Get(), TEXT("SuturePage="), Want) && Want > 0)
		{
			bShown = true;
			Page = Want;
			if (Want == 1) ShowClasses(true); else if (Want == 2) ShowJoin(); else if (Want == 3) ShowDifficulty(); else if (Want == 4) ShowSettings(); else ShowControls();
		}
	}

	void ShowClasses(bool bStart)
	{
		First.Reset();
		TSharedRef<SVerticalBox> List = SNew(SVerticalBox);
		for (const FName Id : USutureData::Get(PC.Get())->ClassIds())
		{
			const FSutureClassRow* R = USutureData::Get(PC.Get())->Class(Id);
			const FSutureProfile* Pr = GI->Save->Profiles.Find(Id);
			List->AddSlot().AutoHeight()[ Btn(FString::Printf(TEXT("%s%s   niv. %d"), Id == GI->Save->LastClass ? TEXT("> ") : TEXT(""), *R->DisplayName, Pr ? Pr->Level() : 1), [this, Id, bStart]()
			{
				GI->Save->LastClass = Id;
				Go(1, [this, bStart]() { ShowClasses(bStart); });
			}, true, true) ];
		}
		const FSutureClassRow* R = USutureData::Get(PC.Get())->Class(GI->Save->LastClass);
		TSharedRef<SVerticalBox> Info = SNew(SVerticalBox);
		if (R)
		{
			auto Line = [&](const FString& S, const FLinearColor& C, int32 Sz = 13) { Info->AddSlot().AutoHeight().Padding(0, 3)[ Label(S, Sz, C, false, 440.f) ]; };
			Info->AddSlot().AutoHeight()[ Label(R->DisplayName, 26, R->Color, true) ];
			Line(R->Description, Bone, 14);
			Line(FString::Printf(TEXT("Vie %.0f    Endurance %.0f    Volonté %.0f"), R->Health, R->Stamina, R->Focus), Dim);
			Line(FString::Printf(TEXT("Puissance %.0f    Équilibre %.0f    Garde %.0f %%"), R->Power, R->Poise, R->Block * 100.f), Dim);
			for (const FName S : { R->SkillA, R->SkillB }) if (const FSutureAttackRow* A = USutureData::Get(PC.Get())->Attack(S)) Line(FString::Printf(TEXT("%s  -  %.0f volonté, %.0f s"), *A->DisplayName, A->Focus, A->Cooldown), A->Color * 0.6f + Bone * 0.4f);
			Info->AddSlot().AutoHeight().Padding(0, 16, 0, 3)[ Label(TEXT("Nom"), 12, Dim) ];
			Info->AddSlot().AutoHeight()[ SNew(SEditableTextBox).Font(Body(14)).Text(FText::FromString(GI->Save->PlayerName)).OnTextChanged_Lambda([this](const FText& T) { GI->Save->PlayerName = T.ToString().Left(20); }) ];
			Info->AddSlot().AutoHeight().Padding(0, 16, 0, 0)[ Btn(bStart ? TEXT("Commencer") : TEXT("Valider"), [this, bStart]() { GI->Store(); if (bStart) GI->Host(true); else Back(); }) ];
		}
		Panel(TEXT("CHOISIR UN RESCAPÉ"), TEXT("Chaque classe vient d'un univers différent et garde sa propre progression."),
			{ SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[ List ] + SHorizontalBox::Slot().AutoWidth().Padding(36, 0, 0, 0)[ SNew(SBox).WidthOverride(460)[ Info ] ] });
	}

	void ShowJoin()
	{
		First.Reset();
		TArray<TSharedRef<SWidget>> I;
		I.Add(Label(TEXT("Adresse IP de l'hôte"), 12, Dim));
		I.Add(SNew(SEditableTextBox).Font(Body(15)).Text(FText::FromString(GI->Save->LastAddress)).OnTextChanged_Lambda([this](const FText& T) { GI->Save->LastAddress = T.ToString().TrimStartAndEnd(); }));
		I.Add(Btn(TEXT("Rejoindre cette adresse"), [this]() { GI->Join(GI->Save->LastAddress); }));
		I.Add(Btn(TEXT("Chercher sur le réseau local"), [this]()
		{
			TWeakPtr<SSutureMenu> Weak = StaticCastSharedRef<SSutureMenu>(AsShared());
			Status = TEXT("Recherche...");
			GI->FindLanGames([Weak](const TArray<FSutureLanGame>& Found)
			{
				if (TSharedPtr<SSutureMenu> Self = Weak.Pin())
				{
					Self->Games = Found;
					Self->Status = Found.IsEmpty() ? TEXT("Aucune partie trouvée.") : TEXT("");
					if (Self->Page == 2) Self->Go(2, [Self]() { Self->ShowJoin(); });
				}
			});
			Go(2, [this]() { ShowJoin(); });
		}));
		for (const FSutureLanGame& G : Games) I.Add(Btn(FString::Printf(TEXT("%s  (%d/4)"), *G.Name, G.Players), [this, A = G.Address]() { GI->Join(A); }));
		if (!Status.IsEmpty()) I.Add(Label(Status, 13, Bone));
		I.Add(Btn(TEXT("Retour"), [this]() { Back(); }));
		Panel(TEXT("REJOINDRE"), TEXT("Par Internet, l'hôte doit ouvrir le port UDP 7777, ou bien tout le groupe utilise un VPN comme Tailscale."), I);
	}

	void ShowDifficulty()
	{
		First.Reset();
		FSutureDifficulty& D = GI->Save->Difficulty;
		TArray<TSharedRef<SWidget>> I;
		for (const FName Id : { FName("Facile"), FName("Normal"), FName("Dur") })
		{
			I.Add(Btn((D.Preset == Id ? TEXT("> ") : TEXT("")) + Id.ToString(), [this, Id]() { GI->SetPreset(Id); PushDifficulty(); const int32 At = Page; Go(At, [this]() { ShowDifficulty(); }); }));
		}
		I.Add(Slide(TEXT("Dégâts des ennemis"), 0.3f, 2.f, [this]() { return GI->Save->Difficulty.EnemyDamage; }, [this](float V) { GI->Save->Difficulty.EnemyDamage = V; PushDifficulty(); }, [](float V) { return FString::Printf(TEXT("%.0f %%"), V * 100.f); }));
		I.Add(Slide(TEXT("Vie des ennemis"), 0.3f, 2.f, [this]() { return GI->Save->Difficulty.EnemyHealth; }, [this](float V) { GI->Save->Difficulty.EnemyHealth = V; PushDifficulty(); }, [](float V) { return FString::Printf(TEXT("%.0f %%"), V * 100.f); }));
		I.Add(Slide(TEXT("Fenêtre de parade"), 0.08f, 0.45f, [this]() { return GI->Save->Difficulty.ParryWindow; }, [this](float V) { GI->Save->Difficulty.ParryWindow = V; PushDifficulty(); }, [](float V) { return FString::Printf(TEXT("%.0f ms"), V * 1000.f); }));
		I.Add(Btn(TEXT("Retour"), [this]() { GI->Store(); Back(); }));
		Panel(TEXT("DIFFICULTÉ"), TEXT("L'hôte décide pour tout le groupe. La vie, les dégâts et l'équilibre des ennemis suivent aussi le nombre de joueurs."), I);
	}
	void PushDifficulty() { if (PC.IsValid() && Screen == ESutureScreen::Pause) PC->ServerDifficulty(GI->Save->Difficulty); }

	void ShowSettings()
	{
		First.Reset();
		USutureSave* S = GI->Save;
		auto Percent = [](float V) { return FString::Printf(TEXT("%.0f %%"), V * 100.f); };
		TArray<TSharedRef<SWidget>> I;
		I.Add(Slide(TEXT("Volume général"), 0.f, 1.f, [S]() { return S->MasterVolume; }, [this, S](float V) { S->MasterVolume = V; GI->ApplySettings(); }, Percent));
		I.Add(Slide(TEXT("Musique"), 0.f, 1.f, [S]() { return S->MusicVolume; }, [S](float V) { S->MusicVolume = V; }, Percent));
		I.Add(Slide(TEXT("Sensibilité"), 0.2f, 3.f, [S]() { return S->Sensitivity; }, [S](float V) { S->Sensitivity = V; }, Percent));
		I.Add(Slide(TEXT("Qualité graphique"), 0.f, 3.f, [S]() { return float(S->Quality); }, [this, S](float V) { const int32 Q = FMath::RoundToInt(V); if (Q != S->Quality) { S->Quality = Q; GI->ApplySettings(); } },
			[](float V) { static const TCHAR* N[] = { TEXT("Basse"), TEXT("Moyenne"), TEXT("Haute"), TEXT("Épique") }; return FString(N[FMath::Clamp(FMath::RoundToInt(V), 0, 3)]); }));
		I.Add(Btn(S->bInvertY ? TEXT("Axe vertical : inversé") : TEXT("Axe vertical : normal"), [this, S]() { S->bInvertY = !S->bInvertY; const int32 At = Page; Go(At, [this]() { ShowSettings(); }); }));
		I.Add(Btn(TEXT("Retour"), [this]() { GI->Store(); Back(); }));
		Panel(TEXT("RÉGLAGES"), TEXT(""), I);
	}

	void ShowPause()
	{
		First.Reset();
		const bool bHost = PC->HasAuthority();
		TArray<TSharedRef<SWidget>> I;
		I.Add(Btn(TEXT("Reprendre"), [this]() { PC->CloseScreen(); }));
		I.Add(Btn(TEXT("Difficulté"), [this]() { Go(3, [this]() { ShowDifficulty(); }); }, bHost));
		I.Add(Btn(TEXT("Réglages"), [this]() { Go(4, [this]() { ShowSettings(); }); }));
		I.Add(Btn(TEXT("Commandes"), [this]() { Go(5, [this]() { ShowControls(); }); }));
		I.Add(Btn(TEXT("Menu principal"), [this]() { GI->BackToMenu(); }));
		Panel(TEXT("PAUSE"), TEXT("Le monde ne s'arrête pas."), I);
	}

	void ShowControls()
	{
		First.Reset();
		TArray<TSharedRef<SWidget>> I;
		const TCHAR* Rows[][3] = {
			{ TEXT("Se déplacer"), TEXT("ZQSD"), TEXT("Stick gauche") }, { TEXT("Attaque légère"), TEXT("Clic gauche"), TEXT("RB") },
			{ TEXT("Attaque lourde"), TEXT("R"), TEXT("RT") }, { TEXT("Garde et parade"), TEXT("Clic droit"), TEXT("LB") },
			{ TEXT("Esquive"), TEXT("Espace"), TEXT("B") }, { TEXT("Course"), TEXT("Maj"), TEXT("B maintenu") },
			{ TEXT("Compétences"), TEXT("A et C"), TEXT("LT et Y") }, { TEXT("Fiole de soin"), TEXT("F"), TEXT("X") },
			{ TEXT("Verrouiller"), TEXT("Tab ou clic molette"), TEXT("Stick droit") }, { TEXT("Interagir"), TEXT("E"), TEXT("A") } };
		for (const auto& R : Rows)
		{
			I.Add(SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(220)[ Label(R[0], 14, Bone) ] ]
				+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(220)[ Label(R[1], 14, Ember) ] ]
				+ SHorizontalBox::Slot().AutoWidth()[ Label(R[2], 14, Dim) ]);
		}
		I.Add(Btn(TEXT("Retour"), [this]() { Back(); }));
		Panel(TEXT("COMMANDES"), TEXT("Lever la garde juste avant un coup le pare et brise l'équilibre de l'ennemi."), I);
	}

	void ShowAnchor()
	{
		First.Reset();
		const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
		if (!PS) return;
		TWeakObjectPtr<const ASuturePlayerState> State = PS;
		TArray<TSharedRef<SWidget>> I;
		I.Add(SNew(STextBlock).Font(Body(15)).ColorAndOpacity(Bone).Text_Lambda([State]()
		{
			return State.IsValid() ? FText::FromString(FString::Printf(TEXT("Niveau %d     %d Éclats     prochain niveau : %d"), State->Profile.Level(), State->Profile.Shards, State->Profile.NextCost())) : FText();
		}));
		struct FStat { ESutureAttribute A; const TCHAR* Name; const TCHAR* Text; };
		for (const FStat& S : { FStat{ ESutureAttribute::Vitality, TEXT("Vitalité"), TEXT("+6 % de vie") }, FStat{ ESutureAttribute::Endurance, TEXT("Endurance"), TEXT("+3 % d'endurance") },
			FStat{ ESutureAttribute::Power, TEXT("Puissance"), TEXT("+5 % de dégâts") }, FStat{ ESutureAttribute::Will, TEXT("Volonté"), TEXT("+5 % de volonté") } })
		{
			TSharedPtr<SButton> B;
			I.Add(SAssignNew(B, SButton).ButtonStyle(&Button())
				.IsEnabled_Lambda([State]() { return State.IsValid() && State->Profile.Shards >= State->Profile.NextCost(); })
				.OnClicked_Lambda([this, A = S.A]() { PC->ServerLevelUp(A); return FReply::Handled(); })
				[ SNew(STextBlock).Font(Title(16)).ColorAndOpacity(Bone).Text_Lambda([State, S]()
				{
					if (!State.IsValid()) return FText();
					const FSutureProfile& P = State->Profile;
					const int32 V = S.A == ESutureAttribute::Vitality ? P.Vitality : S.A == ESutureAttribute::Endurance ? P.Endurance : S.A == ESutureAttribute::Power ? P.Power : P.Will;
					return FText::FromString(FString::Printf(TEXT("%s  %d     %s"), S.Name, V, S.Text));
				}) ]);
		}
		I.Add(Label(TEXT("Voyager"), 13, Dim));
		for (TActorIterator<ASutureAnchor> It(PC->GetWorld()); It; ++It)
		{
			if (!It->bLit || *It == PC->AtAnchor.Get()) continue;
			TWeakObjectPtr<ASutureAnchor> A = *It;
			I.Add(Btn(It->DisplayName, [this, A]() { if (A.IsValid()) PC->ServerTravel(A.Get()); PC->CloseScreen(); }));
		}
		I.Add(Btn(TEXT("Se lever"), [this]() { PC->CloseScreen(); }));
		Panel(PC->AtAnchor.IsValid() ? PC->AtAnchor->DisplayName : TEXT("ANCRE"), TEXT("Les fioles sont remplies. Les ennemis sont revenus."), I, HAlign_Left);
	}

	void ShowVictory()
	{
		First.Reset();
		TArray<TSharedRef<SWidget>> I;
		I.Add(Label(TEXT("Ouroth se défait, fil après fil. Au-dessus du Val, des ciels étrangers se séparent enfin.\n\nChaque Rescapé voit s'ouvrir une porte vers son propre monde. Aucun ne la franchit tout de suite."), 16, Bone, false, 620.f));
		I.Add(Btn(TEXT("Rester dans le Val"), [this]() { PC->CloseScreen(); }));
		I.Add(Btn(TEXT("Menu principal"), [this]() { GI->BackToMenu(); }));
		Panel(TEXT("LES MONDES SE DÉCOUSENT"), TEXT(""), I);
	}

	TWeakObjectPtr<ASuturePlayerController> PC;
	USutureGameInstance* GI = nullptr;
	ESutureScreen Screen = ESutureScreen::Main;
	TSharedPtr<SOverlay> Root;
	TSharedPtr<SWidget> First;
	TArray<FSutureLanGame> Games;
	FString Status;
	int32 Page = 0;
};

TSharedRef<SWidget> MakeSutureScreen(ASuturePlayerController* PC, ESutureScreen Screen)
{
	if (Screen == ESutureScreen::Cinematic) return SNew(SSutureIntro, PC);
	return SNew(SSutureMenu, PC, Screen);
}
