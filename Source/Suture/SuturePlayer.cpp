#include "SuturePlayer.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureLife.h"
#include "SutureWorld.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "NavigationInvokerComponent.h"
#include "Net/UnrealNetwork.h"

ASuturePlayer::ASuturePlayer(const FObjectInitializer& Init) : Super(Init)
{
	Arm = CreateDefaultSubobject<USpringArmComponent>("Arm");
	Arm->SetupAttachment(GetCapsuleComponent());
	Arm->SetRelativeLocation(FVector(0.f, 0.f, 62.f));
	Arm->TargetArmLength = 370.f;
	Arm->SocketOffset = FVector(0.f, 28.f, 24.f);
	Arm->bUsePawnControlRotation = true;
	Arm->bEnableCameraLag = true;
	Arm->CameraLagSpeed = 14.f;
	Arm->ProbeSize = 14.f;
	Camera = CreateDefaultSubobject<UCameraComponent>("Camera");
	Camera->SetupAttachment(Arm);
	Camera->SetFieldOfView(78.f);
	UNavigationInvokerComponent* Invoker = CreateDefaultSubobject<UNavigationInvokerComponent>("Invoker");
	Invoker->SetGenerationRadii(3000.f, 4000.f);

	bUseControllerRotationYaw = false;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->JumpZVelocity = 480.f;
	GetMesh()->bEnableUpdateRateOptimizations = false;
	SetNetUpdateFrequency(60.f);
	bAlwaysRelevant = true;
}

void ASuturePlayer::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASuturePlayer, Flasks);
	DOREPLIFETIME(ASuturePlayer, MaxFlasks);
	DOREPLIFETIME_CONDITION(ASuturePlayer, bSprinting, COND_SkipOwner);
}

void ASuturePlayer::BeginPlay()
{
	Super::BeginPlay();
	SafeSpot = GetActorLocation();
	ApplyProfile(HasAuthority());
}

void ASuturePlayer::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	ApplyProfile(true);
}

void ASuturePlayer::OnRep_PlayerState()
{
	Super::OnRep_PlayerState();
	ApplyProfile(false);
}

void ASuturePlayer::Wear(const FSutureClassRow& Row, FName Class)
{
	ClassRow = &Row;
	BaseSpeed = Row.MoveSpeed;
	if (LoadedClass == Class) return;
	LoadedClass = Class;
	GetMesh()->SetSkeletalMesh(LoadBody(Row.Mesh));
	WeaponMesh->SetStaticMesh(Row.Weapon.LoadSynchronous());
	OffhandMesh->SetStaticMesh(Row.Offhand.LoadSynchronous());
	LoadLoco(Row.Loco);
	// The materials of the old body do not fit the new one.
	SutureSkins::Apply(GetMesh(), WeaponMesh, OffhandMesh, Class, Skin);
}

void ASuturePlayer::PreviewSkin(const FSutureSkin& In)
{
	if (Skin == In) return;
	Skin = In;
	SutureSkins::Apply(GetMesh(), WeaponMesh, OffhandMesh, LoadedClass, Skin);
}

void ASuturePlayer::ShowAs(FName Class, const FSutureSkin& In)
{
	// Films and tests write the appearance after the name: Chevalier@1.2.3.4.5.6.7.1
	if (FString Name, Look; Class.ToString().Split(TEXT("@"), &Name, &Look)) { ShowAs(FName(*Name), FSutureSkin::Parse(Look.Replace(TEXT("."), TEXT(",")))); return; }
	const FSutureClassRow* Row = USutureData::Get(this)->Class(Class);
	if (!Row) return;
	Wear(*Row, Class);
	PreviewSkin(In);
	Power = Row->Power;
	Health = MaxHealth = Row->Health;
	Stamina = MaxStamina = Row->Stamina;
	Focus = MaxFocus = Row->Focus;
	// Nobody controls this one, but it still walks.
	GetCharacterMovement()->bRunPhysicsWithNoController = true;
}

void ASuturePlayer::ShowAttack(FName Attack, float Yaw)
{
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Attack);
	if (!A || !HasAuthority()) return;
	const FVector Dir = FRotator(0.f, Yaw, 0.f).Vector();
	AimPoint = GetActorLocation() + Dir * (A->Type == ESutureAttackType::Projectile ? 1600.f : 330.f);
	StartAction(ESutureActionType::Attack, Attack, Yaw);
}

void ASuturePlayer::ApplyProfile(bool bRefill)
{
	const ASuturePlayerState* PS = GetPlayerState<ASuturePlayerState>();
	if (!PS) return;
	const FSutureProfile& P = PS->Profile;
	const FSutureClassRow* Row = USutureData::Get(this)->Class(P.Class);
	if (!Row) return;
	Wear(*Row, P.Class);
	PreviewSkin(P.Skin);
	BlockRatio = Row->Block;
	Defense = Row->Defense;
	Power = Row->Power * (1.f + 0.05f * P.Power) * (P.Has(SutureRelic::Strength) ? 1.08f : 1.f);
	MaxPoise = Row->Poise;
	if (HasAuthority())
	{
		const float Ratio = MaxHealth > 0.f ? Health / MaxHealth : 1.f;
		MaxHealth = Row->Health * (1.f + 0.06f * P.Vitality) * (P.Has(SutureRelic::Life) ? 1.1f : 1.f);
		MaxStamina = Row->Stamina * (1.f + 0.03f * P.Endurance) * (P.Has(SutureRelic::Breath) ? 1.1f : 1.f);
		MaxFocus = Row->Focus * (1.f + 0.05f * P.Will) * (P.Has(SutureRelic::Mind) ? 1.1f : 1.f);
		MaxFlasks = Row->Flasks + (P.Has(SutureRelic::Flask) ? 1 : 0);
		Health = bRefill ? MaxHealth : MaxHealth * Ratio;
		if (bRefill)
		{
			Stamina = MaxStamina;
			Focus = MaxFocus;
			Poise = MaxPoise;
			Flasks = MaxFlasks;
		}
	}
}

float ASuturePlayer::GetParryWindow() const
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	const float Ping = GetPlayerState() ? FMath::Min(GetPlayerState()->GetPingInMilliseconds() * 0.0005f, 0.08f) : 0.f;
	return (GS ? GS->Difficulty.ParryWindow : 0.2f) + Ping;
}

float ASuturePlayer::GetDesiredSpeed() const
{
	const float Speed = Super::GetDesiredSpeed();
	return bSprinting && LocalAction.Type == ESutureActionType::None && !bBlocking ? Speed * 1.4f : Speed;
}

// --- Input -----------------------------------------------------------------

void ASuturePlayer::Move(const FVector2D& Axis)
{
	MoveAxis = Axis;
	MoveAxisTime = GetWorld()->GetTimeSeconds();
	if (!IsAlive() || !Controller) return;
	if (IsBusy() && LocalAction.Type != ESutureActionType::Heal) return;
	const FRotationMatrix Yaw(FRotator(0.f, GetControlRotation().Yaw, 0.f));
	AddMovementInput(Yaw.GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(Yaw.GetUnitAxis(EAxis::Y), Axis.X);
}

void ASuturePlayer::Look(const FVector2D& Axis)
{
	if (LockTarget.IsValid()) return;
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

float ASuturePlayer::ChooseYaw(bool bUseInput) const
{
	const bool bMoving = GetWorld()->GetTimeSeconds() - MoveAxisTime < 0.12f && MoveAxis.SizeSquared() > 0.04f;
	const float InputYaw = GetControlRotation().Yaw + FMath::RadiansToDegrees(FMath::Atan2(MoveAxis.X, MoveAxis.Y));
	if (bUseInput) return bMoving ? InputYaw : GetActorRotation().Yaw + 180.f;
	if (LockTarget.IsValid()) return (LockTarget->GetActorLocation() - GetActorLocation()).Rotation().Yaw;
	if (ClassRow && ClassRow->bRanged) return GetControlRotation().Yaw;
	return bMoving ? InputYaw : GetActorRotation().Yaw;
}

FVector ASuturePlayer::ChooseAim(const FSutureAttackRow& Row) const
{
	if (LockTarget.IsValid()) return LockTarget->GetAimLocation() + (Row.Speed > 0.f ? LockTarget->GetVelocity() * 0.08f : FVector::ZeroVector);
	const FVector From = Camera->GetComponentLocation();
	const FVector Dir = GetControlRotation().Vector();
	const float Reach = Row.Type == ESutureAttackType::Projectile ? 6000.f : FMath::Max(Row.Range, Row.Lunge);
	FHitResult Hit;
	FCollisionQueryParams Query(NAME_None, false, this);
	if (Row.Type == ESutureAttackType::Projectile)
	{
		return GetWorld()->LineTraceSingleByChannel(Hit, From + Dir * 380.f, From + Dir * Reach, ECC_Visibility, Query) ? Hit.Location : From + Dir * Reach;
	}
	return GetActorLocation() + FRotator(0.f, ChooseYaw(false), 0.f).Vector() * Reach;
}

bool ASuturePlayer::CanAct(bool bDodge) const
{
	if (!IsAlive() || GetCharacterMovement()->IsFalling()) return false;
	if (!IsBusy()) return true;
	// The end of an attack can be cancelled into a dodge or into the next blow.
	if (LocalAction.Type == ESutureActionType::Attack && CurrentAttack)
	{
		const float Free = CurrentAttack->Windup + CurrentAttack->Active + CurrentAttack->Recovery * (bDodge ? 0.35f : 0.6f);
		return ActionElapsed >= Free || (bDodge && ActionElapsed < CurrentAttack->Windup * 0.35f);
	}
	return LocalAction.Type == ESutureActionType::Dodge && ActionElapsed > 0.5f;
}

void ASuturePlayer::Request(ESutureInput Input)
{
	if (TryNow(Input)) { Buffered = ESutureInput::None; return; }
	Buffered = Input;
	BufferUntil = GetWorld()->GetTimeSeconds() + 0.4f;
}

bool ASuturePlayer::StartAttack(FName Attack)
{
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Attack);
	if (!A) return false;
	if (Stamina <= 1.f || Focus < A->Focus || GetCooldown(Attack) > 0.f) return false;
	const float Yaw = ChooseYaw(false);
	const FVector Aim = ChooseAim(*A);
	AimPoint = Aim;
	CooldownEnds.Add(Attack, GetWorld()->GetTimeSeconds() + A->Cooldown);
	if (!HasAuthority())
	{
		FSutureAction Local;
		Local.Type = ESutureActionType::Attack;
		Local.Attack = Attack;
		Local.Yaw = Yaw;
		BeginLocalAction(Local);
	}
	ServerAttack(Attack, Yaw, Aim);
	return true;
}

bool ASuturePlayer::TryNow(ESutureInput Input)
{
	if (!ClassRow || !CanAct(Input == ESutureInput::Dodge)) return false;
	const float Now = GetWorld()->GetTimeSeconds();
	switch (Input)
	{
	case ESutureInput::Light:
	{
		if (ClassRow->Light.IsEmpty()) return false;
		if (Now > ComboUntil) Combo = 0;
		const FName Id = ClassRow->Light[Combo % ClassRow->Light.Num()];
		if (!StartAttack(Id)) return false;
		++Combo;
		ComboUntil = Now + USutureData::Get(this)->Attack(Id)->TotalTime() + 0.45f;
		return true;
	}
	case ESutureInput::Heavy: return StartAttack(ClassRow->Heavy);
	case ESutureInput::SkillA: return StartAttack(ClassRow->SkillA);
	case ESutureInput::SkillB: return StartAttack(ClassRow->SkillB);
	case ESutureInput::Dodge:
	{
		if (Stamina <= 1.f) return false;
		const float Yaw = ChooseYaw(true);
		if (!HasAuthority())
		{
			FSutureAction Local;
			Local.Type = ESutureActionType::Dodge;
			Local.Yaw = Yaw;
			BeginLocalAction(Local);
		}
		ServerDodge(Yaw);
		return true;
	}
	case ESutureInput::Heal:
	{
		if (Flasks <= 0) return false;
		if (!HasAuthority())
		{
			FSutureAction Local;
			Local.Type = ESutureActionType::Heal;
			BeginLocalAction(Local);
		}
		ServerHeal();
		return true;
	}
	default: return false;
	}
}

void ASuturePlayer::SetGuard(bool bUp)
{
	bWantGuard = bUp;
	if (!HasAuthority()) bBlocking = bUp && IsAlive();
	ServerGuard(bUp);
}

void ASuturePlayer::SetSprint(bool bOn)
{
	if (bSprinting == bOn) return;
	bSprinting = bOn;
	if (!HasAuthority()) ServerSprint(bOn);
}

float ASuturePlayer::GetCooldown(FName Attack) const
{
	return FMath::Max(0.f, CooldownEnds.FindRef(Attack) - GetWorld()->GetTimeSeconds());
}

void ASuturePlayer::ToggleLock()
{
	if (LockTarget.IsValid()) { LockTarget.Reset(); return; }
	SwitchLock(0.f);
}

void ASuturePlayer::SwitchLock(float Direction)
{
	ASutureCharacter* Best = nullptr;
	float BestScore = MAX_flt;
	const FRotator View = GetControlRotation();
	const float CurrentYaw = LockTarget.IsValid() ? (LockTarget->GetActorLocation() - GetActorLocation()).Rotation().Yaw : View.Yaw;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsAlive() || It->bDormant || (Direction != 0.f && *It == LockTarget)) continue;
		const FVector To = It->GetActorLocation() - GetActorLocation();
		const float D = To.Size();
		if (D > 2600.f) continue;
		const float Delta = FMath::FindDeltaAngleDegrees(CurrentYaw, To.Rotation().Yaw);
		if (Direction != 0.f && Delta * Direction <= 0.f) continue;
		if (Direction == 0.f && FMath::Abs(Delta) > 75.f) continue;
		FHitResult Wall;
		if (GetWorld()->LineTraceSingleByObjectType(Wall, GetAimLocation(), It->GetAimLocation(), FCollisionObjectQueryParams(ECC_WorldStatic))) continue;
		const float Score = FMath::Abs(Delta) * 12.f + D * 0.5f;
		if (Score < BestScore) { BestScore = Score; Best = *It; }
	}
	if (Best) LockTarget = Best;
}

ASutureAnchor* ASuturePlayer::FindAnchor() const
{
	for (TActorIterator<ASutureAnchor> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 320.f) return *It;
	}
	return nullptr;
}

ASutureNpc* ASuturePlayer::FindNpc() const
{
	for (TActorIterator<ASutureNpc> It(GetWorld()); It; ++It) if (FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 330.f) return *It;
	return nullptr;
}

ASutureFind* ASuturePlayer::FindObject() const
{
	for (TActorIterator<ASutureFind> It(GetWorld()); It; ++It) if (FVector::Dist(It->GetActorLocation(), GetActorLocation()) < 330.f && It->CanTake()) return *It;
	return nullptr;
}

void ASuturePlayer::Interact()
{
	if (!IsAlive()) return;
	if (LocalAction.Type == ESutureActionType::Rest) { ServerStand(); return; }
	if (IsBusy()) return;
	if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(GetController()))
	{
		if (PC->NextLine()) return;
		if (ASutureFind* F = FindObject()) { PC->ServerTake(F); return; }
		if (ASutureNpc* N = FindNpc()) { PC->ServerTalk(N); return; }
	}
	if (ASutureAnchor* A = FindAnchor()) ServerRest(A);
}

// --- Server ----------------------------------------------------------------

void ASuturePlayer::ServerAttack_Implementation(FName Attack, float Yaw, FVector_NetQuantize Aim)
{
	const FSutureAttackRow* A = USutureData::Get(this)->Attack(Attack);
	const bool bOwned = ClassRow && (ClassRow->Light.Contains(Attack) || Attack == ClassRow->Heavy || Attack == ClassRow->SkillA || Attack == ClassRow->SkillB);
	const bool bBlocked = LocalAction.Type == ESutureActionType::Stagger || LocalAction.Type == ESutureActionType::GuardBreak || LocalAction.Type == ESutureActionType::Rest;
	if (!A || !bOwned || !IsAlive() || bBlocked || Focus < A->Focus)
	{
		ClientReject();
		return;
	}
	Stamina = FMath::Max(0.f, Stamina - A->Stamina);
	StaminaDelay = A->Windup + A->Active + 0.45f;
	Focus -= A->Focus;
	bBlocking = false;
	AimPoint = Aim;
	StartAction(ESutureActionType::Attack, Attack, Yaw);
}

void ASuturePlayer::ServerDodge_Implementation(float Yaw)
{
	if (!IsAlive() || LocalAction.Type == ESutureActionType::Stagger || LocalAction.Type == ESutureActionType::GuardBreak || LocalAction.Type == ESutureActionType::Rest)
	{
		ClientReject();
		return;
	}
	Stamina = FMath::Max(0.f, Stamina - 18.f);
	StaminaDelay = 0.75f;
	bBlocking = false;
	StartAction(ESutureActionType::Dodge, NAME_None, Yaw);
}

void ASuturePlayer::ServerHeal_Implementation()
{
	if (!IsAlive() || Flasks <= 0 || LocalAction.Type == ESutureActionType::Stagger || LocalAction.Type == ESutureActionType::GuardBreak)
	{
		ClientReject();
		return;
	}
	--Flasks;
	bBlocking = false;
	StartAction(ESutureActionType::Heal, NAME_None, GetActorRotation().Yaw);
}

void ASuturePlayer::ServerGuard_Implementation(bool bUp)
{
	bWantGuard = bUp;
	const bool bNow = bUp && IsAlive() && !IsBusy();
	if (bNow && !bBlocking) BlockStart = GetWorld()->GetTimeSeconds();
	bBlocking = bNow;
}

void ASuturePlayer::ServerSprint_Implementation(bool bOn) { bSprinting = bOn; }

void ASuturePlayer::ServerStrafe_Implementation(bool bOn) { bStrafing = bOn; }

void ASuturePlayer::ServerRest_Implementation(ASutureAnchor* Anchor)
{
	ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>();
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!GM || !Anchor || !IsAlive() || (GS && GS->bInCombat) || FVector::Dist(Anchor->GetActorLocation(), GetActorLocation()) > 450.f) return;
	// Rest with the back to the Anchor, eyes on the road.
	const float Yaw = GM->RoadYaw(Anchor);
	const FVector Road = FRotator(0.f, Yaw, 0.f).Vector();
	if ((GetActorLocation() - Anchor->GetActorLocation()).GetSafeNormal2D().Dot(Road) < 0.2f) TeleportTo(GM->SpawnNear(Anchor, 0).GetLocation(), FRotator(0.f, Yaw, 0.f));
	StartAction(ESutureActionType::Rest, NAME_None, Yaw);
	GM->RestAt(Anchor, this);
}

void ASuturePlayer::ServerStand_Implementation()
{
	if (LocalAction.Type == ESutureActionType::Rest) ClearAction();
}

void ASuturePlayer::ClientReject_Implementation()
{
	if (LocalAction.Type == ESutureActionType::Attack || LocalAction.Type == ESutureActionType::Dodge || LocalAction.Type == ESutureActionType::Heal) ClearAction();
}

void ASuturePlayer::OnActionFinished()
{
	// A guard held through an action comes up as soon as the action ends, without a free parry.
	if (HasAuthority() && bWantGuard && IsAlive())
	{
		bBlocking = true;
		BlockStart = -100.f;
	}
	else if (IsLocallyControlled()) bBlocking = bWantGuard && IsAlive();
}

void ASuturePlayer::OnAttackStrike(const FSutureAttackRow& Row)
{
	if (IsLocallyControlled()) Kick = FMath::Max(Kick, FMath::Clamp(Row.PoiseDamage / 60.f, 0.1f, 1.f));
}

void ASuturePlayer::OnDamaged(float Amount, ASutureCharacter* From)
{
	if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(GetController())) PC->ClientHurt(Amount / FMath::Max(1.f, MaxHealth));
}

void ASuturePlayer::Die(ASutureCharacter* Killer)
{
	Super::Die(Killer);
	bWantGuard = false;
	if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->OnPlayerDied(this, Killer);
}

void ASuturePlayer::FellOutOfWorld(const UDamageType& Type)
{
	if (!HasAuthority()) return;
	GetCharacterMovement()->StopMovementImmediately();
	TeleportTo(SafeSpot + FVector(0, 0, 40), GetActorRotation(), false, true);
	FSutureHit Hit;
	Hit.Origin = GetActorLocation();
	Hit.Damage = MaxHealth * 0.3f;
	if (IsAlive()) ReceiveHit(Hit);
}

void ASuturePlayer::UpdateCamera(float Dt)
{
	Kick = FMath::Max(0.f, Kick - Dt * 6.f);
	Trauma = FMath::Max(0.f, Trauma - Dt * 1.7f);
	const FSutureOptions& Op = USutureGameInstance::Get(this)->Save->Options;
	const float Force = Trauma * Trauma * Op.Shake, Time = GetWorld()->GetTimeSeconds() * 22.f;
	Camera->SetRelativeRotation(FRotator(FMath::PerlinNoise1D(Time) * 2.2f, FMath::PerlinNoise1D(Time + 71.f) * 1.8f, FMath::PerlinNoise1D(Time + 143.f) * 3.2f) * Force);
	Camera->SetRelativeLocation(FVector(0.f, FMath::PerlinNoise1D(Time + 211.f), FMath::PerlinNoise1D(Time + 307.f)) * Force * 16.f);
	// Under a tall boss the view looks up and the arm sinks: the lens always stays 35 cm above the ground.
	const FVector Eye = Arm->GetSocketLocation(USpringArmComponent::SocketName);
	FHitResult Floor;
	float Need = 0.f;
	if (GetWorld()->LineTraceSingleByObjectType(Floor, FVector(Eye.X, Eye.Y, FMath::Max(Eye.Z, GetActorLocation().Z) + 90.f), Eye - FVector(0, 0, 200), FCollisionObjectQueryParams(ECC_WorldStatic)) && !Floor.bStartPenetrating && Floor.ImpactNormal.Z > 0.5f)
		Need = FMath::Clamp(float(Floor.ImpactPoint.Z + 35.f - Eye.Z), 0.f, 400.f);
	Lift = Need > Lift ? Need : FMath::FInterpTo(Lift, Need, Dt, 5.f);
	if (Lift > 0.1f) Camera->AddRelativeLocation(Arm->GetSocketRotation(USpringArmComponent::SocketName).UnrotateVector(FVector(0, 0, Lift)));
	Camera->PostProcessSettings.bOverride_SceneFringeIntensity = true;
	Camera->PostProcessSettings.SceneFringeIntensity = Force * 4.f * Op.Fringe;
	const float Speed = GetVelocity().Size2D();
	Camera->SetFieldOfView(FMath::FInterpTo(Camera->FieldOfView, Op.Fov + (Speed > 560.f ? 6.f : 0.f) - Kick * 1.5f + Force * 7.f, Dt, 8.f));
	const float Usual = 370.f * Op.CameraDistance;
	float Length = Usual;
	if (LockTarget.IsValid())
	{
		if (!LockTarget->IsAlive() || FVector::Dist(LockTarget->GetActorLocation(), GetActorLocation()) > 3600.f)
		{
			const bool bNext = Op.bLockNext || LockTarget->IsAlive();
			LockTarget.Reset();
			if (bNext) SwitchLock(0.f);
		}
		else if (Controller)
		{
			const float Half = LockTarget->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			Length = Usual + FMath::Clamp((Half - 92.f) * 1.1f, 0.f, 420.f);
			FRotator Want = (LockTarget->GetActorLocation() - (GetActorLocation() + FVector(0, 0, 90))).Rotation();
			Want.Pitch = FMath::Clamp(Want.Pitch - 9.f, -38.f, 22.f);
			Want.Roll = 0.f;
			Controller->SetControlRotation(FMath::RInterpTo(Controller->GetControlRotation(), Want, Dt, 9.f));
		}
	}
	Arm->TargetArmLength = FMath::FInterpTo(Arm->TargetArmLength, Length, Dt, 4.f);
}

void ASuturePlayer::Tick(float Dt)
{
	Super::Tick(Dt);
	UCharacterMovementComponent* M = GetCharacterMovement();
	if (IsLocallyControlled())
	{
		if (Buffered != ESutureInput::None)
		{
			if (GetWorld()->GetTimeSeconds() > BufferUntil) Buffered = ESutureInput::None;
			else if (TryNow(Buffered)) Buffered = ESutureInput::None;
		}
		UpdateCamera(Dt);
		const bool bStrafe = LockTarget.IsValid() && !bSprinting;
		if (bStrafing != bStrafe)
		{
			bStrafing = bStrafe;
			if (!HasAuthority()) ServerStrafe(bStrafe);
		}
		if (bSprinting && Stamina <= 1.f) SetSprint(false);
	}
	// While locked on, the pawn turns with the control rotation, which the server also receives.
	M->bOrientRotationToMovement = !bStrafing;
	M->bUseControllerDesiredRotation = bStrafing && !IsBusy();
	if (HasAuthority())
	{
		if (bSprinting && GetVelocity().SizeSquared2D() > 40000.f && !IsBusy() && IsAlive())
		{
			Stamina = FMath::Max(0.f, Stamina - 11.f * Dt);
			StaminaDelay = FMath::Max(StaminaDelay, 0.35f);
		}
		SafeTimer += Dt;
		if (SafeTimer > 1.f && M->IsMovingOnGround()) { SafeTimer = 0.f; SafeSpot = GetActorLocation(); }
	}
}

void ASuturePlayer::AddShake(float Amount)
{
	Trauma = FMath::Clamp(Trauma + Amount, 0.f, 1.f);
	if (ASuturePlayerController* PC = Cast<ASuturePlayerController>(GetController()); PC && PC->IsLocalController()) PC->Rumble(Amount * 1.1f, 0.1f + Amount * 0.25f);
}
