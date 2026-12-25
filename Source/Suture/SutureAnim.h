#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "SutureAnim.generated.h"

/** One sequence sampled at an explicit time. */
struct FSutureLayer
{
	const UAnimSequence* Seq = nullptr;
	float Time = 0.f;
	float Weight = 0.f;
	bool bLoop = false;
};

struct FSutureAnimProxy : public FAnimInstanceProxy
{
	explicit FSutureAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	TArray<FSutureLayer, TInlineAllocator<8>> Loco;
	FSutureLayer Guard;
	TArray<FSutureLayer, TInlineAllocator<4>> Actions;
	FName UpperBone;
	float AimPitch = 0.f;
};

/**
 * Native animation for every character: directional locomotion, a guard layered on the upper
 * body, and full-body actions whose time is driven by gameplay. It needs no Animation Blueprint.
 */
UCLASS(Transient)
class SUTURE_API USutureAnim : public UAnimInstance
{
	GENERATED_BODY()

public:
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

	/** Starts an action. Its time is then read from the owning character each frame. */
	void PlayAction(const UAnimSequence* Seq, float BlendIn);
	void StopAction(float BlendOut);

	TArray<FSutureLayer, TInlineAllocator<8>> Loco;
	FSutureLayer Guard;
	TArray<FSutureLayer, TInlineAllocator<4>> Actions;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FSutureAnimProxy(this); }

private:
	bool bActionActive = false;
	float BlendRate = 8.f;
	float Phase = 0.f;
	float IdleTime = 0.f;
	FVector2D SmoothVelocity = FVector2D::ZeroVector;
};
