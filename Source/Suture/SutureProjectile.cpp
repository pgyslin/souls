#include "SutureProjectile.h"
#include "SutureCharacter.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

ASutureProjectile::ASutureProjectile()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(10.f);
	InitialLifeSpan = 6.f;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Light = CreateDefaultSubobject<UPointLightComponent>("Light");
	Light->SetupAttachment(Mesh);
	Light->SetCastShadows(false);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(5.f);
	Light->SetAttenuationRadius(420.f);
}

void ASutureProjectile::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureProjectile, AttackId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureProjectile, Shooter, COND_InitialOnly);
}

void ASutureProjectile::Launch(ASutureCharacter* From, const FVector& At, const FRotator& Rot, FName Attack, const FSutureAttackRow& Row, float InDamage)
{
	ASutureProjectile* P = From->GetWorld()->SpawnActorDeferred<ASutureProjectile>(StaticClass(), FTransform(Rot, At), From, From, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	P->AttackId = Attack;
	P->Shooter = From;
	P->Damage = InDamage;
	if (Row.Homing > 0.f)
	{
		TArray<ASutureCharacter*> Near;
		SutureOpponents(From, From->GetActorLocation(), 3000.f, Near);
		float Best = 0.55f;
		for (ASutureCharacter* C : Near)
		{
			const float Dot = FVector::DotProduct((C->GetActorLocation() - At).GetSafeNormal(), Rot.Vector());
			if (Dot > Best) { Best = Dot; P->Target = C; }
		}
	}
	P->FinishSpawning(FTransform(Rot, At));
}

void ASutureProjectile::BeginPlay()
{
	Super::BeginPlay();
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AttackId);
	if (!Row || !FApp::CanEverRender()) return;
	UStaticMesh* Bolt = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/SM_Bolt.SM_Bolt"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	Mesh->SetStaticMesh(Bolt ? Bolt : LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")));
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_FX.M_FX"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (Base)
	{
		UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(Base, this);
		Mat->SetVectorParameterValue("Color", Row->Color);
		Mesh->SetMaterial(0, Mat);
	}
	const float Size = FMath::Max(Row->Radius, 8.f) / 50.f;
	const float Stretch = FMath::Clamp(Row->Speed / 1200.f, 1.f, 5.f);
	SetActorScale3D(FVector(Size * Stretch, Size, Size));
	Light->SetLightColor(Row->Color);
}

void ASutureProjectile::Tick(float Dt)
{
	Super::Tick(Dt);
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AttackId);
	if (!Row) return;
	FRotator Rot = GetActorRotation();
	if (HasAuthority() && Target.IsValid() && Target->IsAlive())
	{
		Rot = FMath::RInterpConstantTo(Rot, (Target->GetAimLocation() - GetActorLocation()).Rotation(), Dt, Row->Homing);
	}
	const FVector From = GetActorLocation();
	const FVector To = From + Rot.Vector() * Row->Speed * Dt;
	const float Radius = FMath::Max(Row->Radius, 8.f);

	FCollisionQueryParams Query(NAME_None, false, this);
	Query.AddIgnoredActor(Shooter);
	FHitResult Wall;
	const bool bWall = GetWorld()->SweepSingleByObjectType(Wall, From, To, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(6.f), Query);
	const FVector End = bWall ? Wall.Location : To;

	if (HasAuthority() && Shooter)
	{
		ASutureCharacter* Struck = nullptr;
		float Closest = MAX_flt;
		for (TActorIterator<ASutureCharacter> It(GetWorld()); It; ++It)
		{
			ASutureCharacter* C = *It;
			if (C->IsEnemy() == Shooter->IsEnemy() || !C->IsAlive()) continue;
			const UCapsuleComponent* Cap = C->GetCapsuleComponent();
			const FVector Axis(0, 0, Cap->GetScaledCapsuleHalfHeight_WithoutHemisphere());
			FVector A, B;
			FMath::SegmentDistToSegmentSafe(From, End, C->GetActorLocation() - Axis, C->GetActorLocation() + Axis, A, B);
			if (FVector::Dist(A, B) > Cap->GetScaledCapsuleRadius() + Radius || C->IsInvulnerable()) continue;
			const float D = FVector::DistSquared(From, A);
			if (D < Closest) { Closest = D; Struck = C; }
		}
		if (Struck)
		{
			Travelled += FMath::Sqrt(Closest);
			float Scale = 1.f;
			if (Row->FalloffEnd > Row->FalloffStart)
			{
				Scale = FMath::GetMappedRangeValueClamped(FVector2D(Row->FalloffStart, Row->FalloffEnd), FVector2D(1.f, Row->FalloffMin), Travelled);
			}
			Shooter->HitOne(Struck, *Row, Damage * Scale, true);
			Destroy();
			return;
		}
	}
	Travelled += FVector::Dist(From, End);
	SetActorLocationAndRotation(End, Rot);
	if (bWall)
	{
		if (HasAuthority()) Destroy();
		else SetActorHiddenInGame(true);
		USutureFxLib::Burst(this, ESutureFx::Hit, End, Row->Color, 0.6f);
		SetActorTickEnabled(false);
	}
}

ASutureArea::ASutureArea()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	InitialLifeSpan = 5.f;
}

void ASutureArea::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME_CONDITION(ASutureArea, AttackId, COND_InitialOnly);
	DOREPLIFETIME_CONDITION(ASutureArea, Delay, COND_InitialOnly);
}

void ASutureArea::Place(ASutureCharacter* From, const FVector& At, FName Attack, const FSutureAttackRow& Row, float InDamage, float ExtraDelay)
{
	FVector Ground = At;
	FHitResult Hit;
	if (From->GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 300), At - FVector(0, 0, 1500), FCollisionObjectQueryParams(ECC_WorldStatic)))
	{
		Ground = Hit.Location;
	}
	const FTransform Where(FRotator::ZeroRotator, Ground + FVector(0, 0, 14));
	ASutureArea* A = From->GetWorld()->SpawnActorDeferred<ASutureArea>(StaticClass(), Where, From, From, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	A->AttackId = Attack;
	A->Caster = From;
	A->Damage = InDamage;
	A->Delay = Row.Duration + ExtraDelay;
	A->FinishSpawning(Where);
}

void ASutureArea::Tick(float Dt)
{
	Super::Tick(Dt);
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(AttackId);
	if (!Row || bDone) return;
	if (!bShown)
	{
		bShown = true;
		if (Delay > 0.05f) USutureFxLib::Burst(this, ESutureFx::Telegraph, GetActorLocation(), Row->Color, Row->Radius / 100.f, FRotator::ZeroRotator, Delay);
	}
	Age += Dt;
	if (Age < Delay) return;
	bDone = true;
	USutureFxLib::Burst(this, ESutureFx::Explosion, GetActorLocation(), Row->Color, Row->Radius / 100.f);
	if (HasAuthority())
	{
		if (Caster) Caster->StrikeCircle(GetActorLocation(), *Row, Damage);
		SetLifeSpan(0.5f);
	}
}
