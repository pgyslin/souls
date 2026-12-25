#include "SutureFx.h"
#include "SutureCharacter.h"
#include "SuturePlayer.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/DecalComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundWave.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	constexpr int32 MaxBright = 2200;
	constexpr int32 MaxSmoke = 500;
	constexpr int32 DataPerSprite = 7;
	constexpr int32 RibbonSteps = 56;

	void MakeEffectMesh(UPrimitiveComponent* C)
	{
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCanEverAffectNavigation(false);
		C->SetReceivesDecals(false);
		C->bAffectDistanceFieldLighting = false;
		C->bAffectDynamicIndirectLighting = false;
	}

	float Rise(float T, float From, float To)
	{
		const float X = FMath::Clamp((T - From) / FMath::Max(To - From, 0.001f), 0.f, 1.f);
		return X * X * (3.f - 2.f * X);
	}
}

// --- Particles -----------------------------------------------------------------

ASutureParticles::ASutureParticles()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Bright = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Bright");
	Smoke = CreateDefaultSubobject<UInstancedStaticMeshComponent>("Smoke");
	for (UInstancedStaticMeshComponent* C : { Bright.Get(), Smoke.Get() })
	{
		C->SetupAttachment(RootComponent);
		MakeEffectMesh(C);
		C->NumCustomDataFloats = DataPerSprite;
	}
	Smoke->TranslucencySortPriority = -1;
}

ASutureParticles* ASutureParticles::Get(const UObject* Context)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World || !USutureFxLib::CanShow(Context)) return nullptr;
	static TWeakObjectPtr<ASutureParticles> Last;
	if (Last.IsValid() && Last->GetWorld() == World) return Last.Get();
	for (TActorIterator<ASutureParticles> It(World); It; ++It) { Last = *It; return *It; }
	ASutureParticles* A = World->SpawnActor<ASutureParticles>();
	if (!A) return nullptr;
	UStaticMesh* Quad = USutureFxLib::Asset<UStaticMesh>(TEXT("/Game/FX/SM_Quad.SM_Quad"));
	A->Bright->SetStaticMesh(Quad);
	A->Smoke->SetStaticMesh(Quad);
	A->Bright->SetMaterial(0, USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxSprite.M_FxSprite")));
	A->Smoke->SetMaterial(0, USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxSmoke.M_FxSmoke")));
	Last = A;
	return A;
}

void ASutureParticles::Add(const FSutureParticle& P)
{
	TArray<FSutureParticle>& List = P.bSmoke ? SmokeList : BrightList;
	if (List.Num() < (P.bSmoke ? MaxSmoke : MaxBright)) List.Add(P);
}

void ASutureParticles::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0);
	if (!Cam) return;
	const FVector Eye = Cam->GetCameraLocation();
	const FVector Up = FRotationMatrix(Cam->GetCameraRotation()).GetUnitAxis(EAxis::Z);
	Draw(Bright, BrightList, BrightShown, Dt, Eye, Up);
	Draw(Smoke, SmokeList, SmokeShown, Dt, Eye, Up);
}

void ASutureParticles::Draw(UInstancedStaticMeshComponent* Mesh, TArray<FSutureParticle>& List, int32& Shown, float Dt, const FVector& Eye, const FVector& Up)
{
	for (int32 i = List.Num() - 1; i >= 0; --i)
	{
		FSutureParticle& P = List[i];
		if (P.Delay > 0.f) { P.Delay -= Dt; continue; }
		P.Age += Dt;
		if (P.Age >= P.Life) { List.RemoveAtSwap(i); continue; }
		if (P.PullForce > 0.f) P.Vel += (P.Pull - P.Pos).GetSafeNormal() * P.PullForce * Dt;
		P.Vel.Z -= P.Gravity * Dt;
		P.Vel *= FMath::Exp(-P.Drag * Dt);
		P.Pos += P.Vel * Dt;
		if (P.Pos.Z < P.Floor)
		{
			P.Pos.Z = P.Floor;
			P.Vel = FVector(P.Vel.X * 0.55f, P.Vel.Y * 0.55f, FMath::Abs(P.Vel.Z) * 0.35f);
			P.Spin *= 0.5f;
		}
		P.Rot += P.Spin * Dt;
	}
	const int32 Count = FMath::Max(List.Num(), Shown);
	if (Count == 0) return;

	TArray<FTransform> Places;
	TArray<float> Data;
	Places.Reserve(Count);
	Data.SetNumZeroed(Count * DataPerSprite);
	for (int32 i = 0; i < List.Num(); ++i)
	{
		const FSutureParticle& P = List[i];
		if (P.Delay > 0.f) { Places.Emplace(FQuat::Identity, P.Pos, FVector(0.0001f)); continue; }
		const float T = P.Age / P.Life;
		const float Size = FMath::Lerp(P.Size0, P.Size1, P.bSmoke ? FMath::Sqrt(T) : T);
		const FVector ToEye = (Eye - P.Pos).GetSafeNormal();
		FQuat Q;
		FVector Scale(1.f, Size * 0.01f, Size * 0.01f);
		if (P.Length > 0.f || P.Stretch > 0.f)
		{
			const FVector Dir = P.Length > 0.f ? P.Axis : P.Vel.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			Q = FRotationMatrix::MakeFromZX(Dir, ToEye).ToQuat();
			Scale.Z = P.Length > 0.f ? P.Length * 0.01f : Scale.Z + P.Vel.Size() * P.Stretch * 0.01f;
		}
		else
		{
			Q = FRotationMatrix::MakeFromXZ(ToEye, Up).ToQuat() * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(P.Rot));
		}
		Places.Emplace(Q, P.Pos, Scale.ComponentMax(FVector(0.0001f)));
		const FLinearColor C = FMath::Lerp(P.Color, P.End, T);
		float* D = &Data[i * DataPerSprite];
		D[0] = P.Frame;
		D[1] = P.Alpha * FMath::Min(1.f, P.Age / (P.Life * (P.bSmoke ? 0.18f : 0.06f))) * (1.f - Rise(T, 0.55f, 1.f));
		D[2] = P.bSmoke ? FMath::Max(0.f, T - 0.3f) : 0.f;
		D[3] = C.R; D[4] = C.G; D[5] = C.B;
		D[6] = P.White * (1.f - T * 0.6f);
	}
	while (Places.Num() < Count) Places.Emplace(FQuat::Identity, Eye, FVector(0.0001f));
	if (Mesh->GetInstanceCount() < Count)
	{
		TArray<FTransform> More;
		More.Init(FTransform(FQuat::Identity, Eye, FVector(0.0001f)), FMath::Max(64, Count - Mesh->GetInstanceCount()));
		Mesh->AddInstances(More, false, true);
	}
	Mesh->SetCustomData(0, Count - 1, Data);
	Mesh->BatchUpdateInstancesTransforms(0, Places, true, false, true);
	Shown = List.Num();
}

// --- Meshes, circles and light --------------------------------------------------

ASutureFxActor::ASutureFxActor()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
}

ASutureFxActor* ASutureFxActor::Make(const UObject* Context, const FVector& At, const FRotator& Rot)
{
	if (!USutureFxLib::CanShow(Context)) return nullptr;
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return Context->GetWorld()->SpawnActor<ASutureFxActor>(At, Rot, Params);
}

void ASutureFxActor::Extend(float To)
{
	Until = FMath::Max(Until, To);
	SetLifeSpan(FMath::Max(0.05f, Until - Age + 0.05f));
}

ASutureFxActor* ASutureFxActor::Shape(const FSutureShape& S)
{
	UStaticMesh* Asset = USutureFxLib::Asset<UStaticMesh>(S.Mesh);
	if (!Asset) return this;
	UStaticMeshComponent* C = NewObject<UStaticMeshComponent>(this);
	MakeEffectMesh(C);
	C->SetStaticMesh(Asset);
	C->SetupAttachment(RootComponent);
	C->SetVisibility(false);
	UMaterialInstanceDynamic* Mat = nullptr;
	if (S.bSolid) C->SetCastShadow(true);
	else if (UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(S.Material))
	{
		Mat = UMaterialInstanceDynamic::Create(Base, this);
		Mat->SetVectorParameterValue("Color", S.Color);
		Mat->SetVectorParameterValue("Core", S.Core);
		Mat->SetScalarParameterValue("Edge", S.Edge);
		Mat->SetScalarParameterValue("TileU", S.TileU);
		Mat->SetScalarParameterValue("TileV", S.TileV);
		Mat->SetScalarParameterValue("Scroll", S.Scroll);
		Mat->SetScalarParameterValue("Tail", S.Tail);
		Mat->SetScalarParameterValue("Power", S.Power);
		Mat->SetScalarParameterValue("Frame", S.Frame);
		Mat->SetScalarParameterValue("Seed", FMath::FRand());
		for (int32 i = 0; i < C->GetNumMaterials(); ++i) C->SetMaterial(i, Mat);
	}
	C->RegisterComponent();
	AddInstanceComponent(C);
	Shapes.Add({ S, C, Mat });
	Extend(S.Delay + S.Life);
	return this;
}

ASutureFxActor* ASutureFxActor::Mark(const FSutureMark& M)
{
	UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxGround.M_FxGround"));
	if (!Base) return this;
	UDecalComponent* C = NewObject<UDecalComponent>(this);
	C->SetupAttachment(RootComponent);
	C->SetUsingAbsoluteRotation(true);
	C->DecalSize = FVector(130.f, 1.f, 1.f);
	C->SetFadeScreenSize(0.f);
	C->SetVisibility(false);
	UMaterialInstanceDynamic* Mat = UMaterialInstanceDynamic::Create(Base, this);
	Mat->SetVectorParameterValue("Color", M.Color);
	Mat->SetVectorParameterValue("Core", M.Core);
	Mat->SetScalarParameterValue("Frame", M.Frame);
	Mat->SetScalarParameterValue("Dark", M.Dark);
	C->SetDecalMaterial(Mat);
	C->RegisterComponent();
	AddInstanceComponent(C);
	Marks.Add({ M, C, Mat });
	Extend(M.Delay + M.Life);
	return this;
}

ASutureFxActor* ASutureFxActor::Glow(const FLinearColor& Color, float Power, float Radius, float Life, float Delay)
{
	Light = NewObject<UPointLightComponent>(this);
	Light->SetupAttachment(RootComponent);
	Light->SetCastShadows(false);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(0.f);
	Light->SetLightColor(Color);
	Light->SetAttenuationRadius(Radius);
	Light->SetRelativeLocation(FVector(0, 0, 60));
	Light->RegisterComponent();
	LightPower = Power * USutureFxLib::Glare;
	LightLife = Life;
	LightDelay = Delay;
	Extend(Delay + Life);
	return this;
}

void ASutureFxActor::Tick(float Dt)
{
	Super::Tick(Dt);
	Age += Dt;
	if (Light)
	{
		const float T = (Age - LightDelay) / LightLife;
		Light->SetIntensity(T < 0.f || T > 1.f ? 0.f : LightPower * 0.45f * FMath::Min(1.f, T * 14.f) * FMath::Square(1.f - T));
	}
	const APlayerController* Viewer = GetWorld()->GetFirstPlayerController();
	for (FShape& S : Shapes)
	{
		const FSutureShape& D = S.Def;
		const float T = (Age - D.Delay) / D.Life;
		const bool bShow = T >= 0.f && T < 1.f;
		if (S.Comp->GetVisibleFlag() != bShow) S.Comp->SetVisibility(bShow);
		if (!bShow) continue;
		const float K = FMath::Pow(T, D.Ease);
		S.Comp->SetRelativeTransform(FTransform(D.Rot.Quaternion() * FRotator(D.Turn * K).Quaternion(), D.At + D.Move * (T * D.Life), FMath::Lerp(D.Size0, D.Size1, K)));
		if (!S.Mat) continue;
		// A solid ball right in front of the camera would hide the fight.
		float Near = 1.f;
		if (Viewer && Viewer->PlayerCameraManager && FCString::Strstr(D.Mesh, TEXT("SM_Ball"))) Near = FMath::Clamp((FVector::Dist(Viewer->PlayerCameraManager->GetCameraLocation(), S.Comp->GetComponentLocation()) - S.Comp->Bounds.BoxExtent.X - 60.f) / 260.f, 0.f, 1.f);
		S.Mat->SetScalarParameterValue("Fade", Near * (D.In > 0.f ? FMath::Min(1.f, T / D.In) : 1.f) * (1.f - Rise(T, D.Out, 1.f)));
		S.Mat->SetScalarParameterValue("Sweep", FMath::Lerp(D.Sweep0, D.Sweep1, FMath::Min(1.f, K * 1.25f)));
		S.Mat->SetScalarParameterValue("Erode", FMath::Lerp(D.Erode0, D.Erode1, T));
		S.Mat->SetScalarParameterValue("Reveal", D.In > 0.f ? FMath::Min(1.f, T / D.In) : 1.f);
	}
	for (FMark& M : Marks)
	{
		const FSutureMark& D = M.Def;
		const float T = (Age - D.Delay) / D.Life;
		const bool bShow = T >= 0.f && T < 1.f;
		if (M.Comp->GetVisibleFlag() != bShow) M.Comp->SetVisibility(bShow);
		if (!bShow) continue;
		M.Comp->SetWorldTransform(FTransform(FRotator(-90.f, GetActorRotation().Yaw + D.Turn * T, 0.f), World(D.At), FVector(1.f, D.Radius, D.Radius)));
		M.Mat->SetScalarParameterValue("Reveal", FMath::Pow(FMath::Min(1.f, T / FMath::Max(D.Reveal, 0.01f)), 0.7f));
		M.Mat->SetScalarParameterValue("Fade", D.Power * 0.2f * (1.f - Rise(T, D.Out, 1.f)));
		M.Mat->SetScalarParameterValue("Erode", Rise(T, D.Out, 1.f) * 0.9f);
		M.Mat->SetScalarParameterValue("Dark", D.Dark * (1.f - Rise(T, 0.8f, 1.f)));
	}
}

// --- Weapon trail ----------------------------------------------------------------

ASutureTrail::ASutureTrail()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	Ribbon = CreateDefaultSubobject<UProceduralMeshComponent>("Ribbon");
	RootComponent = Ribbon;
	MakeEffectMesh(Ribbon);
	Ribbon->bUseAsyncCooking = false;
	InitialLifeSpan = 4.f;
}

bool ASutureTrail::Edge(const UStaticMeshComponent* Weapon, FVector& Base, FVector& Tip)
{
	if (!Weapon || !Weapon->GetStaticMesh()) return false;
	const FBox Box = Weapon->GetStaticMesh()->GetBoundingBox();
	const FVector C = Box.GetCenter();
	const FVector S = Box.GetSize();
	FVector A, B;
	if (S.X > S.Z) { A = FVector(Box.Max.X, C.Y, Box.Min.Z - 4.f); B = FVector(Box.Max.X, C.Y, Box.Max.Z + 4.f); } // Fist: across the knuckles.
	else if (S.X > 38.f && Box.Max.Z > 80.f && FMath::Abs(C.X + 8.5f) > 14.f) // Scythe: along the hooked blade.
	{
		const float Far = FMath::Abs(Box.Max.X) > FMath::Abs(Box.Min.X) ? Box.Max.X : Box.Min.X;
		A = FVector(-8.5f, C.Y, Box.Max.Z * 0.9f);
		B = FVector(Far, C.Y, Box.Max.Z * 0.72f);
	}
	else { A = FVector(C.X, C.Y, FMath::Lerp(0.f, Box.Max.Z, 0.35f)); B = FVector(C.X, C.Y, Box.Max.Z); }
	const FTransform& T = Weapon->GetComponentTransform();
	Base = T.TransformPosition(A);
	Tip = T.TransformPosition(B);
	return true;
}

void ASutureTrail::Start(ASutureCharacter* C, UStaticMeshComponent* Weapon, const FLinearColor& Color, const FLinearColor& Core, float FromTime, float ToTime, float Keep)
{
	FVector A, B;
	if (!USutureFxLib::CanShow(C) || !Edge(Weapon, A, B)) return;
	ASutureTrail* T = C->GetWorld()->SpawnActor<ASutureTrail>();
	UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxShape.M_FxShape"));
	if (!T || !Base) return;
	T->Owner_ = C;
	T->Weapon = Weapon;
	T->Serial = C->GetLocalAction().Serial;
	T->Attack = C->GetLocalAction().Attack;
	T->From = FromTime;
	T->To = ToTime;
	T->Keep = Keep;
	T->Mat = UMaterialInstanceDynamic::Create(Base, T);
	T->Mat->SetVectorParameterValue("Color", Color);
	T->Mat->SetVectorParameterValue("Core", Core);
	T->Mat->SetScalarParameterValue("Edge", 1.1f);
	T->Mat->SetScalarParameterValue("Tail", 3.f);
	T->Mat->SetScalarParameterValue("Power", 5.f);
	T->Mat->SetScalarParameterValue("TileU", 1.2f);
	T->Mat->SetScalarParameterValue("Seed", FMath::FRand());
	TArray<FVector> V, N;
	TArray<FVector2D> UV;
	TArray<FLinearColor> Col;
	TArray<int32> Tri;
	V.Init(A, RibbonSteps * 2);
	N.Init(FVector::UpVector, RibbonSteps * 2);
	UV.Init(FVector2D::ZeroVector, RibbonSteps * 2);
	Col.Init(FLinearColor::Transparent, RibbonSteps * 2);
	for (int32 i = 0; i < RibbonSteps - 1; ++i) Tri.Append({ i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2 });
	T->Ribbon->CreateMeshSection_LinearColor(0, V, Tri, N, UV, Col, TArray<FProcMeshTangent>(), false);
	T->Ribbon->SetMaterial(0, T->Mat);
	T->AddTickPrerequisiteComponent(C->GetMesh());
}

void ASutureTrail::Tick(float Dt)
{
	Super::Tick(Dt);
	Clock += Dt;
	ASutureCharacter* C = Owner_.Get();
	const bool bSame = C && Weapon.IsValid() && C->GetLocalAction().Type == ESutureActionType::Attack && C->GetLocalAction().Attack == Attack && C->GetLocalAction().Serial == Serial;
	const float Now = bSame ? C->GetActionElapsed() : MAX_flt;
	if (bSame && Now >= From && Now <= To)
	{
		FSample S;
		if (Edge(Weapon.Get(), S.Base, S.Tip))
		{
			S.Time = Clock;
			S.Along = Samples.Num() ? Samples.Last().Along + FVector::Dist(S.Tip, Samples.Last().Tip) / 260.f : 0.f;
			Samples.Add(S);
			LastSample = Clock;
		}
	}
	while (Samples.Num() && Clock - Samples[0].Time > Keep * 1.3f && Samples.Num() > 1 && Clock - Samples[1].Time > Keep) Samples.RemoveAt(0);
	if (Now > To && Clock - LastSample > Keep) { Destroy(); return; }
	if (Samples.Num() < 2) return;

	TArray<FVector> V, N;
	TArray<FVector2D> UV;
	TArray<FLinearColor> Col;
	V.Reserve(RibbonSteps * 2); UV.Reserve(RibbonSteps * 2); Col.Reserve(RibbonSteps * 2);
	N.Init(FVector::UpVector, RibbonSteps * 2);
	const int32 Last = Samples.Num() - 1;
	for (int32 i = 0; i < RibbonSteps; ++i)
	{
		const float At = Last * float(i) / (RibbonSteps - 1);
		const int32 K = FMath::Min(int32(At), Last - 1);
		const float F = At - K;
		const FSample& P0 = Samples[FMath::Max(0, K - 1)];
		const FSample& P1 = Samples[K];
		const FSample& P2 = Samples[K + 1];
		const FSample& P3 = Samples[FMath::Min(Last, K + 2)];
		const FVector Base = FMath::CubicInterp(P1.Base, (P2.Base - P0.Base) * 0.5f, P2.Base, (P3.Base - P1.Base) * 0.5f, F);
		const FVector Tip = FMath::CubicInterp(P1.Tip, (P2.Tip - P0.Tip) * 0.5f, P2.Tip, (P3.Tip - P1.Tip) * 0.5f, F);
		const float Old = (Clock - FMath::Lerp(P1.Time, P2.Time, F)) / Keep;
		const float A = FMath::Square(FMath::Clamp(1.f - Old, 0.f, 1.f)) * FMath::Min(1.f, At * 0.7f);
		const float U = FMath::Lerp(P1.Along, P2.Along, F);
		V.Append({ Base, Tip + (Tip - Base) * 0.06f });
		UV.Append({ FVector2D(U * 0.2f, 0.f), FVector2D(U * 0.2f, 1.f) });
		Col.Append({ FLinearColor(1, 1, 1, A), FLinearColor(1, 1, 1, A) });
	}
	Ribbon->UpdateMeshSection_LinearColor(0, V, N, UV, Col, TArray<FProcMeshTangent>(), false);
}

// --- Ghosts ------------------------------------------------------------------------

ASutureGhost::ASutureGhost()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	Body = CreateDefaultSubobject<UPoseableMeshComponent>("Body");
	Body->SetupAttachment(RootComponent);
	MakeEffectMesh(Body);
	Weapon = CreateDefaultSubobject<UStaticMeshComponent>("Weapon");
	Weapon->SetupAttachment(RootComponent);
	MakeEffectMesh(Weapon);
}

void ASutureGhost::Leave(ASutureCharacter* C, const FLinearColor& Color, const FLinearColor& Core, float Life, const FVector& Velocity, float Delay)
{
	if (!USutureFxLib::CanShow(C) || !C->GetMesh()->GetSkeletalMeshAsset()) return;
	UMaterialInterface* Base = USutureFxLib::Asset<UMaterialInterface>(TEXT("/Game/FX/M_FxGhost.M_FxGhost"));
	ASutureGhost* G = Base ? C->GetWorld()->SpawnActor<ASutureGhost>(C->GetMesh()->GetComponentLocation(), C->GetMesh()->GetComponentRotation()) : nullptr;
	if (!G) return;
	G->SetActorScale3D(C->GetMesh()->GetComponentScale());
	G->Mat = UMaterialInstanceDynamic::Create(Base, G);
	G->Mat->SetVectorParameterValue("Color", Color);
	G->Mat->SetVectorParameterValue("Core", Core);
	G->Mat->SetScalarParameterValue("Edge", 1.5f);
	G->Mat->SetScalarParameterValue("Power", 2.6f);
	G->Body->SetSkinnedAssetAndUpdate(C->GetMesh()->GetSkeletalMeshAsset());
	G->Body->CopyPoseFromSkeletalComponent(C->GetMesh());
	for (int32 i = 0; i < G->Body->GetNumMaterials(); ++i) G->Body->SetMaterial(i, G->Mat);
	if (C->WeaponMesh->GetStaticMesh())
	{
		G->Weapon->SetStaticMesh(C->WeaponMesh->GetStaticMesh());
		G->Weapon->SetWorldTransform(C->WeaponMesh->GetComponentTransform());
		for (int32 i = 0; i < G->Weapon->GetNumMaterials(); ++i) G->Weapon->SetMaterial(i, G->Mat);
	}
	G->Velocity = Velocity;
	G->Life = Life;
	G->Delay = Delay;
	G->SetActorHiddenInGame(Delay > 0.f);
	G->SetLifeSpan(Life + Delay + 0.05f);
	G->Tick(0.f);
}

void ASutureGhost::Tick(float Dt)
{
	Super::Tick(Dt);
	if (Delay > 0.f)
	{
		Delay -= Dt;
		if (Delay > 0.f) return;
		SetActorHiddenInGame(false);
	}
	Age += Dt;
	const float T = FMath::Clamp(Age / Life, 0.f, 1.f);
	AddActorWorldOffset(Velocity * Dt);
	if (Mat)
	{
		Mat->SetScalarParameterValue("Fade", 1.f - T * T);
		Mat->SetScalarParameterValue("Erode", T * 0.95f);
	}
}

// --- Shared tools --------------------------------------------------------------------

bool USutureFxLib::CanShow(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	return World && World->GetNetMode() != NM_DedicatedServer && FApp::CanEverRender();
}

UObject* USutureFxLib::Load(const TCHAR* Path)
{
	static TMap<FString, TStrongObjectPtr<UObject>> Cache;
	if (const TStrongObjectPtr<UObject>* Found = Cache.Find(Path)) return Found->Get();
	UObject* O = LoadObject<UObject>(nullptr, Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!O) UE_LOG(LogSuture, Error, TEXT("Effect asset %s is missing"), Path);
	Cache.Add(Path, TStrongObjectPtr<UObject>(O));
	return O;
}

void USutureFxLib::Emit(const UObject* Context, const FSutureEmit& E)
{
	ASutureParticles* All = ASutureParticles::Get(Context);
	if (!All) return;
	for (int32 i = 0; i < E.Count; ++i)
	{
		FSutureParticle P;
		const float Angle = FMath::FRandRange(0.f, UE_TWO_PI);
		const FVector Round(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
		const FVector Dir = !E.Dir.IsNearlyZero() ? FMath::VRandCone(E.Dir.GetSafeNormal(), FMath::DegreesToRadians(E.Cone)) : E.Circle > 0.f ? Round : FMath::VRand();
		P.Pos = E.At + Round * E.Circle + FVector(FMath::FRandRange(-E.Box.X, E.Box.X), FMath::FRandRange(-E.Box.Y, E.Box.Y), FMath::FRandRange(-E.Box.Z, E.Box.Z));
		P.Vel = Dir * FMath::FRandRange(E.Speed0, E.Speed1) + FVector(0, 0, E.Up * FMath::FRandRange(0.5f, 1.f));
		P.Life = FMath::FRandRange(E.Life0, E.Life1);
		const float K = FMath::FRandRange(0.6f, 1.25f);
		P.Size0 = E.Size0 * K;
		P.Size1 = E.Size1 * K;
		P.Gravity = E.Gravity;
		P.Drag = E.Drag;
		P.Stretch = E.Stretch;
		P.Rot = FMath::FRandRange(0.f, 360.f);
		P.Spin = E.Spin * FMath::FRandRange(-1.f, 1.f);
		if (E.Frame == SutureSprite::Flame || E.Frame == SutureSprite::Skull) P.Rot = FMath::FRandRange(-22.f, 22.f);
		P.Alpha = E.Alpha;
		P.White = E.White;
		P.Delay = E.Delay + E.Over * FMath::FRand();
		P.Pull = E.PullAt;
		P.PullForce = E.Pull;
		P.Floor = E.Floor;
		P.Color = E.Color * FMath::FRandRange(0.8f, 1.15f);
		P.End = E.End.R < 0.f ? P.Color : E.End;
		P.Frame = E.Frame == SutureSprite::SmokeA ? SutureSprite::SmokeA + (i & 1) : E.Frame;
		P.bSmoke = E.bSmoke;
		All->Add(P);
	}
}

void USutureFxLib::Beam(const UObject* Context, const FVector& A, const FVector& B, const FLinearColor& Color, float Width, float Life, float Jag, float Delay)
{
	ASutureParticles* All = ASutureParticles::Get(Context);
	const float Length = FVector::Dist(A, B);
	if (!All || Length < 1.f) return;
	const int32 Parts = Jag > 0.f ? FMath::Clamp(int32(Length / 70.f), 3, 14) : 1;
	FVector Last = A;
	for (int32 i = 1; i <= Parts; ++i)
	{
		const FVector Next = i == Parts ? B : FMath::Lerp(A, B, float(i) / Parts) + FMath::VRand() * Jag * FMath::FRandRange(0.3f, 1.f);
		FSutureParticle P;
		P.Pos = (Last + Next) * 0.5f;
		P.Axis = (Next - Last).GetSafeNormal();
		P.Length = FVector::Dist(Last, Next) * (Jag > 0.f ? 1.5f : 1.1f);
		P.Frame = SutureSprite::Streak;
		P.Size0 = Width * 6.f;
		P.Size1 = Width * 2.f;
		P.Life = Life;
		P.Color = P.End = Color;
		P.Delay = Delay;
		P.Alpha = 1.4f;
		All->Add(P);
		Last = Next;
	}
}

FVector USutureFxLib::Ground(const UObject* Context, const FVector& At)
{
	FHitResult Hit;
	if (Context->GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 60), At - FVector(0, 0, 600), FCollisionObjectQueryParams(ECC_WorldStatic))) return Hit.Location;
	return At;
}

void USutureFxLib::Shake(const UObject* Context, const FVector& At, float Amount, float Reach)
{
	const APlayerController* PC = Context && Context->GetWorld() ? Context->GetWorld()->GetFirstPlayerController() : nullptr;
	ASuturePlayer* P = PC ? Cast<ASuturePlayer>(PC->GetPawn()) : nullptr;
	if (P) P->AddShake(Amount * FMath::Clamp(1.f - FVector::Dist(At, P->GetActorLocation()) / Reach, 0.f, 1.f));
}

void USutureFxLib::Burst(const UObject* Context, ESutureFx Kind, const FVector& At, const FLinearColor& Color, float Scale, const FRotator& Rot, float Duration)
{
	UWorld* World = Context ? Context->GetWorld() : nullptr;
	if (!World || World->GetNetMode() == NM_DedicatedServer) return;
	static const TMap<ESutureFx, FName> Sounds = {
		{ ESutureFx::Hit, "Hit" }, { ESutureFx::Block, "Block" }, { ESutureFx::Parry, "Parry" }, { ESutureFx::Heal, "Heal" },
		{ ESutureFx::Blink, "Blink" }, { ESutureFx::Shockwave, "Impact" }, { ESutureFx::Explosion, "Explosion" }, { ESutureFx::Implode, "Implode" }
	};
	if (const FName* Name = Sounds.Find(Kind)) Sound(Context, *Name, At, 1.f);
	if (!CanShow(Context)) return;
	const FLinearColor White = FMath::Lerp(Color, FLinearColor::White, 0.75f);
	const float Root = FMath::Sqrt(FMath::Max(Scale, 0.05f));
	ASutureFxActor* Fx = ASutureFxActor::Make(Context, At, Rot);
	if (!Fx) return;
	switch (Kind)
	{
	case ESutureFx::Hit:
		Emit(Context, { .Frame = SutureSprite::Star, .Count = 1, .At = At, .Life0 = 0.12f, .Life1 = 0.16f, .Size0 = 150.f * Root, .Size1 = 40.f, .Color = Color });
		Emit(Context, { .Frame = SutureSprite::Streak, .Count = 16, .At = At, .Speed0 = 200.f, .Speed1 = 900.f * Root, .Up = 120.f, .Life0 = 0.18f, .Life1 = 0.4f, .Size0 = 9.f, .Size1 = 2.f, .Gravity = 1100.f, .Stretch = 0.035f, .Color = Color });
		Fx->Glow(Color, 10.f * Scale, 420.f, 0.25f);
		break;
	case ESutureFx::Block:
		Emit(Context, { .Frame = SutureSprite::Star, .Count = 1, .At = At, .Life0 = 0.1f, .Life1 = 0.14f, .Size0 = 130.f, .Size1 = 30.f, .Color = Color });
		Emit(Context, { .Frame = SutureSprite::Streak, .Count = 26, .At = At, .Dir = Rot.Vector(), .Cone = 85.f, .Speed0 = 250.f, .Speed1 = 900.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 1400.f, .Stretch = 0.03f, .Color = Color });
		Fx->Glow(Color, 16.f, 500.f, 0.25f);
		Shake(Context, At, 0.25f, 500.f);
		break;
	case ESutureFx::Parry:
		Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Ball.SM_Ball"), .Material = TEXT("/Game/FX/M_FxWarp.M_FxWarp"), .Size0 = FVector(0.2f), .Size1 = FVector(2.6f), .Life = 0.4f });
		Fx->Shape({ .Rot = FRotator(90, 0, 0), .Size0 = FVector(0.2f), .Size1 = FVector(2.2f), .Ease = 0.4f, .Life = 0.45f, .Power = 9.f, .Color = Color, .Core = White });
		Emit(Context, { .Frame = SutureSprite::Star, .Count = 1, .At = At, .Life0 = 0.3f, .Life1 = 0.32f, .Size0 = 420.f, .Size1 = 60.f, .Color = Color });
		Emit(Context, { .Frame = SutureSprite::Streak, .Count = 60, .At = At, .Speed0 = 300.f, .Speed1 = 1500.f, .Life0 = 0.25f, .Life1 = 0.7f, .Size0 = 11.f, .Size1 = 2.f, .Gravity = 700.f, .Drag = 1.5f, .Stretch = 0.035f, .Color = Color });
		Fx->Glow(Color, 90.f, 1200.f, 0.45f);
		Shake(Context, At, 0.7f, 700.f);
		break;
	case ESutureFx::Heal:
	{
		const FVector Low = Ground(Context, At);
		Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Helix.SM_Helix"), .At = FVector(0, 0, -90), .Turn = FRotator(0, 300, 0), .Size0 = FVector(0.6f, 0.6f, 1.6f), .Size1 = FVector(0.8f, 0.8f, 2.3f), .Life = 1.f, .Sweep0 = 0.f, .Sweep1 = 1.f, .Tail = 0.7f, .Power = 5.f, .Color = Color, .Core = White });
		Emit(Context, { .Frame = SutureSprite::Glow, .Count = 24, .At = Low + FVector(0, 0, 10), .Box = FVector(55, 55, 10), .Up = 230.f, .Life0 = 0.6f, .Life1 = 1.3f, .Size0 = 11.f, .Size1 = 2.f, .Drag = 0.7f, .Over = 0.4f, .Color = Color });
		Fx->Glow(Color, 22.f, 600.f, 1.f);
		break;
	}
	case ESutureFx::Blink:
		Emit(Context, { .Frame = SutureSprite::SmokeA, .Count = 9, .At = At, .Box = FVector(25, 25, 60), .Speed0 = 40.f, .Speed1 = 160.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 70.f, .Size1 = 150.f, .Drag = 3.f, .Spin = 60.f, .Alpha = 0.6f, .Color = Color * 0.12f, .bSmoke = true });
		Emit(Context, { .Frame = SutureSprite::Glow, .Count = 30, .At = At, .Box = FVector(25, 25, 70), .Speed0 = 60.f, .Speed1 = 380.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 14.f, .Size1 = 1.f, .Drag = 3.f, .Color = Color });
		Fx->Glow(Color, 34.f, 700.f, 0.5f);
		break;
	case ESutureFx::Muzzle:
		Emit(Context, { .Frame = SutureSprite::Star, .Count = 1, .At = At, .Life0 = 0.08f, .Life1 = 0.1f, .Size0 = 110.f, .Size1 = 40.f, .Color = Color });
		Fx->Glow(Color, 30.f, 700.f, 0.12f);
		break;
	case ESutureFx::Shockwave:
	case ESutureFx::Explosion:
	{
		const bool bBig = Kind == ESutureFx::Explosion;
		const FVector Low = Ground(Context, At);
		Fx->Shape({ .Size0 = FVector(Scale * 0.15f, Scale * 0.15f, 1.f), .Size1 = FVector(Scale * 1.1f, Scale * 1.1f, 1.f), .Life = 0.55f, .Power = 7.f, .Color = Color, .Core = White });
		if (bBig) Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Dome.SM_Dome"), .Size0 = FVector(Scale * 0.2f), .Size1 = FVector(Scale * 0.9f), .Ease = 0.4f, .Life = 0.4f, .Out = 0.2f, .Power = 4.f, .Edge = 0.7f, .TileU = 5.f, .Color = Color, .Core = White });
		Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = Scale * 90.f, .Life = 2.2f, .Reveal = 0.05f, .Out = 0.3f, .Power = 3.f, .Dark = 0.8f, .Color = Color, .Core = White });
		Emit(Context, { .Frame = SutureSprite::Streak, .Count = bBig ? 46 : 26, .At = Low + FVector(0, 0, 20), .Dir = FVector::UpVector, .Cone = 75.f, .Speed0 = 250.f, .Speed1 = 1300.f * Root, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 12.f, .Size1 = 2.f, .Gravity = 1200.f, .Stretch = 0.03f, .Floor = float(Low.Z + 3.f), .Color = Color });
		Emit(Context, { .Frame = SutureSprite::SmokeA, .Count = bBig ? 14 : 8, .At = Low + FVector(0, 0, 30), .Circle = Scale * 40.f, .Speed0 = 80.f, .Speed1 = 330.f, .Up = 120.f, .Life0 = 0.6f, .Life1 = 1.4f, .Size0 = 90.f, .Size1 = 210.f * Root, .Drag = 2.5f, .Spin = 40.f, .Alpha = 0.5f, .Color = FLinearColor(0.05f, 0.045f, 0.04f), .bSmoke = true });
		Emit(Context, { .Frame = SutureSprite::Rock, .Count = bBig ? 16 : 8, .At = Low + FVector(0, 0, 10), .Dir = FVector::UpVector, .Cone = 50.f, .Speed0 = 250.f, .Speed1 = 750.f, .Life0 = 0.7f, .Life1 = 1.3f, .Size0 = 16.f, .Size1 = 9.f, .Gravity = 1500.f, .Spin = 500.f, .Floor = float(Low.Z + 4.f), .Color = FLinearColor(0.09f, 0.08f, 0.07f), .bSmoke = true });
		Fx->Glow(Color, 60.f * Root, 500.f + 350.f * Scale, 0.5f);
		Shake(Context, At, bBig ? 0.8f : 0.5f, 900.f + Scale * 250.f);
		break;
	}
	case ESutureFx::Slash:
		Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Crescent.SM_Crescent"), .Size0 = FVector(Scale * 0.95f), .Size1 = FVector(Scale * 1.05f), .Life = 0.26f, .Out = 0.5f, .Sweep0 = 0.f, .Sweep1 = 1.6f, .Tail = 0.8f, .Power = 1.6f, .Edge = 2.4f, .Color = Color, .Core = White });
		break;
	case ESutureFx::Cast:
		Emit(Context, { .Frame = SutureSprite::Glow, .Count = 24, .At = At, .Speed0 = 60.f, .Speed1 = 260.f, .Up = 90.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 14.f, .Size1 = 1.f, .Drag = 2.f, .Color = Color });
		Fx->Glow(Color, 26.f, 700.f, 0.45f);
		break;
	case ESutureFx::Telegraph:
	{
		const float Life = Duration > 0.f ? Duration : 1.f;
		Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Ring.SM_Ring"), .Size0 = FVector(Scale, Scale, 1.f), .Size1 = FVector(Scale, Scale, 1.f), .Life = Life, .In = 0.15f, .Out = 0.95f, .Erode0 = 0.35f, .Erode1 = 0.05f, .Power = 2.2f, .Edge = 5.f, .TileU = 8.f, .Color = Color, .Core = White });
		Fx->Shape({ .Mesh = TEXT("/Game/FX/SM_Ring.SM_Ring"), .Size0 = FVector(0.05f, 0.05f, 1.f), .Size1 = FVector(Scale, Scale, 1.f), .Ease = 1.f, .Life = Life, .Out = 0.97f, .Erode1 = 0.1f, .Power = 1.4f, .Edge = 3.f, .TileU = 6.f, .Color = Color, .Core = White });
		Fx->Glow(Color, 8.f, 300.f + Scale * 100.f, Life);
		break;
	}
	case ESutureFx::Implode:
		Fx->Shape({ .Size0 = FVector(Scale, Scale, 1.f), .Size1 = FVector(0.05f, 0.05f, 1.f), .Ease = 1.6f, .Life = 0.6f, .Out = 0.85f, .Erode1 = 0.1f, .Power = 5.f, .Color = Color, .Core = White });
		Emit(Context, { .Frame = SutureSprite::Streak, .Count = 50, .At = At, .Circle = Scale * 85.f, .Speed0 = -1500.f, .Speed1 = -700.f, .Life0 = 0.3f, .Life1 = 0.55f, .Size0 = 14.f, .Size1 = 3.f, .Stretch = 0.05f, .Color = Color });
		Fx->Glow(Color, 60.f, 900.f, 0.6f);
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

float USutureFxLib::Loudness = 1.f;
float USutureFxLib::Glare = 1.f;

void USutureFxLib::Sound(const UObject* Context, FName Name, const FVector& At, float Volume, float Pitch)
{
	if (Name.IsNone() || Loudness <= 0.f || !FApp::CanEverRenderAudio()) return;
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
	if (S) UGameplayStatics::PlaySoundAtLocation(Context, S, At, FRotator::ZeroRotator, Volume * Loudness, Pitch * FMath::FRandRange(0.94f, 1.06f), 0.f, Attenuation.Get());
}
