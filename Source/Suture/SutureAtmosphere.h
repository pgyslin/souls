#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SutureAtmosphere.generated.h"

class ASutureFlame;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;

/** Light, haze and colours of one part of the world. */
struct FSutureAir
{
	FLinearColor Sun = FLinearColor::White;
	float SunPower = 6.f;
	FLinearColor Sky = FLinearColor::White;
	float SkyPower = 2.f;
	FLinearColor Fog = FLinearColor::Black;
	float FogDensity = 0.02f;
	FLinearColor Mist = FLinearColor::White;
	float Saturation = 1.f;
	float Contrast = 1.f;
	FLinearColor Gain = FLinearColor::White;
	FLinearColor Shadows = FLinearColor::White;
	float Exposure = 0.f;

	void Add(const FSutureAir& O, float W);
	static FSutureAir Zero();
};

/** What floats in the air: petals, flakes, embers, fireflies. */
struct FSutureMotes
{
	FLinearColor A = FLinearColor::White;
	FLinearColor B = FLinearColor::White;
	/** 0 soft dot, 1 petal, 2 flake. */
	float Shape = 0.f;
	float Size = 5.f;
	/** Share of the particles that exist. 0 is an empty layer. */
	float Amount = 0.f;
	float Swirl = 40.f;
	float Spin = 1.f;
	float Flat = 0.f;
	float Long = 1.f;
	float Blink = 0.f;
	/** How much of the background a particle hides. 0 only adds light. */
	float Cover = 0.f;
	float Power = 1.f;
	/** Speed in cm per second. */
	FVector Flow = FVector::ZeroVector;
	FVector Box = FVector(3000, 3000, 1500);
};

/**
 * Weather of the world, seen from the camera: blends sun, haze and colours between the zones, fills the air around the camera,
 * tells the shaders where the characters stand, and lets the nearest fires cast shadows. Exists on every machine, replicates nothing.
 */
UCLASS()
class SUTURE_API ASutureAtmosphere : public AActor
{
	GENERATED_BODY()

public:
	ASutureAtmosphere();
	virtual void BeginPlay() override;
	virtual void Tick(float Dt) override;

	/** Square map of the zones, row by row along Y: R frost, G ravine, B corruption, A fortress. */
	UPROPERTY(EditAnywhere) TArray<FColor> Cells;
	/** Side of the square world, in cm. */
	UPROPERTY(EditAnywhere) float Span = 102400.f;
	/** Centre and radius of the lake, in cm. */
	UPROPERTY(EditAnywhere) FVector Lake = FVector::ZeroVector;
	UPROPERTY(EditAnywhere) float LakeRadius = 6000.f;

	enum EZone { Heath, Fort, Ravine, Frost, Maw, Water, Zones };
	/** Zone that dominates around the camera. */
	EZone Current() const { return Now; }

private:
	void Weigh(const FVector& At, float (&W)[Zones]) const;
	void Apply();
	void Air(float Dt, const FVector& Eye);
	void Share(const FVector& Eye);
	void Fires(const FVector& Eye);
	const struct FSutureOptions& Options() const;

	UPROPERTY() TObjectPtr<class UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<class USkyLightComponent> Sky;
	UPROPERTY() TObjectPtr<class UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<class APostProcessVolume> Post;
	UPROPERTY() TObjectPtr<class UMaterialParameterCollection> Shared;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Clouds;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> CloudMats;
	UPROPERTY() TArray<TObjectPtr<ASutureFlame>> Flames;
	float Weight[Zones] = {1.f, 0.f, 0.f, 0.f, 0.f, 0.f};
	FVector LastEye = FVector(1e9);
	FVector Drift[2] = {FVector::ZeroVector, FVector::ZeroVector};
	EZone Now = Heath;
	EZone Shown = Zones;
	float Fade = 0.f;
	float Clock = 0.f;
	float FireClock = 0.f;
	/** Bloom, grain, vignette and motion blur of the map, before the settings of the player. */
	FVector4f Film = FVector4f(0, 0, 0, 0);
	bool bFirst = true;
};
