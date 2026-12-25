#pragma once

#include "CoreMinimal.h"
#include "Framework/Application/IInputProcessor.h"
#include "InputCoreTypes.h"
#include "SutureSettings.generated.h"

class USutureSave;

/** Keys of one command: two for the keyboard and mouse, one for the gamepad. */
USTRUCT()
struct FSutureBinding
{
	GENERATED_BODY()

	UPROPERTY() FKey Key;
	UPROPERTY() FKey Alt;
	UPROPERTY() FKey Pad;

	FKey& At(int32 Slot) { return Slot == 0 ? Key : Slot == 1 ? Alt : Pad; }
	const FKey& At(int32 Slot) const { return Slot == 0 ? Key : Slot == 1 ? Alt : Pad; }
};

/** Everything a player can set, apart from the window and its resolution, which UGameUserSettings keeps. */
USTRUCT()
struct FSutureOptions
{
	GENERATED_BODY()

	// --- Picture -----------------------------------------------------------
	/** View distance, anti-aliasing, shadows, light, reflections, textures, effects, vegetation, finish: 0 to 3. Empty follows the preset. */
	UPROPERTY() TArray<int32> Levels;
	UPROPERTY() float RenderScale = 0.85f;
	UPROPERTY() bool bVSync = false;
	/** 0 means no limit. */
	UPROPERTY() int32 FpsLimit = 0;
	UPROPERTY() float Brightness = 1.f;
	UPROPERTY() float Fov = 78.f;
	UPROPERTY() float Sharpness = 0.5f;
	UPROPERTY() float MotionBlur = 0.f;
	UPROPERTY() float Bloom = 1.f;
	UPROPERTY() float Grain = 1.f;
	UPROPERTY() float Vignette = 1.f;
	UPROPERTY() float Fringe = 1.f;
	UPROPERTY() float Motes = 1.f;
	UPROPERTY() bool bFireShadows = true;
	UPROPERTY() bool bShowFps = false;

	// --- Sound -------------------------------------------------------------
	UPROPERTY() float Effects = 1.f;
	UPROPERTY() float Ambience = 1.f;
	UPROPERTY() float Voices = 1.f;
	UPROPERTY() float Interface = 0.8f;
	UPROPERTY() bool bPlayInBackground = true;

	// --- Game --------------------------------------------------------------
	UPROPERTY() float PadSensitivity = 1.f;
	UPROPERTY() bool bPadInvertY = false;
	UPROPERTY() bool bSwapSticks = false;
	UPROPERTY() float Rumble = 1.f;
	UPROPERTY() float Shake = 1.f;
	UPROPERTY() float CameraDistance = 1.f;
	UPROPERTY() bool bLockNext = true;
	UPROPERTY() bool bToggleGuard = false;
	UPROPERTY() bool bToggleSprint = false;

	// --- Interface ---------------------------------------------------------
	UPROPERTY() float UiScale = 1.f;
	UPROPERTY() float UiOpacity = 1.f;
	UPROPERTY() bool bCompass = true;
	UPROPERTY() bool bJournal = true;
	UPROPERTY() bool bEnemyBars = true;
	UPROPERTY() bool bSubtitles = true;
	UPROPERTY() float SubtitleScale = 1.f;
	/** 0 none, 1 deuteranopia, 2 protanopia, 3 tritanopia. */
	UPROPERTY() int32 ColorVision = 0;
	UPROPERTY() float ColorVisionPower = 0.7f;
	UPROPERTY() bool bCalmFlashes = false;
	/** 0 Xbox, 1 PlayStation. */
	UPROPERTY() int32 PadFaces = 0;

	// --- Commands ----------------------------------------------------------
	/** Only the commands that were changed. */
	UPROPERTY() TMap<FName, FSutureBinding> Keys;
};

struct FSutureCommand
{
	FName Id;
	const TCHAR* Label;
	const TCHAR* Group;
	FSutureBinding Default;
};

/** Table of the commands and their current keys. */
struct SUTURE_API FSutureKeys
{
	static const TArray<FSutureCommand>& Commands();
	static const FSutureCommand* Find(FName Id);
	static FSutureBinding Get(const USutureSave* Save, FName Id);
	/** True if the slot accepts this key. */
	static bool Accepts(int32 Slot, const FKey& Key);
	/** Gives a key to a command. A key that was in use is exchanged. Returns what to tell the player. */
	static FString Set(USutureSave* Save, FName Id, int32 Slot, const FKey& Key);
	static void Reset(USutureSave* Save);
	static bool IsChanged(const USutureSave* Save, FName Id);
	/** Short French name of a key. */
	static FString Name(const FKey& Key);
};

/** Sees every input before the game: knows which device is in use, and listens for the next key when a command is being changed. */
class SUTURE_API FSutureInput : public IInputProcessor
{
public:
	static TSharedRef<FSutureInput> Get();
	/** True while the last input came from a gamepad. */
	static bool IsPad() { return Get()->bPad; }
	/** The next key goes to this function instead of the game. */
	void Listen(int32 InSlot, TFunction<void(const FKey&)> Fn);
	void StopListening() { Heard = nullptr; }
	bool IsListening() const { return bool(Heard); }

	virtual void Tick(const float, FSlateApplication&, TSharedRef<ICursor>) override {}
	virtual bool HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E) override;
	virtual bool HandleKeyUpEvent(FSlateApplication&, const FKeyEvent&) override;
	virtual bool HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& E) override;
	virtual bool HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& E) override;
	virtual bool HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent& E) override;
	virtual bool HandleMouseButtonDoubleClickEvent(FSlateApplication& App, const FPointerEvent& E) override { return HandleMouseButtonDownEvent(App, E); }
	virtual bool HandleMouseWheelOrGestureEvent(FSlateApplication&, const FPointerEvent& Wheel, const FPointerEvent*) override;
	virtual const TCHAR* GetDebugName() const override { return TEXT("Suture"); }

private:
	bool Hear(const FKey& Key);
	TFunction<void(const FKey&)> Heard;
	int32 Slot = 0;
	FKey Swallow;
	bool bPad = false;
};
