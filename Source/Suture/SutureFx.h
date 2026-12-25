#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SutureTypes.h"
#include "SutureFx.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class ASutureCharacter;

UENUM()
enum class ESutureFx : uint8 { Hit, Block, Parry, Heal, Blink, Muzzle, Shockwave, Explosion, Slash, Cast, Telegraph, Implode };

/** Short-lived local effect: sparks, one animated mesh and a light. Never replicated. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureFxActor : public AActor
{
	GENERATED_BODY()

public:
	ASutureFxActor();
	virtual void Tick(float Dt) override;
	void Setup(ESutureFx InKind, FLinearColor InColor, float InScale, float InDuration);

private:
	struct FSpark { FVector Pos; FVector Vel; float Life; float Size; };

	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Sparks;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Shape;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> SparkMat;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ShapeMat;
	TArray<FSpark> Data;
	ESutureFx Kind = ESutureFx::Hit;
	FLinearColor Color;
	float Scale = 1.f;
	float Age = 0.f;
	float Duration = 0.5f;
	float LightPower = 0.f;
	float Gravity = 900.f;
};

UCLASS()
class SUTURE_API USutureFxLib : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	static ASutureFxActor* Burst(const UObject* World, ESutureFx Kind, const FVector& At, const FLinearColor& Color, float Scale, const FRotator& Rot = FRotator::ZeroRotator, float Duration = 0.f);
	static void AttackFx(ASutureCharacter* From, const FSutureAttackRow& Row);
	/** Plays /Game/Audio/S_<Name>, or a random S_<Name>_1..4 variant when they exist. */
	static void Sound(const UObject* World, FName Name, const FVector& At, float Volume = 1.f);
	static class USoundBase* FindSound(FName Name);
};
