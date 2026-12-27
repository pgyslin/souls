#pragma once

#include "SutureBoss.h"
#include "SutureBossVharn.generated.h"

class ACameraActor;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/**
 * Vharn, knight of the anchor, first of the great bosses. Slow blows that say honestly when they land, and an anchor that leaves the hand:
 * thrown, it hurts on its way out and again when the chain brings it back. At 55 % he moors the party around it and strikes it like a bell.
 * Everything the anchor does is computed from the running attack, on every machine; only the server hurts with it.
 */
UCLASS()
class SUTURE_API USutureBossVharn : public USutureBossLogic
{
	GENERATED_BODY()

public:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void OnSetup() override;
	virtual void OnTick(float Dt) override;
	virtual void OnPhase(int32 Phase) override;
	virtual void OnStrike(const FSutureAttackRow& Row) override;
	virtual void OnHit(FSutureHit& Hit) override;
	virtual bool CanUse(FName Attack, const FSutureAttackRow& Row) const override;
	virtual float PauseScale() const override;
	virtual const FBossShow* GetShow() const override;

private:
	/** Where the anchor is when it is not in the hand. */
	enum class EAway : uint8 { Hand, Thrown, Orbit, Moored };
	/** Golden ring that runs outwards on the ground. A dodge goes through it. */
	struct FWave { FVector At; float Start; float Reach; FName Attack; float Last; float NextSpark; TArray<TWeakObjectPtr<ASutureCharacter>> Done; };
	/** Golden line that runs on the ground. */
	struct FLane { FVector From, Dir; float Start; float Last; TArray<TWeakObjectPtr<ASutureCharacter>> Done; };

	void TickAnchor(float Dt);
	void TickThrown(float U);
	void TickOrbit(float C);
	void TickMoored(float U);
	void TickWaves();
	void TickLanes();
	void TickChain(float Dt);
	void TickLook(float Dt);
	void TickEntrance();
	bool TickSheet(float Dt);

	void Leave(EAway How);
	void Return();
	/** Puts the free anchor so that its crown is at a point, with its shank along an axis. */
	void Place(const FVector& Crown, const FVector& Axis, float Roll);
	/** Server: hurts whoever stands near the path of the crown, once per list. */
	void Sweep(const FVector& A, const FVector& B, FName Attack, float Scale, TArray<TWeakObjectPtr<ASutureCharacter>>& Done) const;
	void Wave(const FVector& At, float Reach, FName Attack);
	void Lane(const FVector& From, const FVector& Dir, float Delay);
	void Crash(const FVector& At, float Size) const;
	void SetPower(const TArray<TObjectPtr<UMaterialInstanceDynamic>>& List, FName Param, float Value) const;
	/** Position in the clip of the running attack, 0 to 1. */
	float ClipAt() const;
	FVector Hand(bool bLeft) const;
	FVector RingAt() const;
	float Now() const { return GetWorld()->GetTimeSeconds(); }

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Loose;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Links;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Fence;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Gold;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Cracks;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Eyes;

	TArray<FWave> Waves;
	TArray<FLane> Lanes;
	TArray<FVector> Rope, RopeOld;
	float RopeLength = 230.f;
	float FloorZ = 0.f;

	EAway Away = EAway::Hand;
	uint8 AwaySerial = 0;
	FName AwayAttack;
	FVector ThrowFrom = FVector::ZeroVector, ThrowDir = FVector::ForwardVector, Crown = FVector::ZeroVector, MoorAt = FVector::ZeroVector;
	float ThrowReach = 1450.f;
	float FenceRadius = 0.f;
	int32 Step = 0;
	TArray<TWeakObjectPtr<ASutureCharacter>> Done;
	TMap<TWeakObjectPtr<ASutureCharacter>, float> NextTouch;

	/** Attack that follows the present one without a pause. Server. */
	FName Next;
	FVector LastTip = FVector::ZeroVector;
	float Shine = 0.f, EyeLight = 0.f, NextSpark = 0.f, NextScrape = 0.f, NextWhir = 0.f, NextEmber = 0.f;
	int32 EntranceStep = 0;
	bool bGolden = false;
};
