#include "SutureBossAion.h"
#include "SutureCharacter.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureProjectile.h"
#include "SutureWorld.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/CommandLine.h"
#include "Net/UnrealNetwork.h"
#include "UnrealClient.h"

namespace
{
	bool AionStudio() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("SutureAionStudio")); return b; }
	const FName AionSweep("Aion_1"), AionKey("Aion_2"), AionWings("Aion_3"), AionSnake("Aion_4"), AionDive("Aion_5"), AionDome("Aion_6"), AionCall("Aion_7"), AionRain("Aion_8"), AionCry("Aion_9"), AionBack("Aion_10"), AionTurn("Aion_11");
	const FLinearColor AionGold(1.f, 0.62f, 0.16f), AionAmber(1.f, 0.40f, 0.07f), AionPale(1.f, 0.88f, 0.60f);

	constexpr float EchoDelay = 2.3f, EchoGap = 0.85f, EchoScale = 0.55f, CallGap = 0.75f, LeapTime = 0.85f, SnakeFlight = 0.35f;
	constexpr int32 EchoLimit = 6, CallCount = 5;
	/** Longest time one player can be held by one dome. */
	constexpr float SlowMost = 3.5f;

	// --- Wings: yaw of arm, forearm and hand (forward is positive), pitch of the same, spread of the feathers, tilt.
	enum { WRest, WHalf, WOpen, WRaised, WForward, WDive, WWrapped };
	constexpr float WingPose[7][2][8] = {
		{ { -42, -30, -14, 34, -34, -62, 0.12f, 0 }, { -34, -22, -10, -6, -38, -58, 0.10f, 0 } },
		{ { -26, -16, -6, 32, -8, -30, 0.5f, 0 }, { -24, -14, -6, -12, -20, -36, 0.45f, 0 } },
		{ { -10, 0, 8, 26, 14, 8, 1.f, 0 }, { -12, -4, 4, -20, -18, -14, 1.f, 0 } },
		{ { -52, -48, -40, 46, 28, 14, 1.f, 0 }, { -44, -40, -34, 6, 2, -2, 1.f, 0 } },
		{ { 40, 62, 80, 8, 2, -8, 1.f, 0 }, { 34, 54, 72, -26, -22, -18, 1.f, 0 } },
		{ { -46, -40, -34, 58, 6, -26, 0.4f, 0 }, { -36, -32, -28, 20, -14, -34, 0.35f, 0 } },
		{ { 34, 98, 158, 20, -10, -22, 0.f, 0 }, { 30, 92, 150, -4, -16, -24, 0.f, 0 } } };

	void AionReference(const USkeletalMesh* Mesh, TArray<FTransform>& Out)
	{
		const FReferenceSkeleton& Ref = Mesh->GetRefSkeleton();
		Out = Ref.GetRefBonePose();
		for (int32 i = 1; i < Out.Num(); ++i) Out[i] = Out[i] * Out[Ref.GetParentIndex(i)];
	}

	/** Smooth curve through points. */
	FVector AionCurve(const TArray<FVector>& P, float T)
	{
		const int32 N = P.Num() - 1, I = FMath::Clamp(FMath::FloorToInt32(T), 0, N - 1);
		const FVector &A = P[FMath::Max(I - 1, 0)], &B = P[I], &C = P[I + 1], &D = P[FMath::Min(I + 2, N)];
		const float X = T - I;
		return 0.5f * (2.f * B + (C - A) * X + (2.f * A - 5.f * B + 4.f * C - D) * X * X + (3.f * B - A - 3.f * C + D) * X * X * X);
	}

	void AionQuiet(UPrimitiveComponent* C)
	{
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
	}

	/** Outline of a danger on the ground, drawn for a short moment. */
	void AionLine(const UObject* W, FVector A, FVector B, float Life) { USutureFxLib::Beam(W, A, B, AionGold, 3.2f, Life); }
	void AionSector(const UObject* W, const FVector& At, float Yaw, float Range, float Angle, float Life)
	{
		const int32 N = FMath::Max(4, int32(Angle / 15.f));
		FVector Old = At;
		for (int32 i = 0; i <= N; ++i)
		{
			const FVector P = At + FRotator(0, Yaw + Angle * (float(i) / N - 0.5f), 0).Vector() * Range;
			AionLine(W, Old, P, Life);
			Old = P;
		}
		AionLine(W, Old, At, Life);
	}
	void AionLane(const UObject* W, const FVector& At, float Yaw, float Length, float Half, float Life)
	{
		const FVector F = FRotator(0, Yaw, 0).Vector() * Length, S = FRotator(0, Yaw + 90.f, 0).Vector() * Half;
		AionLine(W, At - S, At - S + F, Life);
		AionLine(W, At + S, At + S + F, Life);
		AionLine(W, At + S + F, At - S + F, Life);
		AionLine(W, At - S, At + S, Life);
	}
	FVector AionFloor(const UWorld* W, const FVector& At)
	{
		FHitResult Hit;
		return W->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 200), At - FVector(0, 0, 1500), FCollisionObjectQueryParams(ECC_WorldStatic)) ? Hit.Location + FVector(0, 0, 9) : At;
	}
	const TCHAR* AionSide(const AActor* A) { return A->HasAuthority() ? TEXT("server") : TEXT("client"); }
}

// --- Wings and snake --------------------------------------------------------------------------

void USutureAionDress::Build(USkeletalMeshComponent* InBody, int32 WingCount, bool bSnake, UMaterialInterface* Skin)
{
	Body = InBody;
	USkeletalMesh* Main = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	if (!Main) return;
	TArray<FTransform> Ref;
	AionReference(Main, Ref);
	const FReferenceSkeleton& Bones = Main->GetRefSkeleton();
	auto Make = [this, Skin](const TCHAR* Path, TArray<FTransform>& Out) -> UPoseableMeshComponent*
	{
		USkeletalMesh* M = USutureFxLib::Asset<USkeletalMesh>(Path);
		if (!M) { UE_LOG(LogSuture, Error, TEXT("[AION] %s is missing"), Path); return nullptr; }
		AionReference(M, Out);
		UPoseableMeshComponent* C = NewObject<UPoseableMeshComponent>(GetOwner());
		C->SetupAttachment(Body);
		C->SetSkinnedAssetAndUpdate(M);
		C->SetBoundsScale(3.f);
		AionQuiet(C);
		if (Skin) { C->SetCastShadow(false); for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, Skin); }
		C->RegisterComponent();
		GetOwner()->AddInstanceComponent(C);
		return C;
	};
	const int32 Back = Bones.FindBoneIndex("spine_05");
	if (Back == INDEX_NONE) return;
	for (int32 i = 0; i < WingCount; ++i)
	{
		UPoseableMeshComponent* C = Make(TEXT("/Game/Meshes/Characters/SK_Aion_Wing.SK_Aion_Wing"), WingRef);
		if (!C) break;
		// Upper pair, then lower pair. The right wing is the left one in a mirror.
		const bool bLow = i >= 2;
		const float Side = i % 2 ? -1.f : 1.f, Size = bLow ? 0.80f : 1.f;
		const FVector At(Side * (bLow ? 7.f : 7.4f), bLow ? -13.8f : -16.2f, bLow ? 126.8f : 140.8f);
		const FQuat Turn = Ref[Back].GetRotation().Inverse();
		C->AttachToComponent(Body, FAttachmentTransformRules::KeepRelativeTransform, "spine_05");
		C->SetRelativeTransform(FTransform(Turn, Turn.RotateVector(At - Ref[Back].GetLocation()), FVector(Side * Size, Size, Size)));
		Wings.Add(C);
	}
	if (bSnake) Snake = Make(TEXT("/Game/Meshes/Characters/SK_Aion_Snake.SK_Aion_Snake"), SnakeRef);
	if (Snake && !Skin) for (int32 i : { 0, 1, 2, 3, SnakeRef.Num() - 2, SnakeRef.Num() - 1 }) UE_LOG(LogSuture, Display, TEXT("[AION] snake bone %d %s under %d at %s"), i, *Snake->GetSkinnedAsset()->GetRefSkeleton().GetBoneName(i).ToString(), Snake->GetSkinnedAsset()->GetRefSkeleton().GetParentIndex(i), *SnakeRef[i].GetLocation().ToCompactString());
	// Way of the snake, in centimetres on the body at rest: X to its left, Y in front, Z up. The last eight points are the free neck.
	auto Add = [&](const TCHAR* Bone, float X, float Y, float Z)
	{
		const int32 I = Bones.FindBoneIndex(Bone);
		if (I != INDEX_NONE) Way.Add({ Bone, Ref[I].InverseTransformPosition(FVector(X, Y, Z)) });
	};
	Add(TEXT("pelvis"), 34, -34, 50); Add(TEXT("pelvis"), 12, -46, 52); Add(TEXT("pelvis"), -16, -42, 60); Add(TEXT("pelvis"), -33, -24, 74); Add(TEXT("pelvis"), -35, -2, 90); Add(TEXT("pelvis"), -30, 14, 104);
	const float Turns[][5] = { { -40, 27, 24, 110.5f, 0 }, { 0, 27, 23.5f, 111.5f, 0 }, { 50, 27, 23, 112.5f, 0 }, { 95, 26, 22, 114, 0 }, { 140, 25, 21, 115.5f, 1 }, { 180, 24, 20, 117, 1 }, { 225, 24, 21, 119, 1 }, { 268, 24, 22, 122, 1 }, { 310, 24, 24, 126, 2 }, { 350, 22, 26, 132, 2 }, { 384, 24, 27, 141, 3 } };
	const TCHAR* Spine[] = { TEXT("pelvis"), TEXT("spine_02"), TEXT("spine_03"), TEXT("spine_05") };
	for (const auto& T : Turns) { const float A = FMath::DegreesToRadians(T[0]); Add(Spine[int32(T[4])], T[1] * FMath::Sin(A), T[2] * FMath::Cos(A), T[3]); }
	Add(TEXT("spine_05"), 14.5f, 14, 151); Add(TEXT("spine_05"), 15, 0, 157.5f);
	Add(TEXT("spine_05"), 15, -15, 160); Add(TEXT("spine_05"), 11, -30, 167); Add(TEXT("neck_01"), 4, -38, 181); Add(TEXT("head"), 0, -38, 198); Add(TEXT("head"), 0, -30, 214); Add(TEXT("head"), 0, -15, 223); Add(TEXT("head"), 0, 0, 223); Add(TEXT("head"), 0, 10, 219);
}

FVector USutureAionDress::SnakeHead() const { return Snake ? Snake->GetBoneLocationByName("head", EBoneSpaces::WorldSpace) : Body ? Body->GetComponentLocation() + FVector(0, 0, 350) : FVector::ZeroVector; }

FAionWish USutureAionDress::For(FName Attack, float Elapsed, float Windup, const FVector& Aim)
{
	FAionWish W;
	const float T = Elapsed / FMath::Max(Windup, 0.01f), Since = Elapsed - Windup;
	W.Rate = 6.f;
	if (Attack == AionBack) { W.Wings = T < 1.f ? WDive : WHalf; W.Rate = 9.f; }
	else if (Attack == AionTurn) { W.Wings = T < 0.85f ? WWrapped : Since < 0.6f ? WOpen : WHalf; W.Rate = T < 0.85f ? 5.f : 16.f; }
	else if (Attack == AionCry)
	{
		// The wings close over the wound, then break open.
		W.Wings = T < 0.85f ? WWrapped : Since < 0.9f ? WRaised : WOpen;
		W.Rate = T < 0.85f ? 5.f : 15.f;
		W.Flap = T < 0.85f ? 0.f : 5.f;
		W.Jaw = T < 0.85f ? 4.f : 44.f;
	}
	else if (Attack == AionSweep) { W.Wings = T < 1.f ? WHalf : WDive; W.Rate = T < 1.f ? 5.f : 9.f; }
	else if (Attack == AionKey) { W.Wings = T < 0.8f ? WRaised : WDive; W.Rate = T < 0.8f ? 5.f : 14.f; }
	else if (Attack == AionWings)
	{
		W.Wings = T < 0.88f ? WRaised : Since < 0.35f ? WForward : WOpen;
		W.Rate = T < 0.88f ? 6.f : Since < 0.35f ? 20.f : 5.f;
	}
	else if (Attack == AionSnake)
	{
		W.Wings = WHalf;
		const float Go = Since / SnakeFlight, Back = (Since - SnakeFlight - 0.15f) / 0.55f;
		W.Strike = T < 1.f ? -0.35f * FMath::SmoothStep(0.2f, 0.85f, T) : Go < 1.f ? Go * Go : 1.f - FMath::SmoothStep(0.f, 1.f, Back);
		W.StrikeAt = Aim + FVector(0, 0, 55);
		W.Jaw = T < 0.3f ? 5.f : Go < 1.f ? 42.f : 8.f;
	}
	else if (Attack == AionDive)
	{
		const float Left = Windup - Elapsed;
		W.Wings = Left > LeapTime + 0.1f ? WRaised : Left > LeapTime * 0.45f ? WOpen : Left > 0.f ? WDive : WHalf;
		W.Flap = Left > 0.f && Left < LeapTime ? 26.f : 0.f;
		W.Rate = 10.f;
	}
	else if (Attack == AionDome || Attack == AionCall || Attack == AionRain) { W.Wings = Attack == AionCall ? WRaised : WOpen; W.Flap = Attack == AionRain ? 12.f : 4.f; W.Jaw = 30.f; }
	return W;
}

void USutureAionDress::Pose(float Dt, const FAionWish& Wish)
{
	if (!Body) return;
	Clock += Dt * Wish.Life;
	Alive = Wish.Life;
	Jaw = FMath::FInterpTo(Jaw, Wish.Jaw, Dt, 14.f);
	for (int32 Pair = 0; Pair < 2; ++Pair)
	{
		for (int32 k = 0; k < 8; ++k) Now[Pair][k] = bFirst ? WingPose[Wish.Wings][Pair][k] : FMath::FInterpTo(Now[Pair][k], WingPose[Wish.Wings][Pair][k], Dt, Wish.Rate * (Pair ? 0.85f : 1.f));
		Beat[Pair] = Wish.Flap > 0.f ? Wish.Flap * FMath::Sin(Clock * 13.f - Pair * 0.8f) : 1.8f * FMath::Sin(Clock * 1.15f - Pair * 0.7f) * Alive;
	}
	bFirst = false;
	for (int32 i = 0; i < Wings.Num(); ++i) PoseWing(i);
	if (Snake) PoseSnake(Wish);
}

void USutureAionDress::PoseWing(int32 Index)
{
	UPoseableMeshComponent* C = Wings[Index];
	const int32 Pair = Index / 2;
	const float* P = Now[Pair];
	const float B = Beat[Pair];
	const FQuat Arm = FRotator(P[3] + B, P[0], 0).Quaternion(), Fore = FRotator(P[4] + B * 1.5f, P[1], 0).Quaternion(), Hand = FRotator(P[5] + B * 2.f, P[2], 0).Quaternion();
	const FReferenceSkeleton& Bones = C->GetSkinnedAsset()->GetRefSkeleton();
	const int32 N = FMath::Min(WingRef.Num(), C->BoneSpaceTransforms.Num());
	TArray<FQuat, TInlineAllocator<32>> Turn;
	TArray<FTransform, TInlineAllocator<32>> At;
	Turn.SetNum(N);
	At.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		const int32 Up = Bones.GetParentIndex(i);
		const FString Name = Bones.GetBoneName(i).ToString();
		FQuat Q = Up == INDEX_NONE ? FQuat::Identity : Turn[Up];
		if (Name == TEXT("arm")) Q = Arm;
		else if (Name == TEXT("fore")) Q = Fore;
		else if (Name == TEXT("hand")) Q = Hand;
		else if (Name.Len() == 2 && FChar::IsDigit(Name[1]))
		{
			// A closed feather hangs down, whatever the arm does; an open one keeps its place on the arm.
			const int32 K = Name[1] - '0';
			const float Rest = Name[0] == 'p' ? FMath::Lerp(4.f, -66.f, FMath::Pow(K / 8.f, 0.92f)) : Name[0] == 's' ? FMath::Lerp(-72.f, -96.f, K / 9.f) : FMath::Lerp(-97.f, -108.f, K / 3.f);
			const float Yaw = Name[0] == 'p' ? P[2] : Name[0] == 's' ? P[1] : P[0];
			const float Down = (Name[0] == 'p' ? -84.f - K * 0.8f : -92.f) - Rest;
			Q = FQuat::Slerp(FRotator(Down, Yaw, 0).Quaternion(), Q, FMath::Clamp(P[6], 0.f, 1.f));
		}
		Turn[i] = Q;
		const FVector Loc = Up == INDEX_NONE ? WingRef[i].GetLocation() : At[Up].GetLocation() + Turn[Up].RotateVector(WingRef[i].GetLocation() - WingRef[Up].GetLocation());
		At[i] = FTransform(Q * WingRef[i].GetRotation(), Loc, WingRef[i].GetScale3D());
		C->BoneSpaceTransforms[i] = Up == INDEX_NONE ? At[i] : At[i].GetRelativeTransform(At[Up]);
	}
	C->MarkRefreshTransformDirty();
}

void USutureAionDress::PoseSnake(const FAionWish& Wish)
{
	TArray<FVector> P;
	for (const FPoint& W : Way) P.Add(Body->GetSocketTransform(W.Bone, RTS_Component).TransformPosition(W.Local));
	const int32 Free = P.Num() - 8;
	if (Free < 4) return;
	// The coils breathe; the neck balances from side to side.
	for (int32 i = 0; i < P.Num(); ++i)
	{
		const float Loose = i < Free ? 0.5f : 1.f + (i - Free) * 0.55f;
		P[i] += FVector(FMath::Sin(Clock * 0.9f - i * 0.55f) * Loose, FMath::Cos(Clock * 0.7f - i * 0.4f) * Loose * 0.4f, FMath::Sin(Clock * 1.1f - i * 0.5f) * Loose * 0.5f) * Alive;
	}
	if (!FMath::IsNearlyZero(Wish.Strike))
	{
		const FVector Goal = Wish.Strike > 0.f ? Body->GetComponentTransform().InverseTransformPosition(Wish.StrikeAt) : FVector::ZeroVector;
		const FVector Base = P[Free - 1], Top = P.Last();
		for (int32 i = 0; i < 8; ++i)
		{
			const float T = (i + 1) / 8.f;
			if (Wish.Strike < 0.f) P[Free + i] += FVector(0, -34.f, 16.f) * (-Wish.Strike / 0.35f) * T * T;  // Drawn back like a bow.
			else
			{
				const FVector A = FMath::Lerp(Base, FVector(Base.X, Base.Y + 25.f, Base.Z + 45.f), T), B = FMath::Lerp(FVector(Base.X, Base.Y + 25.f, Base.Z + 45.f), Goal, T);
				P[Free + i] = FMath::Lerp(P[Free + i], FMath::Lerp(A, B, T), FMath::Min(1.f, Wish.Strike * 1.2f));
				if (i == 7) P[Free + i] = FMath::Lerp(Top, Goal, Wish.Strike);
			}
		}
	}
	// Length along the way, then one bone at each step from the head backwards. A longer way stretches the whole snake.
	constexpr int32 Per = 6;
	const int32 Steps = (P.Num() - 1) * Per;
	TArray<float> Long;
	TArray<FVector> Line;
	Long.SetNum(Steps + 1);
	Line.SetNum(Steps + 1);
	for (int32 i = 0; i <= Steps; ++i) { Line[i] = AionCurve(P, float(i) / Per); Long[i] = i ? Long[i - 1] + FVector::Dist(Line[i], Line[i - 1]) : 0.f; }
	const float Whole = 440.f, All = Long.Last(), Stretch = Wish.Strike > 0.f ? FMath::Max(1.f, All / Whole) : FMath::Min(1.f, All / Whole);
	int32 Hint = Steps - 1;
	auto Sample = [&](float S)
	{
		while (Hint > 0 && Long[Hint] > S) --Hint;
		while (Hint < Steps - 1 && Long[Hint + 1] < S) ++Hint;
		return FMath::Lerp(Line[Hint], Line[Hint + 1], FMath::Clamp((S - Long[Hint]) / FMath::Max(Long[Hint + 1] - Long[Hint], 0.01f), 0.f, 1.f));
	};
	static const FQuat Rest = FRotationMatrix::MakeFromXZ(FVector(0, 0, 1), FVector(0, -1, 0)).ToQuat().Inverse();
	const FReferenceSkeleton& Bones = Snake->GetSkinnedAsset()->GetRefSkeleton();
	const int32 N = FMath::Min(SnakeRef.Num(), Snake->BoneSpaceTransforms.Num());
	FTransform Skull;
	TArray<FTransform, TInlineAllocator<56>> Now_;
	Now_.SetNum(N);
	for (int32 i = 0; i < N; ++i)
	{
		const FName Name = Bones.GetBoneName(i);
		const int32 Up = Bones.GetParentIndex(i);
		FTransform T;
		if (Name != "jaw" && Name != "head" && Name.ToString()[0] != 'b') T = SnakeRef[i];
		else if (Name == "jaw")
		{
			const FQuat Q = Skull.GetRotation() * FQuat(FVector(1, 0, 0), -FMath::DegreesToRadians(Jaw));
			T = FTransform(Q * SnakeRef[i].GetRotation(), Skull.GetLocation() + Skull.GetRotation().RotateVector(SnakeRef[i].GetLocation() - FVector(0, 0, Whole)), SnakeRef[i].GetScale3D());
		}
		else
		{
			const float Back = (Whole - FMath::Clamp(float(SnakeRef[i].GetLocation().Z), 0.f, Whole)) * Stretch, S = All - Back;
			const FVector At = Sample(S), Dir = (Sample(FMath::Min(S + 5.f, All)) - Sample(FMath::Max(S - 5.f, 0.f))).GetSafeNormal();
			const FVector Out = At - FVector(0, 0, FMath::Min(At.Z, 192.f));
			const FQuat Q = FRotationMatrix::MakeFromXZ(Dir, Out.GetSafeNormal()).ToQuat() * Rest;
			T = FTransform(Q * SnakeRef[i].GetRotation(), At, SnakeRef[i].GetScale3D());
			if (Name == "head") Skull = FTransform(Q, At);
		}
		Now_[i] = T;
		Snake->BoneSpaceTransforms[i] = Up == INDEX_NONE ? T : T.GetRelativeTransform(Now_[Up]);
	}
	Snake->MarkRefreshTransformDirty();
}

// --- Echo -------------------------------------------------------------------------------------

ASutureAionEcho::ASutureAionEcho()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = Root = CreateDefaultSubobject<USceneComponent>("Root");
	Body = CreateDefaultSubobject<USkeletalMeshComponent>("Body");
	Body->SetupAttachment(Root);
	Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	Body->SetCastShadow(false);
	Body->SetVisibility(false);
	AionQuiet(Body);
}

void ASutureAionEcho::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureAionEcho, Attack, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureAionEcho, Aim, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureAionEcho, From, COND_InitialOnly);
	DOREPLIFETIME(ASutureAionEcho, Of);
}

void ASutureAionEcho::BeginPlay()
{
	Super::BeginPlay();
	Start = GetActorLocation();
	UE_LOG(LogSuture, Display, TEXT("[ECHO] %s shows %s at %s, living=%d"), AionSide(this), *Attack.ToString(), *Start.ToCompactString(), USutureBossAion::Living(this));
}

void ASutureAionEcho::EndPlay(const EEndPlayReason::Type Reason)
{
	UE_LOG(LogSuture, Display, TEXT("[ECHO] %s ends %s, living=%d"), AionSide(this), *Attack.ToString(), USutureBossAion::Living(this));
	Super::EndPlay(Reason);
}

bool ASutureAionEcho::Dress()
{
	if (!Of || !Of->GetMesh()->GetSkeletalMeshAsset()) return false;
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(Attack);
	UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxGhost.M_FxGhost"));
	if (!Row || !Base) return false;
	Mat = UMaterialInstanceDynamic::Create(Base, this);
	Mat->SetVectorParameterValue("Color", AionAmber);
	Mat->SetVectorParameterValue("Core", AionPale);
	Mat->SetScalarParameterValue("Edge", 1.7f);
	Mat->SetScalarParameterValue("Power", 1.6f);
	Mat->SetScalarParameterValue("Fade", 0.f);
	Body->SetSkeletalMesh(Of->GetMesh()->GetSkeletalMeshAsset());
	Body->SetRelativeTransform(FTransform(Of->GetMesh()->GetRelativeRotation(), FVector(0, 0, -Of->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()), Of->GetMesh()->GetRelativeScale3D()));
	for (int32 i = 0; i < Body->GetNumMaterials(); ++i) Body->SetMaterial(i, Mat);
	Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
	if (UAnimSequence* Seq = Row->Anim.LoadSynchronous()) { Body->SetAnimation(Seq); Body->Stop(); }
	Body->SetVisibility(true);
	for (UStaticMeshComponent* Src : { Of->WeaponMesh.Get(), Of->OffhandMesh.Get() })
	{
		UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
		C->SetupAttachment(Body, Src->GetAttachSocketName());
		C->SetRelativeTransform(Src->GetRelativeTransform());
		C->SetStaticMesh(Src->GetStaticMesh());
		C->SetCastShadow(false);
		AionQuiet(C);
		for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, Mat);
		C->RegisterComponent();
		Arms.Add(C);
	}
	Parts = NewObject<USutureAionDress>(this);
	Parts->RegisterComponent();
	Parts->Build(Body, Attack == AionWings || Attack == AionDive ? 4 : 2, Attack == AionSnake, Mat);
	USutureFxLib::Sound(this, "Aion_Echo", Start, 0.8f, FMath::FRandRange(0.94f, 1.06f));
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 26, .At = Start, .Box = FVector(70, 70, 150), .Speed0 = 10.f, .Speed1 = 60.f, .Up = 30.f, .Life0 = 0.6f, .Life1 = 1.2f, .Size0 = 7.f, .Size1 = 0.f, .Drag = 1.5f, .Color = AionGold });
	return true;
}

void ASutureAionEcho::Warn(const FSutureAttackRow& Row)
{
	const FVector Floor = AionFloor(GetWorld(), Start);
	const float Yaw = GetActorRotation().Yaw, Touch = Of ? Of->GetCapsuleComponent()->GetScaledCapsuleRadius() : 70.f;
	if (Attack == AionKey) AionLane(this, Floor, Yaw, Row.Lunge + Row.Range + Touch, 105.f, 0.16f);
	else if (Attack != AionSnake && Attack != AionDive) AionSector(this, Floor, Yaw, Row.Range + Touch, Row.Angle, 0.16f);
	if (bMarked) return;
	bMarked = true;
	const bool bCircle = Attack == AionSnake || Attack == AionDive;
	const FVector At = bCircle ? AionFloor(GetWorld(), Aim) : Floor;
	ASutureFxActor* Fx = ASutureFxActor::Make(this, At);
	if (!Fx) return;
	Fx->Mark({ .Frame = SutureSigil::Stars, .Radius = bCircle ? Row.Radius : 130.f, .Life = Windup + 0.15f, .Reveal = 0.35f, .Out = 0.9f, .Turn = 40.f, .Power = bCircle ? 6.f : 3.5f, .Color = AionGold, .Core = AionPale });
	if (bCircle) Fx->Shape({ .Size0 = FVector(Row.Radius / 100.f, Row.Radius / 100.f, 1.f), .Size1 = FVector(0.1f, 0.1f, 1.f), .Ease = 1.f, .Life = Windup, .Out = 0.95f, .Power = 3.f, .Color = AionGold, .Core = AionPale });
}

void ASutureAionEcho::Land(const FSutureAttackRow& Row)
{
	const FVector F = GetActorForwardVector(), Floor = AionFloor(GetWorld(), Start);
	const FVector At = Attack == AionSnake || Attack == AionDive ? AionFloor(GetWorld(), Aim) : Attack == AionKey ? Floor + F * Row.Lunge * 0.5f : Floor;
	USutureFxLib::Sound(this, Row.Sound, At, 0.7f, 1.12f);
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 30, .At = At + FVector(0, 0, 60), .Box = Attack == AionKey ? FVector(200, 200, 30) : FVector(60, 60, 30), .Dir = Attack == AionDive ? FVector::UpVector : F, .Cone = Attack == AionDive ? 80.f : 50.f, .Speed0 = 300.f, .Speed1 = 1000.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 12.f, .Size1 = 2.f, .Drag = 2.f, .Stretch = 0.04f, .Color = AionGold });
	if (Attack == AionDive || Attack == AionSnake) USutureFxLib::Burst(this, ESutureFx::Shockwave, At, AionGold, Row.Radius);
	if (!HasAuthority()) return;
	USutureBossAion* Rules = Of ? Of->FindComponentByClass<USutureBossAion>() : nullptr;
	if (!Rules || !Of->IsAlive()) return;
	int32 Hits = 0;
	const float Touch = Of->GetCapsuleComponent()->GetScaledCapsuleRadius();
	for (ASutureCharacter* P : Rules->PlayersNear(Start, 2600.f))
	{
		const FVector To = P->GetActorLocation() - Start;
		if (FMath::Abs(P->GetActorLocation().Z - Start.Z) > 320.f) continue;
		bool bHit = false;
		if (Attack == AionKey)
		{
			const float X = To | F, Y = FMath::Abs(FVector::CrossProduct(F, To).Z);
			bHit = X > -40.f && X < Row.Lunge + Row.Range + Touch && Y < 105.f + 20.f;
		}
		else if (Attack == AionSnake || Attack == AionDive) bHit = FVector::Dist2D(P->GetActorLocation(), Aim) < Row.Radius + 20.f;
		else bHit = To.Size2D() < Row.Range + Touch + 20.f && (To.Size2D() < Touch + 40.f || (To.GetSafeNormal2D() | F) > FMath::Cos(FMath::DegreesToRadians(FMath::Min(Row.Angle, 360.f) * 0.5f)));
		if (bHit && Rules->Hurt(P, Attack, EchoScale) > 0.f) ++Hits;
	}
	UE_LOG(LogSuture, Display, TEXT("[ECHO] server strikes %s, hits=%d"), *Attack.ToString(), Hits);
}

void ASutureAionEcho::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bReady && !(bReady = Dress())) return;
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(Attack);
	if (!Row) return;
	const float Age = USutureBossAion::Clock(this) - From;
	if (Age < 0.f) return;
	const float Since = Age - Windup;
	if (Since < 0.f && GetWorld()->GetTimeSeconds() >= NextLine) { NextLine = GetWorld()->GetTimeSeconds() + 0.1f; Warn(*Row); }
	if (!bLanded && Since >= (Attack == AionSnake ? SnakeFlight : 0.f)) { bLanded = true; if (Since < 1.f) Land(*Row); }

	// The body goes through the same clip as the boss, and through the same movement.
	FVector At = Start;
	if (Attack == AionKey) At += GetActorForwardVector() * Row->Lunge * FMath::SmoothStep(-0.14f, Row->Active + 0.1f, Since);
	else if (Attack == AionDive)
	{
		const float T = FMath::Clamp(1.f + Since / LeapTime, 0.f, 1.f);
		At = FMath::Lerp(Start, FVector(Aim.X, Aim.Y, Start.Z), T) + FVector(0, 0, 330.f * T * (1.f - T));
	}
	SetActorLocation(At);
	if (const UAnimSequence* Seq = Cast<UAnimSequence>(Body->GetSingleNodeInstance() ? Body->GetSingleNodeInstance()->GetCurrentAsset() : nullptr))
	{
		const float C = Row->Contact, X = Since < 0.f ? C * Age / Windup : C + (1.f - C) * FMath::Min(1.f, Since / (Row->Active + Row->Recovery));
		Body->SetPosition(X * Seq->GetPlayLength(), false);
	}
	if (Parts) Parts->Pose(Dt, USutureAionDress::For(Attack, Age, Windup, Aim));
	const float Gone = FMath::Clamp((Since - 0.25f) / (After - 0.25f), 0.f, 1.f);
	Mat->SetScalarParameterValue("Fade", FMath::Min(1.f, Age / 0.35f) * (0.62f + 0.38f * FMath::Max(0.f, 1.f - FMath::Abs(Since) * 5.f)) * (1.f - Gone));
	Mat->SetScalarParameterValue("Erode", Gone * 0.9f);
	if (HasAuthority() && Since > After + 0.05f) Destroy();
}

// --- Dome -------------------------------------------------------------------------------------

ASutureAionDome::ASutureAionDome()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

void ASutureAionDome::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureAionDome, From, COND_InitialOnly);
	DOREPLIFETIME(ASutureAionDome, Struck);
}

void ASutureAionDome::EndPlay(const EEndPlayReason::Type Reason)
{
	for (const TWeakObjectPtr<ASutureFxActor>& Fx : Shown) if (Fx.IsValid()) Fx->Destroy();
	Shown.Reset();
	Super::EndPlay(Reason);
}

void ASutureAionDome::OnRep_Struck()
{
	const bool bEnd = Struck >= Strength;
	USutureFxLib::Sound(this, bEnd ? "Aion_Shatter" : "Aion_Seal", Seal(), 1.f);
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Glass, .Count = bEnd ? 70 : 18, .At = Seal(), .Speed0 = 150.f, .Speed1 = bEnd ? 900.f : 420.f, .Life0 = 0.4f, .Life1 = 1.1f, .Size0 = 16.f, .Size1 = 3.f, .Gravity = 500.f, .Drag = 1.f, .Spin = 300.f, .Color = AionGold });
	if (!bEnd || bBroken) return;
	bBroken = true;
	for (const TWeakObjectPtr<ASutureFxActor>& Fx : Shown) if (Fx.IsValid()) Fx->Destroy();
	Shown.Reset();
	USutureFxLib::Burst(this, ESutureFx::Shockwave, GetActorLocation() + FVector(0, 0, 10), AionGold, Radius);
}

void ASutureAionDome::Strike(const AActor* By)
{
	if (Struck >= Strength) return;
	++Struck;
	OnRep_Struck();
	ForceNetUpdate();
	UE_LOG(LogSuture, Display, TEXT("[DOME] seal struck by %s, %d of %d"), *GetNameSafe(By), Struck, Strength);
	if (Struck >= Strength) SetLifeSpan(0.6f);
}

void ASutureAionDome::Judge(float Age)
{
	const float T = USutureBossAion::Clock(this), Dt = GetWorld()->GetDeltaSeconds();
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		ASuturePlayer* P = *It;
		if (!P->IsAlive()) continue;
		if (FVector::Dist2D(P->GetActorLocation(), GetActorLocation()) < Radius && FMath::Abs(P->GetActorLocation().Z - GetActorLocation().Z) < 420.f)
		{
			float& Time = Held.FindOrAdd(P);
			if (Time == 0.f) UE_LOG(LogSuture, Display, TEXT("[DOME] slows %s"), *P->GetName());
			// Nobody stays slow for long: after that the dome has no more hold on this player.
			if ((Time += Dt) < SlowMost) P->SlowUntil = T + 0.25f;
		}
		const FSutureAction& Act = P->GetLocalAction();
		const FSutureAttackRow* Row = P->GetAttackRow();
		if (Act.Type != ESutureActionType::Attack || !Row || P->GetActionElapsed() < Row->Windup) continue;
		if (const uint8* Old = Blows.Find(P)) if (*Old == Act.Serial) continue;
		const FVector To = Seal() - P->GetActorLocation();
		const bool bNear = To.Size2D() < 90.f || (To.Size2D() < FMath::Max(Row->Range, Row->Radius) + 45.f && (To.GetSafeNormal2D() | P->GetActorForwardVector()) > 0.35f);
		if (!bNear || Row->Speed > 0.f) continue;
		Blows.Add(P, Act.Serial);
		Strike(P);
	}
	for (TActorIterator<ASutureProjectile> It(GetWorld()); It; ++It)
	{
		if (!Cast<ASuturePlayer>(It->GetOwner()) || FVector::DistSquared(It->GetActorLocation(), Seal()) > FMath::Square(140.f) || Shots.Contains(*It)) continue;
		Shots.Add(*It);
		Strike(It->GetOwner());
	}
}

void ASutureAionDome::Tick(float Dt)
{
	Super::Tick(Dt);
	const float Age = USutureBossAion::Clock(this) - From, Scale = Radius / 100.f;
	if (bBroken) return;
	if (!bWarned)
	{
		bWarned = true;
		USutureFxLib::Sound(this, "Aion_Time", GetActorLocation(), 1.f);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, GetActorLocation() + FVector(0, 0, 8)))
		{
			Fx->Mark({ .Frame = SutureSigil::Sun, .Radius = Radius, .Life = Warning + Lasts, .Reveal = 0.12f, .Out = 0.95f, .Turn = 25.f, .Power = 4.f, .Color = AionGold, .Core = AionPale });
			Fx->Shape({ .Size0 = FVector(Scale, Scale, 1.f), .Size1 = FVector(Scale * 0.06f, Scale * 0.06f, 1.f), .Ease = 1.f, .Life = Warning, .Out = 0.95f, .Power = 3.f, .Color = AionGold, .Core = AionPale });
			Shown.Add(Fx);
		}
	}
	if (Age < Warning) return;
	if (!bOpen)
	{
		bOpen = true;
		const float Left = Lasts - (Age - Warning);
		if (Left > 0.1f) if (ASutureFxActor* Fx = ASutureFxActor::Make(this, GetActorLocation()))
		{
			Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Dome.SM_Dome"), .Turn = FRotator(0, 60, 0), .Size0 = FVector(Scale * 0.98f), .Size1 = FVector(Scale), .Ease = 0.2f, .Life = Left, .In = 0.05f, .Out = 0.93f, .Erode0 = 0.25f, .Erode1 = 0.45f, .Power = 0.16f, .Edge = 3.2f, .TileU = 6.f, .TileV = 2.f, .Scroll = 0.03f, .Color = AionGold, .Core = AionPale });
			// The seal: two cones of light, tip to tip.
			for (int32 i = 0; i < 2; ++i) Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Cone.SM_Cone"), .At = FVector(0, 0, 125), .Rot = FRotator(i ? 90 : -90, 0, 0), .Turn = FRotator(0, 0, 360), .Size0 = FVector(0.75f), .Size1 = FVector(0.75f), .Ease = 1.f, .Life = Left, .In = 0.05f, .Out = 0.95f, .Erode1 = 0.1f, .Power = 5.f, .Edge = 1.2f, .Scroll = 0.5f, .Color = AionAmber, .Core = AionPale });
			Fx->Glow(AionGold, 40.f, 700.f, Left);
			Shown.Add(Fx);
		}
	}
	if (FMath::RandRange(0, 5) == 0) USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 2, .At = GetActorLocation() + FVector(0, 0, 160), .Box = FVector(Radius * 0.65f, Radius * 0.65f, 150), .Speed0 = 2.f, .Speed1 = 8.f, .Life0 = 1.5f, .Life1 = 3.f, .Size0 = 5.f, .Size1 = 2.f, .Color = AionPale });
	if (!HasAuthority()) return;
	if (Age > Warning + Lasts) { Destroy(); return; }
	Judge(Age);
}

// --- Rules ------------------------------------------------------------------------------------

float USutureBossAion::Clock(const UObject* World)
{
	const AGameStateBase* GS = World->GetWorld()->GetGameState();
	return GS ? GS->GetServerWorldTimeSeconds() : 0.f;
}

int32 USutureBossAion::Living(const UObject* World)
{
	int32 N = 0;
	for (TActorIterator<ASutureAionEcho> It(World->GetWorld()); It; ++It) if (!It->IsActorBeingDestroyed()) ++N;
	return N;
}

void USutureBossAion::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossAion, Aim);
}

void USutureBossAion::OnSetup()
{
	ASutureEnemy* B = Boss();
	if (!B || !FApp::CanEverRender()) return;
	Parts = NewObject<USutureAionDress>(B);
	Parts->RegisterComponent();
	Parts->Build(B->GetMesh(), 4, true, nullptr);
	Light = NewObject<UPointLightComponent>(B);
	Light->SetupAttachment(B->GetMesh(), "head");
	Light->SetRelativeLocation(FVector(10, -18, 0));
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetLightColor(AionAmber);
	Light->SetAttenuationRadius(500.f);
	Light->SetCastShadows(false);
	Light->SetIntensity(0.f);
	Light->RegisterComponent();
}

void USutureBossAion::EndPlay(const EEndPlayReason::Type Reason)
{
	if (GetOwner() && GetOwner()->HasAuthority()) Clear(TEXT("gone"));
	Super::EndPlay(Reason);
}

void USutureBossAion::OnFight()
{
	NextDome = Clock(this) + 14.f;
	bCry = false;
	Stood = Boss()->GetActorLocation();
}

void USutureBossAion::OnPhase(int32 Phase)
{
	const FVector At = Boss()->GetActorLocation();
	if (GetOwner()->HasAuthority()) { Clear(TEXT("phase")); NextDome = Clock(this) + 10.f; bCry = true; }
	USutureFxLib::Sound(this, "Aion_Shatter", At, 1.f, 0.8f);
}

void USutureBossAion::Clear(const TCHAR* Why)
{
	int32 N = Coming.Num();
	Coming.Reset();
	Notes.Reset();
	const ASutureEnemy* B = Boss();
	for (TActorIterator<ASutureAionEcho> It(GetWorld()); It; ++It) if (It->Of == B) { It->Destroy(); ++N; }
	for (TActorIterator<ASutureAionDome> It(GetWorld()); It; ++It) if (It->GetOwner() == B) { It->Destroy(); ++N; }
	if (N) UE_LOG(LogSuture, Display, TEXT("[ECHO] cleared (%s): %d, living=%d, written=%d, replayed=%d"), Why, N, Living(this), Written, Replayed);
}

void USutureBossAion::Wake(const FPast& Past)
{
	if (Living(this) >= EchoLimit) return;
	const FTransform Where(FRotator(0, Past.Yaw, 0), Past.At);
	ASutureAionEcho* E = GetWorld()->SpawnActorDeferred<ASutureAionEcho>(ASutureAionEcho::StaticClass(), Where, Boss(), nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	E->Attack = Past.Attack;
	E->Of = Boss();
	E->Aim = Past.Aim;
	E->From = Clock(this);
	E->FinishSpawning(Where);
	++Replayed;
}

/** Where the snake or the dive goes. Shown on every machine as soon as it is known. */
void USutureBossAion::OnRep_Aim()
{
	const ASutureEnemy* B = Boss();
	if (!B || B->GetLocalAction().Attack != AionDive) return;
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AionDive);
	if (ASutureFxActor* Fx = Row ? ASutureFxActor::Make(this, FVector(Aim) + FVector(0, 0, 10)) : nullptr)
		Fx->Mark({ .Frame = SutureSigil::Sun, .Radius = Row->Radius, .Life = LeapTime + 0.1f, .Reveal = 0.3f, .Out = 0.9f, .Power = 7.f, .Color = AionAmber, .Core = AionPale });
	USutureFxLib::Sound(this, "Aion_Wing", B->GetActorLocation(), 1.f, 0.85f);
}

void USutureBossAion::Leap(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FVector From = B->GetActorLocation();
	FVector To = Target() ? Target()->GetActorLocation() : From + B->GetActorForwardVector() * 500.f;
	const FVector Way = To - From;
	To = From + Way.GetSafeNormal2D() * FMath::Clamp(Way.Size2D() - 60.f, 0.f, 1300.f);
	if (const ASutureArena* A = Arena())
	{
		const FVector Off = To - A->GetActorLocation();
		if (Off.Size2D() > A->Radius - 220.f) To = A->GetActorLocation() + Off.GetSafeNormal2D() * (A->Radius - 220.f);
	}
	To.Z = From.Z;
	Aim = Ground(To);
	OnRep_Aim();
	const float Gravity = FMath::Abs(B->GetCharacterMovement()->GetGravityZ()), Rise = Aim.Z + B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - From.Z;
	const FVector Speed = (To - From) / LeapTime;
	B->LaunchCharacter(FVector(Speed.X, Speed.Y, Rise / LeapTime + 0.5f * Gravity * LeapTime), true, true);
	B->ForceNetUpdate();
}

/** Echoes of the key that cross where a player stands, one after the other. */
void USutureBossAion::Procession()
{
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AionKey);
	const TArray<ASutureCharacter*> All = PlayersNear(Boss()->GetActorLocation(), 4000.f);
	if (!Row || All.IsEmpty()) return;
	const float First = FMath::FRandRange(0.f, 360.f), Reach = (Row->Lunge + Row->Range + 75.f) * 0.5f;
	for (int32 i = 0; i < CallCount; ++i)
	{
		// The angles jump, so that the free side changes; each lane is drawn on the ground before its blow.
		const float Yaw = First + i * 108.f;
		const FVector Mid = All[i % All.Num()]->GetActorLocation();
		FVector At = Mid - FRotator(0, Yaw, 0).Vector() * Reach;
		if (const ASutureArena* A = Arena())
		{
			const FVector Off = At - A->GetActorLocation();
			if (Off.Size2D() > A->Radius - 120.f) At = A->GetActorLocation() + Off.GetSafeNormal2D() * (A->Radius - 120.f);
		}
		At.Z = Ground(FVector(At.X, At.Y, Mid.Z)).Z + Boss()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		Coming.Add({ { AionKey, At, float((Mid - At).Rotation().Yaw), Mid }, Clock(this) + 0.1f + i * CallGap });
	}
	UE_LOG(LogSuture, Display, TEXT("[ECHO] procession of %d"), CallCount);
}

void USutureBossAion::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation(), F = B->GetActorForwardVector();
	const FName Id = Row.Id;
	if (Id == AionWings)
	{
		USutureFxLib::Sound(this, "Aion_Wing", At, 1.f);
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Feather, .Count = 30, .At = At + F * 120.f, .Box = FVector(90, 90, 90), .Dir = F, .Cone = 70.f, .Speed0 = 500.f, .Speed1 = 1500.f, .Life0 = 0.5f, .Life1 = 1.2f, .Size0 = 22.f, .Size1 = 10.f, .Drag = 2.4f, .Spin = 260.f, .Color = AionGold });
		USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeA, .Count = 22, .At = Ground(At) + F * 160.f, .Box = FVector(120, 120, 10), .Dir = F, .Cone = 80.f, .Speed0 = 400.f, .Speed1 = 1000.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 60.f, .Size1 = 150.f, .Drag = 2.f, .Alpha = 0.35f, .Color = FLinearColor(0.35f, 0.28f, 0.2f), .bSmoke = true });
	}
	if (Id == AionCry)
	{
		USutureFxLib::Sound(this, "Aion_Roar", At, 1.f, 0.9f);
		USutureFxLib::Shake(this, At, 1.3f, 2600.f);
		USutureFxLib::Burst(this, ESutureFx::Shockwave, Ground(At) + FVector(0, 0, 10), AionGold, 700.f);
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Feather, .Count = 60, .At = At + FVector(0, 0, 60), .Box = FVector(90, 90, 110), .Speed0 = 400.f, .Speed1 = 1500.f, .Up = 200.f, .Life0 = 1.2f, .Life1 = 2.6f, .Size0 = 20.f, .Size1 = 9.f, .Gravity = 60.f, .Drag = 2.6f, .Spin = 220.f, .Color = AionGold });
	}
	if (Id == AionSnake) USutureFxLib::Sound(this, "Aion_Strike", At, 1.f);
	if (Id == AionDive) USutureFxLib::Shake(this, At, 1.f, 2000.f);
	if (!B->HasAuthority()) return;
	Repeats = Id == LastUsed ? Repeats + 1 : 1;
	LastUsed = Id;
	if (Id == AionDome)
	{
		const FVector Mid = Ground(Target() ? Target()->GetActorLocation() : At);
		ASutureAionDome* D = GetWorld()->SpawnActorDeferred<ASutureAionDome>(ASutureAionDome::StaticClass(), FTransform(Mid), B, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
		D->From = Clock(this);
		D->FinishSpawning(FTransform(Mid));
		NextDome = Clock(this) + 24.f;
		UE_LOG(LogSuture, Display, TEXT("[DOME] placed"));
		return;
	}
	if (Id == AionCall) { Notes.Reset(); Coming.Reset(); Procession(); return; }
	if (Id == AionRain) return;
	if (Id == AionCry)
	{
		// The roar pushes everybody away, without a wound: the second half of the fight starts from afar.
		for (ASutureCharacter* P : PlayersNear(At, 650.f)) P->LaunchCharacter((P->GetActorLocation() - At).GetSafeNormal2D() * 750.f + FVector(0, 0, 160), true, true);
		return;
	}
	if (AionStudio()) return;
	const FPast Past = { Id, Stood, float(B->GetActorRotation().Yaw), Id == AionSnake || Id == AionDive ? FVector(Aim) : FVector::ZeroVector };
	++Written;
	Notes.Add(Past);
	UE_LOG(LogSuture, Display, TEXT("[ECHO] record %s at %s yaw=%.0f"), *Id.ToString(), *Stood.ToCompactString(), Past.Yaw);
	const float T = Clock(this);
	if (B->GetPhase() < 2)
	{
		// One at a time: the last attack is the one that counts.
		if (Living(this) == 0) { Coming.Reset(); Coming.Add({ Past, T + EchoDelay }); }
		Notes.Reset();
	}
	else if (Notes.Num() >= 3)
	{
		for (int32 i = 0; i < 3; ++i) Coming.Add({ Notes[i], T + 1.5f + i * EchoGap });
		Notes.Reset();
	}
}

bool USutureBossAion::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	// Never three times the same blow, and the full turn only answers somebody who stays behind him.
	if (Attack == LastUsed && Repeats >= 2) return false;
	if (Attack == AionTurn)
	{
		const ASutureCharacter* T = Target();
		return T && ((T->GetActorLocation() - Boss()->GetActorLocation()).GetSafeNormal2D() | Boss()->GetActorForwardVector()) < 0.05f;
	}
	if (Attack != AionDome && Attack != AionCall) return true;
	for (TActorIterator<ASutureAionDome> It(GetWorld()); It; ++It) return false;
	return Coming.IsEmpty() && Living(this) == 0 && (Attack == AionCall || Clock(this) >= NextDome);
}

void USutureBossAion::Judge()
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Act = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	if (!B->IsAlive() || Act.Type == ESutureActionType::GuardBreak || Act.Type == ESutureActionType::Stagger)
	{
		Clear(B->IsAlive() ? TEXT("broken") : TEXT("dead"));
		return;
	}
	const float T = Clock(this);
	for (int32 i = Coming.Num() - 1; i >= 0; --i) if (T >= Coming[i].When) { const FPast P = Coming[i].Past; Coming.RemoveAt(i); Wake(P); }
	const USutureData* Table = USutureData::Get(this);
	if (bCry && Table->Attack(AionCry)) { bCry = false; B->StartAction(ESutureActionType::Attack, AionCry, B->GetActorRotation().Yaw); return; }
	if (Act.Type != ESutureActionType::Attack || !Row) return;
	// Chains: the sceptre comes back, and later the key follows with another delay. The player learns to wait for the end.
	const bool bFirst = Act.Attack == AionSweep, bSecond = Act.Attack == AionBack && B->GetPhase() > 1;
	if ((bFirst || bSecond) && Table->Attack(AionBack) && Act.Serial != Chained && B->GetActionElapsed() > Row->Windup + Row->Active + (bFirst ? 0.16f : 0.30f))
	{
		Chained = Act.Serial;
		const ASutureCharacter* P = Target();
		const FVector Way = P ? P->GetActorLocation() - B->GetActorLocation() : FVector::ZeroVector;
		if (P && P->IsAlive() && !AionStudio() && Way.Size2D() < (bFirst ? 620.f : 1000.f) && FMath::FRand() < (bFirst ? (B->GetPhase() > 1 ? 0.75f : 0.55f) : 0.6f))
		{
			B->StartAction(ESutureActionType::Attack, bFirst ? AionBack : AionKey, Way.Rotation().Yaw);
			return;
		}
	}
	const float Left = Row->Windup - B->GetActionElapsed();
	// The place that counts is the one before the lunge or the leap.
	if (Left > (Act.Attack == AionDive ? LeapTime : 0.15f)) Stood = B->GetActorLocation();
	if (Act.Attack == AionDive && Left <= LeapTime && LeapSerial != Act.Serial) { LeapSerial = Act.Serial; Leap(*Row); }
	if (Act.Attack == AionSnake && Left <= 0.16f && AimSerial != Act.Serial) { AimSerial = Act.Serial; Aim = Ground(B->AimPoint); B->ForceNetUpdate(); }
}

/** Dust falls from the statue; at the roar it stops in the air. */
void USutureBossAion::Entrance(float Elapsed, float Before)
{
	const ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation();
	auto Pass = [&](float T) { return Before < T && Elapsed >= T; };
	if (Pass(0.35f)) USutureFxLib::Sound(this, "Aion_Snake", At, 1.f);
	if (Pass(2.0f)) { USutureFxLib::Sound(this, "Aion_Wing", At, 1.f, 0.7f); USutureFxLib::Shake(this, At, 0.4f, 2200.f); }
	if (Elapsed > 0.3f && Elapsed < 3.5f && Elapsed > NextDust)
	{
		NextDust = Elapsed + 0.07f;
		USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeB, .Count = 2, .At = At + FVector(0, 0, 190), .Box = FVector(170, 170, 60), .Dir = -FVector::UpVector, .Cone = 10.f, .Speed0 = 60.f, .Speed1 = 170.f, .Life0 = 0.8f, .Life1 = 1.5f, .Size0 = 14.f, .Size1 = 30.f, .Alpha = 0.30f, .Color = FLinearColor(0.45f, 0.38f, 0.28f), .bSmoke = true });
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 5, .At = At + FVector(0, 0, 230), .Box = FVector(230, 230, 60), .Dir = -FVector::UpVector, .Cone = 6.f, .Speed0 = 150.f, .Speed1 = 260.f, .Life0 = 0.9f, .Life1 = 1.5f, .Size0 = 4.f, .Size1 = 3.f, .Color = AionPale });
	}
	if (Pass(3.6f))
	{
		USutureFxLib::Sound(this, "Aion_Time", At, 1.f);
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 170, .At = At + FVector(0, 0, 90), .Box = FVector(330, 330, 230), .Dir = -FVector::UpVector, .Cone = 5.f, .Speed0 = 150.f, .Speed1 = 260.f, .Life0 = 2.f, .Life1 = 3.2f, .Size0 = 5.f, .Size1 = 4.f, .Drag = 9.f, .Color = AionPale });
	}
}

void USutureBossAion::Studio(float Dt)
{
	ASutureEnemy* B = Boss();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || B->GetLocalAction().Type == ESutureActionType::Taunt) return;
	B->bPassive = true;
	struct FTake { FName Id; ESutureActionType Type; };
	static const FTake Takes[] = { { AionSweep, ESutureActionType::Attack }, { AionBack, ESutureActionType::Attack }, { AionKey, ESutureActionType::Attack }, { AionWings, ESutureActionType::Attack }, { AionSnake, ESutureActionType::Attack }, { AionDive, ESutureActionType::Attack },
		{ AionDome, ESutureActionType::Attack }, { AionCall, ESutureActionType::Attack }, { AionRain, ESutureActionType::Attack }, { AionCry, ESutureActionType::Attack }, { AionTurn, ESutureActionType::Attack },
		{ "Stagger", ESutureActionType::Stagger }, { "Broken", ESutureActionType::GuardBreak }, { "Front", ESutureActionType::None }, { "Side", ESutureActionType::None }, { "Death", ESutureActionType::Death } };
	// Death is last and is taken once: nobody gets up again.
	const int32 Count = UE_ARRAY_COUNT(Takes) * 2 - 1;
	if (!StudioCamera)
	{
		StudioCamera = GetWorld()->SpawnActor<ACameraActor>();
		StudioCamera->GetCameraComponent()->bConstrainAspectRatio = false;
		StudioCamera->GetCameraComponent()->SetFieldOfView(42.f);
	}
	if (PC->GetViewTarget() != StudioCamera) PC->SetViewTarget(StudioCamera);
	StudioTime += Dt;
	const FTake* Take = StudioStep >= 0 && StudioStep < Count ? &Takes[StudioStep / 2] : nullptr;
	const bool bAttack = Take && Take->Type == ESutureActionType::Attack, bMove = Take && Take->Type == ESutureActionType::None;
	const FSutureAttackRow* A = bAttack ? USutureData::Get(this)->Attack(Take->Id) : nullptr;
	const float Wind = A ? A->Windup : 0.f, Rec = A ? A->Recovery : 0.f, Rest = 0.9f;
	const float End = !Take ? 0.f : A ? Wind + A->Active + Rec : Take->Type == ESutureActionType::Death ? 3.4f : Take->Type == ESutureActionType::Stagger ? 0.8f : 1.8f;
	if (!Take || (bAttack && !A) || StudioTime > Rest + End + 0.5f)
	{
		StudioTime = 0.f;
		StudioShot = 0;
		if (++StudioStep >= Count) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return; }
		B->Health = B->MaxHealth;
		B->ClearAction();
		Clear(TEXT("studio"));
		if (const ASutureArena* Ar = Arena()) B->SetActorLocationAndRotation(FVector(Ar->GetActorLocation().X, Ar->GetActorLocation().Y, B->GetActorLocation().Z), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
		// The player is the aim of the snake and of the dive: frozen, unseen, six metres in front.
		if (ASutureCharacter* P = Cast<ASutureCharacter>(PC->GetPawn())) { P->SetActorHiddenInGame(true); P->CustomTimeDilation = 0.f; P->Health = P->MaxHealth; P->SetActorLocation(B->GetActorLocation() + FVector(600, 0, 0), false, nullptr, ETeleportType::TeleportPhysics); }
		return;
	}
	if (StudioTime >= Rest && StudioTime - Dt < Rest && !bMove) B->StartAction(Take->Type, A ? Take->Id : FName(NAME_None), Take->Type == ESutureActionType::Stagger ? 180.f : 0.f);
	if (bMove) B->AddMovementInput(Take->Id == "Front" ? FVector::ForwardVector : FVector::RightVector, 1.f);
	const float H = B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Mid = B->GetActorLocation() + FVector(0, 0, H * 0.25f), Eye = B->GetActorLocation() + FRotator(0, StudioStep % 2 ? 20.f : 90.f, 0).Vector() * H * 6.8f + FVector(0, 0, H * (StudioStep % 2 ? 0.75f : 0.35f));
	StudioCamera->SetActorLocationAndRotation(Eye, (Mid - Eye).Rotation());
	const float When[8] = { A ? Wind * 0.35f : End * 0.05f, A ? Wind * 0.7f : End * 0.18f, A ? Wind * 0.92f : End * 0.31f, A ? Wind + 0.04f : End * 0.44f, A ? Wind + 0.16f : End * 0.57f, A ? Wind + A->Active + Rec * 0.35f : End * 0.70f, A ? End - Rec * 0.3f : End * 0.83f, End - 0.03f };
	if (StudioShot < 8 && StudioTime - Rest >= When[StudioShot])
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/aion_%s_%d_%d.png"), *Take->Id.ToString(), StudioStep % 2, StudioShot), false, false);
		++StudioShot;
	}
}

void USutureBossAion::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	if (B->HasAuthority() && !B->bDormant) { Judge(); if (AionStudio()) Studio(Dt); }
	if (!Parts) return;
	const FSutureAction& Act = B->GetLocalAction();
	const float Elapsed = B->GetActionElapsed();
	const FSutureAttackRow* Row = B->GetAttackRow();
	if (Act.Serial != Seen)
	{
		Seen = Act.Serial;
		Last = NextDust = 0.f;
		if (Act.Type == ESutureActionType::Attack)
		{
			const FName Sound = Act.Attack == AionSnake ? FName("Aion_Snake") : Act.Attack == AionDome || Act.Attack == AionCall ? FName("Aion_Roar") : NAME_None;
			if (!Sound.IsNone()) USutureFxLib::Sound(this, Sound, B->GetActorLocation(), 0.9f, Act.Attack == AionCall ? 0.9f : 1.05f);
		}
	}
	FAionWish W;
	W.Wings = B->GetPhase() > 1 ? WHalf : WRest;
	float Fire = 12.f;
	// He does not walk: the wings carry him.
	const float Going = B->GetVelocity().Size2D();
	if (Going > 60.f && !B->IsBusy()) { W.Wings = Going > 300.f ? WOpen : WHalf; W.Flap = Going > 300.f ? 15.f : 7.f; W.Rate = 4.f; }
	if (B->bDormant) { W.Wings = WWrapped; W.Life = 0.f; W.Rate = 50.f; Fire = 0.f; }
	else if (!B->IsAlive()) { DeadFor += Dt; W.Wings = DeadFor < 1.3f ? WDive : WWrapped; W.Rate = DeadFor < 1.3f ? 6.f : 1.8f; W.Life = 0.15f; W.Flap = 0.f; Fire = 0.f; }
	else if (Act.Type == ESutureActionType::Taunt)
	{
		Entrance(Elapsed, Last);
		W.Wings = Elapsed < 2.f ? WWrapped : Elapsed < 4.6f ? WOpen : WRest;
		W.Rate = Elapsed < 4.6f ? 2.6f : 2.f;
		W.Life = FMath::SmoothStep(0.2f, 0.9f, Elapsed);
		W.Jaw = Elapsed > 0.5f && Elapsed < 1.6f ? 34.f : 4.f;
		Fire = Elapsed < 1.8f ? 0.f : Elapsed > 3.4f && Elapsed < 4.7f ? 90.f : 20.f;
	}
	else if (Act.Type == ESutureActionType::GuardBreak || Act.Type == ESutureActionType::Stagger) { W.Wings = WDive; W.Rate = 7.f; Fire = 4.f; }
	else if (Act.Type == ESutureActionType::Attack && Row)
	{
		W = USutureAionDress::For(Act.Attack, Elapsed, Row->Windup, Aim);
		Fire = Elapsed < Row->Windup ? 38.f : 18.f;
		// The wings leave little place to guess: the reach of the beat is drawn while they rise.
		if (Act.Attack == AionWings && Elapsed < Row->Windup && Elapsed > NextDust) { NextDust = Elapsed + 0.1f; AionSector(this, Ground(B->GetActorLocation()) + FVector(0, 0, 9), B->GetActorRotation().Yaw, Row->Range + B->GetCapsuleComponent()->GetScaledCapsuleRadius(), Row->Angle, 0.15f); }
	}
	Last = Elapsed;
	Parts->Pose(Dt, W);
	Light->SetIntensity(FMath::FInterpTo(Light->Intensity, Fire * (0.85f + 0.15f * FMath::Sin(Clock(this) * 9.f)), Dt, 6.f));
}

const FBossShow* USutureBossAion::GetShow() const
{
	// The snake above the statue, the four wings that open, then the roar from below.
	static const FBossShow S = { "Aion", NAME_None, 0.62f, "Aion_Roar", 1.6f, 1.4f, {
		{ 0.33f, FVector(1.15f, 0.55f, 1.10f), FVector(0.95f, 0.30f, 1.22f), 40, 34, 1.12f, 1.16f },
		{ 0.59f, FVector(1.70f, -0.45f, 0.30f), FVector(2.50f, -0.20f, 0.42f), 54, 60, 0.75f, 0.85f },
		{ 1.00f, FVector(0.95f, -0.25f, 0.42f), FVector(1.75f, 0.25f, 0.16f), 46, 58, 0.98f, 0.92f } } };
	return &S;
}
