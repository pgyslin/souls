#include "SutureCinematic.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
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
	const bool bCutIn = Index > 0 && Shots[Index].Voice.IsNone();
	const bool bCutOut = Shots.IsValidIndex(Index + 1) && Shots[Index + 1].Voice.IsNone();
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
	for (TActorIterator<ASutureProp> It(GetWorld()); It; ++It) It->Restart();
	if (Shots[Index].Voice.IsNone()) return;
	if (Voice) Voice->FadeOut(0.2f, 0.f);
	Voice = nullptr;
	if (USoundBase* S = USutureFxLib::FindSound(Shots[Index].Voice)) Voice = UGameplayStatics::SpawnSound2D(this, S);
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
		Apply(T, 55.f);
		return;
	}
	const FSutureShot& S = Shots[Index];
	Time += Dt;
	const float A = FMath::Clamp(Time / S.Duration, 0.f, 1.f);
	const float E = FMath::Lerp(A, A * A * (3.f - 2.f * A), 0.6f);
	const FQuat Q = FQuat::Slerp(S.From.GetRotation(), S.To.GetRotation(), E);
	// A little hand-held movement keeps long shots alive.
	const FRotator Shake(0.18f * FMath::PerlinNoise1D(Time * 0.9f), 0.18f * FMath::PerlinNoise1D(Time * 0.8f + 9.f), 0.f);
	Apply(FTransform(Q * Shake.Quaternion(), FMath::Lerp(S.From.GetLocation(), S.To.GetLocation(), E)), FMath::Lerp(S.FovFrom, S.FovTo, E));
	if (Time < S.Duration) return;
	if (++Index < Shots.Num()) { BeginShot(); return; }
	UE_LOG(LogSuture, Display, TEXT("[INTRO] Finished"));
	if (Viewer) Viewer->OpenScreen(ESutureScreen::Main);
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
	Mesh->SetPosition(Offset, false);
}

void ASutureProp::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Drift.IsZero()) AddActorWorldOffset(Drift * Dt);
	if (!Spin.IsZero()) AddActorLocalRotation(Spin * Dt);
}
