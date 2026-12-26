#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureSkin.h"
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

	/** Puts this class on stage, with its saved appearance. The camera of the menu comes to it. */
	static ASutureStage* Show(const UObject* World, FName Class);
	static void Hide(const UObject* World);
	static ASutureStage* Find(const UObject* World);
	void Perform(FName Attack);
	/** Same, with an appearance to try. */
	static ASutureStage* Show(const UObject* World, FName Class, const FSutureSkin& Skin);
	/** Appearance on the figure at once, without saving. */
	void Preview(const FSutureSkin& Skin);
	FName GetShown() const { return Shown; }
	/** Stands still on the right of the picture, so that colours can be judged. Off: turn and zoom go back to zero. */
	void Study(bool bOn);
	/** Adds to the angle of the figure. */
	void Turn(float Degrees);
	/** 0 whole body, 1 bust, 2 weapon. */
	void Zoom(int32 Where);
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
	/** Study: wanted values, and where the picture is now. */
	bool bStudy = false;
	float WantTurn = 0.f;
	float Turned = 0.f;
	float Studied = 0.f;
	FVector WantLook = FVector::ZeroVector;
	FVector LookAt = FVector::ZeroVector;
	float WantNear = 1.f;
	float Near = 1.f;
};
