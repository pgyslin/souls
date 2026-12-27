#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossKarkinos.generated.h"

class UStaticMeshComponent;

/** A torn piece of the crab, or its mound of sand. Each machine has its own; never replicated. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureKarkPiece : public AActor
{
	GENERATED_BODY()

public:
	ASutureKarkPiece();
	virtual void Tick(float Dt) override;
	static ASutureKarkPiece* Throw(UWorld* World, const TCHAR* Mesh, const FTransform& From, const FVector& Velocity, float Rest);

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	FVector Velocity = FVector::ZeroVector;
	FRotator Spin = FRotator::ZeroRotator;
	/** Height of the origin above the ground once the piece lies still. */
	float Rest = 30.f;
	bool bFlying = false;
};

/** A jet of sand and brine: it boils, then bursts. The server places it and every machine shows it. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureKarkGeyser : public AActor
{
	GENERATED_BODY()

public:
	ASutureKarkGeyser();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(Replicated) float Delay = 1.f;
	UPROPERTY(Replicated) float Radius = 200.f;

private:
	float Age = 0.f;
	float NextPuff = 0.f;
	bool bShown = false;
	bool bDone = false;
};

UENUM()
enum class EKarkDig : uint8 { Above, Under, Rising };

/** Karkinos: two claws that break, a shell that opens, and hunts under the sand. */
UCLASS()
class SUTURE_API USutureBossKarkinos : public USutureBossLogic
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
	virtual bool IsHeld() const override;
	virtual float PauseScale() const override;
	virtual const FBossShow* GetShow() const override;

private:
	/** 0 is the left claw of the crab, 1 the right one. */
	bool HasClaw(int32 Side) const { return Claws[Side] > 0; }
	/** The claw that stands between a blow and the heart of the crab, or -1. */
	int32 ClawInTheWay(const FVector& From) const;
	void Break(int32 Side);
	void ShowBroken(bool bLoud);
	UFUNCTION() void OnRep_Claws();
	UFUNCTION() void OnRep_Dig();
	void SetDig(EKarkDig To);
	void Hunt(float Dt);
	void OpenShell();
	void Follow();
	void ShowBlows(float Dt);
	bool InFront(float Degrees) const;
	/** Keeps a point inside the arena, with room for the body. */
	FVector Inside(const FVector& At) const;
	bool IsFree(const FVector& Low) const;
	void UpdateBody(float Dt);
	void UpdateMound(float Dt);
	FVector Feet() const;
	void DressStones();
	void Drop(AActor* Piece);

	/** Health left in each claw, from 255 to 0. */
	UPROPERTY(ReplicatedUsing = OnRep_Claws) uint8 Claws[2] = { 255, 255 };
	UPROPERTY(ReplicatedUsing = OnRep_Dig) EKarkDig Dig = EKarkDig::Above;

	float ClawHealth[2] = { 1.f, 1.f };
	bool bTorn[2] = { false, false };
	bool bReady = false;
	bool bOpen = false;
	bool bSolid = true;
	bool bGoDown = false;
	bool bReel = false;
	bool bTestShow = false;
	int32 ShowStep = -1;
	int32 ShowShot = 0;
	float ShowTime = 0.f;
	UPROPERTY() TObjectPtr<class ACameraActor> ShowCamera;
	bool bSecond = false;
	bool bRage = false;
	float RageTime = 0.f;
	float NextKick = 0.f;
	float LogTime = 0.f;
	/** Blow that follows the present one, last blow and how many times in a row. */
	FName Next;
	FName Last;
	int32 Times = 0;
	float DigTime = 0.f;
	float AboveTime = 0.f;
	float NextDig = 0.f;
	float OpenUntil = 0.f;
	float HeldUntil = 0.f;
	float NextPuff = 0.f;
	float NextRumble = 0.f;
	float NextStep = 0.f;
	float MoundSize = 0.f;
	/** Tests: makes one claw brittle, digs all the time, or always comes up at the edge. */
	float Brittle[2] = { 1.f, 1.f };
	bool bTestDig = false;
	bool bTestEdge = false;
	TWeakObjectPtr<ASutureKarkPiece> Mound;
	TArray<TWeakObjectPtr<AActor>> Pieces;
	TSet<TWeakObjectPtr<AActor>> Dressed;
};
