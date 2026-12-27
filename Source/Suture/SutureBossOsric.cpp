#include "SutureBossOsric.h"
#include "SutureCharacter.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UnrealClient.h"

namespace
{
	const FName OsSweep("Osrk_1"), OsBack("Osrk_1b"), OsUnited("Osrk_1c"), OsLance("Osrk_2"), OsKneel("Osrk_3"), OsVanish("Osrk_4"), OsReturn("Osrk_4b"), OsRaise("Osrk_5"), OsWhirl("Osrk_6"),
		OsProcession("Osrk_7"), OsSeven("Osrk_9"), OsUnravel("Osrk_P"), OsFissure("Osrk_F"), OsEchoSlam("Osrk_E1"), OsEchoSweep("Osrk_E2"), OsEchoLance("Osrk_E3");
	const FLinearColor OsPale(0.62f, 0.44f, 1.f), OsCore(0.93f, 0.88f, 1.f), OsGold(1.f, 0.70f, 0.26f), OsDust(0.17f, 0.15f, 0.13f), OsAsh(0.05f, 0.045f, 0.06f);
	/** Time under the ground, from the last moment when the place follows the target. */
	constexpr float OsHunt = 0.55f, OsRise = 0.40f;
	/** Pause between two kings of the procession, and the time each one takes to strike. */
	constexpr float OsStep = 0.8f, OsKingDelay = 1.2f;
	constexpr float OsRaiseEvery = 34.f, OsVanishEvery = 9.f;

	/** Weapons of the six kings, ghosts of arms that exist already. */
	const TCHAR* OsArms[6] = { TEXT("SM_Chevalier_Weapon"), TEXT("SM_Guerrier_Weapon"), TEXT("SM_Clerc_Weapon"), TEXT("SM_Theodoric_Weapon"), TEXT("SM_Moissonneur_Weapon"), TEXT("SM_Greatsword") };

	void OsStone(const UObject* W, const FVector& At, int32 Count, float Speed)
	{
		USutureFxLib::Emit(W, { .Frame = SutureSprite::Rock, .Count = Count, .At = At, .Dir = FVector::UpVector, .Cone = 62.f, .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 15.f, .Size1 = 7.f, .Gravity = 1100.f, .Spin = 400.f, .Floor = float(At.Z), .Color = OsDust, .bSmoke = true });
		USutureFxLib::Emit(W, { .Frame = SutureSprite::SmokeA, .Count = Count * 2 / 3, .At = At + FVector(0, 0, 18), .Circle = 60.f, .Speed0 = 80.f, .Speed1 = Speed * 0.5f, .Life0 = 0.6f, .Life1 = 1.4f, .Size0 = 60.f, .Size1 = 200.f, .Drag = 2.f, .Spin = 30.f, .Alpha = 0.4f, .Color = OsDust, .bSmoke = true });
	}
	/** Threads and ashes that leave a body, or come back to it. */
	void OsAshes(const UObject* W, const FVector& At, int32 Count, float Speed)
	{
		USutureFxLib::Emit(W, { .Frame = SutureSprite::SmokeB, .Count = Count / 2, .At = At, .Box = FVector(45, 45, 110), .Speed0 = 20.f, .Speed1 = FMath::Abs(Speed) * 0.35f, .Up = 60.f, .Life0 = 0.6f, .Life1 = 1.3f, .Size0 = 60.f, .Size1 = 170.f, .Drag = 1.6f, .Spin = 30.f, .Alpha = 0.55f, .Color = OsAsh, .bSmoke = true });
		USutureFxLib::Emit(W, { .Frame = SutureSprite::Streak, .Count = Count, .At = At, .Box = FVector(45, 45, 115), .Speed0 = Speed * 0.25f, .Speed1 = Speed, .Life0 = 0.35f, .Life1 = 0.9f, .Size0 = 7.f, .Size1 = 2.f, .Drag = 1.5f, .Stretch = 0.05f, .Color = OsGold });
		USutureFxLib::Emit(W, { .Frame = SutureSprite::Glow, .Count = Count / 2, .At = At, .Box = FVector(40, 40, 105), .Speed0 = 10.f, .Speed1 = 90.f, .Up = 70.f, .Life0 = 0.6f, .Life1 = 1.4f, .Size0 = 11.f, .Size1 = 2.f, .Drag = 0.8f, .Color = OsPale });
	}
	float Eased(float T) { return FMath::Lerp(T, T * T, 0.35f); }
}

// --- Ghost of a king -------------------------------------------------------------------------

ASutureOsricGhost::ASutureOsricGhost()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Body = CreateDefaultSubobject<USkeletalMeshComponent>("Body");
	Body->SetupAttachment(RootComponent);
	Body->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCastShadow(false);
	Weapon = CreateDefaultSubobject<UStaticMeshComponent>("Weapon");
	Weapon->SetupAttachment(Body, "hand_r");
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Weapon->SetCastShadow(false);
	Body->SetVisibility(false, true);
}

void ASutureOsricGhost::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureOsricGhost, RowId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOsricGhost, Delay, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOsricGhost, King, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureOsricGhost, bEcho, COND_InitialOnly);
}

void ASutureOsricGhost::Strike(ASutureEnemy* From, const FVector& At, float Yaw, FName Row, uint8 King, float Delay, bool bEcho)
{
	const FTransform Where(FRotator(0.f, Yaw, 0.f), USutureFxLib::Ground(From, At));
	ASutureOsricGhost* G = From->GetWorld()->SpawnActorDeferred<ASutureOsricGhost>(StaticClass(), Where, From, From, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	G->RowId = Row;
	G->King = King;
	G->Delay = Delay;
	G->bEcho = bEcho;
	G->FinishSpawning(Where);
	G->SetLifeSpan(Delay + 1.6f);
}

void ASutureOsricGhost::Walk(ASutureEnemy* From, const FVector& A, const FVector& B, uint8 King, float Time, float Wait)
{
	if (!USutureFxLib::CanShow(From)) return;
	const FTransform Where(FRotator(0.f, (B - A).Rotation().Yaw, 0.f), USutureFxLib::Ground(From, A));
	ASutureOsricGhost* G = From->GetWorld()->SpawnActorDeferred<ASutureOsricGhost>(StaticClass(), Where, From, From, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	G->SetReplicates(false);
	G->Mode = EOsricGhost::Walk;
	G->King = King;
	G->Delay = Time;
	G->Wait = Wait;
	G->WalkA = Where.GetLocation();
	G->WalkB = USutureFxLib::Ground(From, B);
	G->FinishSpawning(Where);
	G->SetLifeSpan(Wait + Time + 0.1f);
}

FVector ASutureOsricGhost::Zone() const
{
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(RowId);
	return GetActorLocation() + GetActorForwardVector() * (Row ? Row->Range : 0.f);
}

void ASutureOsricGhost::Dress()
{
	bDressed = true;
	const FSutureAttackRow* Row = Mode == EOsricGhost::Strike ? USutureData::Get(this)->Attack(RowId) : nullptr;
	if (!USutureFxLib::CanShow(this)) return;
	auto Find = [](const TCHAR* Path) { return LoadObject<USkeletalMesh>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet); };
	USkeletalMesh* Mesh = bEcho ? nullptr : Find(TEXT("/Game/Meshes/Characters/SK_OsricGhost.SK_OsricGhost"));
	if (!Mesh) Mesh = Find(TEXT("/Game/Meshes/Characters/SK_Osric.SK_Osric"));
	if (!Mesh) return;
	Body->SetSkeletalMesh(Mesh);
	Body->SetRelativeScale3D(FVector(bEcho ? 1.6f : 1.42f + 0.05f * (King % 3)));
	const ASutureEnemy* From = Cast<ASutureEnemy>(GetOwner());
	UStaticMesh* Arm = bEcho && From && From->WeaponMesh ? From->WeaponMesh->GetStaticMesh().Get() : LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Meshes/Weapons/%s.%s"), OsArms[King % 6], OsArms[King % 6]), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Weapon->SetStaticMesh(Mode == EOsricGhost::Strike ? Arm : nullptr);
	if (UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxGhost.M_FxGhost")))
	{
		Mat = UMaterialInstanceDynamic::Create(Base, this);
		Mat->SetVectorParameterValue("Color", OsPale);
		Mat->SetVectorParameterValue("Core", OsCore);
		Mat->SetScalarParameterValue("Edge", 1.25f);
		Mat->SetScalarParameterValue("Fill", 0.42f);
		Mat->SetScalarParameterValue("Power", 2.4f);
		Mat->SetScalarParameterValue("Fade", 0.f);
		for (int32 i = 0; i < Body->GetNumMaterials(); ++i) Body->SetMaterial(i, Mat);
		for (int32 i = 0; i < Weapon->GetNumMaterials(); ++i) Weapon->SetMaterial(i, Mat);
	}
	Clip = Row ? Row->Anim.LoadSynchronous() : LoadObject<UAnimSequence>(nullptr, TEXT("/Game/Anims/A_Osric_Walk.A_Osric_Walk"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Clip) { Body->PlayAnimation(Clip, false); Body->SetPlayRate(0.f); }
	Body->SetVisibility(Wait <= 0.f, true);
	if (!Row) return;
	const FVector At = Zone();
	USutureFxLib::Burst(this, ESutureFx::Telegraph, At + FVector(0, 0, 12), Row->Color, Row->Radius / 100.f, FRotator::ZeroRotator, Delay);
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At)) Fx->Mark({ .Frame = SutureSigil::Thorns, .Radius = Row->Radius, .Life = Delay + 0.1f, .Reveal = 0.8f, .Out = 0.92f, .Turn = 25.f, .Power = 3.f, .Dark = 0.5f, .Color = OsPale, .Core = OsCore });
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 16, .At = GetActorLocation() + FVector(0, 0, 130), .Box = FVector(35, 35, 120), .Speed0 = 10.f, .Speed1 = 60.f, .Up = 60.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 12.f, .Size1 = 2.f, .Drag = 0.8f, .Color = OsPale });
	USutureFxLib::Sound(this, "Osric_Ghost", At, 0.55f, bEcho ? 0.8f : 0.95f + 0.05f * King);
}

void ASutureOsricGhost::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bDressed && (Mode == EOsricGhost::Walk || !RowId.IsNone())) Dress();
	if (Wait > 0.f) { Wait -= Dt; if (Wait <= 0.f) Body->SetVisibility(true, true); return; }
	Age += Dt;
	const float T = Age / FMath::Max(Delay, 0.05f);
	if (Mode == EOsricGhost::Walk)
	{
		if (T >= 1.f) { SetActorHiddenInGame(true); return; }
		SetActorLocation(FMath::Lerp(WalkA, WalkB, FMath::InterpEaseInOut(0.f, 1.f, T, 1.4f)));
		if (Clip) Body->SetPosition(FMath::Fmod(Age * 0.9f, Clip->GetPlayLength()), false);
		if (Mat) { Mat->SetScalarParameterValue("Fade", FMath::Min(1.f, T * 5.f) * (1.f - FMath::Square(T))); Mat->SetScalarParameterValue("Erode", FMath::Max(0.f, T - 0.55f) * 1.9f); }
		return;
	}
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(RowId);
	if (!Row) return;
	const float After = Age - Delay;
	if (Clip) Body->SetPosition(Clip->GetPlayLength() * (After < 0.f ? Row->Contact * Eased(T) : FMath::Lerp(Row->Contact, 1.f, FMath::Min(1.f, After / 1.2f))), false);
	if (Mat)
	{
		Mat->SetScalarParameterValue("Fade", After < 0.f ? FMath::Min(1.f, Age / 0.25f) * (0.55f + 0.45f * T) : FMath::Max(0.f, 1.15f - After * 1.1f));
		Mat->SetScalarParameterValue("Erode", FMath::Clamp(After * 0.95f, 0.f, 1.f));
	}
	if (After < 0.f || bStruck) return;
	bStruck = true;
	const FVector At = Zone();
	const ASutureEnemy* From = Cast<ASutureEnemy>(GetOwner());
	if (HasAuthority() && From && From->IsAlive()) if (const USutureBossLogic* L = From->GetLogic()) L->HurtCircle(At, Row->Radius, RowId);
	USutureFxLib::Sound(this, "Osric_Echo", At, 0.8f, FMath::FRandRange(0.92f, 1.08f));
	if (!USutureFxLib::CanShow(this)) return;
	USutureFxLib::Burst(this, ESutureFx::Shockwave, At + FVector(0, 0, 14), OsPale, Row->Radius / 100.f);
	OsStone(this, At, 9, 420.f);
	USutureFxLib::Shake(this, At, 0.3f, 1100.f);
}

// --- Osric -----------------------------------------------------------------------------------

void USutureBossOsric::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(USutureBossOsric, bGone);
}

void USutureBossOsric::OnSetup()
{
	ASutureEnemy* B = Boss();
	if (!B || !FApp::CanEverRender()) return;
	// The souls behind the masks and between the limbs are driven from here.
	const TArray<FName> Slots = B->GetMesh()->GetMaterialSlotNames();
	for (int32 i = 0; i < Slots.Num(); ++i) if (Slots[i].ToString().EndsWith(TEXT("_Soul"))) if (UMaterialInstanceDynamic* M = B->GetMesh()->CreateDynamicMaterialInstance(i)) Souls.Add(M);
	const TArray<FName> Arm = B->WeaponMesh->GetMaterialSlotNames();
	for (int32 i = 0; i < Arm.Num(); ++i) if (Arm[i].ToString().EndsWith(TEXT("_Soul"))) if (UMaterialInstanceDynamic* M = B->WeaponMesh->CreateDynamicMaterialInstance(i)) Souls.Add(M);
	// Signs on the ground must not be painted on his robes.
	B->GetMesh()->SetReceivesDecals(false);
	B->WeaponMesh->SetReceivesDecals(false);
	for (UMaterialInstanceDynamic* M : Souls) M->SetScalarParameterValue("Power", 0.f);
	Halo = NewObject<UPointLightComponent>(B);
	Halo->SetupAttachment(B->GetMesh(), "spine_05");
	Halo->SetIntensityUnits(ELightUnits::Candelas);
	Halo->SetLightColor(OsPale);
	Halo->SetAttenuationRadius(750.f);
	Halo->SetCastShadows(false);
	Halo->SetIntensity(0.f);
	Halo->RegisterComponent();
	OnRep_Gone();
}

void USutureBossOsric::EndPlay(const EEndPlayReason::Type Reason)
{
	Laters.Reset();
	ASutureEnemy* B = Boss();
	if (Reason == EEndPlayReason::Destroyed && B && GetWorld())
	{
		for (TActorIterator<ASutureOsricGhost> It(GetWorld()); It; ++It) if (It->GetOwner() == B) It->Destroy();
		if (B->HasAuthority()) for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->GetOwner() == B) It->Destroy();
	}
	Super::EndPlay(Reason);
}

FVector USutureBossOsric::Inside(const FVector& At, float Margin) const
{
	const ASutureArena* A = Arena();
	if (!A) return At;
	const FVector C = A->GetActorLocation(), D = At - C;
	const float Most = A->Radius - Margin;
	return D.Size2D() <= Most ? At : FVector(C.X, C.Y, At.Z) + D.GetSafeNormal2D() * Most;
}

bool USutureBossOsric::IsHeld() const
{
#if !UE_BUILD_SHIPPING
	if (ShowAt >= 0) return true;
#endif
	return bGone || !Next.IsNone();
}

void USutureBossOsric::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B) return;
#if !UE_BUILD_SHIPPING
	static const bool bShow = FParse::Param(FCommandLine::Get(), TEXT("OsricShow"));
	if (bShow && TickShow(Dt)) { TickLook(Dt); return; }
#endif
	if (B->HasAuthority() && B->IsAlive()) TickServer();
	if (B->HasAuthority() && !B->IsAlive() && !bMourned)
	{
		// The dead he raised lie down with him.
		bMourned = true;
		Laters.Reset();
		if (bGone) { bGone = false; OnRep_Gone(); }
		for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->GetOwner() == B && It->IsAlive()) { It->Health = 0.f; It->Die(nullptr); }
		for (TActorIterator<ASutureOsricGhost> It(GetWorld()); It; ++It) if (It->GetOwner() == B) It->Destroy();
	}
	if (!FApp::CanEverRender()) return;
	TickEntrance();
	TickLook(Dt);
}

// --- Rules, on the server --------------------------------------------------------------------

void USutureBossOsric::TickServer()
{
	ASutureEnemy* B = Boss();
	for (int32 i = 0; i < Laters.Num(); ++i)
	{
		if (Now() < Laters[i].At) continue;
		const FLater L = Laters[i];
		Laters.RemoveAt(i--);
		Do(L);
	}
	// The next king takes the body as soon as the present one lets go.
	if (Next.IsNone() || bGone || B->IsBusy() || B->bDormant) return;
	const FName Id = Next;
	Next = NAME_None;
	if (Target()) B->Use(Id);
}

void USutureBossOsric::Do(const FLater& L)
{
	ASutureEnemy* B = Boss();
	ASutureCharacter* Who = L.Who.IsValid() && L.Who->IsAlive() ? L.Who.Get() : Target();
	switch (L.Kind)
	{
	case ELater::Return:
		if (L.Where.IsZero())
		{
			// The place is chosen now, beside the target, and does not move any more.
			FVector At = B->GetActorLocation();
			if (Who)
			{
				const FVector Walk = Who->GetVelocity().GetSafeNormal2D(), Back = Walk.IsNearlyZero() ? (Who->GetActorLocation() - B->GetActorLocation()).GetSafeNormal2D() : Walk;
				At = Who->GetActorLocation() + Back.RotateAngleAxis(FMath::FRandRange(-70.f, 70.f), FVector::UpVector) * 215.f;
			}
			At = Ground(Inside(At));
			const FSutureAttackRow* Row = USutureData::Get(this)->Attack(OsReturn);
			MultiOpen(At, Row ? Row->Radius : 330.f, OsRise + (Row ? Row->Windup : 0.8f), false);
			Laters.Add({ Now() + OsRise, ELater::Return, At, 0, Who });
		}
		else ComeBack(L.Where);
		break;
	case ELater::Husk:
		if (ASutureEnemy* E = ASutureEnemy::Spawn(GetWorld(), "Husk", FTransform(L.Where + FVector(0, 0, 40)), B))
		{
			E->ForceTarget(Who);
			E->MultiHitFx(L.Where + FVector(0, 0, 60), OsPale, uint8(ESutureFx::Blink), 0.f);
		}
		break;
	case ELater::King:
		if (Who)
		{
			// Seen from the player, every king comes from another side.
			const FVector Side = FRotator(0.f, L.Where.X, 0.f).Vector();
			const FVector Lead = Who->GetVelocity().GetClampedToMaxSize2D(500.f) * 0.25f;
			const FVector At = Inside(Who->GetActorLocation() + Lead + Side * 200.f, 90.f);
			const FName Row(*FString::Printf(TEXT("Osrk_K%d"), L.King % 6 + 1));
			ASutureOsricGhost::Strike(B, At, (Who->GetActorLocation() + Lead - At).Rotation().Yaw, Row, L.King, OsKingDelay, false);
		}
		break;
	case ELater::Crack:
		if (const FSutureAttackRow* Row = USutureData::Get(this)->Attack(OsFissure))
		{
			if (USutureFxLib::CanShow(this)) USutureFxLib::Shake(this, L.Where, 0.3f, 900.f);
			HurtCircle(L.Where, Row->Radius, OsFissure);
		}
		break;
	}
}

void USutureBossOsric::Vanish()
{
	bGone = true;
	OnRep_Gone();
	NextVanish = Now() + OsVanishEvery;
	Laters.Add({ Now() + OsHunt, ELater::Return, FVector::ZeroVector, 0, Target() });
	UE_LOG(LogSuture, Display, TEXT("[OSRIC] He vanishes"));
}

void USutureBossOsric::ComeBack(const FVector& At)
{
	ASutureEnemy* B = Boss();
	const float Yaw = Target() ? (Target()->GetActorLocation() - At).Rotation().Yaw : B->GetActorRotation().Yaw;
	B->ClearAction();
	B->TeleportTo(At + FVector(0, 0, B->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f), FRotator(0.f, Yaw, 0.f), false, true);
	bGone = false;
	OnRep_Gone();
	B->Use(OsReturn);
	UE_LOG(LogSuture, Display, TEXT("[OSRIC] He is back, %.0f cm from his target"), Target() ? FVector::Dist2D(Target()->GetActorLocation(), At) : -1.f);
}

void USutureBossOsric::Procession()
{
	const TArray<ASutureCharacter*> All = PlayersNear(Boss()->GetActorLocation(), 4000.f);
	if (All.IsEmpty()) return;
	const bool bLow = Boss()->Health < Boss()->MaxHealth * 0.3f;
	const int32 Count = FMath::Min(6, (bLow ? 5 : 3) + All.Num() - 1);
	const float From = FMath::FRandRange(0.f, 360.f);
	for (int32 i = 0; i < Count; ++i) Laters.Add({ Now() + 0.15f + i * OsStep, ELater::King, FVector(From + i * 137.f, 0, 0), uint8(i), i % 2 == 0 && Target() ? Target() : All[i % All.Num()] });
	UE_LOG(LogSuture, Display, TEXT("[OSRIC] Procession of %d kings"), Count);
}

int32 USutureBossOsric::DeadAlive() const
{
	int32 N = 0;
	for (TActorIterator<ASutureEnemy> It(GetWorld()); It; ++It) if (It->GetOwner() == Boss() && It->IsAlive()) ++N;
	return N;
}

void USutureBossOsric::RaiseDead()
{
	ASutureEnemy* B = Boss();
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	const int32 Want = FMath::Min(4, (B->GetPhase() > 1 ? 3 : 2) + (GS ? FMath::Max(0, GS->PartySize - 1) / 2 : 0));
	const float From = FMath::FRandRange(0.f, 360.f);
	for (int32 i = DeadAlive(); i < Want; ++i)
	{
		const FVector At = Ground(Inside(B->GetActorLocation() + FRotator(0.f, From + i * 360.f / Want, 0.f).Vector() * FMath::FRandRange(420.f, 620.f)));
		const float Wait = 0.9f + i * 0.35f;
		MultiOpen(At, 90.f, Wait, true);
		Laters.Add({ Now() + Wait, ELater::Husk, At, 0, nullptr });
	}
	NextRaise = Now() + OsRaiseEvery;
}

bool USutureBossOsric::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	const ASutureEnemy* B = Boss();
	const ASutureCharacter* T = Target();
	if (!Next.IsNone() || bGone || !T) return false;
	// Never the same king three times.
	if (Attack == LastUsed && LastCount >= 2) return false;
	const FVector To = (T->GetActorLocation() - B->GetActorLocation()).GetSafeNormal2D();
	const float Facing = FVector::DotProduct(To, B->GetActorForwardVector());
	if (Attack == OsWhirl) return Facing < 0.35f || PlayersNear(B->GetActorLocation(), 330.f).Num() > 1;
	if (Attack == OsVanish) return Now() > NextVanish;
	if (Attack == OsRaise) return Now() > NextRaise && B->Health < B->MaxHealth * 0.88f && DeadAlive() == 0;
	return true;
}

void USutureBossOsric::OnHit(FSutureHit& Hit)
{
	const ASutureEnemy* B = Boss();
	if (bGone) { Hit.Damage = Hit.Poise = Hit.Knockback = 0.f; return; }
	// The scene of the second phase is no free harvest.
	if (B->GetLocalAction().Type == ESutureActionType::Attack && B->GetLocalAction().Attack == OsUnravel) { Hit.Damage *= 0.35f; Hit.Poise = 0.f; }
}

void USutureBossOsric::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Attack;
	const FVector At = B->GetActorLocation(), Fwd = B->GetActorForwardVector(), Front = Ground(At + Fwd * 250.f);
	const bool bShow = USutureFxLib::CanShow(this);
	const bool bSlam = Id == OsUnited || Id == OsKneel || Id == OsReturn || Id == OsSeven;
	if (bSlam)
	{
		const FVector Mid = Id == OsKneel || Id == OsReturn ? Ground(At + Fwd * 90.f) : Front;
		USutureFxLib::Sound(this, "Osric_Blow", Mid, 1.f, Id == OsSeven ? 0.82f : FMath::FRandRange(0.95f, 1.06f));
		if (bShow)
		{
			OsStone(this, Mid, Id == OsSeven ? 34 : 18, Id == OsSeven ? 950.f : 650.f);
			USutureFxLib::Shake(this, Mid, Id == OsSeven ? 1.2f : 0.65f, 1900.f);
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Mid, FRotator(0, FMath::FRandRange(0.f, 360.f), 0))) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = Row.Type == ESutureAttackType::Area ? Row.Radius * 0.9f : 240.f, .Life = 3.5f, .Reveal = 0.05f, .Out = 0.5f, .Power = 1.6f, .Dark = 1.f, .Color = OsGold, .Core = OsCore });
		}
	}
	else if (Id == OsSweep || Id == OsBack || Id == OsLance || Id == OsWhirl) USutureFxLib::Sound(this, "Osric_Swing", Front, 0.95f, Id == OsLance ? 1.15f : Id == OsBack ? 1.05f : 0.95f);
	if (Id == OsUnravel)
	{
		USutureFxLib::Sound(this, "Osric_Unravel", At, 1.f);
		if (bShow) { OsAshes(this, At, 110, 1300.f); USutureFxLib::Shake(this, At, 0.9f, 2600.f); SevenLeave(620.f, 2.3f); }
	}
	if (Id == OsVanish && bShow) { OsAshes(this, At, 70, 900.f); for (int32 i = 0; i < 3; ++i) ASutureGhost::Leave(B, OsPale, OsCore, 0.6f, Fwd.RotateAngleAxis(120.f * i + 60.f, FVector::UpVector) * 260.f); }
	if (Id == OsSeven && bShow)
	{
		// The crack is drawn at once from the mace outwards, and the ground breaks along it.
		for (int32 i = 0; i < 5; ++i)
		{
			const FVector P = Ground(At + Fwd * (650.f + i * 290.f));
			USutureFxLib::Burst(this, ESutureFx::Telegraph, P + FVector(0, 0, 12), OsGold, 1.45f, FRotator::ZeroRotator, 0.35f + i * 0.13f);
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, P, FRotator(0, i * 71.f, 0))) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = 190.f, .Delay = i * 0.10f, .Life = 3.f, .Reveal = 0.08f, .Out = 0.6f, .Power = 6.f, .Dark = 1.f, .Color = OsGold, .Core = OsCore });
			USutureFxLib::Emit(this, { .Frame = SutureSprite::Rock, .Count = 12, .At = P, .Dir = FVector::UpVector, .Cone = 40.f, .Speed0 = 250.f, .Speed1 = 800.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 16.f, .Size1 = 8.f, .Gravity = 1200.f, .Spin = 400.f, .Delay = 0.35f + i * 0.13f, .Floor = float(P.Z), .Color = OsDust, .bSmoke = true });
			USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 14, .At = P, .Box = FVector(60, 60, 5), .Up = 520.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 30.f, .Size1 = 4.f, .Stretch = 0.03f, .Delay = 0.35f + i * 0.13f, .Color = OsGold });
		}
	}
	if (!B->HasAuthority()) return;
	LastCount = Id == LastUsed ? LastCount + 1 : 1;
	LastUsed = Id;
	const bool bTwo = B->GetPhase() > 1;
	const float Yaw = B->GetActorRotation().Yaw;
#if !UE_BUILD_SHIPPING
	if (ShowAt >= 0 && Id != OsProcession && Id != OsSeven) return;
#endif
	// Chains: the second king answers at once or lets the last one speak, with a longer hold.
	const float Dice = FMath::FRand();
	if (Id == OsSweep) Next = Dice < 0.5f ? OsBack : Dice < (bTwo ? 1.f : 0.8f) ? OsUnited : NAME_None;
	else if (Id == OsBack) Next = Dice < (bTwo ? 0.7f : 0.45f) ? OsUnited : NAME_None;
	else if (Id == OsWhirl && Dice < 0.35f) Next = OsBack;
	else if (Id == OsReturn && bTwo && Dice < 0.4f) Next = OsSweep;
	else if (Id == OsVanish) Vanish();
	else if (Id == OsRaise) RaiseDead();
	else if (Id == OsProcession) Procession();
	else if (Id == OsSeven) for (int32 i = 0; i < 5; ++i) Laters.Add({ Now() + 0.35f + i * 0.13f, ELater::Crack, Ground(At + Fwd * (650.f + i * 290.f)), 0, nullptr });
	// In the second phase a late king repeats the last blow: the player who comes back too soon meets him.
	if (!bTwo || !Next.IsNone()) return;
	const FVector Beside = B->GetActorRightVector() * (FMath::RandBool() ? 95.f : -95.f);
	if (Id == OsUnited) ASutureOsricGhost::Strike(B, At + Beside, Yaw, OsEchoSlam, 6, 0.95f, true);
	else if (Id == OsBack || Id == OsSweep) ASutureOsricGhost::Strike(B, At + Beside, Yaw, OsEchoSweep, 6, 0.85f, true);
	else if (Id == OsLance) ASutureOsricGhost::Strike(B, At + Beside, Yaw, OsEchoLance, 6, 0.8f, true);
}

void USutureBossOsric::OnPhase(int32 Phase)
{
	if (Phase < 2 || bFree) return;
	bFree = true;
	if (Boss()->HasAuthority()) { Next = OsUnravel; NextVanish = Now() + 7.f; }
}

// --- Look, on every machine ------------------------------------------------------------------

void USutureBossOsric::OnRep_Gone()
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	// Players walk through the place where he was.
	B->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, bGone || !B->IsAlive() ? ECR_Ignore : ECR_Block);
	if (!FApp::CanEverRender()) return;
	B->GetMesh()->SetVisibility(!bGone, true);
	if (!bGone && HasBegunPlay() && B->GetLocalAction().Type != ESutureActionType::None && USutureFxLib::CanShow(this)) OsAshes(this, B->GetActorLocation(), 60, 500.f);
}

void USutureBossOsric::MultiOpen_Implementation(FVector_NetQuantize At, float Radius, float Time, bool bGrave)
{
	if (!GetWorld()) return;
	USutureFxLib::Sound(this, bGrave ? "Osric_Grave" : "Osric_Open", At, bGrave ? 0.6f : 1.f);
	if (!USutureFxLib::CanShow(this)) return;
	const FVector P = At + FVector(0, 0, 12);
	if (!bGrave) USutureFxLib::Burst(this, ESutureFx::Telegraph, P, OsPale, Radius / 100.f, FRotator::ZeroRotator, Time);
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0)))
	{
		Fx->Mark({ .Frame = bGrave ? SutureSigil::Cracks : SutureSigil::Rift, .Radius = Radius, .Life = Time + 0.4f, .Reveal = 0.35f, .Out = 0.8f, .Turn = bGrave ? 0.f : 40.f, .Power = bGrave ? 3.f : 6.f, .Dark = 1.f, .Color = OsPale, .Core = OsCore });
		Fx->Glow(OsPale, bGrave ? 6.f : 20.f, 250.f + Radius, Time);
	}
	// Ashes come out of the seam during the whole warning.
	USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeB, .Count = bGrave ? 8 : 26, .At = P, .Box = FVector(Radius * 0.45f, Radius * 0.45f, 4), .Up = bGrave ? 90.f : 240.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 25.f, .Size1 = 110.f, .Spin = 30.f, .Alpha = 0.5f, .Over = Time * 0.8f, .Color = OsAsh, .bSmoke = true });
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = bGrave ? 10 : 40, .At = P, .Box = FVector(Radius * 0.5f, Radius * 0.5f, 4), .Up = bGrave ? 200.f : 520.f, .Life0 = 0.3f, .Life1 = 0.6f, .Size0 = 7.f, .Size1 = 2.f, .Stretch = 0.05f, .Over = Time * 0.85f, .Color = OsGold });
}

void USutureBossOsric::Bell(const FVector& At, int32 Number, float Volume) const
{
	static const float Notes[7] = { 1.f, 0.89f, 1.19f, 0.75f, 0.94f, 0.84f, 0.67f };
	USutureFxLib::Sound(this, "Osric_Bell", At, Volume, Notes[Number % 7]);
}

void USutureBossOsric::SevenLeave(float Reach, float Time) const
{
	ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation();
	for (int32 i = 0; i < 6; ++i)
	{
		const FVector D = B->GetActorForwardVector().RotateAngleAxis(30.f + i * 60.f, FVector::UpVector);
		ASutureOsricGhost::Walk(B, At + D * 45.f, At + D * Reach, uint8(i), Time, i * 0.07f);
	}
}

void USutureBossOsric::TickLook(float Dt)
{
	ASutureEnemy* B = Boss();
	const FSutureAction& A = B->GetLocalAction();
	const float T = B->GetActionElapsed();
	const FVector At = B->GetActorLocation();
	const bool bShow = USutureFxLib::CanShow(this);
	if (A.Serial != SeenSerial) { SeenSerial = A.Serial; SceneStep = 0; }
	if (A.Type == ESutureActionType::Attack && B->GetAttackRow())
	{
		const float Wind = B->GetAttackRow()->Windup;
		if (A.Attack == OsSeven)
		{
			// Six kings walk back into the body, one bell each, then the blow.
			if (SceneStep == 0)
			{
				SceneStep = 1;
				USutureFxLib::Sound(this, "Osric_Seven", At, 1.f);
				for (int32 i = 0; i < 6; ++i)
				{
					const FVector D = B->GetActorForwardVector().RotateAngleAxis(30.f + i * 60.f, FVector::UpVector);
					ASutureOsricGhost::Walk(B, At + D * 460.f, At + D * 30.f, uint8(i), Wind * 0.62f, i * Wind * 0.045f);
				}
				// The line of the crack is announced from the start; it follows him while he turns only by its end mark.
			}
			for (int32 i = 1; i < 7; ++i) if (SceneStep == i && T > Wind * (0.10f + 0.105f * i)) { SceneStep = i + 1; Bell(At, i, 0.7f); if (bShow) USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 22, .At = At, .Circle = 190.f, .Speed0 = -700.f, .Speed1 = -350.f, .Life0 = 0.25f, .Life1 = 0.45f, .Size0 = 9.f, .Size1 = 2.f, .Stretch = 0.05f, .Color = i % 2 ? OsPale : OsGold }); }
		}
		else if (A.Attack == OsProcession)
		{
			for (int32 i = 0; i < 3; ++i) if (SceneStep == i && T > 0.15f + i * 0.35f) { SceneStep = i + 1; Bell(At, i, 0.8f); }
		}
		else if (A.Attack == OsVanish && SceneStep == 0) { SceneStep = 1; USutureFxLib::Sound(this, "Osric_Fade", At, 1.f); }
		else if (A.Attack == OsUnravel && SceneStep == 0) { SceneStep = 1; USutureFxLib::Sound(this, "Osric_Seven", At, 1.f, 1.12f); }
		else if ((A.Attack == OsKneel || A.Attack == OsWhirl) && SceneStep == 0)
		{
			SceneStep = 1;
			if (bShow) USutureFxLib::Burst(this, ESutureFx::Telegraph, Ground(At) + FVector(0, 0, 12), OsPale, (A.Attack == OsKneel ? B->GetAttackRow()->Radius : B->GetAttackRow()->Range + 74.f) / 100.f, FRotator::ZeroRotator, Wind);
		}
		else if (A.Attack == OsRaise && SceneStep == 0) { SceneStep = 1; Bell(At, 3); }
	}
	if (A.Type == ESutureActionType::Death && SceneStep == 0 && T > 1.7f) { SceneStep = 1; for (int32 i = 0; i < 7; ++i) if (i % 3 == 0) Bell(At, i, 0.6f); USutureFxLib::Sound(this, "Osric_Rest", At, 1.f); if (bShow) { OsAshes(this, At - FVector(0, 0, 40), 60, 260.f); SevenLeave(420.f, 3.6f); } }
	// The souls: almost out at first, awake in the second phase, and brighter while a king strikes.
	const float Goal = !B->IsAlive() || B->bDormant ? 0.f : bFree ? 1.f : A.Type == ESutureActionType::Attack ? 0.42f : 0.16f;
	Soul = FMath::FInterpConstantTo(Soul, Goal, Dt, 1.2f);
	const float Beat = 0.82f + 0.18f * FMath::Sin(Now() * 2.3f) * FMath::Sin(Now() * 0.9f), Flare = bFree && A.Type == ESutureActionType::Attack ? 1.4f : 1.f;
	for (UMaterialInstanceDynamic* M : Souls) if (M) M->SetScalarParameterValue("Power", 13.f * Soul * Beat * Flare);
	if (Halo)
	{
		// In front of the chest, so that the faces can be read against the light of the arena.
		Halo->SetWorldLocation(B->GetActorLocation() + B->GetActorForwardVector() * 190.f + FVector(0, 0, 90));
		Halo->SetIntensity(bGone || !B->IsAlive() ? 0.f : 9.f + 20.f * Soul * Beat * Flare);
	}
	if (!bFree || bGone || !bShow || !B->IsAlive() || Now() < NextWisp) return;
	NextWisp = Now() + 0.16f;
	static const FName Bones[] = { "spine_04", "upperarm_l", "upperarm_r", "clavicle_l", "head", "thigh_r" };
	USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeB, .Count = 1, .At = B->GetMesh()->GetSocketLocation(Bones[FMath::RandHelper(UE_ARRAY_COUNT(Bones))]), .Box = FVector(20, 20, 20), .Speed0 = 5.f, .Speed1 = 30.f, .Up = 70.f, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 14.f, .Size1 = 60.f, .Drag = 0.6f, .Spin = 25.f, .Alpha = 0.35f, .Color = OsPale, .bSmoke = false });
}

void USutureBossOsric::TickEntrance()
{
	ASutureEnemy* B = Boss();
	if (B->GetLocalAction().Type != ESutureActionType::Taunt) { EntranceStep = 0; return; }
	const float P = B->GetActionElapsed() / FMath::Max(0.1f, B->GetEntranceLength());
	const FVector Feet = Ground(B->GetActorLocation()), Head = B->GetMesh()->GetSocketLocation("head");
	// Seven strokes: each king wakes and pulls the body his own way.
	static const float When[6] = { 0.05f, 0.14f, 0.22f, 0.30f, 0.38f, 0.46f };
	if (EntranceStep < 6)
	{
		if (P > When[EntranceStep]) { Bell(Head, EntranceStep, 0.75f); ++EntranceStep; }
	}
	else if (EntranceStep == 6 && P > 0.61f)
	{
		EntranceStep = 7;
		Bell(Head, 6, 1.f);
		if (!USutureFxLib::CanShow(this)) return;
		OsStone(this, Feet + B->GetActorForwardVector() * 130.f, 24, 700.f);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Feet + B->GetActorForwardVector() * 130.f)) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = 260.f, .Life = 5.f, .Reveal = 0.04f, .Out = 0.5f, .Power = 2.f, .Dark = 1.f, .Color = OsGold, .Core = OsCore });
	}
}

const FBossShow* USutureBossOsric::GetShow() const
{
	// The masks on the chest that wake, the body pulled from below, the crown against the sky.
	static const FBossShow Show{ "Osric", "Intro_4d", 0.61f, "Osric_Blow", 1.8f, 0.9f, {
		{ 0.30f, FVector(0.72f, 0.30f, 0.60f), FVector(0.60f, -0.05f, 0.82f), 40, 36, 0.70f, 0.90f },
		{ 0.64f, FVector(1.30f, -0.80f, 0.30f), FVector(1.50f, -0.50f, 0.14f), 52, 50, 0.62f, 0.72f },
		{ 1.00f, FVector(1.25f, 0.15f, 0.10f), FVector(1.95f, 0.40f, 0.22f), 50, 52, 0.85f, 0.72f } } };
	return &Show;
}

#if !UE_BUILD_SHIPPING
bool USutureBossOsric::TickShow(float Dt)
{
	ASutureEnemy* B = Boss();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!B->HasAuthority() || !Arena() || !PC || !PC->GetPawn() || GetWorld()->GetTimeSeconds() < 14.f) return false;
	static TWeakObjectPtr<ASutureEnemy> Only;  // Another Osric may stand elsewhere in the world.
	if (!Only.IsValid() && FVector::Dist(B->GetActorLocation(), PC->GetPawn()->GetActorLocation()) < 5000.f) Only = B;
	if (Only != B) return false;
	if (ShowAt < 0)
	{
		if (!B->bDormant && B->GetLocalAction().Type == ESutureActionType::Taunt) return false;
		FString Names;
		FParse::Value(FCommandLine::Get(), TEXT("OsricList="), Names, false);
		TArray<FString> Parts;
		Names.ParseIntoArray(Parts, TEXT("+"));
		for (const FString& S : Parts) ShowList.Add(FName(*S));
		if (ShowList.IsEmpty()) ShowList = { OsSweep, OsBack, OsUnited, OsLance, OsKneel, OsReturn, OsRaise, OsWhirl, OsProcession, OsSeven, OsUnravel, OsVanish };
		ShowAt = 0;
		B->bDormant = false;
		B->bPassive = true;
		ShowHome = B->GetActorLocation();
		ShowYaw = B->GetActorRotation().Yaw;
		Eye = GetWorld()->SpawnActor<ACameraActor>();
		Eye->GetCameraComponent()->bConstrainAspectRatio = false;
		Eye->GetCameraComponent()->SetFieldOfView(44.f);
	}
	PC->GetPawn()->SetActorLocation(ShowHome - FRotator(0, ShowYaw, 0).Vector() * 1500.f);
	PC->SetViewTarget(Eye);
	if (!ShowList.IsValidIndex(ShowAt)) { FGenericPlatformMisc::RequestExit(false); return true; }
	const bool bOwn = FParse::Param(FCommandLine::Get(), TEXT("OsricOwn"));
	const FVector Mid = FVector(B->GetActorLocation().X, B->GetActorLocation().Y, ShowHome.Z);
	const FVector Look = Mid + FRotator(0, ShowYaw, 0).Vector() * 60.f, From = Mid + FRotator(0, ShowYaw + (bOwn ? 12.f : 68.f), 0).Vector() * (bOwn ? 800.f : 900.f) + FVector(0, 0, bOwn ? 60.f : 40.f);
	Eye->SetActorLocationAndRotation(From, (Look - From).Rotation());
	const FName Id = ShowList[ShowAt];
	const FString Name = Id.ToString();
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(Id);
	const bool bPose = !Row;
	if (ShowTime == 0.f)
	{
		B->ClearAction();
		B->SetActorLocationAndRotation(ShowHome, FRotator(0, ShowYaw, 0));
	}
	const float Before = ShowTime;
	ShowTime += Dt;
	if (Before < 0.5f && ShowTime >= 0.5f)
	{
		if (Row) B->StartAction(ESutureActionType::Attack, Id, ShowYaw);
		else if (Name == "Intro") B->StartAction(ESutureActionType::Taunt, NAME_None, ShowYaw);
		else if (Name == "Death") B->StartAction(ESutureActionType::Death, NAME_None, ShowYaw);
		else if (Name == "Stagger") B->StartAction(ESutureActionType::Stagger, NAME_None, ShowYaw);
		else if (Name == "Break") B->StartAction(ESutureActionType::GuardBreak, NAME_None, ShowYaw);
	}
	if (Name == "Walk" || Name == "Run") B->SetActorLocation(ShowHome + FRotator(0, ShowYaw, 0).Vector() * 100.f * FMath::Sin(ShowTime)), B->AddMovementInput(B->GetActorForwardVector());
	const float Wind = Row ? Row->Windup : 0.f, Rest = Row ? Row->Active + Row->Recovery : 0.f;
	const float Attack[8] = { Wind * 0.30f, Wind * 0.65f, Wind * 0.88f, Wind + 0.01f, Wind + 0.10f, Wind + Rest * 0.35f, Wind + Rest * 0.7f, Wind + Rest + 0.12f };
	const float Span = Name == "Intro" ? B->GetEntranceLength() : Name == "Death" ? 5.4f : Name == "Idle" ? 7.f : Name == "Stagger" ? 0.6f : 1.6f;
	const float Next_ = 0.5f + (bPose ? Span * (ShowShot + 0.5f) / 8.f : Attack[ShowShot]);
	if (ShowTime >= Next_)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/osr_%s%s_%d.png"), *Name, bOwn ? TEXT("_own") : TEXT(""), ShowShot), false, false);
		if (++ShowShot == 8) { ShowShot = 0; ShowTime = 0.f; ++ShowAt; Laters.Reset(); if (bGone) { bGone = false; OnRep_Gone(); } }
	}
	for (int32 i = 0; i < Laters.Num(); ++i) if (Now() >= Laters[i].At) { const FLater L = Laters[i]; Laters.RemoveAt(i--); if (L.Kind != ELater::Return) Do(L); }
	return true;
}
#endif
