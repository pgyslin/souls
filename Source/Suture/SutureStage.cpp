#include "SutureStage.h"
#include "SutureCinematic.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"

ASutureStage::ASutureStage()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	auto Lamp = [this](const TCHAR* Name, const FVector& At, const FLinearColor& Color, float Power)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(Name);
		L->SetupAttachment(RootComponent);
		L->SetRelativeLocation(At);
		L->SetLightColor(Color);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetIntensity(Power);
		L->SetAttenuationRadius(700.f);
		L->SetSourceRadius(30.f);
		L->SetCastShadows(false);
		return L;
	};
	Key = Lamp(TEXT("Key"), FVector(170, -150, 90), FLinearColor(1.f, 0.86f, 0.70f), 0.f);
	Rim = Lamp(TEXT("Rim"), FVector(-150, 130, 120), FLinearColor::White, 0.f);
}

ASutureStage* ASutureStage::Find(const UObject* World)
{
	for (TActorIterator<ASutureStage> It(World->GetWorld()); It; ++It) return *It;
	return nullptr;
}

ASutureStage* ASutureStage::Show(const UObject* World, FName Class)
{
	const ASutureCinematic* C = ASutureCinematic::Find(World);
	if (!C) return nullptr;
	ASutureStage* S = Find(World);
	if (!S)
	{
		S = World->GetWorld()->SpawnActor<ASutureStage>();
		const FVector Eye = C->MenuView.GetLocation();
		const FRotator Ahead(0.f, C->MenuView.Rotator().Yaw, 0.f);
		FVector At = Eye + Ahead.Vector() * 420.f;
		FHitResult Hit;
		if (World->GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 400), At - FVector(0, 0, 1500), FCollisionObjectQueryParams(ECC_WorldStatic))) At = Hit.Location;
		S->Spot = At;
		S->Facing = FRotator(0.f, Ahead.Yaw + 180.f - 22.f, 0.f);
		const FVector From = At - Ahead.Vector() * 430.f + FVector(0, 0, 138), To = At + FVector(0, 0, 98);
		S->View = FTransform((To - From).Rotation(), From);
		S->SetActorLocationAndRotation(At + FVector(0, 0, 95), FRotator(0.f, Ahead.Yaw + 180.f, 0.f));
	}
	S->bOn = true;
	S->Dress(true);
	S->Enter(Class);
	return S;
}

void ASutureStage::Hide(const UObject* World)
{
	ASutureStage* S = Find(World);
	if (!S || !S->bOn) return;
	S->bOn = false;
	S->Dress(false);
	if (S->Figure) { S->Figure->Destroy(); S->Figure = nullptr; }
	S->Shown = NAME_None;
}

/** The figures of the menu leave the picture. */
void ASutureStage::Dress(bool bEmpty)
{
	if (!bEmpty) { for (const TWeakObjectPtr<AActor>& A : Hidden) if (A.IsValid()) A->SetActorHiddenInGame(false); Hidden.Reset(); return; }
	if (Hidden.Num()) return;
	for (TActorIterator<ASutureProp> It(GetWorld()); It; ++It) if (FVector::Dist(It->GetActorLocation(), Spot) < 1500.f) { It->SetActorHiddenInGame(true); Hidden.Add(*It); }
}

void ASutureStage::Enter(FName Class)
{
	if (Shown == Class && Figure) return;
	Shown = Class;
	Quiet = 0.f;
	if (!Figure)
	{
		FActorSpawnParameters How;
		How.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Figure = GetWorld()->SpawnActor<ASuturePlayer>(ASuturePlayer::StaticClass(), FTransform(Facing, Spot + FVector(0, 0, 96)), How);
	}
	if (!Figure) return;
	Figure->ClearAction();
	Figure->GetCharacterMovement()->StopMovementImmediately();
	Figure->SetActorLocationAndRotation(Spot + FVector(0, 0, 96), Facing, false, nullptr, ETeleportType::TeleportPhysics);
	Figure->ShowAs(Class);
	const FSutureClassRow* Row = USutureData::Get(this)->Class(Class);
	if (!Row) return;
	const FLinearColor C = Row->Color.GetClamped(0.f, 1.f);
	Rim->SetLightColor(FMath::Lerp(C, FLinearColor::White, 0.2f));
	USutureFxLib::Burst(this, ESutureFx::Blink, Spot + FVector(0, 0, 95), C, 0.8f);
	Orbit = 14.f;
}

void ASutureStage::Perform(FName Attack)
{
	if (!Figure || !USutureData::Get(this)->Attack(Attack)) return;
	Quiet = 0.f;
	Figure->ShowAttack(Attack, Facing.Yaw);
}

void ASutureStage::Move(FTransform& Out, float& Fov) const
{
	if (Blend <= 0.f) return;
	const float E = Blend * Blend * (3.f - 2.f * Blend);
	FTransform To = View;
	const FVector Centre = Spot + FVector(0, 0, 98);
	const FQuat Turn = FRotator(0.f, Orbit + 2.5f * FMath::Sin(GetWorld()->GetTimeSeconds() * 0.35f), 0.f).Quaternion();
	To.SetLocation(Centre + Turn.RotateVector(View.GetLocation() - Centre));
	To.SetRotation(Turn * View.GetRotation());
	Out.SetLocation(FMath::Lerp(Out.GetLocation(), To.GetLocation(), E));
	Out.SetRotation(FQuat::Slerp(Out.GetRotation(), To.GetRotation(), E));
	Fov = FMath::Lerp(Fov, 47.f, E);
}

void ASutureStage::Tick(float Dt)
{
	Super::Tick(Dt);
	Blend = FMath::FInterpConstantTo(Blend, bOn ? 1.f : 0.f, Dt, 1.5f);
	Orbit = FMath::FInterpTo(Orbit, 0.f, Dt, 1.8f);
	Key->SetIntensity(34.f * Blend);
	Rim->SetIntensity(55.f * Blend);
	if (!Figure || !bOn) return;
	Figure->Stamina = Figure->MaxStamina;
	Figure->Focus = Figure->MaxFocus;
	if (Figure->IsBusy()) { Quiet = 0.f; return; }
	// Attacks move the body: it walks back to its place.
	const FVector Away = Spot - Figure->GetActorLocation();
	if (Away.Size2D() > 28.f) { Figure->GetCharacterMovement()->bOrientRotationToMovement = true; Figure->AddMovementInput(Away.GetSafeNormal2D(), 0.5f); Quiet = 0.f; return; }
	Figure->SetActorRotation(FMath::RInterpTo(Figure->GetActorRotation(), Facing, Dt, 6.f));
	// Left alone, it shows what it can do from time to time.
	if ((Quiet += Dt) < 9.f) return;
	if (const FSutureClassRow* Row = Figure->GetClassRow(); Row && Row->Light.Num()) Perform(FMath::RandBool() ? Row->SkillA : Row->Light[FMath::RandHelper(Row->Light.Num())]);
}
