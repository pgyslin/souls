#include "SutureCharacter.h"
#include "SutureAnim.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureProjectile.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/RootMotionSource.h"
#include "Net/UnrealNetwork.h"

namespace
{
	constexpr float DodgeTime = 0.62f;
	constexpr float DodgeSafeFrom = 0.04f;
	constexpr float DodgeSafeTo = 0.40f;
	constexpr float StaggerTime = 0.55f;
	constexpr float GuardBreakTime = 1.5f;
	constexpr float HealTime = 1.15f;
	constexpr float HealMoment = 0.65f;
}

ASutureCharacter::ASutureCharacter(const FObjectInitializer& Init) : Super(Init)
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	GetCapsuleComponent()->InitCapsuleSize(38.f, 92.f);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -92.f), FRotator(0.f, -90.f, 0.f));
	GetMesh()->SetAnimInstanceClass(USutureAnim::StaticClass());
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	GetMesh()->bEnableUpdateRateOptimizations = true;

	WeaponMesh = CreateDefaultSubobject<UStaticMeshComponent>("Weapon");
	WeaponMesh->SetupAttachment(GetMesh(), "hand_r");
	WeaponMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	OffhandMesh = CreateDefaultSubobject<UStaticMeshComponent>("Offhand");
	OffhandMesh->SetupAttachment(GetMesh(), "hand_l");
	OffhandMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxAcceleration = 2600.f;
	Move->BrakingDecelerationWalking = 2400.f;
	Move->GroundFriction = 8.f;
	Move->RotationRate = FRotator(0.f, 640.f, 0.f);
	Move->SetWalkableFloorAngle(50.f);
	Move->MaxStepHeight = 50.f;
	Move->bUseRVOAvoidance = false;
}

void ASutureCharacter::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASutureCharacter, Health);
	DOREPLIFETIME(ASutureCharacter, MaxHealth);
	DOREPLIFETIME(ASutureCharacter, Stamina);
	DOREPLIFETIME(ASutureCharacter, MaxStamina);
	DOREPLIFETIME(ASutureCharacter, Focus);
	DOREPLIFETIME(ASutureCharacter, MaxFocus);
	DOREPLIFETIME(ASutureCharacter, bBlocking);
	DOREPLIFETIME(ASutureCharacter, SlowUntil);
	DOREPLIFETIME(ASutureCharacter, Action);
}

USkeletalMesh* ASutureCharacter::LoadBody(const TSoftObjectPtr<USkeletalMesh>& Body)
{
	if (USkeletalMesh* Mesh = Body.LoadSynchronous()) return Mesh;
	return LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"), nullptr, LOAD_NoWarn | LOAD_Quiet);
}

void ASutureCharacter::LoadLoco(FName RowName)
{
	const FSutureLocoRow* Row = USutureData::Get(this)->Loco(RowName);
	if (!Row)
	{
		UE_LOG(LogSuture, Error, TEXT("Animation set %s is missing"), *RowName.ToString());
		return;
	}
	LocoRow = *Row;
#define SUTURE_LOAD(Name) LocoSet.Name = Row->Name.LoadSynchronous();
	SUTURE_LOAD(Idle) SUTURE_LOAD(WalkF) SUTURE_LOAD(WalkB) SUTURE_LOAD(WalkL) SUTURE_LOAD(WalkR)
	SUTURE_LOAD(JogF) SUTURE_LOAD(JogB) SUTURE_LOAD(JogL) SUTURE_LOAD(JogR) SUTURE_LOAD(Fall)
	SUTURE_LOAD(Block) SUTURE_LOAD(Dodge) SUTURE_LOAD(Stagger) SUTURE_LOAD(GuardBreak)
	SUTURE_LOAD(Heal) SUTURE_LOAD(Rest) SUTURE_LOAD(Death)
#undef SUTURE_LOAD
}

bool ASutureCharacter::IsInvulnerable() const
{
	// Nobody can hurt the party while a boss makes its entrance.
	if (!IsEnemy())
	{
		const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
		if (GS && GS->ActiveBoss && GS->ActiveBoss->GetLocalAction().Type == ESutureActionType::Taunt) return true;
	}
	return LocalAction.Type == ESutureActionType::Rest || LocalAction.Type == ESutureActionType::Taunt
		|| (LocalAction.Type == ESutureActionType::Dodge && ActionElapsed >= DodgeSafeFrom && ActionElapsed <= DodgeSafeTo);
}

bool ASutureCharacter::IsSlowed() const
{
	const AGameStateBase* GS = GetWorld()->GetGameState();
	return GS && GS->GetServerWorldTimeSeconds() < SlowUntil;
}

FVector ASutureCharacter::GetAimLocation() const
{
	return GetActorLocation() + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 0.35f);
}

float ASutureCharacter::GetActionLength() const
{
	switch (LocalAction.Type)
	{
	case ESutureActionType::Attack: return CurrentAttack ? CurrentAttack->TotalTime() : 0.f;
	case ESutureActionType::Dodge: return DodgeTime;
	case ESutureActionType::Stagger: return StaggerTime;
	case ESutureActionType::GuardBreak: return GuardBreakTime;
	case ESutureActionType::Heal: return HealTime;
	case ESutureActionType::Rest: return MAX_flt;
	case ESutureActionType::Death: return MAX_flt;
	case ESutureActionType::Taunt: return TauntAnim ? TauntAnim->GetPlayLength() / GetTauntPace() : 0.f;
	default: return 0.f;
	}
}

float ASutureCharacter::GetActionAnimTime(const UAnimSequence* Seq) const
{
	const float Length = Seq->GetPlayLength();
	if (LocalAction.Type == ESutureActionType::Attack && CurrentAttack)
	{
		const FSutureAttackRow& R = *CurrentAttack;
		const float Shown = ActionElapsed < R.Windup ? ActionElapsed : FMath::Max(R.Windup, ActionElapsed - VisualLag);
		if (Shown < R.Windup)
		{
			// Ease in so that the wind-up reads clearly, then snaps into the blow.
			const float T = Shown / FMath::Max(R.Windup, 0.01f);
			return Length * R.Contact * FMath::Lerp(T, T * T, 0.35f);
		}
		const float After = R.Active + R.Recovery;
		return Length * FMath::Lerp(R.Contact, 1.f, FMath::Clamp((Shown - R.Windup) / FMath::Max(After, 0.01f), 0.f, 1.f));
	}
	if (LocalAction.Type == ESutureActionType::Death) return FMath::Min(ActionElapsed, Length - 0.02f);
	if (LocalAction.Type == ESutureActionType::Rest) return FMath::Min(ActionElapsed, Length - 0.02f);
	return Length * FMath::Clamp(ActionElapsed / FMath::Max(GetActionLength(), 0.01f), 0.f, 1.f);
}

void ASutureCharacter::StartAction(ESutureActionType Type, FName Attack, float Yaw)
{
	check(HasAuthority());
	Action.Type = Type;
	Action.Attack = Attack;
	Action.Yaw = Yaw;
	++Action.Serial;
	BeginLocalAction(Action);
	ForceNetUpdate();
}

void ASutureCharacter::ClearAction()
{
	if (HasAuthority())
	{
		Action.Type = ESutureActionType::None;
		Action.Attack = NAME_None;
		++Action.Serial;
	}
	LocalAction = Action;
	LocalAction.Type = ESutureActionType::None;
	CurrentAttack = nullptr;
	WeaponMesh->SetOverlayMaterial(nullptr);
	if (USutureAnim* Anim = Cast<USutureAnim>(GetMesh()->GetAnimInstance())) Anim->StopAction(0.18f);
	UpdateSpeed();
}

void ASutureCharacter::OnRep_Action()
{
	// The owner already shows actions that it started itself.
	const bool bOwnChoice = Action.Type == ESutureActionType::Attack || Action.Type == ESutureActionType::Dodge || Action.Type == ESutureActionType::Heal;
	if (IsLocallyControlled() && (bOwnChoice || Action.Type == ESutureActionType::None))
	{
		if (Action.Type == ESutureActionType::None
			&& (LocalAction.Type == ESutureActionType::Rest || LocalAction.Type == ESutureActionType::Death)) ClearAction();
		return;
	}
	if (Action.Type == ESutureActionType::None)
	{
		if (IsBusy()) ClearAction();
		return;
	}
	BeginLocalAction(Action);
}

void ASutureCharacter::ApplyMotion(const FVector& Direction, float Distance, float Duration, bool bGround)
{
	UCharacterMovementComponent* Move = GetCharacterMovement();
	if (!Move || FMath::IsNearlyZero(Distance) || Duration <= 0.f) return;
	// Only the owner and the server simulate movement; other clients follow replicated positions.
	if (GetLocalRole() == ROLE_SimulatedProxy) return;
	Move->RemoveRootMotionSource("SutureMotion");
	TSharedPtr<FRootMotionSource_ConstantForce> Force = MakeShared<FRootMotionSource_ConstantForce>();
	Force->InstanceName = "SutureMotion";
	Force->AccumulateMode = ERootMotionAccumulateMode::Override;
	Force->Priority = 5;
	Force->Duration = Duration;
	Force->Force = Direction.GetSafeNormal2D() * (Distance / Duration);
	Force->FinishVelocityParams.Mode = ERootMotionFinishVelocityMode::ClampVelocity;
	Force->FinishVelocityParams.ClampVelocity = 250.f;
	if (bGround) Force->Settings.SetFlag(ERootMotionSourceSettingsFlags::IgnoreZAccumulate);
	Move->ApplyRootMotionSource(Force);
}

void ASutureCharacter::BeginLocalAction(const FSutureAction& NewAction)
{
	LocalAction = NewAction;
	ActionElapsed = 0.f;
	bStruck = false;
	AlreadyHit.Reset();
	ActionStart = GetActorLocation();
	CurrentAttack = nullptr;
	VisualLag = FreezeTime = 0.f;
	WeaponMesh->SetOverlayMaterial(nullptr);
	USutureAnim* Anim = Cast<USutureAnim>(GetMesh()->GetAnimInstance());
	const FVector Dir = FRotator(0.f, NewAction.Yaw, 0.f).Vector();
	const UAnimSequence* Seq = nullptr;
	float Blend = 0.1f;

	switch (NewAction.Type)
	{
	case ESutureActionType::Attack:
		CurrentAttack = USutureData::Get(this)->Attack(NewAction.Attack);
		if (!CurrentAttack)
		{
			UE_LOG(LogSuture, Error, TEXT("Attack %s is missing"), *NewAction.Attack.ToString());
			ClearAction();
			return;
		}
		Seq = CurrentAttack->Anim.LoadSynchronous();
		SetActorRotation(FRotator(0.f, NewAction.Yaw, 0.f));
		USutureFxLib::Sound(this, CurrentAttack->Type == ESutureAttackType::Melee ? FName("Effort") : FName("Charge"), GetActorLocation(), 0.35f);
		FSutureSpell::Windup(this, NewAction.Attack, *CurrentAttack);
		break;
	case ESutureActionType::Dodge:
		Seq = LocoSet.Dodge;
		SetActorRotation(FRotator(0.f, NewAction.Yaw, 0.f));
		ApplyMotion(Dir, 430.f, DodgeTime * 0.78f);
		USutureFxLib::Sound(this, "Dodge", GetActorLocation(), 0.6f);
		Blend = 0.06f;
		break;
	case ESutureActionType::Stagger:
		Seq = LocoSet.Stagger;
		ApplyMotion(Dir, 60.f, 0.2f);
		Blend = 0.05f;
		break;
	case ESutureActionType::GuardBreak:
		Seq = LocoSet.GuardBreak ? LocoSet.GuardBreak : LocoSet.Stagger;
		USutureFxLib::Sound(this, "GuardBreak", GetActorLocation(), 1.f);
		break;
	case ESutureActionType::Heal:
		Seq = LocoSet.Heal;
		USutureFxLib::Sound(this, "Drink", GetActorLocation(), 0.7f);
		break;
	case ESutureActionType::Rest:
		Seq = LocoSet.Rest;
		Blend = 0.3f;
		break;
	case ESutureActionType::Taunt:
		Seq = TauntAnim;
		Blend = 0.25f;
		// The slow entrance has its own sounds.
		if (GetTauntPace() > 1.f) USutureFxLib::Sound(this, "Roar", GetActorLocation(), 1.f);
		break;
	case ESutureActionType::Death:
		Seq = LocoSet.Death;
		Blend = 0.12f;
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
		break;
	default:
		break;
	}
	if (Anim) { if (Seq) Anim->PlayAction(Seq, Blend); else Anim->StopAction(0.1f); }
	UpdateSpeed();
}

float ASutureCharacter::GetDesiredSpeed() const
{
	switch (LocalAction.Type)
	{
	case ESutureActionType::None: return bBlocking ? BaseSpeed * 0.45f : BaseSpeed;
	case ESutureActionType::Heal: return BaseSpeed * 0.3f;
	default: return 0.f;
	}
}

void ASutureCharacter::UpdateSpeed()
{
	GetCharacterMovement()->MaxWalkSpeed = GetDesiredSpeed() * (IsSlowed() ? 0.4f : 1.f);
}

void ASutureCharacter::Tick(float Dt)
{
	Super::Tick(Dt);
	const float Scale = IsSlowed() ? 0.45f : 1.f;
	HitFlash = FMath::Max(0.f, HitFlash - Dt * 5.f);
	if (FreezeTime > 0.f) { FreezeTime -= Dt; VisualLag += Dt; }
	else VisualLag = FMath::FInterpTo(VisualLag, 0.f, Dt, 12.f);
	FVector Base, Tip;
	if (LocalAction.Type == ESutureActionType::Attack && Dt > 0.f && ASutureTrail::Edge(WeaponMesh, Base, Tip))
	{
		// The capsule's own movement does not count.
		const FVector Local = Tip - GetActorLocation();
		BladeVelocity = ActionElapsed > 0.f ? (Local - BladeTip) / Dt : FVector::ZeroVector;
		BladeTip = Local;
	}
	else BladeVelocity = FVector::ZeroVector;

	if (HasAuthority() && IsAlive())
	{
		// A real fall or jump leaves this small sphere at once.
		// Enemies far from everybody are paused, sometimes in mid-air: they are not caught.
		const bool bWedged = GetCharacterMovement()->IsComponentTickEnabled() && GetCharacterMovement()->IsFalling() && FVector::DistSquared(GetActorLocation(), WedgedAt) < FMath::Square(30.f);
		if (!bWedged) WedgedAt = GetActorLocation();
		WedgedTime = bWedged ? WedgedTime + Dt : 0.f;
		if (WedgedTime > 0.6f)
		{
			WedgedTime = 0.f;
			UE_LOG(LogSuture, Display, TEXT("[WEDGED] %s freed at %s"), *GetName(), *GetActorLocation().ToCompactString());
			LaunchCharacter(GetActorForwardVector() * 260.f + FVector(0, 0, 330), true, true);
		}
	}

	if (IsBusy())
	{
		const float Before = ActionElapsed;
		ActionElapsed += Dt * Scale;
		if (LocalAction.Type == ESutureActionType::Attack && CurrentAttack)
		{
			const FSutureAttackRow Row = *CurrentAttack;
			const float LungeAt = FMath::Max(0.f, Row.Windup - 0.14f);
			if (Row.Type != ESutureAttackType::Blink && Row.Lunge != 0.f && Before <= LungeAt && ActionElapsed > LungeAt)
			{
				ApplyMotion(GetActorForwardVector() * FMath::Sign(Row.Lunge), FMath::Abs(Row.Lunge), 0.14f + Row.Active);
			}
			if (ActionElapsed >= Row.Windup && ActionElapsed <= Row.Windup + Row.Active + Dt)
			{
				if (!bStruck)
				{
					bStruck = true;
					OnAttackStrike(Row);
					FSutureSpell::Strike(this, LocalAction.Attack, Row);
					if (HasAuthority()) ServerStrike(Row);
				}
				if (HasAuthority() && (Row.Type == ESutureAttackType::Melee || Row.Type == ESutureAttackType::Blink)) StrikeArc(Row);
			}
		}
		else if (LocalAction.Type == ESutureActionType::Heal && HasAuthority() && Before < HealMoment && ActionElapsed >= HealMoment)
		{
			HealBy(MaxHealth * 0.45f);
			MultiHitFx(GetActorLocation(), FLinearColor(1.f, 0.7f, 0.25f), uint8(ESutureFx::Heal), 0.f);
		}
		if (IsBusy() && ActionElapsed >= GetActionLength())
		{
			ClearAction();
			OnActionFinished();
		}
	}
	UpdateSpeed();

	if (HasAuthority() && IsAlive())
	{
		StaminaDelay -= Dt;
		if (StaminaDelay <= 0.f) Stamina = FMath::Min(MaxStamina, Stamina + Dt * (bBlocking ? 14.f : 42.f));
		Focus = FMath::Min(MaxFocus, Focus + Dt * 2.f);
		PoiseDelay -= Dt;
		if (PoiseDelay <= 0.f) Poise = MaxPoise;
	}
}

void SutureOpponents(const ASutureCharacter* Of, const FVector& At, float Radius, TArray<ASutureCharacter*>& Out)
{
	for (TActorIterator<ASutureCharacter> It(Of->GetWorld()); It; ++It)
	{
		ASutureCharacter* C = *It;
		if (C->IsEnemy() == Of->IsEnemy() || !C->IsAlive()) continue;
		const float Reach = Radius + C->GetCapsuleComponent()->GetScaledCapsuleRadius();
		const FVector D = C->GetActorLocation() - At;
		const float HalfHeight = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		if (D.SizeSquared2D() <= FMath::Square(Reach) && FMath::Abs(D.Z) <= HalfHeight + 220.f) Out.Add(C);
	}
}

float ASutureCharacter::HitOne(ASutureCharacter* Target, const FSutureAttackRow& Row, float Damage, bool bRanged)
{
	FSutureHit Hit;
	Hit.Attacker = this;
	Hit.Origin = GetActorLocation();
	Hit.Damage = Damage;
	Hit.Poise = Row.PoiseDamage;
	Hit.Knockback = Row.Knockback;
	Hit.bParryable = Row.bParryable;
	Hit.bRanged = bRanged;
	Hit.Color = Row.Color;
	Hit.Attack = Row.Id;
	const float Dealt = Target->ReceiveHit(Hit);
	if (Dealt > 0.f)
	{
		if (Row.Heal > 0.f && Row.Type != ESutureAttackType::Heal) HealBy(Dealt * Row.Heal);
		if (Row.Duration > 0.f && (Row.Type == ESutureAttackType::Slow || Row.Type == ESutureAttackType::Projectile))
		{
			Target->SlowUntil = GetWorld()->GetGameState()->GetServerWorldTimeSeconds() + Row.Duration;
		}
		if (Row.Focus <= 0.f) Focus = FMath::Min(MaxFocus, Focus + 6.f);
		OnDealt(Target, Row, Dealt);
	}
	return Dealt;
}

void ASutureCharacter::StrikeArc(const FSutureAttackRow& Row)
{
	TArray<ASutureCharacter*> Targets;
	const float Reach = Row.Range + GetCapsuleComponent()->GetScaledCapsuleRadius();
	SutureOpponents(this, GetActorLocation(), Reach, Targets);
	const float CosHalf = FMath::Cos(FMath::DegreesToRadians(FMath::Min(Row.Angle, 360.f) * 0.5f));
	for (ASutureCharacter* T : Targets)
	{
		if (AlreadyHit.Contains(T)) continue;
		const FVector To = (T->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		const float Dist = FVector::Dist2D(T->GetActorLocation(), GetActorLocation());
		const float Touch = GetCapsuleComponent()->GetScaledCapsuleRadius() + T->GetCapsuleComponent()->GetScaledCapsuleRadius() + 20.f;
		if (Dist > Touch && FVector::DotProduct(To, GetActorForwardVector()) < CosHalf) continue;
		FHitResult Wall;
		FCollisionQueryParams Query(NAME_None, false, this);
		if (GetWorld()->LineTraceSingleByChannel(Wall, GetAimLocation(), T->GetAimLocation(), ECC_WorldStatic, Query) && !Wall.GetActor()->IsA<APawn>()) continue;
		AlreadyHit.Add(T);
		HitOne(T, Row, Power * Row.Damage * GetOutgoingScale(), false);
		if (!IsAlive() || LocalAction.Type != ESutureActionType::Attack) return;
	}
}

void ASutureCharacter::StrikeCircle(const FVector& At, const FSutureAttackRow& Row, float Damage)
{
	TArray<ASutureCharacter*> Targets;
	SutureOpponents(this, At, Row.Radius, Targets);
	for (ASutureCharacter* T : Targets) HitOne(T, Row, Damage, true);
}

void ASutureCharacter::FireProjectiles(const FSutureAttackRow& Row)
{
	const FVector From = GetActorLocation() + GetActorForwardVector() * (GetCapsuleComponent()->GetScaledCapsuleRadius() + 45.f)
		+ FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 0.42f);
	const FVector Aim = AimPoint.IsNearlyZero() ? From + GetActorForwardVector() * 2000.f : AimPoint;
	FRotator Base = (Aim - From).Rotation();
	// Never shoot behind the character when the aim point is too close.
	if (FVector::DotProduct(Base.Vector(), GetActorForwardVector()) < 0.2f) Base = GetActorRotation();
	for (int32 i = 0; i < Row.Count; ++i)
	{
		FRotator Rot = Base;
		if (Row.Count > 1) Rot.Yaw += FMath::Lerp(-Row.Spread, Row.Spread, float(i) / float(Row.Count - 1));
		ASutureProjectile::Launch(this, From, Rot, LocalAction.Attack, Row, Power * Row.Damage * GetOutgoingScale());
	}
}

void ASutureCharacter::ServerStrike(const FSutureAttackRow& Row)
{
	const float Damage = Power * Row.Damage * GetOutgoingScale();
	switch (Row.Type)
	{
	case ESutureAttackType::Projectile:
		FireProjectiles(Row);
		break;
	case ESutureAttackType::Area:
	{
		// Several circles: the first where the target stands, the others around it.
		const FVector Center = Row.Range > 1.f && !AimPoint.IsNearlyZero() ? AimPoint : GetActorLocation();
		for (int32 i = 0; i < Row.Count; ++i)
		{
			FVector At = Center;
			if (i > 0) At += FRotator(0.f, i * 360.f / FMath::Max(1, Row.Count - 1) + FMath::FRandRange(-20.f, 20.f), 0.f).Vector() * Row.Spread;
			ASutureArea::Place(this, At, LocalAction.Attack, Row, Damage, i * 0.12f);
		}
		break;
	}
	case ESutureAttackType::Slow:
		StrikeCircle(GetActorLocation(), Row, Damage);
		break;
	case ESutureAttackType::Pull:
	{
		TArray<ASutureCharacter*> Targets;
		SutureOpponents(this, GetActorLocation(), Row.Radius, Targets);
		for (ASutureCharacter* T : Targets)
		{
			if (T->IsInvulnerable()) continue;
			const float Dist = FVector::Dist2D(T->GetActorLocation(), GetActorLocation());
			const FVector Dir = (GetActorLocation() - T->GetActorLocation()).GetSafeNormal2D();
			T->LaunchCharacter(Dir * FMath::Min(Dist * 1.8f, 2200.f) + FVector(0.f, 0.f, 180.f), true, true);
			HitOne(T, Row, Damage, true);
		}
		break;
	}
	case ESutureAttackType::Blink:
	{
		const FVector Goal = AimPoint.IsNearlyZero() ? GetActorLocation() + GetActorForwardVector() * Row.Lunge : AimPoint;
		const FVector To = Goal - GetActorLocation();
		const float Dist = FMath::Clamp(To.Size2D() - 110.f, 0.f, Row.Lunge);
		FVector End = GetActorLocation() + To.GetSafeNormal2D() * Dist;
		FHitResult Hit;
		FCollisionQueryParams Query(NAME_None, false, this);
		const FCollisionShape Capsule = FCollisionShape::MakeCapsule(34.f, 70.f);
		if (GetWorld()->SweepSingleByChannel(Hit, GetActorLocation() + FVector(0, 0, 40), End + FVector(0, 0, 40), FQuat::Identity, ECC_WorldStatic, Capsule, Query))
		{
			End = Hit.Location;
		}
		if (GetWorld()->LineTraceSingleByChannel(Hit, End + FVector(0, 0, 250), End - FVector(0, 0, 500), ECC_WorldStatic, Query))
		{
			End.Z = Hit.Location.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f;
		}
		TeleportTo(End, GetActorRotation(), false, true);
		break;
	}
	case ESutureAttackType::Heal:
		for (TActorIterator<ASutureCharacter> It(GetWorld()); It; ++It)
		{
			if (It->IsEnemy() == IsEnemy() && It->IsAlive() && FVector::Dist(It->GetActorLocation(), GetActorLocation()) <= Row.Radius)
			{
				It->HealBy(It->MaxHealth * Row.Heal);
				It->MultiHitFx(It->GetActorLocation(), Row.Color, uint8(ESutureFx::Heal), 0.f);
			}
		}
		if (Row.Damage > 0.f) StrikeCircle(GetActorLocation(), Row, Damage);
		break;
	case ESutureAttackType::Summon:
		if (ASutureEnemy* Boss = Cast<ASutureEnemy>(this)) Boss->SummonMinions(Row.SummonId, Row.Count);
		break;
	default:
		break;
	}
}

void ASutureCharacter::HealBy(float Amount)
{
	if (IsAlive()) Health = FMath::Min(MaxHealth, Health + Amount);
}

float ASutureCharacter::ReceiveHit(const FSutureHit& Hit)
{
	if (!HasAuthority() || !IsAlive() || IsInvulnerable()) return 0.f;
	ASutureCharacter* From = Hit.Attacker.Get();
	const FVector Away = (GetActorLocation() - Hit.Origin).GetSafeNormal2D();
	float Damage = Hit.Damage * (1.f - FMath::Clamp(Defense, 0.f, 0.8f));
	float PoiseHit = Hit.Poise;

	const bool bFacing = FVector::DotProduct(GetActorForwardVector(), -Away) > 0.15f;
	if (bBlocking && bFacing && !IsBusy())
	{
		const float Since = GetWorld()->GetTimeSeconds() - BlockStart;
		if (Hit.bParryable && Since <= GetParryWindow())
		{
			Focus = FMath::Min(MaxFocus, Focus + 20.f);
			Stamina = FMath::Min(MaxStamina, Stamina + 15.f);
			MultiHitFx(GetActorLocation() + GetActorForwardVector() * 60.f + FVector(0, 0, 40), FLinearColor(1.f, 0.85f, 0.5f), uint8(ESutureFx::Parry), 0.f);
			if (From && !Hit.bRanged)
			{
				From->Poise -= 55.f + Hit.Poise;
				From->PoiseDelay = 5.f;
				if (From->Poise <= 0.f)
				{
					From->Poise = From->MaxPoise;
					From->StartAction(ESutureActionType::GuardBreak, NAME_None, (From->GetActorLocation() - GetActorLocation()).Rotation().Yaw);
				}
			}
			return 0.f;
		}
		const float Cost = 8.f + Hit.Poise * 0.55f;
		Stamina -= Cost;
		StaminaDelay = 0.9f;
		Damage *= 1.f - BlockRatio;
		MultiHitFx(GetActorLocation() + GetActorForwardVector() * 50.f + FVector(0, 0, 30), FLinearColor(1.f, 0.7f, 0.35f), uint8(ESutureFx::Block), 0.f);
		if (Stamina <= 0.f)
		{
			Stamina = 0.f;
			bBlocking = false;
			StartAction(ESutureActionType::GuardBreak, NAME_None, Away.Rotation().Yaw);
		}
		PoiseHit = 0.f;
	}

	if (LocalAction.Type == ESutureActionType::GuardBreak) Damage *= 1.35f;
	Damage = FMath::Min(Damage, Health);
	Health -= Damage;
	HitFlash = 1.f;
	MultiHitFx(GetAimLocation() - Away * GetCapsuleComponent()->GetScaledCapsuleRadius(), Hit.Color, uint8(ESutureFx::Hit), Damage, Hit.Attack, From);
	OnDamaged(Damage, From);
	if (Health <= 0.f)
	{
		Health = 0.f;
		Die(From);
		return Damage;
	}

	if (LocalAction.Type == ESutureActionType::Attack && CurrentAttack && CurrentAttack->bArmored) PoiseHit *= 0.35f;
	Poise -= PoiseHit;
	PoiseDelay = 4.f;
	if (Poise <= 0.f)
	{
		Poise = MaxPoise;
		StartAction(IsEnemy() && MaxPoise > 150.f ? ESutureActionType::GuardBreak : ESutureActionType::Stagger, NAME_None, Away.Rotation().Yaw);
	}
	if (Hit.Knockback > 0.f) LaunchCharacter(Away * Hit.Knockback + FVector(0.f, 0.f, 120.f), true, false);
	return Damage;
}

void ASutureCharacter::Die(ASutureCharacter* Killer)
{
	bBlocking = false;
	StartAction(ESutureActionType::Death, NAME_None, GetActorRotation().Yaw);
}

void ASutureCharacter::MultiHitFx_Implementation(FVector_NetQuantize At, FLinearColor Color, uint8 Kind, float Amount, FName Attack, ASutureCharacter* From)
{
	HitFlash = Kind == uint8(ESutureFx::Hit) ? 1.f : HitFlash;
	if (Kind == uint8(ESutureFx::Parry)) LastParry = GetWorld()->GetTimeSeconds();
	const FSutureAttackRow* Row = Attack.IsNone() ? nullptr : USutureData::Get(this)->Attack(Attack);
	if (Kind == uint8(ESutureFx::Hit) && Row)
	{
		// Both bodies hang for an instant: this is what gives weight to a blow.
		const float Hold = FMath::GetMappedRangeValueClamped(FVector2D(10.f, 80.f), FVector2D(0.045f, 0.12f), Row->PoiseDamage);
		Freeze(Hold);
		if (From && Row->Type != ESutureAttackType::Projectile && Row->Type != ESutureAttackType::Area) From->Freeze(Hold);
		FSutureSpell::Hit(this, Attack, *Row, At, (GetActorLocation() - FVector(At)).GetSafeNormal2D(), Amount);
		return;
	}
	USutureFxLib::Burst(this, ESutureFx(Kind), At, Color, 1.f);
}
