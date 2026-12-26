#include "SutureAtmosphere.h"
#include "SutureCharacter.h"
#include "SutureGame.h"
#include "SutureWorld.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

FSutureAir FSutureAir::Zero()
{
	FSutureAir A;
	A.Sun = A.Sky = A.Fog = A.Mist = A.Gain = A.Shadows = FLinearColor(0, 0, 0, 0);
	A.SunPower = A.SkyPower = A.FogDensity = A.Saturation = A.Contrast = A.Exposure = 0.f;
	return A;
}

void FSutureAir::Add(const FSutureAir& O, float W)
{
	Sun += O.Sun * W; Sky += O.Sky * W; Fog += O.Fog * W; Mist += O.Mist * W; Gain += O.Gain * W; Shadows += O.Shadows * W;
	SunPower += O.SunPower * W; SkyPower += O.SkyPower * W; FogDensity += O.FogDensity * W; Saturation += O.Saturation * W; Contrast += O.Contrast * W; Exposure += O.Exposure * W;
}

static const FSutureAir& AirOf(int32 Zone)
{
	static FSutureAir A[ASutureAtmosphere::Zones];
	static bool bReady = false;
	if (!bReady)
	{
		bReady = true;
		// Heath: late golden afternoon, green and straw.
		A[ASutureAtmosphere::Heath] = {FLinearColor(1.f, 0.82f, 0.62f), 8.0f, FLinearColor(0.72f, 0.86f, 1.f), 2.1f, FLinearColor(0.030f, 0.034f, 0.040f), 0.013f, FLinearColor(1.f, 0.96f, 0.90f), 1.10f, 1.06f, FLinearColor(1.02f, 1.f, 0.96f), FLinearColor(0.94f, 1.f, 1.07f), 0.30f};
		// Fortress: smoke and embers in an orange evening.
		A[ASutureAtmosphere::Fort] = {FLinearColor(1.f, 0.72f, 0.48f), 8.0f, FLinearColor(0.80f, 0.84f, 1.f), 2.2f, FLinearColor(0.040f, 0.032f, 0.028f), 0.018f, FLinearColor(1.f, 0.90f, 0.80f), 1.04f, 1.08f, FLinearColor(1.03f, 0.99f, 0.95f), FLinearColor(1.02f, 0.96f, 1.f), 0.20f};
		// Ravine: green water light under the machines.
		A[ASutureAtmosphere::Ravine] = {FLinearColor(0.95f, 0.86f, 0.62f), 6.0f, FLinearColor(0.50f, 1.f, 0.92f), 2.4f, FLinearColor(0.014f, 0.034f, 0.034f), 0.020f, FLinearColor(0.72f, 1.f, 0.95f), 1.08f, 1.08f, FLinearColor(0.93f, 1.03f, 1.f), FLinearColor(0.84f, 1.05f, 1.08f), 0.35f};
		// Necropolis: snow and violet cold.
		A[ASutureAtmosphere::Frost] = {FLinearColor(0.86f, 0.84f, 1.f), 5.4f, FLinearColor(0.66f, 0.78f, 1.f), 2.3f, FLinearColor(0.050f, 0.060f, 0.100f), 0.040f, FLinearColor(0.86f, 0.90f, 1.f), 0.98f, 1.06f, FLinearColor(0.97f, 0.99f, 1.06f), FLinearColor(0.92f, 0.96f, 1.12f), 0.05f};
		// Maw: red dusk under the devourer.
		A[ASutureAtmosphere::Maw] = {FLinearColor(1.f, 0.62f, 0.48f), 5.6f, FLinearColor(0.74f, 0.66f, 0.92f), 2.0f, FLinearColor(0.034f, 0.016f, 0.024f), 0.022f, FLinearColor(1.f, 0.76f, 0.76f), 1.02f, 1.10f, FLinearColor(1.03f, 0.97f, 0.97f), FLinearColor(1.02f, 0.95f, 1.06f), 0.25f};
		// Lake: the heath, softer, with more haze over the water.
		A[ASutureAtmosphere::Water] = {FLinearColor(1.f, 0.74f, 0.54f), 7.6f, FLinearColor(0.72f, 0.84f, 1.f), 2.3f, FLinearColor(0.036f, 0.036f, 0.048f), 0.022f, FLinearColor(1.f, 0.92f, 0.88f), 1.14f, 1.05f, FLinearColor(1.03f, 0.99f, 0.98f), FLinearColor(0.95f, 0.98f, 1.10f), 0.30f};
	}
	return A[Zone];
}

static const FSutureMotes& MotesOf(int32 Zone, int32 Layer)
{
	static FSutureMotes M[ASutureAtmosphere::Zones][2];
	static bool bReady = false;
	if (!bReady)
	{
		bReady = true;
		auto Set = [](FSutureMotes& Q, FLinearColor A, FLinearColor B, float Shape, float Size, float Amount, FVector Flow, float Swirl, float Cover, float Power) { Q.A = A; Q.B = B; Q.Shape = Shape; Q.Size = Size; Q.Amount = Amount; Q.Flow = Flow; Q.Swirl = Swirl; Q.Cover = Cover; Q.Power = Power; };
		const FVector Wind(0.82f, 0.57f, 0.f);
		FSutureMotes* Q = M[ASutureAtmosphere::Heath];
		Set(Q[0], FLinearColor(0.95f, 0.72f, 0.30f), FLinearColor(0.70f, 0.75f, 0.28f), 1.f, 7.f, 0.16f, Wind * 170.f + FVector(0, 0, -28), 70.f, 0.95f, 0.55f); Q[0].Flat = 1.f; Q[0].Spin = 2.2f;
		Set(Q[1], FLinearColor(1.f, 0.78f, 0.42f), FLinearColor(1.f, 0.9f, 0.66f), 0.f, 2.6f, 0.75f, Wind * 34.f + FVector(0, 0, 5), 34.f, 0.f, 1.3f);
		Q = M[ASutureAtmosphere::Fort];
		Set(Q[0], FLinearColor(0.10f, 0.085f, 0.08f), FLinearColor(0.22f, 0.19f, 0.17f), 1.f, 5.f, 0.42f, Wind * 90.f + FVector(0, 0, -20), 60.f, 0.9f, 0.7f); Q[0].Flat = 1.f; Q[0].Spin = 1.6f;
		Set(Q[1], FLinearColor(1.f, 0.36f, 0.08f), FLinearColor(1.f, 0.62f, 0.20f), 0.f, 3.4f, 0.40f, Wind * 110.f + FVector(0, 0, 62), 60.f, 0.f, 7.f);
		Q = M[ASutureAtmosphere::Ravine];
		Set(Q[0], FLinearColor(0.35f, 1.f, 0.82f), FLinearColor(0.75f, 1.f, 0.55f), 0.f, 6.5f, 0.10f, FVector(12, 8, 6), 120.f, 0.f, 7.f); Q[0].Blink = 1.f;
		Set(Q[1], FLinearColor(0.55f, 0.85f, 0.85f), FLinearColor(0.7f, 1.f, 0.95f), 0.f, 2.4f, 0.8f, FVector(18, 10, -16), 26.f, 0.f, 0.9f);
		Q = M[ASutureAtmosphere::Frost];
		Set(Q[0], FLinearColor(0.80f, 0.88f, 1.f), FLinearColor(0.95f, 0.96f, 1.f), 2.f, 4.2f, 1.f, Wind * 90.f + FVector(0, 0, -115), 45.f, 0.9f, 0.9f); Q[0].Spin = 1.2f; Q[0].Flat = 0.5f; Q[0].Box = FVector(2400, 2400, 1300);
		Set(Q[1], FLinearColor(0.60f, 0.62f, 1.f), FLinearColor(0.80f, 0.90f, 1.f), 0.f, 5.f, 0.07f, FVector(6, 4, 14), 90.f, 0.f, 6.f); Q[1].Blink = 1.f;
		Q = M[ASutureAtmosphere::Maw];
		Set(Q[0], FLinearColor(0.045f, 0.03f, 0.035f), FLinearColor(0.12f, 0.05f, 0.06f), 1.f, 6.5f, 0.55f, FVector(0, 0, 150), 90.f, 0.95f, 0.8f); Q[0].Flat = 1.f; Q[0].Spin = 2.f;
		Set(Q[1], FLinearColor(1.f, 0.10f, 0.06f), FLinearColor(1.f, 0.34f, 0.12f), 0.f, 3.8f, 0.46f, FVector(0, 0, 210), 70.f, 0.f, 9.f); Q[1].Long = 1.8f;
		Q = M[ASutureAtmosphere::Water];
		Set(Q[0], FLinearColor(1.f, 0.50f, 0.50f), FLinearColor(1.f, 0.78f, 0.50f), 1.f, 7.5f, 0.34f, Wind * 95.f + FVector(0, 0, -46), 85.f, 0.95f, 0.75f); Q[0].Flat = 1.f; Q[0].Spin = 1.8f;
		Set(Q[1], FLinearColor(1.f, 0.72f, 0.26f), FLinearColor(0.75f, 1.f, 0.45f), 0.f, 7.f, 0.13f, FVector(10, 6, 5), 150.f, 0.f, 8.f); Q[1].Blink = 1.f; Q[1].Box = FVector(3400, 3400, 900);
	}
	return M[Zone][Layer];
}

ASutureAtmosphere::ASutureAtmosphere()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>("Root");
	for (int32 i = 0; i < 2; ++i)
	{
		UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(i ? TEXT("Dust") : TEXT("Leaves"));
		C->SetupAttachment(RootComponent);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		C->SetCanEverAffectNavigation(false);
		C->bAffectDynamicIndirectLighting = false;
		C->SetBoundsScale(70.f);
		Clouds.Add(C);
	}
}

void ASutureAtmosphere::BeginPlay()
{
	Super::BeginPlay();
	if (!FApp::CanEverRender()) { SetActorTickEnabled(false); return; }
	for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It) Sun = CastChecked<UDirectionalLightComponent>(It->GetLightComponent());
	for (TActorIterator<ASkyLight> It(GetWorld()); It; ++It) Sky = It->GetLightComponent();
	for (TActorIterator<AExponentialHeightFog> It(GetWorld()); It; ++It) Fog = It->GetComponent();
	for (TActorIterator<APostProcessVolume> It(GetWorld()); It; ++It) if (It->bUnbound) Post = *It;
	for (TActorIterator<ASutureFlame> It(GetWorld()); It; ++It) if (It->bFlicker) Flames.Add(*It);
	if (Post) Film = FVector4f(Post->Settings.BloomIntensity, Post->Settings.FilmGrainIntensity, Post->Settings.VignetteIntensity, 0.6f);
	Shared = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Materials/MPC_World.MPC_World"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_Motes.SM_Motes"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_Motes.M_Motes"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	for (UStaticMeshComponent* C : Clouds)
	{
		C->SetStaticMesh(Mesh);
		CloudMats.Add(Mat ? UMaterialInstanceDynamic::Create(Mat, this) : nullptr);
		C->SetMaterial(0, CloudMats.Last());
		C->SetVisibility(false);
	}
}

const FSutureOptions& ASutureAtmosphere::Options() const { return USutureGameInstance::Get(this)->Save->Options; }

void ASutureAtmosphere::Weigh(const FVector& At, float (&W)[Zones]) const
{
	FLinearColor Z(0, 0, 0, 0);
	const int32 N = FMath::FloorToInt32(FMath::Sqrt(float(Cells.Num())));
	if (N > 1)
	{
		const float X = FMath::Clamp((At.X / Span + 0.5f) * N - 0.5f, 0.f, N - 1.001f), Y = FMath::Clamp((At.Y / Span + 0.5f) * N - 0.5f, 0.f, N - 1.001f);
		const int32 I = int32(X), J = int32(Y);
		auto Cell = [&](int32 A, int32 B) { const FColor& C = Cells[B * N + A]; return FLinearColor(C.R / 255.f, C.G / 255.f, C.B / 255.f, C.A / 255.f); };
		Z = FMath::Lerp(FMath::Lerp(Cell(I, J), Cell(I + 1, J), X - I), FMath::Lerp(Cell(I, J + 1), Cell(I + 1, J + 1), X - I), Y - J);
	}
	W[Frost] = FMath::SmoothStep(0.25f, 0.85f, Z.R);
	W[Maw] = FMath::SmoothStep(0.12f, 0.80f, Z.B);
	W[Ravine] = FMath::SmoothStep(0.20f, 0.80f, Z.G) * (1.f - FMath::SmoothStep(-500.f, 700.f, float(At.Z)));
	W[Fort] = FMath::SmoothStep(0.15f, 0.80f, Z.A);
	W[Water] = 1.f - FMath::SmoothStep(LakeRadius * 1.05f, LakeRadius * 1.6f, float(FVector::Dist2D(At, Lake)));
	float Sum = 0.f;
	for (int32 i = 1; i < Zones; ++i) Sum += W[i];
	W[Heath] = FMath::Max(0.f, 1.f - Sum);
	if (Sum > 1.f) for (int32 i = 1; i < Zones; ++i) W[i] /= Sum;
}

void ASutureAtmosphere::Tick(float Dt)
{
	Super::Tick(Dt);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager) return;
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
	const bool bJump = FVector::Dist(Eye, LastEye) > 3000.f;  // A cut of the camera: no slow blend.
	LastEye = Eye;

	float Want[Zones];
	Weigh(Eye, Want);
	float Change = 0.f;
	for (int32 i = 0; i < Zones; ++i)
	{
		const float Old = Weight[i];
		Weight[i] = bJump ? Want[i] : FMath::FInterpTo(Weight[i], Want[i], Dt, 1.1f);
		Change += FMath::Abs(Weight[i] - Old);
	}
	Now = Heath;
	for (int32 i = 1; i < Zones; ++i) if (Weight[i] > Weight[Now] * (Shown == i ? 0.8f : 1.f)) Now = EZone(i);
	Clock -= Dt;
	if (bJump || bFirst || (Clock <= 0.f && Change > 0.0002f)) { Clock = 0.05f; Apply(); bFirst = false; }
	if (bJump) { Fade = 0.f; Shown = Zones; }
	if (Post)
	{
		FPostProcessSettings& S = Post->Settings;
		const FSutureOptions& O = Options();
		S.bOverride_BloomIntensity = S.bOverride_FilmGrainIntensity = S.bOverride_VignetteIntensity = S.bOverride_MotionBlurAmount = true;
		S.BloomIntensity = Film.X * O.Bloom;
		S.FilmGrainIntensity = Film.Y * O.Grain;
		S.VignetteIntensity = Film.Z * O.Vignette;
		S.MotionBlurAmount = Film.W * O.MotionBlur;
	}
	Air(Dt, Eye);
	Share(Eye);
	FireClock -= Dt;
	if (FireClock <= 0.f || bJump) { FireClock = 0.5f; Fires(Eye); }
}

void ASutureAtmosphere::Apply()
{
	FSutureAir A = FSutureAir::Zero();
	float Sum = 0.f;
	for (int32 i = 0; i < Zones; ++i) Sum += Weight[i];
	for (int32 i = 0; i < Zones; ++i) A.Add(AirOf(i), Weight[i] / FMath::Max(Sum, 0.01f));
	if (Sun) { Sun->SetLightColor(A.Sun); Sun->SetIntensity(A.SunPower); }
	if (Sky) { Sky->SetLightColor(A.Sky); Sky->SetIntensity(A.SkyPower); }
	if (Fog)
	{
		Fog->SetFogDensity(A.FogDensity);
		Fog->SetFogInscatteringColor(A.Fog);
		Fog->SetVolumetricFogAlbedo(A.Mist.ToFColor(false));
	}
	if (Post)
	{
		FPostProcessSettings& S = Post->Settings;
		S.bOverride_ColorSaturation = S.bOverride_ColorContrast = S.bOverride_ColorGain = S.bOverride_ColorGainShadows = S.bOverride_AutoExposureBias = true;
		S.ColorSaturation = FVector4(A.Saturation, A.Saturation, A.Saturation, 1.f);
		S.ColorContrast = FVector4(A.Contrast, A.Contrast, A.Contrast, 1.f);
		S.ColorGain = FVector4(A.Gain.R, A.Gain.G, A.Gain.B, 1.f);
		S.ColorGainShadows = FVector4(A.Shadows.R, A.Shadows.G, A.Shadows.B, 1.f);
		S.AutoExposureBias = A.Exposure;
	}
}

void ASutureAtmosphere::Air(float Dt, const FVector& Eye)
{
	// One zone fills the air at a time. The change happens while nothing floats.
	const bool bSwap = Shown != Now;
	Fade = bSwap ? FMath::Max(0.f, Fade - Dt * 1.2f) : FMath::Min(1.f, Fade + Dt * 0.8f);
	if (bSwap && Fade <= 0.f)
	{
		Shown = Now;
		for (int32 i = 0; i < 2; ++i)
		{
			const FSutureMotes& Q = MotesOf(Shown, i);
			Clouds[i]->SetVisibility(Q.Amount > 0.f);
			if (!CloudMats.IsValidIndex(i) || !CloudMats[i]) continue;
			UMaterialInstanceDynamic* M = CloudMats[i];
			M->SetVectorParameterValue("Color", Q.A); M->SetVectorParameterValue("Color2", Q.B); M->SetVectorParameterValue("Box", FLinearColor(Q.Box));
			M->SetScalarParameterValue("Shape", Q.Shape); M->SetScalarParameterValue("Size", Q.Size); M->SetScalarParameterValue("Amount", Q.Amount); M->SetScalarParameterValue("Swirl", Q.Swirl); M->SetScalarParameterValue("Spin", Q.Spin);
			M->SetScalarParameterValue("Flat", Q.Flat); M->SetScalarParameterValue("Long", Q.Long); M->SetScalarParameterValue("Blink", Q.Blink); M->SetScalarParameterValue("Cover", Q.Cover); M->SetScalarParameterValue("Power", Q.Power);
		}
	}
	if (Shown == Zones) return;
	SetActorLocation(Eye);
	const float Gust = 1.f + 0.5f * FMath::PerlinNoise1D(GetWorld()->GetTimeSeconds() * 0.23f);
	for (int32 i = 0; i < 2; ++i)
	{
		const FSutureMotes& Q = MotesOf(Shown, i);
		Drift[i] += Q.Flow * Gust * Dt;
		if (!CloudMats.IsValidIndex(i) || !CloudMats[i]) continue;
		CloudMats[i]->SetVectorParameterValue("Flow", FLinearColor(Drift[i]));
		CloudMats[i]->SetScalarParameterValue("Fade", Fade);
		CloudMats[i]->SetScalarParameterValue("Amount", FMath::Min(1.f, Q.Amount * Options().Motes));
	}
}

void ASutureAtmosphere::Share(const FVector& Eye)
{
	UMaterialParameterCollectionInstance* C = Shared ? GetWorld()->GetParameterCollectionInstance(Shared) : nullptr;
	if (!C) return;
	// The four nearest bodies bend the grass and stir the water.
	TArray<TPair<float, const ASutureCharacter*>, TInlineAllocator<48>> Near;
	for (TActorIterator<ASutureCharacter> It(GetWorld()); It; ++It)
	{
		const float D = FVector::DistSquared(It->GetActorLocation(), Eye);
		if (D < FMath::Square(4500.f)) Near.Emplace(D * (It->IsPlayerControlled() ? 0.05f : 1.f), *It);
	}
	Near.Sort([](const TPair<float, const ASutureCharacter*>& A, const TPair<float, const ASutureCharacter*>& B) { return A.Key < B.Key; });
	static const FName Names[4] = {"P0", "P1", "P2", "P3"};
	for (int32 i = 0; i < 4; ++i) C->SetVectorParameterValue(Names[i], Near.IsValidIndex(i) ? FLinearColor(Near[i].Value->GetActorLocation().X, Near[i].Value->GetActorLocation().Y, Near[i].Value->GetActorLocation().Z, 1.f) : FLinearColor(0, 0, -1e6f, 0));
	if (Sun) { const FVector D = Sun->GetForwardVector(); C->SetVectorParameterValue("Sun", FLinearColor(D.X, D.Y, D.Z, 0.f)); }
}

void ASutureAtmosphere::Fires(const FVector& Eye)
{
	Flames.RemoveAll([](const ASutureFlame* F) { return !IsValid(F); });
	Flames.Sort([&Eye](const ASutureFlame& A, const ASutureFlame& B) { return FVector::DistSquared(A.GetActorLocation(), Eye) < FVector::DistSquared(B.GetActorLocation(), Eye); });
	for (int32 i = 0; i < Flames.Num(); ++i)
	{
		const bool bCast = i < 3 && Options().bFireShadows && FVector::Dist(Flames[i]->GetActorLocation(), Eye) < 2600.f;
		if (Flames[i]->Light->CastShadows != bCast) Flames[i]->Light->SetCastShadows(bCast);
	}
}
