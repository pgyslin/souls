#include "SutureBossOuroth.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Net/UnrealNetwork.h"
#include "UnrealClient.h"

using Lib = USutureFxLib;
namespace Sp = SutureSprite;
namespace Sg = SutureSigil;

namespace
{
	const FLinearColor OuroGold(1.f, 0.66f, 0.22f);
	const FLinearColor OuroHot(1.f, 0.86f, 0.55f);
	const FLinearColor OuroWhite(0.72f, 0.86f, 1.f);
	const FLinearColor OuroDust(0.13f, 0.11f, 0.105f);
	constexpr float OuroArena = 2450.f;
	constexpr float OuroSeamWidth = 105.f;
	constexpr float OuroSeamWarn = 1.05f;

	const FLinearColor& KindColor(EOuroKind K)
	{
		static const FLinearColor C[] = { FLinearColor(1.f, 0.32f, 0.06f), FLinearColor(0.25f, 1.f, 0.78f), FLinearColor(1.f, 0.72f, 0.40f), FLinearColor(0.10f, 0.55f, 1.f), FLinearColor(0.85f, 0.90f, 1.f), FLinearColor(0.45f, 1.f, 0.22f), FLinearColor(0.35f, 0.65f, 1.f), FLinearColor(0.60f, 0.22f, 1.f), FLinearColor(1.f, 0.07f, 0.05f), FLinearColor(1.f, 0.62f, 0.26f), FLinearColor::White };
		return C[int32(K)];
	}
	void Dust(const UObject* W, const FVector& Low, float Radius, int32 Count, float Up = 90.f, float Alpha = 0.5f)
	{
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = Count, .At = Low + FVector(0, 0, 20), .Circle = Radius * 0.4f, .Speed0 = Radius * 0.4f, .Speed1 = Radius * 1.2f, .Up = Up, .Life0 = 0.7f, .Life1 = 1.8f, .Size0 = 60.f + Radius * 0.15f, .Size1 = 140.f + Radius * 0.35f, .Drag = 2.4f, .Spin = 30.f, .Alpha = Alpha, .White = 0.f, .Color = OuroDust, .End = OuroDust * 0.6f, .bSmoke = true });
	}
	void Rocks(const UObject* W, const FVector& Low, float Radius, int32 Count, float Speed)
	{
		Lib::Emit(W, { .Frame = Sp::Rock, .Count = Count, .At = Low + FVector(0, 0, 10), .Box = FVector(Radius * 0.5f, Radius * 0.5f, 0), .Dir = FVector::UpVector, .Cone = 42.f, .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 26.f, .Size1 = 10.f, .Gravity = 1500.f, .Spin = 400.f, .White = 0.f, .Floor = float(Low.Z), .Color = OuroDust, .End = OuroDust * 0.5f, .bSmoke = true });
	}
	void Sparks(const UObject* W, const FVector& At, const FLinearColor& C, int32 Count, float Speed)
	{
		Lib::Emit(W, { .Frame = Sp::Streak, .Count = Count, .At = At, .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Life0 = 0.25f, .Life1 = 0.8f, .Size0 = 12.f, .Size1 = 2.f, .Gravity = 700.f, .Drag = 1.f, .Stretch = 0.035f, .Color = C });
	}
	void Crash(const UObject* W, const FVector& Low, float Radius, const FLinearColor& C, float Power = 1.f)
	{
		if (!Lib::CanShow(W)) return;
		Dust(W, Low, Radius, int32(20 * Power), 110.f * Power);
		Rocks(W, Low, Radius, int32(26 * Power), 900.f * Power);
		Sparks(W, Low + FVector(0, 0, 40), C, int32(30 * Power), 1200.f * Power);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(W, Low))
		{
			Fx->Mark({ .Frame = Sg::Cracks, .Radius = Radius * 1.2f, .Life = 3.2f, .Reveal = 0.05f, .Out = 0.6f, .Power = 1.6f, .Dark = 0.6f, .Color = C, .Core = OuroHot });
			Fx->Shape({ .At = FVector(0, 0, 16), .Size0 = FVector(Radius / 260.f), .Size1 = FVector(Radius / 95.f), .Ease = 0.4f, .Life = 0.42f, .Out = 0.3f, .Power = 3.f, .Color = C, .Core = OuroHot });
			Fx->Glow(C, 9.f * Power, Radius * 3.f, 0.5f);
		}
	}
	UStaticMesh* WorldMesh(int32 i)
	{
		const FString Path = i >= 9 ? FString(TEXT("/Game/Meshes/World/SM_Ouroth_Tower.SM_Ouroth_Tower")) : FString::Printf(TEXT("/Game/Meshes/World/SM_Ouroth_World%d.SM_Ouroth_World%d"), i, i);
		return FApp::CanEverRender() ? LoadObject<UStaticMesh>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet) : nullptr;
	}
	USutureBossOuroth* RulesOf(const AActor* Owner)
	{
		const ASutureEnemy* B = Cast<ASutureEnemy>(Owner);
		return B && B->IsAlive() ? Cast<USutureBossOuroth>(B->GetLogic()) : nullptr;
	}
	/** The player of this machine is drawn to a point, as by a wind; running away wins, standing still loses. */
	void Draw(UWorld* World, const FVector& To, float Reach, float Force)
	{
		const APlayerController* PC = World->GetFirstPlayerController();
		ASuturePlayer* P = PC ? Cast<ASuturePlayer>(PC->GetPawn()) : nullptr;
		if (!P || !P->IsAlive()) return;
		const FVector D = (To - P->GetActorLocation()) * FVector(1, 1, 0);
		if (D.Size() > Reach || D.Size() < 60.f) return;
		P->AddMovementInput(D.GetSafeNormal(), Force, true);
	}
}

// --- Struck ground -------------------------------------------------------------------------------

ASutureOuroBlast::ASutureOuroBlast()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Tower = CreateDefaultSubobject<UStaticMeshComponent>("Tower");
	Tower->SetupAttachment(RootComponent);
	Tower->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Tower->SetHiddenInGame(true);
	InitialLifeSpan = 14.f;
}

void ASutureOuroBlast::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureOuroBlast, Kind, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOuroBlast, Delay, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOuroBlast, Radius, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOuroBlast, Linger, COND_InitialOnly);
}

ASutureOuroBlast* ASutureOuroBlast::Place(ASutureEnemy* Boss, EOuroKind Kind, const FVector& At, float Radius, float Delay, float Linger)
{
	const FTransform T(Lib::Ground(Boss, At + FVector(0, 0, 150)) + FVector(0, 0, 6));
	ASutureOuroBlast* B = Boss->GetWorld()->SpawnActorDeferred<ASutureOuroBlast>(ASutureOuroBlast::StaticClass(), T, Boss, Boss, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!B) return nullptr;
	B->Kind = Kind;
	B->Radius = Radius;
	B->Delay = Delay;
	B->Linger = Linger;
	B->FinishSpawning(T);
	return B;
}

void ASutureOuroBlast::Tick(float Dt)
{
	Super::Tick(Dt);
	const FVector At = GetActorLocation();
	const FLinearColor C = KindColor(Kind);
	if (!bShown)
	{
		bShown = true;
		Lib::Burst(this, ESutureFx::Telegraph, At, C, Radius / 100.f, FRotator::ZeroRotator, FMath::Max(0.1f, Delay));
		if (Kind == EOuroKind::Tower) Tower->SetStaticMesh(WorldMesh(9));
	}
	Age += Dt;
	if (Kind == EOuroKind::Tower)
	{
		// Falls during the last second, stays planted, then sinks.
		const float Left = Delay - Age;
		Tower->SetHiddenInGame(Left > 1.f);
		const float Z = Left > 0.f ? 5200.f * Left : -70.f - 300.f * FMath::Square(FMath::Max(0.f, -Left - 2.6f));
		Tower->SetRelativeLocation(FVector(-Left * 900.f * (Left > 0.f), 0.f, Z));
		Tower->SetRelativeRotation(FRotator(Left > 0.f ? 9.f : 6.f, 0.f, 0.f));
	}
	if (Age < Delay)
	{
		if (Kind == EOuroKind::Void)
		{
			Draw(GetWorld(), At, 850.f, 0.62f);
			if (Age > NextPuff) { NextPuff = Age + 0.09f; Lib::Emit(this, { .Frame = Sp::Streak, .Count = 6, .At = At + FVector(0, 0, 120), .Circle = 620.f, .Speed0 = -500.f, .Speed1 = -900.f, .Life0 = 0.5f, .Life1 = 0.7f, .Size0 = 14.f, .Size1 = 3.f, .Stretch = 0.05f, .Pull = 1800.f, .PullAt = At + FVector(0, 0, 120), .Color = C }); }
		}
		else if (Age > NextPuff && Kind != EOuroKind::Tower) { NextPuff = Age + 0.14f; Sparks(this, At, C, 3, 420.f); }
		return;
	}
	if (!bDone) { bDone = true; Strike(); }
	if (Linger <= 0.f || Age > Delay + Linger) return;
	if (Age > NextPuff)
	{
		NextPuff = Age + 0.07f;
		Lib::Emit(this, { .Frame = Sp::Flame, .Count = 4, .At = At, .Box = FVector(Radius * 0.62f, Radius * 0.62f, 0), .Dir = FVector::UpVector, .Cone = 12.f, .Speed0 = 60.f, .Speed1 = 240.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 70.f, .Size1 = 20.f, .Spin = 40.f, .Color = C });
	}
	if (HasAuthority() && Age > NextBurn)
	{
		NextBurn = Age + 0.6f;
		if (USutureBossOuroth* L = RulesOf(GetOwner())) L->HurtCircle(At, Radius * 0.85f, "Ourt_World", 0.22f);
	}
}

void ASutureOuroBlast::Strike()
{
	const FVector At = GetActorLocation();
	const FLinearColor C = KindColor(Kind);
	Crash(this, At, Radius, C, Kind == EOuroKind::Tower ? 1.2f : 0.8f);
	Lib::Shake(this, At, Kind == EOuroKind::Tower ? 0.55f : 0.3f, 1500.f);
	switch (Kind)
	{
	case EOuroKind::Storm:
		Lib::Beam(this, At + FVector(120, 60, 2600), At, C, 46.f, 0.35f, 90.f);
		Lib::Sound(this, "Zap", At, 1.f, 0.7f);
		break;
	case EOuroKind::Void: Lib::Burst(this, ESutureFx::Implode, At + FVector(0, 0, 100), C, Radius / 100.f); Lib::Sound(this, "Implode", At, 1.f, 0.8f); break;
	case EOuroKind::Clock: Lib::Sound(this, "Aion_Time", At, 0.9f); if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At)) Fx->Mark({ .Frame = Sg::Clock, .Radius = Radius, .Life = 1.2f, .Turn = 60.f, .Color = C, .Core = OuroHot }); break;
	case EOuroKind::Thorn:
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At))
			for (int32 i = 0; i < 6; ++i) Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Spike.SM_Spike"), .At = FRotator(0, i * 60.f, 0).Vector() * Radius * 0.5f, .Rot = FRotator(-24.f, i * 60.f, 0), .Size0 = FVector(1.2f, 1.2f, 0.3f), .Size1 = FVector(1.6f, 1.6f, 3.2f), .Ease = 0.25f, .Life = 1.1f, .Out = 0.4f, .Power = 1.5f, .Color = C, .Core = OuroHot });
		Lib::Sound(this, "Impact", At, 0.7f, 1.3f);
		break;
	case EOuroKind::Tower: Lib::Sound(this, "Ouroth_Tower", At, 1.f, FMath::FRandRange(0.88f, 1.1f)); break;
	default: Lib::Sound(this, "Ouroth_Land", At, 0.8f, FMath::FRandRange(0.95f, 1.2f)); break;
	}
	if (!HasAuthority()) return;
	if (USutureBossOuroth* L = RulesOf(GetOwner())) L->HurtCircle(At, Radius, Kind == EOuroKind::Tower ? FName("Ourt_Rain") : FName("Ourt_World"), Kind == EOuroKind::Clock || Kind == EOuroKind::Thorn ? 0.7f : 1.f);
	SetLifeSpan(Kind == EOuroKind::Tower ? 4.6f : Linger + 0.6f);
}

// --- Thrown worlds -------------------------------------------------------------------------------

ASutureOuroWorld::ASutureOuroWorld()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetWorldScale3D(FVector(2.1f));
	InitialLifeSpan = 16.f;
}

void ASutureOuroWorld::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureOuroWorld, Kind, COND_InitialOnly);
	DOREPLIFETIME(ASutureOuroWorld, From);
	DOREPLIFETIME(ASutureOuroWorld, Flight);
	DOREPLIFETIME(ASutureOuroWorld, To);
}

void ASutureOuroWorld::OnRep_To() { if (Kind != EOuroKind::Blood) Age = 0.f; }

void ASutureOuroWorld::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bDressed)
	{
		bDressed = true;
		Mesh->SetStaticMesh(WorldMesh(int32(Kind)));
		if (Kind != EOuroKind::Blood) Lib::Burst(this, ESutureFx::Telegraph, Lib::Ground(this, FVector(To) + FVector(0, 0, 150)), KindColor(Kind), 2.6f, FRotator::ZeroRotator, Flight);
	}
	if (bLanded) return;
	Age += Dt;
	const float T = FMath::Clamp(Age / FMath::Max(0.1f, Flight), 0.f, 1.f);
	FVector At;
	if (Kind == EOuroKind::Blood)
	{
		// Sees its prey: it turns slowly, so running past it makes it miss.
		if (HasAuthority() && Prey.IsValid())
		{
			const FVector D = (Prey->GetActorLocation() - FVector(To)) * FVector(1, 1, 0);
			To = FVector(To) + D.GetClampedToMaxSize(Age > 3.6f ? 0.f : 460.f * Dt);
		}
		const FVector Low = Lib::Ground(this, FVector(To) + FVector(0, 0, 150));
		const float Rise = FMath::Min(1.f, Age / 0.9f);
		At = FMath::Lerp(FVector(From), Low + FVector(0, 0, 230.f + 30.f * FMath::Sin(Age * 4.f)), FMath::SmoothStep(0.f, 1.f, Rise));
		if (Age > 4.2f) At.Z -= 900.f * FMath::Square(Age - 4.2f) * 6.f;
		if (HasAuthority() && Rise >= 1.f && (Age > 4.6f || (Prey.IsValid() && FVector::Dist2D(Prey->GetActorLocation(), At) < 95.f && Age < 4.2f))) { Land(); return; }
		if (Age > NextPuff && FMath::IsNearlyEqual(Rise, 1.f)) { NextPuff = Age + 0.45f; Lib::Burst(this, ESutureFx::Telegraph, Low, KindColor(Kind), 2.4f, FRotator::ZeroRotator, 0.5f); }
	}
	else
	{
		const FVector Low = FVector(To);
		At = FMath::Lerp(FVector(From), Low, T) + FVector(0, 0, FMath::Sin(T * PI) * (120.f + FVector::Dist2D(FVector(From), Low) * 0.16f));
		if (T >= 1.f) { if (HasAuthority()) Land(); else { bLanded = true; Mesh->SetHiddenInGame(true); } return; }
	}
	SetActorLocation(At);
	AddActorWorldRotation(FRotator(-260.f * Dt, 120.f * Dt, 0.f));
	Lib::Emit(this, { .Frame = Sp::Glow, .Count = 2, .At = At, .Box = FVector(50, 50, 50), .Speed0 = 20.f, .Speed1 = 160.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 60.f, .Size1 = 6.f, .Color = KindColor(Kind) });
}

void ASutureOuroWorld::Land()
{
	ASutureEnemy* B = Cast<ASutureEnemy>(GetOwner());
	USutureBossOuroth* L = RulesOf(B);
	const FVector At = GetActorLocation();
	if (L) L->Spread(Kind, FVector(Kind == EOuroKind::Blood ? At : FVector(To)));
	if (L && Kind == EOuroKind::Moon && Bounces < 2)
	{
		// The moon of bone jumps again towards someone.
		++Bounces;
		ASutureCharacter* Who = L->Target();
		const FVector D = Who ? (Who->GetActorLocation() - At).GetClampedToMaxSize2D(900.f) : GetActorForwardVector() * 500.f;
		From = At;
		Flight = 0.95f + 0.0001f * Bounces;
		To = Lib::Ground(this, At + D + FVector(0, 0, 150));
		Age = 0.f;
		bDressed = false;
		ForceNetUpdate();
		return;
	}
	bLanded = true;
	Mesh->SetHiddenInGame(true);
	Destroy();
}

// --- Rules ---------------------------------------------------------------------------------------

void USutureBossOuroth::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossOuroth, Torn);
	DOREPLIFETIME(USutureBossOuroth, Chosen);
	DOREPLIFETIME(USutureBossOuroth, SeamYaw);
}

FVector USutureBossOuroth::Feet() const { return Boss()->GetActorLocation() - FVector(0, 0, Boss()->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()); }
FVector USutureBossOuroth::InFront(float Forward, float Right) const { return Ground(Boss()->GetActorLocation() + Boss()->GetActorForwardVector() * Forward + Boss()->GetActorRightVector() * Right); }

FVector USutureBossOuroth::Inside(const FVector& At) const
{
	const AActor* A = (const AActor*)Arena();
	if (!A) return At;
	const FVector C = A->GetActorLocation();
	const FVector D = (At - C).GetClampedToMaxSize2D(OuroArena);
	return FVector(C.X + D.X, C.Y + D.Y, At.Z);
}

/** Angle between the front of Ouroth and his target, positive to his right. */
float USutureBossOuroth::Facing() const
{
	const ASutureCharacter* T = Target();
	return T ? FRotator::NormalizeAxis((T->GetActorLocation() - Boss()->GetActorLocation()).Rotation().Yaw - Boss()->GetActorRotation().Yaw) : 0.f;
}

void USutureBossOuroth::OnSetup()
{
	bReady = true;
	ASutureEnemy* B = Boss();
	USkeletalMeshComponent* M = B->GetMesh();
	FParse::Value(FCommandLine::Get(), TEXT("OuroHurry="), Hurry);
	bTestShow = FParse::Param(FCommandLine::Get(), TEXT("OuroShow")) && FApp::CanEverRender();
	if (!FApp::CanEverRender()) return;
	auto Light = [&](USceneComponent* On, FName Bone, const FLinearColor& C, float Power, float Reach)
	{
		UPointLightComponent* L = NewObject<UPointLightComponent>(B);
		L->SetupAttachment(On, Bone);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(Power);
		L->SetLightColor(C);
		L->SetAttenuationRadius(Reach);
		L->SetCastShadows(false);
		L->SetSourceRadius(80.f);
		L->RegisterComponent();
		return L;
	};
	// Cold light behind him, the furnace in his chest in front: he always stands out from the violet of the arena.
	WheelLight = Light(B->GetRootComponent(), NAME_None, OuroWhite, 24.f, 1400.f);
	WheelLight->SetRelativeLocation(FVector(-430.f, 0.f, 300.f));
	// Pale light in front, on him almost alone: without it the arena paints him violet.
	Light(B->GetRootComponent(), NAME_None, FLinearColor(0.93f, 1.f, 0.80f), 26.f, 1000.f)->SetRelativeLocation(FVector(430.f, 300.f, 420.f));
	HeartLight = Light(M, "core", FLinearColor(1.f, 0.52f, 0.20f), 2.5f, 700.f);
	Held = NewObject<UStaticMeshComponent>(B);
	Held->SetupAttachment(M, "ha2_l");
	Held->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Held->SetUsingAbsoluteScale(true);
	Held->SetUsingAbsoluteLocation(true);
	Held->SetUsingAbsoluteRotation(true);
	Held->SetHiddenInGame(true);
	Held->RegisterComponent();
	OnRep_Torn();
}

void USutureBossOuroth::EndPlay(const EEndPlayReason::Type Reason)
{
	if (GetOwner() && GetOwner()->HasAuthority() && GetWorld())
	{
		for (TActorIterator<ASutureOuroBlast> It(GetWorld()); It; ++It) if (It->GetOwner() == GetOwner()) It->Destroy();
		for (TActorIterator<ASutureOuroWorld> It(GetWorld()); It; ++It) if (It->GetOwner() == GetOwner()) It->Destroy();
	}
	Super::EndPlay(Reason);
}

void USutureBossOuroth::OnFight() { Next = NAME_None; Pending = NAME_None; Links = 0; }

void USutureBossOuroth::OnRep_Torn()
{
	USkeletalMeshComponent* M = Boss() ? Boss()->GetMesh() : nullptr;
	if (!M || !bReady) return;
	for (int32 i = 0; i < 9; ++i)
	{
		const FName Bone(*FString::Printf(TEXT("w%d"), i));
		const bool bGone = Torn & (1 << i), bWas = M->IsBoneHiddenByName(Bone);
		if (bGone && !bWas) M->HideBoneByName(Bone, PBO_None);
		else if (!bGone && bWas) { M->UnHideBoneByName(Bone); Sparks(this, M->GetSocketLocation(Bone), KindColor(EOuroKind(i)), 14, 500.f); }
	}
}

void USutureBossOuroth::OnPhase(int32 Phase)
{
	Stage = Phase;
	Links = 0;
	SceneLate = 0.f;
	Next = NAME_None;
	if (Boss()->HasAuthority()) Pending = Phase == 2 ? FName("Ourt_Phase2") : FName("Ourt_Phase3");
}

void USutureBossOuroth::OnHit(FSutureHit& Hit)
{
	// Nothing hurts him while he tears himself open.
	if (Action == "Ourt_Phase2" || Action == "Ourt_Phase3" || !Pending.IsNone()) Hit.Damage *= 0.1f;
	else Hit.Damage *= Hurry;
}

const FBossShow* USutureBossOuroth::GetShow() const
{
	static const FBossShow Show = { "Ouroth", NAME_None, 0.58f, "Ouroth_Slam", 2.4f, 2.6f, {
		{ 0.40f, FVector(1.45f, -0.75f, 0.07f), FVector(1.05f, -0.42f, 0.11f), 64, 56, 1.f, 1.f },
		{ 0.58f, FVector(1.55f, 1.05f, 0.95f), FVector(1.25f, 0.90f, 0.55f), 58, 56, 0.85f, 0.95f },
		{ 1.00f, FVector(1.40f, 0.00f, 0.05f), FVector(2.05f, -0.18f, 0.12f), 68, 62, 0.95f, 0.88f } } };
	return &Show;
}

float USutureBossOuroth::PauseScale() const { return Stage == 1 ? 1.f : Stage == 2 ? 0.75f : 0.5f; }

bool USutureBossOuroth::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	if (!Pending.IsNone() || !Next.IsNone() || bTestShow) return false;
	if (Attack == Last && Times >= 2) return false;
	const float Angle = Facing();
	if (Attack == "Ourt_Sweep") return true;
	if (Attack == "Ourt_ClawR") return Angle > -25.f && Angle < 75.f;
	if (Attack == "Ourt_ClawL") return Angle < 25.f && Angle > -75.f;
	if (Attack == "Ourt_Inhale" || Attack == "Ourt_Rain" || Attack == "Ourt_Seams") return true;
	return FMath::Abs(Angle) < 40.f;
}

void USutureBossOuroth::Snap(const TCHAR* Bone)
{
	USkeletalMeshComponent* M = Boss()->GetMesh();
	if (M->IsBoneHiddenByName(Bone)) return;
	const FVector At = M->GetSocketLocation(Bone);
	M->HideBoneByName(Bone, PBO_None);
	Sparks(this, At, OuroGold, 60, 1500.f);
	Lib::Burst(this, ESutureFx::Hit, At, OuroGold, 3.f);
	Lib::Sound(this, "Ouroth_Snap", At, 1.f, FMath::FRandRange(0.85f, 1.2f));
	Lib::Shake(this, At, 0.45f, 2600.f);
}

/** What must be missing on the body once a scene is over, also for whoever arrives later. */
void USutureBossOuroth::Dress()
{
	ASutureEnemy* B = Boss();
	USkeletalMeshComponent* M = B->GetMesh();
	M->HideBoneByName("sew", PBO_None);
	if (Scenes >= 3) for (const TCHAR* N : { TEXT("st_l"), TEXT("st_r"), TEXT("st_n"), TEXT("st_h") }) M->HideBoneByName(N, PBO_None);
	const TCHAR* Path = Scenes >= 3 ? TEXT("/Game/Anims/A_Ouroth_Idle3.A_Ouroth_Idle3") : TEXT("/Game/Anims/A_Ouroth_Idle2.A_Ouroth_Idle2");
	if (UAnimSequence* A = LoadObject<UAnimSequence>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet)) B->LocoSet.Idle = A;
	if (HeartLight) { HeartLight->SetIntensity(Scenes >= 3 ? 12.f : 7.f); HeartLight->SetAttenuationRadius(1100.f); }
}

/** The two changes of phase, on every machine. Part goes from 0 to 1 over the clip. */
void USutureBossOuroth::Scene(float Part)
{
	ASutureEnemy* B = Boss();
	const FVector Chest = B->GetMesh()->GetSocketLocation("core");
	const bool bThird = Action == "Ourt_Phase3";
	if (!bThird)
	{
		if (Beat == 0 && Part > 0.27f) { ++Beat; Lib::Sound(this, "Ouroth_Strain", Chest, 1.f); }
		if (Beat >= 1 && Part < 0.45f && GetWorld()->GetTimeSeconds() > NextPuff) { NextPuff = GetWorld()->GetTimeSeconds() + 0.07f; Sparks(this, Chest + B->GetActorForwardVector() * 90.f, OuroGold, 8, 700.f); }
		if (Beat == 1 && Part > 0.445f)
		{
			++Beat;
			Scenes = 2;
			Dress();
			Lib::Sound(this, "Ouroth_Tear", Chest, 1.f);
			Lib::Sound(this, "Ouroth_Roar", Chest, 1.f, 0.95f);
			Lib::Shake(this, Chest, 1.4f, 5000.f);
			Sparks(this, Chest, OuroHot, 160, 2600.f);
			Lib::Emit(this, { .Frame = Sp::Flame, .Count = 70, .At = Chest, .Dir = B->GetActorForwardVector(), .Cone = 50.f, .Speed0 = 300.f, .Speed1 = 2200.f, .Life0 = 0.4f, .Life1 = 1.1f, .Size0 = 130.f, .Size1 = 30.f, .Drag = 2.f, .Spin = 60.f, .Color = FLinearColor(1.f, 0.45f, 0.12f) });
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Chest)) { Fx->Glow(OuroHot, 60.f, 3200.f, 1.6f); Fx->Shape({ .Size0 = FVector(1.f), .Size1 = FVector(16.f), .Ease = 0.3f, .Life = 0.7f, .Out = 0.4f, .Power = 3.f, .Color = OuroGold, .Core = OuroHot }); }
			Ring(Ground(Feet()), 250.f, 1300.f, 1500.f, "Ourt_Phase2", OuroGold);
		}
	}
	else
	{
		static const float At[] = { 0.10f, 0.16f, 0.22f, 0.28f };
		static const TCHAR* Bone[] = { TEXT("st_l"), TEXT("st_r"), TEXT("st_n"), TEXT("st_h") };
		if (Beat < 4 && Part > At[Beat]) Snap(Bone[Beat++]);
		if (Beat == 4 && Part > 0.38f) { ++Beat; Lib::Sound(this, "Ouroth_Strain", Chest, 1.f, 0.8f); }
		if (Beat == 5 && Part > 0.505f)
		{
			++Beat;
			Scenes = 3;
			Dress();
			Lib::Sound(this, "Ouroth_Tear", Chest, 1.f, 0.8f);
			Lib::Sound(this, "Ouroth_Roar", Chest, 1.f, 0.82f);
			Lib::Shake(this, Chest, 1.8f, 6000.f);
			Sparks(this, Chest, OuroGold, 220, 3200.f);
			for (int32 i = 0; i < 9; ++i) Lib::Beam(this, Chest, B->GetMesh()->GetSocketLocation(*FString::Printf(TEXT("w%d"), i)), KindColor(EOuroKind(i)), 26.f, 0.9f, 60.f, i * 0.05f);
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Chest)) { Fx->Glow(OuroWhite, 80.f, 4200.f, 2.f); Fx->Shape({ .Size0 = FVector(1.f), .Size1 = FVector(22.f), .Ease = 0.3f, .Life = 0.9f, .Out = 0.4f, .Power = 3.f, .Color = OuroWhite, .Core = OuroHot }); }
			Ring(Ground(Feet()), 250.f, 1700.f, 1500.f, "Ourt_Phase3", OuroWhite);
		}
	}
	if (Part > 0.55f && Part < 0.80f && GetWorld()->GetTimeSeconds() > NextPuff)
	{
		NextPuff = GetWorld()->GetTimeSeconds() + 0.12f;
		Dust(this, Ground(Feet()), 700.f, 4, 60.f, 0.35f);
		Lib::Shake(this, Chest, 0.28f, 4000.f);
	}
}

void USutureBossOuroth::Ring(const FVector& At, float From, float To, float Speed, FName Attack, const FLinearColor& Color)
{
	FRing W;
	W.At = At; W.R = From; W.To = To; W.Speed = Speed; W.Attack = Attack; W.Color = Color;
	Waves.Add(W);
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At + FVector(0, 0, 14)))
	{
		const float Life = (To - From) / Speed;
		Fx->Shape({ .Size0 = FVector(From / 100.f, From / 100.f, 3.2f), .Size1 = FVector(To / 100.f, To / 100.f, 1.6f), .Ease = 1.f, .Life = Life, .Out = 0.25f, .Power = 5.f, .Color = Color, .Core = OuroHot });
	}
}

void USutureBossOuroth::Rings(float Dt)
{
	const bool bServer = Boss()->HasAuthority();
	for (int32 i = Waves.Num() - 1; i >= 0; --i)
	{
		FRing& W = Waves[i];
		W.R += W.Speed * Dt;
		if ((W.Puff -= Dt) < 0.f)
		{
			W.Puff = 0.06f;
			Lib::Emit(this, { .Frame = Sp::SmokeB, .Count = 14, .At = W.At + FVector(0, 0, 20), .Circle = W.R, .Speed0 = 60.f, .Speed1 = 220.f, .Up = 170.f, .Life0 = 0.35f, .Life1 = 0.8f, .Size0 = 60.f, .Size1 = 150.f, .Drag = 2.f, .Alpha = 0.45f, .White = 0.f, .Color = OuroDust, .End = OuroDust * 0.6f, .bSmoke = true });
			Lib::Emit(this, { .Frame = Sp::Streak, .Count = 12, .At = W.At + FVector(0, 0, 20), .Circle = W.R, .Speed0 = 60.f, .Speed1 = 260.f, .Up = 320.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 12.f, .Size1 = 2.f, .Gravity = 600.f, .Stretch = 0.04f, .Color = W.Color });
		}
		if (bServer && Boss()->IsAlive())
			for (ASutureCharacter* P : PlayersNear(W.At, W.R + 60.f))
			{
				const float D = FVector::Dist2D(P->GetActorLocation(), W.At);
				// A jump passes over it, a dodge passes through it.
				if (D < W.R - 60.f || W.Done.Contains(P) || P->GetActorLocation().Z - Ground(P->GetActorLocation()).Z > 185.f) continue;
				if (Hurt(P, W.Attack, 0.6f) > 0.f) W.Done.Add(P);
			}
		if (W.R > W.To) Waves.RemoveAt(i);
	}
}

/** Server: what a world does to the ground where it falls. */
void USutureBossOuroth::Spread(EOuroKind Kind, const FVector& At)
{
	ASutureEnemy* B = Boss();
	auto Put = [&](const FVector& P, float R, float Delay, float Linger = 0.f) { ASutureOuroBlast::Place(B, Kind, P, R, Delay, Linger); };
	const float Turn = FMath::FRandRange(0.f, 360.f);
	switch (Kind)
	{
	case EOuroKind::Ember: Put(At, 290.f, 0.f, Stage >= 3 ? 9.f : 6.f); break;
	case EOuroKind::Clock: Put(At, 220.f, 0.f); Put(At, 340.f, 1.f); Put(At, 470.f, 2.f); break;
	case EOuroKind::City: Put(At, 270.f, 0.f); for (int32 i = 0; i < 5; ++i) Put(At + FRotator(0, Turn + i * 72.f, 0).Vector() * 480.f, 170.f, 0.85f + i * 0.09f); break;
	case EOuroKind::Sea: Put(At, 260.f, 0.f); for (int32 i = 0; i < 3; ++i) for (int32 k = 0; k < 6 + i * 3; ++k) Put(At + FRotator(0, Turn + k * 360.f / (6 + i * 3), 0).Vector() * (330.f + i * 260.f), 150.f, 0.55f + i * 0.45f); break;
	case EOuroKind::Moon: Put(At, 250.f, 0.f); break;
	case EOuroKind::Thorn: Put(At, 230.f, 0.f); for (int32 k = 0; k < 4; ++k) for (int32 i = 1; i <= 5; ++i) Put(At + FRotator(0, Turn + k * 90.f, 0).Vector() * (110.f + i * 205.f), 118.f, 0.5f + i * 0.15f); break;
	case EOuroKind::Storm:
		Put(At, 230.f, 0.f);
		for (const ASutureCharacter* P : PlayersNear(At, 5000.f)) for (int32 i = 0; i < 3; ++i) Put(P->GetActorLocation() + P->GetVelocity() * (0.35f + 0.4f * i), 175.f, 0.95f + 0.6f * i);
		break;
	case EOuroKind::Void: Put(At, 400.f, 1.9f); break;
	case EOuroKind::Blood: Put(At, 290.f, 0.f); break;
	default: break;
	}
}

void USutureBossOuroth::ThrowWorld(int32 Index, float Side)
{
	ASutureEnemy* B = Boss();
	if (!B->HasAuthority()) return;
	ASutureCharacter* T = Target();
	const TArray<ASutureCharacter*> All = PlayersNear(B->GetActorLocation(), 6000.f);
	if (Beat > 1 && All.Num() > 1) T = All[Beat % All.Num()];
	const FVector Hand = B->GetMesh()->GetSocketLocation(Side < 0.f ? "ha2_l" : "ha2_r");
	const float Gap = T ? FVector::Dist2D(T->GetActorLocation(), B->GetActorLocation()) : 900.f;
	const float Flight = FMath::Clamp(Gap / 1500.f, 0.75f, 1.35f);
	const FVector Goal = Inside(T ? T->GetActorLocation() + T->GetVelocity() * Flight * 0.45f : B->GetActorLocation() + B->GetActorForwardVector() * 900.f);
	const FTransform At(Hand);
	ASutureOuroWorld* W = GetWorld()->SpawnActorDeferred<ASutureOuroWorld>(ASutureOuroWorld::StaticClass(), At, B, B, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	W->Kind = EOuroKind(Index);
	W->From = Hand;
	W->Flight = Flight;
	W->To = Index == 8 ? Hand : Ground(Goal);
	W->Prey = T;
	W->FinishSpawning(At);
	Torn |= 1 << Index;
	OnRep_Torn();
	// The next one that is still on the wheel; when few are left the wheel fills up again.
	int32 n = 0;
	for (int32 i = 0; i < 9; ++i) n += (Torn >> i) & 1;
	if (n >= 7) { Torn = uint16(1 << Index); OnRep_Torn(); }
	uint8 To = Chosen;
	for (int32 i = 0; i < 9; ++i) { To = (To + 4) % 9; if (!(Torn & (1 << To))) break; }
	Chosen = To;
	UE_LOG(LogSuture, Display, TEXT("[OURO] throws world %d, next %d"), Index, Chosen);
}

/** The world is in the hand during the end of the wind-up. */
void USutureBossOuroth::HoldWorld()
{
	if (!Held) return;
	const FSutureAttackRow* Row = Action == "Ourt_Throw" || Action == "Ourt_Throw2" ? USutureData::Get(this)->Attack(Action) : nullptr;
	const bool bShow = Row && ActionAge > Row->Windup * 0.68f && ActionAge < Row->Windup;
	if (bShow)
	{
		if (HeldKind != Chosen) { HeldKind = Chosen; Held->SetStaticMesh(WorldMesh(Chosen)); }
		const USkeletalMeshComponent* M = Boss()->GetMesh();
		const float K = FMath::Clamp((ActionAge / Row->Windup - 0.68f) / 0.16f, 0.f, 1.f);
		const FVector Hand = M->GetSocketLocation("ha2_l") + (M->GetSocketLocation("g21_l") - M->GetSocketLocation("ha2_l")).GetSafeNormal() * 95.f;
		Held->SetWorldLocationAndRotation(Hand, FRotator(ActionAge * 200.f, ActionAge * 90.f, 0));
		Held->SetWorldScale3D(FVector(0.8f + 1.3f * K));
		Lib::Emit(this, { .Frame = Sp::Glow, .Count = 2, .At = Hand, .Box = FVector(60, 60, 60), .Speed0 = 20.f, .Speed1 = 120.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 46.f, .Size1 = 5.f, .Color = KindColor(EOuroKind(Chosen)) });
	}
	Held->SetHiddenInGame(!bShow);
}

/** Three waves of torn seams: each one is drawn as a gold thread, then bursts. The next wave runs between the lines of the one before. */
void USutureBossOuroth::Seams(float Part, float Total)
{
	const FVector C = Ground(Feet()) + FVector(0, 0, 8);
	static const float When[] = { 0.45f, 0.60f, 0.75f };
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack("Ourt_Seams");
	if (!Row) return;
	const float Rest = Total - Row->Windup;
	for (int32 k = 0; k < 3; ++k)
	{
		const float At = Row->Windup + (When[k] - 0.45f) / 0.55f * Rest;
		const float Before = ActionAge - GetWorld()->GetDeltaSeconds();
		auto Line = [&](int32 i) { return FRotator(0, SeamYaw + k * 36.f + i * 72.f, 0).Vector(); };
		if (Before < At - OuroSeamWarn && ActionAge >= At - OuroSeamWarn)
		{
			for (int32 i = 0; i < 5; ++i)
			{
				const FVector D = Line(i), S(-D.Y, D.X, 0);
				for (int32 j = 1; j <= 9; ++j) Lib::Beam(this, C + D * (j * 270.f) - S * 80.f + D * 60.f, C + D * (j * 270.f) + S * 80.f - D * 60.f, OuroGold, 9.f, OuroSeamWarn, 0.f, j * 0.03f);
				Lib::Beam(this, C + D * 180.f, C + D * 2600.f, OuroGold, 16.f, OuroSeamWarn);
			}
			Lib::Sound(this, "Ouroth_Strain", C, 0.8f, 1.f + 0.12f * k);
		}
		if (Before < At && ActionAge >= At)
		{
			for (int32 i = 0; i < 5; ++i)
			{
				const FVector D = Line(i);
				Lib::Beam(this, C + D * 150.f, C + D * 2650.f, OuroHot, 120.f, 0.35f);
				for (int32 j = 1; j <= 10; ++j)
				{
					const FVector P = C + D * (j * 250.f);
					Lib::Emit(this, { .Frame = Sp::Flame, .Count = 5, .At = P, .Box = FVector(90, 90, 0), .Dir = FVector::UpVector, .Cone = 14.f, .Speed0 = 300.f, .Speed1 = 1300.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 90.f, .Size1 = 20.f, .Drag = 1.5f, .Spin = 60.f, .Color = OuroGold });
					Rocks(this, P, 120.f, 3, 700.f);
				}
			}
			Snap(TEXT("st_n"));
			Lib::Sound(this, "Ouroth_Snap", C, 1.f, 0.7f + 0.1f * k);
			Lib::Sound(this, "Ouroth_Slam", C, 0.8f, 1.2f);
			Lib::Shake(this, C, 0.8f, 5000.f);
			if (Boss()->HasAuthority())
				for (ASutureCharacter* P : PlayersNear(C, 2700.f))
				{
					const FVector V = (P->GetActorLocation() - C) * FVector(1, 1, 0);
					for (int32 i = 0; i < 5; ++i) if (const FVector D = Line(i); (V | D) > 0.f && FMath::Abs(V.X * D.Y - V.Y * D.X) < OuroSeamWidth + 30.f) { Hurt(P, "Ourt_Seams"); break; }
				}
		}
	}
}

/** The breath that draws everybody, then the closing of the jaw. */
void USutureBossOuroth::Breathe(float Dt)
{
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack("Ourt_Inhale");
	if (!Row) return;
	const float T = ActionAge - Row->Windup, Life = Row->Active;
	const FVector Mouth = Boss()->GetMesh()->GetSocketLocation("jaw"), Low = Ground(Feet());
	if (T > 0.f && T < Life)
	{
		Draw(GetWorld(), Low, 3400.f, FMath::Lerp(0.45f, 0.72f, T / Life));
		if (GetWorld()->GetTimeSeconds() > NextPuff)
		{
			NextPuff = GetWorld()->GetTimeSeconds() + 0.05f;
			Lib::Emit(this, { .Frame = Sp::Streak, .Count = 9, .At = Low + FVector(0, 0, 160), .Box = FVector(0, 0, 140), .Circle = 1500.f, .Speed0 = -900.f, .Speed1 = -1700.f, .Life0 = 0.6f, .Life1 = 0.9f, .Size0 = 12.f, .Size1 = 4.f, .Stretch = 0.06f, .Pull = 2600.f, .PullAt = Mouth, .Color = OuroGold });
			Lib::Emit(this, { .Frame = Sp::SmokeB, .Count = 2, .At = Low + FVector(0, 0, 60), .Circle = 1300.f, .Speed0 = -600.f, .Speed1 = -1100.f, .Life0 = 0.8f, .Life1 = 1.2f, .Size0 = 120.f, .Size1 = 40.f, .Alpha = 0.4f, .White = 0.f, .Pull = 1700.f, .PullAt = Mouth, .Color = OuroDust, .End = OuroDust, .bSmoke = true });
			Lib::Shake(this, Low, 0.12f + 0.2f * T / Life, 4000.f);
		}
		if (Beat == 0) { ++Beat; Lib::Sound(this, "Ouroth_Inhale", Mouth, 1.f); if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Low)) Fx->Mark({ .Frame = Sg::Rift, .Radius = 660.f, .Life = Life, .Reveal = 0.3f, .Out = 0.1f, .Turn = 200.f, .Power = 3.f, .Color = OuroGold, .Core = OuroHot }); }
	}
	else if (T >= Life && Beat == 1)
	{
		++Beat;
		Crash(this, Low, 660.f, OuroGold, 1.8f);
		Lib::Burst(this, ESutureFx::Implode, Mouth, OuroWhite, 7.f);
		Lib::Sound(this, "Ouroth_Bite", Mouth, 1.f, 0.7f);
		Lib::Sound(this, "Implode", Mouth, 1.f, 0.7f);
		Lib::Shake(this, Low, 1.5f, 4000.f);
		if (Boss()->HasAuthority()) { HurtCircle(Low, 660.f, "Ourt_Inhale"); Torn = 0; OnRep_Torn(); }
	}
}

/** Blows inside an action, after its first one. */
void USutureBossOuroth::Beats(float Dt)
{
	ASutureEnemy* B = Boss();
	const FSutureAction& Now = B->GetLocalAction();
	const FName Id = Now.Type == ESutureActionType::Attack ? Now.Attack : NAME_None;
	const float Age = B->GetActionElapsed();
	if (Id != Action || Age < ActionAge - 0.05f) { Action = Id; Beat = 0; }
	ActionAge = Age;
	const FSutureAttackRow* Row = Id.IsNone() ? nullptr : USutureData::Get(this)->Attack(Id);
	if (!Row) return;
	const float Total = Row->Windup + Row->Active + Row->Recovery;
	// Part of the clip that is shown: the blow is at 45 % of it.
	const float Part = Age < Row->Windup ? 0.45f * FMath::Lerp(Age / Row->Windup, FMath::Square(Age / Row->Windup), 0.35f) : 0.45f + 0.55f * (Age - Row->Windup) / FMath::Max(0.1f, Total - Row->Windup);
	if (Id == "Ourt_Phase2" || Id == "Ourt_Phase3") Scene(Part);
	else if (Id == "Ourt_Inhale") Breathe(Dt);
	else if (Id == "Ourt_Seams") Seams(Part, Total);
	else if (Id == "Ourt_Throw2")
	{
		if ((Beat == 1 && Part > 0.59f) || (Beat == 2 && Part > 0.73f)) { ++Beat; Lib::Sound(this, "Ouroth_Throw", B->GetActorLocation(), 1.f, 1.f + 0.08f * Beat); ThrowWorld(Chosen, Beat == 2 ? 1.f : -1.f); }
	}
	else if (Id == "Ourt_Hammer")
	{
		if (Beat == 1 && Part > 0.57f)
		{
			++Beat;
			const FVector Mid = InFront(430.f, 65.f);
			Crash(this, Mid, 290.f, OuroGold, 1.2f);
			Lib::Sound(this, "Ouroth_Slam", Mid, 1.f, 1.1f);
			Lib::Shake(this, Mid, 0.8f, 2200.f);
			if (B->HasAuthority()) HurtCircle(Mid, 290.f, Id);
			if (Stage >= 2) Ring(Mid, 290.f, 1000.f, 900.f, Id, OuroGold);
		}
	}
	else if (Id == "Ourt_Rush" && Part > 0.45f && Part < 0.74f && GetWorld()->GetTimeSeconds() > NextPuff)
	{
		NextPuff = GetWorld()->GetTimeSeconds() + 0.09f;
		Dust(this, Ground(Feet()), 320.f, 5, 60.f, 0.5f);
		Rocks(this, Ground(Feet()), 260.f, 3, 500.f);
	}
	else if ((Id == "Ourt_TurnL" || Id == "Ourt_TurnR") && B->HasAuthority())
	{
		// The clip steps around 80 degrees; the body turns by the same curve.
		const float K = FMath::Clamp((Part - 0.08f) / 0.80f, 0.f, 1.f), K0 = FMath::Clamp((Part - 0.08f) / 0.80f - Dt / FMath::Max(0.1f, Total) / 0.80f, 0.f, 1.f);
		auto Ease = [](float X) { return X * X * (3.f - 2.f * X); };
		B->SetActorRotation(FRotator(0, B->GetActorRotation().Yaw + (Id == "Ourt_TurnL" ? -80.f : 80.f) * (Ease(K) - Ease(K0)), 0));
	}
}

/** Each hand that touches the ground is heard and felt, whatever the clip. */
void USutureBossOuroth::Steps()
{
	const USkeletalMeshComponent* M = Boss()->GetMesh();
	const float Low = Feet().Z;
	const FName Bones[] = { "hand_l", "hand_r" };
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector At = M->GetSocketLocation(Bones[i]);
		const float H = At.Z - Low;
		if (H > 108.f) bHandUp[i] = true;
		else if (H < 84.f && bHandUp[i])
		{
			bHandUp[i] = false;
			const FVector P(At.X, At.Y, Low);
			Dust(this, P, 130.f, 7, 50.f, 0.45f);
			Lib::Sound(this, "Ouroth_Step", P, 0.75f, FMath::FRandRange(0.9f, 1.12f));
			Lib::Shake(this, P, 0.22f, 1700.f);
		}
	}
}

void USutureBossOuroth::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B || !bReady) return;
	Beats(Dt);
	Rings(Dt);
	if (FApp::CanEverRender())
	{
		HoldWorld();
		if (B->IsAlive()) Steps();
		const float T = GetWorld()->GetTimeSeconds();
		if (HeartLight) HeartLight->SetLightColor(FLinearColor(1.f, 0.50f + 0.06f * FMath::Sin(T * 7.f) + 0.05f * FMath::Sin(T * 13.f), 0.20f));
	}
	// Whoever missed a scene still sees the open body.
	if (Scenes < Stage && (SceneLate += Dt) > 14.f) { Scenes = Stage; Dress(); }
	if (!B->HasAuthority() || !B->IsAlive()) return;
	if (bTestShow) { ShowBlows(Dt); return; }
	if (B->IsBusy() || !Target()) return;
	const float Yaw = B->GetActorRotation().Yaw;
	if (!Pending.IsNone()) { const FName P = Pending; Pending = NAME_None; B->StartAction(ESutureActionType::Attack, P, Yaw); return; }
	if (!Next.IsNone())
	{
		const FName N = Next;
		Next = NAME_None;
		// A chain stops when the prey is gone from the front.
		if (FMath::Abs(Facing()) < 85.f || N == "Ourt_Sweep") { B->AimPoint = Target()->GetActorLocation(); B->StartAction(ESutureActionType::Attack, N, Yaw); }
		return;
	}
	if (const float Angle = Facing(); FMath::Abs(Angle) > 72.f && FVector::Dist2D(Target()->GetActorLocation(), B->GetActorLocation()) > 330.f)
		B->StartAction(ESutureActionType::Attack, Angle < 0.f ? FName("Ourt_TurnL") : FName("Ourt_TurnR"), Yaw);
}

void USutureBossOuroth::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const bool bServer = B->HasAuthority();
	const FName Id = Row.Id;
	const FVector At = B->GetActorLocation();
	if (Id == "Ourt_TurnL" || Id == "Ourt_TurnR" || Id == "Ourt_Phase2" || Id == "Ourt_Phase3") return;
	if (bServer)
	{
		Times = Id == Last ? Times + 1 : 1;
		Last = Id;
		const bool bClaw = Id == "Ourt_ClawR" || Id == "Ourt_ClawL" || Id == "Ourt_LateR" || Id == "Ourt_LateL";
		const float Luck = FMath::FRand(), Gap = Target() ? FVector::Dist2D(Target()->GetActorLocation(), At) : 9999.f;
		const int32 Most = Stage == 1 ? 1 : Stage == 2 ? 2 : 3;
		if (Links < Most && !bTestShow)
		{
			// The other hand follows, quickly or after a pause that catches those who dodge too early; the chain ends with the fists or the teeth.
			if (bClaw && Gap < 900.f && Luck < 0.72f)
			{
				const bool bRight = Id == "Ourt_ClawR" || Id == "Ourt_LateR";
				const float How = FMath::FRand();
				if (Links + 1 == Most && Stage >= 2) Next = How < 0.5f ? "Ourt_Slam" : How < 0.8f ? "Ourt_Bite" : "Ourt_Hammer";
				else Next = How < 0.55f ? (bRight ? "Ourt_ClawL" : "Ourt_ClawR") : (bRight ? "Ourt_LateL" : "Ourt_LateR");
			}
			else if (Id == "Ourt_Bite" && Luck < (Stage == 1 ? 0.35f : 0.65f)) Next = "Ourt_Bite2";
			else if (Id == "Ourt_Slam" && Stage >= 2 && Gap < 430.f && Luck < 0.6f) Next = "Ourt_Sweep";
			else if (Id == "Ourt_Rush" && Stage >= 2 && Luck < 0.6f) Next = "Ourt_Slam";
			else if (Id == "Ourt_Throw" && Stage >= 3 && Luck < 0.5f) Next = "Ourt_Rush";
		}
		Links = Next.IsNone() ? 0 : Links + 1;
	}
	if (Id == "Ourt_ClawR" || Id == "Ourt_ClawL" || Id == "Ourt_LateR" || Id == "Ourt_LateL")
	{
		const float Side = Id == "Ourt_ClawR" || Id == "Ourt_LateR" ? 1.f : -1.f;
		Lib::Sound(this, "Ouroth_Claw", At, 1.f, FMath::FRandRange(0.92f, 1.08f));
		Lib::Shake(this, At, 0.35f, 1500.f);
		for (int32 i = 0; i < 6; ++i) { const FVector P = InFront(480.f, Side * (240.f - i * 90.f)); Lib::Emit(this, { .Frame = Sp::Streak, .Count = 6, .At = P, .Dir = -B->GetActorRightVector() * Side + FVector(0, 0, 0.4f), .Cone = 22.f, .Speed0 = 300.f, .Speed1 = 1100.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 12.f, .Size1 = 2.f, .Gravity = 600.f, .Stretch = 0.04f, .Delay = i * 0.02f, .Color = OuroGold }); Dust(this, P, 100.f, 2, 40.f, 0.35f); }
	}
	else if (Id == "Ourt_Slam")
	{
		const FVector Mid = InFront(420.f);
		Crash(this, Mid, 360.f, OuroGold, 1.6f);
		Lib::Sound(this, "Ouroth_Slam", Mid, 1.f);
		Lib::Shake(this, Mid, 1.2f, 3000.f);
		if (bServer) HurtCircle(Mid, 360.f, Id);
		Ring(Mid, 360.f, Stage == 1 ? 1150.f : 1700.f, 1050.f, Id, OuroGold);
	}
	else if (Id == "Ourt_Hammer")
	{
		Beat = 1;
		const FVector Mid = InFront(420.f, -70.f);
		Crash(this, Mid, 290.f, OuroGold, 1.2f);
		Lib::Sound(this, "Ouroth_Slam", Mid, 1.f, 1.2f);
		Lib::Shake(this, Mid, 0.8f, 2200.f);
		if (bServer) HurtCircle(Mid, 290.f, Id);
	}
	else if (Id == "Ourt_Sweep")
	{
		const FVector Mid = Ground(Feet());
		Dust(this, Mid, 560.f, 36, 70.f);
		Rocks(this, Mid, 560.f, 24, 700.f);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Mid + FVector(0, 0, 50))) Fx->Shape({ .Turn = FRotator(0, -140, 0), .Size0 = FVector(3.4f), .Size1 = FVector(6.4f), .Ease = 0.4f, .Life = 0.5f, .Out = 0.35f, .Sweep0 = 0.1f, .Sweep1 = 1.f, .Power = 2.f, .Color = FLinearColor(0.55f, 0.35f, 0.9f), .Core = OuroHot });
		Lib::Sound(this, "Ouroth_Sweep", Mid, 1.f);
		Lib::Shake(this, Mid, 0.7f, 2000.f);
		if (bServer) HurtCircle(Mid, 610.f, Id);
	}
	else if (Id == "Ourt_Bite" || Id == "Ourt_Bite2")
	{
		const FVector Mid = Id == "Ourt_Bite" ? InFront(440.f) : InFront(390.f, -200.f);
		Crash(this, Mid, 260.f, FLinearColor(1.f, 0.30f, 0.12f), 1.3f);
		Lib::Sound(this, "Ouroth_Bite", Mid, 1.f, FMath::FRandRange(0.92f, 1.08f));
		Lib::Shake(this, Mid, 0.9f, 2200.f);
		if (bServer) HurtCircle(Mid, 265.f, Id);
	}
	else if (Id == "Ourt_Throw" || Id == "Ourt_Throw2")
	{
		Beat = 1;
		Lib::Sound(this, "Ouroth_Throw", At, 1.f);
		ThrowWorld(Chosen, -1.f);
	}
	else if (Id == "Ourt_Rush") Lib::Sound(this, "Ouroth_Roar", At, 0.8f, 1.25f);
	else if (Id == "Ourt_Rain")
	{
		Lib::Sound(this, "Ouroth_Roar", At, 1.f, 1.05f);
		Lib::Shake(this, At, 0.8f, 5000.f);
		for (int32 i = 0; i < 5; ++i) Lib::Beam(this, B->GetMesh()->GetSocketLocation("halo"), At + FVector(FMath::FRandRange(-900.f, 900.f), FMath::FRandRange(-900.f, 900.f), 3600.f), OuroWhite, 24.f, 0.8f, 60.f, i * 0.06f);
		if (bServer)
		{
			const int32 Count = Stage >= 3 ? 16 : 11;
			for (const ASutureCharacter* P : PlayersNear(At, 5000.f)) for (int32 i = 0; i < (Stage >= 3 ? 4 : 3); ++i) ASutureOuroBlast::Place(B, EOuroKind::Tower, Inside(P->GetActorLocation() + P->GetVelocity() * 0.5f * i), 235.f, 1.25f + 0.75f * i);
			for (int32 i = 0; i < Count; ++i)
			{
				const FVector P = At + FRotator(0, i * 137.5f, 0).Vector() * (650.f + 1700.f * FMath::Sqrt(float(i + 1) / Count));
				ASutureOuroBlast::Place(B, EOuroKind::Tower, Inside(P), 235.f, 1.2f + 0.2f * i);
			}
		}
	}
	else if (Id == "Ourt_Seams") Lib::Sound(this, "Ouroth_Roar", At, 1.f, 0.9f);
}

/** Tests: every blow in turn, with pictures from the side. */
void USutureBossOuroth::ShowBlows(float Dt)
{
	static const TCHAR* Order[] = { TEXT("ClawR"), TEXT("ClawL"), TEXT("Slam"), TEXT("Hammer"), TEXT("Sweep"), TEXT("Bite"), TEXT("Bite2"), TEXT("Throw"), TEXT("Rush"), TEXT("Rain"), TEXT("Throw2"), TEXT("Inhale"), TEXT("Phase2"), TEXT("Phase3"), TEXT("Seams") };
	ASutureEnemy* B = Boss();
	ASutureCharacter* T = Target();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!T || !PC) return;
	T->Health = T->MaxHealth;
	B->Health = B->MaxHealth;
	if (!ShowCamera) ShowCamera = GetWorld()->SpawnActor<ACameraActor>();
	ShowTime += Dt;
	const FSutureAttackRow* Row = ShowStep >= 0 ? USutureData::Get(this)->Attack(*FString::Printf(TEXT("Ourt_%s"), Order[ShowStep])) : nullptr;
	const float Total = Row ? Row->Windup + Row->Active + Row->Recovery : 0.f;
	if (!Row || (ShowTime > Total + 1.2f && !B->IsBusy()))
	{
		if (++ShowStep >= UE_ARRAY_COUNT(Order)) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); ShowStep = 0; return; }
		ShowTime = 0.f;
		ShowShot = 0;
		const FString N = Order[ShowStep];
		const float Far = N.StartsWith(TEXT("Throw")) || N == TEXT("Rain") || N == TEXT("Rush") ? 1300.f : N == TEXT("Inhale") || N.StartsWith(TEXT("Phase")) || N == TEXT("Seams") ? 1000.f : 470.f;
		T->TeleportTo(Ground(B->GetActorLocation() + B->GetActorForwardVector() * Far) + FVector(0, 0, 98), (-B->GetActorForwardVector()).Rotation(), false, true);
		B->StartAction(ESutureActionType::Attack, *(TEXT("Ourt_") + N), B->GetActorRotation().Yaw);
		return;
	}
	const FVector At = B->GetActorLocation(), Eye = At + B->GetActorForwardVector() * 1080.f + B->GetActorRightVector() * 640.f + FVector(0, 0, 60);
	ShowCamera->SetActorLocationAndRotation(Eye, (At + B->GetActorForwardVector() * 180.f + FVector(0, 0, 110) - Eye).Rotation());
	if (PC->GetViewTarget() != ShowCamera) PC->SetViewTarget(ShowCamera);
	static const float When[] = { 0.12f, 0.28f, 0.36f, 0.455f, 0.50f, 0.60f, 0.76f, 0.9f };
	const float W = Row->Windup;
	const float Shown = ShowTime < W ? 0.45f * FMath::Lerp(ShowTime / W, FMath::Square(ShowTime / W), 0.35f) : 0.45f + 0.55f * (ShowTime - W) / (Total - W);
	if (ShowShot < UE_ARRAY_COUNT(When) && Shown >= When[ShowShot])
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/ouro_%02d_%d.png"), ShowStep, ShowShot++), false, false);
}
