#pragma once

#include "CoreMinimal.h"
#include "Fonts/SlateFontInfo.h"
#include "InputCoreTypes.h"
#include "Layout/Geometry.h"
#include "Rendering/DrawElements.h"
#include "Styling/SlateBrush.h"
#include "Styling/SlateTypes.h"
#include "UObject/StrongObjectPtr.h"

class UMaterialInstanceDynamic;

/** Look shared by the HUD and the menus: ink, bone and gold thread. */
namespace SutureUI
{
	const FLinearColor Bone(0.80f, 0.72f, 0.57f);
	const FLinearColor Dim(0.40f, 0.355f, 0.285f);
	const FLinearColor Ember(1.f, 0.46f, 0.11f);
	const FLinearColor Gold(0.95f, 0.62f, 0.24f);
	const FLinearColor Side(0.36f, 0.74f, 0.90f);
	const FLinearColor Blood(0.55f, 0.028f, 0.018f);
	const FLinearColor Alarm(0.90f, 0.16f, 0.08f);

	FSlateFontInfo Title(int32 Size);
	enum class EFace : uint8 { Regular, Medium, Bold, Italic };
	FSlateFontInfo Body(int32 Size, EFace Face = EFace::Regular);
	float Measure(const FString& S, const FSlateFontInfo& F);
	/** Cuts a text into lines that fit a width. */
	TArray<FString> Wrap(const FString& S, const FSlateFontInfo& F, float Width);
	FLinearColor Fade(const FLinearColor& C, float A);

	const FSlateBrush* White();
	const FSlateBrush* Round();
	const FSlateBrush* Logo();
	/** Cell of T_UI_Icons by name, or -1. */
	int32 IconOf(FName Name);
	const FSlateBrush* Icon(int32 Cell);
	/** What a sample of the appearance page is made of. The pictures are those of the characters themselves. */
	enum class EStuff : uint8 { Metal, Cloth, Leather, Glow, Emblem, Wear, None };
	/** Shader of /Game/UI with its own settings. */
	class FInk
	{
	public:
		explicit FInk(const TCHAR* Material);
		void Set(FName Name, float Value);
		void Set(FName Name, const FLinearColor& Value);
		const FSlateBrush* Brush(float Unit) const;
	private:
		TStrongObjectPtr<UMaterialInstanceDynamic> Mid;
		FSlateBrush Look;
		mutable float LastUnit = -1.f;
		TMap<FName, FLinearColor> Last;
	};
	/** Shader with its usual settings, shared by every widget. */
	const FSlateBrush* Ink(const TCHAR* Material, float Unit);
	/** Drops every loaded picture, before the engine closes. */
	void Forget();

	void PlayUi(const UObject* World, const TCHAR* Name, float Volume = 1.f, float Pitch = 1.f);

	/** Draws one element above the other, in interface units. */
	struct FPen
	{
		FSlateWindowElementList& Out;
		const FGeometry& G;
		int32 Layer;
		float Alpha = 1.f;

		float Unit() const { return G.Scale; }
		void Brush(const FSlateBrush* B, float X, float Y, float W, float H, const FLinearColor& C = FLinearColor::White, float Angle = 0.f);
		void Box(float X, float Y, float W, float H, const FLinearColor& C) { Brush(White(), X, Y, W, H, C); }
		void Ink(const TCHAR* Material, float X, float Y, float W, float H, const FLinearColor& C) { Brush(SutureUI::Ink(Material, Unit()), X, Y, W, H, C); }
		/** Sample of a dyed material with its border. Cell: place in the sheet of emblems, or degree of wear from new to ruined. */
		void Sample(EStuff Stuff, int32 Cell, float X, float Y, float Size, const FLinearColor& Dye);
		void Icon(int32 Cell, float X, float Y, float Size, const FLinearColor& C, bool bShadow = true);
		/** Returns the width. */
		float Text(const FString& S, float X, float Y, const FSlateFontInfo& F, const FLinearColor& C, float Align = 0.f);
		/** Picture of a key, centred on Y. X is its left side. Returns the width. */
		float Key(const FKey& Key, float X, float Y, float Size, const FLinearColor& Tint = FLinearColor::White);
		static float KeyWidth(const FKey& Key, float Size);
		/** Text with commands between braces, such as {Dodge}, replaced by their current key. Y is the centre of the line. */
		float Rich(const FString& S, float X, float Y, const FSlateFontInfo& F, const FLinearColor& C, float KeySize, float Align = 0.f, bool bDraw = true);
	};
	/** Keys of a command for the device in use. {Move} and {Look} also exist. */
	TArray<FKey> KeysOf(FName Command);
}
