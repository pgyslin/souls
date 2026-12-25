#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SutureTypes.h"
#include "SutureFx.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UPoseableMeshComponent;
class UProceduralMeshComponent;
class UStaticMesh;
class ASutureCharacter;

UENUM()
enum class ESutureFx : uint8 { Hit, Block, Parry, Heal, Blink, Muzzle, Shockwave, Explosion, Slash, Cast, Telegraph, Implode };

/** Pictures of T_FxSprites, in order. */
namespace SutureSprite
{
	enum { Glow, SmokeA, SmokeB, Flame, Streak, Star, Leaf, Rock, Skull, Gear, Glass, Splat, Hand, Ring, Bolt, Feather };
}

/** Pictures of T_FxSigils, in order. */
namespace SutureSigil
{
	enum { Anchor, Cracks, Stars, Sun, Clock, Rift, Wheel, Thorns, Wind, Shadow };
}

/** One particle: a small picture that faces the camera. */
struct FSutureParticle
{
	FVector Pos = FVector::ZeroVector;
	FVector Vel = FVector::ZeroVector;
	/** Point that attracts the particle, with a force in cm/s2. */
	FVector Pull = FVector::ZeroVector;
	float PullForce = 0.f;
	float Gravity = 0.f;
	float Drag = 0.f;
	float Floor = -MAX_flt;
	float Delay = 0.f;
	float Age = 0.f;
	float Life = 0.5f;
	float Size0 = 10.f;
	float Size1 = 0.f;
	/** Above zero, the particle is stretched along its velocity by this many seconds of travel. */
	float Stretch = 0.f;
	/** Length of a beam along Axis; the particle then keeps this length. */
	float Length = 0.f;
	FVector Axis = FVector::ZeroVector;
	float Rot = 0.f;
	float Spin = 0.f;
	FLinearColor Color = FLinearColor::White;
	FLinearColor End = FLinearColor::White;
	float Alpha = 1.f;
	float White = 1.f;
	uint8 Frame = 0;
	bool bSmoke = false;
};

/** A group of particles thrown at once. Members are set by name, in this order. */
struct FSutureEmit
{
	int32 Frame = 0;
	int32 Count = 10;
	FVector At = FVector::ZeroVector;
	/** Half size of the starting box. */
	FVector Box = FVector::ZeroVector;
	/** Particles start on a horizontal circle and leave it outwards. */
	float Circle = 0.f;
	/** Main direction and half angle in degrees; no direction means every direction. */
	FVector Dir = FVector::ZeroVector;
	float Cone = 25.f;
	float Speed0 = 0.f;
	float Speed1 = 0.f;
	/** Speed added upwards. */
	float Up = 0.f;
	float Life0 = 0.3f;
	float Life1 = 0.6f;
	float Size0 = 10.f;
	float Size1 = 0.f;
	float Gravity = 0.f;
	float Drag = 0.f;
	float Stretch = 0.f;
	float Spin = 0.f;
	float Alpha = 1.f;
	float White = 1.f;
	/** Spread of the start over time. */
	float Over = 0.f;
	float Delay = 0.f;
	float Pull = 0.f;
	FVector PullAt = FVector::ZeroVector;
	float Floor = -MAX_flt;
	FLinearColor Color = FLinearColor::White;
	FLinearColor End = FLinearColor(-1.f, 0.f, 0.f);
	bool bSmoke = false;
};

/** A mesh of the effect with its own life. */
struct FSutureShape
{
	const TCHAR* Mesh = TEXT("/Game/FX/SM_Ring.SM_Ring");
	const TCHAR* Material = TEXT("/Game/FX/M_FxShape.M_FxShape");
	FVector At = FVector::ZeroVector;
	FRotator Rot = FRotator::ZeroRotator;
	/** Turns per axis, in degrees over the whole life. */
	FRotator Turn = FRotator::ZeroRotator;
	FVector Move = FVector::ZeroVector;
	FVector Size0 = FVector(1.f);
	FVector Size1 = FVector(1.f);
	/** Below 1 the size changes quickly at first. */
	float Ease = 0.5f;
	float Delay = 0.f;
	float Life = 0.4f;
	float In = 0.f;
	float Out = 0.4f;
	float Sweep0 = 1.f;
	float Sweep1 = 1.f;
	float Tail = 2.f;
	float Erode0 = 0.f;
	float Erode1 = 0.8f;
	float Power = 6.f;
	float Edge = 1.6f;
	float TileU = 2.f;
	float TileV = 1.f;
	float Scroll = 0.6f;
	int32 Frame = 0;
	FLinearColor Color = FLinearColor::White;
	FLinearColor Core = FLinearColor::White;
	/** Keeps the material of the mesh: rocks and other solid things. */
	bool bSolid = false;
};

/** A circle projected on the ground. */
struct FSutureMark
{
	int32 Frame = 0;
	FVector At = FVector::ZeroVector;
	float Radius = 200.f;
	float Delay = 0.f;
	float Life = 1.f;
	/** Fraction of the life used to draw the circle from its centre. */
	float Reveal = 0.25f;
	float Out = 0.6f;
	float Turn = 0.f;
	float Power = 5.f;
	/** Above zero, burns the ground below. */
	float Dark = 0.f;
	FLinearColor Color = FLinearColor::White;
	FLinearColor Core = FLinearColor::White;
};

/** Every particle of the world: one actor and two draw calls. Never replicated. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureParticles : public AActor
{
	GENERATED_BODY()

public:
	ASutureParticles();
	virtual void Tick(float Dt) override;
	static ASutureParticles* Get(const UObject* Context);
	void Add(const FSutureParticle& P);

private:
	void Draw(UInstancedStaticMeshComponent* Mesh, TArray<FSutureParticle>& List, int32& Shown, float Dt, const FVector& Eye, const FVector& Up);

	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Bright;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Smoke;
	TArray<FSutureParticle> BrightList;
	TArray<FSutureParticle> SmokeList;
	int32 BrightShown = 0;
	int32 SmokeShown = 0;
};

/** Short-lived local effect made of meshes, ground circles and one light. Never replicated. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureFxActor : public AActor
{
	GENERATED_BODY()

public:
	ASutureFxActor();
	virtual void Tick(float Dt) override;

	static ASutureFxActor* Make(const UObject* Context, const FVector& At, const FRotator& Rot = FRotator::ZeroRotator);
	ASutureFxActor* Shape(const FSutureShape& S);
	ASutureFxActor* Mark(const FSutureMark& M);
	ASutureFxActor* Glow(const FLinearColor& Color, float Power, float Radius, float Life, float Delay = 0.f);
	/** Position in the world of a point given in the effect's own axes. */
	FVector World(const FVector& Local) const { return GetActorTransform().TransformPosition(Local); }

private:
	struct FShape { FSutureShape Def; UStaticMeshComponent* Comp; UMaterialInstanceDynamic* Mat; };
	struct FMark { FSutureMark Def; UDecalComponent* Comp; UMaterialInstanceDynamic* Mat; };
	void Extend(float Until);

	TArray<FShape> Shapes;
	TArray<FMark> Marks;
	UPROPERTY() TObjectPtr<UPointLightComponent> Light;
	float LightPower = 0.f;
	float LightLife = 0.f;
	float LightDelay = 0.f;
	float Age = 0.f;
	float Until = 0.f;
};

/** Ribbon of light left by a weapon. Follows the real path of the blade. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureTrail : public AActor
{
	GENERATED_BODY()

public:
	ASutureTrail();
	virtual void Tick(float Dt) override;
	static void Start(ASutureCharacter* From, UStaticMeshComponent* Weapon, const FLinearColor& Color, const FLinearColor& Core, float FromTime, float ToTime, float Keep);
	/** Ends of the cutting edge in the world. */
	static bool Edge(const UStaticMeshComponent* Weapon, FVector& Base, FVector& Tip);

private:
	struct FSample { FVector Base; FVector Tip; float Time; float Along; };

	UPROPERTY() TObjectPtr<UProceduralMeshComponent> Ribbon;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	TWeakObjectPtr<ASutureCharacter> Owner_;
	TWeakObjectPtr<UStaticMeshComponent> Weapon;
	TArray<FSample> Samples;
	uint8 Serial = 0;
	FName Attack;
	float From = 0.f;
	float To = 0.f;
	float Keep = 0.2f;
	float Clock = 0.f;
	float LastSample = 0.f;
};

/** Frozen image of a body that fades away. */
UCLASS(NotPlaceable, Transient)
class SUTURE_API ASutureGhost : public AActor
{
	GENERATED_BODY()

public:
	ASutureGhost();
	virtual void Tick(float Dt) override;
	static void Leave(ASutureCharacter* Of, const FLinearColor& Color, const FLinearColor& Core, float Life, const FVector& Velocity = FVector::ZeroVector, float Delay = 0.f);

private:
	UPROPERTY() TObjectPtr<UPoseableMeshComponent> Body;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> Mat;
	FVector Velocity = FVector::ZeroVector;
	float Age = 0.f;
	float Life = 0.4f;
	float Delay = 0.f;
};

UCLASS()
class SUTURE_API USutureFxLib : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Effects shared by everyone: parry, block, healing, dodge and plain blows. */
	static void Burst(const UObject* World, ESutureFx Kind, const FVector& At, const FLinearColor& Color, float Scale, const FRotator& Rot = FRotator::ZeroRotator, float Duration = 0.f);
	static void Emit(const UObject* World, const FSutureEmit& E);
	/** A straight line of light, or a lightning bolt when Jag is above zero. */
	static void Beam(const UObject* World, const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life, float Jag = 0.f, float Delay = 0.f);
	static FVector Ground(const UObject* World, const FVector& At);
	/** Shakes the view of the local player, less from afar. */
	static void Shake(const UObject* World, const FVector& At, float Amount, float Reach = 1800.f);
	static bool CanShow(const UObject* World);
	/** Plays /Game/Audio/S_<Name>, or a random S_<Name>_1..4 variant when they exist. */
	static void Sound(const UObject* World, FName Name, const FVector& At, float Volume = 1.f, float Pitch = 1.f);
	static class USoundBase* FindSound(FName Name);
	/** Volume of the effects and strength of the lights, chosen by the player. */
	static float Loudness;
	static float Glare;
	/** Effect assets stay loaded once used. */
	template <typename T> static T* Asset(const TCHAR* Path) { return Cast<T>(Load(Path)); }

private:
	static UObject* Load(const TCHAR* Path);
};

/** The look of every attack, chosen by the Style column of the attack table. */
struct SUTURE_API FSutureSpell
{
	/** The character begins the attack. */
	static void Windup(ASutureCharacter* From, FName Id, const FSutureAttackRow& Row);
	/** The blow lands or the spell leaves. */
	static void Strike(ASutureCharacter* From, FName Id, const FSutureAttackRow& Row);
	/** Someone was hit. */
	static void Hit(const UObject* World, FName Id, const FSutureAttackRow& Row, const FVector& At, const FVector& Dir, float Amount);
	/** A projectile moved. */
	static void Fly(AActor* Projectile, FName Id, const FSutureAttackRow& Row, const FVector& A, const FVector& B, float Age);
	/** A projectile starts; sets its body. */
	static void Body(AActor* Projectile, UStaticMeshComponent* Mesh, FName Id, const FSutureAttackRow& Row);
	/** Ground strike: warning, then blow. */
	static void Warn(const UObject* World, FName Id, const FSutureAttackRow& Row, const FVector& At, float Delay);
	static void Blast(const UObject* World, FName Id, const FSutureAttackRow& Row, const FVector& At);
};
