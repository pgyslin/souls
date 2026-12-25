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
#include "SutureTypes.h"
#include "SutureGame.generated.h"

class ASutureAnchor;
class ASutureArena;
class ASutureCharacter;
class ASutureEnemy;
class ASuturePlayer;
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
	TArray<FName> ClassIds() const;

private:
	UPROPERTY() TObjectPtr<UDataTable> Attacks;
	UPROPERTY() TObjectPtr<UDataTable> Locos;
	UPROPERTY() TObjectPtr<UDataTable> Classes;
	UPROPERTY() TObjectPtr<UDataTable> Enemies;
	UPROPERTY() TObjectPtr<UDataTable> Difficulties;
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
	UPROPERTY() FName Anchor;
	UPROPERTY() TArray<FName> LitAnchors;
	UPROPERTY() bool bIntroSeen = false;
	UPROPERTY() float MasterVolume = 0.8f;
	UPROPERTY() float MusicVolume = 0.6f;
	UPROPERTY() float Sensitivity = 1.f;
	UPROPERTY() bool bInvertY = false;
	UPROPERTY() int32 Quality = 2;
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
	void ApplySettings();
	FSutureProfile& Profile();
	void SetPreset(FName Id);
	static USutureGameInstance* Get(const UObject* World);

	UPROPERTY() TObjectPtr<USutureSave> Save;
	FString LastError;
	bool bBot = false;

private:
	void OnNetworkFailure(UWorld* World, UNetDriver* Driver, ENetworkFailure::Type Type, const FString& Error);
	void OnTravelFailure(UWorld* World, ETravelFailure::Type Type, const FString& Error);
	void CreateLanSession();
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
	UPROPERTY(Replicated) TObjectPtr<ASutureAnchor> LastAnchor;

	bool HasSeal(int32 Index) const { return (Seals & (1 << Index)) != 0; }
	bool AllSeals() const { return HasSeal(1) && HasSeal(2) && HasSeal(3); }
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
	void SetDifficulty(const FSutureDifficulty& D);
	void BeginBoss(ASutureArena* Arena, ASutureEnemy* Boss);
	void Announce(const FString& Title, const FString& Sub, FLinearColor Color);
	void TravelTo(ASutureAnchor* Anchor);

private:
	void UpdateParty();
	void Wipe();
	void ResetWorld();
	FTransform SpawnNear(const AActor* Actor, int32 Index) const;

	float CalmTime = 0.f;
	float WipeTimer = -1.f;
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
	UFUNCTION(Server, Reliable) void ServerTravel(ASutureAnchor* Anchor);
	UFUNCTION(Server, Reliable) void ServerDifficulty(FSutureDifficulty D);
	UFUNCTION(Client, Reliable) void ClientProgress(const FSutureProfile& Profile);
	UFUNCTION(Client, Reliable) void ClientAnnounce(const FString& Title, const FString& Sub, FLinearColor Color);
	UFUNCTION(Client, Reliable) void ClientSpectate(ASuturePlayer* Mate);
	UFUNCTION(Client, Reliable) void ClientAtAnchor(ASutureAnchor* Anchor);
	UFUNCTION(Client, Unreliable) void ClientHurt(float Fraction);

	void OpenScreen(ESutureScreen Screen);
	void CloseScreen();
	ESutureScreen GetScreen() const { return Screen; }
	ASuturePlayer* Body() const;

	// Read by the HUD.
	FString BannerTitle;
	FString BannerSub;
	FLinearColor BannerColor = FLinearColor::White;
	float BannerStart = -100.f;
	float HurtFlash = 0.f;
	TWeakObjectPtr<ASutureAnchor> AtAnchor;

private:
	void OnMove(const FInputActionValue& V);
	void OnLook(const FInputActionValue& V);
	void OnLookPad(const FInputActionValue& V);
	void OnSprint(const FInputActionValue& V);
	void OnDodgeUp();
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
	float DodgeHeld = 0.f;
	float LockSwitchTime = 0.f;
	bool bJoined = false;
	bool bVictoryShown = false;
};
