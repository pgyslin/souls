#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossOceanus.generated.h"

class UPointLightComponent;
class UProceduralMeshComponent;
class UStaticMeshComponent;

/** Safe circle where the water does not come. Times are server times; Sink 0 means that it stays. */
USTRUCT()
struct FSutureIsle
{
	GENERATED_BODY()

	UPROPERTY() int32 Id = 0;
	UPROPERTY() FVector_NetQuantize At;
	UPROPERTY() float Radius = 0.f;
	UPROPERTY() float Rise = 0.f;
	UPROPERTY() float Sink = 0.f;
};

UENUM()
enum class ESutureSwell : uint8 { Ring, Line, Whirl, Chain, Great, Hand };

/** One movement of the water. Everybody computes it from these few numbers. */
USTRUCT()
struct FSutureSwell
{
	GENERATED_BODY()

	UPROPERTY() int32 Id = 0;
	UPROPERTY() ESutureSwell Kind = ESutureSwell::Ring;
	UPROPERTY() FVector_NetQuantize At;
	UPROPERTY() float Yaw = 0.f;
	/** Shift of the edge of the great wave, from the middle of the arena. */
	UPROPERTY() float Shift = 0.f;
	/** When the warning began, and when the water starts to hurt. */
	UPROPERTY() float Warn = 0.f;
	UPROPERTY() float Start = 0.f;
};

/** The water of the arena: level, safe circles and waves. The server decides, every machine draws the same numbers. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureOceanusTide : public AActor
{
	GENERATED_BODY()

public:
	ASutureOceanusTide();
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Tick(float Dt) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Server time, the same on every machine. */
	float Now() const;
	/** Height of the calm water above the ground of the arena. */
	float Height() const;
	/** Height of the surface at a point, waves and dry circles included. */
	float Surface(const FVector2D& P, float& Foam) const;
	/** Share of dry ground at a point: 1 in a safe circle. */
	float Dry(const FVector2D& P, bool bBoss) const;
	bool IsDeep() const { return Height() > 22.f; }

	/** Server. */
	void SetLevel(int32 InLevel, float To, float Time);
	void AddSwell(ESutureSwell Kind, const FVector& At, float Yaw, float WarnTime, float Shift = 0.f);
	void Drain();

	UPROPERTY(Replicated) TObjectPtr<ASutureEnemy> Boss;
	UPROPERTY(Replicated) float Radius = 1900.f;
	UPROPERTY(ReplicatedUsing = OnRep_Level) int32 Level = 0;
	UPROPERTY(Replicated) float From = -45.f;
	UPROPERTY(Replicated) float To = -45.f;
	UPROPERTY(Replicated) float Began = 0.f;
	UPROPERTY(Replicated) float Takes = 1.f;
	UPROPERTY(ReplicatedUsing = OnRep_Isles) TArray<FSutureIsle> Isles;
	UPROPERTY(ReplicatedUsing = OnRep_Swells) TArray<FSutureSwell> Swells;

private:
	UFUNCTION() void OnRep_Level();
	UFUNCTION() void OnRep_Isles();
	UFUNCTION() void OnRep_Swells();
	void Rule(float Dt);
	void Keep();
	FVector Place(const TArray<FVector>& Others) const;
	void Danger(const FSutureSwell& S);
	void Push(float Dt);
	void Draw(float Dt);
	void Announce(const FSutureSwell& S);
	void Land(const FSutureSwell& S);

	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Water;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Rims;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Anchor;

	/** Server: time of the tide, of the next change of circle, and breath left to each player. */
	float Turn = 0.f;
	float NextSink = 0.f;
	float NextRise = 0.f;
	float Chew = 0.f;
	bool bHigh = false;
	int32 LastId = 0;
	TMap<TWeakObjectPtr<ASutureCharacter>, float> Wet;
	TSet<uint32> Struck;
	/** Every machine: what was already shown. */
	TSet<int32> Shown, Landed, Doomed;
	float Paint = 0.f;
	float Drip = 0.f;
	float Hush = 0.f;
	bool bBuilt = false;
};

/** Océanus le Noyé: the water rises with every step of his defeat, and the safe ground shrinks. */
UCLASS()
class SUTURE_API USutureBossOceanus : public USutureBossLogic
{
	GENERATED_BODY()

public:
	virtual void OnTick(float Dt) override;
	virtual void OnPhase(int32 Phase) override;
	virtual void OnFight() override;
	virtual void OnStrike(const FSutureAttackRow& Row) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual const FBossShow* GetShow() const override;
	virtual float PauseScale() const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	/** An attack begins: the water that belongs to it is announced. Server only. */
	void Prepare(FName Id, const FSutureAttackRow& Row);

	UPROPERTY() TObjectPtr<ASutureOceanusTide> Tide;
	uint8 LastSerial = 0;
	float Rain = 0.f;
	int32 Steps = 0;

	bool Study(float Dt);
	bool Has(FName Attack) const;
	/** Water and weight under each foot that comes down. Every machine. */
	void Walk();
	/** The blow that follows this one, and when. Server only. */
	FName Follow;
	float FollowAt = 0.f;
	FName LastBlow;
	int32 Same = 0;
	/** Seconds that somebody has stayed behind him. */
	float Behind = 0.f;
	double NextStomp = 0.;
	/** The scene of the second phase is still to come. */
	bool bTurn = false;
	/** A whole chain is over: a longer opening. */
	bool bLong = false;
	uint8 Cried = 0;
	bool bUp[2] = { false, false };
};
