#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "SutureTypes.h"
#include "SutureBoss.generated.h"

class ASutureArena;
class ASutureCharacter;
class ASutureEnemy;

/** Camera move in heights of the boss: X in front of it, Y to its right, Z above its feet. Look goes from the ground (0) to the head (1). */
struct FBossCut { float Until; FVector A, B; float FovA, FovB, LookA, LookB; };
/** Presentation of a boss: voice, moment and sound of the blow, and three camera moves. */
struct FBossShow { FName Id; FName Voice; float BlowAt; FName Blow; float Jolt, JoltTime; FBossCut Cuts[3]; };

/**
 * Special rules of one boss. The row of the boss names the class: Logic "Theodoric" loads USutureBossTheodoric.
 * The server creates it and it is replicated, so its properties can be replicated too.
 */
UCLASS(Abstract)
class SUTURE_API USutureBossLogic : public UActorComponent
{
	GENERATED_BODY()

public:
	USutureBossLogic();

	/** The class named in a row, or none. */
	static UClass* Find(const FString& Name);

	/** Every machine, once the body and the row are ready. */
	virtual void OnSetup() {}
	/** Every machine, every frame, also while the boss waits. */
	virtual void OnTick(float Dt) {}
	/** Every machine, when a phase starts. */
	virtual void OnPhase(int32 Phase) {}
	/** Server: the party came in and the entrance begins. */
	virtual void OnFight() {}
	/** Every machine, at the moment an attack lands. */
	virtual void OnStrike(const FSutureAttackRow& Row) {}
	/** Server: the boss hurt somebody. */
	virtual void OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Row, float Damage) {}
	/** Server: changes a blow before the boss receives it. */
	virtual void OnHit(FSutureHit& Hit) {}
	/** Server: false forbids an attack for now. */
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const { return true; }
	/** Server: nothing thinks for the boss while this is true. */
	virtual bool IsHeld() const { return false; }
	virtual float SpeedScale() const { return 1.f; }
	/** Multiplies the pause between two attacks. */
	virtual float PauseScale() const { return 1.f; }
	/** Server: false when the fight goes on after this death, for bosses that come together. */
	virtual bool EndsFight() const { return true; }
	virtual const FBossShow* GetShow() const { return nullptr; }

	ASutureEnemy* Boss() const;
	/** The arena around the boss, on every machine. */
	ASutureArena* Arena() const;
	/** The player the boss fights. Server only. */
	ASutureCharacter* Target() const;
	/** Living players within a distance of a point. */
	TArray<ASutureCharacter*> PlayersNear(const FVector& At, float Radius) const;
	/** Server: hurts one player with the numbers of an attack row. Returns the damage dealt. */
	float Hurt(ASutureCharacter* Who, FName Attack, float Scale = 1.f, bool bRanged = true) const;
	/** Server: hurts everybody in a circle, without needing the boss to be there. */
	void HurtCircle(const FVector& At, float Radius, FName Attack, float Scale = 1.f) const;
	/** Ground under a point. */
	FVector Ground(const FVector& At) const;

private:
	mutable TWeakObjectPtr<ASutureArena> ArenaSeen;
};
