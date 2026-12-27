#include "SutureBossKarkinos.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SutureProjectile.h"
#include "SutureWorld.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Net/UnrealNetwork.h"
#include "Camera/CameraActor.h"
#include "Kismet/KismetSystemLibrary.h"
#include "UnrealClient.h"

using Lib = USutureFxLib;
namespace Sp = SutureSprite;
namespace Sg = SutureSigil;

namespace
{
	const FLinearColor KarkSand(0.30f, 0.235f, 0.16f);
	const FLinearColor KarkPale(0.50f, 0.42f, 0.31f);
	const FLinearColor KarkGold(1.f, 0.70f, 0.24f);
	/** Share of the health of the boss held by each claw. */
	constexpr float KarkClawShare = 0.15f;
	constexpr float KarkBurstRadius = 300.f;
	constexpr float KarkSlamRadius = 300.f;
	constexpr float KarkSlamReach = 330.f;
	constexpr float KarkCrushRadius = 430.f;
	/** Moment of the entrance when it breaks the ground. */
	constexpr float KarkIntroBurst = 0.50f;
	const TCHAR* KarkBones[2][3] = { { TEXT("upper_l"), TEXT("hand_l"), TEXT("finger_l") }, { TEXT("upper_r"), TEXT("hand_r"), TEXT("finger_r") } };

	void KarkDust(const UObject* W, const FVector& Low, float Radius, int32 Count, float Up = 90.f, float Alpha = 0.55f)
	{
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = Count, .At = Low + FVector(0, 0, 20), .Circle = Radius * 0.35f, .Speed0 = Radius * 0.4f, .Speed1 = Radius * 1.3f, .Up = Up, .Life0 = 0.7f, .Life1 = 1.7f, .Size0 = 60.f + Radius * 0.15f, .Size1 = 130.f + Radius * 0.4f, .Drag = 2.5f, .Spin = 30.f, .Alpha = Alpha, .White = 0.f, .Color = KarkPale, .End = KarkSand, .bSmoke = true });
	}
	/** KarkSand and stones thrown up, which fall back. */
	void KarkRocks(const UObject* W, const FVector& Low, float Radius, int32 Count, float Speed)
	{
		Lib::Emit(W, { .Frame = Sp::Rock, .Count = Count, .At = Low + FVector(0, 0, 10), .Box = FVector(Radius * 0.5f, Radius * 0.5f, 0), .Dir = FVector::UpVector, .Cone = 42.f, .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Life0 = 0.8f, .Life1 = 1.7f, .Size0 = 24.f, .Size1 = 9.f, .Gravity = 1500.f, .Spin = 400.f, .White = 0.f, .Floor = float(Low.Z) + 4.f, .Color = KarkSand, .bSmoke = true });
	}
	void KarkBurst(const UObject* W, const FVector& Low, float Radius, float Power)
	{
		if (!Lib::CanShow(W)) return;
		KarkDust(W, Low, Radius, int32(26 * Power), 120.f * Power);
		KarkRocks(W, Low, Radius, int32(34 * Power), 900.f * Power);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(W, Low))
		{
			Fx->Mark({ .Frame = Sg::Cracks, .Radius = Radius * 1.15f, .Life = 3.f, .Reveal = 0.05f, .Out = 0.6f, .Power = 0.8f, .Dark = 0.6f, .Color = KarkSand, .Core = KarkPale });
			Fx->Shape({ .At = FVector(0, 0, 16), .Size0 = FVector(Radius / 260.f), .Size1 = FVector(Radius / 100.f), .Ease = 0.4f, .Life = 0.45f, .Out = 0.3f, .Power = 1.2f, .Color = KarkPale, .Core = KarkPale });
		}
	}
	const FBossShow KarkShow = { "Karkinos", NAME_None, KarkIntroBurst, "Karkinos_Burst", 2.2f, 1.4f, {
		{ 0.30f, FVector(2.5f, -1.2f, 0.32f), FVector(1.9f, -0.8f, 0.26f), 50, 44, 0.f, 0.f },
		{ 0.58f, FVector(1.9f, 1.7f, 1.15f), FVector(2.3f, 1.4f, 0.75f), 60, 58, 0.f, 0.5f },
		{ 1.00f, FVector(2.2f, -0.25f, 0.18f), FVector(2.9f, 0.35f, 0.42f), 62, 58, 0.9f, 0.8f } } };
}

// --- Pieces --------------------------------------------------------------------------------------

ASutureKarkPiece::ASutureKarkPiece()
{
	PrimaryActorTick.bCanEverTick = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetMobility(EComponentMobility::Movable);
}

ASutureKarkPiece* ASutureKarkPiece::Throw(UWorld* World, const TCHAR* Name, const FTransform& From, const FVector& Velocity, float Rest)
{
	const FString Path = FString::Printf(TEXT("/Game/Meshes/World/SM_Karkinos_%s.SM_Karkinos_%s"), Name, Name);
	UStaticMesh* M = FApp::CanEverRender() ? LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet) : nullptr;
	if (!M) return nullptr;
	ASutureKarkPiece* P = World->SpawnActor<ASutureKarkPiece>(ASutureKarkPiece::StaticClass(), From);
	if (!P) return nullptr;
	P->Mesh->SetStaticMesh(M);
	P->Velocity = Velocity;
	P->Rest = Rest;
	P->bFlying = !Velocity.IsZero();
	P->Spin = P->bFlying ? FRotator(FMath::FRandRange(120.f, 220.f), FMath::FRandRange(-160.f, 160.f), 0.f) : FRotator::ZeroRotator;
	return P;
}

void ASutureKarkPiece::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bFlying) return;
	Velocity.Z -= 1500.f * Dt;
	AddActorWorldRotation(Spin * Dt);
	FVector At = GetActorLocation() + Velocity * Dt;
	const FVector Low = Lib::Ground(this, At + FVector(0, 0, 150));
	if (Velocity.Z < 0.f && At.Z < Low.Z + Rest)
	{
		At.Z = Low.Z + Rest;
		KarkDust(this, Low, 150.f, 8);
		Lib::Sound(this, "Karkinos_Step", At, 1.f, 0.6f);
		Lib::Shake(this, At, 0.25f, 1400.f);
		if (Velocity.Z > -350.f)
		{
			// Lies flat on the ground for the rest of the fight.
			bFlying = false;
			SetActorRotation(FRotator(0.f, GetActorRotation().Yaw, 0.f));
		}
		Velocity *= FVector(0.45f, 0.45f, -0.3f);
		Spin *= 0.35f;
	}
	SetActorLocation(At);
}

// --- Geysers -------------------------------------------------------------------------------------

ASutureKarkGeyser::ASutureKarkGeyser()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	InitialLifeSpan = 5.f;
}

void ASutureKarkGeyser::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureKarkGeyser, Delay, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureKarkGeyser, Radius, COND_InitialOnly);
}

void ASutureKarkGeyser::Tick(float Dt)
{
	Super::Tick(Dt);
	if (bDone) return;
	const FVector At = GetActorLocation();
	if (!bShown)
	{
		bShown = true;
		Lib::Burst(this, ESutureFx::Telegraph, At, KarkGold, Radius / 100.f, FRotator::ZeroRotator, Delay);
	}
	Age += Dt;
	if (Age < Delay)
	{
		if (Age > NextPuff)
		{
			NextPuff = Age + 0.12f;
			KarkRocks(this, At, Radius * 0.6f, 3, 260.f + 300.f * Age / Delay);
			KarkDust(this, At, Radius * 0.5f, 1, 40.f, 0.35f);
		}
		return;
	}
	bDone = true;
	KarkBurst(this, At, Radius, 0.8f);
	Lib::Emit(this, { .Frame = Sp::SmokeB, .Count = 16, .At = At, .Box = FVector(40, 40, 0), .Dir = FVector::UpVector, .Cone = 7.f, .Speed0 = 500.f, .Speed1 = 1500.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 70.f, .Size1 = 210.f, .Gravity = 900.f, .Drag = 1.2f, .Alpha = 0.7f, .White = 0.f, .Color = KarkPale, .End = KarkSand, .bSmoke = true });
	Lib::Sound(this, "Karkinos_Geyser", At, 0.9f, FMath::FRandRange(0.9f, 1.1f));
	Lib::Shake(this, At, 0.3f, 900.f);
	if (HasAuthority())
	{
		if (const ASutureEnemy* B = Cast<ASutureEnemy>(GetOwner()); B && B->IsAlive() && B->GetLogic()) B->GetLogic()->HurtCircle(At, Radius, "Kark_11");
		SetLifeSpan(0.6f);
	}
}

// --- Rules ---------------------------------------------------------------------------------------

void USutureBossKarkinos::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossKarkinos, Claws);
	DOREPLIFETIME(USutureBossKarkinos, Dig);
}

FVector USutureBossKarkinos::Feet() const
{
	const ASutureEnemy* B = Boss();
	return B->GetActorLocation() - FVector(0, 0, B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

void USutureBossKarkinos::OnSetup()
{
	bReady = true;
	// The server reads the place of the claws, even when it draws nothing.
	Boss()->GetMesh()->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	FString Side;
	if (FParse::Value(FCommandLine::Get(), TEXT("KarkBrittle="), Side)) { if (Side.Contains(TEXT("L"))) Brittle[0] = 12.f; if (Side.Contains(TEXT("R"))) Brittle[1] = 12.f; }
	bTestDig = FParse::Param(FCommandLine::Get(), TEXT("KarkDig"));
	bTestEdge = FParse::Param(FCommandLine::Get(), TEXT("KarkEdge"));
	bTestShow = FParse::Param(FCommandLine::Get(), TEXT("KarkShow")) && FApp::CanEverRender();
	ShowBroken(false);
}

void USutureBossKarkinos::EndPlay(const EEndPlayReason::Type Reason)
{
	for (const TWeakObjectPtr<AActor>& P : Pieces) if (P.IsValid()) P->Destroy();
	if (Mound.IsValid()) Mound->Destroy();
	if (GetOwner() && GetOwner()->HasAuthority() && GetWorld()) for (TActorIterator<ASutureKarkGeyser> It(GetWorld()); It; ++It) if (It->GetOwner() == GetOwner()) It->Destroy();
	Super::EndPlay(Reason);
}

void USutureBossKarkinos::OnFight()
{
	NextDig = GetWorld()->GetTimeSeconds() + (bTestDig ? 7.f : 17.f);
}

const FBossShow* USutureBossKarkinos::GetShow() const { return &KarkShow; }

// Claws ---------------------------------------------------------------------------------------------

int32 USutureBossKarkinos::ClawInTheWay(const FVector& From) const
{
	const ASutureEnemy* B = Boss();
	const USkeletalMeshComponent* M = B->GetMesh();
	auto Flat = [](FVector V) { V.Z = 0.f; return V; };
	const FVector A = Flat(From), Heart = Flat(B->GetActorLocation());
	int32 Best = -1;
	float Nearest = 80.f;
	for (int32 i = 0; i < 2; ++i)
	{
		FVector Low, High;
		if (!HasClaw(i)) continue;
		if (M->DoesSocketExist(KarkBones[i][1])) { Low = M->GetSocketLocation(KarkBones[i][1]); High = M->GetSocketLocation(KarkBones[i][2]); }
		else
		{
			// A body without claw bones: the claws are where the model would hold them.
			const FVector Side = B->GetActorRightVector() * (i ? 1.f : -1.f);
			Low = Heart + B->GetActorForwardVector() * 190.f + Side * 210.f;
			High = Heart + B->GetActorForwardVector() * 300.f + Side * 100.f;
		}
		FVector P, Q;
		FMath::SegmentDistToSegmentSafe(A, Heart, Flat(Low), Flat(High), P, Q);
		const float D = FVector::Dist(P, Q);
		if (D < Nearest) { Nearest = D; Best = i; }
	}
	return Best;
}

void USutureBossKarkinos::OnHit(FSutureHit& Hit)
{
	ASutureEnemy* B = Boss();
	if (!B->IsAlive() || B->IsInvulnerable()) return;
	if (Dig != EKarkDig::Above) { Hit.Damage = Hit.Poise = Hit.Knockback = 0.f; return; }
	const float Now = GetWorld()->GetTimeSeconds();
	const float Raw = Hit.Damage;
	if (B->GetLocalAction().Attack == "Kark_15") { Hit.Damage *= 0.3f; Hit.Poise = 0.f; return; }
	const int32 Side = ClawInTheWay(Hit.Origin);
	if (Now < OpenUntil) Hit.Damage *= 1.3f;
	if (Side >= 0)
	{
		// The claw takes the blow; the crab only feels half of it.
		Hit.Damage *= 0.5f;
		Hit.Poise *= 0.6f;
		ClawHealth[Side] -= Raw * Brittle[Side] / FMath::Max(1.f, B->MaxHealth * KarkClawShare);
		if (ClawHealth[Side] <= 0.f) Break(Side);
		else { Claws[Side] = uint8(FMath::Clamp(FMath::CeilToInt(ClawHealth[Side] * 255.f), 1, 255)); OnRep_Claws(); }
		return;
	}
	const FVector To = (Hit.Origin - B->GetActorLocation()).GetSafeNormal2D();
	if (bOpen && FVector::DotProduct(To, B->GetActorForwardVector()) < -0.3f)
	{
		Hit.Damage *= 1.5f;
		B->MultiHitFx(B->GetActorLocation() - B->GetActorForwardVector() * 90.f + FVector(0, 0, 90), KarkGold, uint8(ESutureFx::Hit), 0.f);
	}
}

void USutureBossKarkinos::Break(int32 Side)
{
	const float Now = GetWorld()->GetTimeSeconds();
	ClawHealth[Side] = 0.f;
	Claws[Side] = 0;
	OpenUntil = Now + 6.f;
	HeldUntil = Now + 2.6f;
	// The stagger starts on the next frame, outside of the blow that broke the claw.
	bReel = true;
	OnRep_Claws();
	GetOwner()->ForceNetUpdate();
	UE_LOG(LogSuture, Display, TEXT("[KARK] %s claw broken, health of the boss %.0f/%.0f"), Side ? TEXT("right") : TEXT("left"), Boss()->Health, Boss()->MaxHealth);
}

void USutureBossKarkinos::OnRep_Claws() { if (bReady) ShowBroken(true); }

void USutureBossKarkinos::ShowBroken(bool bLoud)
{
	ASutureEnemy* B = Boss();
	USkeletalMeshComponent* M = B->GetMesh();
	for (int32 i = 0; i < 2; ++i)
	{
		if (HasClaw(i) || bTorn[i]) continue;
		bTorn[i] = true;
		const TCHAR* Fore = i ? TEXT("fore_r") : TEXT("fore_l");
		const FTransform At = M->DoesSocketExist(Fore) ? M->GetSocketTransform(Fore) : FTransform(B->GetActorLocation());
		const FVector Hand = M->DoesSocketExist(KarkBones[i][1]) ? M->GetSocketLocation(KarkBones[i][1]) : B->GetActorLocation();
		M->HideBoneByName(Fore, PBO_None);
		if (bLoud && Lib::CanShow(this))
		{
			const FVector Out = B->GetActorRightVector() * (i ? 1.f : -1.f);
			Drop(ASutureKarkPiece::Throw(GetWorld(), i ? TEXT("ClawR") : TEXT("ClawL"), FTransform(B->GetActorRotation() + FRotator(0, -90, 0), At.GetLocation()), Out * 420.f + B->GetActorForwardVector() * 160.f + FVector(0, 0, 620), 34.f));
			Lib::Burst(this, ESutureFx::Explosion, At.GetLocation(), KarkGold, 1.6f);
			Lib::Emit(this, { .Frame = Sp::Splat, .Count = 34, .At = At.GetLocation(), .Dir = Out + FVector(0, 0, 0.6f), .Cone = 55.f, .Speed0 = 150.f, .Speed1 = 900.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 40.f, .Size1 = 16.f, .Gravity = 1300.f, .Alpha = 0.9f, .White = 0.f, .Color = FLinearColor(0.03f, 0.10f, 0.12f), .bSmoke = true });
			KarkRocks(this, Hand - FVector(0, 0, 40), 120.f, 26, 800.f);
			for (int32 k = 0; k < 5; ++k) Lib::Beam(this, At.GetLocation(), Hand + FMath::VRand() * 120.f, KarkGold, 3.f, 0.5f, 25.f, k * 0.03f);
			Lib::Sound(this, "Karkinos_Break", At.GetLocation(), 1.f);
			Lib::Shake(this, At.GetLocation(), 0.8f, 2200.f);
		}
	}
	// Without claws it carries itself lower, on the defensive.
	if (bTorn[0] && bTorn[1]) if (UAnimSequence* Low = LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Anims/A_Karkinos_IdleHurt.A_Karkinos_IdleHurt"), nullptr, LOAD_NoWarn | LOAD_Quiet)) B->LocoSet.Idle = Low;
	if (!bLoud || !Lib::CanShow(this)) return;
	const float Now = GetWorld()->GetTimeSeconds();
	if (Now < NextStep) return;
	NextStep = Now + 0.1f;
	Lib::Sound(this, "Karkinos_Shell", B->GetActorLocation(), 0.7f, FMath::FRandRange(0.9f, 1.15f));
}

void USutureBossKarkinos::Drop(AActor* Piece) { if (Piece) Pieces.Add(Piece); }

// Phase 2 -------------------------------------------------------------------------------------------

void USutureBossKarkinos::OnPhase(int32 Phase)
{
	if (Phase < 2 || bSecond) return;
	bSecond = true;
	RageTime = 0.f;
	// The server plays the scene; the shell bursts at the blow of its clip, on every machine.
	bRage = Boss()->HasAuthority();
	if (bRage) HeldUntil = GetWorld()->GetTimeSeconds() + 1.f;
}

void USutureBossKarkinos::OpenShell()
{
	if (bOpen) return;
	bOpen = true;
	ASutureEnemy* B = Boss();
	USkeletalMeshComponent* M = B->GetMesh();
	const FVector At = M->DoesSocketExist(TEXT("lid")) ? M->GetSocketLocation(TEXT("lid")) : B->GetActorLocation() + FVector(0, 0, 100);
	M->HideBoneByName(TEXT("lid"), PBO_None);
	if (B->HasAuthority()) NextDig = GetWorld()->GetTimeSeconds() + 6.f;
	if (!Lib::CanShow(this)) return;
	Drop(ASutureKarkPiece::Throw(GetWorld(), TEXT("Lid"), FTransform(B->GetActorRotation() + FRotator(0, -90, 0), At), B->GetActorForwardVector() * -480.f + FVector(0, 0, 780), 22.f));
	Lib::Emit(this, { .Frame = Sp::Streak, .Count = 60, .At = At, .Speed0 = 200.f, .Speed1 = 1200.f, .Up = 300.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 12.f, .Size1 = 3.f, .Gravity = 900.f, .Stretch = 0.03f, .Color = KarkGold });
	KarkRocks(this, At, 150.f, 30, 900.f);
	KarkDust(this, Ground(At), 420.f, 26, 60.f, 0.45f);
	Lib::Sound(this, "Karkinos_Break", At, 1.f, 0.75f);
	Lib::Sound(this, "Karkinos_Cry", At, 1.f);
	Lib::Shake(this, At, 1.f, 2600.f);
}

/** Server: true when the target stands within an angle of the front. */
bool USutureBossKarkinos::InFront(float Degrees) const
{
	const ASutureCharacter* T = Target();
	if (!T) return false;
	const FVector To = (T->GetActorLocation() - Boss()->GetActorLocation()).GetSafeNormal2D();
	return FVector::DotProduct(To, Boss()->GetActorForwardVector()) > FMath::Cos(FMath::DegreesToRadians(Degrees));
}

/** Server: what the crab does by itself, outside of its pool: scene, second blows, back legs. */
void USutureBossKarkinos::Follow()
{
	ASutureEnemy* B = Boss();
	const float Now = GetWorld()->GetTimeSeconds();
	const ASutureCharacter* T = Target();
	if (B->IsBusy() || Dig != EKarkDig::Above) return;
	if (bRage) { bRage = false; Next = NAME_None; B->StartAction(ESutureActionType::Attack, "Kark_15", B->GetActorRotation().Yaw); return; }
	if (Now < HeldUntil || !T || !T->IsAlive()) return;
	const float Far = FVector::Dist2D(T->GetActorLocation(), B->GetActorLocation());
	if (!Next.IsNone())
	{
		const FName Then = Next;
		Next = NAME_None;
		const bool bCan = Then == "Kark_12" ? HasClaw(0) : Then == "Kark_13" ? HasClaw(1) : true;
		if (bCan && Far < 760.f && InFront(80.f)) { B->Use(Then); return; }
	}
	// Somebody stays behind the open back.
	if (Now > NextKick && Far < 470.f && !InFront(115.f))
	{
		NextKick = Now + (bOpen ? 5.f : 7.f);
		B->StartAction(ESutureActionType::Attack, "Kark_14", B->GetActorRotation().Yaw);
	}
}

/** Test only (-KarkShow): plays every blow twice, seen from the side then by the player, eight pictures each. */
void USutureBossKarkinos::ShowBlows(float Dt)
{
	static const int32 Order[] = { 1, 2, 12, 13, 3, 4, 5, 8, 9, 10, 11, 14, 6, 1, 2, 12, 13, 3, 4, 5, 8, 9, 10, 11, 6, 15 };
	ASutureEnemy* B = Boss();
	ASutureCharacter* T = Target();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!T || !PC) return;
	T->Health = T->MaxHealth;
	B->Health = B->MaxHealth;
	if (!ShowCamera) ShowCamera = GetWorld()->SpawnActor<ACameraActor>();
	const bool bSide = ShowStep < 13 || ShowStep >= 25;
	ShowTime += Dt;
	const FSutureAttackRow* Row = ShowStep >= 0 ? USutureData::Get(this)->Attack(*FString::Printf(TEXT("Kark_%d"), Order[ShowStep])) : nullptr;
	if (!Row || (ShowTime > Row->Windup + 1.9f && !B->IsBusy() && Dig == EKarkDig::Above))
	{
		if (++ShowStep >= UE_ARRAY_COUNT(Order)) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); ShowStep = 0; return; }
		ShowTime = 0.f;
		ShowShot = 0;
		const FVector Fwd = B->GetActorForwardVector();
		T->TeleportTo(Ground(B->GetActorLocation() + Fwd * (Order[ShowStep] == 14 ? -330.f : 430.f)) + FVector(0, 0, 98), (-Fwd).Rotation(), false, true);
		B->StartAction(ESutureActionType::Attack, *FString::Printf(TEXT("Kark_%d"), Order[ShowStep]), B->GetActorRotation().Yaw);
		return;
	}
	const FVector At = B->GetActorLocation(), Eye = At + B->GetActorForwardVector() * 620.f + B->GetActorRightVector() * 1050.f + FVector(0, 0, 260);
	ShowCamera->SetActorLocationAndRotation(Eye, (At + B->GetActorForwardVector() * 130.f + FVector(0, 0, 40) - Eye).Rotation());
	AActor* View = bSide ? (AActor*)ShowCamera : (AActor*)PC->GetPawn();
	if (View && PC->GetViewTarget() != View) PC->SetViewTarget(View);
	const float W = Row->Windup, When[] = { W * 0.3f, W * 0.62f, W * 0.9f, W + 0.03f, W + 0.16f, W + 0.4f, W + 0.8f, W + 1.3f };
	if (ShowShot < UE_ARRAY_COUNT(When) && ShowTime >= When[ShowShot])
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/kark%s_%02d_%d.png"), bSide ? TEXT("s") : TEXT("v"), Order[ShowStep], ShowShot++), false, false);
}

// Under the sand ------------------------------------------------------------------------------------

void USutureBossKarkinos::OnRep_Dig()
{
	DigTime = 0.f;
	NextPuff = 0.f;
	if (Dig == EKarkDig::Above) AboveTime = 0.f;
}

void USutureBossKarkinos::SetDig(EKarkDig To)
{
	Dig = To;
	OnRep_Dig();
	GetOwner()->ForceNetUpdate();
}

FVector USutureBossKarkinos::Inside(const FVector& At) const
{
	const ASutureArena* A = Arena();
	if (!A) return At;
	const FVector From = A->GetActorLocation();
	FVector Out = At - From;
	Out.Z = 0.f;
	const FVector In = From + Out.GetClampedToMaxSize(FMath::Max(200.f, A->Radius - Boss()->GetCapsuleComponent()->GetScaledCapsuleRadius() - 110.f));
	return FVector(In.X, In.Y, At.Z);
}

bool USutureBossKarkinos::IsFree(const FVector& Low) const
{
	const UCapsuleComponent* C = Boss()->GetCapsuleComponent();
	const float R = C->GetScaledCapsuleRadius(), H = C->GetScaledCapsuleHalfHeight();
	return !GetWorld()->OverlapAnyTestByObjectType(Low + FVector(0, 0, H + 45.f), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeCapsule(R * 0.9f, FMath::Max(H, R)));
}

/** Server: it follows somebody under the sand, stops, then warns before it bursts out. */
void USutureBossKarkinos::Hunt(float Dt)
{
	ASutureEnemy* B = Boss();
	DigTime += Dt;
	if (Dig == EKarkDig::Rising)
	{
		if (DigTime >= 0.5f && B->GetLocalAction().Type == ESutureActionType::Rest) B->Use("Kark_7");
		return;
	}
	const ASutureCharacter* T = Target();
	if (!T || !T->IsAlive())
	{
		float Best = MAX_flt;
		T = nullptr;
		for (const ASutureCharacter* P : PlayersNear(B->GetActorLocation(), 6000.f)) { const float D = FVector::Dist2D(P->GetActorLocation(), B->GetActorLocation()); if (D < Best) { Best = D; T = P; } }
	}
	const float Half = B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Here = B->GetActorLocation();
	FVector Goal = T ? T->GetActorLocation() : Here;
	if (bTestEdge && Arena()) Goal = Arena()->GetActorLocation() + (Goal - Arena()->GetActorLocation()).GetSafeNormal2D() * 9000.f;
	Goal = Inside(Goal);
	const FVector Way = FVector(Goal.X - Here.X, Goal.Y - Here.Y, 0.f);
	const float Speed = (bOpen ? 760.f : 640.f) * FMath::Min(1.f, DigTime / 0.5f);
	FVector Step = Inside(Here + Way.GetClampedToMaxSize(Speed * Dt));
	Step.Z = Lib::Ground(this, FVector(Step.X, Step.Y, Here.Z - Half + 60.f)).Z + Half + 3.f;
	// A step that would jump on a roof or into a hole is refused.
	if (FMath::Abs(Step.Z - Here.Z) > 160.f) Step = Here;
	B->SetActorLocationAndRotation(Step, FRotator(0.f, Way.Size2D() > 30.f ? FMath::FixedTurn(B->GetActorRotation().Yaw, Way.Rotation().Yaw, 260.f * Dt) : B->GetActorRotation().Yaw, 0.f), false, nullptr, ETeleportType::None);
	const float Longest = bOpen ? 3.2f : 4.f;
	if ((DigTime > 1.5f && Way.Size2D() < 70.f) || DigTime > Longest || !T)
	{
		// Never come up inside a wall or a pillar: go on a little, but not for ever.
		if (!IsFree(Step - FVector(0, 0, Half)) && DigTime < Longest + 2.f)
		{
			const ASutureArena* A = Arena();
			if (A) B->SetActorLocation(Step + (A->GetActorLocation() - Step).GetSafeNormal2D() * 500.f * Dt);
			return;
		}
		UE_LOG(LogSuture, Display, TEXT("[KARK] rises after %.1f s, %.0f cm from the centre, free %d"), DigTime, Arena() ? FVector::Dist2D(Step, Arena()->GetActorLocation()) : 0.f, IsFree(Step - FVector(0, 0, Half)));
		SetDig(EKarkDig::Rising);
	}
}

void USutureBossKarkinos::UpdateBody(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B->IsAlive()) return;
	bool bWant = Dig == EKarkDig::Above && !B->bDormant;
	AboveTime += Dt;
	if (bWant && !bSolid)
	{
		// It becomes solid again once nobody stands inside it, so that nobody gets stuck.
		if (AboveTime < 1.2f && !PlayersNear(B->GetActorLocation(), B->GetCapsuleComponent()->GetScaledCapsuleRadius() + 45.f).IsEmpty()) bWant = false;
	}
	if (bWant == bSolid) return;
	bSolid = bWant;
	B->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, bSolid ? ECR_Block : ECR_Ignore);
}

void USutureBossKarkinos::UpdateMound(float Dt)
{
	if (!Lib::CanShow(this)) return;
	ASutureEnemy* B = Boss();
	const bool bIntro = B->GetLocalAction().Type == ESutureActionType::Taunt && B->GetActionElapsed() < KarkIntroBurst * B->GetEntranceLength();
	const bool bHidden = B->bDormant || bIntro || Dig != EKarkDig::Above;
	const float Want = !bHidden || !B->IsAlive() ? 0.f : Dig == EKarkDig::Rising ? 1.15f : Dig == EKarkDig::Under ? 0.75f : 1.f;
	MoundSize = Want > 0.f ? FMath::FInterpTo(MoundSize, Want, Dt, 5.f) : 0.f;
	if (MoundSize <= 0.02f) { if (Mound.IsValid()) Mound->Destroy(); return; }
	if (!Mound.IsValid()) Mound = ASutureKarkPiece::Throw(GetWorld(), TEXT("Mound"), FTransform(Feet()), FVector::ZeroVector, 0.f);
	const FVector Low = Lib::Ground(this, B->GetActorLocation());
	const float Time = GetWorld()->GetTimeSeconds();
	const bool bAngry = bIntro || Dig != EKarkDig::Above;
	const float Tremble = Dig == EKarkDig::Rising || bIntro ? 1.f : bAngry ? 0.4f : 0.f;
	if (Mound.IsValid())
	{
		const float Beat = 1.f + 0.07f * Tremble * FMath::Sin(Time * 31.f);
		Mound->SetActorLocationAndRotation(Low + FVector(FMath::PerlinNoise1D(Time * 19.f), FMath::PerlinNoise1D(Time * 17.f + 50.f), 0) * 14.f * Tremble, FRotator(0.f, B->GetActorRotation().Yaw - 90.f, 0.f));
		Mound->SetActorScale3D(FVector(MoundSize, MoundSize, MoundSize * Beat));
	}
	if (!bAngry) return;
	DigTime += B->HasAuthority() ? 0.f : Dt;
	if (Time > NextPuff)
	{
		NextPuff = Time + 0.07f;
		KarkDust(this, Low, 150.f, 2, 60.f, 0.5f);
		KarkRocks(this, Low, 220.f, Dig == EKarkDig::Rising || bIntro ? 7 : 3, Dig == EKarkDig::Rising ? 520.f : 330.f);
	}
	if (Time > NextRumble)
	{
		NextRumble = Time + 0.55f;
		Lib::Sound(this, "Karkinos_Rumble", Low, Dig == EKarkDig::Rising ? 1.f : 0.75f, Dig == EKarkDig::Rising ? 1.25f : 1.f);
		Lib::Shake(this, Low, 0.16f, 1100.f);
		// A dark furrow stays behind for a moment.
		if (Dig == EKarkDig::Under) if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Low)) Fx->Mark({ .Frame = Sg::Cracks, .Radius = 170.f, .Life = 2.4f, .Reveal = 0.05f, .Out = 0.4f, .Power = 0.6f, .Dark = 0.5f, .Color = KarkSand, .Core = KarkPale });
	}
}

void USutureBossKarkinos::DressStones()
{
	if (!Lib::CanShow(this)) return;
	UStaticMesh* Stone = nullptr;
	for (TActorIterator<ASutureProjectile> It(GetWorld()); It; ++It)
	{
		if (It->GetOwner() != GetOwner() || Dressed.Contains(*It)) continue;
		Dressed.Add(*It);
		if (!Stone) Stone = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_Karkinos_Stone.SM_Karkinos_Stone"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Stone) return;
		if (UStaticMeshComponent* M = It->FindComponentByClass<UStaticMeshComponent>())
		{
			M->EmptyOverrideMaterials();
			M->SetStaticMesh(Stone);
			M->SetRelativeScale3D(FVector(FMath::FRandRange(0.8f, 1.25f)));
		}
	}
	for (auto It = Dressed.CreateIterator(); It; ++It) if (!It->IsValid()) It.RemoveCurrent();
}

void USutureBossKarkinos::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B || !bReady) return;
	UpdateBody(Dt);
	UpdateMound(Dt);
	DressStones();
	// Whoever missed the scene still sees the open shell.
	if (bSecond && !bOpen && (RageTime += Dt) > 5.f) OpenShell();
	if (!B->HasAuthority() || !B->IsAlive()) return;
	if (bTestShow) ShowBlows(Dt);
	if (bTestDig && (LogTime -= Dt) < 0.f) { LogTime = 4.f; UE_LOG(LogSuture, Display, TEXT("[KARK] at %s, speed %.0f, solid %d"), *B->GetActorLocation().ToCompactString(), B->GetVelocity().Size2D(), bSolid); }
	if (bReel)
	{
		bReel = false;
		Next = NAME_None;
		B->StartAction(ESutureActionType::GuardBreak, NAME_None, B->GetActorRotation().Yaw);
	}
	if (bGoDown)
	{
		bGoDown = false;
		SetDig(EKarkDig::Under);
		// Resting is the state of the game in which nobody can be hurt; the clip of the crab for it lies under the ground.
		B->StartAction(ESutureActionType::Rest, NAME_None, B->GetActorRotation().Yaw);
		UE_LOG(LogSuture, Display, TEXT("[KARK] goes under, phase %d"), B->GetPhase());
	}
	if (Dig != EKarkDig::Above) Hunt(Dt);
	else if (!bTestShow) Follow();
}

// Attacks -------------------------------------------------------------------------------------------

bool USutureBossKarkinos::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	const bool bL = HasClaw(0), bR = HasClaw(1);
	// Never three times the same blow, and never a blow that would need to spin around first.
	if (Attack == Last && Times >= 2) return false;
	if (Attack != "Kark_6" && Attack != "Kark_10" && !InFront(38.f)) return false;
	if (Attack == "Kark_1") return bL;
	if (Attack == "Kark_2") return bR;
	if (Attack == "Kark_3") return bL && bR;
	if (Attack == "Kark_4") return bL || bR;
	if (Attack == "Kark_6") return GetWorld()->GetTimeSeconds() > NextDig;
	if (Attack == "Kark_9") return !bL || !bR;
	if (Attack == "Kark_10") return bOpen || (!bL && !bR);
	return true;
}

bool USutureBossKarkinos::IsHeld() const { return bTestShow || bRage || Boss()->GetLocalAction().Attack == "Kark_14" || Boss()->GetLocalAction().Attack == "Kark_15" || Dig != EKarkDig::Above || GetWorld()->GetTimeSeconds() < HeldUntil; }

float USutureBossKarkinos::PauseScale() const { return HasClaw(0) || HasClaw(1) ? 1.f : 0.8f; }

void USutureBossKarkinos::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const bool bServer = B->HasAuthority();
	if (bServer)
	{
		Times = Row.Id == Last ? Times + 1 : 1;
		Last = Row.Id;
		// A sweep calls the hammer of the other claw; later the whole body may fall after the hammer.
		const float Luck = FMath::FRand();
		if (Row.Id == "Kark_1" && Luck < (bOpen ? 0.75f : 0.5f)) Next = "Kark_13";
		else if (Row.Id == "Kark_2" && Luck < (bOpen ? 0.75f : 0.5f)) Next = "Kark_12";
		else if ((Row.Id == "Kark_12" || Row.Id == "Kark_13") && bOpen && Luck < 0.45f) Next = "Kark_10";
	}
	const FVector Low = Feet(), At = B->GetActorLocation(), Fwd = B->GetActorForwardVector();
	if (Row.Id == "Kark_1" || Row.Id == "Kark_2")
	{
		KarkDust(this, Low + Fwd * 260.f, 260.f, 12, 40.f, 0.4f);
		Lib::Sound(this, "Karkinos_Shell", At, 0.8f, 0.8f);
	}
	else if (Row.Id == "Kark_3")
	{
		Lib::Sound(this, "Karkinos_Snap", At + Fwd * 300.f, 1.f);
		Lib::Emit(this, { .Frame = Sp::Streak, .Count = 26, .At = At + Fwd * 380.f, .Speed0 = 300.f, .Speed1 = 1100.f, .Life0 = 0.15f, .Life1 = 0.4f, .Size0 = 10.f, .Size1 = 2.f, .Gravity = 600.f, .Stretch = 0.03f, .Color = KarkGold });
	}
	else if (Row.Id == "Kark_4")
	{
		const FVector Mid = Ground(At + Fwd * KarkSlamReach);
		KarkBurst(this, Mid, KarkSlamRadius, 1.f);
		Lib::Sound(this, "Karkinos_Slam", Mid, 1.f);
		Lib::Shake(this, Mid, 0.8f, 1600.f);
		if (bServer) HurtCircle(Mid, KarkSlamRadius, Row.Id);
	}
	else if (Row.Id == "Kark_12" || Row.Id == "Kark_13")
	{
		const FVector Mid = Ground(At + Fwd * 330.f + B->GetActorRightVector() * (Row.Id == "Kark_12" ? -80.f : 80.f));
		KarkBurst(this, Mid, 215.f, 0.8f);
		Lib::Sound(this, "Karkinos_Slam", Mid, 1.f, 1.15f);
		Lib::Shake(this, Mid, 0.6f, 1400.f);
		if (bServer) HurtCircle(Mid, 215.f, Row.Id);
	}
	else if (Row.Id == "Kark_14")
	{
		const FVector Mid = Ground(At - Fwd * 290.f);
		KarkBurst(this, Mid, 250.f, 0.8f);
		Lib::Sound(this, "Karkinos_Step", Mid, 1.f, 0.8f);
		Lib::Shake(this, Mid, 0.5f, 1400.f);
		if (bServer) HurtCircle(Mid, 250.f, Row.Id);
	}
	else if (Row.Id == "Kark_15") OpenShell();
	else if (Row.Id == "Kark_5") Lib::Sound(this, "Karkinos_Spit", At, 1.f);
	else if (Row.Id == "Kark_6")
	{
		KarkBurst(this, Ground(At), 260.f, 0.9f);
		Lib::Sound(this, "Karkinos_Dig", At, 1.f);
		Lib::Shake(this, At, 0.5f, 1600.f);
		bGoDown = bServer;
	}
	else if (Row.Id == "Kark_7")
	{
		const FVector Mid = Ground(At);
		KarkBurst(this, Mid, KarkBurstRadius, 1.5f);
		Lib::Sound(this, "Karkinos_Burst", At, 1.f);
		Lib::Shake(this, At, 1.f, 2400.f);
		if (bServer)
		{
			SetDig(EKarkDig::Above);
			NextDig = GetWorld()->GetTimeSeconds() + (bTestDig ? 4.f : bOpen ? FMath::FRandRange(11.f, 15.f) : FMath::FRandRange(22.f, 28.f));
			HurtCircle(Mid, KarkBurstRadius, Row.Id);
			// Those who dodged are only pushed out of the way.
			for (ASutureCharacter* P : PlayersNear(At, B->GetCapsuleComponent()->GetScaledCapsuleRadius() + 60.f))
			{
				FVector Out = (P->GetActorLocation() - At).GetSafeNormal2D();
				if (Out.IsNearlyZero()) Out = Fwd;
				P->LaunchCharacter(Out * 560.f + FVector(0, 0, 220), true, true);
			}
		}
	}
	else if (Row.Id == "Kark_8")
	{
		KarkDust(this, Low, 300.f, 16, 60.f);
		Lib::Sound(this, "Karkinos_Dig", At, 0.8f, 1.4f);
	}
	else if (Row.Id == "Kark_9") Lib::Sound(this, "Karkinos_Step", At, 1.f);
	else if (Row.Id == "Kark_10")
	{
		const FVector Mid = Ground(At);
		KarkBurst(this, Mid, KarkCrushRadius, 1.2f);
		Lib::Sound(this, "Karkinos_Slam", Mid, 1.f, 0.8f);
		Lib::Shake(this, Mid, 1.f, 2000.f);
		if (bServer) HurtCircle(Mid, KarkCrushRadius, Row.Id);
	}
	else if (Row.Id == "Kark_11")
	{
		Lib::Sound(this, "Karkinos_Cry", At, 0.9f);
		if (!bServer) return;
		int32 n = 0;
		auto Place = [&](const FVector& Where, float Delay)
		{
			const FTransform T(Ground(Inside(Where)) + FVector(0, 0, 10));
			ASutureKarkGeyser* G = GetWorld()->SpawnActorDeferred<ASutureKarkGeyser>(ASutureKarkGeyser::StaticClass(), T, B, B, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
			G->Delay = Delay;
			G->FinishSpawning(T);
			++n;
		};
		for (const ASutureCharacter* P : PlayersNear(At, 4500.f))
		{
			// One under each player, then a chain on the side where they are running.
			const FVector Run = P->GetVelocity().GetSafeNormal2D();
			Place(P->GetActorLocation(), 0.95f);
			for (int32 i = 1; i <= 3; ++i) Place(P->GetActorLocation() + FRotator(0.f, FMath::FRandRange(-40.f, 40.f) + i * 120.f, 0.f).Vector() * 430.f + Run * 200.f, 1.1f + i * 0.22f);
			if (n >= 16) break;
		}
	}
}
