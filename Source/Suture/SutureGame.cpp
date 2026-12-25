#include "SutureGame.h"
#include "SutureBot.h"
#include "SutureCinematic.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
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
#include "Net/UnrealNetwork.h"
#include "OnlineSessionSettings.h"
#include "OnlineSubsystem.h"
#include "OnlineSubsystemUtils.h"
#include "Online/OnlineSessionNames.h"
#include "Sound/SoundBase.h"
#include "Widgets/SWeakWidget.h"
#if PLATFORM_WINDOWS
#include "Windows/WindowsHWrapper.h"
#endif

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
	Locos = Load(TEXT("DT_Locos"));
	Classes = Load(TEXT("DT_Classes"));
	Enemies = Load(TEXT("DT_Enemies"));
	Difficulties = Load(TEXT("DT_Difficulties"));
	for (UDataTable* T : { Attacks.Get(), Locos.Get() })
	{
		if (!T) continue;
		// Rows only hold soft pointers. Loading them all here avoids hitches in a fight.
		for (const TPair<FName, uint8*>& Row : T->GetRowMap())
			for (TFieldIterator<FSoftObjectProperty> It(T->GetRowStruct()); It; ++It)
				if (UObject* O = It->GetPropertyValue_InContainer(Row.Value).LoadSynchronous()) Keep.AddUnique(O);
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
	GetEngine()->OnNetworkFailure().AddUObject(this, &USutureGameInstance::OnNetworkFailure);
	GetEngine()->OnTravelFailure().AddUObject(this, &USutureGameInstance::OnTravelFailure);
}

void USutureGameInstance::Shutdown() { Store(); Super::Shutdown(); }

void USutureGameInstance::Store() { if (Save) UGameplayStatics::SaveGameToSlot(Save, SaveSlot, 0); }

FSutureProfile& USutureGameInstance::Profile()
{
	FSutureProfile& P = Save->Profiles.FindOrAdd(Save->LastClass);
	P.Class = Save->LastClass;
	P.Name = Save->PlayerName;
	return P;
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
	if (UGameUserSettings* S = GEngine ? GEngine->GetGameUserSettings() : nullptr; S && FApp::CanEverRender())
	{
		S->SetOverallScalabilityLevel(Save->Quality);
		S->ApplyNonResolutionSettings();
	}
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
	if (bNewWorld) { Save->Seals = 0; Save->Anchor = "Lande"; Save->LitAnchors.Reset(); }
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
	DOREPLIFETIME(ASutureGameState, LastAnchor);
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
	ASutureAnchor* First = nullptr;
	for (TActorIterator<ASutureAnchor> It(GetWorld()); It; ++It)
	{
		if (It->AnchorId == Save->Anchor) GS->LastAnchor = *It;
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

FTransform ASutureGameMode::SpawnNear(const AActor* Actor, int32 Index) const
{
	if (!Actor) return FTransform(FVector(0, 0, 300));
	const float Yaw = 40.f + 75.f * Index;
	const FVector Dir = FRotator(0.f, Yaw, 0.f).Vector();
	FVector At = Actor->GetActorLocation() + Dir * 210.f;
	FHitResult Hit;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 200), At - FVector(0, 0, 800), FCollisionObjectQueryParams(ECC_WorldStatic))) At = Hit.Location;
	return FTransform((-Dir).Rotation(), At + FVector(0, 0, 100));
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
	if (!Row->bBoss) return;
	UE_LOG(LogSuture, Display, TEXT("[BOSS] %s defeated by a party of %d"), *Enemy->EnemyId.ToString(), GS->PartySize);
	GS->ActiveBoss = nullptr;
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
	if (const FSutureEnemyRow* Row = Boss->GetRow()) Announce(Row->DisplayName, Row->Title, Row->Color);
}

void ASutureGameMode::ResetWorld()
{
	ASutureGameState* GS = GetGameState<ASutureGameState>();
	GS->ActiveBoss = nullptr;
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
	if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(Player->GetController())) PC->ClientAtAnchor(Anchor);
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
	}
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
	auto Axis = [this](UInputAction* A, FKey Key, bool bY, bool bNegative)
	{
		FEnhancedActionKeyMapping& M = Context->MapKey(A, Key);
		if (bY) M.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(this));
		if (bNegative) M.Modifiers.Add(NewObject<UInputModifierNegate>(this));
	};
	UInputAction* MoveA = Make("Move", EInputActionValueType::Axis2D);
	Axis(MoveA, KeyAt(0x11, EKeys::W), true, false);
	Axis(MoveA, KeyAt(0x1F, EKeys::S), true, true);
	Axis(MoveA, KeyAt(0x1E, EKeys::A), false, true);
	Axis(MoveA, KeyAt(0x20, EKeys::D), false, false);
	{
		FEnhancedActionKeyMapping& M = Context->MapKey(MoveA, EKeys::Gamepad_Left2D);
		M.Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	}
	UInputAction* LookA = Make("Look", EInputActionValueType::Axis2D);
	Context->MapKey(LookA, EKeys::Mouse2D);
	UInputAction* LookPad = Make("LookPad", EInputActionValueType::Axis2D);
	Context->MapKey(LookPad, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(this));
	In->BindAction(MoveA, ETriggerEvent::Triggered, this, &ASuturePlayerController::OnMove);
	In->BindAction(LookA, ETriggerEvent::Triggered, this, &ASuturePlayerController::OnLook);
	In->BindAction(LookPad, ETriggerEvent::Triggered, this, &ASuturePlayerController::OnLookPad);

	auto Button = [&](FName Name, std::initializer_list<FKey> Keys, TFunction<void(ASuturePlayer*)> Fn)
	{
		UInputAction* A = Make(Name, EInputActionValueType::Boolean);
		for (const FKey& K : Keys) Context->MapKey(A, K);
		In->BindActionValueLambda(A, ETriggerEvent::Started, [this, Fn](const FInputActionValue&) { if (ASuturePlayer* P = Body(); P && Screen == ESutureScreen::None) Fn(P); });
		return A;
	};
	Button("Light", { EKeys::LeftMouseButton, EKeys::Gamepad_RightShoulder }, [](ASuturePlayer* P) { P->Request(ESutureInput::Light); });
	Button("Heavy", { KeyAt(0x13, EKeys::R), EKeys::Gamepad_RightTrigger }, [](ASuturePlayer* P) { P->Request(ESutureInput::Heavy); });
	Button("SkillA", { KeyAt(0x10, EKeys::Q), EKeys::Gamepad_LeftTrigger }, [](ASuturePlayer* P) { P->Request(ESutureInput::SkillA); });
	Button("SkillB", { KeyAt(0x2E, EKeys::C), EKeys::Gamepad_FaceButton_Top }, [](ASuturePlayer* P) { P->Request(ESutureInput::SkillB); });
	Button("Heal", { KeyAt(0x21, EKeys::F), EKeys::Gamepad_FaceButton_Left }, [](ASuturePlayer* P) { P->Request(ESutureInput::Heal); });
	Button("Lock", { EKeys::MiddleMouseButton, EKeys::Tab, EKeys::Gamepad_RightThumbstick }, [](ASuturePlayer* P) { P->ToggleLock(); });
	Button("Interact", { KeyAt(0x12, EKeys::E), EKeys::Gamepad_FaceButton_Bottom }, [](ASuturePlayer* P) { P->Interact(); });
	UInputAction* GuardA = Button("Guard", { EKeys::RightMouseButton, EKeys::Gamepad_LeftShoulder }, [](ASuturePlayer* P) { P->SetGuard(true); });
	In->BindActionValueLambda(GuardA, ETriggerEvent::Completed, [this](const FInputActionValue&) { if (ASuturePlayer* P = Body()) P->SetGuard(false); });
	Button("Dodge", { EKeys::SpaceBar }, [](ASuturePlayer* P) { P->Request(ESutureInput::Dodge); });
	// Gamepad: tap to dodge, hold to sprint, as in the genre.
	UInputAction* PadDodge = Button("PadDodge", { EKeys::Gamepad_FaceButton_Right }, [this](ASuturePlayer*) { DodgeHeld = GetWorld()->GetTimeSeconds(); });
	In->BindAction(PadDodge, ETriggerEvent::Completed, this, &ASuturePlayerController::OnDodgeUp);
	UInputAction* SprintA = Make("Sprint", EInputActionValueType::Boolean);
	Context->MapKey(SprintA, EKeys::LeftShift);
	In->BindAction(SprintA, ETriggerEvent::Started, this, &ASuturePlayerController::OnSprint);
	In->BindAction(SprintA, ETriggerEvent::Completed, this, &ASuturePlayerController::OnSprint);
	UInputAction* PauseA = Make("Pause", EInputActionValueType::Boolean);
	Context->MapKey(PauseA, EKeys::Escape);
	Context->MapKey(PauseA, EKeys::Gamepad_Special_Right);
	In->BindActionValueLambda(PauseA, ETriggerEvent::Started, [this](const FInputActionValue&)
	{
		if (GetWorld()->GetMapName().EndsWith(TEXT("Menu"))) return;
		if (Screen == ESutureScreen::None) OpenScreen(ESutureScreen::Pause); else CloseScreen();
	});

	if (UEnhancedInputLocalPlayerSubsystem* Sub = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer())) Sub->AddMappingContext(Context, 0);
}

void ASuturePlayerController::OnMove(const FInputActionValue& V) { if (Screen == ESutureScreen::None) if (ASuturePlayer* P = Body()) P->Move(V.Get<FVector2D>()); }

void ASuturePlayerController::OnLook(const FInputActionValue& V)
{
	ASuturePlayer* P = Body();
	if (!P || Screen != ESutureScreen::None) return;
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
	if (!P || Screen != ESutureScreen::None) return;
	const USutureSave* S = USutureGameInstance::Get(this)->Save;
	const FVector2D D = V.Get<FVector2D>();
	if (P->GetLockTarget() && FMath::Abs(D.X) > 0.7f && GetWorld()->GetTimeSeconds() > LockSwitchTime)
	{
		LockSwitchTime = GetWorld()->GetTimeSeconds() + 0.45f;
		P->SwitchLock(FMath::Sign(D.X));
		return;
	}
	const float Dt = GetWorld()->GetDeltaSeconds() * 70.f * S->Sensitivity;
	P->Look(FVector2D(D.X, (S->bInvertY ? D.Y : -D.Y) * 0.7f) * Dt);
}

void ASuturePlayerController::OnSprint(const FInputActionValue& V) { if (ASuturePlayer* P = Body()) P->SetSprint(V.Get<bool>() && Screen == ESutureScreen::None); }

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
		USutureGameInstance::Get(this)->Save->Profiles.FindOrAdd(PS->Profile.Class) = PS->Profile;
	}
	if (DodgeHeld > 0.f && GetWorld()->GetTimeSeconds() - DodgeHeld > 0.28f) if (ASuturePlayer* P = Body()) P->SetSprint(true);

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
	else if (Watching.IsValid() || (P && GetViewTarget() != P && Screen != ESutureScreen::Cinematic))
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
	PlayMusic();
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
	PS->Profile = P;
	PS->SetPlayerName(P.Name);
	PS->bReady = true;
	GM->SpawnPlayer(this);
	UE_LOG(LogSuture, Display, TEXT("[JOIN] %s as %s, level %d"), *P.Name, *P.Class.ToString(), P.Level());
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
	GI->Save->Profiles.Add(P.Class, P);
	GI->Store();
}

void ASuturePlayerController::ClientAnnounce_Implementation(const FString& Title, const FString& Sub, FLinearColor Color)
{
	BannerTitle = Title;
	BannerSub = Sub;
	BannerColor = Color;
	BannerStart = GetWorld()->GetTimeSeconds();
	USutureFxLib::Sound(this, "Banner", GetFocalLocation(), 1.f);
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

void ASuturePlayerController::ClientHurt_Implementation(float Fraction) { HurtFlash = FMath::Clamp(HurtFlash + 0.25f + Fraction, 0.f, 1.f); }
