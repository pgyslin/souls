#include "SutureStyle.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureSettings.h"
#include "Brushes/SlateColorBrush.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Engine/Texture2D.h"
#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SutureIcons.inl"

namespace SutureUI
{
	// Fonts under the SIL Open Font License. The files are staged next to the packaged content.
	static TSharedRef<const FCompositeFont> FontFile(const TCHAR* Name) { return MakeShared<FStandaloneCompositeFont>(NAME_None, FPaths::ProjectContentDir() / TEXT("UI/Fonts") / Name, EFontHinting::Default, EFontLoadingPolicy::LazyLoad); }

	FSlateFontInfo Title(int32 Size)
	{
		static const TSharedRef<const FCompositeFont> Font = FontFile(TEXT("Cinzel.ttf"));
		return FSlateFontInfo(Font, Size);
	}

	FSlateFontInfo Body(int32 Size, EFace Face)
	{
		static const TSharedRef<const FCompositeFont> Files[] = { FontFile(TEXT("AlegreyaSans-Regular.ttf")), FontFile(TEXT("AlegreyaSans-Medium.ttf")), FontFile(TEXT("AlegreyaSans-Bold.ttf")), FontFile(TEXT("AlegreyaSans-Italic.ttf")) };
		return FSlateFontInfo(Files[int32(Face)], Size);
	}

	float Measure(const FString& S, const FSlateFontInfo& F) { return float(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, F).X); }

	TArray<FString> Wrap(const FString& S, const FSlateFontInfo& F, float Width)
	{
		TArray<FString> Words, Lines;
		S.ParseIntoArray(Words, TEXT(" "));
		for (const FString& W : Words)
		{
			if (Lines.IsEmpty() || Measure(Lines.Last() + TEXT(" ") + W, F) > Width) Lines.Add(W);
			else Lines.Last() += TEXT(" ") + W;
		}
		return Lines;
	}

	FLinearColor Fade(const FLinearColor& C, float A) { return FLinearColor(C.R, C.G, C.B, C.A * A); }

	// --- Pictures ----------------------------------------------------------

	struct FPictures
	{
		TStrongObjectPtr<UTexture2D> Icons, Glyphs, Logo;
		TArray<FSlateBrush> IconBrushes, GlyphBrushes;
		FSlateBrush LogoBrush;
		TMap<FString, TSharedPtr<FInk>> Inks;
	};
	static TUniquePtr<FPictures> GPictures;

	static FPictures& Pictures()
	{
		if (GPictures) return *GPictures;
		GPictures = MakeUnique<FPictures>();
		FPictures& P = *GPictures;
		auto Load = [](const TCHAR* Name) { return TStrongObjectPtr<UTexture2D>(LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/UI/%s.%s"), Name, Name))); };
		P.Icons = Load(TEXT("T_UI_Icons"));
		P.Glyphs = Load(TEXT("T_UI_Glyphs"));
		P.Logo = Load(TEXT("T_UI_Logo"));
		for (int32 i = 0; i < int32(UE_ARRAY_COUNT(GIconNames)); ++i)
		{
			FSlateBrush B;
			B.SetResourceObject(P.Icons.Get());
			const FVector2f At(float(i % GIconCols) * GIconCell, float(i / GIconCols) * GIconCell);
			B.SetUVRegion(FBox2f(At, At + FVector2f(GIconCell)));
			P.IconBrushes.Add(B);
		}
		for (int32 i = 0; i < 40; ++i)
		{
			FSlateBrush B;
			B.SetResourceObject(P.Glyphs.Get());
			const FVector2f At(float(i % 8) / 8.f, float(i / 8) / 8.f);
			B.SetUVRegion(FBox2f(At, At + FVector2f(0.125f)));
			P.GlyphBrushes.Add(B);
		}
		P.LogoBrush.SetResourceObject(P.Logo.Get());
		P.LogoBrush.ImageSize = FVector2f(1536, 448);
		return P;
	}

	void Forget() { GPictures.Reset(); }

	const FSlateBrush* White() { static const FSlateColorBrush B(FLinearColor::White); return &B; }
	const FSlateBrush* Round() { static const FSlateRoundedBoxBrush B(FLinearColor(0.020f, 0.018f, 0.024f, 0.96f), 5.f, FLinearColor(0.80f, 0.72f, 0.57f, 0.85f), 1.2f); return &B; }
	const FSlateBrush* Logo() { return &Pictures().LogoBrush; }

	int32 IconOf(FName Name)
	{
		static const TMap<FName, int32> Cells = []() { TMap<FName, int32> M; for (int32 i = 0; i < int32(UE_ARRAY_COUNT(GIconNames)); ++i) M.Add(GIconNames[i], i); return M; }();
		const int32* I = Cells.Find(Name);
		return I ? *I : -1;
	}

	const FSlateBrush* Icon(int32 Cell) { const FPictures& P = Pictures(); return P.IconBrushes.IsValidIndex(Cell) ? &P.IconBrushes[Cell] : FStyleDefaults::GetNoBrush(); }

	FInk::FInk(const TCHAR* Material)
	{
		if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/UI/%s.%s"), Material, Material)))
		{
			Mid.Reset(UMaterialInstanceDynamic::Create(M, GetTransientPackage()));
			Look.SetResourceObject(Mid.Get());
		}
		Look.ImageSize = FVector2f(64, 64);
	}

	void FInk::Set(FName Name, float Value)
	{
		const FLinearColor V(Value, 0, 0, 0);
		if (const FLinearColor* Old = Last.Find(Name); Old && *Old == V) return;
		Last.Add(Name, V);
		if (Mid) Mid->SetScalarParameterValue(Name, Value);
	}

	void FInk::Set(FName Name, const FLinearColor& Value)
	{
		if (const FLinearColor* Old = Last.Find(Name); Old && *Old == Value) return;
		Last.Add(Name, Value);
		if (Mid) Mid->SetVectorParameterValue(Name, Value);
	}

	const FSlateBrush* FInk::Brush(float Unit) const
	{
		if (Mid && !FMath::IsNearlyEqual(Unit, LastUnit, 0.001f)) { LastUnit = Unit; Mid->SetScalarParameterValue("Unit", Unit); }
		return Mid ? &Look : FStyleDefaults::GetNoBrush();
	}

	const FSlateBrush* Ink(const TCHAR* Material, float Unit)
	{
		TSharedPtr<FInk>& I = Pictures().Inks.FindOrAdd(Material);
		if (!I) I = MakeShared<FInk>(Material);
		return I->Brush(Unit);
	}

	void PlayUi(const UObject* World, const TCHAR* Name, float Volume, float Pitch)
	{
		if (!World || !World->GetWorld() || !FApp::CanEverRenderAudio()) return;
		const float V = USutureGameInstance::Get(World)->Save->Options.Interface * Volume;
		if (V <= 0.f) return;
		if (USoundBase* S = USutureFxLib::FindSound(FName(*FString::Printf(TEXT("Ui_%s"), Name)))) UGameplayStatics::PlaySound2D(World, S, V, Pitch);
	}

	// --- Keys --------------------------------------------------------------

	/** Cells of T_UI_Glyphs, in the order of Tools/make_ui.py. */
	enum { GlA, GlB, GlX, GlY, GlLB, GlRB, GlLT, GlRT, GlCross, GlCircle, GlSquare, GlTriangle, GlL1, GlR1, GlL2, GlR2, GlLeft, GlRight, GlPressL, GlPressR, GlUp, GlDown, GlDLeft, GlDRight, GlMenu, GlView, GlMouseL, GlMouseR, GlMouseM, GlMouse4, GlMouse5, GlWheelUp, GlWheelDown, GlMouseMove, GlDPad };

	static int32 GlyphOf(const FKey& K)
	{
		static const TMap<FKey, int32> Cells = {
			{ EKeys::Gamepad_FaceButton_Bottom, GlA }, { EKeys::Gamepad_FaceButton_Right, GlB }, { EKeys::Gamepad_FaceButton_Left, GlX }, { EKeys::Gamepad_FaceButton_Top, GlY },
			{ EKeys::Gamepad_LeftShoulder, GlLB }, { EKeys::Gamepad_RightShoulder, GlRB }, { EKeys::Gamepad_LeftTrigger, GlLT }, { EKeys::Gamepad_RightTrigger, GlRT },
			{ EKeys::Gamepad_Left2D, GlLeft }, { EKeys::Gamepad_Right2D, GlRight }, { EKeys::Gamepad_LeftThumbstick, GlPressL }, { EKeys::Gamepad_RightThumbstick, GlPressR },
			{ EKeys::Gamepad_DPad_Up, GlUp }, { EKeys::Gamepad_DPad_Down, GlDown }, { EKeys::Gamepad_DPad_Left, GlDLeft }, { EKeys::Gamepad_DPad_Right, GlDRight }, { EKeys::Gamepad_Special_Right, GlMenu }, { EKeys::Gamepad_Special_Left, GlView },
			{ EKeys::LeftMouseButton, GlMouseL }, { EKeys::RightMouseButton, GlMouseR }, { EKeys::MiddleMouseButton, GlMouseM }, { EKeys::ThumbMouseButton, GlMouse4 }, { EKeys::ThumbMouseButton2, GlMouse5 },
			{ EKeys::MouseScrollUp, GlWheelUp }, { EKeys::MouseScrollDown, GlWheelDown }, { EKeys::Mouse2D, GlMouseMove } };
		const int32* C = Cells.Find(K);
		if (!C) return -1;
		const UWorld* W = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
		const USutureGameInstance* GI = W ? W->GetGameInstance<USutureGameInstance>() : nullptr;
		return *C < 8 && GI && GI->Save && GI->Save->Options.PadFaces == 1 ? *C + 8 : *C;
	}

	TArray<FKey> KeysOf(FName Command)
	{
		const UWorld* W = GEngine && GEngine->GameViewport ? GEngine->GameViewport->GetWorld() : nullptr;
		const USutureGameInstance* GI = W ? W->GetGameInstance<USutureGameInstance>() : nullptr;
		const USutureSave* Save = GI ? GI->Save.Get() : nullptr;
		const bool bPad = FSutureInput::IsPad(), bSwap = Save && Save->Options.bSwapSticks;
		if (Command == "Look") return { !bPad ? EKeys::Mouse2D : bSwap ? EKeys::Gamepad_Left2D : EKeys::Gamepad_Right2D };
		if (Command == "Move")
		{
			if (bPad) return { bSwap ? EKeys::Gamepad_Right2D : EKeys::Gamepad_Left2D };
			TArray<FKey> All;
			for (const FName Id : { FName("Forward"), FName("Left"), FName("Back"), FName("Right") }) All.Append(KeysOf(Id));
			return All;
		}
		if (Command == "Accept") return { bPad ? EKeys::Gamepad_FaceButton_Bottom : EKeys::Enter };
		if (Command == "Cancel") return { bPad ? EKeys::Gamepad_FaceButton_Right : EKeys::Escape };
		if (Command == "Pause") return { bPad ? EKeys::Gamepad_Special_Right : EKeys::Escape };
		if (Command == "PageLeft") return { bPad ? EKeys::Gamepad_LeftShoulder : EKeys::PageUp };
		if (Command == "PageRight") return { bPad ? EKeys::Gamepad_RightShoulder : EKeys::PageDown };
		if (Command == "Change") return { bPad ? EKeys::Gamepad_DPad_Left : EKeys::Left, bPad ? EKeys::Gamepad_DPad_Right : EKeys::Right };
		if (Command == "Reset") return { bPad ? EKeys::Gamepad_FaceButton_Top : EKeys::F5 };
		const FSutureBinding B = FSutureKeys::Get(Save, Command);
		return { bPad ? B.Pad : B.Key.IsValid() ? B.Key : B.Alt };
	}

	// --- Pen ---------------------------------------------------------------

	void FPen::Brush(const FSlateBrush* B, float X, float Y, float W, float H, const FLinearColor& C, float Angle)
	{
		if (W <= 0.f || H <= 0.f) return;
		const FLinearColor Tint = B->GetTint(FWidgetStyle()) * Fade(C, Alpha);
		if (Angle == 0.f) FSlateDrawElement::MakeBox(Out, Layer++, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))), B, ESlateDrawEffect::None, Tint);
		else FSlateDrawElement::MakeRotatedBox(Out, Layer++, G.ToPaintGeometry(FVector2f(W, H), FSlateLayoutTransform(FVector2f(X, Y))), B, ESlateDrawEffect::None, FMath::DegreesToRadians(Angle), FVector2f(W, H) * 0.5f, FSlateDrawElement::RelativeToElement, Tint);
	}

	void FPen::Icon(int32 Cell, float X, float Y, float Size, const FLinearColor& C, bool bShadow)
	{
		if (Cell < 0) return;
		if (bShadow) Brush(SutureUI::Icon(Cell), X + 1.f, Y + 1.5f, Size, Size, FLinearColor(0, 0, 0, C.A * 0.8f));
		Brush(SutureUI::Icon(Cell), X, Y, Size, Size, C);
	}

	float FPen::Text(const FString& S, float X, float Y, const FSlateFontInfo& F, const FLinearColor& C, float Align)
	{
		if (S.IsEmpty()) return 0.f;
		const FVector2f M = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, F));
		const FVector2f At(X - M.X * Align, Y);
		FSlateDrawElement::MakeText(Out, Layer++, G.ToPaintGeometry(M, FSlateLayoutTransform(At + FVector2f(1.f, 1.4f))), S, F, ESlateDrawEffect::None, FLinearColor(0, 0, 0, C.A * Alpha * 0.85f));
		FSlateDrawElement::MakeText(Out, Layer++, G.ToPaintGeometry(M, FSlateLayoutTransform(At)), S, F, ESlateDrawEffect::None, Fade(C, Alpha));
		return M.X;
	}

	static FSlateFontInfo KeyFont(float Size) { return Body(FMath::Max(7, FMath::RoundToInt32(Size * 0.46f)), EFace::Bold); }

	float FPen::KeyWidth(const FKey& K, float Size)
	{
		if (GlyphOf(K) >= 0) return Size;
		return FMath::Max(Size * 0.88f, Measure(FSutureKeys::Name(K), KeyFont(Size)) + Size * 0.5f);
	}

	float FPen::Key(const FKey& K, float X, float Y, float Size, const FLinearColor& Tint)
	{
		const float W = KeyWidth(K, Size);
		if (const int32 Cell = GlyphOf(K); Cell >= 0) { Brush(&Pictures().GlyphBrushes[Cell], X, Y - Size * 0.5f, Size, Size, Tint); return W; }
		const float H = Size * 0.84f;
		Brush(Round(), X, Y - H * 0.5f, W, H, Tint);
		const FSlateFontInfo F = KeyFont(Size);
		const FString S = FSutureKeys::Name(K);
		const FVector2f M = FVector2f(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(S, F));
		FSlateDrawElement::MakeText(Out, Layer++, G.ToPaintGeometry(M, FSlateLayoutTransform(FVector2f(X + (W - M.X) * 0.5f, Y - M.Y * 0.5f))), S, F, ESlateDrawEffect::None, Fade(Bone * Tint, Alpha));
		return W;
	}

	float FPen::Rich(const FString& S, float X, float Y, const FSlateFontInfo& F, const FLinearColor& C, float KeySize, float Align, bool bDraw)
	{
		if (Align != 0.f) X -= Rich(S, 0.f, 0.f, F, C, KeySize, 0.f, false) * Align;
		const float From = X, Height = float(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->GetMaxCharacterHeight(F));
		int32 At = 0;
		while (At < S.Len())
		{
			const int32 Open = S.Find(TEXT("{"), ESearchCase::CaseSensitive, ESearchDir::FromStart, At);
			const FString Plain = S.Mid(At, (Open < 0 ? S.Len() : Open) - At);
			if (!Plain.IsEmpty()) { if (bDraw) Text(Plain, X, Y - Height * 0.5f, F, C); X += Measure(Plain, F); }
			if (Open < 0) break;
			const int32 Close = S.Find(TEXT("}"), ESearchCase::CaseSensitive, ESearchDir::FromStart, Open);
			if (Close < 0) break;
			for (const FKey& K : KeysOf(FName(*S.Mid(Open + 1, Close - Open - 1)))) X += (bDraw ? Key(K, X, Y, KeySize, FLinearColor(1, 1, 1, C.A)) : KeyWidth(K, KeySize)) + 2.f;
			X -= 2.f;
			At = Close + 1;
		}
		return X - From;
	}
}
