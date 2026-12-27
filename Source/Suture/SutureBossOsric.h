#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureBoss.h"
#include "SutureBossOsric.generated.h"

class ACameraActor;
class ASutureEnemy;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** Strike: warns on the ground and hurts once. Walk: only an image, it goes from one place to another. */
UENUM()
enum class EOsricGhost : uint8 { Strike, Walk };

/** The ghost of one of the seven kings. The server hurts, every machine shows. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureOsricGhost : public AActor
{
	GENERATED_BODY()

public:
	ASutureOsricGhost();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Server: a king appears at a place and strikes after a delay. The numbers and the clip come from the row. */
	static void Strike(ASutureEnemy* From, const FVector& At, float Yaw, FName Row, uint8 King, float Delay, bool bEcho);
	/** Any machine, for itself: a king walks from A to B, then fades. */
	static void Walk(ASutureEnemy* From, const FVector& A, const FVector& B, uint8 King, float Time, float Wait = 0.f);

private:
	void Dress();
	/** Middle of the circle that the blow hits. */
	FVector Zone() const;

	UPROPERTY(Replicated) FName RowId;
	UPROPERTY(Replicated) float Delay = 1.f;
	UPROPERTY(Replicated) uint8 King = 0;
	/** An echo wears the body of Osric himself. */
	UPROPERTY(Replicated) bool bEcho = false;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	UPROPERTY() TObjectPtr<class UAnimSequence> Clip;
	EOsricGhost Mode = EOsricGhost::Strike;
	FVector WalkA = FVector::ZeroVector;
	FVector WalkB = FVector::ZeroVector;
	float Wait = 0.f;
	float Age = 0.f;
	bool bDressed = false;
	bool bStruck = false;
};

/**
 * Osric, seven kings sewn into one body. Each king lends one attack with its own rhythm, and some blows call the next king.
 * He vanishes and always comes back near his target: the ground opens there first. He raises a few dead.
 * From 60 % the kings leave the body: a late king repeats the last blow of a chain, they strike in procession,
 * and sometimes the seven agree for one terrible blow.
 */
UCLASS()
class SUTURE_API USutureBossOsric : public USutureBossLogic
{
	GENERATED_BODY()

public:
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void OnSetup() override;
	virtual void OnTick(float Dt) override;
	virtual void OnPhase(int32 Phase) override;
	virtual void OnStrike(const FSutureAttackRow& Row) override;
	virtual void OnHit(FSutureHit& Hit) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual bool IsHeld() const override;
	virtual const FBossShow* GetShow() const override;

private:
	enum class ELater : uint8 { Return, Husk, King, Crack };
	struct FLater { float At; ELater Kind; FVector Where; uint8 King; TWeakObjectPtr<ASutureCharacter> Who; };

	/** He is nowhere: no body, no blow received. */
	UPROPERTY(ReplicatedUsing = OnRep_Gone) bool bGone = false;
	UFUNCTION() void OnRep_Gone();
	/** The ground opens where he, or a dead man, will come out. */
	UFUNCTION(NetMulticast, Reliable) void MultiOpen(FVector_NetQuantize At, float Radius, float Time, bool bGrave);

	float Now() const { return GetWorld()->GetTimeSeconds(); }
	void TickServer();
	void Do(const FLater& L);
	void Vanish();
	void ComeBack(const FVector& At);
	void Procession();
	void RaiseDead();
	int32 DeadAlive() const;
	/** Keeps a point inside the arena. */
	FVector Inside(const FVector& At, float Margin = 160.f) const;

	// What every machine shows.
	void TickLook(float Dt);
	void TickEntrance();
	void Bell(const FVector& At, int32 Number, float Volume = 0.8f) const;
	void SevenLeave(float Reach, float Time) const;
#if !UE_BUILD_SHIPPING
	/** -OsricShow: every attack in turn, eight pictures of each, for the check of the clips. */
	bool TickShow(float Dt);
	TArray<FName> ShowList;
	int32 ShowAt = -1;
	int32 ShowShot = 0;
	float ShowTime = 0.f;
	FVector ShowHome = FVector::ZeroVector;
	float ShowYaw = 0.f;
#endif

	UPROPERTY() TObjectPtr<ACameraActor> Eye;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Souls;
	UPROPERTY() TObjectPtr<UPointLightComponent> Halo;
	TArray<FLater> Laters;
	/** Attack that follows the present one without a pause. Server. */
	FName Next;
	FName LastUsed;
	int32 LastCount = 0;
	float NextRaise = 0.f;
	/** Until when he may not vanish again. */
	float NextVanish = 0.f;
	float Soul = 0.f;
	float NextWisp = 0.f;
	uint8 SeenSerial = 0;
	int32 SceneStep = 0;
	int32 EntranceStep = 0;
	bool bFree = false;
	bool bMourned = false;
};
