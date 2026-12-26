#pragma once

#include "CoreMinimal.h"
#include "SutureCharacter.h"
#include "SuturePlayer.generated.h"

class UCameraComponent;
class USpringArmComponent;
class ASuturePlayerState;

UENUM()
enum class ESutureInput : uint8 { None, Light, Heavy, SkillA, SkillB, Dodge, Heal };

/** The player's pawn. Input goes through Request(), for people and for test bots alike. */
UCLASS()
class SUTURE_API ASuturePlayer : public ASutureCharacter
{
	GENERATED_BODY()

public:
	ASuturePlayer(const FObjectInitializer& Init);

	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void PossessedBy(AController* NewController) override;
	virtual void OnRep_PlayerState() override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void Die(ASutureCharacter* Killer) override;
	virtual void FellOutOfWorld(const UDamageType& Type) override;

	/** Applies class, level and equipment from the player state. */
	void ApplyProfile(bool bRefill);
	/** Body of a class without a player behind it, for the menu. */
	void ShowAs(FName Class, const FSutureSkin& Skin = FSutureSkin());
	/** Appearance on this screen only. Free when nothing changes. */
	void PreviewSkin(const FSutureSkin& Skin);
	void ShowAttack(FName Attack, float Yaw);

	// --- Input -------------------------------------------------------------
	void Move(const FVector2D& Axis);
	void Look(const FVector2D& Axis);
	void Request(ESutureInput Input);
	void SetGuard(bool bUp);
	void SetSprint(bool bOn);
	void ToggleLock();
	void SwitchLock(float Direction);
	void Interact();

	ASutureCharacter* GetLockTarget() const { return LockTarget.Get(); }
	void SetLockTarget(ASutureCharacter* C) { LockTarget = C; }
	float GetCooldown(FName Attack) const;
	const FSutureClassRow* GetClassRow() const { return ClassRow; }
	class ASutureAnchor* FindAnchor() const;
	class ASutureNpc* FindNpc() const;
	class ASutureFind* FindObject() const;

	/** Shakes the view; 1 is a very strong blow. */
	void AddShake(float Amount);
	bool IsSprinting() const { return bSprinting; }
	bool WantsGuard() const { return bWantGuard; }

	UPROPERTY(Replicated) int32 Flasks = 4;
	UPROPERTY(Replicated) int32 MaxFlasks = 4;

	UPROPERTY(VisibleAnywhere) TObjectPtr<USpringArmComponent> Arm;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UCameraComponent> Camera;

	// --- Server ------------------------------------------------------------
	UFUNCTION(Server, Reliable) void ServerAttack(FName Attack, float Yaw, FVector_NetQuantize Aim);
	UFUNCTION(Server, Reliable) void ServerDodge(float Yaw);
	UFUNCTION(Server, Reliable) void ServerHeal();
	UFUNCTION(Server, Reliable) void ServerGuard(bool bUp);
	UFUNCTION(Server, Reliable) void ServerSprint(bool bOn);
	UFUNCTION(Server, Reliable) void ServerStrafe(bool bOn);
	UFUNCTION(Server, Reliable) void ServerRest(class ASutureAnchor* Anchor);
	UFUNCTION(Server, Reliable) void ServerStand();
	UFUNCTION(Client, Reliable) void ClientReject();

protected:
	virtual void OnActionFinished() override;
	virtual void OnDamaged(float Amount, ASutureCharacter* From) override;
	virtual float GetParryWindow() const override;
	virtual float GetDesiredSpeed() const override;
	virtual void OnAttackStrike(const FSutureAttackRow& Row) override;

private:
	/** The test bot shows the attacks one by one. */
	friend class USutureBot;
	bool CanAct(bool bDodge) const;
	bool TryNow(ESutureInput Input);
	bool StartAttack(FName Attack);
	float ChooseYaw(bool bUseInput) const;
	FVector ChooseAim(const FSutureAttackRow& Row) const;
	void UpdateCamera(float Dt);
	void Wear(const FSutureClassRow& Row, FName Class);

	const FSutureClassRow* ClassRow = nullptr;
	FName LoadedClass;
	/** Appearance worn now. The dynamic materials live in the meshes. */
	FSutureSkin Skin;
	TWeakObjectPtr<ASutureCharacter> LockTarget;
	TMap<FName, float> CooldownEnds;
	ESutureInput Buffered = ESutureInput::None;
	float BufferUntil = 0.f;
	int32 Combo = 0;
	float ComboUntil = 0.f;
	FVector2D MoveAxis = FVector2D::ZeroVector;
	float MoveAxisTime = 0.f;
	bool bWantGuard = false;
	bool bStrafing = false;
	UPROPERTY(Replicated) bool bSprinting = false;
	FVector SafeSpot = FVector::ZeroVector;
	float SafeTimer = 0.f;
	float Kick = 0.f;
	float Trauma = 0.f;
	/** How far the camera is raised to stay above the ground. */
	float Lift = 0.f;
};
