#pragma once

#include "SutureBoss.h"
#include "SutureBossTheodoric.generated.h"

class ASutureFxActor;
class UMaterialInstanceDynamic;
class UPointLightComponent;

/**
 * Theodoric, the bronze king. First he guards behind his shield and answers insistence with the shield itself.
 * At half health the bronze splits: no more shield, molten cracks, and a sword that sets the ground on fire for a moment.
 */
UCLASS()
class SUTURE_API USutureBossTheodoric : public USutureBossLogic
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
	virtual float SpeedScale() const override;
	virtual float PauseScale() const override;
	virtual const FBossShow* GetShow() const override;

private:
	/** One patch of burning ground. Every machine draws it, only the server hurts with it. */
	struct FFire { FVector At; float Until; float NextHurt; float NextFlame; TWeakObjectPtr<ASutureFxActor> Fx; };

	UFUNCTION(NetMulticast, Reliable) void MultiFire(FVector_NetQuantize At, float Life);
	UFUNCTION(NetMulticast, Unreliable) void MultiStruck(FVector_NetQuantize At, bool bBlocked);

	void TickGuard();
	void TickFires();
	void TickLook(float Dt);
	void TickEntrance();
	void LightFires(FName Attack);
	void Fire(const FVector& At, float Life = 4.f);
	void BreakShield();
	void ShowSlots(const TCHAR* Name, bool bShow);
	void SetPower(TArray<TObjectPtr<UMaterialInstanceDynamic>>& List, FName Param, float Value);
	float Now() const { return GetWorld()->GetTimeSeconds(); }

	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Cracks;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Skin;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Eyes;
	UPROPERTY() TObjectPtr<UPointLightComponent> Heat;
	TArray<FFire> Fires;
	/** Attack that follows the present one without a pause. Server. */
	FName Next;
	FVector LastTrail = FVector::ZeroVector;
	float Blocked = 0.f;
	float NextBash = 0.f;
	/** From closed (0) to molten (1). */
	float Molten = 0.f;
	float EyeLight = 0.f;
	float NextEmber = 0.f;
	int32 EntranceStep = 0;
	uint8 LastSerial = 0;
	bool bSplit = false;
};
