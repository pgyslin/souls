#pragma once

#include "CoreMinimal.h"
#include "SutureCharacter.h"
#include "SutureEnemy.generated.h"

class ASutureSpawnPoint;
class USutureBossLogic;
class UNavigationInvokerComponent;

/** Every enemy and boss. Behaviour comes from its row in DT_Enemies; the server runs the AI. */
UCLASS()
class SUTURE_API ASutureEnemy : public ASutureCharacter
{
	GENERATED_BODY()

public:
	ASutureEnemy(const FObjectInitializer& Init);

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** The owner stays the arena, the spawn point or the summoner: the engine would put the controller in its place. */
	virtual void PossessedBy(AController* NewController) override;
	virtual void UnPossessed() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual bool IsEnemy() const override { return true; }
	virtual float ReceiveHit(const FSutureHit& Hit) override;
	virtual void Die(ASutureCharacter* Killer) override;
	virtual void FellOutOfWorld(const UDamageType& Type) override;

	static ASutureEnemy* Spawn(UWorld* World, FName Id, const FTransform& At, AActor* Owner);

	/** Recomputes health for the current difficulty and party size, keeping the health ratio. */
	void ApplyScaling();
	void SummonMinions(FName Id, int32 Count);
	void ForceTarget(ASutureCharacter* C);
	bool IsFighting() const { return Target.IsValid() && IsAlive(); }
	const FSutureEnemyRow* GetRow() const { return Row; }
	int32 GetPhase() const { return Phase; }
	USutureBossLogic* GetLogic() const { return Logic; }
	ASutureCharacter* GetTarget() const { return Target.Get(); }
	/** Hurts one character with the numbers of an attack that this enemy is not necessarily making. */
	float Hurt(ASutureCharacter* Who, const FSutureAttackRow& Attack, float Scale, bool bRanged);
	/** Starts an attack now, whatever the distance. */
	void Use(FName Attack);
	/** Set by the tests: takes blows and reacts, but never acts. */
	bool bPassive = false;
	/** Training dummies and wild beasts never attack. */
	bool IsHarmless() const { return Row && Row->Attacks.IsEmpty(); }

	UPROPERTY(ReplicatedUsing = OnRep_EnemyId) FName EnemyId;
	UPROPERTY(ReplicatedUsing = OnRep_Phase) uint8 Phase = 1;
	/** Speed of the entrance: slow for the presentation of the first meeting, fast afterwards. */
	UPROPERTY(Replicated) float EntrancePace = 1.4f;
	float GetEntranceLength() const { return GetActionLength(); }

	FVector Home = FVector::ZeroVector;
	UPROPERTY(Replicated) bool bDormant = false;
	/** A boss waits in the first pose of its entrance. */
	virtual const UAnimSequence* GetWaitingPose() const override { return bDormant ? TauntAnim.Get() : nullptr; }

protected:
	UFUNCTION() void OnRep_EnemyId();
	UFUNCTION() void OnRep_Phase();
	UFUNCTION() void OnRep_Logic();
	UPROPERTY(ReplicatedUsing = OnRep_Logic) TObjectPtr<USutureBossLogic> Logic;
	virtual void OnAttackStrike(const FSutureAttackRow& Attack) override;
	virtual void OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Attack, float Damage) override;
	virtual void OnDamaged(float Amount, ASutureCharacter* From) override;
	virtual float GetOutgoingScale() const override;
	virtual float GetTauntPace() const override { return EntrancePace; }
	virtual float GetDesiredSpeed() const override;
	virtual void OnActionFinished() override;

private:
	void Setup();
	void Think(float Dt);
	void Wander(float Dt);
	void Flee(float Dt);
	void PickTarget();
	void UpdatePhase();
	bool ChooseAttack(float Distance);
	void Face(const FVector& At, float Dt, float Rate);
	void MoveTowards(const FVector& At, float Dt);
	bool HasAttackSlot() const;

	const FSutureEnemyRow* Row = nullptr;
	TWeakObjectPtr<ASutureCharacter> Target;
	TMap<FName, float> Cooldowns;
	TMap<TWeakObjectPtr<ASutureCharacter>, float> Threat;
	float NextAttack = 0.f;
	float NextPick = 0.f;
	float NextPath = 0.f;
	float StrafeUntil = 0.f;
	float StrafeSign = 1.f;
	float PatrolAt = 0.f;
	FVector PatrolGoal = FVector::ZeroVector;
	bool bRunning = false;
	FName LastAttack;
	int32 Minions = 0;
	float StuckTime = 0.f;
	float FleeUntil = 0.f;
	FVector FleeFrom = FVector::ZeroVector;
	float NextCheck = 0.f;
	bool bFar = false;
	bool bLogicReady = false;
};
