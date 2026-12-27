#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossAion.generated.h"

class ACameraActor;
class ASutureFxActor;
class UPointLightComponent;
class UPoseableMeshComponent;
class USutureBossAion;

/** What the wings and the snake should do now. */
struct FAionWish
{
	/** Index in the table of wing poses. */
	int32 Wings = 0;
	/** Speed of the change; higher is quicker. */
	float Rate = 5.f;
	/** Degrees of the beat of the wings. */
	float Flap = 0.f;
	/** 0: head above the mane. 1: head at StrikeAt, in the world. */
	float Strike = 0.f;
	FVector StrikeAt = FVector::ZeroVector;
	float Jaw = 4.f;
	/** 0: stone, 1: alive. */
	float Life = 1.f;
};

/** Four wings and a snake on a body: separate meshes, posed by code. The boss and his echoes wear it. */
UCLASS()
class SUTURE_API USutureAionDress : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Skin replaces every material when it is set. */
	void Build(USkeletalMeshComponent* InBody, int32 WingCount, bool bSnake, UMaterialInterface* Skin);
	void Pose(float Dt, const FAionWish& Wish);
	/** Wings and head of the snake for an attack, at a moment of it. */
	static FAionWish For(FName Attack, float Elapsed, float Windup, const FVector& Aim);
	FVector SnakeHead() const;

private:
	void PoseWing(int32 Index);
	void PoseSnake(const FAionWish& Wish);

	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TArray<TObjectPtr<UPoseableMeshComponent>> Wings;
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Snake;
	TArray<FTransform> WingRef;
	TArray<FTransform> SnakeRef;
	/** Points of the snake's way, each in the axes of one bone of the body. */
	struct FPoint { FName Bone; FVector Local; };
	TArray<FPoint> Way;
	/** Present values of the wing pose: upper and lower pair. */
	float Now[2][8] = {};
	float Beat[2] = {};
	float Clock = 0.f;
	float Alive = 1.f;
	float Jaw = 0.f;
	bool bFirst = true;
};

/** An attack of the past that comes back: a golden ghost at the same place, with the same blow. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureAionEcho : public AActor
{
	GENERATED_BODY()

public:
	ASutureAionEcho();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

	/** Time between the appearance and the blow. */
	static constexpr float Windup = 1.2f;
	static constexpr float After = 0.7f;

	UPROPERTY(Replicated) FName Attack;
	UPROPERTY(Replicated) TObjectPtr<ASutureEnemy> Of;
	/** Where the blow lands, for the snake and the dive. */
	UPROPERTY(Replicated) FVector_NetQuantize Aim = FVector::ZeroVector;
	/** Server time of the appearance. */
	UPROPERTY(Replicated) float From = 0.f;

private:
	bool Dress();
	void Warn(const FSutureAttackRow& Row);
	void Land(const FSutureAttackRow& Row);

	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Arms;
	UPROPERTY() TObjectPtr<USutureAionDress> Parts;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	FVector Start = FVector::ZeroVector;
	float NextLine = 0.f;
	bool bReady = false;
	bool bLanded = false;
	bool bMarked = false;
};

/** Dome where time goes slowly. A seal of light in the middle holds it: two blows break it. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureAionDome : public AActor
{
	GENERATED_BODY()

public:
	ASutureAionDome();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float Dt) override;

	static constexpr float Warning = 1.15f;
	static constexpr float Lasts = 7.f;
	static constexpr float Radius = 430.f;
	static constexpr int32 Strength = 2;

	UPROPERTY(Replicated) float From = 0.f;

private:
	UPROPERTY(ReplicatedUsing = OnRep_Struck) uint8 Struck = 0;
	UFUNCTION() void OnRep_Struck();
	void Judge(float Age);
	void Strike(const AActor* By);
	FVector Seal() const { return GetActorLocation() + FVector(0, 0, 125); }

	TArray<TWeakObjectPtr<ASutureFxActor>> Shown;
	TMap<TWeakObjectPtr<ASutureCharacter>, float> Held;
	TMap<TWeakObjectPtr<ASutureCharacter>, uint8> Blows;
	TSet<TWeakObjectPtr<AActor>> Shots;
	bool bWarned = false;
	bool bOpen = false;
	bool bBroken = false;
};

/**
 * Aïon, keeper of the hours. The server writes down his attacks; a moment later a golden echo makes the same blow at the same place.
 * First phase: the last attack comes back alone. Second phase: the last three come back one after the other, and he can call a procession.
 */
UCLASS()
class SUTURE_API USutureBossAion : public USutureBossLogic
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void OnSetup() override;
	virtual void OnTick(float Dt) override;
	virtual void OnPhase(int32 Phase) override;
	virtual void OnFight() override;
	virtual void OnStrike(const FSutureAttackRow& Row) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual const FBossShow* GetShow() const override;

	static float Clock(const UObject* World);
	static int32 Living(const UObject* World);

private:
	/** Where the snake or the dive goes; fixed a moment before the blow. */
	UPROPERTY(ReplicatedUsing = OnRep_Aim) FVector_NetQuantize Aim = FVector::ZeroVector;
	UFUNCTION() void OnRep_Aim();

	struct FPast { FName Attack; FVector At; float Yaw; FVector Aim; };
	struct FComing { FPast Past; float When; };

	void Judge();
	void Leap(const FSutureAttackRow& Row);
	void Procession();
	void Wake(const FPast& Past);
	void Clear(const TCHAR* Why);
	void Entrance(float Elapsed, float Before);
	/** Option -SutureAionStudio: every action alone, eight pictures from the side and eight from the player's place. */
	void Studio(float Dt);

	UPROPERTY() TObjectPtr<USutureAionDress> Parts;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<ACameraActor> StudioCamera;
	float StudioTime = 1000.f;
	int32 StudioStep = -1;
	int32 StudioShot = 0;
	uint8 Seen = 0;
	float Last = 0.f;
	float NextDust = 0.f;
	float DeadFor = 0.f;

	// Server only.
	TArray<FPast> Notes;
	TArray<FComing> Coming;
	FVector Stood = FVector::ZeroVector;
	float NextDome = 0.f;
	uint8 AimSerial = 0;
	uint8 LeapSerial = 0;
	uint8 Chained = 0;
	FName LastUsed;
	int32 Repeats = 0;
	bool bCry = false;
	int32 Written = 0;
	int32 Replayed = 0;
};
