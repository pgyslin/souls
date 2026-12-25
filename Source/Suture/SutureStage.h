#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureStage.generated.h"

class ASuturePlayer;

/** Shows a class in the main menu: the real character, with its real attacks, in front of the camera of the menu. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureStage : public AActor
{
	GENERATED_BODY()

public:
	ASutureStage();
	virtual void Tick(float Dt) override;

	/** Puts this class on stage. The camera of the menu comes to it. */
	static ASutureStage* Show(const UObject* World, FName Class);
	static void Hide(const UObject* World);
	static ASutureStage* Find(const UObject* World);
	void Perform(FName Attack);
	/** Camera of the menu, between its usual place and the stage. */
	void Move(FTransform& View, float& Fov) const;

private:
	void Enter(FName Class);
	void Dress(bool bEmpty);

	UPROPERTY() TObjectPtr<ASuturePlayer> Figure;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Key;
	UPROPERTY() TObjectPtr<class UPointLightComponent> Rim;
	TArray<TWeakObjectPtr<AActor>> Hidden;
	FName Shown;
	FVector Spot = FVector::ZeroVector;
	FRotator Facing = FRotator::ZeroRotator;
	FTransform View;
	float Blend = 0.f;
	float Orbit = 0.f;
	float Quiet = 0.f;
	bool bOn = false;
};
