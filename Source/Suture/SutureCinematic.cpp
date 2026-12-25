#include "SutureCinematic.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureStage.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EngineUtils.h"
#include "Kismet/GameplayStatics.h"

ASutureCinematic::ASutureCinematic()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

ASutureCinematic* ASutureCinematic::Find(const UObject* World)
{
	for (TActorIterator<ASutureCinematic> It(World->GetWorld()); It; ++It) return *It;
	return nullptr;
}

const FString& ASutureCinematic::Subtitle() const
{
	static const FString Empty;
	return Shots.IsValidIndex(Index) ? Shots[Index].Subtitle : Empty;
}

float ASutureCinematic::Fade() const
{
	if (!Shots.IsValidIndex(Index)) return 0.f;
	// Shots without their own voice line continue the previous one: they are plain cuts.
	const bool bCutIn = IsCut(Index);
	const bool bCutOut = IsCut(Index + 1);
	const float In = Index == 0 ? 2.2f : bCutIn ? 0.01f : 0.7f;
	const float Out = Index == Shots.Num() - 1 ? 2.2f : bCutOut ? 0.01f : 0.6f;
	return FMath::Max(1.f - FMath::Clamp(Time / In, 0.f, 1.f), FMath::Clamp((Time - Shots[Index].Duration + Out) / Out, 0.f, 1.f));
}

void ASutureCinematic::Play(ASuturePlayerController* PC)
{
	ASutureCinematic* C = Find(PC);
	if (!C || C->Shots.IsEmpty()) return;
	C->Viewer = PC;
	C->Index = 0;
	C->BeginShot();
	UE_LOG(LogSuture, Display, TEXT("[INTRO] Start, %d shots"), C->Shots.Num());
}

void ASutureCinematic::Stop(ASuturePlayerController* PC)
{
	ASutureCinematic* C = Find(PC);
	if (!C) return;
	C->Index = -1;
	if (C->Voice) C->Voice->FadeOut(0.3f, 0.f);
	USutureGameInstance* GI = USutureGameInstance::Get(PC);
	GI->Save->bIntroSeen = true;
	GI->Store();
}

void ASutureCinematic::BeginShot()
{
	Time = 0.f;
	bSounded = false;
	for (TActorIterator<ASutureProp> It(GetWorld()); It; ++It)
	{
		It->Restart();
		for (const FSutureCue& C : Shots[Index].Cues) if (It->Tags.Contains(C.Actor)) It->Perform(C.Anim, C.From, C.Rate);
	}
	if (Shots[Index].Voice.IsNone()) return;
	if (Voice) Voice->FadeOut(0.2f, 0.f);
	Voice = nullptr;
	if (USoundBase* S = USutureFxLib::FindSound(Shots[Index].Voice)) Voice = UGameplayStatics::SpawnSound2D(this, S, FMath::Max(0.001f, USutureGameInstance::Get(this)->Save->Options.Voices));
}

void ASutureCinematic::Apply(const FTransform& T, float Fov)
{
	if (!Camera)
	{
		Camera = GetWorld()->SpawnActor<ACameraActor>();
		Camera->GetCameraComponent()->SetConstraintAspectRatio(false);
	}
	Camera->SetActorTransform(T);
	Camera->GetCameraComponent()->SetFieldOfView(Fov);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController(); PC && PC->GetViewTarget() != Camera) PC->SetViewTarget(Camera);
}

void ASutureCinematic::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Shots.IsValidIndex(Index))
	{
		MenuTime += Dt;
		FTransform T = MenuView;
		T.AddToTranslation(FVector(0.f, 60.f * FMath::Sin(MenuTime * 0.12f), 18.f * FMath::Sin(MenuTime * 0.19f)));
		float Fov = 55.f;
		if (const ASutureStage* Stage = ASutureStage::Find(this)) Stage->Move(T, Fov);
		Apply(T, Fov);
		return;
	}
	const FSutureShot& S = Shots[Index];
	Time += Dt;
	const float A = FMath::Clamp(Time / S.Duration, 0.f, 1.f);
	const float E = FMath::Lerp(A, A * A * (3.f - 2.f * A), 0.6f);
	const FQuat Q = FQuat::Slerp(S.From.GetRotation(), S.To.GetRotation(), E);
	// A little hand-held movement keeps long shots alive.
	FRotator Shake(0.18f * FMath::PerlinNoise1D(Time * 0.9f), 0.18f * FMath::PerlinNoise1D(Time * 0.8f + 9.f), 0.f);
	if (!S.Sound.IsNone() || S.Jolt > 0.f)
	{
		const float Since = Time - S.SoundAt;
		if (Since >= 0.f && !bSounded)
		{
			bSounded = true;
			if (USoundBase* Hit = USutureFxLib::FindSound(S.Sound)) UGameplayStatics::PlaySound2D(this, Hit, 0.8f * USutureFxLib::Loudness);
		}
		if (Since >= 0.f && Since < S.JoltTime)
		{
			const float J = S.Jolt * FMath::Square(1.f - Since / S.JoltTime);
			Shake += FRotator(J * FMath::PerlinNoise1D(Time * 17.f), J * FMath::PerlinNoise1D(Time * 15.f + 40.f), J * 0.6f * FMath::PerlinNoise1D(Time * 13.f + 80.f));
		}
	}
	Apply(FTransform(Q * Shake.Quaternion(), FMath::Lerp(S.From.GetLocation(), S.To.GetLocation(), E)), FMath::Lerp(S.FovFrom, S.FovTo, E));
	if (Time < S.Duration) return;
	if (++Index < Shots.Num()) { BeginShot(); return; }
	UE_LOG(LogSuture, Display, TEXT("[INTRO] Finished"));
	if (Viewer) Viewer->OpenScreen(ESutureScreen::Main);
}

// --- Presentation of a boss -------------------------------------------------

namespace
{
	/** Camera move in heights of the boss: X in front of it, Y to its right, Z above its feet. Look goes from the ground (0) to the head (1). */
	struct FBossCut { float Until; FVector A, B; float FovA, FovB, LookA, LookB; };
	struct FBossShow { FName Id; FName Voice; float BlowAt; FName Blow; float Jolt, JoltTime; FBossCut Cuts[3]; };
	const FBossShow Shows[] =
	{
		{ "Vharn", "Intro_4b", 0.64f, "Impact", 1.0f, 0.6f, {
			{ 0.30f, FVector(1.15f, -0.35f, 0.10f), FVector(0.80f, -0.22f, 0.16f), 44, 38, 1.f, 1.f },
			{ 0.60f, FVector(0.60f, 1.00f, 0.80f), FVector(0.98f, 0.68f, 0.42f), 48, 46, 0.85f, 0.95f },
			{ 1.00f, FVector(1.30f, -0.12f, 0.10f), FVector(2.00f, -0.36f, 0.24f), 50, 52, 0.85f, 0.75f } } },
		{ "Matriarche", "Intro_4c", 0.60f, "Zap", 1.4f, 1.3f, {
			{ 0.34f, FVector(1.70f, -1.05f, 0.18f), FVector(1.25f, -0.70f, 0.24f), 54, 48, 1.f, 1.f },
			{ 0.57f, FVector(0.70f, 1.75f, 0.60f), FVector(1.30f, 1.40f, 0.38f), 58, 54, 0.8f, 0.9f },
			{ 1.00f, FVector(1.70f, 0.12f, 0.14f), FVector(2.45f, -0.35f, 0.34f), 62, 58, 0.95f, 0.85f } } },
		{ "Osric", "Intro_4d", 0.61f, "Impact", 1.8f, 0.9f, {
			{ 0.36f, FVector(1.15f, 0.42f, 0.62f), FVector(0.85f, 0.22f, 0.86f), 46, 42, 1.12f, 1.14f },
			{ 0.66f, FVector(1.15f, -0.85f, 0.26f), FVector(1.55f, -0.55f, 0.14f), 54, 50, 0.7f, 0.8f },
			{ 1.00f, FVector(1.25f, 0.15f, 0.10f), FVector(1.95f, 0.40f, 0.22f), 50, 52, 0.9f, 0.78f } } },
		{ "Ouroth", NAME_None, 0.58f, "Roar", 2.4f, 2.2f, {
			{ 0.40f, FVector(1.45f, -0.75f, 0.07f), FVector(1.05f, -0.42f, 0.11f), 64, 56, 1.f, 1.f },
			{ 0.58f, FVector(1.55f, 1.05f, 0.95f), FVector(1.25f, 0.90f, 0.55f), 58, 56, 0.85f, 0.95f },
			{ 1.00f, FVector(1.40f, 0.00f, 0.05f), FVector(2.05f, -0.18f, 0.12f), 68, 62, 0.95f, 0.88f } } },
	};
	const FBossShow& ShowOf(FName Id)
	{
		for (const FBossShow& S : Shows) if (S.Id == Id) return S;
		return Shows[0];
	}
}

ASutureBossScene::ASutureBossScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	auto Light = [this](FName Id)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(Id);
		L->SetupAttachment(RootComponent);
		L->SetMobility(EComponentMobility::Movable);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(0.f);
		return L;
	};
	Rim = Light("Rim");
	Key = Light("Key");
	Key->SetCastShadows(false);
}

ASutureBossScene* ASutureBossScene::Present(ASuturePlayerController* PC, ASutureEnemy* Boss)
{
	if (!PC || !Boss || !Boss->GetRow()) return nullptr;
	ASutureBossScene* S = PC->GetWorld()->SpawnActor<ASutureBossScene>();
	S->Viewer = PC;
	S->Boss = Boss;
	S->Unit = Boss->GetRow()->CapsuleHalfHeight * 2.f;
	S->Camera = PC->GetWorld()->SpawnActor<ACameraActor>();
	UCameraComponent* C = S->Camera->GetCameraComponent();
	C->SetConstraintAspectRatio(false);
	C->PostProcessSettings.bOverride_VignetteIntensity = true;
	C->PostProcessSettings.VignetteIntensity = 0.85f;
	C->PostProcessSettings.bOverride_DepthOfFieldFstop = true;
	C->PostProcessSettings.DepthOfFieldFstop = 1.8f;
	C->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	S->Rim->SetLightColor(FMath::Lerp(Boss->GetRow()->Color.GetClamped(0.f, 1.f), FLinearColor::White, 0.25f));
	S->Rim->SetAttenuationRadius(S->Unit * 4.f);
	S->Key->SetLightColor(FLinearColor(1.f, 0.86f, 0.7f));
	S->Key->SetAttenuationRadius(S->Unit * 4.f);
	if (ASuturePlayer* P = PC->Body()) { P->SetGuard(false); P->SetSprint(false); }
	UE_LOG(LogSuture, Display, TEXT("[SCENE] %s is presented"), *Boss->EnemyId.ToString());
	return S;
}

float ASutureBossScene::Bars() const
{
	return FMath::SmoothStep(0.f, 0.5f, Age) * (1.f - FMath::SmoothStep(0.94f, 1.f, Progress));
}

float ASutureBossScene::Name() const
{
	const float From = Boss.IsValid() ? ShowOf(Boss->EnemyId).Cuts[1].Until : 0.6f;
	return FMath::SmoothStep(From, From + 0.09f, Progress) * (1.f - FMath::SmoothStep(0.94f, 1.f, Progress));
}

void ASutureBossScene::ShowParty(bool bShow)
{
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) It->GetMesh()->SetVisibility(bShow, true);
}

void ASutureBossScene::EndPlay(const EEndPlayReason::Type Reason)
{
	ShowParty(true);
	Super::EndPlay(Reason);
}

void ASutureBossScene::Finish()
{
	if (Viewer.IsValid())
	{
		if (ASuturePlayer* P = Viewer->Body())
		{
			if (Boss.IsValid()) Viewer->SetControlRotation(FRotator(-8.f, (Boss->GetActorLocation() - P->GetActorLocation()).Rotation().Yaw, 0.f));
			Viewer->SetViewTargetWithBlend(P, 0.7f, VTBlend_EaseInOut, 2.f);
		}
	}
	if (Camera) Camera->SetLifeSpan(1.5f);
	Destroy();
}

void ASutureBossScene::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	ShowParty(false);
	const bool bTaunt = Boss.IsValid() && Boss->GetLocalAction().Type == ESutureActionType::Taunt;
	bStarted |= bTaunt;
	// The entrance may arrive a little later than the order to watch it, and it may never come.
	if (!Viewer.IsValid() || !Boss.IsValid() || !Boss->IsAlive() || (bStarted && !bTaunt) || (!bStarted && Age > 2.f)) { Finish(); return; }
	const FBossShow& Show = ShowOf(Boss->EnemyId);
	Progress = bTaunt ? FMath::Clamp(Boss->GetActionElapsed() / FMath::Max(0.1f, Boss->GetEntranceLength()), 0.f, 1.f) : 0.f;

	int32 Now = 0;
	while (Now < 2 && Progress >= Show.Cuts[Now].Until) ++Now;
	const FVector Bone = Boss->GetMesh()->DoesSocketExist("head") ? Boss->GetMesh()->GetSocketLocation("head") : Boss->GetAimLocation();
	if (Now != Cut)
	{
		if (Cut < 0 && !Show.Voice.IsNone()) if (USoundBase* V = USutureFxLib::FindSound(Show.Voice)) UGameplayStatics::PlaySound2D(this, V, USutureFxLib::Loudness);
		Cut = Now;
		Head = Bone;
		Feet = Boss->GetActorLocation() - FVector(0, 0, Boss->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
		Facing = FRotator(0.f, Boss->GetActorRotation().Yaw, 0.f);
	}
	// The camera follows the head softly, so that a roar moves the boss in the picture and not the picture.
	Head = FMath::VInterpTo(Head, Bone, Dt, 3.5f);
	const FBossCut& C = Show.Cuts[Cut];
	const float From = Cut > 0 ? Show.Cuts[Cut - 1].Until : 0.f;
	const float T = FMath::Clamp((Progress - From) / (C.Until - From), 0.f, 1.f);
	const float E = 1.f - FMath::Square(1.f - T);
	const FVector Look = FMath::Lerp(Feet, Head, FMath::Lerp(C.LookA, C.LookB, E));
	FVector Eye = Feet + Facing.RotateVector(FMath::Lerp(C.A, C.B, E) * FVector(1.22f, 1.22f, 1.05f) * Unit);
	// Stay above the ground and in front of walls.
	FHitResult Hit;
	const FCollisionObjectQueryParams Solid(ECC_WorldStatic);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, Look, Eye, Solid)) Eye = Hit.Location + (Look - Eye).GetSafeNormal() * 30.f;
	if (GetWorld()->LineTraceSingleByObjectType(Hit, Eye + FVector(0, 0, 150), Eye - FVector(0, 0, 25), Solid) && Hit.Distance > 1.f) Eye.Z = FMath::Max(Eye.Z, Hit.Location.Z + 25.f);

	if (Progress >= Show.BlowAt)
	{
		if (Since < 0.f)
		{
			Since = 0.f;
			if (USoundBase* B = USutureFxLib::FindSound(Show.Blow)) UGameplayStatics::PlaySound2D(this, B, USutureFxLib::Loudness);
			if (Show.Blow != "Roar") if (USoundBase* R = USutureFxLib::FindSound("Roar")) UGameplayStatics::PlaySound2D(this, R, 0.8f * USutureFxLib::Loudness);
			USutureFxLib::Burst(this, ESutureFx::Explosion, Feet + Facing.Vector() * Unit * 0.25f, Boss->GetRow()->Color, FMath::Clamp(Unit / 220.f, 1.2f, 2.6f));
		}
		else Since += Dt;
	}
	FRotator Shake(0.25f * FMath::PerlinNoise1D(Age * 0.9f), 0.25f * FMath::PerlinNoise1D(Age * 0.8f + 9.f), 0.f);
	if (Since >= 0.f && Since < Show.JoltTime)
	{
		const float J = Show.Jolt * FMath::Square(1.f - Since / Show.JoltTime);
		Shake += FRotator(J * FMath::PerlinNoise1D(Age * 17.f), J * FMath::PerlinNoise1D(Age * 15.f + 40.f), J * 0.6f * FMath::PerlinNoise1D(Age * 13.f + 80.f));
	}
	Camera->SetActorLocationAndRotation(Eye, (Look - Eye).ToOrientationQuat() * Shake.Quaternion());
	UCameraComponent* Lens = Camera->GetCameraComponent();
	Lens->SetFieldOfView(FMath::Lerp(C.FovA, C.FovB, E));
	Lens->PostProcessSettings.DepthOfFieldFocalDistance = FVector::Dist(Eye, Look);
	if (Viewer->GetViewTarget() != Camera) Viewer->SetViewTarget(Camera);

	const float Power = FMath::Square(Unit / 100.f) * FMath::SmoothStep(0.f, 0.12f, Progress) * (1.f - FMath::SmoothStep(0.92f, 1.f, Progress));
	const float Flash = Since >= 0.f ? 1.f + 2.5f * FMath::Exp(-Since * 3.f) : 1.f;
	Rim->SetWorldLocation(Feet + Facing.RotateVector(FVector(-0.75f, 0.35f, 1.15f) * Unit));
	Rim->SetIntensity(28.f * Power * Flash);
	Key->SetWorldLocation(FMath::Lerp(Look, Eye, 0.8f) + FVector(0, 0, 0.35f * Unit));
	Key->SetIntensity(5.f * Power);
}

ASutureProp::ASutureProp()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Mesh = CreateDefaultSubobject<USkeletalMeshComponent>("Mesh");
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetRelativeRotation(FRotator(0.f, -90.f, 0.f));
	Weapon = CreateDefaultSubobject<UStaticMeshComponent>("Weapon");
	Weapon->SetupAttachment(Mesh, "hand_r");
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

void ASutureProp::BeginPlay()
{
	Super::BeginPlay();
	Start = GetActorTransform();
	if (!Mesh->GetSkeletalMeshAsset()) Weapon->AttachToComponent(RootComponent, FAttachmentTransformRules::KeepRelativeTransform);
	if (!Anim) return;
	Mesh->PlayAnimation(Anim, true);
	Mesh->SetPlayRate(Rate);
	Mesh->SetPosition(Offset, false);
}

void ASutureProp::Restart()
{
	SetActorTransform(Start);
	if (bPerformed && Anim)
	{
		Mesh->PlayAnimation(Anim, true);
		Mesh->SetPlayRate(Rate);
	}
	bPerformed = false;
	Mesh->SetPosition(Offset, false);
}

void ASutureProp::Perform(UAnimSequence* Scene, float From, float InRate)
{
	if (!Scene) return;
	bPerformed = true;
	Mesh->PlayAnimation(Scene, false);
	Mesh->SetPlayRate(InRate);
	Mesh->SetPosition(From, false);
}

void ASutureProp::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Drift.IsZero()) AddActorWorldOffset(Drift * Dt);
	if (!Spin.IsZero()) AddActorLocalRotation(Spin * Dt);
}
