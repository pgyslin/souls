#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureTypes.h"
#include "SutureProjectile.generated.h"

class ASutureCharacter;
class UPointLightComponent;

/** Bullet, arrow, spell or bolt. Moves on every machine; only the server applies hits. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureProjectile : public AActor
{
	GENERATED_BODY()

public:
	ASutureProjectile();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static void Launch(ASutureCharacter* From, const FVector& At, const FRotator& Rot, FName Attack, const FSutureAttackRow& Row, float Damage);

private:
	UPROPERTY(Replicated) FName AttackId;
	UPROPERTY(Replicated) TObjectPtr<ASutureCharacter> Shooter;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;

	float Damage = 0.f;
	float Travelled = 0.f;
	float Age = 0.f;
	TWeakObjectPtr<ASutureCharacter> Target;
};

/** Delayed ground strike with a visible warning circle. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureArea : public AActor
{
	GENERATED_BODY()

public:
	ASutureArea();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	static void Place(ASutureCharacter* From, const FVector& At, FName Attack, const FSutureAttackRow& Row, float Damage, float ExtraDelay);

private:
	UPROPERTY(Replicated) FName AttackId;
	UPROPERTY(Replicated) float Delay = 0.6f;
	UPROPERTY() TObjectPtr<ASutureCharacter> Caster;
	float Damage = 0.f;
	float Age = 0.f;
	bool bShown = false;
	bool bDone = false;
};
