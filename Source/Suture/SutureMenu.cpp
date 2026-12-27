#include "SutureUI.h"
#include "SutureCinematic.h"
#include "SutureFx.h"
#include "SutureLife.h"
#include "SuturePlayer.h"
#include "SutureSettings.h"
#include "SutureSkin.h"
#include "SutureStage.h"
#include "SutureWidgets.h"
#include "SutureWorld.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/GameUserSettings.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Widgets/Input/SEditableTextBox.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/Layout/SDPIScaler.h"
#include "Widgets/Layout/SScrollBox.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/SOverlay.h"
#include "Widgets/Text/STextBlock.h"

using namespace SutureUI;

static const TCHAR* const GSutureVersion = TEXT("0.4");

// --- Introduction ----------------------------------------------------------

class SSutureIntro : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureIntro) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&, ASuturePlayerController* InPC) { PC = InPC; SetCanTick(true); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }
	// Clicks beside the buttons stop here, or the game view would capture the mouse.
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override { return FReply::Handled(); }
	virtual void Tick(const FGeometry&, const double, const float) override { Invalidate(EInvalidateWidgetReason::Paint); }

	virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& E) override
	{
		const FKey K = E.GetKey();
		if (K != EKeys::SpaceBar && K != EKeys::Escape && K != EKeys::Enter && K != EKeys::Gamepad_FaceButton_Bottom && K != EKeys::Gamepad_Special_Right) return FReply::Unhandled();
		if (PC.IsValid()) PC->OpenScreen(ESutureScreen::Main);
		return FReply::Handled();
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		FPen Pen{ Out, G, Layer };
		const FVector2f S = FVector2f(G.GetLocalSize());
		const ASutureCinematic* C = PC.IsValid() ? ASutureCinematic::Find(PC.Get()) : nullptr;
		const float H = S.Y * 0.115f;
		if (C) Pen.Box(0, 0, S.X, S.Y, FLinearColor(0, 0, 0, C->Fade()));
		Pen.Box(0, 0, S.X, H, FLinearColor::Black);
		Pen.Box(0, S.Y - H, S.X, H, FLinearColor::Black);
		const FSutureOptions& Op = USutureGameInstance::Get(PC.Get())->Save->Options;
		if (C && Op.bSubtitles)
		{
			TArray<FString> Lines;
			C->Subtitle().ParseIntoArray(Lines, TEXT("|"));
			const float Step = 29.f * Op.SubtitleScale;
			for (int32 i = 0; i < Lines.Num(); ++i) Pen.Text(Lines[i], S.X * 0.5f, S.Y - H * 0.5f + (i - Lines.Num() * 0.5f) * Step, Body(FMath::RoundToInt32(20 * Op.SubtitleScale), EFace::Medium), Bone.CopyWithNewOpacity(1.f - C->Fade() * 0.8f), 0.5f);
		}
		Pen.Rich(TEXT("{Accept}   passer"), S.X - 40.f, H * 0.5f, Body(13), Dim, 24.f, 1.f);
		return Pen.Layer;
	}

private:
	TWeakObjectPtr<ASuturePlayerController> PC;
};

// --- Loading ---------------------------------------------------------------

class SSutureLoading : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureLoading) {}
	SLATE_END_ARGS()
	void Construct(const FArguments&, const FString& InTip) { Tip = InTip; Picture = Logo(); }
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }
	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		FPen Pen{ Out, G, Layer };
		const FVector2f S = FVector2f(G.GetLocalSize());
		const float K = S.Y / 1080.f, T = float(FPlatformTime::Seconds() - Start);
		Pen.Box(0, 0, S.X, S.Y, FLinearColor(0.0045f, 0.004f, 0.006f));
		const float W = 860.f * K;
		Pen.Brush(Picture, (S.X - W) * 0.5f, S.Y * 0.27f, W, W * 448.f / 1536.f);
		// A needle draws its thread from left to right, stitch after stitch.
		const float L = 560.f * K, X = (S.X - L) * 0.5f, Y = S.Y * 0.66f, Head = FMath::Fmod(T * 0.42f, 1.25f);
		for (int32 i = 0; i < 28; ++i)
		{
			const float At = (i + 0.5f) / 28.f, A = FMath::Clamp((Head - At) * 9.f, 0.f, 1.f) * FMath::Clamp((1.25f - Head) * 6.f, 0.f, 1.f);
			Pen.Box(X + At * L - L * 0.012f, Y - 1.4f * K, L * 0.024f, 2.8f * K, FLinearColor(1.f, 0.46f, 0.12f, A));
			Pen.Box(X + At * L - L * 0.012f, Y - 1.4f * K, L * 0.024f, 1.f * K, FLinearColor(1.f, 0.82f, 0.5f, A * 0.7f));
		}
		if (Head < 1.f) Pen.Box(X + Head * L, Y - 1.2f * K, 34.f * K, 2.4f * K, FLinearColor(0.85f, 0.80f, 0.70f));
		const FSlateFontInfo F = Body(FMath::RoundToInt32(24.f * K), EFace::Medium);
		TArray<FString> Lines = Wrap(Tip, F, 1050.f * K);
		for (int32 i = 0; i < Lines.Num(); ++i) Pen.Text(Lines[i], S.X * 0.5f, S.Y * 0.74f + i * 38.f * K, F, Bone, 0.5f);
		return Pen.Layer;
	}

private:
	FString Tip;
	const FSlateBrush* Picture = nullptr;
	double Start = FPlatformTime::Seconds();
};

TSharedRef<SWidget> MakeSutureLoading(const USutureSave* Save)
{
	static const TCHAR* Tips[] = {
		TEXT("Levez la garde ({Guard}) au dernier moment : le coup est paré, et l'équilibre de l'ennemi se brise."),
		TEXT("Au début d'une esquive ({Dodge}), aucun coup ne vous touche."),
		TEXT("Une Ancre remplit vos fioles et ramène les ennemis. Vos Éclats y deviennent de la force."),
		TEXT("Les gens du Val savent des choses que les gardiens préfèrent taire. Parlez-leur."),
		TEXT("Vos coups rendent de la volonté. Elle nourrit vos compétences ({SkillA}, {SkillB})."),
		TEXT("Quand un allié tombe, tenez bon : il revient à la fin du combat."),
		TEXT("Chaque classe vient d'un autre monde et garde sa propre progression."),
		TEXT("Toutes les touches se changent dans Réglages, à la page Commandes."),
		TEXT("Le journal ({Journal}) rappelle ce que chacun attend de vous.") };
	FString Tip = Tips[FMath::RandHelper(UE_ARRAY_COUNT(Tips))];
	for (const FSutureCommand& C : FSutureKeys::Commands())
	{
		const FSutureBinding B = FSutureKeys::Get(Save, C.Id);
		Tip.ReplaceInline(*FString::Printf(TEXT("{%s}"), *C.Id.ToString()), *FSutureKeys::Name(FSutureInput::IsPad() ? B.Pad : B.Key));
	}
	return SNew(SSutureLoading, Tip);
}

// --- Menus -----------------------------------------------------------------

class SSutureMenu : public SCompoundWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureMenu) {}
	SLATE_END_ARGS()

	enum EPage { Root, Classes, JoinPage, Rules, Options, Controls, Credits, Ask, Look };

	void Construct(const FArguments&, ASuturePlayerController* InPC, ESutureScreen InScreen)
	{
		PC = InPC;
		Screen = InScreen;
		GI = USutureGameInstance::Get(InPC);
		SetCanTick(true);
		ChildSlot
		[
			// The pages need some room: on a small window, or with a large interface, they shrink to fit.
			SNew(SDPIScaler).DPIScale_Lambda([this]() { const FVector2D S = FVector2D(GetTickSpaceGeometry().GetLocalSize()); return S.X < 1.f ? 1.f : float(FMath::Min3(1.0, S.Y / 760.0, S.X / 1240.0)); })
			[
				SNew(SOverlay)
				+ SOverlay::Slot()[ SNew(SSuturePaint).Draw([this](FPen& Pen, const FVector2f& S) { Backdrop(Pen, S); }) ]
				+ SOverlay::Slot()[ SAssignNew(Body_, SBox) ]
				+ SOverlay::Slot()[ SNew(SSuturePaint).Draw([this](FPen& Pen, const FVector2f& S) { Hints(Pen, S); }) ]
			]
		];
		int32 Want = 0;
		static bool bShown = false;
		// Used by the automated captures to show a given page.
		if (Screen == ESutureScreen::Main && !bShown && FParse::Value(FCommandLine::Get(), TEXT("SuturePage="), Want) && Want > 0)
		{
			bShown = true;
			static const EPage Pages[] = { Root, Classes, JoinPage, Rules, Options, Controls };
			bStart = true;
			if (Want == 6) { bStart = false; Page = Classes; OpenLook(); }
			else Go(Pages[FMath::Clamp(Want, 0, 5)]);
		}
		else Go(Root);
	}
	virtual ~SSutureMenu() override { FSutureInput::Get()->StopListening(); }

	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual const FSlateBrush* GetFocusBrush() const override { return nullptr; }
	// Clicks beside the buttons stop here, or the game view would capture the mouse.
	virtual FReply OnMouseButtonDown(const FGeometry&, const FPointerEvent&) override { return Page == Look ? FReply::Handled().CaptureMouse(AsShared()) : FReply::Handled(); }
	virtual FReply OnMouseButtonUp(const FGeometry&, const FPointerEvent&) override { return HasMouseCapture() ? FReply::Handled().ReleaseMouseCapture() : FReply::Handled(); }
	virtual FReply OnMouseMove(const FGeometry&, const FPointerEvent& E) override
	{
		// The character turns with the hand.
		if (!HasMouseCapture() || Page != Look) return FReply::Unhandled();
		TurnLook(float(E.GetCursorDelta().X) * -0.45f);
		return FReply::Handled();
	}
	virtual FReply OnMouseWheel(const FGeometry&, const FPointerEvent& E) override { if (Page == Look) ZoomLook(E.GetWheelDelta() > 0.f ? FMath::Max(LookZoom, 1) : 0); return FReply::Handled(); }
	virtual FReply OnAnalogValueChanged(const FGeometry&, const FAnalogInputEvent& E) override
	{
		if (Page != Look || E.GetKey() != EKeys::Gamepad_RightX) return FReply::Unhandled();
		Stick = FMath::Abs(E.GetAnalogValue()) > 0.2f ? E.GetAnalogValue() : 0.f;
		return FReply::Handled();
	}
	virtual FReply OnKeyUp(const FGeometry&, const FKeyEvent& E) override
	{
		if (Page != Look || (E.GetKey() != EKeys::A && E.GetKey() != EKeys::E)) return FReply::Unhandled();
		(E.GetKey() == EKeys::A ? bTurnLeft : bTurnRight) = false;
		return FReply::Handled();
	}
	virtual FReply OnFocusReceived(const FGeometry&, const FFocusEvent& E) override
	{
		const TSharedPtr<SWidget> W = Aim.IsValid() ? Aim.Pin() : First.Pin();
		return W ? FReply::Handled().SetUserFocus(W.ToSharedRef(), EFocusCause::SetDirectly) : FReply::Unhandled();
	}
	virtual void OnFocusChanging(const FWeakWidgetPath& Old, const FWidgetPath& New, const FFocusEvent& E) override
	{
		SCompoundWidget::OnFocusChanging(Old, New, E);
		if (!New.IsValid()) return;
		const FStop* S = Stops.FindByPredicate([&](const FStop& Q) { return Q.W.Pin() == New.GetLastWidget(); });
		if (!S) return;
		Aim = New.GetLastWidget();
		// Away from the samples, the character wears what was kept.
		if (Page == Look && S->Col < 10) TryLook(-1);
	}

	virtual FReply OnPreviewMouseButtonDown(const FGeometry&, const FPointerEvent&) override { bByKeys = false; return FReply::Unhandled(); }
	virtual FReply OnPreviewKeyDown(const FGeometry&, const FKeyEvent& E) override
	{
		const FKey K = E.GetKey();
		bByKeys = true;
		if (Page == Options || Page == Controls)
		{
			const bool bLeft = K == EKeys::Gamepad_LeftShoulder || K == EKeys::PageUp, bRight = K == EKeys::Gamepad_RightShoulder || K == EKeys::PageDown;
			if (bLeft || bRight) { PlayUi(PC.Get(), TEXT("Tab")); SetTab((Tab + (bRight ? 1 : 4)) % 5); return FReply::Handled(); }
			if (K == EKeys::Gamepad_FaceButton_Top || K == EKeys::F5) { ResetTab(); return FReply::Handled(); }
		}
		if (Page == Look)
		{
			const bool bLeft = K == EKeys::Gamepad_LeftShoulder || K == EKeys::PageUp, bRight = K == EKeys::Gamepad_RightShoulder || K == EKeys::PageDown;
			if (bLeft || bRight) { ZoomLook((LookZoom + (bRight ? 1 : 2)) % 3); return FReply::Handled(); }
			if (K == EKeys::A) { bTurnLeft = true; return FReply::Handled(); }
			if (K == EKeys::E) { bTurnRight = true; return FReply::Handled(); }
			if ((K == EKeys::R || K == EKeys::Gamepad_FaceButton_Left) && !E.IsRepeat()) { RandomLook(); return FReply::Handled(); }
			if ((K == EKeys::F5 || K == EKeys::Gamepad_FaceButton_Top) && !E.IsRepeat()) { ResetLook(); return FReply::Handled(); }
		}
		return FReply::Unhandled();
	}
	virtual FReply OnKeyDown(const FGeometry&, const FKeyEvent& E) override
	{
		if (E.GetKey() == EKeys::Escape || E.GetKey() == EKeys::Gamepad_FaceButton_Right || E.GetKey() == EKeys::Gamepad_Special_Right)
		{
			PlayUi(PC.Get(), TEXT("Back"));
			// From the samples, the first step goes back to the parts.
			const FStop* S = Page == Look ? Stops.FindByPredicate([&](const FStop& Q) { return Q.W == Aim && Q.Col >= 10; }) : nullptr;
			if (const TSharedPtr<SWidget> Part = S ? PartRows[LookPart].Pin() : nullptr) return FReply::Handled().SetUserFocus(Part.ToSharedRef(), EFocusCause::SetDirectly);
			Back();
			return FReply::Handled();
		}
		return FReply::Unhandled();
	}

	/** Every page gives the order of its choices as lines and columns. */
	virtual FNavigationReply OnNavigation(const FGeometry&, const FNavigationEvent& E) override
	{
		const EUINavigation D = E.GetNavigationType();
		const TSharedPtr<SWidget> Now = FSlateApplication::Get().GetUserFocusedWidget(E.GetUserIndex());
		const FStop* From = Stops.FindByPredicate([&](const FStop& S) { return S.W.Pin() == Now; });
		if (D == EUINavigation::Next || D == EUINavigation::Previous) return FNavigationReply::Stop();
		if (!From) { const TSharedPtr<SWidget> F = First.Pin(); return F ? FNavigationReply::Explicit(F) : FNavigationReply::Stop(); }
		if (Page == Look && (D == EUINavigation::Left || D == EUINavigation::Right))
		{
			// Between the parts and their samples: to the part that is open, and to the sample that is kept.
			if (D == EUINavigation::Left && From->Col == 10) if (const TSharedPtr<SWidget> W = PartRows[LookPart].Pin()) return FNavigationReply::Explicit(W);
			if (D == EUINavigation::Right && From->Col < 10) if (const TSharedPtr<SWidget> W = Kept_.Pin()) return FNavigationReply::Explicit(W);
		}
		const FStop* Best = nullptr;
		float Score = MAX_flt;
		const bool bRows = D == EUINavigation::Up || D == EUINavigation::Down;
		const int32 Way = D == EUINavigation::Down || D == EUINavigation::Right ? 1 : -1;
		const float FromY = float(Now->GetCachedGeometry().GetAbsolutePosition().Y);
		for (int32 Turn = 0; Turn < 2 && !Best; ++Turn) for (const FStop& S : Stops)
		{
			const TSharedPtr<SWidget> W = S.W.Pin();
			if (!W || !W->IsEnabled() || &S == From) continue;
			const bool bSame = S.Col / 10 == From->Col / 10;
			float V;
			if (bRows)
			{
				if (!bSame || S.Row == From->Row) continue;
				// The second turn wraps around the column.
				const int32 Step = (S.Row - From->Row) * Way;
				if (Turn == 0 && Step < 0) continue;
				V = (Turn == 0 ? Step : Step + 1000) * 10.f + FMath::Abs(S.Col - From->Col);
			}
			else
			{
				if (Turn == 1 || (S.Col - From->Col) * Way <= 0) continue;
				V = bSame ? (S.Row == From->Row ? 0.f : 1e6f) + FMath::Abs(S.Col - From->Col) : 1e4f * FMath::Abs(S.Col / 10 - From->Col / 10) + FMath::Abs(float(W->GetCachedGeometry().GetAbsolutePosition().Y) - FromY);
				if (V >= 1e6f) continue;
			}
			if (V < Score) { Score = V; Best = &S; }
		}
		return Best ? FNavigationReply::Explicit(Best->W.Pin()) : FNavigationReply::Stop();
	}

	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override
	{
		SCompoundWidget::Tick(G, Now, Dt);
		// A slow frame does not swallow the entrance of the page.
		Age += FMath::Min(Dt, 0.05f);
		const float E = 1.f - FMath::Pow(1.f - FMath::Clamp(Age / 0.38f, 0.f, 1.f), 3.f);
		Body_->SetRenderOpacity(E);
		Body_->SetRenderTransform(FSlateRenderTransform(FVector2f((1.f - E) * -34.f, 0.f)));
		Dark = FMath::FInterpTo(Dark, 1.f, Dt, 7.f);
		if (Page == Look) if (const float Turn = Stick * -160.f + (bTurnLeft ? 130.f : 0.f) - (bTurnRight ? 130.f : 0.f); Turn != 0.f) TurnLook(Turn * FMath::Min(Dt, 0.05f));
		if (Trial > 0.f && (Trial -= Dt) <= 0.f) KeepWindow(false);
		// A command left waiting gives up by itself.
		if (!Waiting.IsNone() && (WaitFor -= Dt) <= 0.f) { FSutureInput::Get()->StopListening(); Waiting = NAME_None; Help = Usual(); }
		if (Told.Len() && (ToldFor -= Dt) <= 0.f) Told.Reset();
	}

private:
	struct FStop { TWeakPtr<SWidget> W; int32 Col; int32 Row; };

	// --- Pages -------------------------------------------------------------

	void Go(EPage To)
	{
		FSutureInput::Get()->StopListening();
		Waiting = NAME_None;
		if (Page == Root) if (const FStop* S = Stops.FindByPredicate([&](const FStop& Q) { return Q.W == Aim; })) RootRow = S->Row;
		Page = To;
		Age = 0.f;
		Help.Reset();
		Stops.Reset(); First.Reset(); Aim.Reset(); Row = 0;
		if (Screen == ESutureScreen::Main) { if (To == Classes || To == Look) ASutureStage::Show(PC.Get(), GI->Save->LastClass); else ASutureStage::Hide(PC.Get()); }
		LookDoor.Reset(); Kept_.Reset(); bTurnLeft = bTurnRight = false; Stick = 0.f;
		TSharedRef<SWidget> W = SNullWidget::NullWidget;
		switch (To)
		{
		case Classes: W = PageClasses(); break;
		case JoinPage: W = PageJoin(); break;
		case Rules: W = PageRules(); break;
		case Options: case Controls: Page = Options; if (To == Controls) Tab = 4; W = PageOptions(); break;
		case Credits: W = PageCredits(); break;
		case Ask: W = PageAsk(); break;
		case Look: W = PageLook(); break;
		default: W = Screen == ESutureScreen::Main ? PageMain() : Screen == ESutureScreen::Pause ? PagePause() : Screen == ESutureScreen::Anchor ? PageAnchor() : PageVictory(); break;
		}
		Body_->SetContent(W);
		// Coming back, the choice that was left is aimed at again.
		if (To == Root) if (const FStop* S = Stops.FindByPredicate([&](const FStop& Q) { return Q.Row == RootRow; })) First = S->W;
		Refocus();
	}
	void Refocus() { if (const TSharedPtr<SWidget> F = First.Pin()) FSlateApplication::Get().SetAllUserFocus(F, EFocusCause::SetDirectly); }
	/** Redraws the page and stays on the same line. */
	void Again()
	{
		int32 Col = -1, Line = -1;
		if (const FStop* S = Stops.FindByPredicate([&](const FStop& Q) { return Q.W == Aim; })) { Col = S->Col; Line = S->Row; }
		Go(Page);
		Age = 1.f;
		if (const FStop* S = Stops.FindByPredicate([&](const FStop& Q) { return Q.Col == Col && Q.Row == Line; })) if (const TSharedPtr<SWidget> W = S->W.Pin()) FSlateApplication::Get().SetAllUserFocus(W, EFocusCause::SetDirectly);
	}
	void Back()
	{
		if (Trial > 0.f) { KeepWindow(false); return; }
		if (Page == Look) { LeaveLook(false); return; }
		if (Page != Root) { if (Page != Ask) GI->Store(); Go(Page == Ask ? AskFrom : Root); return; }
		if (Screen != ESutureScreen::Main && PC.IsValid()) PC->CloseScreen();
	}
	void Question(const FString& Head, const FString& Text, const FString& Yes, TFunction<void()> Fn) { AskHead = Head; AskText = Text; AskYes = Yes; AskFn = Fn; AskFrom = Page; Go(Ask); }
	void Say(const FString& S, float For = 5.f) { Told = S; ToldFor = For; }

	template <typename T> TSharedRef<T> Stop(TSharedRef<T> W, int32 Col = 0, bool bSameRow = false)
	{
		if (!bSameRow) ++Row;
		Stops.Add({ TWeakPtr<SWidget>(W), Col, Row });
		if (!First.IsValid() && W->IsEnabled()) First = W;
		return W;
	}

	// --- Pieces ------------------------------------------------------------

	TSharedRef<SWidget> Btn(const FString& Label, TFunction<void()> Fn, int32 Icon = -1, TAttribute<bool> Enabled = true, int32 Col = 0, const FString& Note = FString(), int32 Size = 17, float Width = 340.f, const TCHAR* Sound = TEXT("Click"))
	{
		return Stop<SSutureButton>(SNew(SSutureButton).Label(Label).Note(Note.IsEmpty() ? TAttribute<FString>() : TAttribute<FString>(Note)).FontSize(Size).Icon(Icon).Width(Width).Height(Size * 2.35f).Enabled(Enabled).World(PC.Get()).Sound(Sound).OnPick(Fn), Col);
	}
	static TSharedRef<STextBlock> Words(const FString& S, const FSlateFontInfo& F, const FLinearColor& C, float Wrap_ = 0.f)
	{
		return SNew(STextBlock).Text(FText::FromString(S)).Font(F).ColorAndOpacity(C).WrapTextAt(Wrap_).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.85f));
	}
	/** Stitched line. It comes from the edge of the screen, or stays inside its panel. */
	static TSharedRef<SWidget> Seam(float W, bool bInside = false) { return SNew(SSuturePaint).Size(FVector2D(W, 14)).Draw([bInside](FPen& Pen, const FVector2f& S) { Pen.Ink(TEXT("M_UI_Seam"), bInside ? -S.X * 0.1f : -S.X, 0, bInside ? S.X * 1.2f : S.X * 2.f, S.Y, Gold); }); }
	static TSharedRef<SWidget> Gap(float H) { return SNew(SBox).HeightOverride(H); }
	TSharedRef<SWidget> Head(const FString& T, const FString& Sub = FString(), float Wrap_ = 560.f)
	{
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ Words(T, Title(33), FLinearColor(0.93f, 0.86f, 0.72f)) ]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 4)[ Seam(420.f) ];
		if (!Sub.IsEmpty()) V->AddSlot().AutoHeight().Padding(0, 0, 0, 10)[ Words(Sub, Body(14, EFace::Italic), Dim * 1.6f, Wrap_) ];
		return V;
	}
	/** Column on the left of the screen. */
	static TSharedRef<SWidget> Left(TSharedRef<SWidget> W, float X = 74.f) { return SNew(SBox).HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(FMargin(X, 30, 0, 50))[ W ]; }
	static TSharedRef<SVerticalBox> Column(const TArray<TSharedRef<SWidget>>& Items, float Space = 2.f)
	{
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
		for (const TSharedRef<SWidget>& I : Items) V->AddSlot().AutoHeight().Padding(0, Space)[ I ];
		return V;
	}
	/** Cloth panel with a seam. */
	static TSharedRef<SWidget> Cloth(TSharedRef<SWidget> W, const FMargin& Inside = FMargin(30, 26), const FLinearColor& Thread = Gold)
	{
		return SNew(SOverlay)
			+ SOverlay::Slot()[ SNew(SSuturePaint).Draw([Thread](FPen& Pen, const FVector2f& S) { Pen.Ink(TEXT("M_UI_Panel"), 0, 0, S.X, S.Y, Thread); }) ]
			+ SOverlay::Slot().Padding(Inside)[ W ];
	}
	/** Medallion with an icon. */
	static TSharedRef<SWidget> Medal(int32 Icon, float D, const FLinearColor& C, bool bLit = true)
	{
		TSharedRef<FInk> K = MakeShared<FInk>(TEXT("M_UI_Slot"));
		K->Set("Frame", float(Icon)); K->Set("Color", C.GetClamped(0.f, 1.f)); K->Set("Usable", bLit ? 1.f : 0.f);
		return SNew(SSuturePaint).Size(FVector2D(D, D)).Draw([K](FPen& Pen, const FVector2f& S) { Pen.Brush(K->Brush(Pen.Unit()), 0, (S.Y - S.X) * 0.5f, S.X, S.X, Gold); });
	}
	static const FEditableTextBoxStyle& Field()
	{
		static const FEditableTextBoxStyle S = []()
		{
			const FSlateRoundedBoxBrush Calm(FLinearColor(0.012f, 0.010f, 0.012f, 0.9f), 3.f, FLinearColor(0.40f, 0.33f, 0.22f, 0.7f), 1.f), Lit(FLinearColor(0.03f, 0.018f, 0.010f, 0.95f), 3.f, FLinearColor(1.f, 0.55f, 0.18f, 0.95f), 1.4f);
			FEditableTextBoxStyle T;
			T.SetBackgroundImageNormal(Calm).SetBackgroundImageHovered(Lit).SetBackgroundImageFocused(Lit).SetBackgroundImageReadOnly(Calm).SetPadding(FMargin(12, 6));
			FTextBlockStyle B; B.SetFont(Body(16, EFace::Medium)).SetColorAndOpacity(Bone); B.SetHighlightColor(FLinearColor(1.f, 0.5f, 0.15f, 0.5f));
			T.SetTextStyle(B).SetForegroundColor(Bone).SetFocusedForegroundColor(FLinearColor(1.f, 0.93f, 0.78f)).SetBackgroundColor(FLinearColor::White);
			return T;
		}();
		return S;
	}
	TSharedRef<SWidget> TextField(const FString& Value, TFunction<void(const FString&)> Fn, int32 Col, float W = 340.f)
	{
		TSharedPtr<SEditableTextBox> T;
		TSharedRef<SWidget> Out = SNew(SBox).WidthOverride(W)[ SAssignNew(T, SEditableTextBox).Style(&Field()).Text(FText::FromString(Value)).ClearKeyboardFocusOnCommit(false).OnTextChanged_Lambda([Fn](const FText& V) { Fn(V.ToString()); }) ];
		return Out;
	}
	TSharedRef<SWidget> Set(FSutureOption O, int32 Col = 0, float W = 700.f) { return Stop<SSutureOption>(SNew(SSutureOption).Option(O).Width(W).World(PC.Get()).OnAim([this](const FString& H) { Help = H; }), Col); }

	// --- Paint -------------------------------------------------------------

	void Backdrop(FPen& Pen, const FVector2f& S)
	{
		if (!Shade) Shade = MakeShared<FInk>(TEXT("M_UI_Shade"));
		const bool bMenu = Screen == ESutureScreen::Main;
		float Reach = 0.34f, Full = 0.f, Right = 0.f;
		if (Page == Classes) { Reach = 0.25f; Right = 0.31f; }
		else if (Page == Look) Reach = bMenu ? 0.42f : 0.22f;
		else if (Page == Options || Page == Controls) { Reach = 0.70f; Full = 0.30f; }
		else if (Page == Rules || Page == JoinPage || Page == Credits) { Reach = 0.62f; Full = 0.12f; }
		else if (Page == Ask) { Reach = 0.f; Full = 0.70f; }
		else if (Screen == ESutureScreen::Pause) { Reach = 0.30f; Full = 0.42f; }
		else if (Screen == ESutureScreen::Anchor) { Reach = 0.44f; Full = 0.f; }
		else if (Screen == ESutureScreen::Victory) { Reach = 0.f; Full = 0.62f; }
		const float K = 0.12f;
		ShadeNow[0] += (Reach - ShadeNow[0]) * K; ShadeNow[1] += (Full - ShadeNow[1]) * K; ShadeNow[2] += (Right - ShadeNow[2]) * K;
		Shade->Set("Reach", ShadeNow[0]); Shade->Set("Full", ShadeNow[1]); Shade->Set("Right", ShadeNow[2] < 0.01f ? 0.f : ShadeNow[2]);
		Pen.Brush(Shade->Brush(Pen.Unit()), 0, 0, S.X, S.Y, FLinearColor(Gold.R, Gold.G, Gold.B, bMenu ? 1.f : Dark));
	}

	void Hints(FPen& Pen, const FVector2f& S)
	{
		const float Y = S.Y - 27.f;
		FString H = Page == Root && Screen == ESutureScreen::Main ? TEXT("{Accept}  choisir") : TEXT("{Accept}  choisir        {Cancel}  retour");
		if (Page == Options) H = TEXT("{PageLeft} {PageRight}  page        {Change}  changer        {Reset}  valeurs d'origine        {Cancel}  retour");
		if (Page == Look) H = Stage() ? TEXT("{Accept}  choisir      {Turn}  tourner      {PageLeft} {PageRight}  vue      {Random}  au hasard      {Reset}  origine      {Cancel}  retour") : TEXT("{Accept}  choisir      {Turn}  tourner      {Random}  au hasard      {Reset}  origine      {Cancel}  retour");
		// On this page the line runs over the sunlit ground.
		Pen.Rich(H, 78.f, Y, Body(13, EFace::Medium), Page == Look ? Bone : Dim * 1.35f, 23.f);
		if (Screen == ESutureScreen::Main) Pen.Text(FString::Printf(TEXT("version %s"), GSutureVersion), S.X - 34.f, Y - 9.f, Body(12), Dim, 1.f);
		if (!Told.IsEmpty())
		{
			const float A = FMath::Clamp(ToldFor / 0.6f, 0.f, 1.f), W = Measure(Told, Body(16, EFace::Medium)) + 240.f;
			Pen.Ink(TEXT("M_UI_Brush"), (S.X - W) * 0.5f, S.Y - 108.f, W, 58.f, FLinearColor(0.03f, 0.013f, 0.004f, A));
			Pen.Text(Told, S.X * 0.5f, S.Y - 91.f, Body(16, EFace::Medium), FLinearColor(1.f, 0.76f, 0.46f, A), 0.5f);
		}
		if (Trial > 0.f)
		{
			Pen.Box(0, 0, S.X, S.Y, FLinearColor(0, 0, 0, 0.72f));
			const float W = 560.f, X = (S.X - W) * 0.5f, Q = S.Y * 0.5f - 90.f;
			Pen.Ink(TEXT("M_UI_Panel"), X, Q, W, 180.f, Gold);
			Pen.Text(TEXT("Garder cet affichage ?"), S.X * 0.5f, Q + 28.f, Title(23), Bone, 0.5f);
			Pen.Text(FString::Printf(TEXT("Sans réponse, l'ancien revient dans %d s."), FMath::CeilToInt32(Trial)), S.X * 0.5f, Q + 72.f, Body(16, EFace::Medium), Dim * 1.6f, 0.5f);
			Pen.Rich(TEXT("{Accept}  garder          {Cancel}  revenir"), S.X * 0.5f, Q + 132.f, Body(15, EFace::Medium), Bone, 28.f, 0.5f);
		}
	}

	// --- Main menu ---------------------------------------------------------

	bool HasGame() const { return GI->Save->Seals != 0 || !GI->Save->Anchor.IsNone(); }

	TSharedRef<SWidget> PageMain()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(SNew(SSuturePaint).Size(FVector2D(520, 152)).Draw([](FPen& Pen, const FVector2f& S) { Pen.Brush(Logo(), -44.f, -8.f, S.X + 40.f, (S.X + 40.f) * 448.f / 1536.f); }));
		I.Add(SNew(SBox).Padding(FMargin(6, 0, 0, 22))[ Words(TEXT("Des mondes avalés, recousus en un seul."), Body(17, EFace::Italic), Bone * 0.9f) ]);
		if (!GI->LastError.IsEmpty()) I.Add(SNew(SBox).Padding(FMargin(6, 0, 0, 10))[ Words(GI->LastError, Body(15, EFace::Medium), Alarm, 420.f) ]);
		if (HasGame())
		{
			const FSutureClassRow* R = USutureData::Get(PC.Get())->Class(GI->Save->LastClass);
			const FSutureProfile* P = GI->Save->Profiles.Find(GI->Save->LastClass);
			I.Add(Btn(TEXT("Continuer"), [this]() { PlayUi(PC.Get(), TEXT("Start")); GI->Host(false); }, IconOf("Fire"), true, 0, R ? FString::Printf(TEXT("%s, niv. %d"), *R->DisplayName, P ? P->Level() : 1) : FString(), 18, 400.f));
		}
		I.Add(Btn(TEXT("Nouvelle partie"), [this]() { bStart = true; Go(Classes); }, IconOf("Swords"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Rejoindre des amis"), [this]() { Go(JoinPage); }, IconOf("Party"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Personnage"), [this]() { bStart = false; Go(Classes); }, IconOf("TisseFaille"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Difficulté"), [this]() { Go(Rules); }, IconOf("Dur"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Réglages"), [this]() { Go(Options); }, IconOf("Knobs"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Voir l'introduction"), [this]() { PC->OpenScreen(ESutureScreen::Cinematic); }, IconOf("Film"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Crédits"), [this]() { Go(Credits); }, IconOf("Book"), true, 0, FString(), 18, 400.f));
		I.Add(Btn(TEXT("Quitter"), [this]() { UKismetSystemLibrary::QuitGame(PC.Get(), PC.Get(), EQuitPreference::Quit, false); }, IconOf("Exit"), true, 0, FString(), 18, 400.f));
		return Left(Column(I, 0.f));
	}

	TSharedRef<SWidget> PageCredits()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(TEXT("CRÉDITS")));
		auto Block = [&](const FString& A, const FString& B) { I.Add(Words(A, Title(16), FLinearColor(1.f, 0.72f, 0.40f))); I.Add(SNew(SBox).Padding(FMargin(0, 0, 0, 12))[ Words(B, Body(15), Bone, 640.f) ]); };
		Block(TEXT("Icônes"), TEXT("Lorc, Delapouite, Carl Olsen, DarkZaitzev et Sbed, game-icons.net, licence Creative Commons BY 3.0. Couleurs adaptées pour le jeu."));
		Block(TEXT("Polices"), TEXT("Cinzel, par Natanael Gama. Alegreya Sans, par Juan Pablo del Peral. SIL Open Font License."));
		Block(TEXT("Matières, rochers et plantes"), TEXT("Poly Haven et ambientCG, domaine public (CC0)."));
		Block(TEXT("Statues et corps de base"), TEXT("Statues numérisées : Three D Scans (threedscans.com). Corps de base : Blender, CC0."));
		Block(TEXT("Musiques, voix et bruitages"), TEXT("Créés avec ElevenLabs."));
		Block(TEXT("Moteur"), TEXT("Unreal Engine, Epic Games."));
		I.Add(Btn(TEXT("Retour"), [this]() { Back(); }, -1, true, 0, FString(), 17, 340.f, TEXT("Back")));
		return Left(Column(I));
	}

	TSharedRef<SWidget> PageAsk()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Words(AskHead, Title(24), FLinearColor(0.93f, 0.86f, 0.72f)));
		I.Add(Seam(420.f, true));
		I.Add(SNew(SBox).Padding(FMargin(0, 6, 0, 16))[ Words(AskText, Body(16, EFace::Medium), Bone, 480.f) ]);
		I.Add(Btn(TEXT("Annuler"), [this]() { Go(AskFrom); }, -1, true, 0, FString(), 17, 460.f, TEXT("Back")));
		I.Add(Btn(AskYes, [this]() { const TFunction<void()> Fn = AskFn; Fn(); }, -1, true, 0, FString(), 17, 460.f));
		return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)[ Cloth(Column(I), FMargin(36, 30)) ];
	}

	// --- Class -------------------------------------------------------------

	TSharedRef<SWidget> PageClasses()
	{
		const USutureData* Data = USutureData::Get(PC.Get());
		const FName Now = GI->Save->LastClass;
		TArray<TSharedRef<SWidget>> List;
		List.Add(Head(bStart ? TEXT("UN RESCAPÉ") : TEXT("PERSONNAGE"), TEXT("Chacun vient d'un autre monde et garde sa propre progression."), 330.f));
		TSharedPtr<SWidget> Mine;
		for (const FName Id : Data->ClassIds())
		{
			const FSutureClassRow* R = Data->Class(Id);
			const FSutureProfile* P = GI->Save->Profiles.Find(Id);
			TSharedRef<SSutureButton> B = Stop<SSutureButton>(SNew(SSutureButton).Label(R->DisplayName).Note(FString::Printf(TEXT("niv. %d"), P ? P->Level() : 1)).FontSize(15).Icon(IconOf(Id)).Width(300.f).Height(36.f).Accent(FMath::Lerp(R->Color.GetClamped(0.f, 1.f), Gold, 0.35f)).Selected(Id == Now).World(PC.Get()).Sound(TEXT("Tab"))
				.OnPick([this, Id]() { GI->Save->LastClass = Id; Again(); }));
			if (Id == Now) Mine = B;
			List.Add(B);
		}
		if (Mine) First = Mine;
		TSharedRef<SVerticalBox> Info = SNew(SVerticalBox);
		if (const FSutureClassRow* R = Data->Class(Now))
		{
			const FLinearColor C = R->Color.GetClamped(0.f, 1.f), Soft = FMath::Lerp(C, FLinearColor(0.95f, 0.88f, 0.74f), 0.45f);
			Info->AddSlot().AutoHeight()[ SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[ Medal(IconOf(Now), 62.f, C) ]
				+ SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center).Padding(14, 0, 0, 0)[ Words(R->DisplayName, Title(R->DisplayName.Len() > 14 ? 19 : 25), Soft) ] ];
			Info->AddSlot().AutoHeight().Padding(0, 8, 0, 10)[ Words(R->Description, Body(15, EFace::Medium), Bone, 356.f) ];
			// Each bar is compared with the best class.
			float Best[6] = { 1, 1, 1, 1, 1, 1 };
			auto Stats = [](const FSutureClassRow& Q, int32 i) { return i == 0 ? Q.Health : i == 1 ? Q.Stamina : i == 2 ? Q.Focus : i == 3 ? Q.Power : i == 4 ? Q.Poise : Q.Block * 100.f; };
			for (const FName Id : Data->ClassIds()) for (int32 i = 0; i < 6; ++i) Best[i] = FMath::Max(Best[i], Stats(*Data->Class(Id), i));
			static const TCHAR* Names[6] = { TEXT("Vie"), TEXT("Endurance"), TEXT("Volonté"), TEXT("Puissance"), TEXT("Équilibre"), TEXT("Garde") };
			for (int32 i = 0; i < 6; ++i)
			{
				const float V = Stats(*R, i), Part = V / Best[i];
				Info->AddSlot().AutoHeight()[ SNew(SSuturePaint).Size(FVector2D(356, 20)).Draw([this, V, Part, C, i](FPen& Pen, const FVector2f& S)
				{
					const float Grow = FMath::Clamp(Age * 3.f - i * 0.12f, 0.f, 1.f);
					Pen.Text(Names[i], 0, 0, Body(13, EFace::Medium), Dim * 1.7f);
					Pen.Box(96, 8, 206, 5, FLinearColor(0.06f, 0.05f, 0.045f));
					Pen.Box(96, 8, 206 * Part * Grow, 5, FMath::Lerp(C, Gold, 0.35f) * 0.9f);
					Pen.Box(96, 8, 206 * Part * Grow, 1.5f, FLinearColor(1, 1, 1, 0.25f));
					Pen.Text(FString::Printf(TEXT("%.0f"), V), S.X, 0, Body(13, EFace::Bold), Bone, 1.f);
				}) ];
			}
			Info->AddSlot().AutoHeight().Padding(0, 12, 0, 2)[ Words(TEXT("Voir ses attaques"), Body(13, EFace::Italic), Dim * 1.6f) ];
			auto Show = [&](const FString& Name, const FString& Note, int32 Icon, FName Attack) { Info->AddSlot().AutoHeight()[ Stop<SSutureButton>(SNew(SSutureButton).Label(Name).Note(Note).FontSize(14).Icon(Icon).Width(372.f).Height(34.f).Accent(FMath::Lerp(C, Gold, 0.35f)).World(PC.Get()).Sound(TEXT("Tick")).OnPick([this, Attack]() { if (ASutureStage* S = ASutureStage::Find(PC.Get())) S->Perform(Attack); }), 10) ]; };
			if (R->Light.Num()) Show(TEXT("Légère"), TEXT(""), IconOf("Light"), R->Light[0]);
			Show(TEXT("Lourde"), TEXT(""), IconOf("Heavy"), R->Heavy);
			for (const FName S : { R->SkillA, R->SkillB }) if (const FSutureAttackRow* A = Data->Attack(S)) Show(A->DisplayName, FString::Printf(TEXT("%.0f vol., %.0f s"), A->Focus, A->Cooldown), IconOf(S), S);
			TSharedRef<SWidget> Door = Btn(TEXT("Apparence"), [this]() { OpenLook(); }, IconOf("Thread"), true, 10, FString(), 15, 372.f);
			LookDoor = Door;
			Info->AddSlot().AutoHeight().Padding(0, 8, 0, 0)[ Door ];
			Info->AddSlot().AutoHeight().Padding(0, 10, 0, 4)[ Words(TEXT("Nom"), Body(13, EFace::Italic), Dim * 1.6f) ];
			Info->AddSlot().AutoHeight()[ TextField(GI->Save->PlayerName, [this](const FString& S) { GI->Save->PlayerName = S.Left(20); }, 10, 356.f) ];
			Info->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[ Btn(bStart ? TEXT("Commencer") : TEXT("Valider"), [this]()
			{
				GI->Store();
				if (!bStart) { Back(); return; }
				auto Begin = [this]() { PlayUi(PC.Get(), TEXT("Start")); GI->Host(true); };
				if (HasGame()) Question(TEXT("Nouvelle partie"), TEXT("Le monde repart de zéro : sceaux, quêtes et Ancres. Les personnages gardent leur niveau et leurs Éclats."), TEXT("Effacer et commencer"), Begin);
				else Begin();
			}, IconOf("Fire"), true, 10, FString(), 19, 372.f) ];
		}
		return SNew(SOverlay)
			+ SOverlay::Slot().HAlign(HAlign_Left).VAlign(VAlign_Center).Padding(FMargin(58, 20, 0, 50))[ Column(List, 1.f) ]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0, 20, 46, 50))[ SNew(SBox).WidthOverride(376.f)[ Info ] ];
	}

	// --- Appearance --------------------------------------------------------

	FName LookClass() const
	{
		const ASuturePlayerState* PS = Screen == ESutureScreen::Main ? nullptr : PC->GetPlayerState<ASuturePlayerState>();
		return PS ? PS->Profile.Class : GI->Save->LastClass;
	}
	/** Opens the page. The way back leads where it was opened. */
	void OpenLook()
	{
		LookFrom = Page;
		Worn = Draft = GI->GetSkin(LookClass());
		LookPart = 0; LookTry = -1; LookZoom = 0;
		while (LookPart < 7 && !SutureSkins::Has(LookClass(), ESutureSkinPart(LookPart))) ++LookPart;
		Go(Look);
		if (ASutureStage* S = Stage()) S->Study(true);
		else if (const ASuturePlayer* P = Screen == ESutureScreen::Main ? nullptr : PC->Body())
		{
			// In play the camera comes round to the face.
			OldEye = PC->GetControlRotation();
			PC->SetControlRotation(FRotator(-6.f, P->GetActorRotation().Yaw + 155.f, 0.f));
		}
		FString Lacks;
		for (int32 i = 0; i < 8; ++i) if (!SutureSkins::Has(LookClass(), ESutureSkinPart(i))) Lacks += TEXT(" ") + SutureSkins::PartName(ESutureSkinPart(i));
		UE_LOG(LogSuture, Display, TEXT("[LOOK] open %s %s lacks:%s"), *LookClass().ToString(), *Draft.ToString(), *Lacks);
	}
	void LeaveLook(bool bKeep)
	{
		if (bKeep) GI->SetSkin(LookClass(), Draft);
		UE_LOG(LogSuture, Display, TEXT("[LOOK] %s %s"), bKeep ? TEXT("keep") : TEXT("cancel"), *GI->GetSkin(LookClass()).ToString());
		const bool bLost = !bKeep && Draft != Worn;
		if (!bKeep) Draft = Worn;
		LookTry = -1;
		Dress(Draft);
		if (ASutureStage* S = Stage()) S->Study(false);
		else if (Screen != ESutureScreen::Main) PC->SetControlRotation(OldEye);
		Go(LookFrom);
		if (LookDoor.IsValid()) { First = LookDoor; Refocus(); }
		if (bKeep) Say(TEXT("Apparence gardée."), 2.5f); else if (bLost) Say(TEXT("Changements abandonnés."), 2.5f);
	}
	ASutureStage* Stage() const { return Screen == ESutureScreen::Main ? ASutureStage::Find(PC.Get()) : nullptr; }
	void Dress(const FSutureSkin& S)
	{
		if (ASutureStage* T = Stage()) T->Preview(S);
		else if (ASuturePlayer* P = Screen == ESutureScreen::Main ? nullptr : PC->Body()) P->PreviewSkin(S);
	}
	/** The character tries a sample. -1: what was chosen. */
	void TryLook(int32 Choice)
	{
		if (Choice == LookTry) return;
		LookTry = Choice;
		FSutureSkin S = Draft;
		if (Choice >= 0) SutureSkins::Value(S, ESutureSkinPart(LookPart)) = uint8(Choice);
		Dress(S);
	}
	void PickLook(int32 Choice)
	{
		SutureSkins::Value(Draft, ESutureSkinPart(LookPart)) = uint8(Choice);
		LookTry = -1;
		TryLook(Choice);
		FindKept();
		PlayUi(PC.Get(), TEXT("Bind"));
		UE_LOG(LogSuture, Display, TEXT("[LOOK] pick %s"), *Draft.ToString());
	}
	void WholeLook(const FSutureSkin& S, const TCHAR* What)
	{
		Draft = S;
		LookTry = -1;
		Dress(Draft);
		FindKept();
		UE_LOG(LogSuture, Display, TEXT("[LOOK] %s %s"), What, *Draft.ToString());
	}
	void RandomLook() { PlayUi(PC.Get(), TEXT("Bind")); WholeLook(SutureSkins::Random(LookClass()), TEXT("random")); }
	void ResetLook() { PlayUi(PC.Get(), TEXT("Bind")); WholeLook(FSutureSkin(), TEXT("origin")); }
	void TurnLook(float Degrees)
	{
		if (ASutureStage* S = Stage()) S->Turn(Degrees);
		else if (Screen != ESutureScreen::Main) PC->SetControlRotation(PC->GetControlRotation() + FRotator(0.f, Degrees, 0.f));
	}
	void ZoomLook(int32 To)
	{
		ASutureStage* S = Stage();
		if (!S || To == LookZoom) return;
		// The weapon hangs on the side of the panel: this quarter of a turn brings it forward.
		if (To == 2) S->Turn(-60.f); else if (LookZoom == 2) S->Turn(60.f);
		LookZoom = To;
		S->Zoom(To);
		PlayUi(PC.Get(), TEXT("Tab"));
		UE_LOG(LogSuture, Display, TEXT("[LOOK] view %d"), To);
	}

	static EStuff StuffOf(int32 Part) { static const EStuff All[] = { EStuff::Metal, EStuff::Metal, EStuff::Cloth, EStuff::Cloth, EStuff::Leather, EStuff::Glow, EStuff::Emblem, EStuff::Wear }; return All[FMath::Clamp(Part, 0, 7)]; }
	struct FTile { EStuff Stuff; int32 Cell; FLinearColor Dye; };
	/** Picture of one choice. */
	FTile TileOf(int32 Part, int32 Choice) const
	{
		const ESutureSkinPart P = ESutureSkinPart(Part);
		const TArray<FSutureSkinOption>& L = SutureSkins::Options(P);
		FTile T{ StuffOf(Part), Choice, Choice == 0 ? SutureSkins::Original(LookClass(), P) : L.IsValidIndex(Choice) ? L[Choice].Swatch : FLinearColor::Gray };
		if (T.Stuff == EStuff::Emblem) { T.Cell = Choice - 1; if (Choice == 0) T.Stuff = EStuff::None; }
		if (T.Stuff == EStuff::Wear)
		{
			static const int32 Steps[] = { 1, 0, 2, 3 };
			static const FLinearColor Tints[] = { FLinearColor(0.42f, 0.41f, 0.40f), FLinearColor(0.58f, 0.58f, 0.60f), FLinearColor(0.34f, 0.31f, 0.28f), FLinearColor(0.27f, 0.17f, 0.11f) };
			T.Cell = Steps[FMath::Clamp(Choice, 0, 3)]; T.Dye = Tints[FMath::Clamp(Choice, 0, 3)];
		}
		return T;
	}
	int32 Chosen(int32 Part) const { FSutureSkin S = Draft; return SutureSkins::Value(S, ESutureSkinPart(Part)); }
	FString NameOf(int32 Part, int32 Choice) const { const TArray<FSutureSkinOption>& L = SutureSkins::Options(ESutureSkinPart(Part)); return L.IsValidIndex(Choice) ? L[Choice].Name : FString(); }
	void FindKept() { const int32 C = Chosen(LookPart); Kept_.Reset(); for (const FStop& S : Stops) if (S.Col >= 10 && (S.Row - 100) * 5 + S.Col - 10 == C) Kept_ = S.W; }

	void SetPart(int32 Part)
	{
		if (Part == LookPart) return;
		LookPart = Part;
		FillShelf();
	}
	/** Samples of the part that is open. */
	void FillShelf()
	{
		Stops.RemoveAll([](const FStop& S) { return S.Col >= 10; });
		const float Size = 58.f;
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ Words(SutureSkins::PartName(ESutureSkinPart(LookPart)), Title(18), FLinearColor(1.f, 0.72f, 0.40f)) ]
			+ SVerticalBox::Slot().AutoHeight()[ SNew(STextBlock).Font(Body(16, EFace::Medium)).ColorAndOpacity(Bone).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.85f)).Text_Lambda([this]() { return FText::FromString(NameOf(LookPart, LookTry >= 0 ? LookTry : Chosen(LookPart))); }) ]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[ Seam(Size * 5.f, true) ];
		const int32 N = SutureSkins::Options(ESutureSkinPart(LookPart)).Num();
		TSharedPtr<SHorizontalBox> Line;
		for (int32 i = 0; i < N; ++i)
		{
			if (i % 5 == 0) V->AddSlot().AutoHeight()[ SAssignNew(Line, SHorizontalBox) ];
			const FTile T = TileOf(LookPart, i);
			TSharedRef<SSutureSample> W = SNew(SSutureSample).Name(NameOf(LookPart, i)).Stuff(T.Stuff).Cell(T.Cell).Dye(T.Dye).Origin(i == 0).Size(Size).World(PC.Get())
				.Selected_Lambda([this, i, Part = LookPart]() { return Chosen(Part) == i; }).OnAim([this, i]() { TryLook(i); }).OnPick([this, i]() { PickLook(i); });
			Stops.Add({ TWeakPtr<SWidget>(W), 10 + i % 5, 100 + i / 5 });
			Line->AddSlot().AutoWidth()[ W ];
		}
		Shelf->SetContent(V);
		FindKept();
	}

	TSharedRef<SWidget> PageLook()
	{
		const FName Class = LookClass();
		const FSutureClassRow* R = USutureData::Get(PC.Get())->Class(Class);
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(TEXT("APPARENCE"), R ? FString::Printf(TEXT("%s. Chaque Rescapé garde sa propre tenue."), *R->DisplayName) : FString(), 350.f));
		for (int32 i = 0; i < int32(ESutureSkinPart::Num); ++i)
		{
			const bool bHas = SutureSkins::Has(Class, ESutureSkinPart(i));
			TSharedRef<SSutureButton> B = Stop<SSutureButton>(SNew(SSutureButton).Label(SutureSkins::PartName(ESutureSkinPart(i))).Note_Lambda([this, i, bHas]() { return bHas ? NameOf(i, Chosen(i)) : FString(TEXT("absent")); })
				.FontSize(14).Width(372.f).Height(37.f).Enabled(bHas).Selected_Lambda([this, i]() { return LookPart == i; }).World(PC.Get()).Sound(TEXT("Tab")).MouseAims(false).OnAim([this, i]() { SetPart(i); })
				.OnPick([this, i]() { SetPart(i); if (bByKeys) if (const TSharedPtr<SWidget> W = Kept_.Pin()) FSlateApplication::Get().SetAllUserFocus(W, EFocusCause::Navigation); })
				.Mark([this, i, bHas](FPen& Pen, float X, float Y, float D) { if (!bHas) return; const FTile T = TileOf(i, Chosen(i)); Pen.Sample(T.Stuff, T.Cell, X, Y, D, T.Dye); if (T.Stuff == EStuff::None) Pen.Icon(IconOf("Thread"), X + 3.f, Y + 3.f, D - 6.f, Bone * 0.8f); }));
			PartRows[i] = B;
			I.Add(B);
		}
		I.Add(Gap(12.f));
		I.Add(Btn(TEXT("Au hasard"), [this]() { RandomLook(); }, IconOf("Compass"), true, 0, FString(), 15, 372.f, TEXT("Tick")));
		I.Add(Btn(TEXT("Origine"), [this]() { ResetLook(); }, IconOf("Relic"), true, 0, FString(), 15, 372.f, TEXT("Tick")));
		I.Add(Btn(TEXT("Valider"), [this]() { LeaveLook(true); }, IconOf("Fire"), true, 0, FString(), 15, 372.f));
		I.Add(Btn(TEXT("Retour"), [this]() { LeaveLook(false); }, IconOf("Exit"), true, 0, FString(), 15, 372.f, TEXT("Back")));
		First = PartRows[LookPart];
		// In play the character stands in the middle: the samples go to the other side.
		const bool bMenu = Screen == ESutureScreen::Main;
		TSharedRef<SWidget> Page_ = SNew(SBox).HAlign(bMenu ? HAlign_Left : HAlign_Fill).VAlign(VAlign_Center).Padding(FMargin(58, 20, bMenu ? 0 : 58, 50))
		[
			SNew(SHorizontalBox)
			+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(372.f)[ Column(I, 0.f) ] ]
			+ SHorizontalBox::Slot().FillWidth(1.f).HAlign(bMenu ? HAlign_Left : HAlign_Right).VAlign(VAlign_Top).Padding(18, 92, 0, 0)[ Cloth(SAssignNew(Shelf, SBox).WidthOverride(290.f).HeightOverride(316.f), FMargin(22, 20)) ]
		];
		FillShelf();
		return Page_;
	}

	// --- Join --------------------------------------------------------------

	TSharedRef<SWidget> PageJoin()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(TEXT("REJOINDRE"), TEXT("Par Internet, l'hôte ouvre le port UDP 7777, ou bien tout le groupe utilise un VPN comme Tailscale."), 520.f));
		I.Add(Words(TEXT("Adresse IP de l'hôte"), Body(14, EFace::Medium), Dim * 1.6f));
		I.Add(TextField(GI->Save->LastAddress, [this](const FString& S) { GI->Save->LastAddress = S.TrimStartAndEnd(); }, 0, 420.f));
		I.Add(Gap(8.f));
		I.Add(Btn(TEXT("Rejoindre cette adresse"), [this]() { PlayUi(PC.Get(), TEXT("Start")); Say(TEXT("Connexion..."), 12.f); GI->Join(GI->Save->LastAddress); }, IconOf("Party"), true, 0, FString(), 17, 420.f));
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
					if (Self->Page == JoinPage) Self->Again();
				}
			});
			Again();
		}, IconOf("Compass"), true, 0, FString(), 17, 420.f));
		for (const FSutureLanGame& G : Games) I.Add(Btn(G.Name, [this, A = G.Address]() { PlayUi(PC.Get(), TEXT("Start")); GI->Join(A); }, IconOf("Fire"), true, 0, FString::Printf(TEXT("%d / 4"), G.Players), 17, 420.f));
		if (!Status.IsEmpty()) I.Add(SNew(SBox).Padding(FMargin(18, 6))[ Words(Status, Body(15, EFace::Italic), Bone) ]);
		I.Add(Btn(TEXT("Retour"), [this]() { Back(); }, -1, true, 0, FString(), 17, 420.f, TEXT("Back")));
		return Left(Column(I));
	}

	// --- Difficulty --------------------------------------------------------

	void PushRules() { if (PC.IsValid() && Screen == ESutureScreen::Pause) PC->ServerDifficulty(GI->Save->Difficulty); }

	TSharedRef<SWidget> PageRules()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(TEXT("DIFFICULTÉ"), TEXT("L'hôte décide pour tout le groupe. Chaque réglage reste libre après le choix d'un niveau."), 640.f));
		struct FLevel { FName Id; const TCHAR* Text; };
		for (const FLevel& L : { FLevel{ "Facile", TEXT("pour suivre l'histoire") }, FLevel{ "Normal", TEXT("exigeant, sans être cruel") }, FLevel{ "Dur", TEXT("comme le monde a été pensé") } })
		{
			I.Add(Stop<SSutureButton>(SNew(SSutureButton).Label(L.Id.ToString()).Note(FString(L.Text)).FontSize(18).Icon(IconOf(L.Id)).Width(700.f).Height(44.f).World(PC.Get()).Selected_Lambda([this, Id = L.Id]() { return GI->Save->Difficulty.Preset == Id; }).OnPick([this, Id = L.Id]() { GI->SetPreset(Id); PushRules(); })));
		}
		I.Add(Gap(10.f));
		auto Percent = [](float V) { return FString::Printf(TEXT("%.0f %%"), V * 100.f); };
		auto Slide = [&](const TCHAR* Name, float FSutureDifficulty::* Field_, float Min, float Max, float Step, TFunction<FString(float)> Show)
		{
			FSutureOption O;
			O.Name = Name; O.Min = Min; O.Max = Max; O.Step = Step; O.Show = Show;
			O.Get = [this, Field_]() { return GI->Save->Difficulty.*Field_; };
			O.Set = [this, Field_](float V) { GI->Save->Difficulty.*Field_ = V; PushRules(); };
			I.Add(Set(O));
		};
		Slide(TEXT("Dégâts des ennemis"), &FSutureDifficulty::EnemyDamage, 0.3f, 2.f, 0.05f, Percent);
		Slide(TEXT("Vie des ennemis"), &FSutureDifficulty::EnemyHealth, 0.3f, 2.f, 0.05f, Percent);
		Slide(TEXT("Fenêtre de parade"), &FSutureDifficulty::ParryWindow, 0.08f, 0.45f, 0.01f, [](float V) { return FString::Printf(TEXT("%.0f ms"), V * 1000.f); });
		Slide(TEXT("Vie ajoutée par joueur"), &FSutureDifficulty::HealthPerPlayer, 0.f, 1.2f, 0.05f, Percent);
		Slide(TEXT("Dégâts ajoutés par joueur"), &FSutureDifficulty::DamagePerPlayer, 0.f, 0.3f, 0.01f, Percent);
		I.Add(Gap(6.f));
		I.Add(Btn(TEXT("Retour"), [this]() { Back(); }, -1, true, 0, FString(), 17, 340.f, TEXT("Back")));
		return Left(Column(I, 1.f));
	}

	// --- Settings ----------------------------------------------------------

	void SetTab(int32 To) { Tab = To; Go(Options); Age = 0.12f; }
	void Changed() { GI->ApplyLook(); GI->ApplySound(); }

	FSutureOption Slider(const TCHAR* Name, float FSutureOptions::* F, float Min, float Max, float Step, const TCHAR* Text, TFunction<FString(float)> Show = nullptr)
	{
		FSutureOption O;
		O.Name = Name; O.Help = Text; O.Min = Min; O.Max = Max; O.Step = Step; O.Show = Show;
		O.Get = [this, F]() { return GI->Save->Options.*F; };
		O.Set = [this, F](float V) { GI->Save->Options.*F = V; Changed(); };
		return O;
	}
	FSutureOption Switch(const TCHAR* Name, bool FSutureOptions::* F, const TCHAR* Text)
	{
		FSutureOption O;
		O.Name = Name; O.Help = Text; O.Choices = { TEXT("Non"), TEXT("Oui") };
		O.Get = [this, F]() { return GI->Save->Options.*F ? 1.f : 0.f; };
		O.Set = [this, F](float V) { GI->Save->Options.*F = V > 0.5f; Changed(); };
		return O;
	}
	static FSutureOption Choice(const TCHAR* Name, const TArray<FString>& Names, const TCHAR* Text, TFunction<float()> Get, TFunction<void(float)> Set)
	{
		FSutureOption O;
		O.Name = Name; O.Help = Text; O.Choices = Names; O.Get = Get; O.Set = Set;
		return O;
	}

	TSharedRef<SWidget> PageOptions()
	{
		static const TCHAR* Names[5] = { TEXT("Affichage"), TEXT("Son"), TEXT("Jeu"), TEXT("Interface"), TEXT("Commandes") };
		static const FName Icons[5] = { "Screen", "Sound", "Game", "Eye", "Keys" };
		TSharedRef<SHorizontalBox> Tabs = SNew(SHorizontalBox);
		for (int32 i = 0; i < 5; ++i)
		{
			TSharedRef<SSutureButton> B = SNew(SSutureButton).Label(FString(Names[i])).FontSize(15).Icon(IconOf(Icons[i])).Width(158.f).Height(38.f).World(PC.Get()).Sound(TEXT("Tab")).Selected(i == Tab).OnPick([this, i]() { SetTab(i); });
			Stop<SSutureButton>(B, i, i > 0);
			Tabs->AddSlot().AutoWidth()[ B ];
		}
		First.Reset();
		TArray<TSharedRef<SWidget>> I;
		auto Part = [&](const TCHAR* S) { I.Add(SNew(SBox).Padding(FMargin(6, I.Num() ? 12 : 0, 0, 0))[ Words(S, Title(15), FLinearColor(1.f, 0.72f, 0.40f)) ]); };
		switch (Tab) { case 0: TabPicture(I, Part); break; case 1: TabSound(I, Part); break; case 2: TabGame(I, Part); break; case 3: TabInterface(I, Part); break; default: TabKeys(I, Part); break; }
		return SNew(SBox).Padding(FMargin(70, 34, 60, 62))
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight()[ Words(TEXT("RÉGLAGES"), Title(30), FLinearColor(0.93f, 0.86f, 0.72f)) ]
			+ SVerticalBox::Slot().AutoHeight().Padding(-14, 6, 0, 0)[ Tabs ]
			+ SVerticalBox::Slot().AutoHeight().Padding(0, 0, 0, 6)[ Seam(860.f) ]
			+ SVerticalBox::Slot().FillHeight(1.f)
			[
				SNew(SHorizontalBox)
				+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(760.f)[ SAssignNew(Scroll, SScrollBox).ScrollBarThickness(FVector2D(4, 4)).ScrollWhenFocusChanges(EScrollWhenFocusChanges::AnimatedScroll).NavigationScrollPadding(60.f) + SScrollBox::Slot()[ Column(I, 0.f) ] ] ]
				+ SHorizontalBox::Slot().FillWidth(1.f).Padding(44, 8, 0, 0)
				[
					SNew(STextBlock).Font(Body(16, EFace::Italic)).ColorAndOpacity(Bone).AutoWrapText(true).ShadowOffset(FVector2D(1, 1)).ShadowColorAndOpacity(FLinearColor(0, 0, 0, 0.9f)).Text_Lambda([this]() { return FText::FromString(Help); })
				]
			]
		];
	}

	static int32 FindMode(const TArray<FIntPoint>& L, const FIntPoint& P) { const int32 i = L.IndexOfByKey(P); return FMath::Max(0, i); }

	void TabPicture(TArray<TSharedRef<SWidget>>& I, TFunctionRef<void(const TCHAR*)> Part)
	{
		UGameUserSettings* U = GEngine->GetGameUserSettings();
		Part(TEXT("Fenêtre"));
		WantMode = U->GetFullscreenMode() == EWindowMode::Fullscreen ? 0 : U->GetFullscreenMode() == EWindowMode::WindowedFullscreen ? 1 : 2;
		Modes.Reset();
		UKismetSystemLibrary::GetSupportedFullscreenResolutions(Modes);
		Modes.RemoveAll([](const FIntPoint& P) { return P.Y < 720 || P.X < 1024; });
		WantSize = U->GetScreenResolution();
		Modes.AddUnique(WantSize);
		Modes.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; });
		TArray<FString> Sizes;
		for (const FIntPoint& P : Modes) Sizes.Add(FString::Printf(TEXT("%d x %d"), P.X, P.Y));
		I.Add(Set(Choice(TEXT("Mode"), { TEXT("Plein écran"), TEXT("Plein écran sans bord"), TEXT("Fenêtre") }, TEXT("Sans bord, le jeu garde la définition du bureau et laisse passer vite d'une fenêtre à l'autre."), [this]() { return float(WantMode); }, [this](float V) { WantMode = int32(V); })));
		FSutureOption Size = Choice(TEXT("Définition"), Sizes, TEXT("Nombre de points de l'image. Utilisée en plein écran et en fenêtre."), [this]() { return float(FindMode(Modes, WantSize)); }, [this](float V) { WantSize = Modes[FMath::Clamp(int32(V), 0, Modes.Num() - 1)]; });
		Size.Enabled = TAttribute<bool>::CreateLambda([this]() { return WantMode != 1; });
		I.Add(Set(Size));
		I.Add(Btn(TEXT("Appliquer à la fenêtre"), [this]() { TryWindow(); }, -1, TAttribute<bool>::CreateLambda([this]() { return WindowChanged(); }), 0, FString(), 15, 340.f));
		Part(TEXT("Fluidité"));
		static const int32 Limits[] = { 0, 30, 60, 75, 90, 120, 144, 165, 240 };
		TArray<FString> LimitNames = { TEXT("Aucune") };
		for (int32 i = 1; i < int32(UE_ARRAY_COUNT(Limits)); ++i) LimitNames.Add(FString::FromInt(Limits[i]));
		I.Add(Set(Choice(TEXT("Limite d'images par seconde"), LimitNames, TEXT("Une limite calme la carte graphique et ses ventilateurs."),
			[this]() { for (int32 i = 0; i < int32(UE_ARRAY_COUNT(Limits)); ++i) if (Limits[i] == GI->Save->Options.FpsLimit) return float(i); return 0.f; }, [this](float V) { GI->Save->Options.FpsLimit = Limits[FMath::Clamp(int32(V), 0, 8)]; GI->ApplyPicture(); })));
		auto Heavy = [this](FSutureOption O) { const TFunction<void(float)> Old = O.Set; O.Set = [this, Old](float V) { Old(V); GI->ApplyPicture(); }; return O; };
		I.Add(Set(Heavy(Switch(TEXT("Synchronisation verticale"), &FSutureOptions::bVSync, TEXT("Supprime les images coupées, au prix d'un léger retard des commandes.")))));
		I.Add(Set(Heavy(Slider(TEXT("Échelle de rendu"), &FSutureOptions::RenderScale, 0.5f, 1.f, 0.05f, TEXT("Le monde est calculé plus petit puis agrandi avec soin. À baisser en premier si le jeu ralentit. L'interface reste nette.")))));
		I.Add(Set(Switch(TEXT("Compteur d'images"), &FSutureOptions::bShowFps, TEXT("Affiche le nombre d'images par seconde en haut à droite."))));
		Part(TEXT("Qualité"));
		static const TArray<FString> Grades = { TEXT("Basse"), TEXT("Moyenne"), TEXT("Haute"), TEXT("Épique") };
		TArray<FString> Whole = Grades; Whole.Add(TEXT("Sur mesure"));
		I.Add(Set(Choice(TEXT("Niveau général"), Whole, TEXT("Règle d'un coup toutes les lignes ci-dessous, et l'échelle de rendu."), [this]() { return float(GI->Grade()); }, [this](float V) { GI->SetGrade(V < 3.5f ? int32(V) : GI->Grade() == 0 ? 3 : 0); })));
		struct FGroup { const TCHAR* Name; const TCHAR* Text; };
		static const FGroup Groups[9] = { { TEXT("Distance de vue"), TEXT("Jusqu'où les objets restent détaillés.") }, { TEXT("Lissage"), TEXT("Finesse du contour des objets et stabilité de l'image.") }, { TEXT("Ombres"), TEXT("Finesse et portée des ombres. Pèse beaucoup.") },
			{ TEXT("Lumière indirecte"), TEXT("La lumière qui rebondit sur le monde. Pèse beaucoup.") }, { TEXT("Reflets"), TEXT("Eau, métal et sols mouillés.") }, { TEXT("Textures"), TEXT("Finesse des matières. Dépend de la mémoire de la carte graphique.") },
			{ TEXT("Effets"), TEXT("Sorts, brume et feu.") }, { TEXT("Végétation"), TEXT("Densité et portée de l'herbe et des arbres.") }, { TEXT("Finition"), TEXT("Halos, profondeur et couleurs.") } };
		for (int32 g = 0; g < 9; ++g) I.Add(Set(Choice(Groups[g].Name, Grades, Groups[g].Text, [this, g]() { return float(GI->Level(g)); }, [this, g](float V) { TArray<int32>& L = GI->Save->Options.Levels; if (L.Num() != 9) L.Init(GI->Save->Quality, 9); L[g] = int32(V); GI->ApplyPicture(); })));
		Part(TEXT("Image"));
		I.Add(Set(Slider(TEXT("Luminosité"), &FSutureOptions::Brightness, 0.6f, 1.6f, 0.05f, TEXT("Le visage d'un ennemi à l'ombre doit rester lisible."))));
		I.Add(Set(Slider(TEXT("Champ de vision"), &FSutureOptions::Fov, 65.f, 100.f, 1.f, TEXT("Plus il est large, plus on voit sur les côtés."), [](float V) { return FString::Printf(TEXT("%.0f°"), V); })));
		I.Add(Set(Slider(TEXT("Netteté"), &FSutureOptions::Sharpness, 0.f, 2.f, 0.1f, TEXT("Souligne les détails après l'agrandissement."))));
		I.Add(Set(Slider(TEXT("Halo des lumières"), &FSutureOptions::Bloom, 0.f, 1.5f, 0.05f, TEXT("La lueur autour des feux, des sorts et du soleil."))));
		I.Add(Set(Slider(TEXT("Flou de mouvement"), &FSutureOptions::MotionBlur, 0.f, 1.f, 0.05f, TEXT("Lie les images entre elles quand la caméra tourne."))));
		I.Add(Set(Slider(TEXT("Grain de pellicule"), &FSutureOptions::Grain, 0.f, 2.f, 0.1f, TEXT("Un grain léger sur l'image."))));
		I.Add(Set(Slider(TEXT("Assombrir les bords"), &FSutureOptions::Vignette, 0.f, 2.f, 0.1f, TEXT("Guide l'œil vers le centre de l'image."))));
		I.Add(Set(Slider(TEXT("Frange de couleur"), &FSutureOptions::Fringe, 0.f, 1.f, 0.1f, TEXT("Décalage des couleurs quand un grand coup secoue l'image."))));
		I.Add(Set(Slider(TEXT("Pétales, neige et braises"), &FSutureOptions::Motes, 0.f, 1.5f, 0.1f, TEXT("Quantité de choses qui flottent dans l'air."))));
		I.Add(Set(Switch(TEXT("Ombres des feux"), &FSutureOptions::bFireShadows, TEXT("Les trois feux les plus proches projettent des ombres vivantes."))));
	}

	bool WindowChanged() const
	{
		const UGameUserSettings* U = GEngine->GetGameUserSettings();
		const int32 Now = U->GetFullscreenMode() == EWindowMode::Fullscreen ? 0 : U->GetFullscreenMode() == EWindowMode::WindowedFullscreen ? 1 : 2;
		return Now != WantMode || (WantMode != 1 && U->GetScreenResolution() != WantSize);
	}
	void TryWindow()
	{
		UGameUserSettings* U = GEngine->GetGameUserSettings();
		OldMode = U->GetFullscreenMode();
		OldSize = U->GetScreenResolution();
		static const EWindowMode::Type Kinds[3] = { EWindowMode::Fullscreen, EWindowMode::WindowedFullscreen, EWindowMode::Windowed };
		U->SetFullscreenMode(Kinds[WantMode]);
		U->SetScreenResolution(WantMode == 1 ? U->GetDesktopResolution() : WantSize);
		U->ApplyResolutionSettings(false);
		Trial = 12.f;
		TWeakPtr<SSutureMenu> Weak = StaticCastSharedRef<SSutureMenu>(AsShared());
		WaitAnswer(Weak);
	}
	/** The next key answers the question about the new window. */
	static void WaitAnswer(TWeakPtr<SSutureMenu> Weak)
	{
		FSutureInput::Get()->Listen(-1, [Weak](const FKey& K)
		{
			const TSharedPtr<SSutureMenu> Self = Weak.Pin();
			if (!Self || Self->Trial <= 0.f) return;
			if (K == EKeys::Enter || K == EKeys::SpaceBar || K == EKeys::Gamepad_FaceButton_Bottom) Self->KeepWindow(true);
			else if (K == EKeys::Escape || K == EKeys::Gamepad_FaceButton_Right) Self->KeepWindow(false);
			else WaitAnswer(Weak);
		});
	}
	void KeepWindow(bool bKeep)
	{
		Trial = 0.f;
		FSutureInput::Get()->StopListening();
		UGameUserSettings* U = GEngine->GetGameUserSettings();
		if (!bKeep) { U->SetFullscreenMode(OldMode); U->SetScreenResolution(OldSize); U->ApplyResolutionSettings(false); }
		U->ConfirmVideoMode();
		U->SaveSettings();
		Say(bKeep ? TEXT("Affichage gardé.") : TEXT("Ancien affichage rétabli."));
		Again();
	}

	void TabSound(TArray<TSharedRef<SWidget>>& I, TFunctionRef<void(const TCHAR*)> Part)
	{
		Part(TEXT("Volumes"));
		auto Old = [&](const TCHAR* Name, float USutureSave::* F, const TCHAR* Text)
		{
			FSutureOption O;
			O.Name = Name; O.Help = Text;
			O.Get = [this, F]() { return GI->Save->*F; };
			O.Set = [this, F](float V) { GI->Save->*F = V; GI->ApplySound(); };
			I.Add(Set(O));
		};
		Old(TEXT("Général"), &USutureSave::MasterVolume, TEXT("Volume de tout le jeu."));
		Old(TEXT("Musique"), &USutureSave::MusicVolume, TEXT("Les thèmes du Val et de ses gardiens."));
		I.Add(Set(Slider(TEXT("Effets"), &FSutureOptions::Effects, 0.f, 1.f, 0.05f, TEXT("Coups, sorts, pas et cris."))));
		I.Add(Set(Slider(TEXT("Ambiance"), &FSutureOptions::Ambience, 0.f, 1.f, 0.05f, TEXT("Le vent et la vie autour de vous."))));
		I.Add(Set(Slider(TEXT("Voix"), &FSutureOptions::Voices, 0.f, 1.f, 0.05f, TEXT("La narration de l'introduction."))));
		I.Add(Set(Slider(TEXT("Sons de l'interface"), &FSutureOptions::Interface, 0.f, 1.f, 0.05f, TEXT("Aiguille, fil et clochettes des menus."))));
		Part(TEXT("Écoute"));
		I.Add(Set(Switch(TEXT("Jouer le son en arrière-plan"), &FSutureOptions::bPlayInBackground, TEXT("Le jeu reste audible quand une autre fenêtre est devant."))));
	}

	void TabGame(TArray<TSharedRef<SWidget>>& I, TFunctionRef<void(const TCHAR*)> Part)
	{
		USutureSave* S = GI->Save;
		Part(TEXT("Caméra"));
		FSutureOption Mouse;
		Mouse.Name = TEXT("Sensibilité de la souris"); Mouse.Help = TEXT("Vitesse de la caméra à la souris."); Mouse.Min = 0.2f; Mouse.Max = 3.f; Mouse.Get = [S]() { return S->Sensitivity; }; Mouse.Set = [S](float V) { S->Sensitivity = V; };
		I.Add(Set(Mouse));
		I.Add(Set(Choice(TEXT("Axe vertical de la souris"), { TEXT("Normal"), TEXT("Inversé") }, TEXT("Inversé, pousser la souris fait baisser le regard."), [S]() { return S->bInvertY ? 1.f : 0.f; }, [S](float V) { S->bInvertY = V > 0.5f; })));
		I.Add(Set(Slider(TEXT("Sensibilité de la manette"), &FSutureOptions::PadSensitivity, 0.2f, 3.f, 0.05f, TEXT("Vitesse de la caméra au stick."))));
		I.Add(Set(Choice(TEXT("Axe vertical de la manette"), { TEXT("Normal"), TEXT("Inversé") }, TEXT("Inversé, pousser le stick fait baisser le regard."), [S]() { return S->Options.bPadInvertY ? 1.f : 0.f; }, [S](float V) { S->Options.bPadInvertY = V > 0.5f; })));
		FSutureOption Swap = Switch(TEXT("Échanger les sticks"), &FSutureOptions::bSwapSticks, TEXT("Le stick droit déplace, le stick gauche regarde."));
		const TFunction<void(float)> Before = Swap.Set;
		Swap.Set = [this, Before](float V) { Before(V); PC->MapKeys(); };
		I.Add(Set(Swap));
		I.Add(Set(Slider(TEXT("Distance de la caméra"), &FSutureOptions::CameraDistance, 0.8f, 1.5f, 0.05f, TEXT("Plus loin, on voit mieux les grands ennemis."))));
		I.Add(Set(Slider(TEXT("Secousses de la caméra"), &FSutureOptions::Shake, 0.f, 1.f, 0.05f, TEXT("La force des grands coups. À zéro, l'image ne tremble jamais."))));
		I.Add(Set(Slider(TEXT("Vibrations de la manette"), &FSutureOptions::Rumble, 0.f, 1.f, 0.05f, TEXT("Coups reçus, parades et grands impacts."))));
		Part(TEXT("Combat"));
		I.Add(Set(Switch(TEXT("Passer à la cible suivante"), &FSutureOptions::bLockNext, TEXT("Quand la cible verrouillée tombe, la caméra prend la plus proche."))));
		I.Add(Set(Choice(TEXT("Garde"), { TEXT("Maintenir"), TEXT("Appuyer") }, TEXT("Maintenir la touche, ou appuyer une fois pour lever et une fois pour baisser."), [S]() { return S->Options.bToggleGuard ? 1.f : 0.f; }, [S](float V) { S->Options.bToggleGuard = V > 0.5f; })));
		I.Add(Set(Choice(TEXT("Course"), { TEXT("Maintenir"), TEXT("Appuyer") }, TEXT("Maintenir la touche, ou appuyer une fois pour courir jusqu'à l'arrêt."), [S]() { return S->Options.bToggleSprint ? 1.f : 0.f; }, [S](float V) { S->Options.bToggleSprint = V > 0.5f; })));
		if (Screen == ESutureScreen::Main)
		{
			Part(TEXT("Partie"));
			I.Add(Set(Choice(TEXT("Entraînement au départ"), { TEXT("Non"), TEXT("Oui") }, TEXT("Une nouvelle partie commence au Seuil, où la Passeuse enseigne les gestes."), [S]() { return S->bTutorialDone ? 0.f : 1.f; }, [S](float V) { S->bTutorialDone = V < 0.5f; })));
		}
	}

	void TabInterface(TArray<TSharedRef<SWidget>>& I, TFunctionRef<void(const TCHAR*)> Part)
	{
		Part(TEXT("Affichage en jeu"));
		I.Add(Set(Slider(TEXT("Taille de l'interface"), &FSutureOptions::UiScale, 0.75f, 1.25f, 0.05f, TEXT("Agrandit ou réduit tout ce qui est dessiné par-dessus le monde."))));
		I.Add(Set(Slider(TEXT("Opacité"), &FSutureOptions::UiOpacity, 0.3f, 1.f, 0.05f, TEXT("Transparence des barres et des messages."))));
		I.Add(Set(Switch(TEXT("Boussole"), &FSutureOptions::bCompass, TEXT("La bande du haut, avec les buts et les gardiens."))));
		I.Add(Set(Switch(TEXT("Suivi des quêtes"), &FSutureOptions::bJournal, TEXT("Masqué, il revient avec la touche du journal."))));
		I.Add(Set(Switch(TEXT("Vie des ennemis"), &FSutureOptions::bEnemyBars, TEXT("Une petite barre au-dessus des ennemis blessés."))));
		I.Add(Set(Choice(TEXT("Boutons affichés"), { TEXT("Xbox"), TEXT("PlayStation") }, TEXT("Dessin des boutons quand une manette est utilisée."), [this]() { return float(GI->Save->Options.PadFaces); }, [this](float V) { GI->Save->Options.PadFaces = int32(V); })));
		Part(TEXT("Lecture"));
		I.Add(Set(Switch(TEXT("Sous-titres"), &FSutureOptions::bSubtitles, TEXT("Texte de la narration."))));
		I.Add(Set(Slider(TEXT("Taille des textes parlés"), &FSutureOptions::SubtitleScale, 0.8f, 1.6f, 0.1f, TEXT("Sous-titres et dialogues."))));
		Part(TEXT("Confort des yeux"));
		I.Add(Set(Switch(TEXT("Réduire les éclairs"), &FSutureOptions::bCalmFlashes, TEXT("Lumières de sorts et rougeoiement des blessures plus doux."))));
		I.Add(Set(Choice(TEXT("Correction des couleurs"), { TEXT("Aucune"), TEXT("Deutéranopie"), TEXT("Protanopie"), TEXT("Tritanopie") }, TEXT("Déplace les couleurs difficiles à distinguer vers d'autres que l'œil sépare mieux."), [this]() { return float(GI->Save->Options.ColorVision); }, [this](float V) { GI->Save->Options.ColorVision = int32(V); Changed(); })));
		FSutureOption Power = Slider(TEXT("Force de la correction"), &FSutureOptions::ColorVisionPower, 0.1f, 1.f, 0.1f, TEXT("Jusqu'où les couleurs se déplacent."));
		Power.Enabled = TAttribute<bool>::CreateLambda([this]() { return GI->Save->Options.ColorVision > 0; });
		I.Add(Set(Power));
	}

	void TabKeys(TArray<TSharedRef<SWidget>>& I, TFunctionRef<void(const TCHAR*)> Part)
	{
		auto Line = [](TSharedRef<SWidget> A, TSharedRef<SWidget> B, TSharedRef<SWidget> C, TSharedRef<SWidget> D)
		{
			return SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth().VAlign(VAlign_Center)[ SNew(SBox).WidthOverride(290.f).Padding(FMargin(20, 0, 0, 0))[ A ] ] + SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(150.f)[ B ] ]
				+ SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(150.f)[ C ] ] + SHorizontalBox::Slot().AutoWidth()[ SNew(SBox).WidthOverride(150.f)[ D ] ];
		};
		auto Small = [](const TCHAR* S) { return SNew(SBox).HAlign(HAlign_Center)[ Words(S, Body(13, EFace::Italic), Dim * 1.6f) ]; };
		Help = Usual();
		const TCHAR* Group = nullptr;
		for (const FSutureCommand& C : FSutureKeys::Commands())
		{
			if (Group != C.Group)
			{
				Part(C.Group);
				if (!Group) I.Last() = Line(Words(C.Group, Title(15), FLinearColor(1.f, 0.72f, 0.40f)), Small(TEXT("Clavier, souris")), Small(TEXT("Seconde touche")), Small(TEXT("Manette")));
				Group = C.Group;
			}
			TSharedPtr<SWidget> Cells[3];
			++Row;
			for (int32 s = 0; s < 3; ++s)
			{
				const bool bStick = s == 2 && !C.Default.Pad.IsValid();
				if (bStick)
				{
					Cells[s] = SNew(SSuturePaint).Size(FVector2D(150, 34)).Draw([this](FPen& Pen, const FVector2f& S) { Pen.Key(GI->Save->Options.bSwapSticks ? EKeys::Gamepad_Right2D : EKeys::Gamepad_Left2D, (S.X - 27.f) * 0.5f, S.Y * 0.5f, 27.f, FLinearColor(1, 1, 1, 0.55f)); });
					continue;
				}
				TSharedRef<SSutureKey> K = SNew(SSutureKey).Command(C.Id).Slot(s).World(PC.Get()).Waiting_Lambda([this, Id = C.Id, s]() { return Waiting == Id && WaitSlot == s; })
					.OnAim([this]() { if (Waiting.IsNone()) Help = Usual(); }).OnPick([this, Id = C.Id, s]() { Listen(Id, s); });
				Cells[s] = Stop<SSutureKey>(K, s, true);
			}
			I.Add(Line(Words(C.Label, Body(15, EFace::Medium), Bone), Cells[0].ToSharedRef(), Cells[1].ToSharedRef(), Cells[2].ToSharedRef()));
		}
		I.Add(Gap(8.f));
		I.Add(Btn(TEXT("Remettre les touches d'origine"), [this]() { ResetTab(); }, -1, true, 0, FString(), 15, 400.f));
	}

	static const TCHAR* Usual() { return TEXT("Choisissez une case, puis appuyez sur la nouvelle touche.\n\nÉchap annule, Suppr vide la case.\n\nUne touche déjà prise quitte son ancienne commande. Si cette commande n'a plus rien, elle reçoit votre ancienne touche."); }
	void Listen(FName Id, int32 Slot)
	{
		Waiting = Id;
		WaitSlot = Slot;
		WaitFor = 9.f;
		PlayUi(PC.Get(), TEXT("Click"));
		const FSutureCommand* C = FSutureKeys::Find(Id);
		Help = FString::Printf(TEXT("« %s »\n\n%s\n\nÉchap annule, Suppr vide la case."), C->Label, Slot == 2 ? TEXT("Appuyez sur un bouton de la manette.") : TEXT("Appuyez sur une touche, cliquez ou tournez la molette."));
		TWeakPtr<SSutureMenu> Weak = StaticCastSharedRef<SSutureMenu>(AsShared());
		FSutureInput::Get()->Listen(Slot, [Weak, Id, Slot](const FKey& K)
		{
			const TSharedPtr<SSutureMenu> Self = Weak.Pin();
			if (!Self || !Self->PC.IsValid()) return;
			Self->Waiting = NAME_None;
			Self->Help = Usual();
			if (K == EKeys::Escape) { PlayUi(Self->PC.Get(), TEXT("Back")); return; }
			const FString News = FSutureKeys::Set(Self->GI->Save, Id, Slot, K);
			PlayUi(Self->PC.Get(), TEXT("Bind"));
			if (!News.IsEmpty()) Self->Say(News, 7.f);
			Self->PC->MapKeys();
			Self->GI->Store();
			UE_LOG(LogSuture, Display, TEXT("[KEYS] %s, slot %d: %s"), *Id.ToString(), Slot, *K.ToString());
		});
	}

	void ResetTab()
	{
		static const TCHAR* Names[5] = { TEXT("d'affichage"), TEXT("du son"), TEXT("du jeu"), TEXT("de l'interface"), TEXT("des commandes") };
		USutureSave* S = GI->Save;
		FSutureOptions& O = S->Options;
		const FSutureOptions D;
		const USutureSave* Fresh = GetDefault<USutureSave>();
		if (Tab == 0)
		{
			S->Quality = Fresh->Quality; O.Levels.Reset(); O.RenderScale = D.RenderScale; O.bVSync = D.bVSync; O.FpsLimit = D.FpsLimit; O.Brightness = D.Brightness; O.Fov = D.Fov; O.Sharpness = D.Sharpness; O.MotionBlur = D.MotionBlur;
			O.Bloom = D.Bloom; O.Grain = D.Grain; O.Vignette = D.Vignette; O.Fringe = D.Fringe; O.Motes = D.Motes; O.bFireShadows = D.bFireShadows; O.bShowFps = D.bShowFps;
			GI->ApplyPicture();
		}
		else if (Tab == 1) { S->MasterVolume = Fresh->MasterVolume; S->MusicVolume = Fresh->MusicVolume; O.Effects = D.Effects; O.Ambience = D.Ambience; O.Voices = D.Voices; O.Interface = D.Interface; O.bPlayInBackground = D.bPlayInBackground; }
		else if (Tab == 2)
		{
			S->Sensitivity = Fresh->Sensitivity; S->bInvertY = Fresh->bInvertY; O.PadSensitivity = D.PadSensitivity; O.bPadInvertY = D.bPadInvertY; O.bSwapSticks = D.bSwapSticks; O.CameraDistance = D.CameraDistance; O.Shake = D.Shake; O.Rumble = D.Rumble;
			O.bLockNext = D.bLockNext; O.bToggleGuard = D.bToggleGuard; O.bToggleSprint = D.bToggleSprint;
		}
		else if (Tab == 3)
		{
			O.UiScale = D.UiScale; O.UiOpacity = D.UiOpacity; O.bCompass = D.bCompass; O.bJournal = D.bJournal; O.bEnemyBars = D.bEnemyBars; O.PadFaces = D.PadFaces; O.bSubtitles = D.bSubtitles; O.SubtitleScale = D.SubtitleScale;
			O.bCalmFlashes = D.bCalmFlashes; O.ColorVision = D.ColorVision; O.ColorVisionPower = D.ColorVisionPower;
		}
		else FSutureKeys::Reset(S);
		PC->MapKeys();
		Changed();
		GI->Store();
		PlayUi(PC.Get(), TEXT("Bind"));
		Say(FString::Printf(TEXT("Réglages %s remis à l'origine."), Names[Tab]));
	}

	// --- Pause -------------------------------------------------------------

	TSharedRef<SWidget> PagePause()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(TEXT("PAUSE"), TEXT("Le monde ne s'arrête pas.")));
		I.Add(Btn(TEXT("Reprendre"), [this]() { PC->CloseScreen(); }, IconOf("Swords")));
		if (PC->Tutorial && PC->Tutorial->IsRunning()) I.Add(Btn(TEXT("Passer l'entraînement"), [this]() { PC->Tutorial->Finish(); PC->CloseScreen(); }, IconOf("Thread")));
		I.Add(Btn(TEXT("Difficulté"), [this]() { Go(Rules); }, IconOf("Dur"), PC->HasAuthority()));
		I.Add(Btn(TEXT("Réglages"), [this]() { Go(Options); }, IconOf("Knobs")));
		I.Add(Btn(TEXT("Commandes"), [this]() { Go(Controls); }, IconOf("Keys")));
		if (PC->Body()) I.Add(Btn(TEXT("Apparence"), [this]() { OpenLook(); }, IconOf("Thread")));
		I.Add(Btn(TEXT("Menu principal"), [this]() { Question(TEXT("Quitter la partie"), PC->HasAuthority() ? TEXT("La progression est gardée depuis la dernière Ancre. La partie se ferme pour tout le groupe.") : TEXT("Votre personnage garde ses Éclats et son niveau."), TEXT("Revenir au menu"), [this]() { GI->BackToMenu(); }); }, IconOf("Exit")));
		return SNew(SOverlay) + SOverlay::Slot()[ Left(Column(I)) ]
			+ SOverlay::Slot().HAlign(HAlign_Right).VAlign(VAlign_Center).Padding(FMargin(0, 20, 60, 50))[ Sheet() ];
	}

	/** Summary of the character and of the story. */
	TSharedRef<SWidget> Sheet()
	{
		const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
		const ASuturePlayer* P = PC->Body();
		const ASutureGameState* GS = PC->GetWorld()->GetGameState<ASutureGameState>();
		const USutureData* Data = USutureData::Get(PC.Get());
		const FSutureClassRow* R = PS ? Data->Class(PS->Profile.Class) : nullptr;
		if (!R || !GS) return SNullWidget::NullWidget;
		const float W = 560.f;
		const FLinearColor C = R->Color.GetClamped(0.f, 1.f);
		TSharedRef<SVerticalBox> V = SNew(SVerticalBox);
		V->AddSlot().AutoHeight()[ SNew(SHorizontalBox) + SHorizontalBox::Slot().AutoWidth()[ Medal(IconOf(PS->Profile.Class), 78.f, C) ]
			+ SHorizontalBox::Slot().FillWidth(1.f).VAlign(VAlign_Center).Padding(16, 0, 0, 0)[ Column({ Words(PS->Profile.Name, Title(22), FLinearColor(0.93f, 0.86f, 0.72f)), Words(FString::Printf(TEXT("%s, niveau %d"), *R->DisplayName, PS->Profile.Level()), Body(16, EFace::Medium), FMath::Lerp(C, Bone, 0.45f)) }, 0.f) ] ];
		const FSutureProfile Pr = PS->Profile;
		const FVector Pool = P ? FVector(P->MaxHealth, P->MaxStamina, P->MaxFocus) : FVector(R->Health, R->Stamina, R->Focus);
		const float Power = P ? P->Power : R->Power;
		const int32 Seals = GS->Seals;
		// Only the guardians of this map: five seals on a line.
		TArray<int32> Here;
		for (TActorIterator<ASutureArena> It(PC->GetWorld()); It; ++It) if (It->Seal > 0) Here.AddUnique(It->Seal);
		Here.Sort();
		const float More = Here.Num() > 5 ? 36.f : 0.f;
		V->AddSlot().AutoHeight().Padding(0, 14, 0, 0)[ SNew(SSuturePaint).Size(FVector2D(W, 122 + More)).Draw([Pr, Pool, Power, Seals, Here, More](FPen& Pen, const FVector2f& S)
		{
			struct FLine { FName Icon; const TCHAR* Name; int32 Level; FString Value; };
			const FLine L[4] = { { "Vitality", TEXT("Vitalité"), Pr.Vitality, FString::Printf(TEXT("%.0f vie"), Pool.X) }, { "Endurance", TEXT("Endurance"), Pr.Endurance, FString::Printf(TEXT("%.0f"), Pool.Y) }, { "Power", TEXT("Puissance"), Pr.Power, FString::Printf(TEXT("%.0f"), Power) }, { "Will", TEXT("Volonté"), Pr.Will, FString::Printf(TEXT("%.0f"), Pool.Z) } };
			for (int32 i = 0; i < 4; ++i)
			{
				const float Y = i * 30.f;
				Pen.Icon(IconOf(L[i].Icon), 4.f, Y + 1.f, 21.f, Gold);
				Pen.Text(L[i].Name, 38.f, Y, Body(15, EFace::Medium), Bone);
				Pen.Text(FString::FromInt(L[i].Level), 150.f, Y, Body(15, EFace::Bold), Bone, 1.f);
				Pen.Text(L[i].Value, 240.f, Y, Body(14), Dim * 1.6f, 1.f);
			}
			Pen.Text(TEXT("Sceaux"), 300.f, 0, Body(14, EFace::Italic), Dim * 1.6f);
			for (int32 i = 0; i < FMath::Min(Here.Num(), 10); ++i) { const bool bOn = (Seals & (1 << Here[i])) != 0; Pen.Icon(IconOf(FName(*FString::Printf(TEXT("Seal%d"), Here[i]))), 300.f + (i % 5) * 46.f, 22.f + (i / 5) * 36.f, 32.f, bOn ? Ember : FLinearColor(0.10f, 0.09f, 0.085f)); }
			Pen.Text(TEXT("Reliques"), 300.f, 64.f + More, Body(14, EFace::Italic), Dim * 1.6f);
			static const FName Gifts[5] = { "Vitality", "Power", "Endurance", "Will", "Flask" };
			for (int32 i = 0; i < 5; ++i) Pen.Icon(IconOf(Gifts[i]), 300.f + i * 42.f, 88.f + More, 27.f, Pr.Has(1 << i) ? Side : FLinearColor(0.10f, 0.09f, 0.085f));
		}) ];
		V->AddSlot().AutoHeight().Padding(0, 8, 0, 4)[ Seam(W, true) ];
		TSharedRef<SVerticalBox> Q = SNew(SVerticalBox);
		auto Entry = [&](const FSutureQuestRow& K, const FString& Goal, const FString& Hint)
		{
			Q->AddSlot().AutoHeight().Padding(0, 2, 0, 0)[ Words(K.DisplayName, Title(K.bMain ? 16 : 14), K.bMain ? FLinearColor(1.f, 0.62f, 0.28f) : Side) ];
			Q->AddSlot().AutoHeight()[ Words(Goal, Body(15, EFace::Medium), Bone, W - 14.f) ];
			if (!Hint.IsEmpty()) Q->AddSlot().AutoHeight()[ Words(Hint, Body(14, EFace::Italic), Dim * 1.6f, W - 14.f) ];
			Q->AddSlot().AutoHeight()[ Gap(9.f) ];
		};
		auto NameOf = [&](FName Npc) { const FSutureNpcRow* N = Data->Npc(Npc); return N ? N->DisplayName : FString(TEXT("?")); };
		bool bAny = false;
		if (const FSutureQuestRow* Next = GS->bVictory ? nullptr : Data->Quest(GS->NextMain())) { Entry(*Next, TEXT("Parlez à : ") + NameOf(Next->Giver), FString()); bAny = true; }
		for (int32 Pass = 0; Pass < 2; ++Pass) for (const FSutureQuestState& S : GS->Quests)
		{
			const FSutureQuestRow* K = Data->Quest(S.Id);
			if (!K || K->bMain != (Pass == 0) || (S.Stage != ESutureQuestStage::Active && S.Stage != ESutureQuestStage::Ready)) continue;
			const bool bReady = S.Stage == ESutureQuestStage::Ready && K->Type != ESutureQuestType::Talk;
			Entry(*K, bReady ? TEXT("Allez voir : ") + NameOf(K->End()) : K->Count > 1 ? FString::Printf(TEXT("%s   %d / %d"), *K->Objective, S.Count, K->Count) : K->Objective, bReady ? FString() : K->Hint);
			bAny = true;
		}
		if (!bAny) Q->AddSlot().AutoHeight()[ Words(TEXT("Aucune quête en cours."), Body(15, EFace::Italic), Dim * 1.6f) ];
		V->AddSlot().AutoHeight()[ SNew(SBox).MaxDesiredHeight(290.f)[ SNew(SScrollBox).ScrollBarThickness(FVector2D(4, 4)) + SScrollBox::Slot()[ Q ] ] ];
		return Cloth(SNew(SBox).WidthOverride(W)[ V ], FMargin(32, 28));
	}

	// --- Anchor ------------------------------------------------------------

	TSharedRef<SWidget> PageAnchor()
	{
		const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
		if (!PS) return SNullWidget::NullWidget;
		TWeakObjectPtr<const ASuturePlayerState> State = PS;
		TArray<TSharedRef<SWidget>> I;
		I.Add(Head(PC->AtAnchor.IsValid() ? PC->AtAnchor->DisplayName.ToUpper() : FString(TEXT("ANCRE")), TEXT("Les fioles sont remplies. Les ennemis sont revenus.")));
		I.Add(SNew(SSuturePaint).Size(FVector2D(470, 58)).Draw([State](FPen& Pen, const FVector2f& S)
		{
			if (!State.IsValid()) return;
			const FSutureProfile& P = State->Profile;
			const int32 Cost = P.NextCost();
			Pen.Text(FString::Printf(TEXT("Niveau %d"), P.Level()), 6.f, 0.f, Title(19), FLinearColor(1.f, 0.72f, 0.40f));
			Pen.Icon(IconOf("Shard"), S.X - 176.f, 2.f, 22.f, FLinearColor(0.62f, 0.86f, 1.f));
			Pen.Text(FString::Printf(TEXT("%d / %d"), P.Shards, Cost), S.X, 1.f, Title(17), P.Shards >= Cost ? Bone : Dim * 1.4f, 1.f);
			Pen.Box(6.f, 36.f, S.X - 6.f, 5.f, FLinearColor(0.06f, 0.05f, 0.045f));
			Pen.Box(6.f, 36.f, (S.X - 6.f) * FMath::Clamp(float(P.Shards) / Cost, 0.f, 1.f), 5.f, FLinearColor(0.42f, 0.72f, 0.95f));
		}));
		struct FStat { ESutureAttribute A; FName Icon; const TCHAR* Name; const TCHAR* Text; };
		for (const FStat& S : { FStat{ ESutureAttribute::Vitality, "Vitality", TEXT("Vitalité"), TEXT("+6 % de vie") }, FStat{ ESutureAttribute::Endurance, "Endurance", TEXT("Endurance"), TEXT("+3 % d'endurance") },
			FStat{ ESutureAttribute::Power, "Power", TEXT("Puissance"), TEXT("+5 % de dégâts") }, FStat{ ESutureAttribute::Will, "Will", TEXT("Volonté"), TEXT("+5 % de volonté") } })
		{
			auto Value = [State, A = S.A]() { const FSutureProfile& P = State->Profile; return A == ESutureAttribute::Vitality ? P.Vitality : A == ESutureAttribute::Endurance ? P.Endurance : A == ESutureAttribute::Power ? P.Power : P.Will; };
			auto Can = [State, Value]() { return State.IsValid() && State->Profile.Shards >= State->Profile.NextCost() && Value() < 60; };
			// Always aimable, so that the focus stays in place when the shards run out.
			I.Add(Stop<SSutureButton>(SNew(SSutureButton).Label(FString(S.Name)).Note_Lambda([State, Value, Can, Text = FString(S.Text)]() { return !State.IsValid() ? FString() : Can() ? FString::Printf(TEXT("%s     %d › %d"), *Text, Value(), Value() + 1) : FString::Printf(TEXT("%s     %d"), *Text, Value()); })
				.FontSize(17).Icon(IconOf(S.Icon)).Width(476.f).Height(42.f).Selected_Lambda(Can).World(PC.Get()).Sound(TEXT("Tick")).OnPick([this, Can, A = S.A]() { if (Can()) { PlayUi(PC.Get(), TEXT("Level")); PC->ServerLevelUp(A); } else { PlayUi(PC.Get(), TEXT("Deny")); Say(TEXT("Il manque des Éclats."), 2.5f); } })));
		}
		I.Add(Gap(10.f));
		TArray<TSharedRef<SWidget>> Ways;
		for (TActorIterator<ASutureAnchor> It(PC->GetWorld()); It; ++It)
		{
			if (!It->bLit || *It == PC->AtAnchor.Get()) continue;
			TWeakObjectPtr<ASutureAnchor> A = *It;
			const FString Far = PC->AtAnchor.IsValid() ? FString::Printf(TEXT("%.0f m"), FVector::Dist2D(It->GetActorLocation(), PC->AtAnchor->GetActorLocation()) / 100.f) : FString();
			Ways.Add(Btn(It->DisplayName, [this, A]() { if (A.IsValid()) PC->ServerTravel(A.Get()); PC->CloseScreen(); }, IconOf("Fire"), true, 0, Far, 16, 476.f, TEXT("Start")));
		}
		if (Ways.Num()) { I.Add(Words(TEXT("Voyager"), Title(16), FLinearColor(1.f, 0.72f, 0.40f))); I.Add(SNew(SBox).MaxDesiredHeight(170.f)[ SNew(SScrollBox).ScrollBarThickness(FVector2D(4, 4)).ScrollWhenFocusChanges(EScrollWhenFocusChanges::AnimatedScroll) + SScrollBox::Slot()[ Column(Ways, 0.f) ] ]); I.Add(Gap(6.f)); }
		if (PC->Body()) I.Add(Btn(TEXT("Apparence"), [this]() { OpenLook(); }, IconOf("Relic"), true, 0, FString(), 17, 476.f));
		I.Add(Btn(TEXT("Se lever"), [this]() { PC->CloseScreen(); }, IconOf("Exit"), true, 0, FString(), 17, 476.f, TEXT("Back")));
		return Left(Column(I, 1.f), 64.f);
	}

	TSharedRef<SWidget> PageVictory()
	{
		TArray<TSharedRef<SWidget>> I;
		I.Add(Words(TEXT("LES MONDES SE DÉCOUSENT"), Title(30), FLinearColor(1.f, 0.74f, 0.42f)));
		I.Add(Seam(620.f, true));
		I.Add(SNew(SBox).Padding(FMargin(0, 10, 0, 18))[ Words(TEXT("Ouroth se défait, fil après fil. Au-dessus du Val, des ciels étrangers se séparent enfin.\n\nChaque Rescapé voit s'ouvrir une porte vers son propre monde. Aucun ne la franchit tout de suite."), Body(19, EFace::Medium), Bone, 640.f) ]);
		I.Add(Btn(TEXT("Rester dans le Val"), [this]() { PC->CloseScreen(); }, IconOf("Fire"), true, 0, FString(), 18, 640.f));
		I.Add(Btn(TEXT("Menu principal"), [this]() { GI->BackToMenu(); }, IconOf("Exit"), true, 0, FString(), 18, 640.f));
		return SNew(SBox).HAlign(HAlign_Center).VAlign(VAlign_Center)[ Cloth(Column(I), FMargin(44, 38)) ];
	}

	TWeakObjectPtr<ASuturePlayerController> PC;
	USutureGameInstance* GI = nullptr;
	ESutureScreen Screen = ESutureScreen::Main;
	TSharedPtr<SBox> Body_;
	TSharedPtr<SScrollBox> Scroll;
	TSharedPtr<FInk> Shade;
	float ShadeNow[3] = { 0.34f, 0.f, 0.f };
	TArray<FStop> Stops;
	TWeakPtr<SWidget> First, Aim;
	TArray<FSutureLanGame> Games;
	FString Status, Help, Told;
	float ToldFor = 0.f, Age = 0.f, Dark = 0.f, Trial = 0.f;
	EPage Page = Root, AskFrom = Root, LookFrom = Classes;
	/** Worn: skin when the page opened. Draft: what is chosen so far. */
	FSutureSkin Worn, Draft;
	TSharedPtr<SBox> Shelf;
	TWeakPtr<SWidget> PartRows[8], Kept_, LookDoor;
	int32 LookPart = 0, LookTry = -1, LookZoom = 0;
	float Stick = 0.f;
	/** The last choice came from a key or a button, not from the mouse. */
	bool bByKeys = true;
	FRotator OldEye = FRotator::ZeroRotator;
	bool bTurnLeft = false, bTurnRight = false;
	FString AskHead, AskText, AskYes;
	TFunction<void()> AskFn;
	bool bStart = true;
	int32 Tab = 0, Row = 0, RootRow = 0;
	FName Waiting;
	int32 WaitSlot = 0;
	float WaitFor = 0.f;
	int32 WantMode = 1;
	FIntPoint WantSize = FIntPoint(1920, 1080), OldSize = FIntPoint(1920, 1080);
	EWindowMode::Type OldMode = EWindowMode::WindowedFullscreen;
	TArray<FIntPoint> Modes;
};

TSharedRef<SWidget> MakeSutureScreen(ASuturePlayerController* PC, ESutureScreen Screen)
{
	if (Screen == ESutureScreen::Cinematic) return SNew(SSutureIntro, PC);
	return SNew(SSutureMenu, PC, Screen);
}
