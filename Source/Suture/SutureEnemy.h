#pragma once

#include "CoreMinimal.h"
#include "SutureCharacter.h"
#include "SutureEnemy.generated.h"

class ASutureSpawnPoint;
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

	UPROPERTY(ReplicatedUsing = OnRep_EnemyId) FName EnemyId;
	UPROPERTY(Replicated) uint8 Phase = 1;

	FVector Home = FVector::ZeroVector;
	bool bDormant = false;

protected:
	UFUNCTION() void OnRep_EnemyId();
	virtual void OnDamaged(float Amount, ASutureCharacter* From) override;
	virtual float GetOutgoingScale() const override;
	virtual float GetDesiredSpeed() const override;
	virtual void OnActionFinished() override;

private:
	void Setup();
	void Think(float Dt);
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
};
