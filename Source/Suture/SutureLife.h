#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "GameFramework/Actor.h"
#include "SutureTypes.h"
#include "SutureLife.generated.h"

class ASuturePlayer;
class ASuturePlayerController;
class UPointLightComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** Somebody who lives in the valley. The body and the lines come from DT_Npcs. */
UCLASS()
class SUTURE_API ASutureNpc : public AActor
{
	GENERATED_BODY()

public:
	ASutureNpc();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName NpcId;
	/** Turns towards the person who comes near. Off for people who sit, kneel or work. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bTurns = true;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UCapsuleComponent> Blocker;
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Weapon;

	const FSutureNpcRow* GetRow() const { return Row; }

private:
	const FSutureNpcRow* Row = nullptr;
	float HomeYaw = 0.f;
};

/** Something a quest asks for: an object to pick up, or a beacon to light. */
UCLASS()
class SUTURE_API ASutureFind : public AActor
{
	GENERATED_BODY()

public:
	ASutureFind();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;
	/** True while the quest runs and this object is still to be found. */
	bool CanTake() const;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName QuestId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Index = 0;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString Prompt;
	/** A beacon stays in the world and burns once lit. Other objects only show during their quest. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bBeacon = false;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMeshComponent> Fire;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UPointLightComponent> Light;

private:
	bool IsFound() const;
	bool bWasFound = false;
	bool bFirst = true;
};

/** Crows that peck around and fly away when a player comes near. Purely visual, separate on each machine. */
UCLASS()
class SUTURE_API ASutureFlock : public AActor
{
	GENERATED_BODY()

public:
	ASutureFlock();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Count = 7;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Radius = 380.f;
	/** Birds that never land and circle above a place. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bCircling = false;

private:
	struct FBird { FVector Pos; FVector Vel; float Yaw; float Phase; float Hop; float Delay; };
	TArray<FBird> Birds;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	bool bFlying = false;
	float Time = 0.f;
	float FlightTime = 0.f;
};

/** Teaches the controls at the start of a first game. Runs on the machine of each player. */
UCLASS()
class SUTURE_API USutureTutorial : public UActorComponent
{
	GENERATED_BODY()

public:
	USutureTutorial() { PrimaryComponentTick.bCanEverTick = true; }
	virtual void TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn) override;

	bool IsRunning() const { return Step >= 0; }
	int32 GetStep() const { return Step; }
	int32 GetStepCount() const;
	const TCHAR* Title() const;
	const TCHAR* Text() const;
	const TCHAR* Keys() const;
	/** 0 to 1. */
	float Progress() const;
	/** Seconds since the last completed step, for a short flash. */
	float SinceStep() const { return Since; }
	/** Where the step takes place, for the compass. */
	bool Goal(FVector& Out) const;
	void Finish();

private:
	void Next();
	bool Update(ASuturePlayer* P, float Dt);

	int32 Step = -1;
	float Done = 0.f;
	float Needed = 1.f;
	float Since = 100.f;
	float Wait = 0.f;
	bool bChecked = false;
	FVector LastAt = FVector::ZeroVector;
	FRotator LastLook = FRotator::ZeroRotator;
	ESutureActionType LastType = ESutureActionType::None;
	float LastElapsed = 0.f;
	float StepStart = 0.f;
};
