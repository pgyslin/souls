#include "SutureEnemy.h"
#include "SutureBoss.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "AIController.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "NavigationInvokerComponent.h"
#include "Navigation/PathFollowingComponent.h"
#include "Net/UnrealNetwork.h"

ASutureEnemy::ASutureEnemy(const FObjectInitializer& Init) : Super(Init)
{
	AIControllerClass = AAIController::StaticClass();
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	UNavigationInvokerComponent* Invoker = CreateDefaultSubobject<UNavigationInvokerComponent>("Invoker");
	Invoker->SetGenerationRadii(2200.f, 3000.f);
	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	GetCharacterMovement()->bRunPhysicsWithNoController = true;
	SetNetUpdateFrequency(20.f);
	SetNetCullDistanceSquared(FMath::Square(15000.f));
}

void ASutureEnemy::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureEnemy, EnemyId, COND_InitialOnly);
	DOREPLIFETIME(ASutureEnemy, Phase);
	DOREPLIFETIME(ASutureEnemy, EntrancePace);
	DOREPLIFETIME(ASutureEnemy, bDormant);
	DOREPLIFETIME(ASutureEnemy, Logic);
}

ASutureEnemy* ASutureEnemy::Spawn(UWorld* World, FName Id, const FTransform& At, AActor* Owner)
{
	const FSutureEnemyRow* Data = USutureData::Get(World)->Enemy(Id);
	if (!Data)
	{
		UE_LOG(LogSuture, Error, TEXT("Enemy %s is missing"), *Id.ToString());
		return nullptr;
	}
	FTransform Where = At;
	FHitResult Hit;
	const FVector P = At.GetLocation();
	if (World->LineTraceSingleByObjectType(Hit, P + FVector(0, 0, 250), P - FVector(0, 0, 2000), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		Where.SetLocation(Hit.Location + FVector(0, 0, Data->CapsuleHalfHeight + 5.f));
	}
	Where.SetScale3D(FVector::OneVector);
	ASutureEnemy* E = World->SpawnActorDeferred<ASutureEnemy>(StaticClass(), Where, Owner, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	E->EnemyId = Id;
	E->Home = Where.GetLocation();
	E->FinishSpawning(Where);
	return E;
}

void ASutureEnemy::PossessedBy(AController* NewController)
{
	AActor* Maker = GetOwner();
	Super::PossessedBy(NewController);
	SetOwner(Maker);
}

void ASutureEnemy::UnPossessed()
{
	AActor* Maker = GetOwner();
	Super::UnPossessed();
	SetOwner(Maker);
}

void ASutureEnemy::OnRep_EnemyId() { if (HasActorBegunPlay() && !Row) Setup(); }

void ASutureEnemy::OnRep_Phase() { if (Logic && bLogicReady) Logic->OnPhase(Phase); }

void ASutureEnemy::OnRep_Logic()
{
	if (!Logic || !Row || bLogicReady) return;
	bLogicReady = true;
	Logic->OnSetup();
	if (Phase > 1) Logic->OnPhase(Phase);
}

void ASutureEnemy::OnAttackStrike(const FSutureAttackRow& Attack) { if (Logic) Logic->OnStrike(Attack); }
void ASutureEnemy::OnDealt(ASutureCharacter* Who, const FSutureAttackRow& Attack, float Damage) { if (Logic) Logic->OnDealt(Who, Attack, Damage); }

float ASutureEnemy::Hurt(ASutureCharacter* Who, const FSutureAttackRow& Attack, float Scale, bool bRanged)
{
	return HitOne(Who, Attack, Power * Attack.Damage * GetOutgoingScale() * Scale, bRanged);
}

void ASutureEnemy::Use(FName Attack)
{
	if (!HasAuthority() || !IsAlive()) return;
	if (Target.IsValid()) AimPoint = Target->GetActorLocation();
	if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
	StartAction(ESutureActionType::Attack, Attack, Target.IsValid() ? (Target->GetActorLocation() - GetActorLocation()).Rotation().Yaw : GetActorRotation().Yaw);
}

void ASutureEnemy::BeginPlay()
{
	Super::BeginPlay();
	if (!Row && !EnemyId.IsNone()) Setup();
}

void ASutureEnemy::Setup()
{
	Row = USutureData::Get(this)->Enemy(EnemyId);
	if (!Row) return;
	GetCapsuleComponent()->SetCapsuleSize(Row->CapsuleRadius, Row->CapsuleHalfHeight);
	GetMesh()->SetSkeletalMesh(LoadBody(Row->Mesh));
	GetMesh()->SetRelativeScale3D(FVector(Row->Scale));
	GetMesh()->SetRelativeLocation(FVector(0, 0, -Row->CapsuleHalfHeight));
	BaseTranslationOffset = FVector(0, 0, -Row->CapsuleHalfHeight);
	WeaponMesh->SetStaticMesh(Row->Weapon.LoadSynchronous());
	OffhandMesh->SetStaticMesh(Row->Offhand.LoadSynchronous());
	LoadLoco(Row->Loco);
	TauntAnim = Row->Intro.LoadSynchronous();
	Power = Row->Power;
	BaseSpeed = Row->RunSpeed;
	if (Row->bBoss)
	{
		SetNetCullDistanceSquared(FMath::Square(60000.f));
		GetMesh()->bEnableUpdateRateOptimizations = false;
	}
	if (HasAuthority())
	{
		MaxHealth = Health = Row->Health;
		ApplyScaling();
		PatrolAt = GetWorld()->GetTimeSeconds() + FMath::FRandRange(2.f, 8.f);
		if (UClass* Rules = USutureBossLogic::Find(Row->Logic))
		{
			Logic = NewObject<USutureBossLogic>(this, Rules);
			Logic->RegisterComponent();
		}
	}
	OnRep_Logic();
}

void ASutureEnemy::ApplyScaling()
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!GS || !Row || !HasAuthority()) return;
	const float Ratio = Health / FMath::Max(MaxHealth, 1.f);
	const int32 Extra = FMath::Max(0, GS->PartySize - 1);
	const FSutureDifficulty& D = GS->Difficulty;
	MaxHealth = Row->Health * D.EnemyHealth * (1.f + D.HealthPerPlayer * Extra);
	Health = MaxHealth * Ratio;
	const float OldMax = MaxPoise;
	MaxPoise = Row->Poise * (1.f + D.PoisePerPlayer * Extra);
	Poise = FMath::Min(MaxPoise, Poise * MaxPoise / FMath::Max(OldMax, 1.f));
}

float ASutureEnemy::GetOutgoingScale() const
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!GS) return 1.f;
	return GS->Difficulty.EnemyDamage * (1.f + GS->Difficulty.DamagePerPlayer * FMath::Max(0, GS->PartySize - 1));
}

float ASutureEnemy::GetDesiredSpeed() const
{
	if (!Row || LocalAction.Type != ESutureActionType::None) return 0.f;
	return (bRunning ? Row->RunSpeed * (Phase >= 2 ? 1.15f : 1.f) : Row->WalkSpeed) * (Logic ? Logic->SpeedScale() : 1.f);
}

float ASutureEnemy::ReceiveHit(const FSutureHit& Hit)
{
	if (bDormant) return 0.f;
	if (!Logic) return Super::ReceiveHit(Hit);
	FSutureHit Changed = Hit;
	Logic->OnHit(Changed);
	return Super::ReceiveHit(Changed);
}

void ASutureEnemy::OnDamaged(float Amount, ASutureCharacter* From)
{
	if (!From) return;
	if (IsHarmless()) { FleeFrom = From->GetActorLocation(); FleeUntil = GetWorld()->GetTimeSeconds() + 6.f; return; }
	Threat.FindOrAdd(From) += Amount;
	if (!Target.IsValid()) Target = From;
	// Nearby allies join the fight.
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->IsAlive() && !It->bDormant && !It->IsHarmless() && !It->Target.IsValid() && FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 900.f) It->Target = From;
	}
}

void ASutureEnemy::ForceTarget(ASutureCharacter* C) 
{
	Target = C;
	bDormant = false;
	if (Logic) Logic->OnFight();
	if (TauntAnim && C) StartAction(ESutureActionType::Taunt, NAME_None, (C->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
}

void ASutureEnemy::Die(ASutureCharacter* Killer)
{
	Super::Die(Killer);
	Target.Reset();
	if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
	if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->OnEnemyKilled(this);
	SetLifeSpan(Row && Row->bBoss ? 9.f : 6.f);
}

void ASutureEnemy::FellOutOfWorld(const UDamageType& Type)
{
	if (HasAuthority() && IsAlive()) TeleportTo(Home + FVector(0, 0, 60), GetActorRotation(), false, true);
}

void ASutureEnemy::SummonMinions(FName Id, int32 Count)
{
	int32 Alive = 0;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->GetOwner() == this && It->IsAlive()) ++Alive;
	for (int32 i = Alive; i < Count + 1 && i < 5; ++i)
	{
		const FVector At = GetActorLocation() + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(350.f, 650.f);
		if (ASutureEnemy* E = Spawn(GetWorld(), Id, FTransform(At), this))
		{
			E->Target = Target;
			E->MultiHitFx(E->GetActorLocation(), Row->Color, uint8(ESutureFx::Blink), 0.f);
		}
	}
}

void ASutureEnemy::PickTarget()
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < NextPick) return;
	NextPick = Now + (Row->bBoss ? 3.5f : 0.6f);
	ASutureCharacter* Best = nullptr;
	float BestScore = -MAX_flt;
	const float See = Target.IsValid() ? Row->Leash : Row->Aggro;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		ASuturePlayer* P = *It;
		if (!P->IsAlive() || P->GetLocalAction().Type == ESutureActionType::Rest) continue;
		const float D = FVector::Dist(P->GetActorLocation(), GetActorLocation());
		if (D > See || (!Row->bBoss && FVector::Dist(P->GetActorLocation(), Home) > Row->Leash)) continue;
		if (!Target.IsValid() && !Row->bBoss)
		{
			// First sight needs a clear line and a rough facing, unless the player is very close.
			const FVector To = (P->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			if (D > 500.f && FVector::DotProduct(To, GetActorForwardVector()) < -0.1f) continue;
			FHitResult Wall;
			if (GetWorld()->LineTraceSingleByObjectType(Wall, GetAimLocation(), P->GetAimLocation(), FCollisionObjectQueryParams(ECC_WorldStatic))) continue;
		}
		float Score = -D * 0.02f + Threat.FindRef(P) * 0.08f + (P == Target ? 6.f : 0.f);
		if (Row->bBoss) Score += FMath::FRandRange(0.f, 14.f);
		if (Score > BestScore) { BestScore = Score; Best = P; }
	}
	for (auto& Pair : Threat) Pair.Value *= 0.75f;
	Target = Best;
}

void ASutureEnemy::UpdatePhase()
{
	const float Ratio = Health / FMath::Max(1.f, MaxHealth);
	uint8 Want = 1;
	if (Row->Phase2At > 0.f && Ratio <= Row->Phase2At) Want = 2;
	if (Row->Phase3At > 0.f && Ratio <= Row->Phase3At) Want = 3;
	if (Want > Phase)
	{
		Phase = Want;
		Poise = MaxPoise;
		NextAttack = GetWorld()->GetTimeSeconds() + 0.8f;
		Cooldowns.Reset();
		OnRep_Phase();
		MultiHitFx(GetActorLocation() - FVector(0, 0, Row->CapsuleHalfHeight * 0.8f), Row->Color, uint8(ESutureFx::Explosion), 0.f);
		UE_LOG(LogSuture, Display, TEXT("[PHASE] %s enters phase %d"), *EnemyId.ToString(), Phase);
	}
}

bool ASutureEnemy::HasAttackSlot() const
{
	if (Row->bBoss) return true;
	int32 Attacking = 0;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It)
	{
		if (*It != this && It->Target == Target && It->LocalAction.Type == ESutureActionType::Attack) ++Attacking;
	}
	return Attacking < 2;
}

bool ASutureEnemy::ChooseAttack(float Distance)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < NextAttack || !HasAttackSlot()) return false;
	TArray<FName> Pool = Row->Attacks;
	if (Phase >= 2) Pool.Append(Row->Phase2);
	if (Phase >= 3) Pool.Append(Row->Phase3);
	float Total = 0.f;
	TArray<TPair<FName, float>> Options;
	for (const FName Id : Pool)
	{
		const FSutureAttackRow* A = USutureData::Get(this)->Attack(Id);
		if (!A || Distance < A->MinRange || Distance > A->MaxRange || Now < Cooldowns.FindRef(Id) || (Logic && !Logic->CanUse(Id, *A))) continue;
		const float W = A->Weight * (Id == LastAttack ? 0.35f : 1.f);
		Options.Add({ Id, W });
		Total += W;
	}
	if (Options.IsEmpty()) return false;
	float Roll = FMath::FRandRange(0.f, Total);
	FName Chosen = Options.Last().Key;
	for (const auto& O : Options) { Roll -= O.Value; if (Roll <= 0.f) { Chosen = O.Key; break; } }
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Chosen);
	Cooldowns.Add(Chosen, Now + A->Cooldown);
	LastAttack = Chosen;
	AimPoint = Target->GetActorLocation();
	if (AAIController* AI = Cast<AAIController>(GetController())) AI->StopMovement();
	StartAction(ESutureActionType::Attack, Chosen, (Target->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
	return true;
}

void ASutureEnemy::OnActionFinished()
{
	if (!HasAuthority() || !Row) return;
	const float Speed = Phase == 1 ? 1.f : Phase == 2 ? 0.75f : 0.55f;
	const float Now = GetWorld()->GetTimeSeconds();
	NextAttack = Now + Row->AttackDelay * Speed * FMath::FRandRange(0.6f, 1.4f) * (Logic ? Logic->PauseScale() : 1.f);
	StrafeUntil = NextAttack;
	StrafeSign = FMath::RandBool() ? 1.f : -1.f;
}

void ASutureEnemy::Face(const FVector& At, float Dt, float Rate)
{
	const float Yaw = (At - GetActorLocation()).Rotation().Yaw;
	FRotator R = GetActorRotation();
	R.Yaw = FMath::FixedTurn(R.Yaw, Yaw, Rate * Dt);
	SetActorRotation(FRotator(0.f, R.Yaw, 0.f));
}

void ASutureEnemy::MoveTowards(const FVector& At, float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	AAIController* AI = Cast<AAIController>(GetController());
	const bool bFollowing = AI && AI->GetMoveStatus() == EPathFollowingStatus::Moving;
	if (AI && Now >= NextPath)
	{
		NextPath = Now + 0.4f;
		if (AI->MoveToLocation(At, 40.f, false, true, true, true) == EPathFollowingRequestResult::Failed) AI->StopMovement();
	}
	// Without a path, walk straight towards the goal. This also covers the time before tiles are built.
	StuckTime = GetVelocity().Size2D() < 40.f ? StuckTime + Dt : 0.f;
	if (!bFollowing || StuckTime > 1.f) AddMovementInput((At - GetActorLocation()).GetSafeNormal2D());
}

void ASutureEnemy::Wander(float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	bRunning = false;
	const float FromHome = FVector::Dist2D(GetActorLocation(), Home);
	if (Health < MaxHealth && FromHome < 500.f) Health = FMath::Min(MaxHealth, Health + MaxHealth * 0.1f * Dt);
	if (Row->WalkSpeed <= 0.f) return;
	if (FromHome > 900.f || PatrolAt < Now)
	{
		PatrolAt = Now + FMath::FRandRange(6.f, 13.f);
		PatrolGoal = FromHome > 900.f || Row->bBoss ? Home : Home + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(100.f, 420.f);
	}
	if (!PatrolGoal.IsZero() && FVector::Dist2D(GetActorLocation(), PatrolGoal) > 90.f)
	{
		Face(PatrolGoal, Dt, 180.f);
		MoveTowards(PatrolGoal, Dt);
	}
}

void ASutureEnemy::Flee(float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		if (!It->IsAlive() || FVector::Dist(It->GetActorLocation(), GetActorLocation()) > Row->Aggro) continue;
		FleeFrom = It->GetActorLocation();
		FleeUntil = Now + 3.5f;
	}
	if (Now > FleeUntil) { Wander(Dt); return; }
	bRunning = true;
	FVector Away = (GetActorLocation() - FleeFrom).GetSafeNormal2D();
	// Curve back towards home when the flight goes too far.
	const FVector Back = Home - GetActorLocation();
	if (Back.Size2D() > 3500.f) Away = (Away + Back.GetSafeNormal2D() * 1.4f).GetSafeNormal2D();
	const FVector Goal = GetActorLocation() + Away * 700.f;
	Face(Goal, Dt, Row->TurnRate);
	MoveTowards(Goal, Dt);
}

void ASutureEnemy::Think(float Dt)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (IsHarmless())
	{
		if (IsBusy()) return;
		if (Row->bFlees) Flee(Dt); else Wander(Dt);
		return;
	}
	if (Target.IsValid() && !Target->IsAlive()) { Target.Reset(); NextPick = 0.f; }
	PickTarget();
	if (LocalAction.Type == ESutureActionType::Attack && CurrentAttack)
	{
		// Track the target during the wind-up, then commit so that a dodge can beat the blow.
		if (Target.IsValid() && ActionElapsed < CurrentAttack->Windup - 0.16f)
		{
			Face(Target->GetActorLocation(), Dt, Row->TurnRate * 0.8f);
			AimPoint = Target->GetAimLocation() + (CurrentAttack->Speed > 0.f ? Target->GetVelocity() * 0.18f : FVector::ZeroVector);
		}
		return;
	}
	if (IsBusy()) return;

	if (!Target.IsValid())
	{
		Wander(Dt);
		return;
	}

	UpdatePhase();
	const FVector At = Target->GetActorLocation();
	const float Gap = FVector::Dist2D(At, GetActorLocation()) - GetCapsuleComponent()->GetScaledCapsuleRadius() - 38.f;
	if (ChooseAttack(FMath::Max(0.f, Gap))) return;

	float Preferred = 0.f;
	for (const FName Id : Row->Attacks) if (const FSutureAttackRow* A = USutureData::Get(this)->Attack(Id)) Preferred = FMath::Max(Preferred, A->MaxRange);
	const bool bShooter = Preferred > 900.f && !Row->bBoss;
	const float Hold = bShooter ? 800.f : 130.f;
	Face(At, Dt, Row->TurnRate);
	if (Gap > Hold + 220.f || (Gap > Hold && Now >= NextAttack))
	{
		bRunning = Gap > 320.f || Phase > 1;
		MoveTowards(At, Dt);
	}
	else
	{
		bRunning = false;
		if (AAIController* AI = Cast<AAIController>(GetController())) if (AI->GetMoveStatus() == EPathFollowingStatus::Moving) AI->StopMovement();
		const FVector Side = GetActorRightVector() * StrafeSign;
		AddMovementInput(Gap < Hold * 0.6f ? (Side - GetActorForwardVector()).GetSafeNormal() : Side, 0.8f);
	}
}

void ASutureEnemy::Tick(float Dt)
{
	if (HasAuthority() && Row && !Row->bBoss && GetWorld()->GetTimeSeconds() > NextCheck)
	{
		// Creatures far from every player only think and move now and then.
		NextCheck = GetWorld()->GetTimeSeconds() + FMath::FRandRange(0.5f, 0.8f);
		float Near = MAX_flt;
		for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) Near = FMath::Min(Near, FVector::Dist(It->GetActorLocation(), GetActorLocation()));
		const bool bNowFar = Near > 11000.f && IsAlive() && !Target.IsValid();
		if (bNowFar != bFar)
		{
			bFar = bNowFar;
			GetCharacterMovement()->SetComponentTickEnabled(!bFar);
			SetActorTickInterval(bFar ? 0.5f : 0.f);
		}
	}
	if (HasAuthority() && Row && IsAlive() && !bDormant && !bPassive && !bFar && !(Logic && Logic->IsHeld())) Think(Dt);
	if (Logic && bLogicReady) Logic->OnTick(Dt);
	Super::Tick(Dt);
}
