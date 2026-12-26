#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "SutureTypes.h"
#include "SutureCharacter.generated.h"

class UStaticMeshComponent;
class ASutureGameState;

/** Loaded animations of a character, kept alive for the garbage collector. */
USTRUCT()
struct FSutureLocoSet
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UAnimSequence> Idle;
	UPROPERTY() TObjectPtr<UAnimSequence> WalkF;
	UPROPERTY() TObjectPtr<UAnimSequence> WalkB;
	UPROPERTY() TObjectPtr<UAnimSequence> WalkL;
	UPROPERTY() TObjectPtr<UAnimSequence> WalkR;
	UPROPERTY() TObjectPtr<UAnimSequence> JogF;
	UPROPERTY() TObjectPtr<UAnimSequence> JogB;
	UPROPERTY() TObjectPtr<UAnimSequence> JogL;
	UPROPERTY() TObjectPtr<UAnimSequence> JogR;
	UPROPERTY() TObjectPtr<UAnimSequence> Fall;
	UPROPERTY() TObjectPtr<UAnimSequence> Block;
	UPROPERTY() TObjectPtr<UAnimSequence> Dodge;
	UPROPERTY() TObjectPtr<UAnimSequence> Stagger;
	UPROPERTY() TObjectPtr<UAnimSequence> GuardBreak;
	UPROPERTY() TObjectPtr<UAnimSequence> Heal;
	UPROPERTY() TObjectPtr<UAnimSequence> Rest;
	UPROPERTY() TObjectPtr<UAnimSequence> Death;
};

/**
 * Shared combat logic for players and enemies. The server owns health, stamina, hits and actions.
 * The owning client predicts the start of its own actions so that input feels immediate.
 */
UCLASS(Abstract)
class SUTURE_API ASutureCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ASutureCharacter(const FObjectInitializer& Init);

	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// --- State -------------------------------------------------------------
	UPROPERTY(Replicated) float Health = 100.f;
	UPROPERTY(Replicated) float MaxHealth = 100.f;
	UPROPERTY(Replicated) float Stamina = 100.f;
	UPROPERTY(Replicated) float MaxStamina = 100.f;
	UPROPERTY(Replicated) float Focus = 100.f;
	UPROPERTY(Replicated) float MaxFocus = 100.f;
	UPROPERTY(Replicated) bool bBlocking = false;
	UPROPERTY(Replicated) float SlowUntil = 0.f;
	UPROPERTY(ReplicatedUsing = OnRep_Action) FSutureAction Action;

	float Power = 20.f;
	float Poise = 40.f;
	float MaxPoise = 40.f;
	float Defense = 0.f;
	float BlockRatio = 0.6f;
	float BaseSpeed = 480.f;
	float BlockStart = -100.f;
	/** Last parry shown on this machine. */
	float LastParry = -100.f;

	FSutureLocoRow LocoRow;
	UPROPERTY() FSutureLocoSet LocoSet;

	bool IsAlive() const { return Health > 0.f; }
	bool IsBusy() const { return LocalAction.Type != ESutureActionType::None; }
	bool IsInvulnerable() const;
	bool IsSlowed() const;
	virtual bool IsEnemy() const { return false; }
	virtual FVector GetAimLocation() const;
	const FSutureAction& GetLocalAction() const { return LocalAction; }
	const FSutureAttackRow* GetAttackRow() const { return CurrentAttack; }
	float GetActionElapsed() const { return ActionElapsed; }
	float GetActionAnimTime(const UAnimSequence* Seq) const;
	/** Pose held instead of the usual movements, or none. */
	virtual const UAnimSequence* GetWaitingPose() const { return nullptr; }
	float GetStatusTint() const;

	// --- Combat ------------------------------------------------------------
	/** Applies a hit on the server. Returns the damage dealt. */
	virtual float ReceiveHit(const FSutureHit& Hit);
	virtual void Die(ASutureCharacter* Killer);
	void HealBy(float Amount);

	/** Starts an action on the server and replicates it. */
	void StartAction(ESutureActionType Type, FName Attack, float Yaw);
	void ClearAction();

	UFUNCTION(NetMulticast, Unreliable) void MultiHitFx(FVector_NetQuantize At, FLinearColor Color, uint8 Kind, float Amount, FName Attack = NAME_None, ASutureCharacter* From = nullptr);
	/** Holds the picture of the action for a moment when a blow connects. Only visual. */
	void Freeze(float Time) { FreezeTime = FMath::Max(FreezeTime, Time); }

	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> WeaponMesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> OffhandMesh;

	FVector AimPoint = FVector::ZeroVector;
	/** Speed of the tip of the weapon, for the plane of the cut effects. */
	FVector BladeVelocity = FVector::ZeroVector;

protected:
	virtual void OnActionFinished() {}
	virtual void OnDamaged(float Amount, ASutureCharacter* From) {}
	virtual float GetOutgoingScale() const { return 1.f; }
	virtual float GetParryWindow() const { return 0.f; }
	virtual bool KeepsFacing() const { return false; }
	virtual void OnAttackStrike(const FSutureAttackRow& Row) {}
	virtual void OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Row, float Damage) {}
	virtual float GetTauntPace() const { return 1.4f; }

	UFUNCTION() void OnRep_Action();
	void BeginLocalAction(const FSutureAction& NewAction);
	void ApplyMotion(const FVector& Direction, float Distance, float Duration, bool bGround = true);
	void ServerStrike(const FSutureAttackRow& Row);
	void StrikeArc(const FSutureAttackRow& Row);
	void StrikeCircle(const FVector& At, const FSutureAttackRow& Row, float Damage);
	void FireProjectiles(const FSutureAttackRow& Row);
	float HitOne(ASutureCharacter* Target, const FSutureAttackRow& Row, float Damage, bool bRanged);
	float GetActionLength() const;
	void LoadLoco(FName RowName);
	/** Loads a body, or the plain mannequin when the asset is missing. */
	static USkeletalMesh* LoadBody(const TSoftObjectPtr<USkeletalMesh>& Body);
	void UpdateSpeed();
	virtual float GetDesiredSpeed() const;

	/** What this machine is currently showing. */
	FSutureAction LocalAction;
	const FSutureAttackRow* CurrentAttack = nullptr;
	UPROPERTY() TObjectPtr<UAnimSequence> TauntAnim;
	float ActionElapsed = 0.f;
	/** Time spent wedged between two edges: falling without moving. */
	float WedgedTime = 0.f;
	FVector WedgedAt = FVector::ZeroVector;
	bool bStruck = false;
	float PoiseDelay = 0.f;
	float StaminaDelay = 0.f;
	float HitFlash = 0.f;
	float FreezeTime = 0.f;
	float VisualLag = 0.f;
	FVector BladeTip = FVector::ZeroVector;
	TArray<TWeakObjectPtr<ASutureCharacter>> AlreadyHit;
	FVector ActionStart = FVector::ZeroVector;

	friend class ASutureProjectile;
	friend class ASutureArea;
};

/** Finds opponents of a character within a radius. */
void SutureOpponents(const ASutureCharacter* Of, const FVector& At, float Radius, TArray<ASutureCharacter*>& Out);
