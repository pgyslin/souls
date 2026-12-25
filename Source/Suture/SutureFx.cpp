#include "SutureFx.h"
#include "SutureCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#include "UObject/StrongObjectPtr.h"

static UStaticMesh* FxMesh(const TCHAR* Name, const TCHAR* Fallback)
{
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/FX/%s.%s"), Name, Name), nullptr, LOAD_NoWarn | LOAD_Quiet);
	return Mesh ? Mesh : LoadObject<UStaticMesh>(nullptr, Fallback);
}

ASutureFxActor::ASutureFxActor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Sparks = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Sparks");
	Shape = CreateDefaultSubobject<UStaticMeshComponent>("Shape");
	Light = CreateDefaultSubobject<UPointLightComponent>("Light");
	for (UPrimitiveComponent* C : { static_cast<UPrimitiveComponent*>(Sparks), static_cast<UPrimitiveComponent*>(Shape) })
	{
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->bAffectDistanceFieldLighting = false;
	}
	Light->SetupAttachment(RootComponent);
	Light->SetCastShadows(false);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
}

void ASutureFxActor::Setup(ESutureFx InKind, FLinearColor InColor, float InScale, float InDuration)
{
	Kind = InKind;
	Color = InColor;
	Scale = InScale;
	int32 Count = 14;
	float Speed = 420.f;
	float Up = 160.f;
	const TCHAR* ShapeName = nullptr;
	switch (Kind)
	{
	case ESutureFx::Hit: Duration = 0.45f; LightPower = 6.f; break;
	case ESutureFx::Block: Duration = 0.35f; Count = 18; LightPower = 14.f; Speed = 520.f; break;
	case ESutureFx::Parry: Duration = 0.55f; Count = 34; Speed = 760.f; LightPower = 60.f; ShapeName = TEXT("SM_Ring"); break;
	case ESutureFx::Heal: Duration = 1.1f; Count = 22; Speed = 70.f; Up = 190.f; Gravity = -60.f; LightPower = 18.f; break;
	case ESutureFx::Blink: Duration = 0.6f; Count = 26; Speed = 300.f; Gravity = 0.f; LightPower = 30.f; break;
	case ESutureFx::Muzzle: Duration = 0.18f; Count = 10; Speed = 700.f; Up = 0.f; LightPower = 40.f; break;
	case ESutureFx::Shockwave: Duration = 0.65f; Count = 30; Speed = 650.f; Up = 260.f; LightPower = 40.f; ShapeName = TEXT("SM_Ring"); break;
	case ESutureFx::Explosion: Duration = 0.75f; Count = 40; Speed = 720.f; Up = 380.f; LightPower = 90.f; ShapeName = TEXT("SM_Ring"); break;
	case ESutureFx::Slash: Duration = 0.22f; Count = 0; LightPower = 4.f; ShapeName = TEXT("SM_Arc"); break;
	case ESutureFx::Cast: Duration = 0.5f; Count = 16; Speed = 160.f; Gravity = -120.f; LightPower = 22.f; break;
	case ESutureFx::Telegraph: Duration = 1.f; Count = 0; LightPower = 8.f; ShapeName = TEXT("SM_Disc"); break;
	case ESutureFx::Implode: Duration = 0.7f; Count = 40; Speed = -900.f; Up = 60.f; Gravity = 0.f; LightPower = 50.f; ShapeName = TEXT("SM_Ring"); break;
	}
	if (InDuration > 0.f) Duration = InDuration;

	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_FX.M_FX"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!Base) Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
	if (Count > 0)
	{
		Sparks->SetStaticMesh(FxMesh(TEXT("SM_Shard"), TEXT("/Engine/BasicShapes/Cube.Cube")));
		SparkMat = UMaterialInstanceDynamic::Create(Base, this);
		SparkMat->SetVectorParameterValue("Color", Color);
		SparkMat->SetScalarParameterValue("Fade", 1.f);
		Sparks->SetMaterial(0, SparkMat);
		for (int32 i = 0; i < Count; ++i)
		{
			FSpark S;
			const FVector Dir = Kind == ESutureFx::Muzzle ? FMath::VRandCone(GetActorForwardVector(), 0.4f) : FMath::VRand();
			S.Pos = Speed < 0.f ? Dir * 700.f * Scale * FMath::FRandRange(0.4f, 1.f) : Dir * 12.f * Scale;
			if (Kind == ESutureFx::Heal) S.Pos = FVector(Dir.X * 70.f, Dir.Y * 70.f, FMath::FRandRange(-80.f, 20.f));
			S.Vel = Dir * Speed * FMath::FRandRange(0.35f, 1.f) * FMath::Sqrt(Scale) + FVector(0, 0, Up * FMath::FRandRange(0.3f, 1.f));
			S.Life = FMath::FRandRange(0.5f, 1.f);
			S.Size = FMath::FRandRange(0.5f, 1.4f) * FMath::Sqrt(Scale);
			Data.Add(S);
			Sparks->AddInstance(FTransform(FQuat::Identity, S.Pos, FVector(0.001f)));
		}
	}
	if (ShapeName)
	{
		Shape->SetStaticMesh(FxMesh(ShapeName, TEXT("/Engine/BasicShapes/Plane.Plane")));
		ShapeMat = UMaterialInstanceDynamic::Create(Base, this);
		ShapeMat->SetVectorParameterValue("Color", Color);
		Shape->SetMaterial(0, ShapeMat);
	}
	Light->SetLightColor(Color);
	Light->SetAttenuationRadius(500.f + 350.f * Scale);
	SetLifeSpan(Duration + 0.1f);
	Tick(0.f);
}

void ASutureFxActor::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	const float T = FMath::Clamp(Age / Duration, 0.f, 1.f);
	Light->SetIntensity(LightPower * Scale * FMath::Square(1.f - T));

	for (int32 i = 0; i < Data.Num(); ++i)
	{
		FSpark& S = Data[i];
		S.Vel.Z -= Gravity * Dt;
		S.Pos += S.Vel * Dt;
		const float Left = FMath::Max(0.f, 1.f - T / S.Life);
		const float Stretch = FMath::Clamp(S.Vel.Size() / 260.f, 0.6f, 3.5f);
		const FVector Size = FVector(0.035f * Stretch, 0.012f, 0.012f) * S.Size * Left;
		const FVector Local = GetActorTransform().InverseTransformVector(S.Vel);
		Sparks->UpdateInstanceTransform(i, FTransform(Local.Rotation(), GetActorTransform().InverseTransformVector(S.Pos), Size.ComponentMax(FVector(0.0001f))), false, i == Data.Num() - 1, true);
	}
	if (ShapeMat)
	{
		float Fade = 1.f - T;
		FVector Size(1.f);
		switch (Kind)
		{
		case ESutureFx::Parry: Size = FVector(0.3f + T * 1.6f); break;
		case ESutureFx::Shockwave: case ESutureFx::Explosion: Size = FVector(Scale * FMath::Sqrt(T) * 1.05f, Scale * FMath::Sqrt(T) * 1.05f, 1.f); break;
		case ESutureFx::Implode: Size = FVector(Scale * (1.02f - T), Scale * (1.02f - T), 1.f); Fade = 0.3f + 0.7f * T; break;
		case ESutureFx::Telegraph: Size = FVector(Scale, Scale, 1.f); Fade = 0.12f + 0.5f * T; break;
		case ESutureFx::Slash: Size = FVector(Scale); Fade = 0.07f * (1.f - T); ShapeMat->SetScalarParameterValue("Sweep", FMath::Min(1.f, T * 1.8f)); break;
		default: break;
		}
		Shape->SetRelativeScale3D(Size.ComponentMax(FVector(0.001f)));
		ShapeMat->SetScalarParameterValue("Fade", Fade);
	}
}

ASutureFxActor* USutureFxLib::Burst(const UObject* Context, ESutureFx Kind, const FVector& At, const FLinearColor& Color, float Scale, const FRotator& Rot, float Duration)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World || World->GetNetMode() == NM_DedicatedServer) return nullptr;
	static const TMap<ESutureFx, FName> Sounds = {
		{ ESutureFx::Hit, "Hit" }, { ESutureFx::Block, "Block" }, { ESutureFx::Parry, "Parry" }, { ESutureFx::Heal, "Heal" },
		{ ESutureFx::Blink, "Blink" }, { ESutureFx::Shockwave, "Impact" }, { ESutureFx::Explosion, "Explosion" }, { ESutureFx::Implode, "Implode" }
	};
	if (const FName* Name = Sounds.Find(Kind)) Sound(Context, *Name, At, 1.f);
	if (!FApp::CanEverRender()) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ASutureFxActor* Fx = World->SpawnActor<ASutureFxActor>(At, Rot, Params);
	if (Fx) Fx->Setup(Kind, Color, Scale, Duration);
	return Fx;
}

void USutureFxLib::AttackFx(ASutureCharacter* C, const FSutureAttackRow& Row)
{
	const FVector At = C->GetActorLocation();
	const float Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Sound(C, Row.Sound, At, 1.f);
	switch (Row.Type)
	{
	case ESutureAttackType::Melee:
	{
		const float Roll = (GetTypeHash(C->GetLocalAction().Attack) % 5) * 22.f - 44.f;
		FRotator Rot = C->GetActorRotation();
		Rot.Roll = Row.Angle > 200.f ? 0.f : Roll;
		Burst(C, ESutureFx::Slash, At + FVector(0, 0, Half * 0.2f), Row.Color, (Row.Range + C->GetCapsuleComponent()->GetScaledCapsuleRadius()) / 100.f, Rot);
		break;
	}
	case ESutureAttackType::Projectile:
		Burst(C, ESutureFx::Muzzle, At + C->GetActorForwardVector() * 95.f + FVector(0, 0, Half * 0.42f), Row.Color, 1.f, C->GetActorRotation());
		break;
	case ESutureAttackType::Blink:
		Burst(C, ESutureFx::Blink, At, Row.Color, 1.5f);
		break;
	case ESutureAttackType::Slow:
		Burst(C, ESutureFx::Shockwave, At - FVector(0, 0, Half - 12.f), Row.Color, Row.Radius / 100.f);
		break;
	case ESutureAttackType::Pull:
		Burst(C, ESutureFx::Implode, At - FVector(0, 0, Half - 30.f), Row.Color, Row.Radius / 100.f);
		break;
	default:
		Burst(C, ESutureFx::Cast, At + FVector(0, 0, Half * 0.5f), Row.Color, 1.2f);
		break;
	}
}

USoundBase* USutureFxLib::FindSound(FName Name)
{
	static TMap<FName, TStrongObjectPtr<USoundBase>> Cache;
	if (const TStrongObjectPtr<USoundBase>* Found = Cache.Find(Name)) return Found->Get();
	USoundBase* Loaded = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("/Game/Audio/S_%s.S_%s"), *Name.ToString(), *Name.ToString()), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Cache.Add(Name, TStrongObjectPtr<USoundBase>(Loaded));
	return Loaded;
}

void USutureFxLib::Sound(const UObject* Context, FName Name, const FVector& At, float Volume)
{
	if (Name.IsNone() || !FApp::CanEverRenderAudio()) return;
	static TStrongObjectPtr<USoundAttenuation> Attenuation;
	if (!Attenuation.IsValid())
	{
		USoundAttenuation* A = NewObject<USoundAttenuation>();
		A->Attenuation.AttenuationShapeExtents = FVector(350.f);
		A->Attenuation.FalloffDistance = 4500.f;
		A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::NaturalSound;
		A->Attenuation.dBAttenuationAtMax = -50.f;
		Attenuation.Reset(A);
	}
	USoundBase* S = FindSound(FName(*FString::Printf(TEXT("%s_%d"), *Name.ToString(), FMath::RandRange(1, 3))));
	if (!S) S = FindSound(Name);
	if (S) UGameplayStatics::PlaySoundAtLocation(Context, S, At, FRotator::ZeroRotator, Volume, FMath::FRandRange(0.92f, 1.08f), 0.f, Attenuation.Get());
}
