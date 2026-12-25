#pragma once

#include "CoreMinimal.h"
#include "SutureGame.h"
#include "Widgets/SWidget.h"

/** Interface written in Slate: it needs no Widget Blueprint. */
TSharedRef<SWidget> MakeSutureHud(ASuturePlayerController* PC);
TSharedRef<SWidget> MakeSutureScreen(ASuturePlayerController* PC, ESutureScreen Screen);
/** Shown while a map loads. It uses no game object, because the game thread is busy. */
TSharedRef<SWidget> MakeSutureLoading(const USutureSave* Save);
