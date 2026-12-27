#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossOuroth.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/** The nine worlds of the wheel, in the order of its bones, then the other things that strike the ground. */
UENUM()
enum class EOuroKind : uint8 { Ember, Clock, City, Sea, Moon, Thorn, Storm, Void, Blood, Tower, Count };

/** A circle of the ground that will be struck: warned, then hit. The server places it and every machine shows it. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureOuroBlast : public AActor
{
	GENERATED_BODY()

public:
	ASutureOuroBlast();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	static ASutureOuroBlast* Place(class ASutureEnemy* Boss, EOuroKind Kind, const FVector& At, float Radius, float Delay, float Linger = 0.f);

	UPROPERTY(Replicated) EOuroKind Kind = EOuroKind::Ember;
	UPROPERTY(Replicated) float Delay = 1.f;
	UPROPERTY(Replicated) float Radius = 200.f;
	/** The ground keeps burning for this long. */
	UPROPERTY(Replicated) float Linger = 0.f;

private:
	void Strike();
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Tower;
	float Age = 0.f;
	float NextPuff = 0.f;
	float NextBurn = 0.f;
	bool bShown = false;
	bool bDone = false;
};

/** A world torn from the wheel, in flight. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureOuroWorld : public AActor
{
	GENERATED_BODY()

public:
	ASutureOuroWorld();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated) EOuroKind Kind = EOuroKind::Ember;
	UPROPERTY(Replicated) FVector_NetQuantize From;
	UPROPERTY(ReplicatedUsing = OnRep_To) FVector_NetQuantize To;
	UPROPERTY(Replicated) float Flight = 1.f;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	/** The world of blood hunts this player. Server only. */
	TWeakObjectPtr<class ASutureCharacter> Prey;
	int32 Bounces = 0;

private:
	UFUNCTION() void OnRep_To();
	void Land();
	float Age = 0.f;
	float NextPuff = 0.f;
	bool bDressed = false;
	bool bLanded = false;
};

/** Ouroth: his chest opens, his threads break, and the worlds he swallowed are his weapons. */
UCLASS()
class SUTURE_API USutureBossOuroth : public USutureBossLogic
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
	virtual void OnHit(FSutureHit& Hit) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual float PauseScale() const override;
	virtual const FBossShow* GetShow() const override;

	/** A wall of force that runs on the ground from a point. Every machine has its own, the server's one hurts. */
	void Ring(const FVector& At, float From, float To, float Speed, FName Attack, const FLinearColor& Color);
	void Spread(EOuroKind Kind, const FVector& At);

private:
	struct FRing { FVector At; float R, To, Speed; FName Attack; FLinearColor Color; TSet<TWeakObjectPtr<ASutureCharacter>> Done; float Puff = 0.f; };
	FVector Feet() const;
	FVector InFront(float Forward, float Right = 0.f) const;
	FVector Inside(const FVector& At) const;
	float Facing() const;
	void ThrowWorld(int32 Index, float Side);
	void Beats(float Dt);
	void Steps();
	void Rings(float Dt);
	void Scene(float Part);
	void Seams(float Part, float Total);
	void Breathe(float Dt);
	void HoldWorld();
	void Dress();
	void Snap(const TCHAR* Bone);
	void ShowBlows(float Dt);
	UFUNCTION() void OnRep_Torn();

	/** One bit for each world that left the wheel. */
	UPROPERTY(ReplicatedUsing = OnRep_Torn) uint16 Torn = 0;
	/** The world that his hand is about to take. */
	UPROPERTY(Replicated) uint8 Chosen = 0;
	/** Direction of the first line of the seams. */
	UPROPERTY(Replicated) float SeamYaw = 0.f;

	UPROPERTY() TObjectPtr<UPointLightComponent> WheelLight;
	UPROPERTY() TObjectPtr<UPointLightComponent> HeartLight;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Held;
	UPROPERTY() TObjectPtr<class ACameraActor> ShowCamera;
	TArray<FRing> Waves;
	bool bReady = false;
	int32 Stage = 1;
	int32 Scenes = 1;
	float SceneLate = 0.f;
	FName Pending;
	FName Next;
	FName Last;
	int32 Times = 0;
	int32 Links = 0;
	/** Blows already given during the present action. */
	FName Action;
	float ActionAge = 0.f;
	int32 Beat = 0;
	bool bHandUp[2] = { false, false };
	int32 HeldKind = -1;
	float NextPuff = 0.f;
	float Hurry = 1.f;
	bool bTestShow = false;
	int32 ShowStep = -1;
	int32 ShowShot = 0;
	float ShowTime = 0.f;
};
