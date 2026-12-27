#include "SutureBossEcorche.h"
#include "SutureCharacter.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureProjectile.h"
#include "SutureWorld.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "UnrealClient.h"

namespace
{
	// Attacks, in the order of the table.
	const FName EcorHarpoon_("Ecor_3"), EcorDrain_("Ecor_4"), EcorCircle_("Ecor_5"), EcorLeap_("Ecor_6"), EcorWaves_("Ecor_7"), EcorAllThreads_("Ecor_8"), EcorRise_("Ecor_9"),
		EcorLunge_("Ecor_1"), EcorSweep_("Ecor_2"), EcorTurn_("Ecor_10"), EcorBack_("Ecor_11"), EcorStab_("Ecor_12"), EcorHeel_("Ecor_13");

	constexpr float EcorHiddenScale = 0.55f, EcorHeartScale = 1.8f;
	/** The character already takes more while it kneels: the product stays the one of the heart. */
	constexpr float EcorKneelBonus = 1.35f;
	/** Time during which the heart stays in the air after the attack that showed it. */
	constexpr float EcorAfterTime = 2.2f;
	/** Share of the full health that the heart must take in one showing to bring him to his knees, and to cut the threads. */
	constexpr float EcorKneelShare = 0.11f, EcorCutShare = 0.035f;
	constexpr float EcorKneelRest = 15.f;
	/** Life he may steal in the whole fight, as a share of the full health; less in the first phase. */
	constexpr float EcorStealFirst = 0.10f, EcorStealAll = 0.20f;
	constexpr float EcorLatchTime = 0.6f, EcorDrainEvery = 0.5f;
	constexpr float EcorRingSpeed = 850.f, EcorShortRing = 620.f, EcorLongRing = 1700.f;
	constexpr float EcorLeapTime = 0.6f;
	/** Centre and radius of the blow behind him. */
	constexpr float EcorHeelBack = 230.f, EcorHeelSize = 270.f;
	/** Silence of the heart before it starts again in phase 2. It ends with the blow of the scene. */
	constexpr float EcorSilence = 1.75f;

	const FLinearColor EcorRed(1.f, 0.05f, 0.03f), EcorEmber(1.f, 0.22f, 0.10f), EcorGold(1.f, 0.74f, 0.25f);

	bool EcorShowsHeart(FName Id) { return Id == EcorDrain_ || Id == EcorCircle_ || Id == EcorWaves_ || Id == EcorAllThreads_; }
	/** Shape of one heartbeat: two thumps, from 0 to 1. */
	float EcorThump(float X) { return FMath::Exp(-FMath::Square((X - 0.06f) / 0.045f)) + 0.6f * FMath::Exp(-FMath::Square((X - 0.25f) / 0.055f)); }
	bool EcorStudio() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("SutureEcorStudio")); return b; }
	bool EcorTalks() { static const bool b = FParse::Param(FCommandLine::Get(), TEXT("SutureEcorLog")); return b; }
}

void USutureBossEcorche::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossEcorche, bOpen);
	DOREPLIFETIME(USutureBossEcorche, BeatFrom);
	DOREPLIFETIME(USutureBossEcorche, BeatEvery);
	DOREPLIFETIME(USutureBossEcorche, Threads);
	DOREPLIFETIME(USutureBossEcorche, Rings);
	DOREPLIFETIME(USutureBossEcorche, LeapAt);
}

float USutureBossEcorche::Now() const
{
	const AGameStateBase* GS = GetWorld()->GetGameState();
	return GS ? GS->GetServerWorldTimeSeconds() : 0.f;
}

FVector USutureBossEcorche::HeartAt() const { return Boss()->OffhandMesh->Bounds.Origin; }

void USutureBossEcorche::OnSetup()
{
	ASutureEnemy* B = Boss();
	if (!B || !FApp::CanEverRender()) return;
	auto Light = [B](USceneComponent* To, FName Bone, float Reach)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(B);
		L->SetupAttachment(To, Bone);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetLightColor(FLinearColor(1.f, 0.10f, 0.05f));
		L->SetAttenuationRadius(Reach);
		L->SetCastShadows(false);
		L->SetIntensity(0.f);
		L->RegisterComponent();
		return L;
	};
	HeartLight = Light(B->GetMesh(), "hand_l", 900.f);
	ChestLight = Light(B->GetMesh(), "spine_04", 260.f);
}

void USutureBossEcorche::EndPlay(const EEndPlayReason::Type Reason)
{
	// Threads, rings and lights live in this component or on the body: nothing stays in the arena.
	if (GetOwner() && GetOwner()->HasAuthority()) Report(TEXT("gone"));
	Threads.Reset();
	Rings.Reset();
	Super::EndPlay(Reason);
}

void USutureBossEcorche::OnFight()
{
	BeatFrom = LastOpen = NextKneel = Now();
	NextKneel += 8.f;
}

void USutureBossEcorche::OnPhase(int32 Phase)
{
	ASutureEnemy* B = Boss();
	if (B->HasAuthority()) { BeatFrom = Now() + EcorSilence; BeatEvery = 1.05f; LastBeat = -1.f; bTurn = !EcorStudio(); NextBlow = NAME_None; }
	USutureFxLib::Sound(this, "Ecorche_Rise", B->GetActorLocation(), 1.f, 0.8f);
}

// --- Rules, on the server ---------------------------------------------------------------------

bool USutureBossEcorche::IsOnHeart(const FSutureHit& Hit) const
{
	if (!bOpen) return false;
	if (bKneel) return true;
	// The heart is held up in front, on his left: only a blow from behind misses it.
	const FVector To = (Hit.Origin - Boss()->GetActorLocation()).GetSafeNormal2D();
	const FVector Side = Boss()->GetActorForwardVector().RotateAngleAxis(-25.f, FVector::UpVector);
	return FVector::DotProduct(To, Side) > -0.26f;
}

void USutureBossEcorche::OnHit(FSutureHit& Hit)
{
	ASutureEnemy* B = Boss();
	// The arm folded over the chest is a pose, not a guard.
	B->bBlocking = false;
	if (!B->IsAlive() || B->IsInvulnerable()) return;
	const bool bHeart = IsOnHeart(Hit), bBehind = bOpen && !bHeart;
	const float Scale = bHeart ? EcorHeartScale : bBehind ? 1.f : EcorHiddenScale;
	const float Raw = Hit.Damage;
	if (EcorStudio()) { Hit.Damage = 0.f; Hit.Poise = 0.f; return; }
	Hit.Damage *= Scale / (B->GetLocalAction().Type == ESutureActionType::GuardBreak ? EcorKneelBonus : 1.f);
	const float Done = FMath::Min(Raw * Scale, B->Health);
	FSum& S = Sums[bHeart ? 1 : bBehind ? 2 : 0];
	++S.Hits; S.Raw += Raw; S.Done += Done;
	if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] blow %s %s raw=%.1f x%.2f done=%.1f by %s"), *Hit.Attack.ToString(), bHeart ? TEXT("HEART") : bBehind ? TEXT("BEHIND") : TEXT("HIDDEN"), Raw, Scale, Done, *GetNameSafe(Hit.Attacker.Get()));
	MultiStruck(bHeart ? HeartAt() : B->GetAimLocation(), bHeart ? 1 : 0);
	if (!bHeart) return;
	HeartTaken += Done;
	ThreadTaken += Done;
	// The body reacts after the blow, not in the middle of it.
	if (!bKneel && HeartTaken >= B->MaxHealth * EcorKneelShare && Now() >= NextKneel) bBreak = true;
	else if (!Threads.IsEmpty() && ThreadTaken >= B->MaxHealth * EcorCutShare) bSnap = true;
}

void USutureBossEcorche::OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Row, float Damage)
{
	ASutureEnemy* B = Boss();
	const bool bThread = Row.Id == EcorDrain_ || Row.Id == EcorAllThreads_;
	const float Budget = B->MaxHealth * (B->GetPhase() > 1 ? EcorStealAll : EcorStealFirst) - Healed;
	const float Life = FMath::Min3(Damage * (bThread ? 1.6f : 0.4f), Budget, B->MaxHealth - B->Health);
	if (Life > 0.f)
	{
		B->HealBy(Life);
		Healed += Life;
		if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] steals %.1f with %s, total %.0f of %.0f"), Life, *Row.Id.ToString(), Healed, B->MaxHealth * EcorStealAll);
	}
	if (Row.Id == EcorHarpoon_ && Who && Who->IsAlive() && !Who->bBlocking)
	{
		const FVector To = B->GetActorLocation() - Who->GetActorLocation();
		Who->LaunchCharacter(To.GetSafeNormal2D() * FMath::Clamp((To.Size2D() - 170.f) * 2.2f, 0.f, 2000.f) + FVector(0, 0, 160), true, true);
		MultiYank(Who);
	}
}

bool USutureBossEcorche::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	// The heart must come out often enough, or the party would have nothing to wait for.
	const float Since = Now() - LastOpen;
	if (Attack == LastUsed && Runs >= 2) return false;
	if (Since > 11.f && Since < 17.f) return EcorShowsHeart(Attack);
	return !EcorShowsHeart(Attack) || Since > 3.5f;
}

bool USutureBossEcorche::IsHeld() const
{
	// After the attack he stays there, heart in the air: this is the time to strike.
	const FSutureAction& Act = Boss()->GetLocalAction();
	if (Act.Type == ESutureActionType::Attack && Act.Attack == EcorHeel_) return true;
	return Act.Type == ESutureActionType::None && (bOpen || bKneel);
}

void USutureBossEcorche::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = Row.Id;
	if (Id == EcorHarpoon_) Harpoon.Reset();
	if (Id == EcorDrain_ || Id == EcorAllThreads_) USutureFxLib::Sound(this, "Ecorche_Thread", B->GetActorLocation(), 1.f);
	if (Id == EcorLeap_) { USutureFxLib::Sound(this, "Impact", B->GetActorLocation(), 1.f, 0.8f); USutureFxLib::Shake(this, B->GetActorLocation(), 0.8f, 1600.f); }
	if (Id == EcorTurn_)
	{
		// The needle goes through the heart, and the heart starts again, faster.
		Flash = 1.6f;
		USutureFxLib::Sound(this, "Ecorche_First", B->GetActorLocation(), 1.f);
		USutureFxLib::Sound(this, "Ecorche_Rage", B->GetActorLocation(), 1.f);
		USutureFxLib::Shake(this, B->GetActorLocation(), 1.2f, 3000.f);
		if (USutureFxLib::CanShow(this))
		{
			USutureFxLib::Emit(this, { .Frame = SutureSprite::Star, .Count = 1, .At = HeartAt(), .Life0 = 0.25f, .Life1 = 0.3f, .Size0 = 900.f, .Size1 = 60.f, .Color = EcorEmber });
			USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 60, .At = HeartAt(), .Speed0 = 400.f, .Speed1 = 1500.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 14.f, .Size1 = 2.f, .Gravity = 500.f, .Stretch = 0.04f, .Color = EcorRed, .End = EcorGold });
		}
	}
	if (Id == EcorHeel_) { USutureFxLib::Sound(this, "Impact", B->GetActorLocation(), 0.7f, 1.2f); USutureFxLib::Shake(this, B->GetActorLocation(), 0.4f, 900.f); }
	if (!B->HasAuthority()) return;
	if (Id == EcorTurn_) AddRing(EcorLongRing, 0.6f);
	if (Id == EcorHeel_) HurtCircle(Ground(B->GetActorLocation() - B->GetActorForwardVector() * EcorHeelBack), EcorHeelSize, EcorHeel_);
	if (Id == EcorLeap_) LeapAt = FVector::ZeroVector;
	if (Id == EcorWaves_) { BeatFrom = Now(); LastBeat = -1.f; }
	if (Id != EcorDrain_ && Id != EcorAllThreads_) return;
	ThreadTaken = 0.f;
	NextDrain = Now() + EcorLatchTime + 0.2f;
	const float Limit = Id == EcorDrain_ ? 1150.f : 1500.f;
	// One thread for the player he fights, or one for everybody within reach.
	for (ASutureCharacter* P : PlayersNear(B->GetActorLocation(), Limit - 100.f))
	{
		if (Id == EcorDrain_ && Target() && P != Target()) continue;
		FEcorThread& T = Threads.AddDefaulted_GetRef();
		T.Who = P;
		T.Since = Now();
		T.Limit = Limit;
	}
	UE_LOG(LogSuture, Display, TEXT("[ECORCHE] throws %d threads (%s)"), Threads.Num(), *Id.ToString());
	B->ForceNetUpdate();
}

void USutureBossEcorche::CutThreads(const TCHAR* Why)
{
	if (Threads.IsEmpty()) return;
	UE_LOG(LogSuture, Display, TEXT("[ECORCHE] %d threads cut: %s"), Threads.Num(), Why);
	Threads.Reset();
}

void USutureBossEcorche::Drain()
{
	ASutureEnemy* B = Boss();
	if (Threads.IsEmpty()) return;
	const FSutureAction& Act = B->GetLocalAction();
	if (Act.Type != ESutureActionType::Attack || (Act.Attack != EcorDrain_ && Act.Attack != EcorAllThreads_)) { CutThreads(TEXT("the attack is over")); return; }
	const float T = Now();
	const bool bTick = T >= NextDrain;
	if (bTick) NextDrain = T + EcorDrainEvery;
	const FName Attack = Act.Attack;
	for (int32 i = Threads.Num() - 1; i >= 0; --i)
	{
		FEcorThread& H = Threads[i];
		ASutureCharacter* P = H.Who;
		const TCHAR* Lost = nullptr;
		if (!IsValid(P) || !P->IsAlive()) Lost = TEXT("nobody left");
		else if (FVector::Dist2D(P->GetActorLocation(), B->GetActorLocation()) > H.Limit) Lost = TEXT("too far");
		else if (!H.bHeld && T - H.Since >= EcorLatchTime)
		{
			if (P->IsInvulnerable()) Lost = TEXT("dodged");
			else H.bHeld = true;
		}
		if (Lost)
		{
			UE_LOG(LogSuture, Display, TEXT("[ECORCHE] thread of %s lost: %s"), *GetNameSafe(P), Lost);
			Threads.RemoveAt(i);
		}
		else if (bTick && H.bHeld) Hurt(P, Attack);
	}
	// Without a thread there is nothing to hold: the heart stays shown for its usual time.
	if (Threads.IsEmpty() && B->IsAlive()) B->ClearAction();
}

void USutureBossEcorche::AddRing(float Reach, float Scale)
{
	ASutureEnemy* B = Boss();
	FEcorRing& R = Rings.AddDefaulted_GetRef();
	R.At = Ground(B->GetActorLocation());
	R.Since = Now();
	R.Reach = Reach;
	R.Scale = Scale;
	R.Id = ++NextRing;
	Waves.Add({ R.Id, {} });
	OnRep_Rings();
	B->ForceNetUpdate();
}

void USutureBossEcorche::SpreadRings()
{
	const float T = Now();
	for (int32 i = Rings.Num() - 1; i >= 0; --i)
	{
		const FEcorRing Ring = Rings[i];
		const float Front = (T - Ring.Since) * EcorRingSpeed;
		FWave* Wave = Waves.FindByPredicate([&](const FWave& W) { return W.Id == Ring.Id; });
		if (Front > Ring.Reach || !Wave)
		{
			Rings.RemoveAt(i);
			Waves.RemoveAll([&](const FWave& W) { return W.Id == Ring.Id; });
			continue;
		}
		for (ASutureCharacter* P : PlayersNear(Ring.At, Front + 34.f))
		{
			if (Wave->Met.Contains(P)) continue;
			Wave->Met.Add(P);
			// The front meets each player once; a jump or a dodge passes over it.
			const float Feet = P->GetActorLocation().Z - P->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - Ring.At.Z;
			const bool bOver = P->IsInvulnerable() || Feet > 55.f;
			if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] ring %d %s %s"), Ring.Id, bOver ? TEXT("passed by") : TEXT("hits"), *P->GetName());
			if (!bOver && Feet > -160.f) Hurt(P, EcorWaves_, Ring.Scale);
			if (!Boss()->IsAlive()) return;
		}
	}
}

void USutureBossEcorche::Pulse(float From, float To)
{
	// Phase 2: each beat of the shown heart throws a ring of thread. Far when he calls for it, short otherwise.
	if (Boss()->GetPhase() < 2 || !bOpen || BeatEvery <= 0.f || bKneel) return;
	const float Beat = FMath::FloorToFloat((To - BeatFrom) / BeatEvery);
	if (Beat <= LastBeat || Beat < 0.f) return;
	LastBeat = Beat;
	const FSutureAction& Act = Boss()->GetLocalAction();
	const bool bCalled = Act.Type == ESutureActionType::Attack && Act.Attack == EcorWaves_ && Boss()->GetActionElapsed() >= Boss()->GetAttackRow()->Windup;
	const bool bBusy = Act.Type == ESutureActionType::Attack && !bCalled;
	if (bCalled) AddRing(EcorLongRing, 1.f);
	else if (!bBusy) AddRing(EcorShortRing, 0.4f);
}

void USutureBossEcorche::Leap()
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Act = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	if (Act.Type != ESutureActionType::Attack || Act.Attack != EcorLeap_ || !Row || Act.Serial == LeapSerial || B->GetActionElapsed() < Row->Windup - EcorLeapTime) return;
	LeapSerial = Act.Serial;
	const FVector From = B->GetActorLocation();
	FVector To = Target() ? Target()->GetActorLocation() : From + B->GetActorForwardVector() * 500.f;
	const FVector Way = To - From;
	To = From + Way.GetSafeNormal2D() * FMath::Clamp(Way.Size2D() - 60.f, 0.f, 1200.f);
	// Never outside the walls of the arena.
	if (const ASutureArena* A = Arena())
	{
		const FVector Off = To - A->GetActorLocation();
		if (Off.Size2D() > A->Radius - 200.f) To = A->GetActorLocation() + Off.GetSafeNormal2D() * (A->Radius - 200.f);
	}
	LeapAt = Ground(To);
	OnRep_Leap();
	const float Gravity = FMath::Abs(B->GetCharacterMovement()->GetGravityZ());
	const FVector Speed = (To - From) / EcorLeapTime;
	const float Rise = LeapAt.Z + B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() - From.Z;
	B->LaunchCharacter(FVector(Speed.X, Speed.Y, Rise / EcorLeapTime + 0.5f * Gravity * EcorLeapTime), true, true);
	B->ForceNetUpdate();
}

bool USutureBossEcorche::IsBehind(const ASutureCharacter* Who, float Reach) const
{
	if (!Who || !Who->IsAlive()) return false;
	const FVector To = Who->GetActorLocation() - Boss()->GetActorLocation();
	return To.Size2D() < Reach && FVector::DotProduct(To.GetSafeNormal2D(), Boss()->GetActorForwardVector()) < -0.35f;
}

FName USutureBossEcorche::ChainOf(FName Id) const
{
	const ASutureEnemy* B = Boss();
	const ASutureCharacter* P = Target();
	if (!P) return NAME_None;
	const float Gap = FVector::Dist2D(P->GetActorLocation(), B->GetActorLocation());
	const bool bLate = B->GetPhase() > 1;
	// Lunge, then the cut that comes back. Sweep, comes back, and in phase 2 the slow stab that catches early dodges.
	if (Id == EcorLunge_ && Gap < 520.f) return FMath::FRand() < (bLate ? 0.85f : 0.55f) ? EcorBack_ : NAME_None;
	if (Id == EcorSweep_ && Gap < 520.f) return FMath::FRand() < (bLate ? 0.9f : 0.6f) ? EcorBack_ : NAME_None;
	if (Id == EcorBack_ && Gap < 560.f && bLate) return EcorStab_;
	// The harpoon brought somebody to his feet: the needle comes down on them.
	if (Id == EcorHarpoon_ && Gap < 420.f) return EcorStab_;
	if (Id == EcorLeap_ && Gap < 520.f && bLate) return EcorSweep_;
	return NAME_None;
}

bool USutureBossEcorche::Chain()
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Act = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	if (Act.Type != ESutureActionType::Attack || !Row) { if (Act.Type != ESutureActionType::None) NextBlow = NAME_None; return false; }
	const float Landed = B->GetActionElapsed() - Row->Windup - Row->Active;
	if (Act.Serial != SeenSerial)
	{
		SeenSerial = Act.Serial;
		Runs = Act.Attack == LastUsed ? Runs + 1 : 1;
		LastUsed = Act.Attack;
		NextBlow = "?";
	}
	// The follow-through is seen before the next blow is prepared.
	const float Wait = Act.Attack == EcorHarpoon_ ? 0.75f : Act.Attack == EcorLeap_ ? 0.6f : 0.30f;
	if (NextBlow.IsNone() || Landed < Wait) return false;
	const FName Next = ChainOf(Act.Attack);
	NextBlow = NAME_None;
	if (Next.IsNone()) return false;
	if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] chain %s then %s"), *Act.Attack.ToString(), *Next.ToString());
	B->Use(Next);
	return true;
}

bool USutureBossEcorche::Heel(float Dt)
{
	ASutureEnemy* B = Boss();
	bool bAny = false;
	for (const ASutureCharacter* P : PlayersNear(B->GetActorLocation(), 420.f)) bAny |= IsBehind(P, 420.f);
	BehindFor = bAny ? BehindFor + Dt : FMath::Max(0.f, BehindFor - Dt * 2.f);
	const FSutureAction& Act = B->GetLocalAction();
	if (BehindFor < 0.55f || Now() < NextHeel || Act.Type != ESutureActionType::None || bOpen || bKneel) return false;
	NextHeel = Now() + 7.f;
	BehindFor = 0.f;
	if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] strikes behind him"));
	B->StartAction(ESutureActionType::Attack, EcorHeel_, B->GetActorRotation().Yaw);
	return true;
}

void USutureBossEcorche::Studio(float Dt)
{
	ASutureEnemy* B = Boss();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || B->GetLocalAction().Type == ESutureActionType::Taunt) return;
	B->bPassive = true;
	struct FTake { FName Id; ESutureActionType Type; };
	static const FTake Takes[] = { { "Ecor_1", ESutureActionType::Attack }, { "Ecor_2", ESutureActionType::Attack }, { "Ecor_3", ESutureActionType::Attack }, { "Ecor_4", ESutureActionType::Attack }, { "Ecor_5", ESutureActionType::Attack }, { "Ecor_6", ESutureActionType::Attack },
		{ "Ecor_7", ESutureActionType::Attack }, { "Ecor_8", ESutureActionType::Attack }, { "Ecor_10", ESutureActionType::Attack }, { "Ecor_11", ESutureActionType::Attack }, { "Ecor_12", ESutureActionType::Attack }, { "Ecor_13", ESutureActionType::Attack },
		{ "Stagger", ESutureActionType::Stagger }, { "Kneel", ESutureActionType::GuardBreak }, { "Walk", ESutureActionType::None }, { "Side", ESutureActionType::None }, { "Death", ESutureActionType::Death } };
	const int32 Count = UE_ARRAY_COUNT(Takes) * 2 - 1;
	if (!StudioCamera)
	{
		StudioCamera = GetWorld()->SpawnActor<ACameraActor>();
		StudioCamera->GetCameraComponent()->bConstrainAspectRatio = false;
		StudioCamera->GetCameraComponent()->SetFieldOfView(38.f);
	}
	if (PC->GetViewTarget() != StudioCamera) PC->SetViewTarget(StudioCamera);
	StudioTime += Dt;
	const FTake* Take = StudioStep >= 0 && StudioStep < Count ? &Takes[StudioStep / 2] : nullptr;
	const FSutureAttackRow* A = Take && Take->Type == ESutureActionType::Attack ? USutureData::Get(this)->Attack(Take->Id) : nullptr;
	const float W = A ? A->Windup : 0.f, R = A ? A->Recovery : 0.f, End = Take && Take->Type == ESutureActionType::Death ? 2.6f : A ? W + A->Active + R : Take && Take->Type == ESutureActionType::Stagger ? 0.7f : 1.7f;
	const float Rest = 0.9f;
	if (!Take || StudioTime > Rest + End + 0.5f)
	{
		StudioTime = 0.f;
		StudioShot = 0;
		if (++StudioStep >= Count) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return; }
		B->Health = B->MaxHealth;
		B->ClearAction();
		OpenUntil = 0.f;
		if (const ASutureArena* Ar = Arena()) B->SetActorLocationAndRotation(FVector(Ar->GetActorLocation().X, Ar->GetActorLocation().Y, B->GetActorLocation().Z), FRotator::ZeroRotator, false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}
	if (StudioTime >= Rest && StudioTime - Dt < Rest && Take->Type != ESutureActionType::None) B->StartAction(Take->Type, A ? Take->Id : FName(NAME_None), Take->Type == ESutureActionType::Stagger ? 180.f : 0.f);
	if (Take->Type == ESutureActionType::None) { B->AddMovementInput(Take->Id == "Walk" ? FVector::ForwardVector : FVector::RightVector, 1.f); }
	const float H = B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Eye = B->GetActorLocation() + FRotator(0, StudioStep % 2 ? 24.f : 90.f, 0).Vector() * H * 6.6f + FVector(0, 0, H * 0.35f);
	StudioCamera->SetActorLocationAndRotation(Eye, (B->GetActorLocation() + FVector(0, 0, H * 0.25f) - Eye).Rotation());
	const float When[8] = { A ? W * 0.35f : End * 0.05f, A ? W * 0.7f : End * 0.18f, A ? W * 0.92f : End * 0.31f, A ? W + 0.04f : End * 0.44f, A ? W + 0.16f : End * 0.57f, A ? W + A->Active + R * 0.35f : End * 0.70f, A ? End - R * 0.3f : End * 0.83f, End - 0.03f };
	if (StudioShot < 8 && StudioTime - Rest >= When[StudioShot])
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/ecor_%s_%d_%d.png"), *Take->Id.ToString(), StudioStep % 2, StudioShot), false, false);
		++StudioShot;
	}
}

void USutureBossEcorche::Judge(float Dt)
{
	ASutureEnemy* B = Boss();
	const float T = Now();
	const FSutureAction& Act = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();

	if (bBreak && B->IsAlive())
	{
		CutThreads(TEXT("he falls"));
		NextKneel = T + EcorKneelRest;
		HeartTaken = 0.f;
		UE_LOG(LogSuture, Display, TEXT("[ECORCHE] falls to his knees at %.0f/%.0f"), B->Health, B->MaxHealth);
		B->StartAction(ESutureActionType::GuardBreak, NAME_None, B->GetActorRotation().Yaw);
		MultiStruck(HeartAt(), 2);
	}
	else if (bSnap && B->IsAlive())
	{
		CutThreads(TEXT("the heart was struck"));
		B->StartAction(ESutureActionType::Stagger, NAME_None, (B->GetActorRotation().Yaw + 180.f));
	}
	bBreak = bSnap = false;

	if (bTurn && !bKneel && (Act.Type == ESutureActionType::None || Act.Type == ESutureActionType::Attack || Act.Type == ESutureActionType::Stagger))
	{
		bTurn = false;
		CutThreads(TEXT("the heart stops"));
		BeatFrom = T + EcorSilence;
		LastBeat = -1.f;
		B->Use(EcorTurn_);
		B->ForceNetUpdate();
		return;
	}
	if (!EcorStudio() && (Chain() || Heel(Dt))) return;

	// On his knees the heart is on the ground in front of him, however he got there. Then he rises slowly.
	if (Act.Type == ESutureActionType::GuardBreak) { bKneel = true; if (!Threads.IsEmpty()) CutThreads(TEXT("he falls")); OpenUntil = T + 1.f; }
	else if (bKneel && Act.Type == ESutureActionType::None) B->Use(EcorRise_);
	else if (bKneel && Act.Type == ESutureActionType::Attack && Act.Attack == EcorRise_) { if (B->GetActionElapsed() > 1.2f) { bKneel = false; OpenUntil = T; } else OpenUntil = T + 1.f; }
	else if (bKneel) bKneel = false;

	if (Act.Type == ESutureActionType::Attack && Row)
	{
		if (EcorShowsHeart(Act.Attack) && B->GetActionElapsed() > Row->Windup * 0.55f) OpenUntil = T + EcorAfterTime;
		if (Act.Attack == EcorTurn_ && B->GetActionElapsed() > 0.4f) OpenUntil = T + 1.2f;
		// A short showing at the end of the leap: the heart hits the ground with him.
		if (Act.Attack == EcorLeap_ && B->GetActionElapsed() > Row->Windup) OpenUntil = FMath::Max(OpenUntil, T + 0.7f);
	}
	const bool bWant = B->IsAlive() && Act.Type != ESutureActionType::Taunt && T < OpenUntil;
	if (bWant != bOpen)
	{
		bOpen = bWant;
		HeartTaken = 0.f;
		if (EcorTalks()) UE_LOG(LogSuture, Display, TEXT("[ECORCHE] heart %s"), bOpen ? TEXT("shown") : TEXT("hidden"));
		B->ForceNetUpdate();
	}
	if (bOpen) LastOpen = T;
}

void USutureBossEcorche::Report(const TCHAR* Why)
{
	if (bReported || Sums[0].Hits + Sums[1].Hits + Sums[2].Hits == 0) return;
	bReported = true;
	auto Mean = [](const FSum& S) { return S.Raw > 0.f ? S.Done / S.Raw : 0.f; };
	UE_LOG(LogSuture, Display, TEXT("[ECORCHE] fight over (%s): hidden %d blows %.0f done x%.2f | heart %d blows %.0f done x%.2f | behind %d blows %.0f done x%.2f | life stolen %.0f = %.1f%% of %.0f"), Why,
		Sums[0].Hits, Sums[0].Done, Mean(Sums[0]), Sums[1].Hits, Sums[1].Done, Mean(Sums[1]), Sums[2].Hits, Sums[2].Done, Mean(Sums[2]), Healed, 100.f * Healed / FMath::Max(1.f, Boss() ? Boss()->MaxHealth : 1.f), Boss() ? Boss()->MaxHealth : 0.f);
}

// --- Every machine ----------------------------------------------------------------------------

void USutureBossEcorche::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	if (B->HasAuthority())
	{
		if (!B->IsAlive()) { Threads.Reset(); Rings.Reset(); Waves.Reset(); LeapAt = FVector::ZeroVector; bOpen = bKneel = false; Report(TEXT("dead")); }
		else if (!B->bDormant)
		{
			Judge(Dt);
			Drain();
			if (EcorStudio()) Studio(Dt);
			if (B->IsAlive()) { Leap(); Pulse(0.f, Now()); SpreadRings(); }
		}
	}
	// The heart is pressed on the chest by the pose of the guard, unless it is shown.
	B->bBlocking = B->IsAlive() && !B->bDormant && !bOpen;
	if (FApp::CanEverRender()) Show(Dt);
}

void USutureBossEcorche::OnRep_Rings()
{
	if (!FApp::CanEverRender()) return;
	for (const FEcorRing& R : Rings)
	{
		if (int8(R.Id - ShownRing) <= 0) continue;
		ShownRing = R.Id;
		const float Late = FMath::Clamp(Now() - R.Since, 0.f, 0.4f), Life = R.Reach / EcorRingSpeed - Late, Big = R.Reach / 100.f, Small = FMath::Max(0.3f, Late * EcorRingSpeed / 100.f);
		if (Life <= 0.05f) continue;
		const bool bLong = R.Scale > 0.7f;
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, FVector(R.At) + FVector(0, 0, 8)))
		{
			// Three strands at the height of the knee, so that the front is easy to read.
			for (int32 i = 0; i < 3; ++i) Fx->Shape({ .At = FVector(0, 0, 14.f + i * 22.f), .Turn = FRotator(0, i % 2 ? 200 : -200, 0), .Size0 = FVector(Small, Small, 0.5f), .Size1 = FVector(Big, Big, 0.5f), .Ease = 1.f, .Life = Life, .Out = 0.85f, .Erode1 = 0.25f, .Power = bLong ? 9.f : 6.f, .TileU = 16.f, .Color = i == 1 ? EcorGold : EcorRed, .Core = EcorEmber });
			Fx->Glow(EcorRed, bLong ? 40.f : 18.f, 900.f, 0.5f);
		}
	}
}

void USutureBossEcorche::OnRep_Leap()
{
	if (LeapAt.IsZero()) return;
	USutureFxLib::Sound(this, "Ecorche_Leap", Boss()->GetActorLocation(), 1.f);
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, FVector(LeapAt) + FVector(0, 0, 10)))
		Fx->Mark({ .Frame = SutureSigil::Thorns, .Radius = 380.f, .Life = EcorLeapTime + 0.1f, .Reveal = 0.5f, .Out = 0.85f, .Turn = 60.f, .Power = 6.f, .Color = EcorRed, .Core = EcorEmber });
}

void USutureBossEcorche::MultiStruck_Implementation(FVector_NetQuantize At, uint8 Kind)
{
	if (Kind == 0) { USutureFxLib::Sound(this, "Ecorche_Bone", At, 0.8f); return; }
	USutureFxLib::Sound(this, Kind == 2 ? FName("Ecorche_Break") : FName("Ecorche_Heart"), At, 1.f);
	Flash = 1.f;
	if (!USutureFxLib::CanShow(this)) return;
	// The heart bleeds light: a flash, then drops that fall like molten gold.
	const FVector P(At);
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Star, .Count = 1, .At = P, .Life0 = 0.16f, .Life1 = 0.2f, .Size0 = Kind == 2 ? 520.f : 300.f, .Size1 = 40.f, .Color = EcorEmber });
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Splat, .Count = Kind == 2 ? 46 : 20, .At = P, .Speed0 = 120.f, .Speed1 = 520.f, .Up = 260.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 26.f, .Size1 = 6.f, .Gravity = 900.f, .Floor = float(Boss()->GetActorLocation().Z - Boss()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + 4.f, .Color = EcorRed, .End = EcorGold });
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 18, .At = P, .Speed0 = 300.f, .Speed1 = 1000.f, .Life0 = 0.2f, .Life1 = 0.45f, .Size0 = 10.f, .Size1 = 2.f, .Gravity = 700.f, .Stretch = 0.035f, .Color = EcorGold });
	if (Kind == 2) USutureFxLib::Shake(this, P, 0.7f, 1500.f);
}

void USutureBossEcorche::MultiYank_Implementation(ASutureCharacter* Who)
{
	if (!Who) return;
	USutureFxLib::Sound(this, "Ecorche_Snap", Who->GetActorLocation(), 0.8f);
	const FVector Hand = Boss()->GetMesh()->GetSocketLocation("hand_r"), To = Who->GetAimLocation();
	for (int32 i = 0; i < 4; ++i) DrawThread(Hand, To, 6.f, i % 2 ? EcorGold : EcorRed, 3.f - i * 0.5f);
	USutureFxLib::Beam(this, Hand, To, EcorRed, 4.f, 0.35f);
}

void USutureBossEcorche::DrawThread(const FVector& A, const FVector& B, float Sag, const FLinearColor& Color, float Width) const
{
	FVector Last = A;
	const int32 Parts = 7;
	const float T = GetWorld()->GetTimeSeconds();
	for (int32 i = 1; i <= Parts; ++i)
	{
		const float X = float(i) / Parts, Bow = FMath::Sin(X * PI);
		const FVector Next = FMath::Lerp(A, B, X) + FVector(FMath::Sin(T * 23.f + X * 9.f), FMath::Cos(T * 19.f + X * 7.f), 0) * Bow * 5.f - FVector(0, 0, Sag * Bow);
		USutureFxLib::Beam(this, Last, Next, Color, Width, 0.05f);
		Last = Next;
	}
}

void USutureBossEcorche::ShowThreads(float Dt)
{
	ASutureEnemy* B = Boss();
	// A thread that disappeared since the last frame snaps where it was.
	for (const auto& Old : ShownThreads)
	{
		ASutureCharacter* P = Old.Key.Get();
		if (!P || Threads.ContainsByPredicate([P](const FEcorThread& T) { return T.Who == P; })) continue;
		USutureFxLib::Sound(this, "Ecorche_Snap", P->GetActorLocation(), 1.f);
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 14, .At = FMath::Lerp(P->GetAimLocation(), HeartAt(), 0.3f), .Speed0 = 100.f, .Speed1 = 600.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 600.f, .Stretch = 0.03f, .Color = EcorGold });
	}
	ShownThreads.Reset();
	const float T = Now();
	for (const FEcorThread& H : Threads)
	{
		if (!H.Who) continue;
		ShownThreads.Add({ H.Who.Get(), H.bHeld });
		const FVector From = HeartAt(), To = H.Who->GetAimLocation();
		const float Way = H.bHeld ? 1.f : FMath::Clamp((T - H.Since) / EcorLatchTime, 0.05f, 1.f);
		// The closer to its limit, the tighter and the paler: the player sees when it will give way.
		const float Pull = FMath::Clamp(FVector::Dist2D(To, B->GetActorLocation()) / FMath::Max(1.f, H.Limit), 0.f, 1.f);
		const FLinearColor Color = FMath::Lerp(EcorRed, FLinearColor(1.f, 0.85f, 0.7f), FMath::Pow(Pull, 4.f));
		DrawThread(From, FMath::Lerp(From, To, Way), 60.f * (1.f - Pull) * Way, Color, H.bHeld ? 2.6f : 1.4f);
		DrawThread(From, FMath::Lerp(From, To, Way), 40.f * (1.f - Pull) * Way, EcorGold, 0.9f);
		if (!H.bHeld || FMath::FRand() > Dt * 26.f) continue;
		// Life runs along the thread towards the heart.
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 1, .At = To, .Dir = From - To, .Cone = 2.f, .Speed0 = 900.f, .Speed1 = 1100.f, .Life0 = float(FVector::Dist(From, To)) / 1000.f, .Life1 = float(FVector::Dist(From, To)) / 990.f, .Size0 = 30.f, .Size1 = 18.f, .Color = EcorEmber });
	}
}

void USutureBossEcorche::ShowHarpoon()
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Act = B->GetLocalAction();
	const bool bThrow = Act.Type == ESutureActionType::Attack && Act.Attack == EcorHarpoon_ && B->GetAttackRow() && B->GetActionElapsed() >= B->GetAttackRow()->Windup;
	if (bThrow && !Harpoon.IsValid())
	{
		for (TActorIterator<ASutureProjectile> It(GetWorld()); It; ++It)
		{
			if (It->GetOwner() != B && It->GetInstigator() != B) continue;
			if (It->ActorHasTag("EcorSeen")) continue;
			It->Tags.Add("EcorSeen");
			Harpoon = *It;
			// The needle itself flies; the usual body of a projectile would spin around the wrong axis.
			if (UStaticMeshComponent* Old = It->FindComponentByClass<UStaticMeshComponent>()) Old->SetVisibility(false);
			UStaticMeshComponent* Needle = NewObject<UStaticMeshComponent>(*It);
			Needle->SetupAttachment(It->GetRootComponent());
			Needle->SetStaticMesh(B->WeaponMesh->GetStaticMesh());
			Needle->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Needle->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
			Needle->SetRelativeScale3D(FVector(B->GetMesh()->GetRelativeScale3D().X));
			Needle->RegisterComponent();
			break;
		}
	}
	// The hand is empty until the thread has brought the needle back.
	const bool bAway = bThrow && B->GetActionElapsed() < B->GetAttackRow()->Windup + 0.65f;
	if (B->WeaponMesh->IsVisible() == bAway) B->WeaponMesh->SetVisibility(!bAway);
	if (Harpoon.IsValid()) DrawThread(B->GetMesh()->GetSocketLocation("hand_r"), Harpoon->GetActorLocation(), 14.f, EcorRed, 2.2f);
}

void USutureBossEcorche::Show(float Dt)
{
	ASutureEnemy* B = Boss();
	const float T = Now();
	const FSutureAction& Act = B->GetLocalAction();
	const bool bEnter = Act.Type == ESutureActionType::Taunt;
	const float Entrance = bEnter ? FMath::Clamp(B->GetActionElapsed() / FMath::Max(0.1f, B->GetEntranceLength()), 0.f, 1.f) : 1.f;
	// The heart is still inside the chest while he waits and at the beginning of the entrance.
	const bool bInside = B->bDormant || (bEnter && Entrance < 0.40f);
	if (B->OffhandMesh->IsVisible() == bInside && B->GetMesh()->IsVisible()) B->OffhandMesh->SetVisibility(!bInside);

	const float Every = B->bDormant ? 3.2f : BeatEvery;
	const float Phase = (T - (B->bDormant ? 0.f : BeatFrom)) / FMath::Max(0.2f, Every);
	const float X = FMath::Frac(Phase), Beat = B->IsAlive() && Phase >= 0.f ? EcorThump(X) : 0.f;
	if (Phase >= 1.f && LastSeen >= 0.f && FMath::FloorToFloat(Phase) > LastSeen && B->IsAlive() && !bEnter)
	{
		USutureFxLib::Sound(this, "Ecorche_Beat", B->GetActorLocation(), bOpen ? 1.f : B->bDormant ? 0.35f : 0.5f, B->GetPhase() > 1 ? 1.12f : 1.f);
		if (bOpen && B->GetPhase() > 1) USutureFxLib::Shake(this, B->GetActorLocation(), 0.18f, 1200.f);
	}
	LastSeen = FMath::FloorToFloat(Phase);

	Flash = FMath::Max(0.f, Flash - Dt * 3.5f);
	const float Size = 1.f + Beat * (bOpen ? 0.20f : 0.10f) + Flash * 0.15f;
	B->OffhandMesh->SetRelativeScale3D(FVector(Size));
	// The mesh has its origin at the wrist: the move keeps the middle of the heart in place while it swells.
	if (const UStaticMesh* Heart = B->OffhandMesh->GetStaticMesh()) B->OffhandMesh->SetRelativeLocation(Heart->GetBounds().Origin * (1.f - Size));
	const float Life = B->IsAlive() ? 1.f : 0.f;
	if (HeartLight)
	{
		// Before a ring leaves, the heart swells and glares: the warning of phase 2.
		const float Soon = B->GetPhase() > 1 && bOpen ? FMath::Square(FMath::Clamp((X - 0.6f) / 0.4f, 0.f, 1.f)) : 0.f;
		HeartLight->SetWorldLocation(HeartAt());
		HeartLight->SetIntensity(bInside ? 0.f : Life * ((bOpen ? 26.f : 5.f) + Beat * (bOpen ? 34.f : 6.f) + Soon * 40.f + Flash * 160.f) * USutureFxLib::Glare);
	}
	if (ChestLight) ChestLight->SetIntensity(Life * ((bInside ? 9.f : 2.5f) + Beat * (bInside ? 14.f : 2.f)) * USutureFxLib::Glare);

	if (Act.Type == ESutureActionType::Attack && Act.Attack == EcorHeel_ && Act.Serial != HeelSeen && B->GetAttackRow())
	{
		HeelSeen = Act.Serial;
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Ground(B->GetActorLocation() - B->GetActorForwardVector() * EcorHeelBack) + FVector(0, 0, 10)))
			Fx->Mark({ .Frame = SutureSigil::Thorns, .Radius = EcorHeelSize, .Life = B->GetAttackRow()->Windup + 0.1f, .Reveal = 0.5f, .Out = 0.85f, .Turn = 60.f, .Power = 6.f, .Color = EcorRed, .Core = EcorEmber });
	}
	ShowThreads(Dt);
	ShowHarpoon();
	if (!B->IsAlive() || !USutureFxLib::CanShow(this)) return;
	if (bOpen && T > NextDrop)
	{
		// The shown heart loses light all the time: this is the sign to strike.
		NextDrop = T + 0.09f;
		const float Floor = float(B->GetActorLocation().Z - B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()) + 4.f;
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 2, .At = HeartAt(), .Box = FVector(9), .Speed0 = 5.f, .Speed1 = 45.f, .Life0 = 0.7f, .Life1 = 1.2f, .Size0 = 15.f, .Size1 = 4.f, .Gravity = 420.f, .Floor = Floor, .Color = EcorEmber });
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 1, .At = HeartAt(), .Box = FVector(6), .Dir = FVector::UpVector, .Cone = 60.f, .Speed0 = 60.f, .Speed1 = 190.f, .Life0 = 0.35f, .Life1 = 0.7f, .Size0 = 6.f, .Size1 = 1.f, .Stretch = 0.05f, .Color = EcorGold });
	}
}

const FBossShow* USutureBossEcorche::GetShow() const
{
	// Face under the shroud, then the hand that leaves the chest, then the whole body under the raised heart.
	static const FBossShow S = { "Ecorche", NAME_None, 0.70f, "Ecorche_First", 1.5f, 1.1f, {
		{ 0.34f, FVector(1.10f, 0.30f, 0.16f), FVector(0.78f, 0.16f, 0.24f), 42, 36, 1.f, 1.f },
		{ 0.62f, FVector(0.95f, -0.75f, 0.42f), FVector(1.20f, -0.50f, 0.34f), 44, 46, 0.80f, 0.95f },
		{ 1.00f, FVector(1.45f, -0.20f, 0.08f), FVector(2.20f, 0.30f, 0.20f), 54, 56, 1.05f, 0.95f } } };
	return &S;
}
