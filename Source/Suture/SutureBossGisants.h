#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossGisants.generated.h"

class UPointLightComponent;
class UStaticMeshComponent;

/** A tombstone that comes out of the ground, hits once, stays a moment and crumbles. The server hurts, every machine shows. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureGisantStele : public AActor
{
	GENERATED_BODY()

public:
	ASutureGisantStele();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static void Place(ASutureEnemy* From, const FVector& At, float Yaw, FName Attack, float Delay);

private:
	UPROPERTY(Replicated) FName AttackId;
	UPROPERTY(Replicated) float Delay = 0.8f;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	float Age = 0.f;
	bool bWarned = false;
	bool bUp = false;
	bool bBroken = false;
};

/**
 * Les Gisants: a king and a queen of stone, one row each, the same rules for both.
 * The king is the boss named by the arena; he brings the queen, and takes her away with him.
 * The first death does not end the fight: the survivor kneels, takes the light of the dead one, some health and its attacks.
 */
UCLASS()
class SUTURE_API USutureBossGisants : public USutureBossLogic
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
	virtual bool IsHeld() const override { return bRetreat; }
	virtual float SpeedScale() const override;
	virtual float PauseScale() const override;
	virtual bool EndsFight() const override;
	virtual const FBossShow* GetShow() const override;

	/** The arena where they fight, null in a picture gallery. */
	class ASutureArena* Lair() const;
	bool IsQueen() const;

private:
	/** A blow on the ground that waits for its moment. */
	struct FLater { float At; FName Attack; FVector Where; float Yaw; bool bFollow; TWeakObjectPtr<ASutureCharacter> Who; };

	USutureBossGisants* MateLogic() const;
	bool MateLives() const;
	/** Server: this one died first, the other one inherits. */
	void PassOn();
	void Circle(const FVector& At, FName Attack, float Delay) const;
	void ServerTick(float Dt);
	void ShowTick(float Dt);
	/** Tests: -SutureGisantsSheet films every attack of both from the side, eight pictures each, then quits. */
	bool SheetTick(float Dt);
	/** Server: blows of the king that answer each other, and the thread of light. */
	void ChainTick();
	void BondTick();
	void BondEnds(FVector& A, FVector& B) const;
	float Clock() const { return GetWorld()->GetTimeSeconds(); }

	UPROPERTY(Replicated) TObjectPtr<ASutureEnemy> Mate;
	/** True for the survivor, from the first death. */
	UPROPERTY(Replicated) bool bHeir = false;
	UPROPERTY() TObjectPtr<UPointLightComponent> Halo;

	/** The one that removes the other when the fight is reset: the king, then the survivor. */
	bool bLeads = false;
	bool bRetreat = false;
	bool bBroke = false;
	/** Next grinding of the stone during the entrance. */
	float NextGrind = 0.f;
	float RetreatUntil = 0.f;
	float RetreatAgain = 0.f;
	float FlowUntil = -1.f;
	float NextMote = 0.f;
	/** Until when a thread of light joins the two bodies. */
	float BondUntil = -1.f;
	TMap<TWeakObjectPtr<ASutureCharacter>, float> BondBurnt;
	/** Server: the last attack, how many times in a row it came, and whether the next blow follows without a pause. */
	FName LastAttack;
	int32 Repeats = 0;
	bool bWasAttacking = false;
	bool bLink = false;
	TArray<FLater> Laters;
};
