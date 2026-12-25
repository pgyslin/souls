#include "SutureAnim.h"
#include "SutureCharacter.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"
#include "GameFramework/CharacterMovementComponent.h"

void FSutureAnimProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	const USutureAnim* Anim = CastChecked<USutureAnim>(Instance);
	Loco = Anim->Loco;
	Guard = Anim->Guard;
	Actions = Anim->Actions;
	if (const ASutureCharacter* C = Cast<ASutureCharacter>(Instance->GetOwningActor()))
	{
		UpperBone = C->LocoRow.UpperBone;
	}
}

static void SutureSample(const FSutureLayer& Layer, FPoseContext& Out)
{
	FAnimationPoseData Data(Out);
	Layer.Seq->GetAnimationPose(Data, FAnimExtractContext(double(Layer.Time), false, {}, Layer.bLoop));
}

bool FSutureAnimProxy::Evaluate(FPoseContext& Output)
{
	Output.ResetToRefPose();
	float Total = 0.f;
	for (const FSutureLayer& Layer : Loco)
	{
		if (!Layer.Seq || Layer.Weight <= 0.001f) continue;
		Total += Layer.Weight;
		FPoseContext Pose(Output);
		SutureSample(Layer, Pose);
		if (Total - Layer.Weight <= 0.001f)
		{
			Output = Pose;
			continue;
		}
		FPoseContext Mixed(Output);
		FAnimationPoseData MixedData(Mixed);
		FAnimationRuntime::BlendTwoPosesTogether(FAnimationPoseData(Output), FAnimationPoseData(Pose), 1.f - Layer.Weight / Total, MixedData);
		Output = Mixed;
	}

	if (Guard.Seq && Guard.Weight > 0.001f)
	{
		const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
		TArray<float> Weights;
		Weights.SetNumZeroed(Output.Pose.GetNumBones());
		const FReferenceSkeleton& Ref = Bones.GetReferenceSkeleton();
		const int32 Root = Ref.FindBoneIndex(UpperBone);
		if (Root != INDEX_NONE)
		{
			for (const FCompactPoseBoneIndex Index : Output.Pose.ForEachBoneIndex())
			{
				const int32 MeshIndex = Bones.MakeMeshPoseIndex(Index).GetInt();
				if (MeshIndex == Root || Ref.BoneIsChildOf(MeshIndex, Root)) Weights[Index.GetInt()] = Guard.Weight;
			}
			FPoseContext Pose(Output);
			SutureSample(Guard, Pose);
			FPoseContext Mixed(Output);
			FAnimationPoseData MixedData(Mixed);
			FAnimationRuntime::BlendTwoPosesTogetherPerBone(FAnimationPoseData(Output), FAnimationPoseData(Pose), Weights, MixedData);
			Output = Mixed;
		}
	}

	for (const FSutureLayer& Layer : Actions)
	{
		if (!Layer.Seq || Layer.Weight <= 0.001f) continue;
		if (Layer.Seq->IsValidAdditive())
		{
			// An additive sequence only holds differences, with bone scales near zero: used as a full pose it makes the body vanish.
			FPoseContext Delta(Output, true);
			SutureSample(Layer, Delta);
			FAnimationPoseData BaseData(Output);
			FAnimationRuntime::AccumulateAdditivePose(BaseData, FAnimationPoseData(Delta), Layer.Weight, Layer.Seq->GetAdditiveAnimType());
			continue;
		}
		FPoseContext Pose(Output);
		SutureSample(Layer, Pose);
		if (Layer.Weight >= 0.999f)
		{
			Output = Pose;
			continue;
		}
		FPoseContext Mixed(Output);
		FAnimationPoseData MixedData(Mixed);
		FAnimationRuntime::BlendTwoPosesTogether(FAnimationPoseData(Output), FAnimationPoseData(Pose), 1.f - Layer.Weight, MixedData);
		Output = Mixed;
	}
	Output.Pose.NormalizeRotations();
	return true;
}

void USutureAnim::PlayAction(const UAnimSequence* Seq, float BlendIn)
{
	if (!Seq) return;
	if (Actions.Num() >= 3) Actions.RemoveAt(0);
	FSutureLayer& Layer = Actions.AddDefaulted_GetRef();
	Layer.Seq = Seq;
	bActionActive = true;
	BlendRate = 1.f / FMath::Max(BlendIn, 0.01f);
}

void USutureAnim::StopAction(float BlendOut)
{
	bActionActive = false;
	BlendRate = 1.f / FMath::Max(BlendOut, 0.01f);
}

void USutureAnim::NativeUpdateAnimation(float Dt)
{
	const ASutureCharacter* C = Cast<ASutureCharacter>(GetOwningActor());
	if (!C) return;

	// Actions: the newest one fades in over the older ones; all fade out together at the end.
	for (int32 i = Actions.Num() - 1; i >= 0; --i)
	{
		FSutureLayer& Layer = Actions[i];
		if (i == Actions.Num() - 1 && bActionActive)
		{
			Layer.Weight = FMath::Min(1.f, Layer.Weight + Dt * BlendRate);
			Layer.Time = C->GetActionAnimTime(Layer.Seq);
		}
		else if (!bActionActive)
		{
			Layer.Weight -= Dt * BlendRate;
		}
	}
	if (Actions.Num() > 1 && bActionActive && Actions.Last().Seq->IsValidAdditive())
	{
		// An additive action does not cover the older ones, so they fade out under it.
		for (int32 i = Actions.Num() - 2; i >= 0; --i)
		{
			Actions[i].Weight -= Dt * 6.f;
			if (Actions[i].Weight <= 0.f) Actions.RemoveAt(i);
		}
	}
	else if (Actions.Num() > 1 && Actions.Last().Weight >= 1.f) Actions.RemoveAt(0, Actions.Num() - 1);
	Actions.RemoveAll([this](const FSutureLayer& L) { return !bActionActive && L.Weight <= 0.f; });

	// Locomotion.
	const FSutureLocoSet& L = C->LocoSet;
	const FVector Local = C->GetActorTransform().InverseTransformVectorNoScale(C->GetVelocity());
	SmoothVelocity = FMath::Vector2DInterpTo(SmoothVelocity, FVector2D(Local), Dt, 10.f);
	const float Speed = SmoothVelocity.Size();
	const float MeshScale = FMath::Max(0.1f, C->GetMesh()->GetRelativeScale3D().X);
	const float Walk = C->LocoRow.WalkSpeed * MeshScale;
	const float Jog = FMath::Max(Walk + 1.f, C->LocoRow.JogSpeed * MeshScale);

	Loco.Reset();
	auto Add = [this](const UAnimSequence* Seq, float Time, float Weight)
	{
		if (Seq && Weight > 0.001f) Loco.Add({ Seq, Time, Weight, true });
	};
	IdleTime += Dt;
	const float IdleLen = L.Idle ? L.Idle->GetPlayLength() : 1.f;

	const bool bFalling = C->GetCharacterMovement() && C->GetCharacterMovement()->IsFalling() && L.Fall;
	if (const UAnimSequence* Waiting = C->GetWaitingPose())
	{
		Add(Waiting, 0.f, 1.f);
	}
	else if (bFalling)
	{
		Add(L.Fall, FMath::Fmod(IdleTime, L.Fall->GetPlayLength()), 1.f);
	}
	else
	{
		const float Moving = FMath::Clamp(Speed / FMath::Max(Walk * 0.6f, 1.f), 0.f, 1.f);
		const float JogAlpha = L.JogF ? FMath::Clamp((Speed - Walk) / (Jog - Walk), 0.f, 1.f) : 0.f;
		const UAnimSequence* RefSeq = JogAlpha > 0.5f ? L.JogF : L.WalkF;
		if (RefSeq)
		{
			const float RefSpeed = FMath::Lerp(Walk, Jog, JogAlpha);
			Phase = FMath::Frac(Phase + Dt / RefSeq->GetPlayLength() * FMath::Clamp(Speed / RefSpeed, 0.5f, 2.2f));
		}
		Add(L.Idle, FMath::Fmod(IdleTime, IdleLen), 1.f - Moving);
		const FVector2D Dir = Speed > 1.f ? SmoothVelocity / Speed : FVector2D(1.f, 0.f);
		const float SumAbs = FMath::Max(FMath::Abs(Dir.X) + FMath::Abs(Dir.Y), 0.01f);
		const float Wx = FMath::Abs(Dir.X) / SumAbs * Moving;
		const float Wy = FMath::Abs(Dir.Y) / SumAbs * Moving;
		auto AddPair = [&](const UAnimSequence* W, const UAnimSequence* J, float Weight)
		{
			if (!J || !W) { const UAnimSequence* S = W ? W : J; if (S) Add(S, Phase * S->GetPlayLength(), Weight); return; }
			Add(W, Phase * W->GetPlayLength(), Weight * (1.f - JogAlpha));
			Add(J, Phase * J->GetPlayLength(), Weight * JogAlpha);
		};
		AddPair(Dir.X >= 0.f ? L.WalkF : L.WalkB, Dir.X >= 0.f ? L.JogF : L.JogB, Wx);
		AddPair(Dir.Y >= 0.f ? L.WalkR : L.WalkL, Dir.Y >= 0.f ? L.JogR : L.JogL, Wy);
	}

	Guard.Seq = L.Block;
	Guard.bLoop = true;
	Guard.Time = L.Block ? FMath::Fmod(IdleTime, L.Block->GetPlayLength()) : 0.f;
	Guard.Weight = FMath::FInterpConstantTo(Guard.Weight, C->bBlocking && L.Block ? 1.f : 0.f, Dt, 9.f);
}
