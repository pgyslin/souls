#include "SutureSettings.h"
#include "SutureGame.h"
#include "Framework/Application/SlateApplication.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

#if PLATFORM_WINDOWS
/** Key found at a physical position, so that WASD positions work on AZERTY keyboards too. */
static FKey KeyAt(uint32 ScanCode, FKey Fallback)
{
	const uint32 Vk = ::MapVirtualKeyW(ScanCode, 1 /*MAPVK_VSC_TO_VK*/);
	const FKey Key = Vk >= 'A' && Vk <= 'Z' ? FKey(FName(*FString::Chr(TCHAR(Vk)))) : FKey();
	return Key.IsValid() ? Key : Fallback;
}
#else
static FKey KeyAt(uint32, FKey Fallback) { return Fallback; }
#endif

const TArray<FSutureCommand>& FSutureKeys::Commands()
{
	static const FKey None;
	static const TCHAR* Move = TEXT("Déplacement");
	static const TCHAR* Fight = TEXT("Combat");
	static const TCHAR* World = TEXT("Monde");
	static const TArray<FSutureCommand> List = {
		{ "Forward", TEXT("Avancer"), Move, { KeyAt(0x11, EKeys::W), EKeys::Up, None } },
		{ "Back", TEXT("Reculer"), Move, { KeyAt(0x1F, EKeys::S), EKeys::Down, None } },
		{ "Left", TEXT("Aller à gauche"), Move, { KeyAt(0x1E, EKeys::A), EKeys::Left, None } },
		{ "Right", TEXT("Aller à droite"), Move, { KeyAt(0x20, EKeys::D), EKeys::Right, None } },
		{ "Sprint", TEXT("Courir"), Move, { EKeys::LeftShift, None, EKeys::Gamepad_FaceButton_Right } },
		{ "Dodge", TEXT("Esquiver"), Move, { EKeys::SpaceBar, None, EKeys::Gamepad_FaceButton_Right } },
		{ "Light", TEXT("Attaque légère"), Fight, { EKeys::LeftMouseButton, None, EKeys::Gamepad_RightShoulder } },
		{ "Heavy", TEXT("Attaque lourde"), Fight, { KeyAt(0x13, EKeys::R), None, EKeys::Gamepad_RightTrigger } },
		{ "Guard", TEXT("Garde et parade"), Fight, { EKeys::RightMouseButton, None, EKeys::Gamepad_LeftShoulder } },
		{ "SkillA", TEXT("Première compétence"), Fight, { KeyAt(0x10, EKeys::Q), None, EKeys::Gamepad_LeftTrigger } },
		{ "SkillB", TEXT("Seconde compétence"), Fight, { KeyAt(0x2E, EKeys::C), None, EKeys::Gamepad_FaceButton_Top } },
		{ "Heal", TEXT("Boire une fiole"), Fight, { KeyAt(0x21, EKeys::F), None, EKeys::Gamepad_FaceButton_Left } },
		{ "Lock", TEXT("Verrouiller une cible"), Fight, { EKeys::Tab, EKeys::MiddleMouseButton, EKeys::Gamepad_RightThumbstick } },
		{ "LockPrev", TEXT("Cible à gauche"), Fight, { EKeys::MouseScrollUp, None, EKeys::Gamepad_DPad_Left } },
		{ "LockNext", TEXT("Cible à droite"), Fight, { EKeys::MouseScrollDown, None, EKeys::Gamepad_DPad_Right } },
		{ "Interact", TEXT("Parler, ramasser, se reposer"), World, { KeyAt(0x12, EKeys::E), None, EKeys::Gamepad_FaceButton_Bottom } },
		{ "Journal", TEXT("Journal de quêtes"), World, { KeyAt(0x24, EKeys::J), None, EKeys::Gamepad_DPad_Up } },
	};
	return List;
}

const FSutureCommand* FSutureKeys::Find(FName Id) { return Commands().FindByPredicate([Id](const FSutureCommand& C) { return C.Id == Id; }); }

FSutureBinding FSutureKeys::Get(const USutureSave* Save, FName Id)
{
	if (const FSutureBinding* B = Save ? Save->Options.Keys.Find(Id) : nullptr) return *B;
	const FSutureCommand* C = Find(Id);
	return C ? C->Default : FSutureBinding();
}

bool FSutureKeys::Accepts(int32 Slot, const FKey& K)
{
	if (!K.IsValid() || K.IsAxis2D() || K.IsAxis1D() || K == EKeys::Escape || K == EKeys::F10 || K == EKeys::Gamepad_Special_Right || K == EKeys::AnyKey) return false;
	static const TSet<FKey> Sticks = { EKeys::Gamepad_LeftStick_Up, EKeys::Gamepad_LeftStick_Down, EKeys::Gamepad_LeftStick_Left, EKeys::Gamepad_LeftStick_Right,
		EKeys::Gamepad_RightStick_Up, EKeys::Gamepad_RightStick_Down, EKeys::Gamepad_RightStick_Left, EKeys::Gamepad_RightStick_Right, EKeys::LeftCommand, EKeys::RightCommand };
	return !Sticks.Contains(K) && K.IsGamepadKey() == (Slot == 2);
}

/** A tap dodges and a hold sprints: these two may live on the same key. */
static bool MayShare(FName A, FName B) { return (A == "Dodge" && B == "Sprint") || (A == "Sprint" && B == "Dodge"); }

FString FSutureKeys::Set(USutureSave* Save, FName Id, int32 Slot, const FKey& Key)
{
	FSutureBinding Mine = Get(Save, Id);
	const FKey Old = Mine.At(Slot);
	if (Old == Key) return FString();
	FString Told;
	if (Key.IsValid())
	{
		for (int32 S = Slot == 2 ? 2 : 0; S < (Slot == 2 ? 3 : 2); ++S) if (S != Slot && Mine.At(S) == Key) Mine.At(S) = Old;
		for (const FSutureCommand& C : Commands())
		{
			if (C.Id == Id || MayShare(C.Id, Id)) continue;
			FSutureBinding Other = Get(Save, C.Id);
			for (int32 S = Slot == 2 ? 2 : 0; S < (Slot == 2 ? 3 : 2); ++S)
			{
				if (Other.At(S) != Key) continue;
				// A command that still has its other key only loses this one. Otherwise it takes the key that was freed.
				const FKey Rest = Slot == 2 ? FKey() : Other.At(1 - S);
				Other.At(S) = Rest.IsValid() ? FKey() : Old;
				Save->Options.Keys.Add(C.Id, Other);
				Told = Rest.IsValid() ? FString::Printf(TEXT("%s servait à « %s », qui garde %s."), *Name(Key), C.Label, *Name(Rest))
					: Old.IsValid() ? FString::Printf(TEXT("%s servait à « %s », qui passe sur %s."), *Name(Key), C.Label, *Name(Old)) : FString::Printf(TEXT("« %s » n'a plus de touche."), C.Label);
			}
		}
	}
	Mine.At(Slot) = Key;
	Save->Options.Keys.Add(Id, Mine);
	return Told;
}

void FSutureKeys::Reset(USutureSave* Save) { Save->Options.Keys.Reset(); }

bool FSutureKeys::IsChanged(const USutureSave* Save, FName Id)
{
	const FSutureBinding* B = Save->Options.Keys.Find(Id);
	const FSutureCommand* C = Find(Id);
	return B && C && (B->Key != C->Default.Key || B->Alt != C->Default.Alt || B->Pad != C->Default.Pad);
}

FString FSutureKeys::Name(const FKey& K)
{
	if (!K.IsValid()) return TEXT("—");
	static const TMap<FKey, const TCHAR*> Names = {
		{ EKeys::SpaceBar, TEXT("Espace") }, { EKeys::LeftShift, TEXT("Maj") }, { EKeys::RightShift, TEXT("Maj droite") }, { EKeys::LeftControl, TEXT("Ctrl") }, { EKeys::RightControl, TEXT("Ctrl droite") },
		{ EKeys::LeftAlt, TEXT("Alt") }, { EKeys::RightAlt, TEXT("Alt Gr") }, { EKeys::CapsLock, TEXT("Verr. maj") }, { EKeys::Tab, TEXT("Tab") }, { EKeys::Enter, TEXT("Entrée") }, { EKeys::BackSpace, TEXT("Retour") },
		{ EKeys::Escape, TEXT("Échap") }, { EKeys::Delete, TEXT("Suppr") }, { EKeys::Insert, TEXT("Inser") }, { EKeys::Home, TEXT("Début") }, { EKeys::End, TEXT("Fin") }, { EKeys::PageUp, TEXT("Page haut") }, { EKeys::PageDown, TEXT("Page bas") },
		{ EKeys::Up, TEXT("Haut") }, { EKeys::Down, TEXT("Bas") }, { EKeys::Left, TEXT("Gauche") }, { EKeys::Right, TEXT("Droite") },
		{ EKeys::LeftMouseButton, TEXT("Clic gauche") }, { EKeys::RightMouseButton, TEXT("Clic droit") }, { EKeys::MiddleMouseButton, TEXT("Clic molette") }, { EKeys::ThumbMouseButton, TEXT("Souris 4") }, { EKeys::ThumbMouseButton2, TEXT("Souris 5") },
		{ EKeys::MouseScrollUp, TEXT("Molette haut") }, { EKeys::MouseScrollDown, TEXT("Molette bas") },
		{ EKeys::Gamepad_FaceButton_Bottom, TEXT("A") }, { EKeys::Gamepad_FaceButton_Right, TEXT("B") }, { EKeys::Gamepad_FaceButton_Left, TEXT("X") }, { EKeys::Gamepad_FaceButton_Top, TEXT("Y") },
		{ EKeys::Gamepad_LeftShoulder, TEXT("LB") }, { EKeys::Gamepad_RightShoulder, TEXT("RB") }, { EKeys::Gamepad_LeftTrigger, TEXT("LT") }, { EKeys::Gamepad_RightTrigger, TEXT("RT") },
		{ EKeys::Gamepad_LeftThumbstick, TEXT("Stick gauche") }, { EKeys::Gamepad_RightThumbstick, TEXT("Stick droit") }, { EKeys::Gamepad_Special_Left, TEXT("Affichage") }, { EKeys::Gamepad_Special_Right, TEXT("Menu") },
		{ EKeys::Gamepad_DPad_Up, TEXT("Croix haut") }, { EKeys::Gamepad_DPad_Down, TEXT("Croix bas") }, { EKeys::Gamepad_DPad_Left, TEXT("Croix gauche") }, { EKeys::Gamepad_DPad_Right, TEXT("Croix droite") } };
	if (const TCHAR* const* N = Names.Find(K)) return *N;
	const FString S = K.GetDisplayName(false).ToString();
	return S.Len() == 1 ? S.ToUpper() : S;
}

// --- Input watcher ---------------------------------------------------------

TSharedRef<FSutureInput> FSutureInput::Get()
{
	static const TSharedRef<FSutureInput> One = MakeShared<FSutureInput>();
	return One;
}

void FSutureInput::Listen(int32 InSlot, TFunction<void(const FKey&)> Fn)
{
	Slot = InSlot;
	Heard = MoveTemp(Fn);
}

/** Returns true if the key was meant for the command that is being changed. */
bool FSutureInput::Hear(const FKey& Key)
{
	if (!Heard) return false;
	// Nobody gets stuck: the usual way back of the other device cancels too.
	const bool bOther = (Slot == 2 && Key == EKeys::LeftMouseButton) || ((Slot == 0 || Slot == 1) && Key == EKeys::Gamepad_FaceButton_Right);
	const bool bCancel = Key == EKeys::Escape || Key == EKeys::Gamepad_Special_Right || bOther, bClear = Key == EKeys::Delete;
	Swallow = Key;
	// A negative slot only waits for an answer: every key counts.
	if (!bCancel && !bClear && Slot >= 0 && !FSutureKeys::Accepts(Slot, Key)) return true;
	const TFunction<void(const FKey&)> Fn = Heard;
	Heard = nullptr;
	// Escape is handed over as it is: it cancels. An empty key clears the slot.
	Fn(bCancel ? EKeys::Escape : bClear ? FKey() : Key);
	return true;
}

bool FSutureInput::HandleKeyDownEvent(FSlateApplication&, const FKeyEvent& E)
{
	bPad = E.GetKey().IsGamepadKey();
	return E.IsRepeat() ? bool(Heard) : Hear(E.GetKey());
}

bool FSutureInput::HandleKeyUpEvent(FSlateApplication&, const FKeyEvent& E)
{
	const bool bMine = Swallow.IsValid() && Swallow == E.GetKey();
	if (bMine) Swallow = FKey();
	return bMine;
}

bool FSutureInput::HandleAnalogInputEvent(FSlateApplication&, const FAnalogInputEvent& E)
{
	if (E.GetKey().IsGamepadKey() && FMath::Abs(E.GetAnalogValue()) > 0.35f) bPad = true;
	return bool(Heard);
}

bool FSutureInput::HandleMouseMoveEvent(FSlateApplication&, const FPointerEvent& E)
{
	if (E.GetCursorDelta().SizeSquared() > 9.f) bPad = false;
	return false;
}

bool FSutureInput::HandleMouseButtonDownEvent(FSlateApplication&, const FPointerEvent& E)
{
	bPad = false;
	const bool bMine = Hear(E.GetEffectingButton());
	Swallow = FKey();
	return bMine;
}

bool FSutureInput::HandleMouseWheelOrGestureEvent(FSlateApplication&, const FPointerEvent& W, const FPointerEvent*)
{
	const bool bMine = W.GetWheelDelta() != 0.f && Hear(W.GetWheelDelta() > 0.f ? EKeys::MouseScrollUp : EKeys::MouseScrollDown);
	Swallow = FKey();
	return bMine;
}
