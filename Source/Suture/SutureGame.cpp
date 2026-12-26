#include "SutureGame.h"
#include "SutureStage.h"
#include "SutureBot.h"
#include "SutureCinematic.h"
#include "SutureEnemy.h"
#include "SutureBoss.h"
#include "SutureFx.h"
#include "SutureLife.h"
#include "SutureStyle.h"
#include "SuturePlayer.h"
#include "SutureUI.h"
#include "SutureWorld.h"
#include "AudioDevice.h"
#include "Components/AudioComponent.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "EngineUtils.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameUserSettings.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Framework/Application/SlateApplication.h"
#include "Kismet/GameplayStatics.h"
#include "MoviePlayer.h"
#include "Net/UnrealNetwork.h"
#include "OnlineSessionSettings.h"
#include "OnlineSubsystem.h"
#include "OnlineSubsystemUtils.h"
#include "Online/OnlineSessionNames.h"
#include "Sound/SoundBase.h"
#include "Engine/UserInterfaceSettings.h"
#include "Rendering/SlateRenderer.h"
#include "Widgets/SWeakWidget.h"

// --- Data ------------------------------------------------------------------

void USutureData::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	auto Load = [](const TCHAR* Name)
	{
		UDataTable* T = LoadObject<UDataTable>(nullptr, *FString::Printf(TEXT("/Game/Data/%s.%s"), Name, Name));
		if (!T) UE_LOG(LogSuture, Error, TEXT("Data table %s is missing"), Name);
		return T;
	};
	Attacks = Load(TEXT("DT_Attacks"));
	if (Attacks) for (const TPair<FName, uint8*>& Pair : Attacks->GetRowMap()) reinterpret_cast<FSutureAttackRow*>(Pair.Value)->Id = Pair.Key;
	Locos = Load(TEXT("DT_Locos"));
	Classes = Load(TEXT("DT_Classes"));
	Enemies = Load(TEXT("DT_Enemies"));
	Difficulties = Load(TEXT("DT_Difficulties"));
	Npcs = Load(TEXT("DT_Npcs"));
	Quests = Load(TEXT("DT_Quests"));
	for (UDataTable* T : { Attacks.Get(), Locos.Get(), Enemies.Get() })
	{
		if (!T) continue;
		// Rows only hold soft pointers. Loading them all here avoids hitches in a fight.
		for (const TPair<FName, uint8*>& Row : T->GetRowMap())
			for (TFieldIterator<FSoftObjectProperty> It(T->GetRowStruct()); It; ++It)
				if (T == Enemies && It->GetFName() != "Intro") continue;
				else if (UObject* O = It->GetPropertyValue_InContainer(Row.Value).LoadSynchronous()) Keep.AddUnique(O);
	}
}

USutureData* USutureData::Get(const UObject* World)
{
	return World->GetWorld()->GetGameInstance()->GetSubsystem<USutureData>();
}

template <typename T> static const T* SutureRow(const UDataTable* Table, FName Id)
{
	return Table && !Id.IsNone() ? Table->FindRow<T>(Id, TEXT("Suture"), false) : nullptr;
}
const FSutureAttackRow* USutureData::Attack(FName Id) const { return SutureRow<FSutureAttackRow>(Attacks, Id); }
const FSutureLocoRow* USutureData::Loco(FName Id) const { return SutureRow<FSutureLocoRow>(Locos, Id); }
const FSutureClassRow* USutureData::Class(FName Id) const { return SutureRow<FSutureClassRow>(Classes, Id); }
const FSutureEnemyRow* USutureData::Enemy(FName Id) const { return SutureRow<FSutureEnemyRow>(Enemies, Id); }
const FSutureDifficultyRow* USutureData::Difficulty(FName Id) const { return SutureRow<FSutureDifficultyRow>(Difficulties, Id); }
const FSutureNpcRow* USutureData::Npc(FName Id) const { return SutureRow<FSutureNpcRow>(Npcs, Id); }
const FSutureQuestRow* USutureData::Quest(FName Id) const { return SutureRow<FSutureQuestRow>(Quests, Id); }
TArray<FName> USutureData::QuestIds() const { return Quests ? Quests->GetRowNames() : TArray<FName>(); }
TArray<FName> USutureData::ClassIds() const { return Classes ? Classes->GetRowNames() : TArray<FName>(); }

// --- Game instance ---------------------------------------------------------

USutureGameInstance* USutureGameInstance::Get(const UObject* World) { return World->GetWorld()->GetGameInstance<USutureGameInstance>(); }

void USutureGameInstance::Init()
{
	Super::Init();
	FParse::Value(FCommandLine::Get(), TEXT("SutureSlot="), SaveSlot);
	bBot = FParse::Param(FCommandLine::Get(), TEXT("SutureBot"));
	Save = Cast<USutureSave>(UGameplayStatics::LoadGameFromSlot(SaveSlot, 0));
	if (!Save)
	{
		Save = Cast<USutureSave>(UGameplayStatics::CreateSaveGameObject(USutureSave::StaticClass()));
		SetPreset("Dur");
	}
	FString Class, Preset;
	if (FParse::Value(FCommandLine::Get(), TEXT("SutureClass="), Class)) Save->LastClass = FName(*Class);
	if (FParse::Value(FCommandLine::Get(), TEXT("SutureDiff="), Preset)) SetPreset(FName(*Preset));
	if (FString Skin; FParse::Value(FCommandLine::Get(), TEXT("SutureSkin="), Skin, false)) Profile().Skin = FSutureSkin::Parse(Skin);
	UE_LOG(LogSuture, Display, TEXT("[SKIN] save %s: %s wears %s"), *SaveSlot, *Save->LastClass.ToString(), *GetSkin(Save->LastClass).ToString());
	int32 Quality = 0;
	if (FParse::Value(FCommandLine::Get(), TEXT("SutureQuality="), Quality)) SetGrade(Quality);
	GetEngine()->OnNetworkFailure().AddUObject(this, &USutureGameInstance::OnNetworkFailure);
	GetEngine()->OnTravelFailure().AddUObject(this, &USutureGameInstance::OnTravelFailure);
	if (FApp::CanEverRender() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().RegisterInputPreProcessor(FSutureInput::Get());
		FCoreUObjectDelegates::PreLoadMap.AddUObject(this, &USutureGameInstance::OnPreLoadMap);
	}
}

void USutureGameInstance::Shutdown()
{
	Store();
	FCoreUObjectDelegates::PreLoadMap.RemoveAll(this);
	if (FSlateApplication::IsInitialized()) FSlateApplication::Get().UnregisterInputPreProcessor(FSutureInput::Get());
	SutureUI::Forget();
	Super::Shutdown();
}

void USutureGameInstance::OnPreLoadMap(const FString&)
{
	if (!IsMoviePlayerEnabled() || !Save) return;
	FLoadingScreenAttributes Look;
	Look.bAutoCompleteWhenLoadingCompletes = true;
	Look.bMoviesAreSkippable = false;
	Look.MinimumLoadingScreenDisplayTime = bBot ? -1.f : 1.2f;
	Look.WidgetLoadingScreen = MakeSutureLoading(Save);
	GetMoviePlayer()->SetupLoadingScreen(Look);
}

void USutureGameInstance::Store() { if (Save) UGameplayStatics::SaveGameToSlot(Save, SaveSlot, 0); }

FSutureProfile& USutureGameInstance::Profile()
{
	FSutureProfile& P = Save->Profiles.FindOrAdd(Save->LastClass);
	P.Class = Save->LastClass;
	P.Name = Save->PlayerName;
	return P;
}

FSutureSkin USutureGameInstance::GetSkin(FName Class) const
{
	const FSutureProfile* P = Save ? Save->Profiles.Find(Class) : nullptr;
	FSutureSkin S = P ? P->Skin : FSutureSkin();
	S.Clamp();
	return S;
}

void USutureGameInstance::SetSkin(FName Class, const FSutureSkin& In)
{
	if (!Save || Class.IsNone()) return;
	FSutureSkin Skin = In;
	Skin.Clamp();
	FSutureProfile& P = Save->Profiles.FindOrAdd(Class);
	P.Class = Class;
	if (P.Skin != Skin) { P.Skin = Skin; Store(); }
	ASuturePlayerController* PC = Cast<ASuturePlayerController>(GetFirstLocalPlayerController());
	if (!PC) return;
	if (ASutureStage* S = ASutureStage::Find(PC); S && S->GetShown() == Class) S->Preview(Skin);
	// Always restored on the body, since a preview may have changed it.
	const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
	if (!PS || !PS->bReady || PS->Profile.Class != Class) return;
	if (ASuturePlayer* B = PC->Body()) B->PreviewSkin(Skin);
	PC->ServerSkin(Skin);
}

void USutureGameInstance::Keep(const FSutureProfile& P)
{
	const FSutureSkin Mine = GetSkin(P.Class);
	FSutureProfile& To = Save->Profiles.FindOrAdd(P.Class);
	To = P;
	To.Skin = Mine;
}

void USutureGameInstance::SetPreset(FName Id)
{
	const FSutureDifficultyRow* Row = GetSubsystem<USutureData>()->Difficulty(Id);
	if (!Row) return;
	FSutureDifficulty& D = Save->Difficulty;
	D.Preset = Id;
	D.EnemyDamage = Row->EnemyDamage;
	D.EnemyHealth = Row->EnemyHealth;
	D.ParryWindow = Row->ParryWindow;
	D.HealthPerPlayer = Row->HealthPerPlayer;
	D.DamagePerPlayer = Row->DamagePerPlayer;
	D.PoisePerPlayer = Row->PoisePerPlayer;
}

void USutureGameInstance::ApplySettings()
{
	ApplyPicture();
	ApplyLook();
	ApplySound();
}

int32 USutureGameInstance::Level(int32 Group) const { return Save->Options.Levels.IsValidIndex(Group) ? Save->Options.Levels[Group] : Save->Quality; }

int32 USutureGameInstance::Grade() const
{
	for (int32 i = 1; i < 9; ++i) if (Level(i) != Level(0)) return 4;
	return Level(0);
}

void USutureGameInstance::SetGrade(int32 Grade)
{
	static const float Scales[4] = { 0.6f, 0.75f, 0.85f, 1.f };
	Save->Quality = FMath::Clamp(Grade, 0, 3);
	Save->Options.Levels.Reset();
	Save->Options.RenderScale = Scales[Save->Quality];
	ApplyPicture();
}

void USutureGameInstance::ApplyPicture()
{
	UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!S || !FApp::CanEverRender()) return;
	const FSutureOptions& O = Save->Options;
	S->SetOverallScalabilityLevel(Save->Quality);
	S->SetViewDistanceQuality(Level(0));
	S->SetAntiAliasingQuality(Level(1));
	S->SetShadowQuality(Level(2));
	S->SetGlobalIlluminationQuality(Level(3));
	S->SetReflectionQuality(Level(4));
	S->SetTextureQuality(Level(5));
	S->SetVisualEffectQuality(Level(6));
	S->SetFoliageQuality(Level(7));
	S->SetPostProcessingQuality(Level(8));
	S->SetShadingQuality(Level(8));
	S->SetResolutionScaleValueEx(FMath::Clamp(O.RenderScale, 0.5f, 1.f) * 100.f);
	S->SetVSyncEnabled(O.bVSync);
	S->SetFrameRateLimit(float(O.FpsLimit));
	S->ApplyNonResolutionSettings();
}

void USutureGameInstance::ApplyLook()
{
	if (!GEngine || !FApp::CanEverRender()) return;
	const FSutureOptions& O = Save->Options;
	GEngine->DisplayGamma = 2.2f * FMath::Clamp(O.Brightness, 0.5f, 2.f);
	if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Tonemapper.Sharpen"))) V->Set(O.Sharpness, ECVF_SetByGameOverride);
	GetMutableDefault<UUserInterfaceSettings>()->ApplicationScale = 1.4f * FMath::Clamp(O.UiScale, 0.5f, 1.5f);
	if (FSlateApplication::IsInitialized())
	{
		static const EColorVisionDeficiency Kinds[4] = { EColorVisionDeficiency::NormalVision, EColorVisionDeficiency::Deuteranope, EColorVisionDeficiency::Protanope, EColorVisionDeficiency::Tritanope };
		const int32 Kind = FMath::Clamp(O.ColorVision, 0, 3);
		FSlateApplication::Get().GetRenderer()->SetColorVisionDeficiencyType(Kinds[Kind], Kind ? FMath::RoundToInt32(O.ColorVisionPower * 10.f) : 0, Kind > 0, false);
	}
	USutureFxLib::Glare = O.bCalmFlashes ? 0.35f : 1.f;
}

void USutureGameInstance::ApplySound()
{
	const FSutureOptions& O = Save->Options;
	USutureFxLib::Loudness = O.Effects;
	FApp::SetUnfocusedVolumeMultiplier(O.bPlayInBackground ? 1.f : 0.f);
	if (FAudioDeviceHandle Device = GetWorld() ? GetWorld()->GetAudioDevice() : FAudioDeviceHandle())
	{
		float Volume = Save->MasterVolume;
		FParse::Value(FCommandLine::Get(), TEXT("SutureVolume="), Volume);
		Device->SetTransientPrimaryVolume(Volume);
	}
}

void USutureGameInstance::Host(bool bNewWorld)
{
	LastError.Reset();
	if (bNewWorld)
	{
		Save->Seals = 0;
		Save->Met = 0;
		// A first game starts in the training camp. Test bots go straight to the route.
		Save->Anchor = Save->bTutorialDone || bBot ? FName("Lande") : FName("Seuil");
		Save->LitAnchors.Reset();
		Save->Quests.Reset();
	}
	Store();
	FString Map = TEXT("ValCousu");
	FParse::Value(FCommandLine::Get(), TEXT("SutureMap="), Map);
	UGameplayStatics::OpenLevel(this, FName(TEXT("/Game/Maps/") + Map), true, TEXT("listen"));
	CreateLanSession();
}

void USutureGameInstance::CreateLanSession()
{
	IOnlineSessionPtr Sessions = Online::GetSessionInterface(GetWorld());
	if (!Sessions.IsValid()) return;
	if (Sessions->GetNamedSession(NAME_GameSession)) Sessions->DestroySession(NAME_GameSession);
	FOnlineSessionSettings S;
	S.bIsLANMatch = true;
	S.bShouldAdvertise = true;
	S.NumPublicConnections = 4;
	S.bAllowJoinInProgress = true;
	S.Set(FName("SUTURE_NAME"), Save->PlayerName, EOnlineDataAdvertisementType::ViaOnlineService);
	Sessions->CreateSession(0, NAME_GameSession, S);
}

void USutureGameInstance::FindLanGames(TFunction<void(const TArray<FSutureLanGame>&)> Done)
{
	IOnlineSessionPtr Sessions = Online::GetSessionInterface(GetWorld());
	if (!Sessions.IsValid()) { Done({}); return; }
	Search = MakeShared<FOnlineSessionSearch>();
	Search->bIsLanQuery = true;
	Search->MaxSearchResults = 20;
	Search->TimeoutInSeconds = 4.f;
	Sessions->ClearOnFindSessionsCompleteDelegate_Handle(SearchHandle);
	SearchHandle = Sessions->AddOnFindSessionsCompleteDelegate_Handle(FOnFindSessionsCompleteDelegate::CreateWeakLambda(this, [this, Done](bool)
	{
		// Clearing the delegate below destroys this lambda and what it captured, so work on copies.
		const TFunction<void(const TArray<FSutureLanGame>&)> Report = Done;
		const TSharedPtr<FOnlineSessionSearch> Result = Search;
		TArray<FSutureLanGame> Out;
		IOnlineSessionPtr S = Online::GetSessionInterface(GetWorld());
		if (Result) for (const FOnlineSessionSearchResult& R : Result->SearchResults)
		{
			FSutureLanGame G;
			R.Session.SessionSettings.Get(FName("SUTURE_NAME"), G.Name);
			G.Players = R.Session.SessionSettings.NumPublicConnections - R.Session.NumOpenPublicConnections;
			if (S.IsValid() && S->GetResolvedConnectString(R, NAME_GamePort, G.Address)) Out.Add(G);
		}
		if (S.IsValid()) S->ClearOnFindSessionsCompleteDelegate_Handle(SearchHandle);
		Report(Out);
	}));
	Sessions->FindSessions(0, Search.ToSharedRef());
}

void USutureGameInstance::Join(const FString& Address)
{
	LastError.Reset();
	Save->LastAddress = Address;
	Store();
	if (APlayerController* PC = GetFirstLocalPlayerController()) PC->ClientTravel(Address, TRAVEL_Absolute);
}

void USutureGameInstance::BackToMenu()
{
	Store();
	if (IOnlineSessionPtr Sessions = Online::GetSessionInterface(GetWorld()); Sessions.IsValid()) Sessions->DestroySession(NAME_GameSession);
	UGameplayStatics::OpenLevel(this, "/Game/Maps/Menu");
}

void USutureGameInstance::OnNetworkFailure(UWorld*, UNetDriver*, ENetworkFailure::Type Type, const FString& Error)
{
	if (Type == ENetworkFailure::PendingConnectionFailure) LastError = Error;
	else if (LastError.IsEmpty()) LastError = TEXT("La connexion avec l'hôte est perdue.");
	UE_LOG(LogSuture, Warning, TEXT("Network failure %s: %s"), ENetworkFailure::ToString(Type), *Error);
}

void USutureGameInstance::OnTravelFailure(UWorld*, ETravelFailure::Type Type, const FString& Error)
{
	LastError = TEXT("Impossible de rejoindre cette partie.");
	UE_LOG(LogSuture, Warning, TEXT("Travel failure %s: %s"), ETravelFailure::ToString(Type), *Error);
}

// --- Replicated state ------------------------------------------------------

void ASuturePlayerState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASuturePlayerState, Profile);
	DOREPLIFETIME(ASuturePlayerState, bReady);
	DOREPLIFETIME(ASuturePlayerState, Deaths);
}

void ASuturePlayerState::OnRep_Profile() { if (ASuturePlayer* P = Cast<ASuturePlayer>(GetPawn())) P->ApplyProfile(false); }

void ASutureGameState::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASutureGameState, Difficulty);
	DOREPLIFETIME(ASutureGameState, PartySize);
	DOREPLIFETIME(ASutureGameState, Seals);
	DOREPLIFETIME(ASutureGameState, bInCombat);
	DOREPLIFETIME(ASutureGameState, bVictory);
	DOREPLIFETIME(ASutureGameState, ActiveBoss);
	DOREPLIFETIME(ASutureGameState, SecondBoss);
	DOREPLIFETIME(ASutureGameState, LastAnchor);
	DOREPLIFETIME(ASutureGameState, Quests);
}

bool ASutureGameState::CanStart(const FSutureQuestRow& Row) const { return Row.After.IsNone() || QuestStage(Row.After) == ESutureQuestStage::Done; }

FName ASutureGameState::QuestOf(FName Npc) const
{
	const USutureData* Data = USutureData::Get(this);
	FName Offer, Under;
	for (const FName Id : Data->QuestIds())
	{
		const FSutureQuestRow* Row = Data->Quest(Id);
		if (!Row) continue;
		const ESutureQuestStage Stage = QuestStage(Id);
		if (Row->End() == Npc)
		{
			if (Stage == ESutureQuestStage::Ready) return Id;
			// Whoever reaches the right person without having met the giver does not have to walk back.
			if (Stage == ESutureQuestStage::None && Row->Type == ESutureQuestType::Talk && CanStart(*Row)) return Id;
		}
		if (Row->Giver != Npc) continue;
		if (Stage == ESutureQuestStage::Active && Under.IsNone()) Under = Id;
		if (Stage == ESutureQuestStage::None && Offer.IsNone() && CanStart(*Row)) Offer = Id;
	}
	return Offer.IsNone() ? Under : Offer;
}

FName ASutureGameState::NextMain() const
{
	const USutureData* Data = USutureData::Get(this);
	FName Next;
	for (const FName Id : Data->QuestIds())
	{
		const FSutureQuestRow* Row = Data->Quest(Id);
		if (!Row || !Row->bMain) continue;
		const ESutureQuestStage Stage = QuestStage(Id);
		if (Stage == ESutureQuestStage::Active || Stage == ESutureQuestStage::Ready) return NAME_None;
		if (Stage == ESutureQuestStage::None && Next.IsNone() && CanStart(*Row)) Next = Id;
	}
	return Next;
}

FName ASutureGameState::VeilOf(FName Boss) const
{
	const USutureData* Data = USutureData::Get(this);
	if (USutureGameInstance::Get(this)->bBot) return NAME_None;
	for (const FName Id : Data->QuestIds())
	{
		const FSutureQuestRow* Row = Data->Quest(Id);
		if (Row && Row->Opens == Boss && QuestStage(Id) != ESutureQuestStage::Done) return Id;
	}
	return NAME_None;
}

// --- Game mode -------------------------------------------------------------

ASutureMenuGameMode::ASutureMenuGameMode()
{
	PlayerControllerClass = ASuturePlayerController::StaticClass();
	DefaultPawnClass = nullptr;
}

ASutureGameMode::ASutureGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	PlayerControllerClass = ASuturePlayerController::StaticClass();
	PlayerStateClass = ASuturePlayerState::StaticClass();
	GameStateClass = ASutureGameState::StaticClass();
	DefaultPawnClass = ASuturePlayer::StaticClass();
}

void ASutureGameMode::InitGame(const FString& Map, const FString& Options, FString& Error)
{
	Super::InitGame(Map, Options, Error);
}

void ASutureGameMode::PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& Id, FString& Error)
{
	Super::PreLogin(Options, Address, Id, Error);
	if (Error.IsEmpty() && GetNumPlayers() >= 4) Error = TEXT("La partie est complète (4 joueurs).");
}

void ASutureGameMode::StartPlay()
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	const USutureSave* Save = USutureGameInstance::Get(this)->Save;
	GS->Difficulty = Save->Difficulty;
	GS->Seals = Save->Seals;
	GS->Quests = Save->Quests;
	SettleQuests();
	ASutureAnchor* First = nullptr;
	// Tests start at any Anchor: -SutureAnchor=Id.
	FString Wanted = Save->Anchor.ToString();
	FParse::Value(FCommandLine::Get(), TEXT("SutureAnchor="), Wanted);
	for (TActorIterator<ASutureAnchor> It(GetWorld()); It; ++It)
	{
		if (It->AnchorId == FName(*Wanted)) GS->LastAnchor = *It;
		if (Save->LitAnchors.Contains(It->AnchorId)) It->bLit = true;
		if (It->AnchorId == "Lande") First = *It;
		if (!First) First = *It;
	}
	if (!GS->LastAnchor) GS->LastAnchor = First;
	if (GS->LastAnchor) GS->LastAnchor->bLit = true;
	if (First) First->bLit = true;
	Super::StartPlay();
	ResetWorld();
	UE_LOG(LogSuture, Display, TEXT("[WORLD] Ready. Difficulty %s: damage %.2f, health %.2f, parry %.2f s"),
		*GS->Difficulty.Preset.ToString(), GS->Difficulty.EnemyDamage, GS->Difficulty.EnemyHealth, GS->Difficulty.ParryWindow);
}

void ASutureGameMode::HandleStartingNewPlayer_Implementation(APlayerController* PC)
{
	// The pawn is spawned once the client has sent its profile, in SpawnPlayer.
}

float ASutureGameMode::RoadYaw(const ASutureAnchor* Anchor) const
{
	// Anchors away from the main road were turned towards their exit when they were placed.
	if (const float Own = Anchor->GetActorRotation().Yaw; FMath::Abs(Own) > 1.f) return Own;
	const FVector At = Anchor->GetActorLocation();
	for (TActorIterator<ASutureRoute> It(GetWorld()); It; ++It)
	{
		int32 Near = INDEX_NONE;
		for (int32 i = 0; i < It->Points.Num(); ++i) if (Near < 0 || FVector::DistSquared2D(It->Points[i], At) < FVector::DistSquared2D(It->Points[Near], At)) Near = i;
		// The road as it leaves, not the point beside the Anchor.
		for (int32 i = FMath::Max(Near, 0); i < It->Points.Num(); ++i) if (FVector::Dist2D(It->Points[i], At) > 1400.f) return (It->Points[i] - At).Rotation().Yaw;
	}
	return 0.f;
}

FTransform ASutureGameMode::SpawnNear(const AActor* Actor, int32 Index) const
{
	if (!Actor) return FTransform(FVector(0, 0, 300));
	// Beside an Anchor the party stands on the side of the road and looks at it, with the Anchor behind.
	const ASutureAnchor* Anchor = Cast<ASutureAnchor>(Actor);
	const float Road = Anchor ? RoadYaw(Anchor) : 0.f;
	const float Yaw = Anchor ? Road + (Index % 2 ? 1.f : -1.f) * (25.f + 50.f * (Index / 2)) : 40.f + 75.f * Index;
	const FVector Dir = FRotator(0.f, Yaw, 0.f).Vector();
	FVector At = Actor->GetActorLocation() + Dir * 210.f;
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 200), At - FVector(0, 0, 800), FCollisionObjectQueryParams(ECC_WorldStatic))) At = Hit.Location;
	return FTransform(Anchor ? FRotator(0.f, Road, 0.f) : (-Dir).Rotation(), At + FVector(0, 0, 100));
}

void ASutureGameMode::SpawnPlayer(ASuturePlayerController* PC)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	int32 Index = 0;
	const AActor* Near = GS->LastAnchor;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		++Index;
		if (It->IsAlive() && It->GetController() != PC) Near = *It;
	}
	if (APawn* Old = PC->GetPawn()) { PC->UnPossess(); Old->Destroy(); }
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	ASuturePlayer* P = GetWorld()->SpawnActor<ASuturePlayer>(ASuturePlayer::StaticClass(), SpawnNear(Near, Index), Params);
	PC->Possess(P);
	PC->ClientSetRotation(P->GetActorRotation());
	const ASutureAnchor* From = Cast<ASutureAnchor>(Near);
	UE_LOG(LogSuture, Display, TEXT("[SPAWN] near %s, heading %.0f"), From ? *From->AnchorId.ToString() : TEXT("a companion"), P->GetActorRotation().Yaw);
	UpdateParty();
}

void ASutureGameMode::Logout(AController* Exiting)
{
	if (APawn* P = Exiting ? Exiting->GetPawn() : nullptr) P->Destroy();
	Super::Logout(Exiting);
	UpdateParty();
}

void ASutureGameMode::UpdateParty()
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	int32 Count = 0;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		const ASuturePlayerState* PS = It->Get() ? It->Get()->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (PS && PS->bReady && !It->Get()->IsActorBeingDestroyed()) ++Count;
	}
	Count = FMath::Clamp(Count, 1, 4);
	if (Count == GS->PartySize) return;
	GS->PartySize = Count;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->IsAlive()) It->ApplyScaling();
	UE_LOG(LogSuture, Display, TEXT("[PARTY] %d player(s)"), Count);
}

void ASutureGameMode::SetDifficulty(const FSutureDifficulty& D)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	GS->Difficulty = D;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->IsAlive()) It->ApplyScaling();
}

void ASutureGameMode::Announce(const FString& Title, const FString& Sub, FLinearColor Color)
{
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->Get())) PC->ClientAnnounce(Title, Sub, Color);
	}
}

void ASutureGameMode::OnPlayerDied(ASuturePlayer* Player, ASutureCharacter* Killer)
{
	ASuturePlayerController* PC = Cast<ASuturePlayerController>(Player->GetController());
	ASuturePlayerState* PS = Player->GetPlayerState<ASuturePlayerState>();
	const ASutureEnemy* E = Cast<ASutureEnemy>(Killer);
	UE_LOG(LogSuture, Display, TEXT("[DEATH] %s killed by %s"), PS ? *PS->Profile.Name : TEXT("?"), E ? *E->EnemyId.ToString() : TEXT("the world"));
	if (PS)
	{
		++PS->Deaths;
		if (PS->Profile.Shards > 0 && PC)
		{
			for (TActorIterator<ASutureShards> It(GetWorld()); It; ++It) if (It->GetOwner() == PC) It->Destroy();
			FActorSpawnParameters Params;
			Params.Owner = PC;
			ASutureShards* Drop = GetWorld()->SpawnActor<ASutureShards>(ASutureShards::StaticClass(), FTransform(Player->GetActorLocation()), Params);
			if (Drop) Drop->Amount = PS->Profile.Shards;
			PS->Profile.Shards = 0;
			PC->ClientProgress(PS->Profile);
		}
	}
	if (PC) PC->ClientAnnounce(TEXT("DÉVORÉ"), TEXT(""), FLinearColor(0.75f, 0.06f, 0.05f));
	CalmTime = 0.f;
	ASuturePlayer* Mate = nullptr;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) if (It->IsAlive() && It->GetController()) Mate = *It;
	if (Mate) { if (PC) PC->ClientSpectate(Mate); }
	else WipeTimer = 4.5f;
}

void ASutureGameMode::OnEnemyKilled(ASutureEnemy* Enemy)
{
	const FSutureEnemyRow* Row = Enemy->GetRow();
	if (!Row) return;
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->Get());
		ASuturePlayerState* PS = PC ? PC->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (!PS || !PS->bReady) continue;
		PS->Profile.Shards += Row->Shards;
		if (Row->bBoss) PC->ClientProgress(PS->Profile);
	}
	// Closing a quest can start another one, so the list is not walked directly.
	// A couple counts as the boss of its arena, whoever dies last.
	const ASutureArena* Lair = Row->bBoss ? Cast<ASutureArena>(Enemy->GetOwner()) : nullptr;
	TArray<FName> Hit;
	for (const FSutureQuestState& Q : GS->Quests)
	{
		const FSutureQuestRow* Quest = USutureData::Get(this)->Quest(Q.Id);
		if (Q.Stage == ESutureQuestStage::Active && Quest && (Quest->Type == ESutureQuestType::Kill || Quest->Type == ESutureQuestType::Collect) && (Quest->Target == Enemy->EnemyId || (Lair && Quest->Target == Lair->BossId))) Hit.Add(Q.Id);
	}
	if (!Row->bBoss) { for (const FName Id : Hit) AdvanceQuest(Id); return; }
	if (Enemy->GetLogic() && !Enemy->GetLogic()->EndsFight())
	{
		UE_LOG(LogSuture, Display, TEXT("[BOSS] %s falls, the fight goes on"), *Enemy->EnemyId.ToString());
		return;
	}
	UE_LOG(LogSuture, Display, TEXT("[BOSS] %s defeated by a party of %d"), *Enemy->EnemyId.ToString(), GS->PartySize);
	GS->ActiveBoss = GS->SecondBoss = nullptr;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->GetOwner() == Enemy && It->IsAlive()) It->Die(nullptr);
	if (Row->Seal > 0) GS->Seals |= 1 << Row->Seal;
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->Save->Seals = GS->Seals;
	GI->Store();
	if (Row->Seal == 4)
	{
		GS->bVictory = true;
		Announce(TEXT("LE DÉVOREUR EST MORT"), TEXT("Les mondes se décousent. Vous êtes libres."), FLinearColor(1.f, 0.8f, 0.4f));
	}
	else
	{
		Announce(TEXT("SCEAU BRISÉ"), Row->DisplayName, FLinearColor(1.f, 0.72f, 0.3f));
	}
	for (const FName Id : Hit) AdvanceQuest(Id);
	SettleQuests();
}

void ASutureGameMode::BeginBoss(ASutureArena* Arena, ASutureEnemy* Boss)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	GS->ActiveBoss = Boss;
	Boss->ApplyScaling();
	UE_LOG(LogSuture, Display, TEXT("[BOSS] %s starts: %.0f health, party of %d"), *Boss->EnemyId.ToString(), Boss->MaxHealth, GS->PartySize);
	// Bring the rest of the party inside so that nobody is locked out.
	int32 Index = 0;
	const ASuturePlayer* First = nullptr;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		if (It->IsAlive() && FVector::Dist2D(It->GetActorLocation(), Arena->GetActorLocation()) < Arena->Radius - 200.f) { First = *It; break; }
	}
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It && First; ++It)
	{
		if (!It->IsAlive() || FVector::Dist2D(It->GetActorLocation(), Arena->GetActorLocation()) < Arena->Radius - 200.f) continue;
		It->TeleportTo(SpawnNear(First, Index++).GetLocation(), First->GetActorRotation(), false, true);
	}
	const FSutureEnemyRow* Row = Boss->GetRow();
	if (!Row) return;
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	const bool bFirst = (GI->Save->Met & (1 << Row->Seal)) == 0;
	Boss->EntrancePace = bFirst ? 0.85f : 1.4f;
	Skipped.Reset();
	if (!bFirst) { Announce(Row->DisplayName, Row->Title, Row->Color); return; }
	GI->Save->Met |= 1 << Row->Seal;
	GI->Store();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->Get());
		if (const ASuturePlayerState* PS = PC ? PC->GetPlayerState<ASuturePlayerState>() : nullptr; PS && PS->bReady) PC->ClientPresent(Boss);
	}
}

void ASutureGameMode::SkipScene(ASuturePlayerController* PC)
{
	ASutureEnemy* Boss = GetGameState<ASutureGameState>()->ActiveBoss;
	if (!Boss || Boss->GetLocalAction().Type != ESutureActionType::Taunt || Boss->EntrancePace > 1.f) return;
	Skipped.Add(PC);
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* Any = Cast<ASuturePlayerController>(It->Get());
		const ASuturePlayerState* PS = Any ? Any->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (PS && PS->bReady && !Skipped.Contains(Any)) return;
	}
	Boss->ClearAction();
}

bool ASutureGameState::AllSeals() const
{
	for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (!It->bNeedsSeals && !HasSeal(It->Seal)) return false;
	return true;
}

void ASutureGameMode::ResetWorld()
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	GS->ActiveBoss = GS->SecondBoss = nullptr;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (!Cast<ASutureSpawnPoint>(It->GetOwner()) && !Cast<ASutureArena>(It->GetOwner())) It->Destroy();
	int32 Count = 0;
	for (TActorIterator<ASutureSpawnPoint> It(GetWorld()); It; ++It) { It->Respawn(); ++Count; }
	for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) It->ResetFight();
	UE_LOG(LogSuture, Display, TEXT("[WORLD] Reset: %d spawn points"), Count);
}

void ASutureGameMode::RestAt(ASutureAnchor* Anchor, ASuturePlayer* Player)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	const bool bNew = !Anchor->bLit;
	Anchor->bLit = true;
	GS->LastAnchor = Anchor;
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->Save->Anchor = Anchor->AnchorId;
	GI->Save->LitAnchors.AddUnique(Anchor->AnchorId);
	GI->Store();
	ResetWorld();
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) if (It->IsAlive()) It->ApplyProfile(true);
	if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(Player->GetController()))
	{
		PC->ClientSetRotation(FRotator(-6.f, RoadYaw(Anchor), 0.f));
		PC->ClientAtAnchor(Anchor);
	}
	if (bNew) Announce(TEXT("ANCRE ÉVEILLÉE"), Anchor->DisplayName, FLinearColor(1.f, 0.72f, 0.35f));
	UE_LOG(LogSuture, Display, TEXT("[ANCHOR] Rest at %s"), *Anchor->AnchorId.ToString());
}

void ASutureGameMode::TravelTo(ASutureAnchor* Anchor)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	if (!Anchor || !Anchor->bLit || GS->bInCombat) return;
	GS->LastAnchor = Anchor;
	int32 Index = 0;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		if (!It->IsAlive()) continue;
		const FTransform T = SpawnNear(Anchor, Index++);
		It->ClearAction();
		It->TeleportTo(T.GetLocation(), T.Rotator(), false, true);
		if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->GetController())) PC->ClientSetRotation(T.Rotator());
	}
}

void ASutureGameMode::StoreQuests()
{
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->Save->Quests = GetGameState<ASutureGameState>()->Quests;
	GI->Store();
}

void ASutureGameMode::AdvanceQuest(FName Id, int32 Index)
{
	const FSutureQuestRow* Row = USutureData::Get(this)->Quest(Id);
	FSutureQuestState* Q = GetGameState<ASutureGameState>()->Quests.FindByPredicate([Id](const FSutureQuestState& Any) { return Any.Id == Id; });
	if (!Row || !Q || Q->Stage != ESutureQuestStage::Active) return;
	if (Index >= 0) Q->Found |= 1 << Index;
	Q->Count = FMath::Min(Q->Count + 1, Row->Count);
	UE_LOG(LogSuture, Display, TEXT("[QUEST] %s %d/%d"), *Id.ToString(), Q->Count, Row->Count);
	if (Q->Count >= Row->Count)
	{
		if (Row->End().IsNone()) { FinishQuest(Id); return; }
		Q->Stage = ESutureQuestStage::Ready;
		const FSutureNpcRow* Who = USutureData::Get(this)->Npc(Row->End());
		Announce(Row->DisplayName, FString::Printf(TEXT("Allez voir : %s"), Who ? *Who->DisplayName : TEXT("?")), FLinearColor(1.f, 0.8f, 0.45f));
	}
	StoreQuests();
}

void ASutureGameMode::StartQuest(FName Id)
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	const FSutureQuestRow* Row = USutureData::Get(this)->Quest(Id);
	if (!Row || GS->QuestStage(Id) != ESutureQuestStage::None) return;
	FSutureQuestState Q;
	Q.Id = Id;
	Q.Stage = Row->Type == ESutureQuestType::Talk ? ESutureQuestStage::Ready : ESutureQuestStage::Active;
	GS->Quests.Add(Q);
	Announce(Row->DisplayName, Row->Objective, FLinearColor(0.9f, 0.85f, 0.7f));
	UE_LOG(LogSuture, Display, TEXT("[QUEST] %s starts"), *Id.ToString());
	StoreQuests();
	// Some bosses can be met before anybody speaks of them. They do not come back: the step is done at once.
	const FSutureEnemyRow* Boss = Row->Type == ESutureQuestType::Kill ? USutureData::Get(this)->Enemy(Row->Target) : nullptr;
	if (Boss && Boss->bBoss && Boss->Seal > 0 && GS->HasSeal(Boss->Seal)) AdvanceQuest(Id);
}

void ASutureGameMode::FinishQuest(FName Id)
{
	const USutureData* Data = USutureData::Get(this);
	const FSutureQuestRow* Row = Data->Quest(Id);
	if (!Row) return;
	for (FSutureQuestState& Q : GetGameState<ASutureGameState>()->Quests) if (Q.Id == Id) Q.Stage = ESutureQuestStage::Done;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* Any = Cast<ASuturePlayerController>(It->Get());
		ASuturePlayerState* PS = Any ? Any->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (!PS || !PS->bReady) continue;
		PS->Profile.Shards += Row->Shards;
		PS->Profile.Relics |= Row->Relic & SutureRelic::All;
		Any->ClientProgress(PS->Profile);
		if (ASuturePlayer* Body = Any->Body(); Body && Body->IsAlive()) Body->ApplyProfile(false);
	}
	if (Row->Shards > 0) Announce(TEXT("QUÊTE ACCOMPLIE"), FString::Printf(TEXT("%s     +%d Éclats%s%s"), *Row->DisplayName, Row->Shards, Row->RelicText.IsEmpty() ? TEXT("") : TEXT("     "), *Row->RelicText), FLinearColor(1.f, 0.8f, 0.4f));
	UE_LOG(LogSuture, Display, TEXT("[QUEST] %s done"), *Id.ToString());
	// Steps without a giver follow on their own.
	for (const FName Next : Data->QuestIds()) if (const FSutureQuestRow* N = Data->Quest(Next); N && N->Giver.IsNone() && N->After == Id) StartQuest(Next);
	StoreQuests();
}

void ASutureGameMode::SettleQuests()
{
	const USutureData* Data = USutureData::Get(this);
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	auto Close = [GS](FName Id)
	{
		FSutureQuestState* Q = GS->Quests.FindByPredicate([Id](const FSutureQuestState& Any) { return Any.Id == Id; });
		if (!Q) { Q = &GS->Quests.AddDefaulted_GetRef(); Q->Id = Id; }
		Q->Stage = ESutureQuestStage::Done;
	};
	for (const FName Id : Data->QuestIds())
	{
		const FSutureQuestRow* Row = Data->Quest(Id);
		const FSutureEnemyRow* Boss = Row && Row->bMain && Row->Type == ESutureQuestType::Kill ? Data->Enemy(Row->Target) : nullptr;
		if (!Boss || Boss->Seal <= 0 || !GS->HasSeal(Boss->Seal)) continue;
		// A boss without a veil may die long before its step: the story waits for its turn, see StartQuest.
		if (!Data->QuestIds().ContainsByPredicate([&](FName Any) { const FSutureQuestRow* Q = Data->Quest(Any); return Q && Q->Opens == Row->Target; })) { AdvanceQuest(Id); continue; }
		if (GS->QuestStage(Id) != ESutureQuestStage::Ready) Close(Id);
		for (const FSutureQuestRow* Step = Data->Quest(Row->After); Step; Step = Data->Quest(Step->After))
		{
			const FName Before = Row->After;
			Close(Before);
			Row = Step;
		}
	}
	for (const FName Id : Data->QuestIds()) if (const FSutureQuestRow* Row = Data->Quest(Id); Row && Row->Giver.IsNone() && GS->CanStart(*Row)) StartQuest(Id);
}

void ASutureGameMode::TalkTo(ASutureNpc* Npc, ASuturePlayerController* PC)
{
	const USutureData* Data = USutureData::Get(this);
	const FSutureNpcRow* Who = Npc ? Data->Npc(Npc->NpcId) : nullptr;
	const ASuturePlayer* P = PC->Body();
	if (!Who || !P || !P->IsAlive() || FVector::Dist(P->GetActorLocation(), Npc->GetActorLocation()) > 500.f) return;
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	const FName Id = GS->QuestOf(Npc->NpcId);
	const FSutureQuestRow* Row = Data->Quest(Id);
	if (!Row) { PC->ClientTalk(Npc, Who->Lines); return; }
	const ESutureQuestStage Stage = GS->QuestStage(Id);
	if (Stage == ESutureQuestStage::Active) { PC->ClientTalk(Npc, Row->During); return; }
	if (Stage == ESutureQuestStage::None && !(Row->Type == ESutureQuestType::Talk && Row->End() == Npc->NpcId))
	{
		PC->ClientTalk(Npc, Row->Offer);
		StartQuest(Id);
		return;
	}
	if (Stage == ESutureQuestStage::None) GS->Quests.AddDefaulted_GetRef().Id = Id;
	TArray<FString> Lines = Row->Done;
	FinishQuest(Id);
	// The main story goes on in the same conversation.
	const FName Next = GS->QuestOf(Npc->NpcId);
	if (const FSutureQuestRow* N = Data->Quest(Next); N && N->bMain && N->Giver == Npc->NpcId && N->After == Id && GS->QuestStage(Next) == ESutureQuestStage::None)
	{
		Lines.Append(N->Offer);
		StartQuest(Next);
	}
	PC->ClientTalk(Npc, Lines);
}

void ASutureGameMode::Take(ASutureFind* Find, ASuturePlayerController* PC)
{
	const ASuturePlayer* P = PC->Body();
	if (!Find || !P || !P->IsAlive() || !Find->CanTake() || FVector::Dist(P->GetActorLocation(), Find->GetActorLocation()) > 500.f) return;
	AdvanceQuest(Find->QuestId, Find->Index);
}

void ASutureGameMode::Wipe()
{
	UE_LOG(LogSuture, Display, TEXT("[WIPE] The whole party died"));
	ResetWorld();
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->Get());
		const ASuturePlayerState* PS = PC ? PC->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (PS && PS->bReady) SpawnPlayer(PC);
	}
}

void ASutureGameMode::Tick(float Dt)
{
	Super::Tick(Dt);
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	if (WipeTimer > 0.f)
	{
		WipeTimer -= Dt;
		if (WipeTimer <= 0.f) Wipe();
		return;
	}
	SlowTick += Dt;
	if (SlowTick < 0.25f) return;
	bool bFight = false;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It && !bFight; ++It) bFight = It->IsFighting() && !It->bDormant;
	GS->bInCombat = bFight;
	CalmTime = bFight ? 0.f : CalmTime + SlowTick;
	SlowTick = 0.f;
	if (CalmTime < 2.5f) return;

	// The fight is over: bring the dead back next to a living ally.
	bool bAlive = false;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) bAlive |= It->IsAlive() && It->GetController();
	if (!bAlive) return;
	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
	{
		ASuturePlayerController* PC = Cast<ASuturePlayerController>(It->Get());
		const ASuturePlayerState* PS = PC ? PC->GetPlayerState<ASuturePlayerState>() : nullptr;
		if (!PS || !PS->bReady) continue;
		const ASuturePlayer* P = Cast<ASuturePlayer>(PC->GetPawn());
		if (P && P->IsAlive()) continue;
		SpawnPlayer(PC);
		if (ASuturePlayer* New = Cast<ASuturePlayer>(PC->GetPawn())) New->Health = New->MaxHealth * 0.6f;
		UE_LOG(LogSuture, Display, TEXT("[REVIVE] %s returns after the fight"), *PS->Profile.Name);
	}
}

// --- Player controller -----------------------------------------------------

ASuturePlayerController::ASuturePlayerController()
{
	bShowMouseCursor = false;
	PrimaryActorTick.bCanEverTick = true;
}

ASuturePlayer* ASuturePlayerController::Body() const { return Cast<ASuturePlayer>(GetPawn()); }

void ASuturePlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController()) return;
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->ApplySettings();
	PlayerCameraManager->ViewPitchMin = -65.f;
	PlayerCameraManager->ViewPitchMax = 55.f;

	const bool bMenu = GetWorld()->GetMapName().EndsWith(TEXT("Menu"));
	if (FCString::Strstr(FCommandLine::Get(), TEXT("-SutureScript="))) { USutureScript* S = NewObject<USutureScript>(this); S->RegisterComponent(); }
	if (!bMenu)
	{
		if (GetWorld()->GetGameViewport() && FApp::CanEverRender())
		{
			Hud = MakeSutureHud(this);
			GetWorld()->GetGameViewport()->AddViewportWidgetContent(Hud.ToSharedRef(), 5);
		}
		CloseScreen();
		if (GI->bBot) { USutureBot* Bot = NewObject<USutureBot>(this); Bot->RegisterComponent(); }
		Tutorial = NewObject<USutureTutorial>(this);
		Tutorial->RegisterComponent();
		return;
	}
	OpenScreen(ESutureScreen::Main);
	if (GI->bBot) { USutureBot* Bot = NewObject<USutureBot>(this); Bot->RegisterComponent(); }
	else if (!GI->Save->bIntroSeen) OpenScreen(ESutureScreen::Cinematic);
	// Unattended starts, used by the automated tests.
	static bool bStarted = false;
	if (bStarted) return;
	bStarted = true;
	FString Address;
	if (FParse::Param(FCommandLine::Get(), TEXT("SutureHost"))) GI->Host(FParse::Param(FCommandLine::Get(), TEXT("SutureNew")));
	else if (FParse::Value(FCommandLine::Get(), TEXT("SutureJoin="), Address)) GI->Join(Address);
	else if (FParse::Param(FCommandLine::Get(), TEXT("SutureIntro"))) OpenScreen(ESutureScreen::Cinematic);
}

void ASuturePlayerController::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UGameViewportClient* V = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		if (Hud.IsValid()) V->RemoveViewportWidgetContent(Hud.ToSharedRef());
		if (ScreenWidget.IsValid()) V->RemoveViewportWidgetContent(ScreenWidget.ToSharedRef());
	}
	Super::EndPlay(Reason);
}

void ASuturePlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	UEnhancedInputComponent* In = Cast<UEnhancedInputComponent>(InputComponent);
	if (!In) { UE_LOG(LogSuture, Error, TEXT("Enhanced Input is not the default input component")); return; }
	Context = NewObject<UInputMappingContext>(this);
	auto Make = [this](FName Name, EInputActionValueType Type) -> UInputAction*
	{
		UInputAction* A = NewObject<UInputAction>(this, Name);
		A->ValueType = Type;
		Actions.Add(Name, A);
		return A;
	};
	In->BindAction(Make("Move", EInputActionValueType::Axis2D), ETriggerEvent::Triggered, this, &ASuturePlayerController::OnMove);
	In->BindAction(Make("Look", EInputActionValueType::Axis2D), ETriggerEvent::Triggered, this, &ASuturePlayerController::OnLook);
	In->BindAction(Make("LookPad", EInputActionValueType::Axis2D), ETriggerEvent::Triggered, this, &ASuturePlayerController::OnLookPad);

	auto Button = [&](FName Name, TFunction<void(ASuturePlayer*)> Fn)
	{
		UInputAction* A = Make(Name, EInputActionValueType::Boolean);
		In->BindActionValueLambda(A, ETriggerEvent::Started, [this, Fn, Name](const FInputActionValue&)
		{
			if (Scene.IsValid()) { if (Name == "Dodge" || Name == "DodgeSprint" || Name == "Interact") SkipScene(); return; }
			if (ASuturePlayer* P = Body(); P && Screen == ESutureScreen::None) Fn(P);
		});
		return A;
	};
	Button("Light", [](ASuturePlayer* P) { P->Request(ESutureInput::Light); });
	Button("Heavy", [](ASuturePlayer* P) { P->Request(ESutureInput::Heavy); });
	Button("SkillA", [](ASuturePlayer* P) { P->Request(ESutureInput::SkillA); });
	Button("SkillB", [](ASuturePlayer* P) { P->Request(ESutureInput::SkillB); });
	Button("Heal", [](ASuturePlayer* P) { P->Request(ESutureInput::Heal); });
	Button("Lock", [](ASuturePlayer* P) { P->ToggleLock(); });
	Button("LockPrev", [](ASuturePlayer* P) { if (P->GetLockTarget()) P->SwitchLock(-1.f); });
	Button("LockNext", [](ASuturePlayer* P) { if (P->GetLockTarget()) P->SwitchLock(1.f); });
	Button("Interact", [](ASuturePlayer* P) { P->Interact(); });
	Button("Journal", [this](ASuturePlayer*) { bJournal = !bJournal; SutureUI::PlayUi(this, bJournal ? TEXT("Tab") : TEXT("Back")); });
	auto Options = [this]() -> const FSutureOptions& { return USutureGameInstance::Get(this)->Save->Options; };
	UInputAction* GuardA = Button("Guard", [Options](ASuturePlayer* P) { P->SetGuard(!Options().bToggleGuard || !P->WantsGuard()); });
	In->BindActionValueLambda(GuardA, ETriggerEvent::Completed, [this, Options](const FInputActionValue&) { if (ASuturePlayer* P = Body(); P && !Options().bToggleGuard) P->SetGuard(false); });
	Button("Dodge", [](ASuturePlayer* P) { P->Request(ESutureInput::Dodge); });
	// Dodge and sprint on the same key: tap to dodge, hold to sprint, as in the genre.
	UInputAction* Both = Button("DodgeSprint", [this](ASuturePlayer*) { DodgeHeld = GetWorld()->GetTimeSeconds(); });
	In->BindAction(Both, ETriggerEvent::Completed, this, &ASuturePlayerController::OnDodgeUp);
	UInputAction* SprintA = Make("Sprint", EInputActionValueType::Boolean);
	In->BindAction(SprintA, ETriggerEvent::Started, this, &ASuturePlayerController::OnSprint);
	In->BindAction(SprintA, ETriggerEvent::Completed, this, &ASuturePlayerController::OnSprint);
	In->BindActionValueLambda(Make("Pause", EInputActionValueType::Boolean), ETriggerEvent::Started, [this](const FInputActionValue&)
	{
		if (GetWorld()->GetMapName().EndsWith(TEXT("Menu"))) return;
		if (Screen == ESutureScreen::None) OpenScreen(ESutureScreen::Pause); else CloseScreen();
	});
	MapKeys();
}

void ASuturePlayerController::MapAxis(UInputAction* Action, const FKey& Key, bool bY, bool bNegative)
{
	if (!Key.IsValid()) return;
	FEnhancedActionKeyMapping& M = Context->MapKey(Action, Key);
	if (bY) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
	if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
}

void ASuturePlayerController::MapKeys()
{
	UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer());
	if (!Context || !Sub) return;
	const USutureSave* Save = USutureGameInstance::Get(this)->Save;
	Sub->RemoveMappingContext(Context);
	Context->UnmapAll();
	UInputAction* MoveA = Actions["Move"];
	struct FWay { FName Id; bool bY; bool bNegative; };
	for (const FWay& W : { FWay{ "Forward", true, false }, FWay{ "Back", true, true }, FWay{ "Left", false, true }, FWay{ "Right", false, false } })
	{
		const FSutureBinding B = FSutureKeys::Get(Save, W.Id);
		for (int32 i = 0; i < 3; ++i) MapAxis(MoveA, B.At(i), W.bY, W.bNegative);
	}
	const bool bSwap = Save->Options.bSwapSticks;
	Context->MapKey(MoveA, bSwap ? EKeys::Gamepad_Right2D : EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	Context->MapKey(Actions["LookPad"], bSwap ? EKeys::Gamepad_Left2D : EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	Context->MapKey(Actions["Look"], EKeys::Mouse2D);
	const FSutureBinding Sprint = FSutureKeys::Get(Save, "Sprint"), Dodge = FSutureKeys::Get(Save, "Dodge");
	auto Holds = [](const FSutureBinding& B, const FKey& K) { return B.Key == K || B.Alt == K || B.Pad == K; };
	for (const FSutureCommand& C : FSutureKeys::Commands())
	{
		if (C.Id == "Forward" || C.Id == "Back" || C.Id == "Left" || C.Id == "Right") continue;
		const FSutureBinding B = FSutureKeys::Get(Save, C.Id);
		for (int32 i = 0; i < 3; ++i)
		{
			const FKey& K = B.At(i);
			if (!K.IsValid()) continue;
			const bool bShared = (C.Id == "Dodge" && Holds(Sprint, K)) || (C.Id == "Sprint" && Holds(Dodge, K));
			if (!bShared) Context->MapKey(Actions[C.Id], K);
			else if (C.Id == "Dodge") Context->MapKey(Actions["DodgeSprint"], K);
		}
	}
	Context->MapKey(Actions["Pause"], EKeys::Escape);
	Context->MapKey(Actions["Pause"], EKeys::Gamepad_Special_Right);
	Sub->AddMappingContext(Context, 0);
}

void ASuturePlayerController::Rumble(float Power, float Seconds)
{
	const float P = FMath::Clamp(Power, 0.f, 1.f) * USutureGameInstance::Get(this)->Save->Options.Rumble;
	if (P < 0.03f || !FSutureInput::IsPad()) return;
	PlayDynamicForceFeedback(P, Seconds, P > 0.3f, true, P > 0.3f, true);
}

void ASuturePlayerController::OnMove(const FInputActionValue& V) { if (Screen == ESutureScreen::None && !Scene.IsValid()) if (ASuturePlayer* P = Body()) P->Move(V.Get<FVector2D>()); }

void ASuturePlayerController::OnLook(const FInputActionValue& V)
{
	ASuturePlayer* P = Body();
	if (!P || Screen != ESutureScreen::None || Scene.IsValid()) return;
	const USutureSave* S = USutureGameInstance::Get(this)->Save;
	const FVector2D D = V.Get<FVector2D>() * 0.6f * S->Sensitivity;
	if (P->GetLockTarget() && FMath::Abs(D.X) > 6.f && GetWorld()->GetTimeSeconds() > LockSwitchTime)
	{
		LockSwitchTime = GetWorld()->GetTimeSeconds() + 0.45f;
		P->SwitchLock(FMath::Sign(D.X));
		return;
	}
	P->Look(FVector2D(D.X, S->bInvertY ? D.Y : -D.Y) * 0.4f);
}

void ASuturePlayerController::OnLookPad(const FInputActionValue& V)
{
	ASuturePlayer* P = Body();
	if (!P || Screen != ESutureScreen::None || Scene.IsValid()) return;
	const USutureSave* S = USutureGameInstance::Get(this)->Save;
	const FVector2D D = V.Get<FVector2D>();
	if (P->GetLockTarget() && FMath::Abs(D.X) > 0.7f && GetWorld()->GetTimeSeconds() > LockSwitchTime)
	{
		LockSwitchTime = GetWorld()->GetTimeSeconds() + 0.45f;
		P->SwitchLock(FMath::Sign(D.X));
		return;
	}
	const float Dt = GetWorld()->GetDeltaSeconds() * 70.f * S->Options.PadSensitivity;
	P->Look(FVector2D(D.X, (S->Options.bPadInvertY ? D.Y : -D.Y) * 0.7f) * Dt);
}

void ASuturePlayerController::OnSprint(const FInputActionValue& V)
{
	ASuturePlayer* P = Body();
	if (!P) return;
	const bool bFree = Screen == ESutureScreen::None && !Scene.IsValid();
	if (!USutureGameInstance::Get(this)->Save->Options.bToggleSprint) P->SetSprint(V.Get<bool>() && bFree);
	else if (V.Get<bool>() && bFree) { P->SetSprint(!P->IsSprinting()); Standing = 0.f; }
}

void ASuturePlayerController::OnDodgeUp()
{
	ASuturePlayer* P = Body();
	if (!P) return;
	if (GetWorld()->GetTimeSeconds() - DodgeHeld < 0.28f && Screen == ESutureScreen::None) P->Request(ESutureInput::Dodge);
	P->SetSprint(false);
	DodgeHeld = 0.f;
}

void ASuturePlayerController::OnRep_Pawn()
{
	Super::OnRep_Pawn();
	Watching.Reset();
}

void ASuturePlayerController::PlayerTick(float Dt)
{
	Super::PlayerTick(Dt);
	HurtFlash = FMath::Max(0.f, HurtFlash - Dt * 1.6f);
	WatchQuests();
	if (Banners.Num() > 0 && GetWorld()->GetTimeSeconds() - BannerStart > 3.6f && Speech.IsEmpty() && !GetScene())
	{
		const FBanner B = Banners[0];
		Banners.RemoveAt(0);
		ShowBanner(B);
	}
	// An open screen always holds the keyboard and gamepad focus, even after switching windows or clicking beside it.
	if (ScreenWidget.IsValid() && !ScreenWidget->HasAnyUserFocusOrFocusedDescendants()) FSlateApplication::Get().SetAllUserFocus(ScreenWidget, EFocusCause::SetDirectly);
	const bool bMenu = GetWorld()->GetMapName().EndsWith(TEXT("Menu"));
	if (!bJoined && !bMenu && PlayerState)
	{
		bJoined = true;
		ServerJoin(USutureGameInstance::Get(this)->Profile());
	}
	if (const ASuturePlayerState* PS = GetPlayerState<ASuturePlayerState>(); PS && PS->bReady)
	{
		// Kept in memory each frame and written to disk at rest, on boss kills and on exit.
		USutureGameInstance::Get(this)->Keep(PS->Profile);
	}
	if (DodgeHeld > 0.f && GetWorld()->GetTimeSeconds() - DodgeHeld > 0.28f) if (ASuturePlayer* P = Body()) P->SetSprint(true);
	if (ASuturePlayer* P = Body(); P && P->IsSprinting() && DodgeHeld <= 0.f && USutureGameInstance::Get(this)->Save->Options.bToggleSprint)
	{
		// A sprint that was switched on ends when the player stops.
		Standing = P->GetVelocity().Size2D() < 60.f ? Standing + Dt : 0.f;
		if (Standing > 0.4f) P->SetSprint(false);
	}

	// While dead, follow a living ally.
	const ASuturePlayer* P = Body();
	if (P && !P->IsAlive())
	{
		if (Watching.IsValid() && !Watching->IsAlive())
		{
			Watching.Reset();
			for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) if (It->IsAlive()) { Watching = *It; SetViewTargetWithBlend(*It, 0.8f); break; }
		}
	}
	else if (Watching.IsValid() || (P && GetViewTarget() != P && Screen != ESutureScreen::Cinematic && !Scene.IsValid()))
	{
		Watching.Reset();
		if (P) SetViewTargetWithBlend(GetPawn(), 0.3f);
	}
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (GS && GS->bVictory && !bVictoryShown && GetWorld()->GetTimeSeconds() - BannerStart > 7.f)
	{
		bVictoryShown = true;
		if (!USutureGameInstance::Get(this)->bBot) OpenScreen(ESutureScreen::Victory);
	}
	// A conversation ends when the player walks away.
	if (!Speech.IsEmpty() && (!P || !Speaker.IsValid() || FVector::Dist(P->GetActorLocation(), Speaker->GetActorLocation()) > 550.f)) Speech.Reset();
	PlayMusic();
}

bool ASuturePlayerController::NextLine()
{
	if (Speech.IsEmpty()) return false;
	SpeechStart = GetWorld()->GetTimeSeconds();
	if (++SpeechLine >= Speech.Num()) Speech.Reset();
	return true;
}

void ASuturePlayerController::ServerTalk_Implementation(ASutureNpc* Npc) { if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->TalkTo(Npc, this); }

void ASuturePlayerController::ServerTake_Implementation(ASutureFind* Find) { if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->Take(Find, this); }

void ASuturePlayerController::ClientTalk_Implementation(ASutureNpc* Npc, const TArray<FString>& Lines)
{
	Speaker = Npc;
	Speech = Lines;
	SpeechLine = 0;
	SpeechStart = GetWorld()->GetTimeSeconds();
}

void ASuturePlayerController::PlayMusic()
{
	if (!FApp::CanEverRenderAudio()) return;
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	const bool bMenu = GetWorld()->GetMapName().EndsWith(TEXT("Menu"));
	FName Want = bMenu ? FName("Music_Menu") : FName("Music_Explore");
	if (Screen == ESutureScreen::Cinematic) Want = "Music_Intro";
	else if (GS && GS->ActiveBoss && GS->ActiveBoss->IsAlive()) Want = GS->ActiveBoss->EnemyId == "Ouroth" ? FName("Music_Final") : FName("Music_Boss");
	const float Volume = USutureGameInstance::Get(this)->Save->MusicVolume;
	if (Want != MusicName)
	{
		MusicName = Want;
		if (Music) Music->FadeOut(1.8f, 0.f);
		Music = nullptr;
		if (USoundBase* S = USutureFxLib::FindSound(Want))
		{
			Music = UGameplayStatics::SpawnSound2D(this, S, 1.f, 1.f, 0.f, nullptr, false, false);
			if (Music) { Music->bIsUISound = true; Music->FadeIn(1.8f, 1.f); }
		}
	}
	if (Music) Music->SetVolumeMultiplier(FMath::Max(0.001f, Volume));
	if (Ambience) Ambience->SetVolumeMultiplier(FMath::Max(0.001f, 0.5f * USutureGameInstance::Get(this)->Save->Options.Ambience));
	if (!bMenu && !Ambience)
	{
		if (USoundBase* S = USutureFxLib::FindSound("Ambience")) Ambience = UGameplayStatics::SpawnSound2D(this, S, 0.5f, 1.f, 0.f, nullptr, false, false);
	}
}

void ASuturePlayerController::OpenScreen(ESutureScreen New)
{
	UGameViewportClient* V = GetWorld()->GetGameViewport();
	if (ScreenWidget.IsValid() && V) V->RemoveViewportWidgetContent(ScreenWidget.ToSharedRef());
	ScreenWidget.Reset();
	if (Screen == ESutureScreen::Cinematic && New != ESutureScreen::Cinematic) ASutureCinematic::Stop(this);
	Screen = New;
	if (ASuturePlayer* P = Body(); P && New != ESutureScreen::None) { P->SetGuard(false); P->SetSprint(false); }
	if (!V || !FApp::CanEverRender()) return;
	if (New == ESutureScreen::None)
	{
		SetInputMode(FInputModeGameOnly());
		bShowMouseCursor = false;
		return;
	}
	if (New == ESutureScreen::Cinematic) ASutureCinematic::Play(this);
	TSharedRef<SWidget> W = MakeSutureScreen(this, New);
	ScreenWidget = W;
	V->AddViewportWidgetContent(W, 20);
	FInputModeGameAndUI Mode;
	Mode.SetWidgetToFocus(W);
	Mode.SetHideCursorDuringCapture(false);
	SetInputMode(Mode);
	bShowMouseCursor = New != ESutureScreen::Cinematic;
	// The game view keeps the mouse otherwise, and the first click on a button would be lost.
	FSlateApplication::Get().ReleaseAllPointerCapture();
}

void ASuturePlayerController::CloseScreen()
{
	const bool bWasAnchor = Screen == ESutureScreen::Anchor;
	OpenScreen(ESutureScreen::None);
	if (bWasAnchor) if (ASuturePlayer* P = Body()) P->ServerStand();
}

void ASuturePlayerController::ServerJoin_Implementation(const FSutureProfile& In)
{
	ASuturePlayerState* PS = GetPlayerState<ASuturePlayerState>();
	ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>();
	if (!PS || !GM || PS->bReady) return;
	FSutureProfile P = In;
	if (!USutureData::Get(this)->Class(P.Class)) P.Class = "Chevalier";
	P.Name = P.Name.Left(20);
	P.Vitality = FMath::Clamp(P.Vitality, 0, 60);
	P.Endurance = FMath::Clamp(P.Endurance, 0, 60);
	P.Power = FMath::Clamp(P.Power, 0, 60);
	P.Will = FMath::Clamp(P.Will, 0, 60);
	P.Shards = FMath::Max(0, P.Shards);
	P.Relics &= SutureRelic::All;
	P.Skin.Clamp();
	PS->Profile = P;
	PS->SetPlayerName(P.Name);
	PS->bReady = true;
	GM->SpawnPlayer(this);
	UE_LOG(LogSuture, Display, TEXT("[JOIN] %s as %s, level %d"), *P.Name, *P.Class.ToString(), P.Level());
}

void ASuturePlayerController::ServerSkin_Implementation(const FSutureSkin& In)
{
	ASuturePlayerState* PS = GetPlayerState<ASuturePlayerState>();
	FSutureSkin Skin = In;
	Skin.Clamp();
	if (!PS || !PS->bReady || PS->Profile.Skin == Skin) return;
	PS->Profile.Skin = Skin;
	PS->ForceNetUpdate();
	if (ASuturePlayer* P = Body()) P->PreviewSkin(Skin);
}

void ASuturePlayerController::ServerLevelUp_Implementation(ESutureAttribute A)
{
	ASuturePlayerState* PS = GetPlayerState<ASuturePlayerState>();
	ASuturePlayer* P = Body();
	if (!PS || !P || P->GetLocalAction().Type != ESutureActionType::Rest) return;
	FSutureProfile& Pr = PS->Profile;
	int32& Stat = A == ESutureAttribute::Vitality ? Pr.Vitality : A == ESutureAttribute::Endurance ? Pr.Endurance : A == ESutureAttribute::Power ? Pr.Power : Pr.Will;
	const int32 Cost = Pr.NextCost();
	if (Pr.Shards < Cost || Stat >= 60) return;
	Pr.Shards -= Cost;
	++Stat;
	P->ApplyProfile(true);
	ClientProgress(Pr);
}

void ASuturePlayerController::ServerTravel_Implementation(ASutureAnchor* Anchor)
{
	if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->TravelTo(Anchor);
}

void ASuturePlayerController::ServerDifficulty_Implementation(FSutureDifficulty D)
{
	// Only the host may change the rules.
	if (!IsLocalController()) return;
	if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->SetDifficulty(D);
}

void ASuturePlayerController::ClientProgress_Implementation(const FSutureProfile& P)
{
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->Keep(P);
	GI->Store();
}

void ASuturePlayerController::ClientAnnounce_Implementation(const FString& Title, const FString& Sub, FLinearColor Color)
{
	// Death interrupts everything. Other messages wait until the previous one has been read.
	if (Title == TEXT("DÉVORÉ")) Banners.Reset();
	else
	{
		// Old news is dropped when a lot happens at once.
		if (Banners.Num() >= 3) Banners.RemoveAt(0);
		Banners.Add({ Title, Sub, Color });
		return;
	}
	ShowBanner({ Title, Sub, Color });
}

void ASuturePlayerController::ShowBanner(const FBanner& B)
{
	BannerTitle = B.Title;
	BannerSub = B.Sub;
	BannerColor = B.Color;
	BannerStart = GetWorld()->GetTimeSeconds();
	USutureFxLib::Sound(this, "Banner", GetFocalLocation(), 1.f);
}

void ASuturePlayerController::WatchQuests()
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!GS || !Body()) return;
	for (const FSutureQuestState& Q : GS->Quests)
	{
		const int32* Before = SeenCounts.Find(Q.Id);
		const FSutureQuestRow* Row = USutureData::Get(this)->Quest(Q.Id);
		if (Row && bSeen && Q.Count > (Before ? *Before : 0) && Row->Count > 1)
		{
			ItemText = Row->Type == ESutureQuestType::Collect ? FString::Printf(TEXT("+1   %s     %d / %d"), *Row->Item, Q.Count, Row->Count) : FString::Printf(TEXT("%s     %d / %d"), *Row->DisplayName, Q.Count, Row->Count);
			ItemStart = GetWorld()->GetTimeSeconds();
			if (Row->Type != ESutureQuestType::Find) USutureFxLib::Sound(this, "Heal", Body()->GetActorLocation(), 0.45f);
		}
		SeenCounts.Add(Q.Id, Q.Count);
	}
	bSeen = true;
}

void ASuturePlayerController::ClientPresent_Implementation(ASutureEnemy* Boss)
{
	// A menu or a conversation would hide the scene.
	if (Screen != ESutureScreen::None) CloseScreen();
	Speech.Reset();
	if (FApp::CanEverRender()) Scene = ASutureBossScene::Present(this, Boss);
	else ServerSkipScene();
}

void ASuturePlayerController::ServerSkipScene_Implementation() { if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->SkipScene(this); }

void ASuturePlayerController::SkipScene()
{
	if (!Scene.IsValid() || !Scene->CanSkip()) return;
	Scene->Finish();
	Scene.Reset();
	ServerSkipScene();
}

void ASuturePlayerController::ClientSpectate_Implementation(ASuturePlayer* Mate)
{
	Watching = Mate;
	if (Mate) SetViewTargetWithBlend(Mate, 1.5f);
}

void ASuturePlayerController::ClientAtAnchor_Implementation(ASutureAnchor* Anchor)
{
	AtAnchor = Anchor;
	if (!USutureGameInstance::Get(this)->bBot) OpenScreen(ESutureScreen::Anchor);
}

void ASuturePlayerController::ClientHurt_Implementation(float Fraction) 
{
	HurtFlash = FMath::Clamp(HurtFlash + 0.25f + Fraction, 0.f, 1.f);
	Rumble(0.45f + Fraction * 1.5f, 0.22f + Fraction * 0.4f);
}
