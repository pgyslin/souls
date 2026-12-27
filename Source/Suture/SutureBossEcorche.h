#pragma once

#include "CoreMinimal.h"
#include "SutureBoss.h"
#include "SutureBossEcorche.generated.h"

class ASutureProjectile;
class UPointLightComponent;

/** One thread sewn between the heart and a player. */
USTRUCT()
struct FEcorThread
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<ASutureCharacter> Who;
	/** Server time of the throw. The needle needs a moment to arrive, and a dodge beats it. */
	UPROPERTY() float Since = 0.f;
	/** Distance at which the thread snaps. */
	UPROPERTY() float Limit = 0.f;
	UPROPERTY() bool bHeld = false;
};

/** A ring of thread that leaves the boss with a heartbeat. */
USTRUCT()
struct FEcorRing
{
	GENERATED_BODY()

	UPROPERTY() FVector_NetQuantize At = FVector::ZeroVector;
	UPROPERTY() float Since = 0.f;
	UPROPERTY() float Reach = 0.f;
	UPROPERTY() float Scale = 1.f;
	UPROPERTY() uint8 Id = 0;
};

/**
 * L'Écorché. His heart is his weak point: hidden against the chest he hardly feels a blow, but his strongest attacks
 * need the heart in the air. He takes back the life he steals, within a budget, so that the fight always ends.
 *
 * What counts as a blow on the heart: the server knows when the heart is shown (bOpen), and the blow has to come from the side
 * where it is held, which is everywhere except behind him. It is the same rule for a sword, an arrow and a spell, and for every player.
 */
UCLASS()
class SUTURE_API USutureBossEcorche : public USutureBossLogic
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
	virtual void OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Row, float Damage) override;
	virtual void OnHit(FSutureHit& Hit) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual bool IsHeld() const override;
	virtual const FBossShow* GetShow() const override;

private:
	/** The heart is in the air and can be hurt. */
	UPROPERTY(Replicated) bool bOpen = false;
	/** Rhythm of the heart, in server time: every machine hears the same beat. */
	UPROPERTY(Replicated) float BeatFrom = 0.f;
	UPROPERTY(Replicated) float BeatEvery = 1.6f;
	UPROPERTY(Replicated) TArray<FEcorThread> Threads;
	UPROPERTY(ReplicatedUsing = OnRep_Rings) TArray<FEcorRing> Rings;
	/** Where the leap comes down, or zero. */
	UPROPERTY(ReplicatedUsing = OnRep_Leap) FVector_NetQuantize LeapAt = FVector::ZeroVector;

	UFUNCTION() void OnRep_Rings();
	UFUNCTION() void OnRep_Leap();
	/** A blow landed: on the heart, on the bones, or strong enough to break him. */
	UFUNCTION(NetMulticast, Unreliable) void MultiStruck(FVector_NetQuantize At, uint8 Kind);
	/** The thread of the harpoon draws somebody in. */
	UFUNCTION(NetMulticast, Unreliable) void MultiYank(ASutureCharacter* Who);

	float Now() const;
	bool IsOnHeart(const FSutureHit& Hit) const;
	void Judge(float Dt);
	/** Second and third blows: the next attack is decided during the first, and starts in its recovery. */
	bool Chain();
	FName ChainOf(FName Id) const;
	/** Somebody has stood behind him for a while: he strikes under his arm without turning. */
	bool Heel(float Dt);
	bool IsBehind(const ASutureCharacter* Who, float Reach) const;
	/** Pictures of every attack for the animator: -SutureEcorStudio. */
	void Studio(float Dt);
	void Drain();
	void Pulse(float From, float To);
	void SpreadRings();
	void Leap();
	void AddRing(float Reach, float Scale);
	void CutThreads(const TCHAR* Why);
	void Report(const TCHAR* Why);

	// What every machine shows.
	void Show(float Dt);
	void ShowThreads(float Dt);
	void ShowHarpoon();
	void DrawThread(const FVector& A, const FVector& B, float Sag, const FLinearColor& Color, float Width) const;
	FVector HeartAt() const;

	UPROPERTY() TObjectPtr<UPointLightComponent> HeartLight;
	UPROPERTY() TObjectPtr<UPointLightComponent> ChestLight;
	TArray<TPair<TWeakObjectPtr<ASutureCharacter>, bool>> ShownThreads;
	TWeakObjectPtr<ASutureProjectile> Harpoon;
	uint8 ShownRing = 0;
	float LastSeen = -1.f;
	float Flash = 0.f;
	float NextDrop = 0.f;

	// Server only.
	struct FWave { uint8 Id; TArray<TWeakObjectPtr<ASutureCharacter>> Met; };
	TArray<FWave> Waves;
	uint8 NextRing = 0;
	float OpenUntil = 0.f;
	float LastOpen = 0.f;
	float LastBeat = -1.f;
	float NextDrain = 0.f;
	/** Damage taken by the heart since it was shown, and since the threads were thrown. */
	float HeartTaken = 0.f;
	float ThreadTaken = 0.f;
	float NextKneel = 0.f;
	uint8 LeapSerial = 0;
	bool bBreak = false;
	bool bSnap = false;
	bool bKneel = false;
	bool bReported = false;
	/** The scene between the two phases has to be played. */
	bool bTurn = false;
	uint8 SeenSerial = 0;
	FName LastUsed;
	int32 Runs = 0;
	FName NextBlow;
	float BehindFor = 0.f;
	float NextHeel = 0.f;
	uint8 HeelSeen = 0;
	int32 StudioStep = -1;
	int32 StudioShot = 0;
	float StudioTime = 0.f;
	UPROPERTY() TObjectPtr<class ACameraActor> StudioCamera;
	/** Life already stolen, and figures of the fight for the log. */
	float Healed = 0.f;
	struct FSum { int32 Hits = 0; float Raw = 0.f; float Done = 0.f; };
	FSum Sums[3];
};
