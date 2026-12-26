#include "SutureWorld.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "Components/CapsuleComponent.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

static UPointLightComponent* MakeLight(AActor* Owner, USceneComponent* Parent)
{
	UPointLightComponent* L = Owner->CreateDefaultSubobject<UPointLightComponent>("Light");
	L->SetupAttachment(Parent);
	L->SetIntensityUnits(ELightUnits::Candelas);
	L->SetCastShadows(false);
	return L;
}

ASutureAnchor::ASutureAnchor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.03f;
	bReplicates = true;
	bAlwaysRelevant = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Core = CreateDefaultSubobject<UStaticMeshComponent>("Core");
	Core->SetupAttachment(Mesh);
	Core->SetRelativeLocation(FVector(0, 0, 215));
	Core->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Blocker = CreateDefaultSubobject<UCapsuleComponent>("Blocker");
	Blocker->SetupAttachment(Mesh);
	Blocker->SetCapsuleSize(55.f, 220.f);
	Blocker->SetRelativeLocation(FVector(0, 0, 200));
	Blocker->SetCollisionProfileName("BlockAll");
	Light = MakeLight(this, Mesh);
	Light->SetRelativeLocation(FVector(0, 0, 215));
	Light->SetLightColor(FLinearColor(1.f, 0.62f, 0.25f));
	Light->SetAttenuationRadius(1400.f);
	Light->SetIntensity(6.f);
}

void ASutureAnchor::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASutureAnchor, bLit);
}

void ASutureAnchor::Tick(float Dt)
{
	if (Mesh->GetCollisionEnabled() != ECollisionEnabled::NoCollision) Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Super::Tick(Dt);
	const float T = GetWorld()->GetTimeSeconds();
	Light->SetIntensity((bLit ? 60.f : 6.f) * (1.f + 0.12f * FMath::Sin(T * 2.1f)));
	Core->SetRelativeRotation(FRotator(T * 11.f, T * (bLit ? 46.f : 9.f), 0.f));
	Core->SetRelativeLocation(FVector(0, 0, 215.f + 8.f * FMath::Sin(T * 1.3f)));
}

ASutureSpawnPoint::ASutureSpawnPoint()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	bNetLoadOnClient = false;
}

void ASutureSpawnPoint::Respawn()
{
	if (Enemy) Enemy->Destroy();
	Enemy = ASutureEnemy::Spawn(GetWorld(), EnemyId, GetActorTransform(), this);
}

ASutureArena::ASutureArena()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Wall = CreateDefaultSubobject<UStaticMeshComponent>("Wall");
	Wall->SetupAttachment(RootComponent);
	Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Wall->SetCastShadow(false);
	Wall->SetVisibility(false);
}

void ASutureArena::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASutureArena, bActive);
}

void ASutureArena::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	// Tests bring any boss into the first arena: -SutureTestBoss=Id, on every machine, with -SutureTestRadius= if needed.
	FString Id;
	if (Seal != 1 || !GetWorld()->IsGameWorld() || !FParse::Value(FCommandLine::Get(), TEXT("SutureTestBoss="), Id)) return;
	const FSutureEnemyRow* Row = USutureData::Get(this)->Enemy(FName(Id));
	if (!Row) { UE_LOG(LogSuture, Error, TEXT("Test boss %s is missing"), *Id); return; }
	BossId = FName(Id);
	Seal = Row->Seal;
	FParse::Value(FCommandLine::Get(), TEXT("SutureTestRadius="), Radius);
}

void ASutureArena::ResetFight()
{
	bActive = false;
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (Boss) Boss->Destroy();
	Boss = nullptr;
	if (GS && !GS->HasSeal(Seal))
	{
		Boss = ASutureEnemy::Spawn(GetWorld(), BossId, GetActorTransform(), this);
		if (Boss) Boss->bDormant = true;
	}
}

bool ASutureArena::IsSealed() const
{
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	return GS && !GS->HasSeal(Seal) && ((bNeedsSeals && !GS->AllSeals()) || !GS->VeilOf(BossId).IsNone());
}

void ASutureArena::Tick(float Dt)
{
	Super::Tick(Dt);
	const ASutureGameState* GS = GetWorld()->GetGameState<ASutureGameState>();
	if (!GS) return;
	const bool bSealed = IsSealed();
	const bool bClosed = bActive || bSealed;

	if (!bBlocksBuilt)
	{
		bBlocksBuilt = true;
		// Ring of invisible walls. They exist on every machine so that movement prediction agrees.
		const int32 Sides = 28;
		const float Half = PI * Radius / Sides + 25.f;
		for (int32 i = 0; i < Sides; ++i)
		{
			UBoxComponent* B = NewObject<UBoxComponent>(this);
			const FRotator R(0.f, i * 360.f / Sides, 0.f);
			B->SetupAttachment(RootComponent);
			B->SetBoxExtent(FVector(35.f, Half, 1400.f));
			B->SetRelativeLocationAndRotation(R.Vector() * (Radius + 35.f), R);
			B->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			B->SetCollisionObjectType(ECC_WorldDynamic);
			B->SetCollisionResponseToAllChannels(ECR_Ignore);
			B->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
			B->SetCanEverAffectNavigation(false);
			B->RegisterComponent();
			Blocks.Add(B);
		}
		if (FApp::CanEverRender())
		{
			Wall->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/SM_Barrier.SM_Barrier"), nullptr, LOAD_NoWarn | LOAD_Quiet));
			Wall->SetRelativeScale3D(FVector(Radius / 100.f, Radius / 100.f, 9.f));
			if (UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_Barrier.M_Barrier"), nullptr, LOAD_NoWarn | LOAD_Quiet))
			{
				WallMat = UMaterialInstanceDynamic::Create(M, this);
				WallMat->SetScalarParameterValue("Base", GetActorLocation().Z);
				Wall->SetMaterial(0, WallMat);
			}
		}
	}
	const ECollisionEnabled::Type Want = bClosed ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision;
	for (UBoxComponent* B : Blocks) if (B->GetCollisionEnabled() != Want) B->SetCollisionEnabled(Want);
	Shown = FMath::FInterpConstantTo(Shown, bClosed ? 1.f : 0.f, Dt, 1.2f);
	Wall->SetVisibility(Shown > 0.01f);
	if (WallMat) WallMat->SetScalarParameterValue("Fade", Shown);

	if (!HasAuthority() || bSealed) return;
	if (bActive)
	{
		if (!Boss || !Boss->IsAlive()) bActive = false;
		return;
	}
	if (!Boss || !Boss->IsAlive() || !Boss->bDormant) return;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		if (It->IsAlive() && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) < Radius - 350.f && FMath::Abs(It->GetActorLocation().Z - GetActorLocation().Z) < 1200.f)
		{
			bActive = true;
			if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->BeginBoss(this, Boss);
			Boss->ForceTarget(*It);
			return;
		}
	}
}

ASutureScatter::ASutureScatter()
{
	Instances = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Instances");
	RootComponent = Instances;
	Instances->SetMobility(EComponentMobility::Static);
}

void ASutureScatter::OnConstruction(const FTransform& T)
{
	Super::OnConstruction(T);
	Instances->SetStaticMesh(Mesh);
	Instances->ClearInstances();
	Instances->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	Instances->SetCollisionObjectType(ECC_WorldStatic);
	Instances->SetCanEverAffectNavigation(bCollide);
	Instances->SetCastShadow(bShadow);
	if (CullDistance > 0.f) Instances->SetCullDistances(int32(CullDistance * 0.7f), int32(CullDistance));
	if (!Items.IsEmpty()) Instances->AddInstances(Items, false, false);
}

ASutureFlame::ASutureFlame()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.05f;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Light = MakeLight(this, Mesh);
	Light->SetRelativeLocation(FVector(0, 0, 40));
	Light->SetLightColor(FLinearColor(1.f, 0.42f, 0.12f));
	Light->SetAttenuationRadius(1100.f);
	Light->SetIntensity(30.f);
}

void ASutureFlame::BeginPlay()
{
	Super::BeginPlay();
	Seed = FMath::FRandRange(0.f, 100.f);
	Light->SetIntensity(Intensity);
	Light->MaxDrawDistance = 9000.f;
	Light->MaxDistanceFadeRange = 1500.f;
	Light->MarkRenderStateDirty();
	SetActorTickEnabled(bFlicker && FApp::CanEverRender());
	if (FireHigh <= 0.f || !FApp::CanEverRender()) return;
	// The shader builds the flame around a fixed point, so that every tongue can turn towards the camera.
	Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_Flame.SM_Flame"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	Mesh->SetBoundsScale(5.f);
	Mesh->SetCullDistance(9000.f);
	const TCHAR* Names[] = {TEXT("/Game/FX/M_Flame.M_Flame"), TEXT("/Game/FX/M_Sparks.M_Sparks")};
	const FVector Base = GetActorLocation() - FVector(0, 0, FireDrop);
	const FLinearColor C = Light->GetLightColor();
	for (int32 i = 0; i < 2; ++i)
	{
		UMaterialInterface* Parent = LoadObject<UMaterialInterface>(nullptr, Names[i], nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!Parent) continue;
		UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Parent, this);
		M->SetVectorParameterValue("Place", FLinearColor(Base.X, Base.Y, Base.Z, 0.f));
		M->SetVectorParameterValue("Color", C);
		M->SetScalarParameterValue("Wide", FireWide);
		M->SetScalarParameterValue("High", FireHigh);
		M->SetScalarParameterValue("Seed", Seed);
		Mesh->SetMaterial(i, M);
	}
}

void ASutureFlame::Tick(float Dt)
{
	Super::Tick(Dt);
	const float T = GetWorld()->GetTimeSeconds() * 5.f + Seed;
	Light->SetIntensity(Intensity * (1.f + 0.28f * FMath::PerlinNoise1D(T) + 0.14f * FMath::PerlinNoise1D(T * 2.7f)));
}

ASutureRoute::ASutureRoute()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	PrimaryActorTick.bCanEverTick = false;
}

ASutureShards::ASutureShards()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates = true;
	bAlwaysRelevant = true;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>("Mesh");
	RootComponent = Mesh;
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
	Light = MakeLight(this, Mesh);
	Light->SetLightColor(FLinearColor(0.35f, 0.8f, 1.f));
	Light->SetAttenuationRadius(500.f);
	Light->SetIntensity(14.f);
}

void ASutureShards::Tick(float Dt)
{
	Super::Tick(Dt);
	if (!Mesh->GetStaticMesh() && FApp::CanEverRender())
	{
		Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/FX/SM_Bolt.SM_Bolt"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		SetActorScale3D(FVector(0.35f));
	}
	AddActorWorldRotation(FRotator(0.f, 70.f * Dt, 0.f));
	if (!HasAuthority()) return;
	const APlayerController* PC = Cast<APlayerController>(GetOwner());
	if (!PC) { Destroy(); return; }
	const ASuturePlayer* P = Cast<ASuturePlayer>(PC->GetPawn());
	if (P && P->IsAlive() && FVector::Dist(P->GetActorLocation(), GetActorLocation()) < 170.f)
	{
		if (ASuturePlayerState* PS = P->GetPlayerState<ASuturePlayerState>())
		{
			PS->Profile.Shards += Amount;
			if (ASuturePlayerController* SPC = Cast<ASuturePlayerController>(GetOwner()))
			{
				SPC->ClientProgress(PS->Profile);
				SPC->ClientAnnounce(TEXT("ÉCLATS RETROUVÉS"), FString::Printf(TEXT("+%d"), Amount), FLinearColor(0.45f, 0.85f, 1.f));
			}
		}
		Destroy();
	}
}
