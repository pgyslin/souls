#pragma once

#include "CoreMinimal.h"
#include "Engine/GameInstance.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerState.h"
#include "GameFramework/SaveGame.h"
#include "Interfaces/OnlineSessionInterface.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "SutureSettings.h"
#include "SutureTypes.h"
#include "SutureGame.generated.h"

class ASutureAnchor;
class ASutureArena;
class ASutureCharacter;
class ASutureEnemy;
class ASutureFind;
class ASutureNpc;
class ASuturePlayer;
class USutureTutorial;
class UInputAction;
class UInputMappingContext;
struct FInputActionValue;

/** Loads the Data Tables once and gives access to their rows. */
UCLASS()
class SUTURE_API USutureData : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	static USutureData* Get(const UObject* World);

	const FSutureAttackRow* Attack(FName Id) const;
	const FSutureLocoRow* Loco(FName Id) const;
	const FSutureClassRow* Class(FName Id) const;
	const FSutureEnemyRow* Enemy(FName Id) const;
	const FSutureDifficultyRow* Difficulty(FName Id) const;
	const FSutureNpcRow* Npc(FName Id) const;
	const FSutureQuestRow* Quest(FName Id) const;
	TArray<FName> ClassIds() const;
	TArray<FName> QuestIds() const;

private:
	UPROPERTY() TObjectPtr<UDataTable> Attacks;
	UPROPERTY() TObjectPtr<UDataTable> Locos;
	UPROPERTY() TObjectPtr<UDataTable> Classes;
	UPROPERTY() TObjectPtr<UDataTable> Enemies;
	UPROPERTY() TObjectPtr<UDataTable> Difficulties;
	UPROPERTY() TObjectPtr<UDataTable> Npcs;
	UPROPERTY() TObjectPtr<UDataTable> Quests;
	/** Every combat animation stays loaded: the animation instances only hold plain pointers. */
	UPROPERTY() TArray<TObjectPtr<UObject>> Keep;
};

UCLASS()
class SUTURE_API USutureSave : public USaveGame
{
	GENERATED_BODY()

public:
	UPROPERTY() TMap<FName, FSutureProfile> Profiles;
	UPROPERTY() FName LastClass = "Chevalier";
	UPROPERTY() FString PlayerName = TEXT("Rescapé");
	UPROPERTY() FString LastAddress = TEXT("127.0.0.1");
	UPROPERTY() FSutureDifficulty Difficulty;
	/** World progress of games hosted on this machine. */
	UPROPERTY() int32 Seals = 0;
	/** Bosses already presented, one bit per seal. */
	UPROPERTY() int32 Met = 0;
	UPROPERTY() FName Anchor;
	UPROPERTY() TArray<FName> LitAnchors;
	UPROPERTY() TArray<FSutureQuestState> Quests;
	UPROPERTY() bool bTutorialDone = false;
	UPROPERTY() bool bIntroSeen = false;
	UPROPERTY() float MasterVolume = 0.8f;
	UPROPERTY() float MusicVolume = 0.6f;
	UPROPERTY() float Sensitivity = 1.f;
	UPROPERTY() bool bInvertY = false;
	UPROPERTY() int32 Quality = 2;
	UPROPERTY() FSutureOptions Options;
};

struct FSutureLanGame { FString Name; FString Address; int32 Players = 0; };

UCLASS()
class SUTURE_API USutureGameInstance : public UGameInstance
{
	GENERATED_BODY()

public:
	virtual void Init() override;
	virtual void Shutdown() override;

	void Host(bool bNewWorld);
	void Join(const FString& Address);
	void FindLanGames(TFunction<void(const TArray<FSutureLanGame>&)> Done);
	void BackToMenu();
	void Store();
	/** Applies every setting. */
	void ApplySettings();
	/** Quality, render scale and pace. Heavy: only when one of them changes. */
	void ApplyPicture();
	/** Settings that may change on every step of a slider. */
	void ApplyLook();
	void ApplySound();
	/** Quality level of one group: view, smoothing, shadows, light, reflections, textures, effects, plants, finish. */
	int32 Level(int32 Group) const;
	/** Level shared by every group, or 4 when they differ. */
	int32 Grade() const;
	/** Sets every group, with the render scale that suits them. */
	void SetGrade(int32 Grade);
	FSutureProfile& Profile();
	void SetPreset(FName Id);
	/** Appearance saved for a class. */
	FSutureSkin GetSkin(FName Class) const;
	/** Saves the appearance, and shows it on the stage of the menu or on the living player, for the whole party. */
	void SetSkin(FName Class, const FSutureSkin& Skin);
	/** Keeps the progress decided by the host. The appearance belongs to this machine. */
	void Keep(const FSutureProfile& P);
	static USutureGameInstance* Get(const UObject* World);

	UPROPERTY() TObjectPtr<USutureSave> Save;
	FString LastError;
	bool bBot = false;

private:
	void OnNetworkFailure(UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Type, const FString& Error);
	void OnTravelFailure(UWorld* World, ETravelFailure::Type Type, const FString& Error);
	void CreateLanSession();
	void OnPreLoadMap(const FString& Map);
	TSharedPtr<FOnlineSessionSearch> Search;
	FDelegateHandle SearchHandle;
public:
	FString SaveSlot = TEXT("Suture");
private:
};

UCLASS()
class SUTURE_API ASuturePlayerState : public APlayerState
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	UPROPERTY(ReplicatedUsing = OnRep_Profile) FSutureProfile Profile;
	UPROPERTY(Replicated) bool bReady = false;
	UPROPERTY(Replicated) int32 Deaths = 0;
	UFUNCTION() void OnRep_Profile();
};

UCLASS()
class SUTURE_API ASutureGameState : public AGameStateBase
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated) FSutureDifficulty Difficulty;
	UPROPERTY(Replicated) int32 PartySize = 1;
	UPROPERTY(Replicated) int32 Seals = 0;
	UPROPERTY(Replicated) bool bInCombat = false;
	UPROPERTY(Replicated) bool bVictory = false;
	UPROPERTY(Replicated) TObjectPtr<ASutureEnemy> ActiveBoss;
	/** Companion of the active boss, for bosses that come together. */
	UPROPERTY(Replicated) TObjectPtr<ASutureEnemy> SecondBoss;
	UPROPERTY(Replicated) TObjectPtr<ASutureAnchor> LastAnchor;

	UPROPERTY(Replicated) TArray<FSutureQuestState> Quests;

	const FSutureQuestState* Quest(FName Id) const { return Quests.FindByPredicate([Id](const FSutureQuestState& Q) { return Q.Id == Id; }); }
	ESutureQuestStage QuestStage(FName Id) const { const FSutureQuestState* Q = Quest(Id); return Q ? Q->Stage : ESutureQuestStage::None; }
	/** Quest that this person would talk about now: one to close first, then one to offer, then one under way. */
	FName QuestOf(FName Npc) const;
	/** True if the quest before this one is finished. */
	bool CanStart(const FSutureQuestRow& Row) const;
	/** Step of the main story that waits for somebody to offer it, when none is under way. */
	FName NextMain() const;
	/** Quest that must be done before the arena of this boss opens, or None if it is open. */
	FName VeilOf(FName Boss) const;
	bool HasSeal(int32 Index) const { return (Seals & (1 << Index)) != 0; }
	/** True when every arena but the last one is won. */
	bool AllSeals() const;
};

/** Server rules: party, deaths, rest, boss fights and saved progress. */
UCLASS()
class SUTURE_API ASutureGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ASutureGameMode();
	virtual void InitGame(const FString& Map, const FString& Options, FString& Error) override;
	virtual void PreLogin(const FString& Options, const FString& Address, const FUniqueNetIdRepl& Id, FString& Error) override;
	virtual void StartPlay() override;
	virtual void Tick(float Dt) override;
	virtual void Logout(AController* Exiting) override;
	virtual void HandleStartingNewPlayer_Implementation(APlayerController* PC) override;

	void SpawnPlayer(class ASuturePlayerController* PC);
	void OnPlayerDied(ASuturePlayer* Player, ASutureCharacter* Killer);
	void OnEnemyKilled(ASutureEnemy* Enemy);
	void RestAt(ASutureAnchor* Anchor, ASuturePlayer* Player);
	/** Heading from an Anchor to the way ahead. */
	float RoadYaw(const ASutureAnchor* Anchor) const;
	FTransform SpawnNear(const AActor* Actor, int32 Index) const;
	void SetDifficulty(const FSutureDifficulty& D);
	void BeginBoss(ASutureArena* Arena, ASutureEnemy* Boss);
	void Announce(const FString& Title, const FString& Sub, FLinearColor Color);
	void TravelTo(ASutureAnchor* Anchor);
	/** Ends the presentation of the boss once every player asked for it. */
	void SkipScene(class ASuturePlayerController* PC);
	void TalkTo(ASutureNpc* Npc, class ASuturePlayerController* PC);
	void Take(ASutureFind* Find, class ASuturePlayerController* PC);

private:
	void UpdateParty();
	void StoreQuests();
	void AdvanceQuest(FName Id, int32 Index = -1);
	void StartQuest(FName Id);
	void FinishQuest(FName Id);
	/** Brings the main story in line with the broken seals, for games saved before it existed. */
	void SettleQuests();
	void Wipe();
	void ResetWorld();

	float CalmTime = 0.f;
	float WipeTimer = -1.f;
	TSet<TWeakObjectPtr<class ASuturePlayerController>> Skipped;
	float SlowTick = 0.f;
};

UCLASS()
class SUTURE_API ASutureMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ASutureMenuGameMode();
};

UENUM()
enum class ESutureScreen : uint8 { None, Main, Pause, Anchor, Settings, Cinematic, Victory };

UCLASS()
class SUTURE_API ASuturePlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ASuturePlayerController();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void SetupInputComponent() override;
	virtual void PlayerTick(float Dt) override;
	virtual void OnRep_Pawn() override;

	UFUNCTION(Server, Reliable) void ServerJoin(const FSutureProfile& Profile);
	UFUNCTION(Server, Reliable) void ServerLevelUp(ESutureAttribute Attribute);
	UFUNCTION(Server, Reliable) void ServerSkin(const FSutureSkin& Skin);
	UFUNCTION(Server, Reliable) void ServerTravel(ASutureAnchor* Anchor);
	UFUNCTION(Server, Reliable) void ServerDifficulty(FSutureDifficulty D);
	UFUNCTION(Client, Reliable) void ClientProgress(const FSutureProfile& Profile);
	UFUNCTION(Client, Reliable) void ClientAnnounce(const FString& Title, const FString& Sub, FLinearColor Color);
	UFUNCTION(Client, Reliable) void ClientSpectate(ASuturePlayer* Mate);
	UFUNCTION(Client, Reliable) void ClientPresent(ASutureEnemy* Boss);
	UFUNCTION(Server, Reliable) void ServerSkipScene();
	UFUNCTION(Client, Reliable) void ClientAtAnchor(ASutureAnchor* Anchor);
	UFUNCTION(Client, Unreliable) void ClientHurt(float Fraction);
	UFUNCTION(Server, Reliable) void ServerTalk(ASutureNpc* Npc);
	UFUNCTION(Server, Reliable) void ServerTake(ASutureFind* Find);
	UFUNCTION(Client, Reliable) void ClientTalk(ASutureNpc* Npc, const TArray<FString>& Lines);

	/** Shows the next line. Returns false when no conversation is open. */
	bool NextLine();

	void OpenScreen(ESutureScreen Screen);
	void CloseScreen();
	ESutureScreen GetScreen() const { return Screen; }
	ASuturePlayer* Body() const;
	/** Rebuilds the keys from the settings. */
	void MapKeys();
	/** Shakes the gamepad, if it is the device in use. */
	void Rumble(float Power, float Seconds);
	/** Presentation of a boss on this screen, if any. */
	const class ASutureBossScene* GetScene() const { return Scene.Get(); }
	void SkipScene();

	// Read by the HUD.
	FString BannerTitle;
	FString BannerSub;
	FLinearColor BannerColor = FLinearColor::White;
	float BannerStart = -100.f;
	/** Short message when a quest object is taken. */
	FString ItemText;
	float ItemStart = -100.f;
	float HurtFlash = 0.f;
	/** The whole journal is open. */
	bool bJournal = false;
	TWeakObjectPtr<ASutureAnchor> AtAnchor;
	TWeakObjectPtr<ASutureNpc> Speaker;
	TArray<FString> Speech;
	int32 SpeechLine = 0;
	float SpeechStart = 0.f;
	UPROPERTY() TObjectPtr<USutureTutorial> Tutorial;

private:
	void OnMove(const FInputActionValue& V);
	void OnLook(const FInputActionValue& V);
	void OnLookPad(const FInputActionValue& V);
	void OnSprint(const FInputActionValue& V);
	void OnDodgeUp();
	void MapAxis(UInputAction* Action, const FKey& Key, bool bY, bool bNegative);
	void PlayMusic();

	UPROPERTY() TObjectPtr<UInputMappingContext> Context;
	UPROPERTY() TMap<FName, TObjectPtr<UInputAction>> Actions;
	UPROPERTY() TObjectPtr<class UAudioComponent> Music;
	UPROPERTY() TObjectPtr<class UAudioComponent> Ambience;
	FName MusicName;
	TSharedPtr<class SWidget> Hud;
	TSharedPtr<class SWidget> ScreenWidget;
	ESutureScreen Screen = ESutureScreen::None;
	TWeakObjectPtr<ASuturePlayer> Watching;
	TWeakObjectPtr<class ASutureBossScene> Scene;
	float DodgeHeld = 0.f;
	/** Time spent standing while the sprint is switched on. */
	float Standing = 0.f;
	float LockSwitchTime = 0.f;
	bool bJoined = false;
	struct FBanner { FString Title; FString Sub; FLinearColor Color; };
	TArray<FBanner> Banners;
	TMap<FName, int32> SeenCounts;
	bool bSeen = false;
	void ShowBanner(const FBanner& B);
	void WatchQuests();
	bool bVictoryShown = false;
};
