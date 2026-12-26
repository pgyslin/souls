#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SutureBot.generated.h"

class ASutureCharacter;
class ASutureEnemy;
class ASuturePlayer;

/**
 * Clicks and types like a person, to test the menus and the key bindings.
 * -SutureScript=file, one command per line:
 *   wait S | click text on a button | down Key | up Key | tap Key | mouse X Y | shot name | state
 * The script goes on after a change of map.
 */
UCLASS()
class SUTURE_API USutureScript : public UActorComponent
{
	GENERATED_BODY()

public:
	USutureScript() { PrimaryComponentTick.bCanEverTick = true; }
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;

private:
	float Wait = 1.5f;
};

/**
 * Plays the game through the same input functions as a person, for automated tests.
 * -SutureBot              enable
 * -SutureBotBoss=N        the host moves the party to boss arena N at the start
 * -SutureBotLevel=N       points put in each attribute
 * -SutureBotFrom=N       start at point N of the route
 * -SutureBotTime=S        quit after S seconds
 * -SutureShots=S          take a screenshot every S seconds
 * -SutureBotSkill=0..1    chance to react to an incoming blow
 * -SutureRecord=S         write the first S seconds of sound to Saved/BouncedWavFiles
 * -SutureCams=file        one "name x y z pitch yaw fov" per line: takes a clean picture from each, then quits
 * -SutureShow=A,B,C       plays every attack of these classes on targets that stand still, and takes pictures of each
 *                         one from the side; add -UseFixedTimeStep -FPS=30 so that the pictures fall at exact times
 * -SutureShowView=1       same, through the camera of the player
 * -SutureGallery=A,B      three pictures of each of these enemies: front, back and first attack
 * -SutureFilm=file        shoots a film, one shot per line, every frame to Saved/Film/<name>_<frame>.png. Use it with -UseFixedTimeStep -FPS=30.
 *   travel name seconds fov  x y z pitch yaw  x y z pitch yaw
 *   hit name seconds fov  arena turn class attack lead enemy  eye(x y z) target(x y z) drift(x y z)   the shot starts lead seconds before the blow
 *   line name seconds fov  x y yaw spacing class,class  eye(x y z) target(x y z) drift(x y z)
 *   boss name seconds       follows the entrance of the boss of -SutureBotBoss, then the fight
 */
UCLASS()
class SUTURE_API USutureBot : public UActorComponent
{
	GENERATED_BODY()

public:
	USutureBot();
	virtual void BeginPlay() override;
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;

private:
	bool TakePictures(float Dt);
	/** Demonstrates the attacks listed by -SutureShow. */
	bool Show(float Dt);
	bool Gallery(float Dt);
	/** Shoots the film described by -SutureFilm. */
	bool Film(float Dt);
	void Roll(const FString& Name, float Dt);
	FVector Ground(const FVector& At) const;
	void Fight(ASuturePlayer* P, ASutureCharacter* Enemy, float Dt);
	void Explore(ASuturePlayer* P, float Dt);
	void Walk(ASuturePlayer* P, const FVector& To, float Dt);
	ASutureCharacter* FindEnemy(ASuturePlayer* P);

	int32 BossTest = 0;
	int32 Levels = 0;
	int32 StartAt = 0;
	float MaxTime = 0.f;
	float ShotEvery = 0.f;
	float NextShot = 8.f;
	float Skill = 0.8f;
	/** Seconds of sound still to record, for the audio check. */
	float Record = 0.f;
	bool bRecording = false;
	float Age = 0.f;
	float NextLog = 5.f;
	float NextAct = 0.f;
	float GuardUntil = 0.f;
	float Stuck = 0.f;
	float SideUntil = 0.f;
	float Side = 1.f;
	uint8 Reacted = 0;
	int32 Waypoint = 0;
	/** Enemies that could not be reached or hurt for a while. */
	TSet<TWeakObjectPtr<ASutureCharacter>> Ignored;
	TWeakObjectPtr<ASutureCharacter> Foe;
	float FoeHealth = 0.f;
	float FoeSince = 0.f;
	float ProgressAt = 0.f;
	int32 Teleports = 0;
	bool bWasDead = false;
	bool bReady = false;
	bool bEnded = false;
	int32 Frames = 0;
	float FrameTime = 0.f;
	float WorstFrame = 0.f;
	TArray<FString> Cams;
	int32 Cam = -1;
	float CamTime = 0.f;
	UPROPERTY() TObjectPtr<class ACameraActor> Camera;
	TArray<FString> FilmLines;
	int32 FilmLine = -1;
	int32 FilmFrame = 0;
	float FilmTime = 0.f;
	FVector FilmAt = FVector::ZeroVector;
	FRotator FilmTurn = FRotator::ZeroRotator;
	UPROPERTY() TArray<TObjectPtr<AActor>> Extras;
	TArray<FString> ShowList;
	TArray<FString> GalleryList;
	TArray<TWeakObjectPtr<ASutureEnemy>> ShowTargets;
	FVector ShowAt = FVector::ZeroVector;
	int32 ShowClass = 0;
	int32 ShowAttack = -1;
	int32 ShowShot = 0;
	float ShowTime = 0.f;
	bool bShowOwnView = false;
	TWeakObjectPtr<ASutureCharacter> LastThreat;
	TSet<FName> UsedAttacks;
};
