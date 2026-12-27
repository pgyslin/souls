#include "SutureBossVharn.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureWorld.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UnrealClient.h"

namespace
{
	using Lib = USutureFxLib;
	namespace Sp = SutureSprite;

	const FName VharSweep("Vhar_1"), VharSweepBack("Vhar_1b"), VharSweepLate("Vhar_1c"), VharBeat("Vhar_2"), VharBeatLate("Vhar_2b"), VharFall("Vhar_3"), VharCharge("Vhar_4"), VharThrow("Vhar_5"), VharWhirl("Vhar_6"), VharOrbit("Vhar_6b"), VharMoor("Vhar_7"), VharSwell("Vhar_8"), VharRing("Vhar_9"), VharToll("Vhar_9b");

	/** The anchor in the axes of its mesh, in centimetres before the scale of the boss: middle of the shank, great ring, crown. */
	const FVector VharShank(-9.8f, 1.6f, 0.f), VharRingLocal(-9.8f, 1.6f, -39.f);
	constexpr float VharCrown = 122.f, VharHalf = 78.f;
	/** Throw, in seconds after the release: speed out, moment of the pull, moment the hand closes. They match A_Vharn_Throw. */
	constexpr float VharSpeed = 2800.f, VharPull = 1.05f, VharCatch = 1.61f, VharFar = 1450.f;
	/** Orbit, in parts of the clip: the chain runs out, the arm circles, the anchor comes back. The arm makes 4 turns between Turn0 and Turn1. */
	constexpr float VharTurn0 = 0.16f, VharTurn1 = 0.86f, VharTurns = 4.f, VharOrbit0 = 480.f, VharOrbit1 = 780.f;
	/** Mooring, in seconds after the anchor is planted: the three tolls and the moment it is torn out. */
	constexpr float VharTolls[] = { 1.3f, 2.35f, 3.1f }, VharTorn = 4.6f, VharMoor_ = 680.f;
	constexpr float VharWaveSpeed = 900.f, VharLaneSpeed = 1500.f, VharLaneReach = 1500.f, VharLaneHalf = 78.f;
	constexpr int32 VharNodes = 26, VharLinks = 150, VharFence = 300;
	constexpr float VharLinkSize = 1.7f, VharPitch = 13.2f;

	const FLinearColor VharGold(1.f, 0.55f, 0.13f), VharCore(1.f, 0.85f, 0.50f), VharDust(0.17f, 0.155f, 0.135f), VharSpark(1.f, 0.62f, 0.25f);

	FQuat LinkTurn(const FVector& Along, bool bFlat) { return FRotationMatrix::MakeFromZ(Along).ToQuat() * FQuat(FVector::UpVector, bFlat ? UE_HALF_PI + 0.35f : 0.35f); }
	void Fold(UInstancedStaticMeshComponent* C, int32 Count) { C->ClearInstances(); TArray<FTransform> T; T.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector(0.0001f)), Count); C->AddInstances(T, false, true); }
}

// --- Set-up ----------------------------------------------------------------------------------

void USutureBossVharn::OnSetup()
{
	ASutureEnemy* B = Boss();
	if (!B || !FApp::CanEverRender()) return;
	auto Take = [&](UMeshComponent* C)
	{
		const TArray<FName> Slots = C->GetMaterialSlotNames();
		for (int32 i = 0; i < Slots.Num(); ++i)
		{
			const FString S = Slots[i].ToString();
			TArray<TObjectPtr<UMaterialInstanceDynamic>>* To = S.EndsWith(TEXT("_Suture")) ? &Gold : S.EndsWith(TEXT("_Crack")) ? &Cracks : S.EndsWith(TEXT("_Eye")) ? &Eyes : nullptr;
			if (To) if (UMaterialInstanceDynamic* M = C->CreateDynamicMaterialInstance(i)) To->Add(M);
		}
	};
	auto Free = [&](UStaticMeshComponent* C)
	{
		C->SetupAttachment(B->GetRootComponent());
		C->SetUsingAbsoluteLocation(true);
		C->SetUsingAbsoluteRotation(true);
		C->SetUsingAbsoluteScale(true);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->RegisterComponent();
	};
	if (!Loose)
	{
		Loose = NewObject<UStaticMeshComponent>(B);
		Loose->SetMobility(EComponentMobility::Movable);
		Loose->SetStaticMesh(B->WeaponMesh->GetStaticMesh());
		Free(Loose);
		Loose->SetVisibility(false);
		UStaticMesh* Link = Lib::Asset<UStaticMesh>(TEXT("/Game/Meshes/Weapons/SM_Vharn_Link.SM_Vharn_Link"));
		for (TObjectPtr<UInstancedStaticMeshComponent>* C : { &Links, &Fence })
		{
			*C = NewObject<UInstancedStaticMeshComponent>(B);
			(*C)->SetMobility(EComponentMobility::Movable);
			(*C)->SetStaticMesh(Link);
			Free(*C);
			(*C)->SetWorldTransform(FTransform::Identity);
		}
		Light = NewObject<UPointLightComponent>(B);
		Light->SetupAttachment(B->GetMesh(), "spine_05");
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetLightColor(VharGold);
		Light->SetAttenuationRadius(750.f);
		Light->SetCastShadows(false);
		Light->SetIntensity(0.f);
		Light->RegisterComponent();
	}
	Gold.Reset(); Cracks.Reset(); Eyes.Reset();
	Take(B->GetMesh());
	Take(B->WeaponMesh);
	Take(Loose);
	Rope.Reset();
}

void USutureBossVharn::EndPlay(const EEndPlayReason::Type Reason)
{
	Waves.Reset();
	Lanes.Reset();
	for (USceneComponent* C : { Cast<USceneComponent>(Loose), Cast<USceneComponent>(Links), Cast<USceneComponent>(Fence), Cast<USceneComponent>(Light) }) if (C) C->DestroyComponent();
	Super::EndPlay(Reason);
}

float USutureBossVharn::ClipAt() const
{
	const FSutureAttackRow* A = Boss()->GetAttackRow();
	if (!A || Boss()->GetLocalAction().Type != ESutureActionType::Attack) return 0.f;
	const float T = Boss()->GetActionElapsed();
	if (T < A->Windup) { const float U = T / A->Windup; return A->Contact * FMath::Lerp(U, U * U, 0.35f); }
	return FMath::Min(1.f, A->Contact + (1.f - A->Contact) * (T - A->Windup) / FMath::Max(0.05f, A->Active + A->Recovery));
}

FVector USutureBossVharn::Hand(bool bLeft) const { return Boss()->GetMesh()->GetSocketLocation(bLeft ? "hand_l" : "hand_r"); }
FVector USutureBossVharn::RingAt() const { return (Loose && Loose->IsVisible() ? Loose->GetComponentTransform() : Boss()->WeaponMesh->GetComponentTransform()).TransformPosition(VharRingLocal); }

// --- Decisions, on the server ----------------------------------------------------------------

void USutureBossVharn::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	const bool bSheet = TickSheet(Dt);
	if (!bSheet && B->HasAuthority() && B->IsAlive() && !Next.IsNone() && !B->IsBusy() && !B->bDormant)
	{
		const FName Id = Next;
		Next = NAME_None;
		if (Target()) B->Use(Id);
	}
	TickAnchor(Dt);
	TickWaves();
	TickLanes();
	if (!FApp::CanEverRender()) return;
	TickChain(Dt);
	TickLook(Dt);
	TickEntrance();
}

bool USutureBossVharn::CanUse(FName Attack, const FSutureAttackRow& Row) const { return Next.IsNone(); }
float USutureBossVharn::PauseScale() const { return Boss() && Boss()->GetPhase() > 1 ? 0.8f : 1.f; }

void USutureBossVharn::OnHit(FSutureHit& Hit)
{
	// Moored, he leans on the anchor and takes the blows without looking up.
	if (Away == EAway::Moored) Hit.Damage *= 0.5f;
	if (Hit.Damage > 0.f && Lib::CanShow(this)) Lib::Sound(this, "Vharn_Hit", Hit.Origin, 0.6f, FMath::FRandRange(0.9f, 1.1f));
}

void USutureBossVharn::OnPhase(int32 Phase)
{
	if (Phase < 2 || bGolden) return;
	bGolden = true;
	ASutureEnemy* B = Boss();
	if (B->HasAuthority()) Next = VharMoor;
	if (!Lib::CanShow(this)) return;
	const FVector Head = B->GetMesh()->GetSocketLocation("head");
	Lib::Sound(this, "Vharn_Split", Head, 1.f);
	Lib::Shake(this, Head, 0.7f, 2200.f);
	Lib::Emit(this, { .Frame = Sp::Streak, .Count = 60, .At = Head, .Box = FVector(18, 18, 22), .Speed0 = 250.f, .Speed1 = 1100.f, .Up = 150.f, .Life0 = 0.4f, .Life1 = 1.1f, .Size0 = 11.f, .Size1 = 2.f, .Gravity = 700.f, .Stretch = 0.025f, .Color = VharCore, .End = VharGold });
	Lib::Emit(this, { .Frame = Sp::Glow, .Count = 26, .At = Head, .Box = FVector(20, 20, 30), .Speed0 = 20.f, .Speed1 = 160.f, .Up = 90.f, .Life0 = 0.7f, .Life1 = 1.6f, .Size0 = 14.f, .Size1 = 1.f, .Drag = 1.f, .Color = VharGold });
}

void USutureBossVharn::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Attack;
	const FVector F = B->GetActorForwardVector(), Tip = B->WeaponMesh->GetComponentTransform().TransformPosition(VharShank + FVector(0, 0, VharCrown)), Front = Ground(B->GetActorLocation() + F * 270.f);
	const bool bLow = Id == VharBeat || Id == VharBeatLate || Id == VharFall;
	if (bLow)
	{
		const FVector At = Ground(FVector::Dist2D(Tip, B->GetActorLocation()) < 480.f && Tip.Z < Front.Z + 160.f ? Tip : Front);
		Lib::Sound(this, "Vharn_Blow", At, Id == VharFall ? 1.f : 0.8f, Id == VharFall ? 0.86f : FMath::FRandRange(0.98f, 1.08f));
		Crash(At, Id == VharFall ? 1.5f : 0.9f);
		if (Id == VharFall && B->GetPhase() > 1) Wave(At, 700.f, VharRing);
	}
	else if (Id == VharSweep || Id == VharSweepBack || Id == VharSweepLate || Id == VharWhirl) Lib::Sound(this, "Vharn_Swing", Tip, 0.95f, FMath::FRandRange(0.92f, 1.05f));
	else if (Id == VharCharge)
	{
		Lib::Sound(this, "Vharn_Blow", Front, 0.8f, 1.2f);
		Lib::Shake(this, Front, 0.5f, 1300.f);
	}
	else if (Id == VharSwell)
	{
		Lib::Sound(this, "Vharn_Bell", Front, 1.f, 0.8f);
		Lib::Sound(this, "Vharn_Gold", Front, 1.f);
		Crash(Front, 1.3f);
		const FVector From = Ground(B->GetActorLocation() + F * 120.f);
		for (const float A : { -32.f, 0.f, 32.f }) Lane(From, F.RotateAngleAxis(A, FVector::UpVector), 0.f);
		for (const float A : { -48.f, -16.f, 16.f, 48.f }) Lane(From, F.RotateAngleAxis(A, FVector::UpVector), 0.75f);
	}
	if (!B->HasAuthority() || B->bPassive) return;
	// The first sweep always has a second one; how late it comes is what the player must read.
	const float Health = B->Health / FMath::Max(1.f, B->MaxHealth);
	if (Id == VharSweep) Next = Health > 0.85f || FMath::FRand() < 0.5f ? VharSweepBack : VharSweepLate;
	else if (Id == VharBeat && (Health > 0.85f || FMath::FRand() < 0.75f)) Next = VharBeatLate;
	else if (Id == VharWhirl && B->GetPhase() > 1 && FMath::FRand() < 0.6f) Next = VharOrbit;
}

// --- The anchor out of the hand, on every machine --------------------------------------------

void USutureBossVharn::Leave(EAway How)
{
	ASutureEnemy* B = Boss();
	Away = How;
	AwaySerial = B->GetLocalAction().Serial;
	AwayAttack = B->GetLocalAction().Attack;
	Step = 0;
	Done.Reset();
	NextTouch.Reset();
	if (Loose)
	{
		Loose->SetWorldTransform(B->WeaponMesh->GetComponentTransform());
		Loose->SetVisibility(true);
	}
	B->WeaponMesh->SetVisibility(false);
	Crown = B->WeaponMesh->GetComponentTransform().TransformPosition(VharShank + FVector(0, 0, VharCrown));
}

void USutureBossVharn::Return()
{
	if (Away == EAway::Hand) return;
	Away = EAway::Hand;
	if (Loose) Loose->SetVisibility(false);
	Boss()->WeaponMesh->SetVisibility(true);
}

void USutureBossVharn::Place(const FVector& At, const FVector& Axis, float Roll)
{
	Crown = At;
	if (!Loose) return;
	const FQuat Q = FQuat(Axis, FMath::DegreesToRadians(Roll)) * FRotationMatrix::MakeFromZ(Axis).ToQuat();
	const FVector Scale = Boss()->WeaponMesh->GetComponentScale();
	Loose->SetWorldTransform(FTransform(Q, At - Q.RotateVector((VharShank + FVector(0, 0, VharCrown)) * Scale), Scale));
}

void USutureBossVharn::Sweep(const FVector& A, const FVector& B, FName Attack, float Scale, TArray<TWeakObjectPtr<ASutureCharacter>>& List) const
{
	if (!Boss()->HasAuthority()) return;
	for (ASutureCharacter* P : PlayersNear((A + B) * 0.5f, FVector::Dist2D(A, B) * 0.5f + VharHalf + 40.f))
	{
		const FVector At = P->GetActorLocation();
		const FVector2D On(FMath::ClosestPointOnSegment(FVector(At.X, At.Y, 0), FVector(A.X, A.Y, 0), FVector(B.X, B.Y, 0)));
		if (List.Contains(P) || FVector2D::Distance(On, FVector2D(At)) > VharHalf + 34.f || FMath::Abs(At.Z - (A.Z + B.Z) * 0.5f) > 210.f) continue;
		List.Add(P);
		Hurt(P, Attack, Scale);
	}
}

void USutureBossVharn::TickAnchor(float Dt)
{
	ASutureEnemy* B = Boss();
	const FSutureAction& A = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	const bool bOn = B->IsAlive() && A.Type == ESutureActionType::Attack && Row;
	if (Away != EAway::Hand && (!bOn || A.Serial != AwaySerial)) Return();
	if (!bOn) return;
	const float U = B->GetActionElapsed() - Row->Windup, C = ClipAt();
	if (Away == EAway::Hand && AwaySerial != A.Serial)
	{
		if (A.Attack == VharThrow && U >= 0.f)
		{
			Leave(EAway::Thrown);
			ThrowDir = B->GetActorForwardVector();
			ThrowFrom = Crown;
			ThrowReach = VharFar;
			// A wall stops it.
			FHitResult Hit;
			const FVector Chest = B->GetActorLocation();
			if (GetWorld()->LineTraceSingleByObjectType(Hit, Chest, Chest + ThrowDir * VharFar, FCollisionObjectQueryParams(ECC_WorldStatic)) && Hit.ImpactNormal.Z < 0.6f) ThrowReach = FMath::Max(300.f, Hit.Distance - 60.f);
			Lib::Sound(this, "Vharn_Throw", Crown, 1.f);
			Lib::Sound(this, "Vharn_Chain", Chest, 1.f, 1.f);
		}
		else if (A.Attack == VharOrbit && C >= VharTurn0) { Leave(EAway::Orbit); Lib::Sound(this, "Vharn_Chain", Crown, 1.f, 0.9f); }
		else if (A.Attack == VharMoor && U >= 0.f)
		{
			Leave(EAway::Moored);
			MoorAt = Ground(FVector(Crown.X, Crown.Y, B->GetActorLocation().Z));
			Lib::Sound(this, "Vharn_Plant", MoorAt, 1.f);
			Lib::Sound(this, "Vharn_Chain", MoorAt, 1.f, 0.8f);
			Crash(MoorAt, 1.8f);
			if (Fence) Fold(Fence, VharFence);
		}
	}
	if (Away == EAway::Thrown) TickThrown(U);
	else if (Away == EAway::Orbit) TickOrbit(C);
	else if (Away == EAway::Moored) TickMoored(U);
}

void USutureBossVharn::TickThrown(float U)
{
	const FVector Was = Crown, Start = Boss()->GetActorLocation(), End = Ground(Start + ThrowDir * ThrowReach) + FVector(0, 0, 26);
	const float Fly = FMath::Max(0.12f, ThrowReach / VharSpeed);
	if (U < Fly)
	{
		// Out, low and spinning around its shank, chain behind.
		const float S = U / Fly;
		FVector At = FMath::Lerp(ThrowFrom, End, S);
		At.Z = FMath::Lerp(FMath::Lerp(ThrowFrom.Z, End.Z + 60.f, FMath::Min(1.f, S * 2.2f)), End.Z, FMath::Square(S));
		Place(At, (ThrowDir - FVector(0, 0, 0.1f + 0.5f * S * S)).GetSafeNormal(), 620.f * S);
		Sweep(Was, At, VharThrow, 1.f, Done);
	}
	else if (U < VharPull)
	{
		Place(End - FVector(0, 0, 34), (ThrowDir - FVector(0, 0, 0.6f)).GetSafeNormal(), 90.f);
		if (Step == 0)
		{
			Step = 1;
			Lib::Sound(this, "Vharn_Blow", End, 0.8f, 1.15f);
			Crash(End, 0.8f);
			Sweep(Was, End, VharThrow, 1.f, Done);
		}
		if (Step == 1 && U > VharPull - 0.32f) { Step = 2; Lib::Sound(this, "Vharn_Chain", Boss()->GetActorLocation(), 1.f, 1.2f); }
	}
	else if (U < VharCatch)
	{
		// Back, dragged by its ring: whoever stands on the line is hit from behind.
		if (Step < 3) { Step = 3; Done.Reset(); Lib::Sound(this, "Vharn_Throw", End, 0.9f, 1.2f); Crash(End, 0.6f); }
		const float S = (U - VharPull) / (VharCatch - VharPull), E = FMath::Pow(S, 1.5f);
		const FVector Close = Hand(false) + ThrowDir * 150.f;
		FVector At = FMath::Lerp(End, Close, E);
		At.Z = FMath::Lerp(End.Z + 12.f, Close.Z, FMath::Pow(E, 3.f));
		Place(At, (ThrowDir - FVector(0, 0, 0.12f)).GetSafeNormal(), 90.f + 40.f * FMath::Sin(U * 30.f));
		Sweep(Was, At, VharThrow, 0.8f, Done);
		if (Lib::CanShow(this) && Now() > NextSpark)
		{
			NextSpark = Now() + 0.03f;
			const FVector Low(At.X, At.Y, End.Z - 20.f);
			Lib::Emit(this, { .Frame = Sp::Streak, .Count = 9, .At = Low, .Dir = ThrowDir + FVector(0, 0, 0.5f), .Cone = 40.f, .Speed0 = 200.f, .Speed1 = 900.f, .Life0 = 0.15f, .Life1 = 0.45f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 900.f, .Stretch = 0.03f, .Color = VharSpark });
			Lib::Emit(this, { .Frame = Sp::SmokeA, .Count = 2, .At = Low, .Speed0 = 20.f, .Speed1 = 90.f, .Up = 50.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 40.f, .Size1 = 120.f, .Drag = 2.f, .Spin = 30.f, .Alpha = 0.35f, .Color = VharDust, .bSmoke = true });
		}
	}
	else
	{
		Lib::Sound(this, "Vharn_Catch", Hand(false), 1.f);
		Lib::Shake(this, Hand(false), 0.25f, 900.f);
		Return();
	}
}

void USutureBossVharn::TickOrbit(float C)
{
	if (C >= VharTurn1 + 0.02f) { Lib::Sound(this, "Vharn_Catch", Hand(false), 1.f); Return(); return; }
	ASutureEnemy* B = Boss();
	const float T = FMath::Clamp((C - VharTurn0) / (VharTurn1 - VharTurn0), 0.f, 1.f), A = T * VharTurns * UE_TWO_PI;
	// The anchor trails a little behind the arm that pulls it.
	const FVector Out = B->GetActorRightVector() * FMath::Cos(A - 0.35f) + B->GetActorForwardVector() * FMath::Sin(A - 0.35f), Along = FVector::CrossProduct(Out, FVector::UpVector);
	const float Run = FMath::SmoothStep(0.f, 0.16f, T), Back = 1.f - FMath::SmoothStep(0.90f, 1.f, T);
	const float R = FMath::Lerp(170.f, FMath::Lerp(VharOrbit0, VharOrbit1, FMath::SmoothStep(0.25f, 0.85f, T)), Run * Back);
	const FVector Was = Crown, Feet = Ground(B->GetActorLocation());
	const FVector At = B->GetActorLocation() * FVector(1, 1, 0) + Out * R + FVector(0, 0, Feet.Z + FMath::Lerp(210.f, 95.f, Run * Back));
	Place(At, (Out + Along * 0.25f - FVector(0, 0, 0.12f * Run)).GetSafeNormal(), 90.f);
	if (T > 0.14f && Back > 0.4f && B->HasAuthority())
	{
		TArray<TWeakObjectPtr<ASutureCharacter>> Hot;
		for (const TPair<TWeakObjectPtr<ASutureCharacter>, float>& P : NextTouch) if (Now() < P.Value) Hot.Add(P.Key);
		const int32 Known = Hot.Num();
		Sweep(Was, At, VharOrbit, 1.f, Hot);
		for (int32 i = Known; i < Hot.Num(); ++i) NextTouch.Add(Hot[i], Now() + 0.6f);
	}
	if (!Lib::CanShow(this)) return;
	if (Now() > NextWhir) { NextWhir = Now() + 0.55f; Lib::Sound(this, "Vharn_Whir", At, 1.f, 0.9f + 0.2f * T); }
	if (Now() > NextSpark)
	{
		NextSpark = Now() + 0.03f;
		const FVector Low(At.X, At.Y, Feet.Z + 12.f);
		Lib::Emit(this, { .Frame = Sp::SmokeA, .Count = 2, .At = Low, .Dir = Along, .Cone = 40.f, .Speed0 = 60.f, .Speed1 = 260.f, .Up = 40.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 40.f, .Size1 = 130.f, .Drag = 2.f, .Spin = 40.f, .Alpha = 0.32f, .Color = VharDust, .bSmoke = true });
		if (bGolden) Lib::Emit(this, { .Frame = Sp::Glow, .Count = 3, .At = At, .Box = FVector(30, 30, 20), .Speed0 = 10.f, .Speed1 = 60.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 12.f, .Size1 = 1.f, .Color = VharGold });
	}
}

void USutureBossVharn::TickMoored(float U)
{
	ASutureEnemy* B = Boss();
	const float Open = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(U / 0.4f, 0.f, 1.f), 2.f), Shut = 1.f - FMath::SmoothStep(VharTorn, VharTorn + 0.35f, U);
	FenceRadius = VharMoor_ * Open * Shut;
	if (Fence && Lib::CanShow(this) && (U < 0.5f || U > VharTorn - 0.05f))
	{
		TArray<FTransform> T;
		T.SetNum(VharFence);
		const int32 Need = FMath::Min(VharFence, FMath::CeilToInt(UE_TWO_PI * FenceRadius / (VharPitch * 1.1f)));
		for (int32 i = 0; i < VharFence; ++i)
		{
			if (i >= Need) { T[i] = FTransform(FQuat::Identity, MoorAt, FVector(0.0001f)); continue; }
			const float A = UE_TWO_PI * i / Need, W = 14.f * FMath::Sin(A * 9.f) + 8.f * FMath::Sin(A * 23.f + 1.f);
			const FVector Dir(FMath::Cos(A), FMath::Sin(A), 0.f);
			T[i] = FTransform(LinkTurn(FVector(-Dir.Y, Dir.X, 0.f), i & 1), MoorAt + Dir * (FenceRadius + W * Open) + FVector(0, 0, 5), FVector(VharLinkSize * 1.1f));
		}
		Fence->BatchUpdateInstancesTransforms(0, T, true, false, true);
	}
	if (U < VharTorn)
	{
		if (Step == 0 && Lib::CanShow(this))
		{
			// The circle on the ground says where the chain ends.
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, MoorAt)) Fx->Mark({ .Frame = SutureSigil::Anchor, .Radius = VharMoor_, .Life = VharTorn, .Reveal = 0.09f, .Out = 0.92f, .Power = 2.2f, .Color = VharGold, .Core = VharCore });
			Step = 1;
		}
		if (B->HasAuthority() && U > 0.35f)
			for (ASutureCharacter* P : PlayersNear(MoorAt, 1500.f))
			{
				const FVector To = MoorAt - P->GetActorLocation();
				float& When = NextTouch.FindOrAdd(P);
				if (To.Size2D() < VharMoor_ - 12.f || Now() < When) continue;
				When = Now() + 0.35f;
				P->LaunchCharacter(To.GetSafeNormal2D() * FMath::Clamp(420.f + (To.Size2D() - VharMoor_) * 2.4f, 420.f, 2000.f) + FVector(0, 0, 90), true, false);
			}
		for (int32 i = FMath::Max(0, Step - 1); i < UE_ARRAY_COUNT(VharTolls); ++i)
		{
			if (U < VharTolls[i]) break;
			Step = i + 2;
			Lib::Sound(this, "Vharn_Bell", MoorAt, 1.f, 0.94f + 0.06f * i);
			Lib::Shake(this, MoorAt, 0.6f, 1800.f);
			Wave(MoorAt, VharMoor_ + 10.f, VharToll);
			if (Lib::CanShow(this)) Lib::Emit(this, { .Frame = Sp::Streak, .Count = 30, .At = RingAt(), .Speed0 = 250.f, .Speed1 = 900.f, .Life0 = 0.2f, .Life1 = 0.6f, .Size0 = 10.f, .Size1 = 2.f, .Gravity = 700.f, .Stretch = 0.03f, .Color = VharCore });
		}
		return;
	}
	if (Loose && Loose->IsVisible())
	{
		Loose->SetVisibility(false);
		B->WeaponMesh->SetVisibility(true);
		Lib::Sound(this, "Vharn_Catch", MoorAt, 1.f, 0.85f);
		Crash(MoorAt, 1.f);
	}
	if (Shut <= 0.f) Return();
}

// --- Gold on the ground, on every machine ----------------------------------------------------

void USutureBossVharn::Wave(const FVector& At, float Reach, FName Attack)
{
	Waves.Add({ At, Now(), Reach, Attack, 110.f, 0.f, {} });
	Lib::Sound(this, "Vharn_Gold", At, 0.9f);
	if (!Lib::CanShow(this)) return;
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At + FVector(0, 0, 6)))
	{
		const float Life = (Reach - 110.f) / VharWaveSpeed;
		for (const float H : { 1.f, 2.4f }) Fx->Shape({ .Size0 = FVector(1.1f, 1.1f, H), .Size1 = FVector(Reach / 100.f, Reach / 100.f, H), .Ease = 1.f, .Life = Life, .Out = 0.85f, .Erode0 = 0.05f, .Erode1 = 0.35f, .Power = H > 2.f ? 3.f : 9.f, .Edge = 2.f, .TileU = 10.f, .Color = VharGold, .Core = VharCore });
		Fx->Glow(VharGold, 14.f, Reach * 1.3f, Life);
	}
}

void USutureBossVharn::TickWaves()
{
	for (int32 i = Waves.Num() - 1; i >= 0; --i)
	{
		FWave& W = Waves[i];
		const float R = 110.f + (Now() - W.Start) * VharWaveSpeed;
		if (R > W.Reach || !Boss()->IsAlive()) { Waves.RemoveAt(i); continue; }
		if (Boss()->HasAuthority())
			for (ASutureCharacter* P : PlayersNear(W.At, R + 40.f))
			{
				const float D = FVector::Dist2D(P->GetActorLocation(), W.At);
				if (D < W.Last - 30.f || W.Done.Contains(P) || P->GetActorLocation().Z - W.At.Z > 190.f) continue;
				W.Done.Add(P);
				Hurt(P, W.Attack);
			}
		W.Last = R;
		if (Now() < W.NextSpark || !Lib::CanShow(this)) continue;
		W.NextSpark = Now() + 0.035f;
		Lib::Emit(this, { .Frame = Sp::Flame, .Count = 20, .At = W.At + FVector(0, 0, 14), .Circle = R, .Speed0 = 150.f, .Speed1 = 400.f, .Up = 170.f, .Life0 = 0.16f, .Life1 = 0.34f, .Size0 = 46.f, .Size1 = 8.f, .Alpha = 0.7f, .Color = VharCore, .End = VharGold });
	}
}

void USutureBossVharn::Lane(const FVector& From, const FVector& Dir, float Delay)
{
	Lanes.Add({ From, Dir, Now() + Delay + 0.2f, 0.f, {} });
	if (Lib::CanShow(this)) for (const float Side : { -1.f, 1.f })
	{
		const FVector Off = FVector::CrossProduct(Dir, FVector::UpVector) * VharLaneHalf * Side + FVector(0, 0, 8);
		Lib::Beam(this, From + Off + Dir * 160.f, Ground(From + Dir * VharLaneReach) + Off, VharGold, 5.f, Delay + 0.35f);
	}
}

void USutureBossVharn::TickLanes()
{
	for (int32 i = Lanes.Num() - 1; i >= 0; --i)
	{
		FLane& L = Lanes[i];
		const float D = (Now() - L.Start) * VharLaneSpeed;
		if (D < 0.f && Boss()->IsAlive()) continue;
		if (L.Last > VharLaneReach || !Boss()->IsAlive()) { Lanes.RemoveAt(i); continue; }
		if (Boss()->HasAuthority())
			for (ASutureCharacter* P : PlayersNear(L.From + L.Dir * D, 260.f))
			{
				const FVector To = P->GetActorLocation() - L.From;
				const float Along = FVector::DotProduct(To, L.Dir), Side = FMath::Abs(FVector::DotProduct(To, FVector::CrossProduct(L.Dir, FVector::UpVector)));
				if (Side > VharLaneHalf + 20.f || Along < L.Last - 70.f || Along > D + 40.f || L.Done.Contains(P)) continue;
				L.Done.Add(P);
				Hurt(P, VharSwell);
			}
		const int32 A = FMath::FloorToInt(L.Last / 95.f), B = FMath::FloorToInt(D / 95.f);
		L.Last = FMath::Max(L.Last, D);
		if (!Lib::CanShow(this)) continue;
		for (int32 k = A + 1; k <= B; ++k)
		{
			const FVector At = Ground(L.From + L.Dir * (k * 95.f));
			Lib::Emit(this, { .Frame = Sp::Flame, .Count = 7, .At = At + FVector(0, 0, 18), .Box = FVector(VharLaneHalf * 0.6f, VharLaneHalf * 0.6f, 8), .Speed0 = 10.f, .Speed1 = 60.f, .Up = 520.f, .Life0 = 0.25f, .Life1 = 0.55f, .Size0 = 80.f, .Size1 = 14.f, .Drag = 1.f, .Alpha = 0.85f, .Color = VharCore, .End = VharGold });
			Lib::Emit(this, { .Frame = Sp::Rock, .Count = 4, .At = At, .Dir = FVector::UpVector, .Cone = 40.f, .Speed0 = 200.f, .Speed1 = 520.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 11.f, .Size1 = 5.f, .Gravity = 1200.f, .Spin = 400.f, .Floor = float(At.Z), .Color = VharDust, .bSmoke = true });
			if (k % 2 == 0) if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0))) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = 125.f, .Life = 1.6f, .Reveal = 0.05f, .Out = 0.3f, .Power = 8.f, .Dark = 0.8f, .Color = VharGold, .Core = VharCore });
		}
	}
}

void USutureBossVharn::Crash(const FVector& At, float Size) const
{
	Lib::Shake(this, At, 0.45f * Size, 1100.f + 500.f * Size);
	if (!Lib::CanShow(this)) return;
	Lib::Emit(this, { .Frame = Sp::Rock, .Count = int32(12 * Size), .At = At, .Dir = FVector::UpVector, .Cone = 58.f, .Speed0 = 200.f, .Speed1 = 720.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 14.f, .Size1 = 7.f, .Gravity = 1100.f, .Spin = 400.f, .Floor = float(At.Z), .Color = VharDust, .bSmoke = true });
	Lib::Emit(this, { .Frame = Sp::SmokeA, .Count = int32(11 * Size), .At = At + FVector(0, 0, 20), .Circle = 60.f * Size, .Speed0 = 80.f, .Speed1 = 330.f, .Life0 = 0.6f, .Life1 = 1.4f, .Size0 = 60.f, .Size1 = 190.f * Size, .Drag = 2.f, .Spin = 30.f, .Alpha = 0.4f, .Color = VharDust, .bSmoke = true });
	Lib::Emit(this, { .Frame = Sp::Streak, .Count = int32(14 * Size), .At = At + FVector(0, 0, 8), .Dir = FVector::UpVector, .Cone = 80.f, .Speed0 = 250.f, .Speed1 = 900.f, .Life0 = 0.15f, .Life1 = 0.45f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 900.f, .Stretch = 0.03f, .Color = bGolden ? VharGold : VharSpark });
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0))) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = 150.f * Size, .Life = 4.f, .Reveal = 0.04f, .Out = 0.5f, .Power = bGolden ? 1.2f : 0.2f, .Dark = 1.f, .Color = bGolden ? VharGold : VharDust, .Core = bGolden ? VharCore : VharDust });
}

// --- Chain and light -------------------------------------------------------------------------

void USutureBossVharn::TickChain(float Dt)
{
	if (!Links || !Lib::CanShow(this) || Dt <= 0.f) return;
	// Instances added while the mesh is still being prepared are never drawn.
	if (Links->GetInstanceCount() != VharLinks) { if (Links->GetStaticMesh() && !Links->GetStaticMesh()->IsCompiling()) Fold(Links, VharLinks); else return; }
	const FVector A = RingAt(), E = Hand(Away == EAway::Hand || Away == EAway::Moored);
	const float Far = FVector::Dist(A, E);
	// In the hand the chain is a heavy loop; away, it follows the anchor and is nearly tight.
	const float Goal = Away == EAway::Hand || Away == EAway::Moored ? FMath::Max(250.f, Far * 1.08f) : Far * 1.025f + 6.f;
	RopeLength = Goal > RopeLength ? Goal : FMath::FInterpTo(RopeLength, Goal, Dt, 9.f);
	if (Rope.Num() != VharNodes || FVector::Dist(Rope[0], A) > 900.f)
	{
		Rope.SetNum(VharNodes);
		for (int32 i = 0; i < VharNodes; ++i) Rope[i] = FMath::Lerp(A, E, float(i) / (VharNodes - 1));
		RopeOld = Rope;
	}
	FloorZ = Ground((A + E) * 0.5f + FVector(0, 0, 60)).Z + 5.f;
	const int32 Runs = FMath::Clamp(FMath::CeilToInt(Dt * 60.f), 1, 3);
	const float H = FMath::Min(Dt, 0.05f) / Runs, Part = RopeLength / (VharNodes - 1);
	for (int32 r = 0; r < Runs; ++r)
	{
		for (int32 i = 1; i < VharNodes - 1; ++i)
		{
			const FVector P = Rope[i];
			Rope[i] += (P - RopeOld[i]).GetClampedToMaxSize(90.f) * 0.965f - FVector(0, 0, 1500.f * H * H);
			RopeOld[i] = P;
		}
		for (int32 k = 0; k < 14; ++k)
		{
			Rope[0] = A;
			Rope[VharNodes - 1] = E;
			for (int32 i = 0; i < VharNodes - 1; ++i)
			{
				const FVector D = Rope[i + 1] - Rope[i];
				const float L = FMath::Max(0.1f, D.Size());
				if (L <= Part) continue;
				const FVector Fix = D * ((L - Part) / L * 0.5f);
				Rope[i] += Fix;
				Rope[i + 1] -= Fix;
			}
			for (int32 i = 1; i < VharNodes - 1; ++i) if (Rope[i].Z < FloorZ) { Rope[i].Z = FloorZ; RopeOld[i] = FMath::Lerp(RopeOld[i], Rope[i], 0.12f); }
		}
		Rope[0] = A;
		Rope[VharNodes - 1] = E;
	}
	// Links laid along the rope at an even step.
	TArray<FTransform> T;
	T.Init(FTransform(FQuat::Identity, A, FVector(0.0001f)), VharLinks);
	float Total = 0.f;
	for (int32 i = 0; i < VharNodes - 1; ++i) Total += FVector::Dist(Rope[i], Rope[i + 1]);
	const float Pitch = FMath::Max(VharPitch, Total / (VharLinks - 1)), Size = VharLinkSize * Pitch / VharPitch;
	float Left = Pitch * 0.5f;
	int32 n = 0;
	for (int32 i = 0; i < VharNodes - 1 && n < VharLinks; ++i)
	{
		const FVector D = Rope[i + 1] - Rope[i];
		const float L = D.Size();
		if (L < 0.01f) continue;
		for (; Left <= L && n < VharLinks; Left += Pitch, ++n) T[n] = FTransform(LinkTurn(D / L, n & 1), Rope[i] + D * (Left / L), FVector(Size));
		Left -= L;
	}
	Links->BatchUpdateInstancesTransforms(0, T, true, false, true);
	Links->SetVisibility(!Boss()->IsHidden());
}

void USutureBossVharn::SetPower(const TArray<TObjectPtr<UMaterialInstanceDynamic>>& List, FName Param, float Value) const
{
	for (UMaterialInstanceDynamic* M : List) if (M) M->SetScalarParameterValue(Param, Value);
}

void USutureBossVharn::TickLook(float Dt)
{
	ASutureEnemy* B = Boss();
	const FSutureAttackRow* Row = B->GetAttackRow();
	const FName Id = B->GetLocalAction().Attack;
	const bool bAttack = B->GetLocalAction().Type == ESutureActionType::Attack && Row, bEntrance = B->GetLocalAction().Type == ESutureActionType::Taunt;
	const bool bAwake = B->IsAlive() && !B->bDormant && (!bEntrance || B->GetActionElapsed() > 0.2f * B->GetEntranceLength());
	EyeLight = FMath::FInterpConstantTo(EyeLight, bAwake ? 1.f : 0.f, Dt, 1.2f);
	// The seam lights up while a golden blow gathers: this is the one he must not try to parry.
	const bool bGold = bAttack && (Id == VharMoor || Id == VharSwell || Id == VharOrbit || (Id == VharFall && B->GetPhase() > 1));
	const float Goal = !bAwake ? 0.f : bGold ? 1.6f : bGolden ? 0.65f : bAttack && B->GetActionElapsed() < Row->Windup ? 0.28f : 0.12f;
	Shine = FMath::FInterpTo(Shine, Goal, Dt, Goal > Shine ? 5.f : 2.5f);
	const float P = Shine * (0.88f + 0.12f * FMath::Sin(Now() * 2.6f));
	SetPower(Eyes, "Power", EyeLight * (bGolden ? 22.f : 11.f));
	SetPower(Cracks, "Power", 14.f * P);
	SetPower(Gold, "GlowPower", 3.2f * P);
	if (Light) Light->SetIntensity(6.f * P * Lib::Glare);
	if (!Lib::CanShow(this)) return;
	if (bGolden && B->IsAlive() && Now() > NextEmber)
	{
		NextEmber = Now() + 0.16f;
		Lib::Emit(this, { .Frame = Sp::Glow, .Count = 2, .At = B->GetMesh()->GetSocketLocation("head") + B->GetActorForwardVector() * 18.f, .Box = FVector(14, 14, 24), .Speed0 = 10.f, .Speed1 = 50.f, .Up = 70.f, .Life0 = 0.5f, .Life1 = 1.2f, .Size0 = 6.f, .Size1 = 1.f, .Drag = 0.6f, .Color = VharGold });
	}
	// One fluke scrapes the ground behind him.
	if (Away != EAway::Hand || !B->IsAlive() || B->bDormant) return;
	const FTransform T = B->WeaponMesh->GetComponentTransform();
	const FVector A = T.TransformPosition(VharShank + FVector(44, 0, 88)), C = T.TransformPosition(VharShank + FVector(-44, 0, 88)), K = T.TransformPosition(VharShank + FVector(0, 0, VharCrown + 4.f));
	const FVector Low = A.Z < C.Z ? (A.Z < K.Z ? A : K) : (C.Z < K.Z ? C : K);
	const float Speed = FVector::Dist2D(Low, LastTip) / FMath::Max(Dt, 0.001f);
	LastTip = Low;
	if (Speed < 60.f || Speed > 4000.f || Now() < NextSpark || Low.Z > Ground(B->GetActorLocation()).Z + 16.f) return;
	NextSpark = Now() + 0.06f;
	Lib::Emit(this, { .Frame = Sp::Streak, .Count = Speed > 500.f ? 9 : 3, .At = Low, .Dir = FVector::UpVector - B->GetActorForwardVector(), .Cone = 45.f, .Speed0 = 80.f, .Speed1 = 380.f, .Life0 = 0.12f, .Life1 = 0.4f, .Size0 = 6.f, .Size1 = 1.5f, .Gravity = 800.f, .Stretch = 0.03f, .Color = VharSpark });
	if (Now() > NextScrape) { NextScrape = Now() + 0.75f; Lib::Sound(this, "Vharn_Scrape", Low, FMath::Clamp(Speed / 500.f, 0.25f, 0.8f), FMath::FRandRange(0.9f, 1.1f)); }
}

// --- Entrance --------------------------------------------------------------------------------

void USutureBossVharn::TickEntrance()
{
	ASutureEnemy* B = Boss();
	if (B->GetLocalAction().Type != ESutureActionType::Taunt) { EntranceStep = 0; return; }
	const float T = B->GetActionElapsed() / FMath::Max(0.1f, B->GetEntranceLength());
	const FVector Head = B->GetMesh()->GetSocketLocation("head");
	if (EntranceStep == 0 && T > 0.18f) { EntranceStep = 1; Lib::Sound(this, "Vharn_Wake", Head, 1.f); }
	if (EntranceStep == 1 && T > 0.24f)
	{
		// Water that stayed in the helm all these years.
		EntranceStep = 2;
		Lib::Emit(this, { .Frame = Sp::Splat, .Count = 34, .At = Head - FVector(0, 0, 14), .Box = FVector(20, 20, 8), .Speed0 = 10.f, .Speed1 = 60.f, .Life0 = 0.5f, .Life1 = 0.9f, .Size0 = 5.f, .Size1 = 3.f, .Gravity = 900.f, .Stretch = 0.02f, .Alpha = 0.7f, .Over = 0.9f, .Color = FLinearColor(0.35f, 0.42f, 0.42f), .bSmoke = true });
	}
	if (EntranceStep == 2 && T > 0.50f) { EntranceStep = 3; Lib::Sound(this, "Vharn_Chain", B->GetActorLocation(), 1.f, 0.85f); }
	if (EntranceStep == 3 && T > 0.735f)
	{
		EntranceStep = 4;
		const FVector Tip = B->WeaponMesh->GetComponentTransform().TransformPosition(VharShank + FVector(0, 0, VharCrown));
		Lib::Sound(this, "Vharn_Blow", Tip, 1.f, 0.85f);
		Crash(Ground(FVector(Tip.X, Tip.Y, B->GetActorLocation().Z)), 1.6f);
	}
}

const FBossShow* USutureBossVharn::GetShow() const
{
	// The seam and the eyes that open behind the sight, the anchor torn from the ground, the blow seen from its foot.
	static const FBossShow Show{ "Vharn", NAME_None, 0.735f, "Vharn_Plant", 1.2f, 0.55f, {
		{ 0.40f, FVector(1.45f, 0.42f, 0.55f), FVector(1.12f, 0.14f, 0.68f), 40, 32, 0.92f, 1.f },
		{ 0.62f, FVector(1.60f, -0.95f, 0.22f), FVector(1.70f, -0.75f, 0.34f), 50, 54, 0.55f, 0.85f },
		{ 1.f, FVector(1.95f, 0.45f, 0.14f), FVector(1.75f, 0.30f, 0.26f), 48, 44, 0.70f, 0.78f } } };
	return &Show;
}

// --- Contact sheets, for the author: -VharnShow plays every attack alone and takes eight pictures from the side, then from the place of a player ---

bool USutureBossVharn::TickSheet(float Dt)
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("VharnShow"));
	ASutureEnemy* B = Boss();
	if (!bOn || !B->HasAuthority()) return false;
	// The controller becomes the owner of the body, so the arena is found by its name.
	const ASutureArena* Place_ = nullptr;
	for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It) if (It->BossId == B->EnemyId) Place_ = *It;
	if (!Place_) return false;
	B->bPassive = true;
	static TWeakObjectPtr<ACameraActor> Eye;
	static int32 Which = 0, Shot = 0, View = 0;
	static float Age = 0.f, Since = -1.5f;
	static const FName List[] = { VharSweep, VharSweepBack, VharSweepLate, VharBeat, VharBeatLate, VharFall, VharCharge, VharThrow, VharWhirl, VharOrbit, VharMoor, VharSwell };
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if ((Age += Dt) < 10.f || !PC || !PC->GetPawn()) return true;
	const FVector Stage = Place_->GetActorLocation();
	if (!Eye.IsValid())
	{
		Eye = GetWorld()->SpawnActor<ACameraActor>();
		Eye->GetCameraComponent()->bConstrainAspectRatio = false;
		B->bDormant = false;
	}
	if (Which >= UE_ARRAY_COUNT(List)) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return true; }
	const FName Id = List[Which];
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Id);
	if (!A) { ++Which; return true; }
	if (Which >= 9) bGolden = true;
	PC->GetPawn()->SetActorHiddenInGame(true);
	PC->GetPawn()->SetActorLocation(Stage + FVector(-2700, 0, 150), false, nullptr, ETeleportType::TeleportPhysics);
	PC->SetViewTarget(Eye.Get());
	if (Since < 0.f) B->SetActorLocationAndRotation(FVector(Stage.X, Stage.Y, B->GetActorLocation().Z), FRotator::ZeroRotator);
	const bool bWide = Id == VharThrow || Id == VharOrbit || Id == VharMoor || Id == VharSwell;
	const float Z = B->GetActorLocation().Z;
	const FVector Look = View == 0 ? FVector(Stage.X + (Id == VharThrow ? 620.f : bWide ? 200.f : 120.f), Stage.Y, Z + 10.f) : FVector(Stage.X, Stage.Y, Z + 30.f);
	const FVector At = View == 0 ? Look + (bWide ? FVector(200.f, 1750.f, 420.f) : FVector(300.f, 950.f, 80.f)) : FVector(Stage.X + (bWide ? 900.f : 650.f), Stage.Y + 60.f, Z + 90.f);
	Eye->SetActorLocationAndRotation(At, (Look - At).Rotation());
	Eye->GetCameraComponent()->SetFieldOfView(View == 0 ? 48.f : 70.f);
	const bool bStart = Since < 0.f && Since + Dt >= 0.f;
	Since += Dt;
	if (bStart) B->StartAction(ESutureActionType::Attack, Id, 0.f);
	const float W = A->Windup, R = A->Recovery, When[] = { W * 0.25f, W * 0.6f, W * 0.93f, W + 0.04f, W + R * 0.2f, W + R * 0.45f, W + R * 0.7f, W + R * 0.95f };
	if (Shot < 8 && Since >= When[Shot])
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/vha_%s_%d_%d.png"), *Id.ToString(), View, Shot), false, false);
		++Shot;
	}
	else if (Shot == 8 && Since > W + R + 0.5f) { Shot = 0; Since = -0.9f; if (++View > 1) { View = 0; ++Which; } }
	return true;
}
