#include "SutureLife.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Animation/AnimSequence.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"

/** Distance to the closest living player on this machine. */
static float NearestPlayer(const AActor* From, FVector* At = nullptr)
{
	float Best = MAX_flt;
	for (TActorIterator<ASuturePlayer> It(From->GetWorld()); It; ++It)
	{
		const float D = FVector::Dist(It->GetActorLocation(), From->GetActorLocation());
		if (!It->IsAlive() || D >= Best) continue;
		Best = D;
		if (At) *At = It->GetActorLocation();
	}
	return Best;
}

// --- People ----------------------------------------------------------------

ASutureNpc::ASutureNpc()
{
	PrimaryActorTick.bCanEverTick = true;
	Blocker = CreateDefaultSubobject<UCapsuleComponent>("Blocker");
	Blocker->SetCapsuleSize(42.f, 90.f);
	Blocker->SetCollisionProfileName("BlockAll");
	Blocker->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	RootComponent = Blocker;
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>("Mesh");
	Mesh->SetupAttachment(Blocker);
	Mesh->SetRelativeLocationAndRotation(FVector(0, 0, -90), FRotator(0.f, -90.f, 0.f));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
	Weapon = CreateDefaultSubobject<UStaticMeshComponent>("Weapon");
	Weapon->SetupAttachment(Mesh, "hand_r");
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ASutureNpc::BeginPlay()
{
	Super::BeginPlay();
	HomeYaw = GetActorRotation().Yaw;
	Row = USutureData::Get(this)->Npc(NpcId);
	if (!Row) { UE_LOG(LogSuture, Error, TEXT("Villager %s is missing"), *NpcId.ToString()); return; }
	Mesh->SetSkeletalMeshAsset(Row->Mesh.LoadSynchronous());
	Weapon->SetStaticMesh(Row->Weapon.LoadSynchronous());
	if (UAnimSequence* A = Row->Anim.LoadSynchronous())
	{
		Mesh->PlayAnimation(A, true);
		Mesh->SetPosition(FMath::FRandRange(0.f, A->GetPlayLength()), false);
	}
}

void ASutureNpc::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!bTurns) return;
	FVector At;
	const float Want = NearestPlayer(this, &At) < 600.f ? (At - GetActorLocation()).Rotation().Yaw : HomeYaw;
	const float Now = GetActorRotation().Yaw;
	SetActorRotation(FRotator(0.f, Now + FMath::Clamp(FMath::FindDeltaAngleDegrees(Now, Want), -110.f * Dt, 110.f * Dt), 0.f));
}

// --- Objects of the quests -------------------------------------------------

ASutureFind::ASutureFind()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Fire = CreateDefaultSubobject<UStaticMeshComponent>("Fire");
	Fire->SetupAttachment(Mesh);
	Fire->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Fire->SetCastShadow(false);
	Light = CreateDefaultSubobject<UPointLightComponent>("Light");
	Light->SetupAttachment(Mesh);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetCastShadows(false);
	Light->SetLightColor(FLinearColor(1.f, 0.62f, 0.25f));
}

void ASutureFind::BeginPlay()
{
	Super::BeginPlay();
	if (!bBeacon) Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

bool ASutureFind::IsFound() const
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	const FSutureQuestState* Q = GS ? GS->Quest(QuestId) : nullptr;
	return Q && (Q->Found & (1 << Index)) != 0;
}

bool ASutureFind::CanTake() const
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	return GS && GS->QuestStage(QuestId) == ESutureQuestStage::Active && !IsFound();
}

void ASutureFind::Tick(float Dt)
{
	Super::Tick(Dt);
	const bool bFound = IsFound();
	const bool bActive = CanTake();
	if (bFound && !bWasFound && !bFirst)
	{
		USutureFxLib::Burst(this, ESutureFx::Heal, GetActorLocation() + FVector(0, 0, bBeacon ? 200.f : 40.f), FLinearColor(1.f, 0.62f, 0.25f), bBeacon ? 2.f : 1.f);
		USutureFxLib::Sound(this, bBeacon ? "Fire" : "Banner", GetActorLocation(), 0.8f);
	}
	bWasFound = bFound;
	bFirst = false;
	const float Wave = 1.f + 0.25f * FMath::PerlinNoise1D(GetWorld()->GetTimeSeconds() * 4.f + Index * 7.f);
	if (bBeacon)
	{
		// Something without a flame, like a valve, glows while the quest needs it and goes dark afterwards.
		if (!Fire->GetStaticMesh())
		{
			Light->SetLightColor(FLinearColor(0.25f, 0.6f, 1.f));
			Light->SetIntensity(bActive ? 9.f * Wave : 0.f);
			return;
		}
		Fire->SetVisibility(bFound);
		Light->SetIntensity(bFound ? 160.f * Wave : bActive ? 3.f : 0.f);
		return;
	}
	Mesh->SetVisibility(bActive);
	Fire->SetVisibility(false);
	Light->SetIntensity(bActive ? 9.f * Wave : 0.f);
}

// --- Crows -----------------------------------------------------------------

ASutureFlock::ASutureFlock()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

void ASutureFlock::BeginPlay()
{
	Super::BeginPlay();
	if (!FApp::CanEverRender()) { SetActorTickEnabled(false); return; }
	UStaticMesh* Body = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_CrowBody.SM_CrowBody"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UStaticMesh* Wing = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_CrowWing.SM_CrowWing"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Body || !Wing) { SetActorTickEnabled(false); return; }
	for (int32 i = 0; i < Count; ++i)
	{
		FBird B;
		const float Angle = FMath::FRandRange(0.f, 360.f);
		B.Pos = GetActorLocation() + FRotator(0.f, Angle, 0.f).Vector() * FMath::Sqrt(FMath::FRand()) * Radius;
		FHitResult Hit;
		if (!bCircling && GetWorld()->LineTraceSingleByObjectType(Hit, B.Pos + FVector(0, 0, 400), B.Pos - FVector(0, 0, 800), FCollisionObjectQueryParams(ECC_WorldStatic))) B.Pos = Hit.Location;
		B.Vel = FVector::ZeroVector;
		B.Yaw = FMath::FRandRange(0.f, 360.f);
		B.Phase = FMath::FRandRange(0.f, 10.f);
		B.Hop = 0.f;
		B.Delay = FMath::FRandRange(0.f, 0.5f);
		Birds.Add(B);
		for (int32 k = 0; k < 3; ++k)
		{
			UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
			C->SetStaticMesh(k == 0 ? Body : Wing);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCullDistance(bCircling ? 30000.f : 9000.f);
			C->SetCanEverAffectNavigation(false);
			C->SetupAttachment(RootComponent);
			C->SetUsingAbsoluteLocation(true);
			C->SetUsingAbsoluteRotation(true);
			C->RegisterComponent();
			Parts.Add(C);
		}
	}
}

void ASutureFlock::Tick(float Dt)
{
	Super::Tick(Dt);
	Time += Dt;
	const float Near = NearestPlayer(this);
	if (!bCircling)
	{
		if (Near > 12000.f) return;
		if (!bFlying && Near < Radius + 550.f)
		{
			bFlying = true;
			FlightTime = 0.f;
			USutureFxLib::Sound(this, "Crows", GetActorLocation(), 0.8f);
			FVector At = GetActorLocation();
			NearestPlayer(this, &At);
			for (FBird& B : Birds)
			{
				const FVector Away = (B.Pos - At).GetSafeNormal2D();
				B.Vel = (Away + FMath::VRand() * 0.5f).GetSafeNormal2D() * FMath::FRandRange(550.f, 850.f) + FVector(0, 0, FMath::FRandRange(320.f, 560.f));
				B.Yaw = B.Vel.Rotation().Yaw;
			}
		}
		else if (bFlying)
		{
			FlightTime += Dt;
			// They come back once the place has been quiet for a while.
			if (FlightTime > 45.f && Near > 3500.f)
			{
				bFlying = false;
				for (FBird& B : Birds)
				{
					B.Pos = GetActorLocation() + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::Sqrt(FMath::FRand()) * Radius;
					FHitResult Hit;
					if (GetWorld()->LineTraceSingleByObjectType(Hit, B.Pos + FVector(0, 0, 400), B.Pos - FVector(0, 0, 800), FCollisionObjectQueryParams(ECC_WorldStatic))) B.Pos = Hit.Location;
				}
			}
		}
	}
	const bool bGone = bFlying && FlightTime > 14.f;
	for (int32 i = 0; i < Birds.Num(); ++i)
	{
		FBird& B = Birds[i];
		float Flap = 0.f, Fold = 1.f, Pitch = 0.f, Roll = 0.f, Lift = 0.f;
		const float T = Time + B.Phase;
		if (bCircling)
		{
			const float R = Radius * (0.6f + 0.08f * i), Speed = 750.f / R, A = T * Speed + i * 1.7f;
			B.Pos = GetActorLocation() + FVector(FMath::Cos(A) * R, FMath::Sin(A) * R, 130.f * FMath::Sin(T * 0.4f + i));
			B.Yaw = FMath::RadiansToDegrees(A) + 90.f;
			Roll = 18.f;
			Fold = 0.f;
			Flap = FMath::Sin(T * 7.f) * 34.f * FMath::Clamp(FMath::Sin(T * 0.7f + i) + 0.4f, 0.1f, 1.f);
		}
		else if (bFlying)
		{
			if (FlightTime < B.Delay) continue;
			B.Vel.Z = FMath::FInterpTo(B.Vel.Z, 190.f, Dt, 0.4f);
			B.Pos += B.Vel * Dt;
			Fold = 0.f;
			Pitch = 14.f;
			Flap = FMath::Sin(T * 21.f) * 48.f;
		}
		else
		{
			// On the ground: small hops, then pecking.
			const float Cycle = FMath::Fmod(T, 3.1f);
			if (Cycle < 0.25f)
			{
				if (B.Hop <= 0.f) B.Yaw += FMath::FRandRange(-80.f, 80.f);
				B.Hop = 1.f;
				Lift = 14.f * FMath::Sin(Cycle / 0.25f * PI);
				const FVector Next = B.Pos + FRotator(0.f, B.Yaw, 0.f).Vector() * 70.f * Dt;
				if (FVector::Dist2D(Next, GetActorLocation()) < Radius) B.Pos = Next; else B.Yaw += 180.f;
			}
			else
			{
				B.Hop = 0.f;
				if (Cycle > 1.4f && Cycle < 2.6f) Pitch = -38.f * FMath::Abs(FMath::Sin((Cycle - 1.4f) * 7.8f));
			}
		}
		const FTransform Root(FRotator(Pitch, B.Yaw, Roll), B.Pos + FVector(0, 0, Lift));
		for (int32 k = 0; k < 3; ++k)
		{
			UStaticMeshComponent* C = Parts[i * 3 + k];
			C->SetVisibility(!bGone);
			if (k == 0) { C->SetWorldTransform(Root); continue; }
			// The wing mesh points to the right of the bird. The left one is its mirror image.
			const float Side = k == 1 ? 1.f : -1.f;
			const FRotator Local(0.f, Side * Fold * 72.f, -Side * (Flap + Fold * -14.f));
			C->SetWorldTransform(FTransform(Local, FVector(2.f, Side * 5.f, 17.f), FVector(1.f, Side, 1.f)) * Root);
		}
	}
}

// --- Tutorial --------------------------------------------------------------

struct FSutureStep { const TCHAR* Title; const TCHAR* Text; const TCHAR* Keys; float Needed; };
enum : int32 { StepMove, StepLook, StepTalk, StepSprint, StepDodge, StepLight, StepHeavy, StepLock, StepSkill, StepGuard, StepParry, StepHeal, StepRest, StepCount };

static const FSutureStep GSteps[StepCount] =
{
	{ TEXT("Marcher"), TEXT("Avancez dans le camp."), TEXT("{Move}"), 450.f },
	{ TEXT("Regarder"), TEXT("Tournez la caméra autour de vous."), TEXT("{Look}"), 150.f },
	{ TEXT("Parler"), TEXT("Approchez-vous de la Passeuse et parlez-lui."), TEXT("{Interact}"), 1.f },
	{ TEXT("Courir"), TEXT("Maintenez la course. Elle consomme de l'endurance, la barre verte."), TEXT("{Sprint}   maintenue"), 700.f },
	{ TEXT("Esquiver"), TEXT("Esquivez deux fois. Aucun coup ne vous touche au début du mouvement."), TEXT("{Dodge}"), 2.f },
	{ TEXT("Attaque légère"), TEXT("Placez-vous devant un pantin et frappez trois fois."), TEXT("{Light}"), 3.f },
	{ TEXT("Attaque lourde"), TEXT("Plus lente, elle brise mieux l'équilibre de l'ennemi."), TEXT("{Heavy}"), 1.f },
	{ TEXT("Verrouiller"), TEXT("Verrouillez un pantin : la caméra et vos coups le suivent."), TEXT("{Lock}"), 1.f },
	{ TEXT("Compétence"), TEXT("Utilisez une compétence de classe. Elle coûte de la volonté, la barre bleue."), TEXT("{SkillA}   ou   {SkillB}"), 1.f },
	{ TEXT("Se protéger"), TEXT("Gardez la garde levée. Chaque coup bloqué coûte de l'endurance."), TEXT("{Guard}   maintenue"), 1.2f },
	{ TEXT("Parer"), TEXT("Rejoignez le Vétéran. Levez la garde juste avant son coup pour le parer, puis achevez-le si vous voulez."), TEXT("{Guard}   au dernier moment"), 1.f },
	{ TEXT("Se soigner"), TEXT("Buvez une fiole. Chaque repos les remplit."), TEXT("{Heal}"), 1.f },
	{ TEXT("Se reposer"), TEXT("Suivez le chemin jusqu'à l'Ancre de la Lande et reposez-vous. Vous y dépenserez vos Éclats."), TEXT("{Interact}"), 1.f },
};

int32 USutureTutorial::GetStepCount() const { return StepCount; }
const TCHAR* USutureTutorial::Title() const { return IsRunning() ? GSteps[Step].Title : TEXT(""); }
const TCHAR* USutureTutorial::Text() const { return IsRunning() ? GSteps[Step].Text : TEXT(""); }
const TCHAR* USutureTutorial::Keys() const { return IsRunning() ? GSteps[Step].Keys : TEXT(""); }
float USutureTutorial::Progress() const { return IsRunning() ? FMath::Clamp(Done / GSteps[Step].Needed, 0.f, 1.f) : 0.f; }

static ASutureEnemy* FindEnemy(const UWorld* World, FName Id, const FVector& From)
{
	ASutureEnemy* Best = nullptr;
	for (TActorIterator<ASutureEnemy> It(World); It; ++It)
	{
		if (It->EnemyId == Id && It->IsAlive() && (!Best || FVector::Dist(It->GetActorLocation(), From) < FVector::Dist(Best->GetActorLocation(), From))) Best = *It;
	}
	return Best;
}

bool USutureTutorial::Goal(FVector& Out) const
{
	const ASuturePlayerController* PC = Cast<ASuturePlayerController>(GetOwner());
	const ASuturePlayer* P = PC ? PC->Body() : nullptr;
	if (!P || !IsRunning()) return false;
	const AActor* A = nullptr;
	if (Step == StepTalk) { for (TActorIterator<ASutureNpc> It(GetWorld()); It; ++It) if (It->NpcId == "Passeuse") A = *It; }
	else if (Step >= StepLight && Step <= StepSkill) A = FindEnemy(GetWorld(), "Pantin", P->GetActorLocation());
	else if (Step == StepParry) A = FindEnemy(GetWorld(), "Veteran", P->GetActorLocation());
	else if (Step == StepRest) { for (TActorIterator<ASutureAnchor> It(GetWorld()); It; ++It) if (It->AnchorId == "Lande") A = *It; }
	if (!A) return false;
	Out = A->GetActorLocation();
	return true;
}

void USutureTutorial::Finish()
{
	if (Step >= 0) UE_LOG(LogSuture, Display, TEXT("[TUTORIAL] Finished at step %d of %d"), Step + 1, StepCount);
	Step = -1;
	bChecked = true;
	USutureGameInstance* GI = USutureGameInstance::Get(this);
	GI->Save->bTutorialDone = true;
	GI->Store();
}

void USutureTutorial::Next()
{
	UE_LOG(LogSuture, Display, TEXT("[TUTORIAL] Step %s done after %.1f s"), GSteps[Step].Title, GetWorld()->GetTimeSeconds() - StepStart);
	USutureFxLib::Sound(this, "Heal", GetOwner<ASuturePlayerController>()->Body()->GetActorLocation(), 0.5f);
	Done = 0.f;
	Since = 0.f;
	StepStart = GetWorld()->GetTimeSeconds();
	if (++Step < StepCount) return;
	Step = StepCount - 1;
	Finish();
}

bool USutureTutorial::Update(ASuturePlayer* P, float Dt)
{
	const FSutureAction& A = P->GetLocalAction();
	const bool bNew = A.Type != ESutureActionType::None && (A.Type != LastType || P->GetActionElapsed() < LastElapsed);
	LastType = A.Type;
	LastElapsed = P->GetActionElapsed();
	const FSutureClassRow* Row = P->GetClassRow();
	const ASuturePlayerController* PC = GetOwner<ASuturePlayerController>();
	const float Moved = FMath::Min(FVector::Dist2D(P->GetActorLocation(), LastAt), 200.f);
	const FRotator Look = PC->GetControlRotation();
	const float Turned = FMath::Abs(FMath::FindDeltaAngleDegrees(LastLook.Yaw, Look.Yaw)) + FMath::Abs(FMath::FindDeltaAngleDegrees(LastLook.Pitch, Look.Pitch));
	LastAt = P->GetActorLocation();
	LastLook = Look;
	if (!Row) return false;
	switch (Step)
	{
	case StepMove: Done += Moved; break;
	case StepLook: Done += Turned; break;
	case StepTalk: if (PC->Speaker.IsValid() && !PC->Speech.IsEmpty()) Done = 1.f; break;
	case StepSprint: if (P->IsSprinting()) Done += Moved; break;
	case StepDodge: Done += bNew && A.Type == ESutureActionType::Dodge; break;
	case StepLight: Done += bNew && A.Type == ESutureActionType::Attack && Row->Light.Contains(A.Attack); break;
	case StepHeavy: Done += bNew && A.Attack == Row->Heavy && A.Type == ESutureActionType::Attack; break;
	case StepLock: if (P->GetLockTarget()) Done = 1.f; break;
	case StepSkill: Done += bNew && A.Type == ESutureActionType::Attack && (A.Attack == Row->SkillA || A.Attack == Row->SkillB); break;
	case StepGuard: if (P->bBlocking) Done += Dt; break;
	case StepParry:
	{
		// Beating the instructor without a parry also counts: nobody stays stuck here.
		if (P->LastParry > StepStart) Done = 1.f;
		const ASutureEnemy* V = FindEnemy(GetWorld(), "Veteran", P->GetActorLocation());
		Wait = V ? 0.f : Wait + Dt;
		if (Wait > 3.f) Done = 1.f;
		break;
	}
	case StepHeal: if (P->Flasks <= 0 || (bNew && A.Type == ESutureActionType::Heal)) Done = 1.f; break;
	default: break;
	}
	return Done >= GSteps[Step].Needed;
}

void USutureTutorial::TickComponent(float Dt, ELevelTick Type, FActorComponentTickFunction* Fn)
{
	Super::TickComponent(Dt, Type, Fn);
	Since += Dt;
	ASuturePlayerController* PC = GetOwner<ASuturePlayerController>();
	ASuturePlayer* P = PC ? PC->Body() : nullptr;
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!P || !GS || !GS->LastAnchor || !P->GetClassRow()) return;
	if (!bChecked)
	{
		bChecked = true;
		const USutureGameInstance* GI = USutureGameInstance::Get(this);
		if (GI->bBot || GI->Save->bTutorialDone || GS->LastAnchor->AnchorId != "Seuil") return;
		Step = 0;
		LastAt = P->GetActorLocation();
		LastLook = PC->GetControlRotation();
		StepStart = GetWorld()->GetTimeSeconds();
		UE_LOG(LogSuture, Display, TEXT("[TUTORIAL] Started"));
	}
	if (!IsRunning()) return;
	// Whoever reaches the first anchor of the road is ready, whatever was skipped.
	if (GS->LastAnchor->AnchorId != "Seuil") { Finish(); return; }
	if (Update(P, Dt)) Next();
}
