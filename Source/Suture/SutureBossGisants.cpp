#include "SutureBossGisants.h"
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
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/Paths.h"
#include "Net/UnrealNetwork.h"
#include "UnrealClient.h"

using Lib = USutureFxLib;
namespace Sp = SutureSprite;

namespace
{
	const FName King = "GisantRoi", Queen = "GisantReine";
	const FName Prayer = "Gire_5", KneelRoi = "Giro_K", KneelReine = "Gire_K", Crack = "Giro_F", Stele = "Gire_S", Bond = "Gire_6", BondBurn = "Gire_T";
	const FLinearColor Cold(0.42f, 0.72f, 1.f), Warm(1.f, 0.72f, 0.26f), Dust(0.34f, 0.32f, 0.28f);
	/** Between the two bodies, from middle to middle. */
	constexpr float Apart = 150.f;
	/** The queen keeps between these two distances from her target. */
	constexpr float TooNear = 430.f, FarEnough = 950.f;
	/** Smallest time between a blow of one and a blow of the other on the same player. */
	constexpr float Beat = 0.6f;
	/** Health that the survivor takes back, share of its full health. */
	constexpr float Inherited = 0.35f;
	/** Health that the prayer gives back to the king. */
	constexpr float Prayed = 0.08f;

	/** Shards and dust of broken stone. */
	void Rubble(const UObject* W, const FVector& At, float Box, int32 Count, float Speed, float Floor)
	{
		Lib::Emit(W, { .Frame = Sp::Rock, .Count = Count, .At = At, .Box = FVector(Box), .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Up = Speed * 0.7f, .Life0 = 0.6f, .Life1 = 1.3f, .Size0 = 17.f, .Size1 = 9.f, .Gravity = 980.f, .Spin = 420.f, .White = 0.f, .Floor = Floor, .Color = Dust, .bSmoke = true });
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = Count / 2, .At = At, .Box = FVector(Box), .Speed0 = 20.f, .Speed1 = Speed * 0.35f, .Life0 = 0.7f, .Life1 = 1.7f, .Size0 = 60.f, .Size1 = 170.f, .Drag = 2.2f, .Spin = 30.f, .Alpha = 0.32f, .White = 0.f, .Color = Dust, .bSmoke = true });
	}

	/** When the blow of an attack can hurt, from its start. */
	void Window(FName Id, const FSutureAttackRow& R, float& From, float& To)
	{
		From = R.Windup;
		To = R.Windup + R.Active + (R.Type == ESutureAttackType::Area ? R.Duration : 0.f);
		if (Id == "Giro_3") To += 1.1f;
		else if (Id == "Gire_1") { From += 0.7f; To += 2.4f; }
		else if (Id == "Gire_2") { From += 0.7f; To += 1.4f; }
		else if (R.Type == ESutureAttackType::Projectile) To += 0.6f;
	}
}

// --- Tombstone -------------------------------------------------------------------------------

ASutureGisantStele::ASutureGisantStele()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetVisibility(false);
	InitialLifeSpan = 6.f;
}

void ASutureGisantStele::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureGisantStele, AttackId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureGisantStele, Delay, COND_InitialOnly);
}

void ASutureGisantStele::Place(ASutureEnemy* From, const FVector& At, float Yaw, FName Attack, float InDelay)
{
	const FTransform Where(FRotator(0.f, Yaw, 0.f), Lib::Ground(From, At));
	ASutureGisantStele* S = From->GetWorld()->SpawnActorDeferred<ASutureGisantStele>(StaticClass(), Where, From, From, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	S->AttackId = Attack;
	S->Delay = InDelay;
	S->FinishSpawning(Where);
}

void ASutureGisantStele::Tick(float Dt)
{
	Super::Tick(Dt);
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AttackId);
	if (!Row) return;
	const FVector At = GetActorLocation();
	if (!bWarned)
	{
		bWarned = true;
		if (FApp::CanEverRender()) Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_GisantStele.SM_GisantStele"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		if (Lib::CanShow(this))
		{
			Lib::Burst(this, ESutureFx::Telegraph, At + FVector(0, 0, 12), Row->Color, Row->Radius / 100.f, FRotator::ZeroRotator, Delay);
			Lib::Emit(this, { .Frame = Sp::SmokeB, .Count = 9, .At = At, .Box = FVector(60, 60, 6), .Up = 90.f, .Life0 = 0.5f, .Life1 = 0.9f, .Size0 = 25.f, .Size1 = 80.f, .Alpha = 0.3f, .White = 0.f, .Over = Delay * 0.8f, .Color = Dust, .bSmoke = true });
		}
	}
	Age += Dt;
	const float High = 265.f, Rise = 0.16f, Stay = 1.7f, T = Age - Delay;
	if (T < 0.f) return;
	if (!bUp)
	{
		bUp = true;
		Mesh->SetVisibility(true);
		Lib::Sound(this, "Gisant_Stele", At, 0.8f, FMath::FRandRange(0.92f, 1.08f));
		if (Lib::CanShow(this))
		{
			Rubble(this, At + FVector(0, 0, 25), 45.f, 16, 620.f, At.Z);
			Lib::Shake(this, At, 0.35f, 900.f);
		}
		ASutureEnemy* From = Cast<ASutureEnemy>(GetOwner());
		if (HasAuthority() && From) if (const USutureBossLogic* L = From->GetLogic()) L->HurtCircle(At, Row->Radius, AttackId);
	}
	// It leaps out, leans a little, then goes to pieces.
	const float Up = FMath::Min(1.f, T / Rise);
	Mesh->SetRelativeLocation(FVector(0, 0, -High * FMath::Square(1.f - Up)));
	Mesh->SetRelativeRotation(FRotator(5.f * FMath::Sin(T * 34.f) * FMath::Exp(-T * 9.f) - 4.f * Up, 0.f, 3.f * Up));
	if (T > Rise + Stay && !bBroken)
	{
		bBroken = true;
		Mesh->SetVisibility(false);
		Lib::Sound(this, "Gisant_Break", At, 0.45f, FMath::FRandRange(1.05f, 1.25f));
		if (Lib::CanShow(this)) for (int32 i = 0; i < 3; ++i) Rubble(this, At + FVector(0, 0, 45.f + i * 70.f), 38.f, 12, 190.f, At.Z);
		if (HasAuthority()) SetLifeSpan(0.6f);
	}
}

// --- The couple ------------------------------------------------------------------------------

void USutureBossGisants::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossGisants, Mate);
	DOREPLIFETIME(USutureBossGisants, bHeir);
}

bool USutureBossGisants::IsQueen() const { return Boss() && Boss()->EnemyId == Queen; }
USutureBossGisants* USutureBossGisants::MateLogic() const { return Mate ? Cast<USutureBossGisants>(Mate->GetLogic()) : nullptr; }
bool USutureBossGisants::MateLives() const { return IsValid(Mate) && Mate->IsAlive(); }

ASutureArena* USutureBossGisants::Lair() const
{
	// The owner of a living enemy is its controller, so the arena is found by its place.
	ASutureArena* Best = nullptr;
	float Near = FMath::Square(3000.f);
	if (Boss()) for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It)
	{
		const float D = FVector::DistSquared2D(It->GetActorLocation(), Boss()->GetActorLocation());
		if (It->BossId == King && D < Near) { Near = D; Best = *It; }
	}
	return Best;
}

void USutureBossGisants::OnSetup()
{
	ASutureEnemy* B = Boss();
	UE_LOG(LogSuture, Display, TEXT("[GISANTS] Setup of %s, arena %s"), B ? *B->EnemyId.ToString() : TEXT("?"), Lair() ? TEXT("yes") : TEXT("no"));
	// Pictures of one body, without an arena, show it alone.
	if (!B || !B->HasAuthority() || B->EnemyId != King || !Lair()) return;
	bLeads = true;
	const FVector Middle = B->GetActorLocation(), Left = -B->GetActorRightVector();
	B->SetActorLocation(Middle - Left * Apart * 0.5f);
	B->Home = B->GetActorLocation();
	Mate = ASutureEnemy::Spawn(GetWorld(), Queen, FTransform(B->GetActorRotation(), Middle + Left * Apart * 0.5f), Lair());
	UE_LOG(LogSuture, Display, TEXT("[GISANTS] The queen lies beside him: %s"), Mate ? TEXT("yes") : TEXT("no"));
	if (!Mate) return;
	Mate->bDormant = true;
	if (USutureBossGisants* L = MateLogic()) L->Mate = B;
}

void USutureBossGisants::EndPlay(const EEndPlayReason::Type Reason)
{
	ASutureEnemy* B = Boss();
	if (Reason == EEndPlayReason::Destroyed && B && B->HasAuthority())
	{
		Laters.Reset();
		for (TActorIterator<ASutureArea> It(GetWorld()); It; ++It) if (It->GetOwner() == B) It->Destroy();
		for (TActorIterator<ASutureGisantStele> It(GetWorld()); It; ++It) if (It->GetOwner() == B) It->Destroy();
		if (bLeads && IsValid(Mate) && !Mate->IsActorBeingDestroyed())
		{
			bLeads = false;
			Mate->Destroy();
		}
	}
	if (Halo) Halo->DestroyComponent();
	Halo = nullptr;
	Super::EndPlay(Reason);
}

void USutureBossGisants::OnFight()
{
	if (!bLeads || !MateLives()) return;
	Mate->EntrancePace = Boss()->EntrancePace;
	if (ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>())
	{
		GS->SecondBoss = Mate;
		// Tests of the two deaths also follow the quest.
		if (FString(FCommandLine::Get()).Contains(TEXT("SutureGisantsFirst=")) && GS->QuestStage("Gisants") == ESutureQuestStage::None)
		{
			FSutureQuestState Q;
			Q.Id = "Gisants";
			Q.Stage = ESutureQuestStage::Active;
			GS->Quests.Add(Q);
		}
	}
	Mate->ApplyScaling();
	Mate->ForceTarget(Target());
	UE_LOG(LogSuture, Display, TEXT("[GISANTS] The queen enters with the king: %.0f health"), Mate->MaxHealth);
}

bool USutureBossGisants::EndsFight() const
{
	if (!MateLives()) return true;
	// Asked once, at the moment of the death and before the arena looks at its boss: the arena must never see a dead one.
	const_cast<USutureBossGisants*>(this)->PassOn();
	return false;
}

void USutureBossGisants::PassOn()
{
	USutureBossGisants* Other = MateLogic();
	if (!Other) return;
	if (ASutureArena* A = Lair())
	{
		A->Boss = Mate;
		// The game finds the quest of the last one through its owner, which the controller had replaced by itself.
		Mate->SetOwner(A);
	}
	if (ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>())
	{
		GS->ActiveBoss = Mate;
		GS->SecondBoss = nullptr;
	}
	bLeads = false;
	Laters.Reset();
	Other->bLeads = true;
	Other->bHeir = true;
	Other->bRetreat = false;
	Other->Laters.Reset();
	Mate->Use(Other->IsQueen() ? KneelReine : KneelRoi);
	UE_LOG(LogSuture, Display, TEXT("[GISANTS] %s dies first, %s kneels with %.0f/%.0f"), *Boss()->EnemyId.ToString(), *Mate->EnemyId.ToString(), Mate->Health, Mate->MaxHealth);
}

void USutureBossGisants::OnPhase(int32 Phase)
{
	ASutureEnemy* B = Boss();
	if (Phase < 2 || !B || !FApp::CanEverRender() || Halo) return;
	// The survivor carries the light of the other one.
	Halo = NewObject<UPointLightComponent>(B);
	Halo->SetupAttachment(B->GetMesh(), "spine_05");
	Halo->SetIntensityUnits(ELightUnits::Candelas);
	Halo->SetIntensity(0.f);
	Halo->SetLightColor(IsQueen() ? Warm : Cold);
	Halo->SetAttenuationRadius(900.f);
	Halo->SetCastShadows(false);
	Halo->RegisterComponent();
}

float USutureBossGisants::SpeedScale() const
{
	if (!IsQueen()) return 1.f;
	if (bRetreat) return 1.9f;
	const ASutureCharacter* T = Target();
	// Alone she comes forward; with him she drifts at a distance.
	if (bHeir || !T) return 1.f;
	return FVector::Dist2D(T->GetActorLocation(), Boss()->GetActorLocation()) < FarEnough ? 0.3f : 1.f;
}

float USutureBossGisants::PauseScale() const
{
	if (bHeir || !MateLives()) return 1.f;
	// Two bosses against one player leave more time between their blows.
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	return GS && GS->PartySize <= 1 ? 1.75f : 1.25f;
}

bool USutureBossGisants::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	if (Attack == Prayer && (bHeir || IsQueen() == false || !MateLives() || Mate->Health > Mate->MaxHealth * 0.75f)) return false;
	if (Attack == LastAttack && Repeats >= 2) return false;
	if (Attack == Bond && (!MateLives() || Clock() < BondUntil + 6.f || FVector::Dist2D(Mate->GetActorLocation(), Boss()->GetActorLocation()) < 520.f)) return false;
	if (!MateLives() || Attack == Prayer || Attack == Bond) return true;
	// The shared rhythm: their blows never fall on one player at the same instant.
	const FSutureAttackRow* Other = Mate->GetLocalAction().Type == ESutureActionType::Attack ? Mate->GetAttackRow() : nullptr;
	const USutureBossGisants* L = MateLogic();
	if (Other && Mate->GetLocalAction().Attack != Prayer && Mate->GetTarget() == Target())
	{
		float A0, A1, B0, B1;
		Window(Attack, Row, A0, A1);
		Window(Mate->GetLocalAction().Attack, *Other, B0, B1);
		const float Past = Mate->GetActionElapsed();
		if (A0 < B1 - Past + Beat && A1 > B0 - Past - Beat) return false;
	}
	if (L) for (const FLater& W : L->Laters)
	{
		const float In = W.At - Clock() + 0.8f;
		float A0, A1;
		Window(Attack, Row, A0, A1);
		if (W.Who == Target() && In > A0 - Beat && In < A1 + Beat) return false;
	}
	return true;
}

void USutureBossGisants::Circle(const FVector& At, FName Attack, float Delay) const
{
	ASutureEnemy* B = Boss();
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(Attack);
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!Row || !GS) return;
	const float Force = GS->Difficulty.EnemyDamage * (1.f + GS->Difficulty.DamagePerPlayer * FMath::Max(0, GS->PartySize - 1));
	ASutureArea::Place(B, At, Attack, *Row, B->Power * Row->Damage * Force, Delay);
}

void USutureBossGisants::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Attack;
	const FVector At = B->GetActorLocation(), Feet = At - FVector(0, 0, B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const bool bServer = B->HasAuthority();
	ASutureCharacter* T = Target();
	if (Id == "Giro_3")
	{
		// The sword stays in the ground and the crack runs on.
		const FVector Dir = B->GetActorForwardVector();
		Lib::Sound(this, "Gisant_Break", At, 1.f);
		if (Lib::CanShow(this)) { Rubble(this, Feet + Dir * 300.f, 60.f, 26, 700.f, Feet.Z); Lib::Shake(this, At, 0.9f); }
		if (bServer) for (int32 i = 0; i < 6; ++i) Circle(At + Dir * (470.f + i * 210.f), Crack, i * 0.13f);
	}
	else if (Id == "Gire_1" && bServer)
	{
		// Each circle opens under the feet of a player: whoever keeps walking leaves them behind.
		const TArray<ASutureCharacter*> All = PlayersNear(At, 3000.f);
		const int32 Count = bHeir ? 6 : 4;
		for (int32 i = 0; i < Count && !All.IsEmpty(); ++i)
		{
			ASutureCharacter* Who = i % 2 == 0 && T ? T : All[(i / 2) % All.Num()];
			Laters.Add({ Clock() + i * 0.55f, "Gire_C", FVector::ZeroVector, 0.f, true, Who });
		}
	}
	else if (Id == "Gire_2" && bServer && T)
	{
		// Rows of tombstones that run from her towards the player and past him.
		const FVector To = (T->GetActorLocation() - At).GetSafeNormal2D();
		const float Far = FMath::Clamp(FVector::Dist2D(T->GetActorLocation(), At), 350.f, 1500.f);
		for (int32 r = bHeir || B->GetPhase() > 1 ? -1 : 0; r <= (bHeir ? 1 : 0); ++r)
		{
			const FVector D = To.RotateAngleAxis(r * 24.f, FVector::UpVector);
			for (int32 i = 0; i < 5; ++i) ASutureGisantStele::Place(B, At + D * (Far - 330.f + i * 190.f), D.Rotation().Yaw, Stele, 0.75f + i * 0.13f);
		}
	}
	else if (Id == Bond)
	{
		BondUntil = Clock() + 5.5f;
		BondBurnt.Reset();
		Lib::Sound(this, "Gisant_Heir", At, 0.7f, 1.5f);
		if (bServer) UE_LOG(LogSuture, Display, TEXT("[GISANTS] The thread is drawn"));
	}
	else if (Id == "Giro_7")
	{
		Lib::Sound(this, "Gisant_Break", At, 0.8f, 0.8f);
		if (Lib::CanShow(this)) { Rubble(this, Feet, 150.f, 26, 420.f, Feet.Z); Lib::Shake(this, At, 0.7f); }
	}
	else if (Id == Prayer)
	{
		if (bServer && MateLives())
		{
			Mate->HealBy(Mate->MaxHealth * Prayed);
			Mate->MultiHitFx(Mate->GetActorLocation(), Warm, uint8(ESutureFx::Heal), 0.f);
			UE_LOG(LogSuture, Display, TEXT("[GISANTS] The prayer ends: king %.0f/%.0f"), Mate->Health, Mate->MaxHealth);
		}
	}
	else if (Id == KneelRoi || Id == KneelReine)
	{
		Lib::Sound(this, "Gisant_Heir", At, 1.f);
		if (Lib::CanShow(this))
		{
			Rubble(this, At, 50.f, 22, 520.f, Feet.Z);
			Lib::Shake(this, At, 0.9f);
		}
		if (!bServer) return;
		B->HealBy(B->MaxHealth * Inherited);
		B->Phase = 2;
		OnPhase(2);
		B->MultiHitFx(Feet + FVector(0, 0, 20), IsQueen() ? Warm : Cold, uint8(ESutureFx::Explosion), 0.f);
		UE_LOG(LogSuture, Display, TEXT("[PHASE] %s enters phase 2 with the powers of the other: %.0f/%.0f"), *B->EnemyId.ToString(), B->Health, B->MaxHealth);
	}
}

void USutureBossGisants::OnHit(FSutureHit& Hit)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Type == ESutureActionType::Attack ? B->GetLocalAction().Attack : NAME_None;
	// Tests: -SutureGisantsFirst=GisantRoi makes that one fall first.
	static const FString First = [] { FString S; FParse::Value(FCommandLine::Get(), TEXT("SutureGisantsFirst="), S); return S; }();
	if (!First.IsEmpty()) Hit.Damage *= bHeir || B->EnemyId == FName(First) ? 4.f : 0.05f;
	if ((Id == KneelRoi || Id == KneelReine) && B->GetPhase() < 2)
	{
		// The grief protects without making it useless to strike.
		Hit.Damage *= 0.3f;
		Hit.Poise = Hit.Knockback = 0.f;
	}
	else if (Id == Prayer && B->GetAttackRow() && B->GetActionElapsed() < B->GetAttackRow()->Windup)
	{
		Hit.Poise = 9999.f;
		UE_LOG(LogSuture, Display, TEXT("[GISANTS] The prayer is broken"));
	}
}

void USutureBossGisants::ChainTick()
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Act = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	const bool bNow = Act.Type == ESutureActionType::Attack && Row;
	if (bNow && !bWasAttacking)
	{
		Repeats = Act.Attack == LastAttack ? Repeats + 1 : 1;
		LastAttack = Act.Attack;
		bLink = FMath::FRand() < (bHeir ? 0.85f : 0.65f);
	}
	bWasAttacking = bNow;
	// Sweep, return, thrust: the third one waits a little, so that a player who dodges by habit dodges too soon.
	const FName Next = !bNow ? NAME_None : Act.Attack == "Giro_1" ? FName("Giro_2") : Act.Attack == "Giro_2" ? FName("Giro_6") : NAME_None;
	if (Next.IsNone() || !bLink || B->GetActionElapsed() < Row->Windup + Row->Recovery * 0.5f) return;
	const ASutureCharacter* T = Target();
	bLink = false;
	if (!T || !T->IsAlive() || FVector::Dist2D(T->GetActorLocation(), B->GetActorLocation()) > 760.f) return;
	const FSutureAttackRow* After = USutureData::Get(this)->Attack(Next);
	if (!After || !CanUse(Next, *After)) return;
	bLink = FMath::FRand() < (bHeir ? 0.8f : 0.55f);
	LastAttack = Next;
	Repeats = 1;
	B->StartAction(ESutureActionType::Attack, Next, B->GetActorRotation().Yaw);
}

void USutureBossGisants::BondEnds(FVector& A, FVector& B) const
{
	A = Boss()->GetActorLocation();
	B = Mate->GetActorLocation();
	// Close to the bodies the thread does not burn: a player who fights one of them is not punished for it.
	const FVector D = (B - A).GetSafeNormal2D() * FMath::Min(190.f, float(FVector::Dist2D(A, B)) * 0.45f);
	A += D;
	B -= D;
}

void USutureBossGisants::BondTick()
{
	const float Now = Clock();
	if (Now >= BondUntil || !MateLives()) return;
	FVector A, B;
	BondEnds(A, B);
	for (ASutureCharacter* P : PlayersNear((A + B) * 0.5f, FVector::Dist2D(A, B) * 0.5f + 80.f))
	{
		const FVector At = P->GetActorLocation(), On = FMath::ClosestPointOnSegment(At, FVector(A.X, A.Y, At.Z), FVector(B.X, B.Y, At.Z));
		float& Free = BondBurnt.FindOrAdd(P);
		if (Now < Free || FVector::Dist2D(On, At) > 62.f) continue;
		Free = Now + 1.1f;
		Hurt(P, BondBurn, 1.f);
	}
}

void USutureBossGisants::ServerTick(float Dt)
{
	ASutureEnemy* B = Boss();
	const float Now = Clock();
	if (!B->IsAlive() || B->bDormant) { bRetreat = false; Laters.Reset(); return; }
	// Skipping the presentation of the king also ends hers.
	if (IsQueen() && !bHeir && MateLives() && B->GetLocalAction().Type == ESutureActionType::Taunt && Mate->GetLocalAction().Type != ESutureActionType::Taunt) B->ClearAction();
	for (int32 i = Laters.Num() - 1; i >= 0; --i)
	{
		const FLater L = Laters[i];
		if (Now < L.At) continue;
		Laters.RemoveAt(i);
		if (L.bFollow && !(L.Who.IsValid() && L.Who->IsAlive())) continue;
		Circle(L.bFollow ? L.Who->GetActorLocation() : L.Where, L.Attack, 0.f);
	}
	ChainTick();
	BondTick();
	if (!IsQueen()) return;

	ASutureCharacter* T = Target();
	const bool bFree = T && T->IsAlive() && !B->IsBusy() && !B->bPassive;
	const float Gap = T ? FVector::Dist2D(T->GetActorLocation(), B->GetActorLocation()) : 0.f;
	if (!bRetreat && bFree && Now > RetreatAgain && Gap < (bHeir ? 260.f : TooNear))
	{
		bRetreat = true;
		RetreatUntil = Now + (bHeir ? 1.f : 2.f);
	}
	if (!bRetreat) return;
	if (!bFree || Now > RetreatUntil || Gap > FarEnough)
	{
		bRetreat = false;
		// Time to act before she can step back again: a player who follows her can always catch her.
		RetreatAgain = Now + (bHeir ? 6.f : 3.2f);
		return;
	}
	const FVector Away = (B->GetActorLocation() - T->GetActorLocation()).GetSafeNormal2D();
	FVector Go = Away;
	if (const ASutureArena* A = Lair())
	{
		// Along the wall instead of into it.
		const FVector In = A->GetActorLocation() - B->GetActorLocation();
		const float Edge = FMath::SmoothStep(A->Radius - 700.f, A->Radius - 200.f, float(In.Size2D()));
		const FVector Side = FVector(-Away.Y, Away.X, 0.f) * (FVector::DotProduct(FVector(-Away.Y, Away.X, 0.f), In) > 0.f ? 1.f : -1.f);
		Go = (Away * (1.f - Edge) + (Side + In.GetSafeNormal2D() * 0.5f) * Edge * 1.4f).GetSafeNormal2D();
	}
	B->SetActorRotation(FRotator(0.f, FMath::FixedTurn(B->GetActorRotation().Yaw, (-Away).Rotation().Yaw, 260.f * Dt), 0.f));
	B->AddMovementInput(Go);
}

void USutureBossGisants::ShowTick(float Dt)
{
	ASutureEnemy* B = Boss();
	const float Now = Clock();
	const FVector At = B->GetActorLocation();
	const FVector Feet = At - FVector(0, 0, B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
	const FSutureAction& Act = B->GetLocalAction();
	const FLinearColor Mine = IsQueen() ? Cold : Warm, Taken = IsQueen() ? Warm : Cold;
	const bool bMote = Now > NextMote;
	if (bMote) NextMote = Now + 0.09f;

	if (Act.Type == ESutureActionType::Taunt && !IsQueen())
	{
		// Dust while the stone moves, then the joined hands break.
		const float Done = B->GetActionElapsed() / FMath::Max(0.1f, B->GetEntranceLength());
		const FVector Hands = At - B->GetActorRightVector() * Apart * 0.5f + FVector(0, 0, -30.f);
		if (bMote && Done < 0.85f) Lib::Emit(this, { .Frame = Sp::SmokeB, .Count = 2, .At = Hands - FVector(0, 0, 60), .Box = FVector(150, 150, 20), .Up = 30.f, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 30.f, .Size1 = 95.f, .Alpha = 0.2f, .White = 0.f, .Color = Dust, .bSmoke = true });
		if (Now > NextGrind && Done < 0.75f)
		{
			NextGrind = Now + 2.2f;
			Lib::Sound(this, "Gisant_Rise", Hands, 0.8f, FMath::FRandRange(0.9f, 1.05f));
		}
		if (!bBroke && Done > 0.44f)
		{
			bBroke = true;
			Lib::Sound(this, "Gisant_Break", Hands, 1.f);
			Rubble(this, Hands, 22.f, 34, 560.f, Feet.Z);
			Lib::Emit(this, { .Frame = Sp::Streak, .Count = 40, .At = Hands, .Box = FVector(14), .Speed0 = 200.f, .Speed1 = 900.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 9.f, .Size1 = 2.f, .Gravity = 500.f, .Stretch = 0.03f, .Color = Warm });
		}
	}
	else if (B->bDormant) bBroke = false;

	if (Act.Type == ESutureActionType::Attack && Act.Attack == Prayer && bMote && MateLives() && B->GetAttackRow() && B->GetActionElapsed() < B->GetAttackRow()->Windup)
	{
		Lib::Beam(this, At + FVector(0, 0, 95), Mate->GetActorLocation() + FVector(0, 0, 40), Warm, 2.5f, 0.16f, 26.f);
		Lib::Emit(this, { .Frame = Sp::Feather, .Count = 3, .At = Mate->GetActorLocation(), .Box = FVector(70, 70, 110), .Up = 130.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 16.f, .Size1 = 4.f, .Color = Warm });
	}

	// The thread that joins them: thin while she calls it, then wide and burning.
	const bool bCalls = Act.Type == ESutureActionType::Attack && Act.Attack == Bond && Now >= BondUntil;
	if (MateLives() && bMote && (bCalls || Now < BondUntil))
	{
		FVector A, E;
		BondEnds(A, E);
		A.Z = E.Z = Feet.Z + 95.f;
		Lib::Beam(this, A, E, Cold, bCalls ? 2.f : 11.f, 0.13f, bCalls ? 8.f : 22.f);
		if (!bCalls)
		{
			Lib::Beam(this, A, E, Warm, 5.f, 0.13f, 40.f);
			for (int32 i = 0; i < 6; ++i) Lib::Emit(this, { .Frame = Sp::Glow, .Count = 2, .At = FMath::Lerp(A, E, FMath::FRand()), .Box = FVector(12), .Up = -60.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 14.f, .Size1 = 2.f, .Color = FMath::RandBool() ? Cold : Warm });
		}
	}

	if (bHeir && FlowUntil < 0.f)
	{
		FlowUntil = Now + 2.3f;
		Lib::Sound(this, "Gisant_Grief", At, 1.f);
	}
	if (bHeir && Now < FlowUntil && bMote && IsValid(Mate))
	{
		// The light leaves the dead one and runs to the survivor.
		const FVector From = Mate->GetMesh()->GetSocketLocation("spine_03"), To = B->GetMesh()->GetSocketLocation("spine_05");
		Lib::Emit(this, { .Frame = Sp::Streak, .Count = 16, .At = From, .Box = FVector(55, 55, 25), .Up = 210.f, .Life0 = 0.7f, .Life1 = 1.25f, .Size0 = 20.f, .Size1 = 6.f, .Drag = 0.8f, .Stretch = 0.035f, .Pull = 1900.f, .PullAt = To, .Color = Taken });
		Lib::Beam(this, From, To, Taken, 3.f, 0.14f, 34.f);
	}
	if (Halo)
	{
		Halo->SetIntensity(FMath::FInterpTo(Halo->Intensity, (B->IsAlive() ? 55.f : 0.f) * Lib::Glare * (1.f + 0.2f * FMath::PerlinNoise1D(Now * 2.f)), Dt, 2.f));
		// The gold and the cold light leave the seams of the stone.
		if (bMote && B->IsAlive()) Lib::Emit(this, { .Frame = Sp::Glow, .Count = 2, .At = B->GetMesh()->GetSocketLocation("spine_04"), .Box = FVector(42, 42, 75), .Up = 85.f, .Life0 = 0.5f, .Life1 = 1.2f, .Size0 = 9.f, .Size1 = 2.f, .Drag = 0.5f, .Color = FMath::FRand() < 0.6f ? Taken : Mine });
	}
}

bool USutureBossGisants::SheetTick(float Dt)
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("SutureGisantsSheet"));
	if (!bOn || !Lair() || !Boss()->HasAuthority()) return false;
	Boss()->bPassive = true;
	if (IsQueen() || !MateLives()) return true;
	static TWeakObjectPtr<ACameraActor> Eye;
	static TArray<TPair<ASutureEnemy*, FName>> Todo;
	static int32 Which = 0, Shot = 0;
	static float Age = 0.f, Since = -1.5f;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if ((Age += Dt) < 10.f || !PC || !PC->GetPawn()) return true;
	const FVector Stage = Lair()->GetActorLocation();
	if (!Eye.IsValid())
	{
		Eye = GetWorld()->SpawnActor<ACameraActor>();
		Eye->GetCameraComponent()->bConstrainAspectRatio = false;
		Eye->GetCameraComponent()->SetFieldOfView(42.f);
		for (ASutureEnemy* E : { Boss(), ToRawPtr(Mate) })
		{
			for (const FName Id : E->GetRow()->Attacks) Todo.Add({ E, Id });
			if (E == Boss()) Todo.Append({ { E, "Giro_2" }, { E, "Giro_6" } });
			Todo.Add({ E, E == Boss() ? KneelRoi : KneelReine });
			E->bDormant = false;
		}
	}
	if (Which >= Todo.Num()) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return true; }
	ASutureEnemy* E = Todo[Which].Key;
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Todo[Which].Value);
	PC->GetPawn()->SetActorHiddenInGame(true);
	PC->GetPawn()->SetActorLocation(Stage + FVector(-2700, 0, 150), false, nullptr, ETeleportType::TeleportPhysics);
	PC->SetViewTarget(Eye.Get());
	const bool bStart = Since < 0.f && Since + Dt >= 0.f;
	if (Since < 0.f)
	{
		// Each in turn alone on the stage.
		E->SetActorLocationAndRotation(FVector(Stage.X, Stage.Y, E->GetActorLocation().Z), FRotator::ZeroRotator);
		ASutureEnemy* Other = E == Boss() ? ToRawPtr(Mate) : Boss();
		Other->SetActorLocation(FVector(Stage.X, Stage.Y - 1500.f, Other->GetActorLocation().Z));
	}
	const FVector Look(Stage.X + 100.f, Stage.Y, E->GetActorLocation().Z + 10.f), At = Look + FVector(330.f, 900.f, 70.f);
	Eye->SetActorLocationAndRotation(At, (Look - At).Rotation());
	Since += Dt;
	if (!A) { ++Which; return true; }
	if (bStart) E->StartAction(ESutureActionType::Attack, Todo[Which].Value, 0.f);
	const float W = A->Windup, R = A->Recovery, When[] = { W * 0.12f, W * 0.4f, W * 0.7f, W * 0.93f, W + 0.03f, W + R * 0.2f, W + R * 0.55f, W + R * 0.97f };
	if (Shot < 8 && Since >= When[Shot])
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/gis_%s_%d.png"), *Todo[Which].Value.ToString(), Shot), false, false);
		++Shot;
	}
	else if (Shot == 8 && Since > W + R + 0.4f) { ++Which; Shot = 0; Since = -0.8f; }
	return true;
}

void USutureBossGisants::OnTick(float Dt)
{
	if (!Boss()) return;
	if (SheetTick(Dt)) { if (Lib::CanShow(this)) ShowTick(Dt); return; }
	if (Boss()->HasAuthority()) ServerTick(Dt);
	if (Lib::CanShow(this)) ShowTick(Dt);
}

const FBossShow* USutureBossGisants::GetShow() const
{
	// The queen lies on the left of the king: the camera stays on the line between them, wide enough for two.
	static const FBossShow Show = { King, NAME_None, 0.44f, "Gisant_Break", 1.1f, 0.7f, {
		{ 0.40f, FVector(1.05f, -0.95f, 0.62f), FVector(0.80f, -0.62f, 0.50f), 56, 50, 0.6f, 0.8f },
		{ 0.62f, FVector(1.35f, -0.30f, 0.30f), FVector(1.55f, -0.27f, 0.24f), 58, 60, 0.8f, 0.8f },
		{ 1.00f, FVector(1.75f, -0.27f, 0.16f), FVector(2.20f, -0.27f, 0.26f), 58, 60, 0.75f, 0.72f } } };
	return &Show;
}
