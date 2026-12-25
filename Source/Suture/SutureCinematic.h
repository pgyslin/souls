#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureCinematic.generated.h"

class ACameraActor;
class ASuturePlayerController;
class UAudioComponent;

/** One camera move with its narration. */
USTRUCT(BlueprintType)
struct FSutureShot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform From;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform To;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FovFrom = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float FovTo = 45.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Duration = 7.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FString Subtitle;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FName Voice;
};

/** Plays the introduction in the menu level, with the game's own models and lighting. */
UCLASS()
class SUTURE_API ASutureCinematic : public AActor
{
	GENERATED_BODY()

public:
	ASutureCinematic();
	virtual void Tick(float Dt) override;

	static void Play(ASuturePlayerController* PC);
	static void Stop(ASuturePlayerController* PC);
	static ASutureCinematic* Find(const UObject* World);

	UPROPERTY(EditAnywhere, BlueprintReadWrite) TArray<FSutureShot> Shots;
	/** Camera of the main menu. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FTransform MenuView;

	bool IsPlaying() const { return Index >= 0; }
	const FString& Subtitle() const;
	/** 1 is black. */
	float Fade() const;

private:
	void Apply(const FTransform& T, float Fov);
	void BeginShot();

	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	UPROPERTY() TObjectPtr<UAudioComponent> Voice;
	UPROPERTY() TObjectPtr<ASuturePlayerController> Viewer;
	int32 Index = -1;
	float Time = 0.f;
	float MenuTime = 0.f;
};

/** Looping animated figure used as set dressing. */
UCLASS()
class SUTURE_API ASutureProp : public AActor
{
	GENERATED_BODY()

public:
	ASutureProp();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<class USkeletalMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere, BlueprintReadWrite) TObjectPtr<class UStaticMeshComponent> Weapon;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) TObjectPtr<class UAnimSequence> Anim;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Rate = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) float Offset = 0.f;
	/** Constant drift in cm per second and degrees per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FVector Drift = FVector::ZeroVector;
	UPROPERTY(EditAnywhere, BlueprintReadWrite) FRotator Spin = FRotator::ZeroRotator;
	void Restart();

private:
	FTransform Start;
};
