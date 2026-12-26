#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureTypes.h"
#include "SutureWorld.generated.h"

class ASutureEnemy;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class UPointLightComponent;
class UStaticMeshComponent;

/** Checkpoint: rest, level up, travel. */
UCLASS()
class SUTURE_API ASutureAnchor : public AActor
{
	GENERATED_BODY()

public:
	ASutureAnchor();
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName AnchorId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString DisplayName;
	UPROPERTY(Replicated) bool bLit = false;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMeshComponent> Core;
	/** Smooth shape that stands for the whole device, so that nobody gets caught between its blades. */
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UCapsuleComponent> Blocker;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
};

/** Spawns one enemy and brings it back when the party rests or is defeated. */
UCLASS()
class SUTURE_API ASutureSpawnPoint : public AActor
{
	GENERATED_BODY()

public:
	ASutureSpawnPoint();
	void Respawn();

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName EnemyId;
	UPROPERTY() TObjectPtr<ASutureEnemy> Enemy;
};

/** Boss arena: closes with a barrier while the fight lasts. */
UCLASS()
class SUTURE_API ASutureArena : public AActor
{
	GENERATED_BODY()

public:
	ASutureArena();
	virtual void PostInitializeComponents() override;
	virtual void Tick(float Dt) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	void ResetFight();
	bool IsActive() const { return bActive; }
	/** Closed by the seals or by a step of the main story. */
	bool IsSealed() const;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName BossId;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) int32 Seal = 1;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Radius = 1800.f;
	/** The last arena stays sealed until the three seals are broken. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bNeedsSeals = false;
	UPROPERTY() TObjectPtr<ASutureEnemy> Boss;
	UPROPERTY(Replicated) bool bActive = false;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Wall;
	TArray<TObjectPtr<UBoxComponent>> Blocks;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> WallMat;
	float Shown = 0.f;
	bool bBlocksBuilt = false;
};

/** Many copies of one mesh: rocks, grass, rubble. */
UCLASS()
class SUTURE_API ASutureScatter : public AActor
{
	GENERATED_BODY()

public:
	ASutureScatter();
	virtual void OnConstruction(const FTransform& T) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<class UStaticMesh> Mesh;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FTransform> Items;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bCollide = true;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float CullDistance = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bShadow = true;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UInstancedStaticMeshComponent> Instances;
};

/** Flickering fire or a steady machine glow. */
UCLASS()
class SUTURE_API ASutureFlame : public AActor
{
	GENERATED_BODY()

public:
	ASutureFlame();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Intensity = 30.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) bool bFlicker = true;
	/** Height and width of the visible flame, and how far under the light it starts, in cm. No flame without a height. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FireHigh = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FireWide = 60.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FireDrop = 35.f;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UPointLightComponent> Light;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<UStaticMeshComponent> Mesh;

private:
	float Seed = 0.f;
};

/** Ordered points of interest, used by the compass and by the test bots. */
UCLASS()
class SUTURE_API ASutureRoute : public AActor
{
	GENERATED_BODY()

public:
	ASutureRoute();
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FVector> Points;
	/** Seal reached at the matching point, or 0 for a plain waypoint. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<int32> Goals;
};

/** Shards lost on death. Only their owner can pick them up. */
UCLASS(NotPlaceable)
class SUTURE_API ASutureShards : public AActor
{
	GENERATED_BODY()

public:
	ASutureShards();
	virtual void Tick(float Dt) override;
	int32 Amount = 0;

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Light;
};
