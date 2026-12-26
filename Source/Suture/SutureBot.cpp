#include "SutureBot.h"
#include "SutureEnemy.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "AudioMixerBlueprintLibrary.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/OverlapResult.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/Text/STextBlock.h"

static TArray<FString> GScript;
static int32 GScriptLine = -1;

static TSharedPtr<SWidget> FindText(const TSharedRef<SWidget>& In, const FString& Text, bool bWhole)
{
	if (!In->GetVisibility().IsVisible()) return nullptr;
	if (In->GetType() == "STextBlock" && (StaticCastSharedRef<STextBlock>(In)->GetText().ToString().Equals(Text, ESearchCase::IgnoreCase) || (!bWhole && StaticCastSharedRef<STextBlock>(In)->GetText().ToString().Contains(Text)))) return In;
	FChildren* C = In->GetChildren();
	for (int32 i = C->Num() - 1; i >= 0; --i) if (TSharedPtr<SWidget> W = FindText(C->GetChildAt(i), Text, bWhole)) return W;
	return nullptr;
}

static void SendKey(const FKey& Key, bool bDown)
{
	FSlateApplication& S = FSlateApplication::Get();
	const FVector2D At = GEngine->GameViewport->GetWindow()->GetPositionInScreen() + GEngine->GameViewport->GetWindow()->GetSizeInScreen() * 0.5f;
	if (Key.IsMouseButton())
	{
		const FPointerEvent E(0, 0, At, At, TSet<FKey>{ Key }, Key, 0.f, FModifierKeysState());
		if (bDown) S.ProcessMouseButtonDownEvent(nullptr, E); else S.ProcessMouseButtonUpEvent(E);
		return;
	}
	const uint32* Code = nullptr; const uint32* Char = nullptr;
	FInputKeyManager::Get().GetCodesFromKey(Key, Code, Char);
	const FKeyEvent E(Key, FModifierKeysState(), 0, false, Char ? *Char : 0, Code ? *Code : 0);
	if (bDown) S.ProcessKeyDownEvent(E); else S.ProcessKeyUpEvent(E);
}

void USutureScript::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	if (GScriptLine < 0)
	{
		FString File;
		FParse::Value(FCommandLine::Get(), TEXT("SutureScript="), File);
		FFileHelper::LoadFileToStringArray(GScript, *File);
		GScriptLine = 0;
	}
	if ((Wait -= Dt) > 0.f) return;
	Wait = 0.05f;
	if (GScriptLine >= GScript.Num()) { UKismetSystemLibrary::QuitGame(this, Cast<APlayerController>(GetOwner()), EQuitPreference::Quit, true); return; }
	const FString Line = GScript[GScriptLine++].TrimStartAndEnd();
	FString Cmd, Arg;
	if (!Line.Split(TEXT(" "), &Cmd, &Arg)) Cmd = Line;
	bool bOk = true;
	if (Cmd == TEXT("wait")) Wait = FCString::Atof(*Arg);
	else if (Cmd == TEXT("down")) SendKey(FKey(*Arg), true);
	else if (Cmd == TEXT("up")) SendKey(FKey(*Arg), false);
	else if (Cmd == TEXT("tap")) { SendKey(FKey(*Arg), true); GScript.Insert(TEXT("up ") + Arg, GScriptLine); Wait = 0.08f; }
	else if (Cmd == TEXT("mouse"))
	{
		FString X, Y;
		Arg.Split(TEXT(" "), &X, &Y);
		APlayerController* PC = CastChecked<APlayerController>(GetOwner());
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseX, IE_Axis, FCString::Atof(*X), 1));
		PC->InputKey(FInputKeyEventArgs::CreateSimulated(EKeys::MouseY, IE_Axis, FCString::Atof(*Y), 1));
	}
	else if (Cmd == TEXT("tp"))
	{
		// tp X Y yaw [Z], in metres. Lands on the ground, or on what is just below Z.
		TArray<FString> N;
		Arg.ParseIntoArray(N, TEXT(" "));
		ASuturePlayer* Me = CastChecked<ASuturePlayerController>(GetOwner())->Body();
		bOk = Me && N.Num() >= 2;
		if (bOk)
		{
			FVector At(FCString::Atof(*N[0]) * 100.f, FCString::Atof(*N[1]) * 100.f, 0.f);
			FHitResult Hit;
			if (GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, N.Num() > 3 ? FCString::Atof(*N[3]) * 100.f : 20000.f), At - FVector(0, 0, 20000), FCollisionObjectQueryParams(ECC_WorldStatic))) At = Hit.Location;
			Me->TeleportTo(At + FVector(0, 0, 100), N.Num() > 2 ? FRotator(0.f, FCString::Atof(*N[2]), 0.f) : Me->GetActorRotation(), false, true);
			if (N.Num() > 2) CastChecked<APlayerController>(GetOwner())->SetControlRotation(FRotator(-8.f, FCString::Atof(*N[2]), 0.f));
		}
	}
	else if (Cmd == TEXT("kill"))
	{
		// kill Id: ends the closest enemy of that kind, to test the quests quickly.
		const ASuturePlayerController* Mine = CastChecked<ASuturePlayerController>(GetOwner());
		ASutureEnemy* Best = nullptr;
		for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->IsAlive() && It->EnemyId == FName(*Arg) && (!Best || It->GetDistanceTo(Mine->GetPawn()) < Best->GetDistanceTo(Mine->GetPawn()))) Best = *It;
		bOk = Best != nullptr;
		if (Best) { Best->Health = 0.f; Best->Die(Mine->Body()); }
	}
	else if (Cmd == TEXT("around"))
	{
		// Names whatever solid touches the player.
		TArray<FOverlapResult> Hits;
		const APawn* Body = CastChecked<APlayerController>(GetOwner())->GetPawn();
		FCollisionQueryParams Q;
		Q.AddIgnoredActor(Body);
		if (Body) GetWorld()->OverlapMultiByChannel(Hits, Body->GetActorLocation(), FQuat::Identity, ECC_Camera, FCollisionShape::MakeSphere(FCString::Atof(*Arg)), Q);
		for (const FOverlapResult& H : Hits) UE_LOG(LogSuture, Display, TEXT("[AROUND] %s / %s blocks=%d at %s"), *GetNameSafe(H.GetActor()), *GetNameSafe(H.GetComponent()), H.bBlockingHit, H.GetComponent() ? *H.GetComponent()->GetComponentLocation().ToCompactString() : TEXT("-"));
	}
	else if (Cmd == TEXT("shot")) FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots") / Arg + TEXT(".png"), true, false);
	else if (Cmd == TEXT("click"))
	{
		TSharedPtr<SWidget> W = FindText(GEngine->GameViewport->GetWindow().ToSharedRef(), Arg, true);
		if (!W) W = FindText(GEngine->GameViewport->GetWindow().ToSharedRef(), Arg, false);
		bOk = W.IsValid();
		if (W)
		{
			const FGeometry& G = W->GetTickSpaceGeometry();
			const FVector2D At = FVector2D(G.LocalToAbsolute(G.GetLocalSize() * 0.5f));
			FSlateApplication& S = FSlateApplication::Get();
			const FPointerEvent Move(0, 0, At, At - FVector2D(1, 0), TSet<FKey>(), EKeys::Invalid, 0.f, FModifierKeysState());
			S.ProcessMouseMoveEvent(Move);
			const FPointerEvent E(0, 0, At, At, TSet<FKey>{ EKeys::LeftMouseButton }, EKeys::LeftMouseButton, 0.f, FModifierKeysState());
			S.ProcessMouseButtonDownEvent(nullptr, E);
			S.ProcessMouseButtonUpEvent(E);
		}
	}
	const ASuturePlayerController* PC = CastChecked<ASuturePlayerController>(GetOwner());
	const ASuturePlayer* P = PC->Body();
	UE_LOG(LogSuture, Display, TEXT("[SCRIPT] %s %s | map=%s screen=%d pos=%s yaw=%.0f speed=%.0f action=%d attack=%s stamina=%.0f flasks=%d lock=%d guard=%d eye=%s"), *Line, bOk ? TEXT("ok") : TEXT("NOT FOUND"), *GetWorld()->GetMapName(), int32(PC->GetScreen()),
		P ? *P->GetActorLocation().ToCompactString() : TEXT("-"), PC->GetControlRotation().Yaw, P ? P->GetVelocity().Size2D() : 0.f, P ? int32(P->GetLocalAction().Type) : -1, P ? *P->GetLocalAction().Attack.ToString() : TEXT("-"),
		P ? P->Stamina : 0.f, P ? P->Flasks : 0, P && P->GetLockTarget(), P && P->bBlocking, *PC->PlayerCameraManager->GetCameraLocation().ToCompactString());
}

USutureBot::USutureBot() { PrimaryComponentTick.bCanEverTick = true; }

void USutureBot::BeginPlay()
{
	Super::BeginPlay();
	const TCHAR* Cmd = FCommandLine::Get();
	FParse::Value(Cmd, TEXT("SutureBotBoss="), BossTest);
	FParse::Value(Cmd, TEXT("SutureBotLevel="), Levels);
	FParse::Value(Cmd, TEXT("SutureBotFrom="), StartAt);
	FParse::Value(Cmd, TEXT("SutureBotTime="), MaxTime);
	FParse::Value(Cmd, TEXT("SutureRecord="), Record);
	FParse::Value(Cmd, TEXT("SutureShots="), ShotEvery);
	FParse::Value(Cmd, TEXT("SutureBotSkill="), Skill);
	FString File, List;
	if (FParse::Value(Cmd, TEXT("SutureShow="), List, false)) List.ParseIntoArray(ShowList, TEXT(","));
	if (FParse::Value(Cmd, TEXT("SutureGallery="), List, false)) List.ParseIntoArray(GalleryList, TEXT(","));
	bShowOwnView = FCString::Strstr(Cmd, TEXT("-SutureShowView=1")) != nullptr;
	if (FParse::Value(Cmd, TEXT("SutureCams="), File) && FApp::CanEverRender()) FFileHelper::LoadFileToStringArray(Cams, *File);
	if (FParse::Value(Cmd, TEXT("SutureFilm="), File) && FApp::CanEverRender()) FFileHelper::LoadFileToStringArray(FilmLines, *File);
	FilmLines.RemoveAll([](const FString& L) { return L.TrimStartAndEnd().IsEmpty() || L.StartsWith(TEXT("#")); });
	Cams.RemoveAll([](const FString& L) { return L.TrimStartAndEnd().IsEmpty(); });
}

bool USutureBot::TakePictures(float Dt)
{
	if (Cams.IsEmpty()) return false;
	APlayerController* PC = CastChecked<APlayerController>(GetOwner());
	if (Age < 7.f) return true;
	CamTime += Dt;
	const bool bShot = Cam >= 0 && CamTime > 2.6f && CamTime - Dt <= 2.6f;
	if (Cam < 0 || CamTime > 3.f)
	{
		CamTime = 0.f;
		if (++Cam >= Cams.Num()) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); Cam = 0; Cams.Empty(); return true; }
		TArray<FString> V;
		Cams[Cam].ParseIntoArrayWS(V);
		if (V.Num() < 7) return true;
		if (!Camera) Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
		Camera->GetCameraComponent()->SetFieldOfView(FCString::Atof(*V[6]));
		Camera->SetActorLocationAndRotation(FVector(FCString::Atof(*V[1]), FCString::Atof(*V[2]), FCString::Atof(*V[3])), FRotator(FCString::Atof(*V[4]), FCString::Atof(*V[5]), 0.f));
	}
	if (PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
	if (bShot)
	{
		TArray<FString> V;
		Cams[Cam].ParseIntoArrayWS(V);
		UE_LOG(LogSuture, Display, TEXT("[CAM] %s %.1f ms"), *V[0], FApp::GetDeltaTime() * 1000.f);
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/cam_%s.png"), *V[0]), false, false);
	}
	return true;
}

bool USutureBot::Gallery(float Dt)
{
	if (GalleryList.IsEmpty()) return false;
	APlayerController* PC = CastChecked<APlayerController>(GetOwner());
	if (Age < 7.f || !PC->GetPawn()) return true;
	if (!Camera)
	{
		for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (It->Seal == 1) { ShowAt = It->GetActorLocation(); It->Destroy(); break; }
		for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (FVector::Dist2D(It->GetActorLocation(), ShowAt) < 5000.f) It->Destroy();
		Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
		Camera->GetCameraComponent()->SetFieldOfView(40.f);
		PC->GetPawn()->TeleportTo(ShowAt + FVector(-1500, 0, 100), FRotator::ZeroRotator, false, true);
	}
	if (PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
	ASutureEnemy* E = ShowTargets.IsEmpty() ? nullptr : ShowTargets[0].Get();
	if (!E)
	{
		if (ShowClass >= GalleryList.Num()) { GalleryList.Empty(); UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return true; }
		E = ASutureEnemy::Spawn(GetWorld(), FName(*GalleryList[ShowClass++]), FTransform(ShowAt), nullptr);
		if (!E) return true;
		E->bPassive = true;
		ShowTargets = { E };
		ShowTime = 0.f;
		ShowShot = 0;
	}
	ShowTime += Dt;
	const FSutureEnemyRow* Row = E->GetRow();
	const FSutureAttackRow* A = Row->Attacks.IsEmpty() ? nullptr : USutureData::Get(this)->Attack(Row->Attacks[0]);
	const float H = FMath::Max(Row->CapsuleHalfHeight, Row->CapsuleRadius * 1.5f);
	// Front, back, then the blow of the first attack.
	const FVector Eye = E->GetActorLocation() + FRotator(0, ShowShot == 1 ? 205.f : 28.f, 0).Vector() * H * 5.6f + FVector(0, 0, H * 0.55f);
	Camera->SetActorLocationAndRotation(Eye, (E->GetActorLocation() + FVector(0, 0, H * 0.12f) - Eye).Rotation());
	const float When[] = { 1.6f, 2.1f, 2.3f + (A ? A->Windup : 0.f) };
	if (A && ShowTime >= 2.25f && ShowTime - Dt < 2.25f) E->StartAction(ESutureActionType::Attack, Row->Attacks[0], 0.f);
	if (ShowShot < 3 && ShowTime >= When[ShowShot])
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/foe_%s_%d.png"), *E->EnemyId.ToString(), ShowShot), false, false);
		++ShowShot;
	}
	else if (ShowShot == 3 && ShowTime > When[2] + 0.3f) { E->Destroy(); ShowTargets.Empty(); }
	return true;
}

bool USutureBot::Show(float Dt)
{
	if (ShowList.IsEmpty()) return false;
	ASuturePlayerController* PC = CastChecked<ASuturePlayerController>(GetOwner());
	ASuturePlayer* P = PC->Body();
	ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
	if (Age < 7.f || !P || !PS || !PS->bReady) return true;
	if (!ShowTargets.IsEmpty() && Age < 11.f) return true;
	static const float At[] = { -0.4f, 0.02f, 0.1f, 0.2f, 0.35f, 0.6f, 0.95f, 1.5f };
	if (ShowTargets.IsEmpty())
	{
		// The stage is the first arena, without its boss.
		for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (It->Seal == 1) { ShowAt = It->GetActorLocation(); It->Destroy(); break; }
		for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (FVector::Dist2D(It->GetActorLocation(), ShowAt) < 5000.f) It->Destroy();
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, ShowAt + FVector(0, 0, 600), ShowAt - FVector(0, 0, 1500), FCollisionObjectQueryParams(ECC_WorldStatic))) ShowAt = Hit.Location + FVector(0, 0, 98);
		for (int32 i = 0; i < 3; ++i) if (ASutureEnemy* E = ASutureEnemy::Spawn(GetWorld(), "Soldat", FTransform(FRotator(0, 180, 0), ShowAt + FVector(300, (i - 1) * 190.f, 0)), nullptr)) { E->bPassive = true; ShowTargets.Add(E); }
		Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
		return true;
	}
	const FName Class(*ShowList[ShowClass]);
	const FSutureClassRow* Row = USutureData::Get(this)->Class(Class);
	if (!Row) { UE_LOG(LogSuture, Error, TEXT("[SHOW] unknown class %s"), *Class.ToString()); ShowList.Empty(); return true; }
	TArray<FName> Ids = Row->Light;
	Ids.Append({ Row->Heavy, Row->SkillA, Row->SkillB });
	ShowTime += Dt;
	const FSutureAttackRow* A = ShowAttack >= 0 ? USutureData::Get(this)->Attack(Ids[ShowAttack]) : nullptr;
	const float Since = A ? ShowTime - 0.5f - A->Windup : 0.f;
	if (!A || Since > 2.2f)
	{
		if (++ShowAttack >= Ids.Num())
		{
			ShowAttack = -1;
			if (++ShowClass >= ShowList.Num()) { ShowClass = 0; ShowList.Empty(); Cams.Empty(); UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); }
			return true;
		}
		A = USutureData::Get(this)->Attack(Ids[ShowAttack]);
		ShowTime = 0.f;
		ShowShot = 0;
		if (PS->Profile.Class != Class) { PS->Profile.Class = Class; P->ApplyProfile(true); }
		const bool bFar = A && (A->Type == ESutureAttackType::Projectile || (A->Type == ESutureAttackType::Area && A->Range > 0.f) || A->Lunge > 400.f);
		P->TeleportTo(ShowAt - FVector(bFar ? 330.f : 0.f, 0, 0), FRotator::ZeroRotator, false, true);
		P->CooldownEnds.Empty();
		for (int32 i = 0; i < ShowTargets.Num(); ++i) if (ASutureEnemy* E = ShowTargets[i].Get()) E->TeleportTo(ShowAt + FVector(i == 1 ? 210.f : 250.f, (i - 1) * 170.f, 0), FRotator(0, 180, 0), false, true);
		PC->SetControlRotation(FRotator(-12, 0, 0));
		P->SetLockTarget(ShowTargets[1].Get());
		const FVector Eye = ShowAt + (bFar ? FVector(-330, 640, 230) : FVector(-190, 430, 170));
		Camera->SetActorLocationAndRotation(Eye, (ShowAt + FVector(bFar ? 0.f : 110.f, 0, 40) - Eye).Rotation());
		Camera->GetCameraComponent()->SetFieldOfView(80.f);
		return true;
	}
	for (const TWeakObjectPtr<ASutureEnemy>& E : ShowTargets) if (E.IsValid()) E->Health = E->MaxHealth;
	P->Health = P->MaxHealth * 0.6f;
	P->Stamina = P->MaxStamina;
	P->Focus = P->MaxFocus;
	if (!bShowOwnView && PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
	if (ShowTime >= 0.5f && ShowTime - Dt < 0.5f && !P->StartAttack(Ids[ShowAttack])) UE_LOG(LogSuture, Error, TEXT("[SHOW] %s refused"), *Ids[ShowAttack].ToString());
	if (ShowShot < UE_ARRAY_COUNT(At) && Since >= FMath::Max(At[ShowShot], ShowShot == 0 ? -0.35f * A->Windup : -1.f))
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/show%s_%s_%d.png"), bShowOwnView ? TEXT("v") : TEXT(""), *Ids[ShowAttack].ToString(), ShowShot), false, false);
		++ShowShot;
	}
	return true;
}

FVector USutureBot::Ground(const FVector& At) const
{
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 900), At - FVector(0, 0, 2500), FCollisionObjectQueryParams(ECC_WorldStatic)) ? FVector(Hit.Location) : At;
}

void USutureBot::Roll(const FString& Name, float Dt)
{
	FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Film/%s_%04d.png"), *Name, FilmFrame++), false, false);
}

bool USutureBot::Film(float Dt)
{
	if (FilmLines.IsEmpty()) return false;
	ASuturePlayerController* PC = CastChecked<ASuturePlayerController>(GetOwner());
	ASuturePlayer* P = PC->Body();
	const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
	const bool bBossShot = FilmLines[FMath::Max(FilmLine, 0)].StartsWith(TEXT("boss"));
	if (Age < 9.f || !P || !PS || !PS->bReady) return !bBossShot;
	TArray<FString> V;
	FilmLines[FMath::Max(FilmLine, 0)].ParseIntoArrayWS(V);
	auto N = [&V](int32 i) { return V.IsValidIndex(i) ? FCString::Atof(*V[i]) : 0.f; };
	auto Vec = [&N](int32 i) { return FVector(N(i), N(i + 1), N(i + 2)); };
	const float Length = N(2);
	auto End = [&]
	{
		UE_LOG(LogSuture, Display, TEXT("[FILM] %s %d frames"), *V[1], FilmFrame);
		for (AActor* A : Extras) if (A) A->Destroy();
		Extras.Empty();
		FilmTime = 0.f;
		FilmFrame = 0;
		if (++FilmLine >= FilmLines.Num()) { FilmLines.Empty(); UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); }
	};
	if (bBossShot)
	{
		FilmLine = FMath::Max(FilmLine, 0);
		if (!PC->GetScene() && FilmFrame == 0) return false;
		Roll(V[1], Dt);
		if ((FilmTime += Dt) > Length) End();
		return false;
	}
	if (!Camera)
	{
		Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->bConstrainAspectRatio = false;
	}
	if (FilmLine < 0) FilmLine = 0;
	if (PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
	const bool bStart = FilmTime == 0.f;
	FilmTime += Dt;
	Camera->GetCameraComponent()->SetFieldOfView(N(3));
	P->Health = P->MaxHealth;
	P->Stamina = P->MaxStamina;
	P->Focus = P->MaxFocus;

	if (V[0] == TEXT("travel"))
	{
		constexpr float Settle = 3.f;
		const float K = FMath::Clamp((FilmTime - Settle) / Length, 0.f, 1.f);
		const FVector At = FMath::Lerp(Vec(4), Vec(9), K);
		Camera->SetActorLocationAndRotation(At, FMath::Lerp(FRotator(N(7), N(8), 0), FRotator(N(12), N(13), 0), K));
		if (bStart) { P->SetActorHiddenInGame(true); P->TeleportTo(Ground(Vec(4)) + FVector(0, 0, 110), FRotator::ZeroRotator, false, true); }
		if (FilmTime < Settle) return true;
		Roll(V[1], Dt);
		if (FilmTime >= Settle + Length) End();
		return true;
	}
	if (V[0] == TEXT("line"))
	{
		constexpr float Settle = 4.f;
		if (bStart)
		{
			FilmAt = Ground(FVector(N(4), N(5), P->GetActorLocation().Z + 3000.f));
			for (float Z = 9000.f; Z > -3000.f; Z -= 1500.f) { FHitResult Hit; if (GetWorld()->LineTraceSingleByObjectType(Hit, FVector(N(4), N(5), Z), FVector(N(4), N(5), Z - 1500.f), FCollisionObjectQueryParams(ECC_WorldStatic))) { FilmAt = Hit.Location; break; } }
			FilmTurn = FRotator(0, N(6), 0);
			P->SetActorHiddenInGame(true);
			P->TeleportTo(FilmAt + FilmTurn.RotateVector(FVector(-2500, 0, 200)), FilmTurn, false, true);
			for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (FVector::Dist2D(It->GetActorLocation(), FilmAt) < 6000.f) It->Destroy();
			TArray<FString> Who;
			V[8].ParseIntoArray(Who, TEXT(","));
			for (int32 i = 0; i < Who.Num(); ++i)
			{
				const float Row = i - (Who.Num() - 1) * 0.5f;
				const FVector At = Ground(FilmAt + FilmTurn.RotateVector(FVector(-FMath::Abs(Row) * 0.35f * N(7), Row * N(7), 0)));
				FActorSpawnParameters How;
				How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				if (ASuturePlayer* H = GetWorld()->SpawnActor<ASuturePlayer>(ASuturePlayer::StaticClass(), FTransform(FilmTurn + FRotator(0, -Row * 4.f, 0), At + FVector(0, 0, 96)), How)) { H->ShowAs(FName(*Who[i])); Extras.Add(H); }
			}
		}
		const float K = FMath::Max(0.f, FilmTime - Settle);
		const FVector Eye = FilmAt + FilmTurn.RotateVector(Vec(9) + Vec(15) * K);
		Camera->SetActorLocationAndRotation(Eye, (FilmAt + FilmTurn.RotateVector(Vec(12)) - Eye).Rotation());
		if (FilmTime < Settle) return true;
		Roll(V[1], Dt);
		if (FilmTime >= Settle + Length) End();
		return true;
	}
	// hit
	const FName Attack(*V[7]);
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Attack);
	if (!A) { UE_LOG(LogSuture, Error, TEXT("[FILM] unknown attack %s"), *V[7]); End(); return true; }
	constexpr float Settle = 2.6f;
	const float Start = Settle + FMath::Max(0.f, N(8) - A->Windup);
	if (bStart)
	{
		for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (It->Seal == int32(N(4))) FilmAt = It->GetActorLocation();
		FilmAt = Ground(FilmAt);
		FilmTurn = FRotator(0, N(5), 0);
		for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (FVector::Dist2D(It->GetActorLocation(), FilmAt) < 5000.f) It->Destroy();
		for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (FVector::Dist2D(It->GetActorLocation(), FilmAt) < 6000.f) It->Destroy();
		P->SetActorHiddenInGame(false);
		ASuturePlayerState* Own = PC->GetPlayerState<ASuturePlayerState>();
		if (Own->Profile.Class != FName(*V[6])) { Own->Profile.Class = FName(*V[6]); P->ApplyProfile(true); }
		P->CooldownEnds.Empty();
		P->TeleportTo(FilmAt + FVector(0, 0, 98), FilmTurn, false, true);
		PC->SetControlRotation(FilmTurn + FRotator(-12, 0, 0));
		const bool bFar = A->Type == ESutureAttackType::Projectile || A->Type == ESutureAttackType::Pull || (A->Type == ESutureAttackType::Area && A->Range > 0.f) || A->Lunge > 400.f;
		for (int32 i = 0; i < 3; ++i)
		{
			const FVector At = Ground(FilmAt + FilmTurn.RotateVector(FVector((bFar ? 620.f : 260.f) + (i == 1 ? 0.f : 60.f), (i - 1) * 190.f, 0)));
			if (ASutureEnemy* E = ASutureEnemy::Spawn(GetWorld(), FName(*V[9]), FTransform(FilmTurn + FRotator(0, 180, 0), At + FVector(0, 0, 98)), nullptr)) { E->bPassive = true; Extras.Add(E); }
		}
		if (Extras.Num() > 1) P->SetLockTarget(Cast<ASutureCharacter>(Extras[1]));
	}
	if (FilmTime >= Start && FilmTime - Dt < Start && !P->StartAttack(Attack)) UE_LOG(LogSuture, Error, TEXT("[FILM] %s refused"), *V[7]);
	const float Open = Start + A->Windup - N(8);
	const float K = FMath::Max(0.f, FilmTime - Open);
	const FVector Eye = FilmAt + FilmTurn.RotateVector(Vec(10) + Vec(16) * K);
	Camera->SetActorLocationAndRotation(Eye, (FilmAt + FilmTurn.RotateVector(Vec(13)) - Eye).Rotation());
	if (FilmTime < Open) return true;
	Roll(V[1], Dt);
	if (FilmTime >= Open + Length) End();
	return true;
}

ASutureCharacter* USutureBot::FindEnemy(ASuturePlayer* P)
{
	ASutureCharacter* Best = nullptr;
	float BestD = 1300.f;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsAlive() || It->IsHidden()) continue;
		const bool bBoss = It->GetRow() && It->GetRow()->bBoss;
		if (It->bDormant || It->IsHarmless() || Ignored.Contains(*It)) continue;
		FHitResult Wall;
		if (!bBoss && *It != Foe && GetWorld()->LineTraceSingleByObjectType(Wall, P->GetAimLocation(), It->GetAimLocation(), FCollisionObjectQueryParams(ECC_WorldStatic))) continue;
		const float D = FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) * (bBoss ? 0.4f : 1.f);
		if (D < BestD) { BestD = D; Best = *It; }
	}
	// Give up on an enemy that neither side can reach.
	if (Best && (Best != Foe || Best->Health != FoeHealth)) { Foe = Best; FoeHealth = Best->Health; FoeSince = Age; }
	else if (Best && Age - FoeSince > 25.f && !Cast<ASutureEnemy>(Best)->GetRow()->bBoss)
	{
		UE_LOG(LogSuture, Display, TEXT("[BOT] Gives up on %s at %s"), *Cast<ASutureEnemy>(Best)->EnemyId.ToString(), *Best->GetActorLocation().ToCompactString());
		Ignored.Add(Best);
		return nullptr;
	}
	return Best;
}

void USutureBot::Walk(ASuturePlayer* P, const FVector& To, float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	APlayerController* PC = CastChecked<APlayerController>(GetOwner());
	const FVector Dir = (To - P->GetActorLocation()).GetSafeNormal2D();
	if (!P->GetLockTarget()) PC->SetControlRotation(FMath::RInterpTo(PC->GetControlRotation(), FRotator(-12.f, Dir.Rotation().Yaw, 0.f), Dt, 5.f));
	Stuck = P->GetVelocity().Size2D() < 60.f && !P->IsBusy() ? Stuck + Dt : 0.f;
	if (Stuck > 0.7f) { Side = FMath::RandBool() ? 1.f : -1.f; SideUntil = Now + 1.1f; Stuck = 0.f; }
	FVector Want = Dir;
	if (Now < SideUntil) Want = (Dir * 0.15f + FVector::CrossProduct(FVector::UpVector, Dir) * Side).GetSafeNormal();
	else
	{
		// Turn away from walls: take the free direction closest to the wanted one.
		FCollisionQueryParams Q;
		for (TActorIterator<ASutureCharacter> It(GetWorld()); It; ++It) Q.AddIgnoredActor(*It);
		const FVector From = P->GetActorLocation() + FVector(0, 0, 25);
		const float Ahead = FMath::Min(330.f, float(FVector::Dist2D(To, P->GetActorLocation())));
		for (const float Turn : { 0.f, 22.f, 45.f, 68.f, 90.f, 115.f })
		{
			bool bFree = false;
			for (const float Sign : { Side, -Side })
			{
				const FVector Try = Dir.RotateAngleAxis(Turn * Sign, FVector::UpVector);
				FHitResult Hit;
				const bool bHit = GetWorld()->SweepSingleByObjectType(Hit, From, From + Try * Ahead + FVector(0, 0, 30), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(38.f, 60.f), Q);
				if (bHit && Hit.ImpactNormal.Z < 0.6f) continue;
				Want = Try;
				if (Turn > 0.f) Side = Sign;
				bFree = true;
				break;
			}
			if (bFree) break;
		}
	}
	const FRotator Yaw(0.f, PC->GetControlRotation().Yaw, 0.f);
	const FVector Local = Yaw.UnrotateVector(Want);
	P->Move(FVector2D(Local.Y, Local.X));
}

void USutureBot::Explore(ASuturePlayer* P, float Dt)
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	ASutureRoute* Route = nullptr;
	for (TActorIterator<ASutureRoute> It(GetWorld()); It; ++It) Route = *It;
	if (!Route || Route->Points.IsEmpty()) return;
	// Clients follow the host, so that the party stays together.
	if (!GetOwner()->HasAuthority())
	{
		for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
		{
			if (*It == P || !It->IsAlive()) continue;
			if (FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) > 420.f) { P->SetSprint(false); Walk(P, It->GetActorLocation(), Dt); return; }
		}
		return;
	}
	if (Waypoint >= Route->Points.Num()) return;
	if (StartAt > 0)
	{
		// Starts part of the way along, with the seals met before that point broken.
		Waypoint = FMath::Min(StartAt, Route->Points.Num() - 1);
		StartAt = 0;
		ProgressAt = Age;
		for (int32 i = 0; i < Waypoint; ++i) if (Route->Goals[i] > 0) GetWorld()->GetGameState<ASutureGameState>()->Seals |= 1 << Route->Goals[i];
		for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) It->TeleportTo(Route->Points[Waypoint] + FVector(0, 0, 200), It->GetActorRotation(), false, true);
		return;
	}
	if (bWasDead)
	{
		// Back at an anchor: rejoin the route at the closest point already visited.
		bWasDead = false;
		float Best = MAX_flt;
		for (int32 i = 0, Last = Waypoint; i <= Last; ++i)
		{
			const float D = FVector::Dist2D(Route->Points[i], P->GetActorLocation());
			if (D < Best + 100.f) { Best = FMath::Min(Best, D); Waypoint = i; }
		}
		ProgressAt = Age;
		UE_LOG(LogSuture, Display, TEXT("[BOT] Rejoins the route at waypoint %d"), Waypoint);
	}
	if (GS->bInCombat) ProgressAt = FMath::Max(ProgressAt, Age - 30.f);
	if (Age - ProgressAt > 60.f)
	{
		ProgressAt = Age;
		++Teleports;
		UE_LOG(LogSuture, Warning, TEXT("[BOT] Stuck at %s, moved to waypoint %d"), *P->GetActorLocation().ToCompactString(), Waypoint);
		P->TeleportTo(Route->Points[Waypoint] + FVector(0, 0, 150), P->GetActorRotation(), false, true);
	}
	const FVector To = Route->Points[Waypoint];
	const int32 Goal = Route->Goals.IsValidIndex(Waypoint) ? Route->Goals[Waypoint] : 0;
	const float D = FVector::Dist2D(To, P->GetActorLocation());
	if (D < 260.f)
	{
		if (Goal > 0 && !GS->HasSeal(Goal)) return;
		++Waypoint;
		ProgressAt = Age;
		UE_LOG(LogSuture, Display, TEXT("[BOT] Waypoint %d/%d"), Waypoint, Route->Points.Num());
		if (ASutureAnchor* A = P->FindAnchor(); A && !GS->bInCombat) P->Interact();
		return;
	}
	Walk(P, To, Dt);
}

void USutureBot::Fight(ASuturePlayer* P, ASutureCharacter* E, float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	const FSutureClassRow* Row = P->GetClassRow();
	if (!Row) return;
	if (P->GetLockTarget() != E) P->SetLockTarget(E);
	const float Gap = FVector::Dist2D(E->GetActorLocation(), P->GetActorLocation()) - E->GetCapsuleComponent()->GetScaledCapsuleRadius() - 38.f;

	// React to a blow that is about to land.
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It)
	{
		const FSutureAttackRow* A = It->GetAttackRow();
		if (!A || !It->IsAlive() || It->GetLocalAction().Type != ESutureActionType::Attack) continue;
		const float Until = A->Windup - It->GetActionElapsed();
		const float Reach = FMath::Max3(A->Range + A->Lunge, A->Radius, A->Speed > 0.f ? 1500.f : 0.f) + 160.f;
		if (Until < 0.f || Until > 0.16f || FVector::Dist2D(It->GetActorLocation(), P->GetActorLocation()) > Reach + It->GetCapsuleComponent()->GetScaledCapsuleRadius()) continue;
		if (LastThreat == *It && Reacted == It->GetLocalAction().Serial) continue;
		LastThreat = *It;
		Reacted = It->GetLocalAction().Serial;
		if (FMath::FRand() > Skill) continue;
		if (A->bParryable && FMath::FRand() < 0.35f) { P->SetGuard(true); GuardUntil = Now + 0.35f; }
		else
		{
			const FVector2D Way = FMath::RandBool() ? FVector2D(1.f, 0.2f) : FVector2D(-1.f, 0.2f);
			P->Move(Way);
			P->Request(ESutureInput::Dodge);
		}
		return;
	}
	if (GuardUntil > 0.f && Now > GuardUntil) { P->SetGuard(false); GuardUntil = 0.f; }
	if (P->IsBusy() || GuardUntil > 0.f) return;

	if (P->Health < P->MaxHealth * 0.45f && P->Flasks > 0 && !E->GetAttackRow())
	{
		P->Request(ESutureInput::Heal);
		return;
	}
	const FSutureAttackRow* Light = USutureData::Get(this)->Attack(Row->Light[0]);
	const float Reach = Light && Light->Type == ESutureAttackType::Projectile ? 750.f : (Light ? Light->Range * 0.75f + Light->Lunge * 0.6f : 150.f);
	if (P->Stamina < 25.f)
	{
		P->Move(FVector2D(Side, -0.6f));
		return;
	}
	if (Gap > Reach) { Walk(P, E->GetActorLocation(), Dt); return; }
	if (Reach > 500.f && Gap < 260.f) P->Move(FVector2D(Side * 0.6f, -1.f));
	if (Now < NextAct) { P->Move(FVector2D(Side * 0.7f, 0.f)); return; }
	NextAct = Now + FMath::FRandRange(0.02f, 0.25f);
	if (FMath::FRand() < 0.06f) Side = -Side;
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Row->SkillA);
	const FSutureAttackRow* B = USutureData::Get(this)->Attack(Row->SkillB);
	const float Roll = FMath::FRand();
	ESutureInput Choice = ESutureInput::Light;
	if (B && P->Focus >= B->Focus && P->GetCooldown(Row->SkillB) <= 0.f && Roll < 0.4f) Choice = ESutureInput::SkillB;
	else if (A && P->Focus >= A->Focus && P->GetCooldown(Row->SkillA) <= 0.f && Roll < 0.65f) Choice = ESutureInput::SkillA;
	else if (Roll > 0.85f) Choice = ESutureInput::Heavy;
	P->Request(Choice);
	if (P->GetLocalAction().Type == ESutureActionType::Attack) UsedAttacks.Add(P->GetLocalAction().Attack);
}

void USutureBot::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	Age += Dt;
	if (Record > 0.f && Age > 0.5f)
	{
		if (!bRecording) { bRecording = true; UAudioMixerBlueprintLibrary::StartRecordingOutput(this, Record); }
		else if ((Record -= Dt) <= 0.f) UAudioMixerBlueprintLibrary::StopRecordingOutput(this, EAudioRecordingExportType::WavFile, USutureGameInstance::Get(this)->SaveSlot, FString());
	}
	if (Film(Dt)) return;
	if (TakePictures(Dt) || Show(Dt) || Gallery(Dt)) return;
	// Watch the entrance of a boss like everybody else.
	const bool bWatching = CastChecked<ASuturePlayerController>(GetOwner())->GetScene() != nullptr;
	ASuturePlayerController* PC = CastChecked<ASuturePlayerController>(GetOwner());
	ASuturePlayer* P = PC->Body();
	ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
	if (Age > 12.f) { ++Frames; FrameTime += FApp::GetDeltaTime(); WorstFrame = FMath::Max(WorstFrame, float(FApp::GetDeltaTime())); }

	if (ShotEvery > 0.f && Age > NextShot && FApp::CanEverRender())
	{
		NextShot = Age + ShotEvery;
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/%s_%05d.png"), *USutureGameInstance::Get(this)->SaveSlot, int32(Age * 10.f)), true, false);
	}
	if (!P || !GS || !PS) return;

	if (!bReady && PS->bReady)
	{
		bReady = true;
		if (GetOwner()->HasAuthority())
		{
			if (BossTest > 0)
			{
				// Earlier seals count as broken, so that the last arena can open.
				if (BossTest == 4) for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (!It->bNeedsSeals) GS->Seals |= 1 << It->Seal;
			}
		}
	}
	if (GetOwner()->HasAuthority() && bReady && Levels > 0 && Age > 3.f)
	{
		for (APlayerState* Any : GS->PlayerArray)
		{
			ASuturePlayerState* S = Cast<ASuturePlayerState>(Any);
			if (!S || !S->bReady || S->Profile.Vitality == Levels) continue;
			S->Profile.Vitality = S->Profile.Endurance = S->Profile.Power = S->Profile.Will = Levels;
			if (ASuturePlayer* B = Cast<ASuturePlayer>(S->GetPawn())) B->ApplyProfile(true);
		}
	}
	if (GetOwner()->HasAuthority() && BossTest > 0 && Age > 10.f)
	{
		// Wait for the party, then place everyone at the edge of the arena.
		int32 Want = 1;
		FParse::Value(FCommandLine::Get(), TEXT("SutureBotParty="), Want);
		if (GS->PartySize >= Want && !GS->ActiveBoss && !GS->HasSeal(BossTest))
		{
			for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It)
			{
				if (It->Seal != BossTest || It->IsActive()) continue;
				int32 i = 0;
				for (TActorIterator<ASuturePlayer> B(GetWorld()); B; ++B)
				{
					if (!B->IsAlive()) continue;
					FVector At = It->GetActorLocation() + FRotator(0.f, 25.f * i++, 0.f).Vector() * (It->Radius - 500.f);
					FHitResult Hit;
					if (GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 900), At - FVector(0, 0, 1500), FCollisionObjectQueryParams(ECC_WorldStatic))) At = Hit.Location + FVector(0, 0, 100);
					B->TeleportTo(At, FRotator::ZeroRotator, false, true);
				}
			}
		}
	}

	if (Age > NextLog)
	{
		NextLog = Age + 10.f;
		UE_LOG(LogSuture, Display, TEXT("[BOT] t=%.0f %s hp=%.0f/%.0f st=%.0f fo=%.0f flasks=%d pos=%s boss=%s %.0f/%.0f combat=%d party=%d deaths=%d attacks=%d fps=%.1f foe=%s"),
			Age, *PS->Profile.Class.ToString(), P->Health, P->MaxHealth, P->Stamina, P->Focus, P->Flasks, *P->GetActorLocation().ToCompactString(),
			GS->ActiveBoss ? *GS->ActiveBoss->EnemyId.ToString() : TEXT("-"), GS->ActiveBoss ? GS->ActiveBoss->Health : 0.f, GS->ActiveBoss ? GS->ActiveBoss->MaxHealth : 0.f,
			GS->bInCombat, GS->PartySize, PS->Deaths, UsedAttacks.Num(), FrameTime > 0.f ? Frames / FrameTime : 0.f, *GetNameSafe(Foe.Get()));
	}
	const bool bWon = BossTest > 0 ? GS->HasSeal(BossTest) && Age > 15.f : GS->bVictory;
	if (!bEnded && (bWon || (MaxTime > 0.f && Age > MaxTime)))
	{
		bEnded = true;
		TArray<FString> Used;
		for (const FName N : UsedAttacks) Used.Add(N.ToString());
		UE_LOG(LogSuture, Display, TEXT("[RESULT] won=%d class=%s boss=%d time=%.0f deaths=%d party=%d fps=%.1f worst=%.0fms moved=%d attacks=%s"), bWon, *PS->Profile.Class.ToString(), BossTest, Age, PS->Deaths, GS->PartySize,
			FrameTime > 0.f ? Frames / FrameTime : 0.f, WorstFrame * 1000.f, Teleports, *FString::Join(Used, TEXT(",")));
		MaxTime = Age + 4.f;
		return;
	}
	if (bEnded)
	{
		if (Age > MaxTime) UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true);
		return;
	}
	if (bWatching) return;
	if (!P->IsAlive()) { bWasDead = true; return; }
	if (P->GetLocalAction().Type == ESutureActionType::Rest) { P->Interact(); return; }
	if (ASutureCharacter* E = FindEnemy(P)) Fight(P, E, Dt);
	else
	{
		if (P->GetLockTarget()) P->SetLockTarget(nullptr);
		if (GuardUntil > 0.f) { P->SetGuard(false); GuardUntil = 0.f; }
		if (P->Health < P->MaxHealth * 0.5f && P->Flasks > 0) P->Request(ESutureInput::Heal);
		if (BossTest == 0) Explore(P, Dt);
	}
}
