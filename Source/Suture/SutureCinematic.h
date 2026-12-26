#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureCinematic.generated.h"

class ACameraActor;
class ASuturePlayerController;
class UAudioComponent;

/** An actor that plays its scene during one shot, once and from the start. */
USTRUCT(BlueprintType)
struct FSutureCue
{
	GENERATED_BODY()

	/** Label given to the actor in Tag. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Actor;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<class UAnimSequence> Anim;
	/** Time of the animation at the start of the shot. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float From = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Rate = 1.f;
};

/** One camera move with its narration. */
USTRUCT(BlueprintType)
struct FSutureShot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform From;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform To;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FovFrom = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FovTo = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Duration = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString Subtitle;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Voice;
	/** A plain cut to this shot, even when it has its own voice line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bCut = false;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FSutureCue> Cues;
	/** Sound and jolt of the camera at a given moment, for a blow or a roar. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Sound;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float SoundAt = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Jolt = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float JoltTime = 0.6f;
};

/** Plays the introduction in the menu level, with the game's own models and lighting. */
UCLASS()
class SUTURE_API ASutureCinematic : public AActor
{
	GENERATED_BODY()

public:
	ASutureCinematic();
	virtual void Tick(float Dt) override;

	static void Play(ASuturePlayerController* PC);
	static void Stop(ASuturePlayerController* PC);
	static ASutureCinematic* Find(const UObject* World);

	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FSutureShot> Shots;
	/** Camera of the main menu. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform MenuView;

	bool IsPlaying() const { return Index >= 0; }
	const FString& Subtitle() const;
	/** 1 is black. */
	float Fade() const;

private:
	void Apply(const FTransform& T, float Fov);
	void BeginShot();
	bool IsCut(int32 Shot) const { return Shot > 0 && Shots.IsValidIndex(Shot) && (Shots[Shot].bCut || Shots[Shot].Voice.IsNone()); }

	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TObjectPtr<UAudioComponent> Voice;
	UPROPERTY() TObjectPtr<ASuturePlayerController> Viewer;
	int32 Index = -1;
	bool bSounded = false;
	float Time = 0.f;
	float MenuTime = 0.f;
};

/**
 * Presents a boss at the first meeting: three camera moves around its entrance, its name, then the camera returns to the player.
 * Exists only on the machine that watches it. The boss sets the pace and the server keeps the party safe meanwhile.
 */
UCLASS()
class SUTURE_API ASutureBossScene : public AActor
{
	GENERATED_BODY()

public:
	ASutureBossScene();
	virtual void Tick(float Dt) override;
	static ASutureBossScene* Present(ASuturePlayerController* PC, class ASutureEnemy* Boss);

	/** Gives the camera back. */
	void Finish();
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	bool CanSkip() const { return Age > 0.9f; }
	/** Strength of the black bars, and of the name, from 0 to 1. */
	float Bars() const;
	float Name() const;
	const class ASutureEnemy* GetBoss() const { return Boss.Get(); }

private:
	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Rim;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Key;
	TWeakObjectPtr<ASuturePlayerController> Viewer;
	TWeakObjectPtr<class ASutureEnemy> Boss;
	FVector Head = FVector::ZeroVector;
	FVector Feet = FVector::ZeroVector;
	FRotator Facing = FRotator::ZeroRotator;
	float Unit = 200.f;
	float Age = 0.f;
	/** Progress of the entrance, from 0 to 1. */
	float Progress = 0.f;
	float Since = -1.f;
	int32 Cut = -1;
	/** The party would stand in front of the camera. */
	void ShowParty(bool bShow);
	bool bStarted = false;
};

/** Looping animated figure used as set dressing. */
UCLASS()
class SUTURE_API ASutureProp : public AActor
{
	GENERATED_BODY()

public:
	ASutureProp();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<class USkeletalMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<class UStaticMeshComponent> Weapon;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<class UStaticMeshComponent> Offhand;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<class UAnimSequence> Anim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Rate = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Offset = 0.f;
	/** Constant drift in cm per second and degrees per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Drift = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Spin = FRotator::ZeroRotator;
	void Restart();
	/** Plays one animation once, then holds its last pose. */
	void Perform(UAnimSequence* Scene, float From, float InRate);

private:
	FTransform Start;
	bool bPerformed = false;
};
