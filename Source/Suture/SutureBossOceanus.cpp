#include "SutureBossOceanus.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"
#include "ProceduralMeshComponent.h"
#include "UnrealClient.h"

using Lib = USutureFxLib;
namespace Sp = SutureSprite;
namespace Sg = SutureSigil;

namespace
{
	const FLinearColor Sea(0.10f, 0.62f, 0.58f), Foamy(0.72f, 0.95f, 0.92f), Safe(1.f, 0.72f, 0.28f), Alarm(1.f, 0.20f, 0.08f);
	/** Water under the ground of the arena: nothing shows. */
	constexpr float Gone = -45.f;
	/** Calm height of each level, and number of dry circles. */
	constexpr float Heights[4] = { 4.f, 34.f, 62.f, 94.f };
	constexpr int32 Circles[4] = { 0, 4, 3, 2 };
	/** Share of the full health lost each second out of the dry circles. */
	constexpr float Bite[4] = { 0.f, 0.012f, 0.016f, 0.021f };
	constexpr float HighTide = 23.f, LowTide = 8.f, IsleRadius = 340.f, IsleRise = 1.4f, SinkWarning = 4.f, BossDry = 520.f;
	constexpr float RingSpeed = 640.f, RingReach = 1250.f, LineSpeed = 1050.f, LineHalf = 360.f, WhirlRadius = 760.f, WhirlLife = 4.2f, ChainReach = 1600.f, ChainSpeed = 4300.f, GreatSpeed = 2100.f, HandRadius = 185.f;
	constexpr int32 Rings = 42, Sides = 120;

	FName RowOf(ESutureSwell Kind)
	{
		switch (Kind)
		{
		case ESutureSwell::Ring: return "Ocea_2";
		case ESutureSwell::Line: return "Ocea_3";
		case ESutureSwell::Whirl: return "Ocea_4";
		case ESutureSwell::Chain: return "Ocea_5";
		case ESutureSwell::Great: return "Ocea_6";
		default: return "Ocea_7";
		}
	}
	float LifeOf(ESutureSwell Kind, float Radius)
	{
		switch (Kind)
		{
		case ESutureSwell::Ring: return RingReach / RingSpeed;
		case ESutureSwell::Line: return 2.f * Radius / LineSpeed;
		case ESutureSwell::Whirl: return WhirlLife;
		case ESutureSwell::Chain: return 1.f;
		case ESutureSwell::Great: return 2.f * Radius / GreatSpeed;
		default: return 1.2f;
		}
	}
	FVector2D Way(float Yaw) { return FVector2D(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw))); }
	float Bell(float X, float Width) { return FMath::Exp(-FMath::Square(X / Width)); }

	/** Water thrown up at a point. */
	void Splash(const UObject* W, const FVector& At, float Size, int32 Count, float Speed)
	{
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = Count, .At = At, .Box = FVector(Size, Size, 20), .Dir = FVector::UpVector, .Cone = 35.f, .Speed0 = Speed * 0.3f, .Speed1 = Speed, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = Size * 0.35f, .Size1 = Size * 0.8f, .Gravity = 1000.f, .Drag = 0.8f, .Spin = 40.f, .Alpha = 0.5f, .Color = Foamy, .End = FLinearColor(0.25f, 0.45f, 0.45f), .bSmoke = true });
		Lib::Emit(W, { .Frame = Sp::Splat, .Count = Count, .At = At, .Box = FVector(Size * 0.6f, Size * 0.6f, 10), .Dir = FVector::UpVector, .Cone = 50.f, .Speed0 = Speed * 0.5f, .Speed1 = Speed * 1.4f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 14.f, .Size1 = 5.f, .Gravity = 1300.f, .Stretch = 0.02f, .Alpha = 0.7f, .Color = Foamy, .bSmoke = true });
	}
}

// --- The tide ---------------------------------------------------------------------------------

ASutureOceanusTide::ASutureOceanusTide()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(20.f);
	Water = CreateDefaultSubobject<UProceduralMeshComponent>("Water");
	RootComponent = Water;
	Water->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Water->SetCastShadow(false);
	Water->bUseAsyncCooking = true;
	auto Mesh = [this](FName Id)
	{
		UStaticMeshComponent* M = CreateDefaultSubobject<UStaticMeshComponent>(Id);
		M->SetupAttachment(RootComponent);
		M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		M->SetVisibility(false);
		return M;
	};
	for (int32 i = 0; i < 6; ++i)
	{
		UPointLightComponent* L = CreateDefaultSubobject<UPointLightComponent>(*FString::Printf(TEXT("Lamp%d"), i));
		L->SetupAttachment(RootComponent);
		L->SetCastShadows(false);
		L->SetIntensityUnits(ELightUnits::Candelas);
		L->SetAttenuationRadius(750.f);
		L->SetIntensity(0.f);
		Lamps.Add(L);
		Rims.Add(Mesh(*FString::Printf(TEXT("Rim%d"), i)));
	}
	Anchor = Mesh("Anchor");
}

void ASutureOceanusTide::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ASutureOceanusTide, Boss);
	DOREPLIFETIME(ASutureOceanusTide, Radius);
	DOREPLIFETIME(ASutureOceanusTide, Level);
	DOREPLIFETIME(ASutureOceanusTide, From);
	DOREPLIFETIME(ASutureOceanusTide, To);
	DOREPLIFETIME(ASutureOceanusTide, Began);
	DOREPLIFETIME(ASutureOceanusTide, Takes);
	DOREPLIFETIME(ASutureOceanusTide, Isles);
	DOREPLIFETIME(ASutureOceanusTide, Swells);
}

float ASutureOceanusTide::Now() const
{
	const AGameStateBase* GS = GetWorld()->GetGameState();
	return GS ? GS->GetServerWorldTimeSeconds() : GetWorld()->GetTimeSeconds();
}

float ASutureOceanusTide::Height() const
{
	return FMath::Lerp(From, To, FMath::SmoothStep(0.f, 1.f, FMath::Clamp((Now() - Began) / FMath::Max(Takes, 0.01f), 0.f, 1.f)));
}

float ASutureOceanusTide::Dry(const FVector2D& P, bool bBoss) const
{
	const float T = Now();
	float Out = 0.f;
	for (const FSutureIsle& I : Isles)
	{
		const float R = I.Radius * FMath::SmoothStep(0.f, 1.f, FMath::Clamp((T - I.Rise) / IsleRise, 0.f, 1.f)) * (I.Sink > 0.f ? 1.f - FMath::SmoothStep(0.f, 1.f, FMath::Clamp((T - I.Sink) / IsleRise, 0.f, 1.f)) : 1.f);
		if (R > 1.f) Out = FMath::Max(Out, 1.f - FMath::SmoothStep(R, R + 70.f, float(FVector2D::Distance(P, FVector2D(I.At)))));
	}
	if (bBoss && IsValid(Boss) && Boss->IsAlive()) Out = FMath::Max(Out, 1.f - FMath::SmoothStep(BossDry - 40.f, BossDry + 60.f, float(FVector2D::Distance(P, FVector2D(Boss->GetActorLocation())))));
	return Out;
}

float ASutureOceanusTide::Surface(const FVector2D& P, float& Foam) const
{
	const float T = Now(), Calm = Height(), Isle = Dry(P, false), Any = FMath::Max(Isle, Dry(P, true));
	float H = FMath::Lerp(Calm, Gone, Any);
	Foam = Any > 0.02f && Calm > 0.f ? 1.f - FMath::Abs(Any - 0.45f) * 1.6f : 0.f;
	if (Calm > 8.f) H += (FMath::Sin(P.X * 0.008f + T * 1.5f) + FMath::Sin(P.Y * 0.011f - T * 1.2f)) * 2.4f * (1.f - Any);
	const FVector2D C(GetActorLocation());
	for (const FSutureSwell& S : Swells)
	{
		const float A = T - S.Start;
		const FVector2D D = P - FVector2D(S.At), W = Way(S.Yaw);
		float Crest = 0.f;
		if (S.Kind == ESutureSwell::Ring && A > 0.f) Crest = 95.f * Bell(D.Size() - 130.f - A * RingSpeed, 85.f) * FMath::Clamp(2.2f - 2.2f * A * RingSpeed / RingReach, 0.f, 1.f) * (1.f - Isle);
		else if (S.Kind == ESutureSwell::Line && A > 0.f)
		{
			const float Along = D | W, Side = FMath::Abs(FVector2D::CrossProduct(W, D)), Off = Along - A * LineSpeed;
			Crest = 175.f * Bell(Off, Off > 0.f ? 85.f : 170.f) * (1.f - FMath::SmoothStep(LineHalf * 0.75f, LineHalf * 1.1f, Side)) * FMath::Clamp(A * 4.f, 0.f, 1.f) * (1.f - Isle);
		}
		else if (S.Kind == ESutureSwell::Great)
		{
			const float Depth = ((P - C) | W) - S.Shift, Front = Radius - S.Shift - FMath::Max(A, 0.f) * GreatSpeed, Off = Front - Depth;
			// While it is announced, the sea gathers on the far side.
			const float Grow = FMath::Clamp((T - S.Warn) / FMath::Max(S.Start - S.Warn, 0.1f), 0.f, 1.f);
			if (Depth > -60.f) Crest = 330.f * Grow * Grow * Bell(Off, Off > 0.f ? 120.f : 260.f) * FMath::Clamp(Depth / 220.f, 0.f, 1.f) * (Front > 0.f ? 1.f : 0.f);
		}
		else if (S.Kind == ESutureSwell::Whirl)
		{
			const float K = FMath::Clamp((T - S.Warn) / 1.f, 0.f, 1.f) * FMath::Clamp((WhirlLife - A) / 0.8f, 0.f, 1.f), R = D.Size() / WhirlRadius;
			if (R < 1.f && K > 0.f)
			{
				const float Arm = 0.5f + 0.5f * FMath::Sin(3.f * FMath::Atan2(D.Y, D.X) + R * 9.f + T * 5.f);
				H = FMath::Lerp(H, FMath::Max(H, 12.f) + 26.f * Arm * R - 34.f * FMath::Square(1.f - R), K * FMath::Clamp((1.f - R) * 5.f, 0.f, 1.f));
				Foam = FMath::Max(Foam, K * Arm * (1.f - R * 0.5f));
			}
		}
		if (Crest > 1.f)
		{
			H = FMath::Max(H, -8.f * FMath::Clamp(1.f - Crest / 20.f, 0.f, 1.f)) + Crest;
			Foam = FMath::Max(Foam, FMath::Clamp(Crest / 110.f, 0.f, 1.f));
		}
	}
	// The sheet stops at the edge of the arena.
	return H;
}

void ASutureOceanusTide::SetLevel(int32 InLevel, float InTo, float Time)
{
	From = Height();
	To = InTo;
	Began = Now();
	Takes = Time;
	const bool bNew = Level != InLevel;
	Level = InLevel;
	if (bNew) OnRep_Level();
	ForceNetUpdate();
}

void ASutureOceanusTide::AddSwell(ESutureSwell Kind, const FVector& At, float Yaw, float WarnTime, float Shift)
{
	FSutureSwell& S = Swells.AddDefaulted_GetRef();
	S.Id = ++LastId;
	S.Kind = Kind;
	S.At = At;
	S.Yaw = Yaw;
	S.Shift = Shift;
	S.Warn = Now();
	S.Start = S.Warn + WarnTime;
	if (Kind == ESutureSwell::Great)
	{
		// The sea draws back: nobody is slowed while he runs from the wave.
		bHigh = false;
		Turn = S.Start + LifeOf(Kind, Radius) + 2.5f;
		SetLevel(Level, Gone, 1.1f);
	}
	OnRep_Swells();
	ForceNetUpdate();
}

void ASutureOceanusTide::Drain()
{
	Swells.Reset();
	const float T = Now();
	for (FSutureIsle& I : Isles) if (I.Sink <= 0.f) I.Sink = T;
	SetLevel(0, Gone, 3.f);
	SetLifeSpan(5.f);
}

void ASutureOceanusTide::EndPlay(const EEndPlayReason::Type Reason)
{
	UE_LOG(LogSuture, Display, TEXT("[TIDE] %s: the water is gone"), HasAuthority() ? TEXT("host") : TEXT("client"));
	Super::EndPlay(Reason);
}

void ASutureOceanusTide::OnRep_Level()
{
	UE_LOG(LogSuture, Display, TEXT("[TIDE] %s t=%.1f level %d, height %.0f to %.0f"), HasAuthority() ? TEXT("host") : TEXT("client"), Now(), Level, From, To);
	if (Level > 0) Lib::Sound(this, "Oceanus_Water", GetActorLocation() + FVector(0, 0, 100), 1.f);
}

void ASutureOceanusTide::OnRep_Isles()
{
	for (const FSutureIsle& I : Isles)
	{
		if (!Shown.Contains(I.Id))
		{
			Shown.Add(I.Id);
			UE_LOG(LogSuture, Display, TEXT("[TIDE] %s circle %d rises at (%.0f, %.0f) radius %.0f, t=%.2f"), HasAuthority() ? TEXT("host") : TEXT("client"), I.Id, I.At.X, I.At.Y, I.Radius, I.Rise);
			Lib::Sound(this, "Oceanus_Ebb", I.At, 0.7f, 1.2f);
		}
		if (I.Sink > 0.f && !Doomed.Contains(I.Id))
		{
			Doomed.Add(I.Id);
			UE_LOG(LogSuture, Display, TEXT("[TIDE] %s circle %d sinks at t=%.2f"), HasAuthority() ? TEXT("host") : TEXT("client"), I.Id, I.Sink);
		}
	}
}

void ASutureOceanusTide::OnRep_Swells()
{
	for (const FSutureSwell& S : Swells) if (!Shown.Contains(S.Id)) { Shown.Add(S.Id); Landed.Remove(S.Id); Announce(S); }
}

FVector ASutureOceanusTide::Place(const TArray<FVector>& Others) const
{
	const FVector C = GetActorLocation();
	FVector Best = C;
	float Most = -1.f;
	for (int32 i = 0; i < 40; ++i)
	{
		const FVector P = C + FVector(Way(FMath::FRandRange(0.f, 360.f)) * Radius * FMath::FRandRange(0.38f, 0.74f), 0.f);
		float Near = 2.f * Radius;
		for (const FVector& O : Others) Near = FMath::Min(Near, float(FVector::Dist2D(P, O)));
		// Not where the boss stands: his circle is already dry.
		if (IsValid(Boss)) Near = FMath::Min(Near, float(FVector::Dist2D(P, Boss->GetActorLocation())) * 1.2f);
		if (Near > Most) { Most = Near; Best = P; }
	}
	return Best;
}

/** Server: keeps the right number of dry circles. A new one is up before an old one sinks. */
void ASutureOceanusTide::Keep()
{
	const float T = Now();
	bool bChanged = false;
	for (int32 i = Isles.Num() - 1; i >= 0; --i) if (Isles[i].Sink > 0.f && T > Isles[i].Sink + IsleRise + 0.3f) { Isles.RemoveAt(i); bChanged = true; }
	TArray<FVector> Up;
	int32 Oldest = INDEX_NONE;
	for (int32 i = 0; i < Isles.Num(); ++i)
	{
		Up.Add(Isles[i].At);
		if (Isles[i].Sink <= 0.f && (Oldest == INDEX_NONE || Isles[i].Rise < Isles[Oldest].Rise)) Oldest = i;
	}
	int32 Staying = 0;
	for (const FSutureIsle& I : Isles) Staying += I.Sink <= 0.f;
	auto Raise = [&]
	{
		FSutureIsle& I = Isles.AddDefaulted_GetRef();
		I.Id = ++LastId;
		I.At = Place(Up);
		I.Radius = IsleRadius;
		I.Rise = T;
		Up.Add(I.At);
		bChanged = true;
	};
	const int32 Want = Circles[FMath::Clamp(Level, 0, 3)];
	if (Staying > Want && Oldest != INDEX_NONE) { Isles[Oldest].Sink = T + SinkWarning; bChanged = true; NextSink = T + 12.f; }
	else if (Staying < Want) while (Staying++ < Want) Raise();
	else if (bHigh && Want > 0 && T > NextSink)
	{
		NextSink = T + 15.f - Level;
		if (Oldest != INDEX_NONE) Isles[Oldest].Sink = T + SinkWarning;
		Raise();
	}
	if (bChanged) { OnRep_Isles(); ForceNetUpdate(); }
}

/** Server: level by health, tides, harm of the deep water. */
void ASutureOceanusTide::Rule(float Dt)
{
	const float T = Now();
	const float Life = Boss->Health / FMath::Max(Boss->MaxHealth, 1.f);
	int32 Want = Life > 0.8f ? 0 : Life > 0.55f ? 1 : Life > 0.3f ? 2 : 3;
	static int32 Forced = -2;
	if (Forced == -2) { Forced = -1; FParse::Value(FCommandLine::Get(), TEXT("SutureTide="), Forced); }
	if (Forced >= 0) Want = Forced;
	const bool bQuiet = !Swells.ContainsByPredicate([](const FSutureSwell& S) { return S.Kind == ESutureSwell::Great; });
	// One step at a time, with a pause: strong blows may pass two marks at once.
	if (Forced < 0) Want = FMath::Min(Want, Level + 1);
	if (Want > Level && bQuiet && T > NextRise)
	{
		const bool bFirst = Level == 0;
		NextRise = T + 9.f;
		SetLevel(Want, Heights[Want], 5.f);
		bHigh = true;
		Turn = T + HighTide;
		NextSink = T + 14.f;
		if (bFirst) if (ASutureGameMode* GM = GetWorld()->GetAuthGameMode<ASutureGameMode>()) GM->Announce(TEXT("L'EAU MONTE"), TEXT("Gagnez un cercle sec, ou restez contre lui"), Sea);
	}
	else if (Level > 0 && T > Turn)
	{
		bHigh = !bHigh;
		SetLevel(Level, bHigh ? Heights[Level] : Gone, bHigh ? 4.f : 2.5f);
		Turn = T + (bHigh ? HighTide : LowTide);
		if (bHigh) NextSink = FMath::Max(NextSink, T + 9.f);
		UE_LOG(LogSuture, Display, TEXT("[TIDE] host t=%.1f %s tide of level %d"), T, bHigh ? TEXT("high") : TEXT("low"), Level);
	}
	Keep();
	for (int32 i = Swells.Num() - 1; i >= 0; --i)
	{
		Danger(Swells[i]);
		if (T > Swells[i].Start + LifeOf(Swells[i].Kind, Radius) + 0.4f) Swells.RemoveAt(i);
	}

	// Deep water: a short grace, then it slows and takes the breath.
	const bool bBite = (Chew += Dt) >= 0.5f;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		ASutureCharacter* P = *It;
		const FVector2D At(P->GetActorLocation());
		float& Time = Wet.FindOrAdd(P);
		const ESutureActionType Doing = P->GetLocalAction().Type;
		const bool bIn = IsDeep() && P->IsAlive() && FVector2D::Distance(At, FVector2D(GetActorLocation())) < Radius && Dry(At, true) < 0.5f && Doing != ESutureActionType::Rest && Doing != ESutureActionType::Taunt;
		Time = bIn ? Time + Dt : 0.f;
		if (Time < 0.6f) continue;
		if (Height() > 45.f) P->SlowUntil = T + 0.3f;
		if (!bBite) continue;
		P->Health = FMath::Max(0.f, P->Health - P->MaxHealth * Bite[Level] * Chew);
		if (P->Health <= 0.f) P->Die(Boss);
	}
	if (bBite) Chew = 0.f;
}

/** Server: whom a movement of the water touches now. Contact counts once, so a dodge at the right moment saves. */
void ASutureOceanusTide::Danger(const FSutureSwell& S)
{
	const float A = Now() - S.Start;
	if (A < 0.f) return;
	const FName Row = RowOf(S.Kind);
	const FVector2D W = Way(S.Yaw), C(GetActorLocation());
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It)
	{
		ASuturePlayer* P = *It;
		if (!P->IsAlive()) continue;
		const FVector2D At(P->GetActorLocation()), D = At - FVector2D(S.At);
		const uint32 Turns = S.Kind == ESutureSwell::Whirl ? uint32(A / 0.7f) : 0;
		const uint32 Key = HashCombine(HashCombine(uint32(S.Id), Turns + (uint32(S.Start) << 5)), P->GetUniqueID());
		if (Struck.Contains(Key)) continue;
		bool bTouch = false;
		float Scale = 1.f;
		switch (S.Kind)
		{
		case ESutureSwell::Ring:
			Scale = 0.4f;
			bTouch = A < RingReach / RingSpeed && D.Size() > 330.f && FMath::Abs(D.Size() - 130.f - A * RingSpeed) < 70.f && Dry(At, false) < 0.5f;
			break;
		case ESutureSwell::Line:
			bTouch = FMath::Abs((D | W) - A * LineSpeed) < 95.f && FMath::Abs(FVector2D::CrossProduct(W, D)) < LineHalf && Dry(At, false) < 0.5f;
			break;
		case ESutureSwell::Whirl:
			Scale = 0.35f;
			bTouch = A < WhirlLife - 0.4f && D.Size() < 190.f;
			break;
		case ESutureSwell::Chain:
			bTouch = (D | W) > 60.f && (D | W) < FMath::Min(ChainReach, A * ChainSpeed) && A < 0.45f && FMath::Abs(FVector2D::CrossProduct(W, D)) < 105.f;
			break;
		case ESutureSwell::Great:
		{
			const float Depth = ((At - C) | W) - S.Shift, Front = Radius - S.Shift - A * GreatSpeed;
			bTouch = Depth > 60.f && Front > 0.f && FMath::Abs(Front - Depth) < 120.f;
			break;
		}
		case ESutureSwell::Hand:
			bTouch = A < 0.2f && D.Size() < HandRadius + 20.f;
			break;
		}
		if (!bTouch) continue;
		Struck.Add(Key);
		const USutureBossLogic* L = Boss->GetLogic();
		if (!L || P->IsInvulnerable()) continue;
		const float Dealt = L->Hurt(P, Row, Scale);
		if (!P->IsAlive()) continue;
		if (S.Kind == ESutureSwell::Chain)
		{
			const FVector Back = Boss->GetActorLocation() - P->GetActorLocation();
			P->LaunchCharacter(Back.GetSafeNormal2D() * FMath::Clamp((Back.Size2D() - 330.f) * 1.7f, 0.f, 1900.f) + FVector(0, 0, 170), true, true);
		}
		else if (S.Kind == ESutureSwell::Great || S.Kind == ESutureSwell::Line) P->LaunchCharacter(FVector(W, 0.f) * (S.Kind == ESutureSwell::Great ? -700.f : 620.f) + FVector(0, 0, 160), true, true);
		UE_LOG(LogSuture, Display, TEXT("[TIDE] %s touches %s for %.0f"), *Row.ToString(), *GetNameSafe(P), Dealt);
	}
}

/** Every machine: the whirlpool draws the player of this machine like a current under his feet. */
void ASutureOceanusTide::Push(float Dt)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ASuturePlayer* P = PC ? Cast<ASuturePlayer>(PC->GetPawn()) : nullptr;
	if (!P || !P->IsAlive()) return;
	for (const FSutureSwell& S : Swells)
	{
		const float A = Now() - S.Start;
		if (S.Kind != ESutureSwell::Whirl || A < 0.f || A > WhirlLife - 0.4f) continue;
		const FVector D = (FVector(S.At) - P->GetActorLocation()) * FVector(1, 1, 0);
		const float R = D.Size() / WhirlRadius;
		if (R > 1.f || R < 0.08f) continue;
		const FVector In = D.GetSafeNormal();
		P->AddMovementInput((In + FVector(-In.Y, In.X, 0.f) * 0.7f).GetSafeNormal(), 0.62f - 0.25f * R, true);
	}
}

// --- What is seen -----------------------------------------------------------------------------

void ASutureOceanusTide::Announce(const FSutureSwell& S)
{
	const float Wait = S.Start - Now();
	const float Floor = GetActorLocation().Z;
	const FVector At(S.At.X, S.At.Y, Floor), W(Way(S.Yaw), 0.f), Side(-W.Y, W.X, 0.f);
	UE_LOG(LogSuture, Display, TEXT("[TIDE] %s swell %d of %s in %.2f s"), HasAuthority() ? TEXT("host") : TEXT("client"), S.Id, *RowOf(S.Kind).ToString(), Wait);
	if (S.Kind == ESutureSwell::Great) Lib::Sound(this, "Oceanus_Breath", GetActorLocation(), 1.f);
	if (S.Kind == ESutureSwell::Whirl) Lib::Sound(this, "Oceanus_Whirl", At, 0.9f);
	if (!Lib::CanShow(this) || Wait <= 0.05f) return;
	switch (S.Kind)
	{
	case ESutureSwell::Line:
		for (int32 e = -1; e <= 1; e += 2) Lib::Beam(this, At + Side * e * LineHalf + FVector(0, 0, 14), At + W * Radius * 1.6f + Side * e * LineHalf + FVector(0, 0, 14), Alarm, 9.f, Wait);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At)) for (int32 i = 0; i < 5; ++i) Fx->Mark({ .Frame = Sg::Wind, .At = W * (420.f + i * 560.f), .Radius = 300.f, .Delay = i * 0.08f, .Life = Wait + i * 0.35f, .Reveal = 0.4f, .Out = 0.85f, .Turn = 60.f, .Power = 3.5f, .Color = Alarm, .Core = Safe });
		break;
	case ESutureSwell::Chain:
		Lib::Beam(this, At + FVector(0, 0, 12), At + W * ChainReach + FVector(0, 0, 12), Alarm, 16.f, Wait);
		break;
	case ESutureSwell::Whirl:
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At)) Fx->Mark({ .Frame = Sg::Rift, .Radius = WhirlRadius, .Life = Wait + WhirlLife, .Reveal = 0.15f, .Out = 0.85f, .Turn = 700.f, .Power = 3.f, .Dark = 0.4f, .Color = Sea, .Core = Foamy })->Mark({ .Frame = Sg::Shadow, .Radius = 210.f, .Life = Wait + WhirlLife, .Reveal = 0.1f, .Out = 0.9f, .Power = 5.f, .Color = Alarm, .Core = Alarm });
		break;
	case ESutureSwell::Great:
	{
		// The threatened half is painted, and a line shows where it ends.
		const FVector C = GetActorLocation(), Line = C + W * S.Shift;
		const float Half = FMath::Sqrt(FMath::Max(0.f, Radius * Radius - S.Shift * S.Shift));
		Lib::Beam(this, Line - Side * Half + FVector(0, 0, 20), Line + Side * Half + FVector(0, 0, 20), Safe, 18.f, Wait + 0.4f);
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, C)) for (int32 x = 0; x < 4; ++x) for (int32 y = -3; y <= 3; ++y)
		{
			const FVector P = W * (S.Shift + 330.f + x * 600.f) + Side * y * 600.f;
			if (P.Size2D() < Radius - 120.f) Fx->Mark({ .Frame = Sg::Wind, .At = P, .Radius = 310.f, .Delay = (3 - x) * 0.12f, .Life = Wait + 0.3f, .Reveal = 0.25f, .Out = 0.9f, .Turn = 40.f, .Power = 3.f, .Color = Alarm, .Core = Safe });
		}
		break;
	}
	case ESutureSwell::Hand:
		Lib::Burst(this, ESutureFx::Telegraph, At + FVector(0, 0, 12), Sea, HandRadius / 100.f, FRotator::ZeroRotator, Wait);
		Lib::Emit(this, { .Frame = Sp::Ring, .Count = 7, .At = At + FVector(0, 0, FMath::Max(Height(), 0.f) + 8.f), .Box = FVector(90, 90, 2), .Life0 = 0.4f, .Life1 = 0.7f, .Size0 = 10.f, .Size1 = 55.f, .Alpha = 0.6f, .Over = Wait * 0.8f, .Color = Foamy });
		break;
	default: break;
	}
}

void ASutureOceanusTide::Land(const FSutureSwell& S)
{
	const FVector At(S.At.X, S.At.Y, GetActorLocation().Z + FMath::Max(Height(), 0.f));
	switch (S.Kind)
	{
	case ESutureSwell::Ring: Lib::Sound(this, "Oceanus_Wave", At, 0.7f, 1.15f); break;
	case ESutureSwell::Line: Lib::Sound(this, "Oceanus_Wave", At, 0.9f); break;
	case ESutureSwell::Great: Lib::Sound(this, "Oceanus_Wave", GetActorLocation(), 1.f, 0.78f); break;
	case ESutureSwell::Chain: Lib::Sound(this, "Oceanus_Chain", At, 1.f); break;
	case ESutureSwell::Hand: Lib::Sound(this, "Oceanus_Hand", At, 0.75f, FMath::FRandRange(0.9f, 1.1f)); break;
	default: break;
	}
	if (!Lib::CanShow(this)) return;
	if (S.Kind == ESutureSwell::Ring) { Splash(this, At, 150.f, 34, 900.f); Lib::Shake(this, At, 0.8f, 2200.f); }
	if (S.Kind == ESutureSwell::Great) Lib::Shake(this, GetActorLocation(), 1.2f, 4000.f);
	if (S.Kind == ESutureSwell::Hand)
	{
		Splash(this, At, 70.f, 12, 620.f);
		const TCHAR* Path = TEXT("/Game/Meshes/World/SM_Oceanus_Hand.SM_Oceanus_Hand");
		if (Lib::Asset<UStaticMesh>(Path)) if (ASutureFxActor* Fx = ASutureFxActor::Make(this, FVector(S.At.X, S.At.Y, GetActorLocation().Z), FRotator(0, S.Yaw, 0)))
		{
			// It leaps out, stays a moment, and goes down again.
			Fx->Shape({ .Mesh = Path, .At = FVector(0, 0, -240), .Rot = FRotator(-6, 0, 4), .Move = FVector(0, 0, 235), .Size0 = FVector(1.f), .Size1 = FVector(1.f), .Ease = 0.25f, .Life = 0.55f, .bSolid = true });
			Fx->Shape({ .Mesh = Path, .At = FVector(0, 0, -5), .Rot = FRotator(-6, 0, 4), .Move = FVector(0, 0, -260), .Size0 = FVector(1.f), .Size1 = FVector(1.f), .Ease = 2.5f, .Delay = 0.55f, .Life = 0.6f, .bSolid = true });
		}
	}
}

void ASutureOceanusTide::Draw(float Dt)
{
	const float T = Now(), Floor = GetActorLocation().Z;
	if (!bBuilt)
	{
		bBuilt = true;
		for (auto& R : Rims) R->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_Oceanus_Isle.SM_Oceanus_Isle"), nullptr, LOAD_NoWarn | LOAD_Quiet));
		Anchor->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Meshes/World/SM_Oceanus_Anchor.SM_Oceanus_Anchor"), nullptr, LOAD_NoWarn | LOAD_Quiet));
	}
	// Dry circles: a rim of stones, a warm lamp that flickers when the circle is about to sink.
	for (int32 i = 0; i < Lamps.Num(); ++i)
	{
		const FSutureIsle* I = Isles.IsValidIndex(i) ? &Isles[i] : nullptr;
		Rims[i]->SetVisibility(I != nullptr);
		if (!I) { Lamps[i]->SetIntensity(0.f); continue; }
		const float Up = FMath::Clamp((T - I->Rise) / IsleRise, 0.f, 1.f) * (I->Sink > 0.f ? 1.f - FMath::Clamp((T - I->Sink) / IsleRise, 0.f, 1.f) : 1.f);
		const bool bDoomed = I->Sink > 0.f;
		const float Blink = bDoomed ? 0.35f + 0.65f * (FMath::Sin(T * 12.f) > 0.f) : 1.f;
		const FVector At(I->At.X, I->At.Y, Floor);
		Rims[i]->SetWorldLocationAndRotation(At + FVector(0, 0, -70.f * FMath::Square(1.f - Up)), FRotator(0, I->Id * 47.f, 0));
		Rims[i]->SetWorldScale3D(FVector(I->Radius / 340.f));
		Lamps[i]->SetWorldLocation(At + FVector(0, 0, 150));
		Lamps[i]->SetLightColor(bDoomed ? Alarm : Safe);
		Lamps[i]->SetIntensity(34.f * Up * Blink * Lib::Glare);
	}
	const bool bPaint = Lib::CanShow(this) && (Paint -= Dt) <= 0.f;
	if (bPaint)
	{
		Paint = 0.4f;
		for (const FSutureIsle& I : Isles)
		{
			if (I.Sink > 0.f && T > I.Sink) continue;
			const bool bDoomed = I.Sink > 0.f;
			const FVector At(I.At.X, I.At.Y, Floor);
			if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At)) Fx->Mark({ .Frame = Sg::Sun, .Radius = I.Radius, .Life = bDoomed ? 0.38f : 0.85f, .Reveal = 0.02f, .Out = bDoomed ? 0.1f : 0.5f, .Power = bDoomed ? 5.f : 1.6f, .Color = bDoomed ? Alarm : Safe, .Core = bDoomed ? Safe : FLinearColor(1.f, 0.9f, 0.6f) });
			Lib::Emit(this, { .Frame = Sp::Glow, .Count = 3, .At = At + FVector(0, 0, 10), .Circle = I.Radius * 0.95f, .Up = 90.f, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 9.f, .Size1 = 2.f, .Over = 0.4f, .Color = bDoomed ? Alarm : Safe });
		}
	}
	// Foam on the moving crests.
	if (Lib::CanShow(this) && (Drip -= Dt) <= 0.f)
	{
		Drip = 0.06f;
		for (const FSutureSwell& S : Swells)
		{
			const float A = T - S.Start;
			if (A < 0.f) continue;
			const FVector2D W = Way(S.Yaw), Side(-W.Y, W.X);
			const int32 N = S.Kind == ESutureSwell::Great ? 9 : S.Kind == ESutureSwell::Line ? 4 : S.Kind == ESutureSwell::Ring ? 6 : 0;
			for (int32 i = 0; i < N; ++i)
			{
				FVector2D P(S.At);
				if (S.Kind == ESutureSwell::Ring) P += Way(FMath::FRandRange(0.f, 360.f)) * (130.f + A * RingSpeed);
				else if (S.Kind == ESutureSwell::Line) P += W * A * LineSpeed + Side * FMath::FRandRange(-LineHalf, LineHalf);
				else { const float F = Radius - A * GreatSpeed; if (F < S.Shift) break; P = FVector2D(GetActorLocation()) + W * F + Side * FMath::FRandRange(-Radius, Radius); }
				if (FVector2D::Distance(P, FVector2D(GetActorLocation())) > Radius) continue;
				float Foam;
				const float H = Surface(P, Foam);
				if (H < 30.f) continue;
				Lib::Emit(this, { .Frame = Sp::SmokeA, .Count = 2, .At = FVector(P, Floor + H * 0.9f), .Box = FVector(40, 40, 15), .Dir = FVector(S.Kind == ESutureSwell::Great ? -W : W, 0.6f), .Cone = 30.f, .Speed0 = 150.f, .Speed1 = 420.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 45.f + H * 0.15f, .Size1 = 110.f + H * 0.3f, .Gravity = 700.f, .Spin = 50.f, .Alpha = 0.55f, .Color = Foamy, .End = FLinearColor(0.3f, 0.5f, 0.5f), .bSmoke = true });
			}
		}
	}
	// The anchor flies out on its chain and comes back.
	bool bThrown = false;
	for (const FSutureSwell& S : Swells)
	{
		const float A = T - S.Start, Out = ChainReach / ChainSpeed;
		if (S.Kind != ESutureSwell::Chain || A < 0.f || A > 0.95f) continue;
		bThrown = true;
		const float D = A < Out ? A * ChainSpeed : ChainReach * (1.f - FMath::Square((A - Out) / (0.95f - Out)));
		const FVector W(Way(S.Yaw), 0.f), At = FVector(S.At.X, S.At.Y, Floor + 95.f) + W * FMath::Max(D, 80.f);
		Anchor->SetWorldLocationAndRotation(At, FRotator(0, S.Yaw, A * 500.f));
		const FVector Hand = IsValid(Boss) ? Boss->GetActorLocation() + FVector(0, 0, 90) : At;
		if (Lib::CanShow(this)) Lib::Beam(this, Hand, At, FLinearColor(0.30f, 0.18f, 0.10f), 9.f, 0.05f);
	}
	Anchor->SetVisibility(bThrown);
	for (const FSutureSwell& S : Swells) if (T >= S.Start && !Landed.Contains(S.Id)) { Landed.Add(S.Id); Land(S); }

	if (!FApp::CanEverRender()) return;
	const bool bWet = Height() > Gone + 1.f || Swells.Num() > 0;
	Water->SetVisibility(bWet);
	if (!bWet) return;
	TArray<FVector> V, N;
	TArray<FLinearColor> C;
	TArray<FVector2D> UV;
	const int32 Count = 1 + (Rings + 1) * Sides;
	V.SetNumUninitialized(Count);
	C.SetNumUninitialized(Count);
	auto Put = [&](int32 i, const FVector2D& L, bool bSkirt)
	{
		float Foam;
		const float H = Surface(L + FVector2D(GetActorLocation()), Foam);
		V[i] = FVector(L, bSkirt ? FMath::Min(H, -40.f) : H);
		C[i] = FLinearColor(FMath::Clamp(H / 95.f, 0.f, 1.f), 1.f - 0.85f * FMath::Clamp(Foam, 0.f, 1.f), 0.f, 1.f);
	};
	Put(0, FVector2D::ZeroVector, false);
	for (int32 r = 0; r <= Rings; ++r) for (int32 s = 0; s < Sides; ++s)
	{
		const bool bSkirt = r == Rings;
		Put(1 + r * Sides + s, Way(360.f * s / Sides) * (Radius - 25.f) * (bSkirt ? 1.f : float(r + 1) / Rings), bSkirt);
	}
	N.SetNumUninitialized(Count);
	N[0] = FVector::UpVector;
	for (int32 r = 0; r <= Rings; ++r) for (int32 s = 0; s < Sides; ++s)
	{
		const int32 i = 1 + r * Sides + s, In = r > 0 ? i - Sides : 0, Next = r < Rings - 1 ? i + Sides : i;
		const FVector Along = V[Next] - V[In], Across = V[1 + r * Sides + (s + 1) % Sides] - V[1 + r * Sides + (s + Sides - 1) % Sides];
		N[i] = r == Rings ? FVector::UpVector : FVector::CrossProduct(Along, Across).GetSafeNormal(1e-4f, FVector::UpVector);
	}
	if (Water->GetNumSections() == 0)
	{
		TArray<int32> F;
		for (int32 s = 0; s < Sides; ++s) F.Append({ 0, 1 + (s + 1) % Sides, 1 + s });
		for (int32 r = 0; r < Rings; ++r) for (int32 s = 0; s < Sides; ++s)
		{
			const int32 A = 1 + r * Sides + s, B = 1 + r * Sides + (s + 1) % Sides;
			F.Append({ A, B, A + Sides, B, B + Sides, A + Sides });
		}
		UV.SetNumUninitialized(Count);
		for (int32 i = 0; i < Count; ++i) UV[i] = FVector2D(V[i]) / 400.f;
		Water->CreateMeshSection_LinearColor(0, V, F, N, UV, C, TArray<FProcMeshTangent>(), false);
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_OceanusWater.M_OceanusWater"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Water->SetMaterial(0, M ? M : LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/MI_Water.MI_Water")));
	}
	else Water->UpdateMeshSection_LinearColor(0, V, N, UV, C, TArray<FProcMeshTangent>());
}

void ASutureOceanusTide::Tick(float Dt)
{
	Super::Tick(Dt);
	if (HasAuthority() && IsValid(Boss) && Boss->IsAlive() && Boss->GetLocalAction().Type != ESutureActionType::Taunt) Rule(Dt);
	Push(Dt);
	Draw(Dt);
}

// --- The boss ---------------------------------------------------------------------------------

void USutureBossOceanus::OnFight()
{
	if (Tide || !Boss()) return;
	const FVector C = Arena() ? Arena()->GetActorLocation() : Boss()->GetActorLocation();
	FActorSpawnParameters P;
	P.Owner = Boss();
	P.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	// The water lies on the ground under the boss, the middle is the middle of the arena.
	Tide = GetWorld()->SpawnActor<ASutureOceanusTide>(FVector(C.X, C.Y, Ground(Boss()->GetActorLocation()).Z), FRotator::ZeroRotator, P);
	Tide->Boss = Boss();
	Tide->Radius = Arena() ? Arena()->Radius : 1900.f;
	// The arena is dry; water seeps in while he rises.
	Tide->SetLevel(0, Heights[0], 7.f);
	UE_LOG(LogSuture, Display, TEXT("[TIDE] host water of the arena, radius %.0f, at height %.0f"), Tide->Radius, Tide->GetActorLocation().Z);
}

void USutureBossOceanus::OnPhase(int32 Phase)
{
	if (Phase < 2) return;
	// The scene of the broken stitches comes as soon as his blow is over.
	bTurn = Boss()->HasAuthority() && Has("Ocea_10");
	if (Lib::CanShow(this)) { Splash(this, Ground(Boss()->GetActorLocation()), 260.f, 50, 1100.f); Lib::Shake(this, Boss()->GetActorLocation(), 1.f, 3000.f); }
}

bool USutureBossOceanus::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	if (!Tide || bTurn || (Attack == LastBlow && Same >= 2)) return false;
	auto Busy = [this](ESutureSwell K) { return Tide->Swells.ContainsByPredicate([K](const FSutureSwell& S) { return S.Kind == K; }); };
	// One great danger at a time.
	if (Busy(ESutureSwell::Great)) return false;
	if (Attack == "Ocea_4" || Attack == "Ocea_6" || Attack == "Ocea_7") return !Busy(ESutureSwell::Whirl) && !Busy(ESutureSwell::Hand) && !Busy(ESutureSwell::Line);
	return true;
}

void USutureBossOceanus::Prepare(FName Id, const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation();
	const ASutureCharacter* T = Target();
	const FVector Aim = T ? T->GetActorLocation() : At + B->GetActorForwardVector() * 700.f;
	const float Yaw = (Aim - At).Rotation().Yaw;
	const FVector C = Tide->GetActorLocation();
	Steps = 0;
	Same = Id == LastBlow ? Same + 1 : 1;
	// Chains: the sweep comes back at once, the slam that may close it comes late. In the second phase the chain also pulls under the mast.
	const bool bTwo = B->GetPhase() >= 2;
	const FName Before = LastBlow;
	LastBlow = Id;
	Follow = NAME_None;
	auto Then = [this, &Row](FName Next, float Chance, float Wait) { if (FMath::FRand() < Chance && Has(Next)) { Follow = Next; FollowAt = Row.Windup + Row.Active + Wait; } };
	if (Id == "Ocea_1") Then("Ocea_8", bTwo ? 0.8f : 0.55f, 0.24f);
	else if (Id == "Ocea_8") Then("Ocea_2", bTwo ? 0.65f : 0.35f, 0.5f);
	else if (Id == "Ocea_5" && bTwo) Then("Ocea_2", 0.75f, 0.45f);
	bLong = Id == "Ocea_2" && (Before == "Ocea_8" || Before == "Ocea_5");
	if (Id == "Ocea_3") Tide->AddSwell(ESutureSwell::Line, At + FVector(Way(Yaw) * 160.f, 0.f), Yaw, Row.Windup);
	else if (Id == "Ocea_5") Tide->AddSwell(ESutureSwell::Chain, At + FVector(Way(Yaw) * 90.f, 0.f), Yaw, Row.Windup);
	else if (Id == "Ocea_4")
	{
		// Between him and his target, inside the arena.
		FVector P = At + FVector(Way(Yaw) * FMath::Clamp(float(FVector::Dist2D(Aim, At)) * 0.75f, 520.f, 1000.f), 0.f) - C;
		P = P.GetClampedToMaxSize2D(Tide->Radius - WhirlRadius * 0.75f);
		Tide->AddSwell(ESutureSwell::Whirl, C + P, 0.f, Row.Windup);
	}
	else if (Id == "Ocea_6")
	{
		// The half where the target is. Its edge comes closer when somebody stands so far that he could not run out in time.
		const FVector2D W = (FVector2D(Aim) - FVector2D(C)).GetSafeNormal();
		const float Y = W.IsNearlyZero() ? Yaw : FMath::RadiansToDegrees(FMath::Atan2(W.Y, W.X));
		float Shift = 0.f;
		for (ASutureCharacter* P : PlayersNear(C, Tide->Radius)) Shift = FMath::Max(Shift, float(FVector2D(P->GetActorLocation() - C) | Way(Y)) - 1050.f);
		Tide->AddSwell(ESutureSwell::Great, C, Y, Row.Windup, Shift);
	}
}

void USutureBossOceanus::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Attack;
	if (B->HasAuthority() && Tide && Id == "Ocea_2") Tide->AddSwell(ESutureSwell::Ring, B->GetActorLocation() + B->GetActorForwardVector() * 300.f, 0.f, 0.02f);
	const FVector Feet = Ground(B->GetActorLocation());
	if (Id == "Ocea_9")
	{
		Lib::Sound(this, "Oceanus_Step", Feet, 1.f, 0.7f);
		if (Lib::CanShow(this))
		{
			Lib::Shake(this, Feet, 0.8f, 2200.f);
			for (int32 i = 0; i < 12; ++i) Splash(this, Feet + FVector(Way(i * 30.f) * 260.f, 0.f), 70.f, 5, 620.f);
		}
	}
	if (Id == "Ocea_10")
	{
		// He calls the sea: his cry throws the water of the arena outwards.
		Lib::Sound(this, "Oceanus_Wave", Feet, 1.f, 0.85f);
		if (Lib::CanShow(this))
		{
			Lib::Shake(this, Feet, 1.2f, 4000.f);
			Splash(this, Feet, 240.f, 60, 1500.f);
			for (int32 i = 0; i < 16; ++i) Splash(this, Feet + FVector(Way(i * 22.5f) * 520.f, 0.f), 100.f, 6, 900.f);
		}
		if (B->HasAuthority() && Tide) Tide->AddSwell(ESutureSwell::Ring, B->GetActorLocation(), 0.f, 0.35f);
	}
	if ((Id == "Ocea_1" || Id == "Ocea_8") && Lib::CanShow(this)) for (int32 i = -2; i <= 2; ++i) Splash(this, Ground(B->GetActorLocation() + B->GetActorForwardVector().RotateAngleAxis(i * 32.f, FVector::UpVector) * 470.f), 60.f, 5, 420.f);
}

bool USutureBossOceanus::Study(float Dt)
{
	// Test only, -SutureOceanusStudy: every blow alone on the stage, eight pictures from the side, then from the eyes of a player.
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("SutureOceanusStudy"));
	ASutureEnemy* B = Boss();
	if (!bOn || !B->HasAuthority()) return false;
	B->bPassive = true;
	static TWeakObjectPtr<ACameraActor> Eye;
	static int32 Which = 0, Shot = 0;
	static float Age = 0.f, Since = -1.5f;
	static const TCHAR* Names[] = { TEXT("Ocea_1"), TEXT("Ocea_8"), TEXT("Ocea_2"), TEXT("Ocea_9"), TEXT("Ocea_3"), TEXT("Ocea_4"), TEXT("Ocea_5"), TEXT("Ocea_6"), TEXT("Ocea_7"), TEXT("Ocea_10"), TEXT("Walk"), TEXT("Jog"), TEXT("Kneel"), TEXT("Death") };
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	ASutureCharacter* P = PC ? Cast<ASutureCharacter>(PC->GetPawn()) : nullptr;
	if ((Age += Dt) < 10.f || !P || !Arena()) return true;
	const FVector Stage = Arena()->GetActorLocation();
	if (!Eye.IsValid())
	{
		Eye = GetWorld()->SpawnActor<ACameraActor>();
		Eye->GetCameraComponent()->bConstrainAspectRatio = false;
		B->bDormant = false;
		OnFight();
	}
	const int32 Count = UE_ARRAY_COUNT(Names), View = Which / Count;
	if (View > 1) { UKismetSystemLibrary::QuitGame(this, PC, EQuitPreference::Quit, true); return true; }
	const FString Name = Names[Which % Count];
	const FSutureAttackRow* A = Name.StartsWith(TEXT("Ocea_")) ? USutureData::Get(this)->Attack(FName(*Name)) : nullptr;
	const bool bWalk = Name == TEXT("Walk") || Name == TEXT("Jog"), bDeath = Name == TEXT("Death");
	const float Z = B->GetActorLocation().Z;
	P->Health = P->MaxHealth;
	P->SetActorHiddenInGame(true);
	P->SetActorLocation(FVector(Stage.X + 750.f, Stage.Y, P->GetActorLocation().Z), false, nullptr, ETeleportType::TeleportPhysics);
	PC->SetViewTarget(Eye.Get());
	const bool bStart = Since < 0.f && Since + Dt >= 0.f;
	if (Since < 0.f) B->SetActorLocationAndRotation(FVector(Stage.X - (bWalk ? 300.f : 0.f), Stage.Y, Z), FRotator::ZeroRotator);
	const FVector Look(B->GetActorLocation().X + (bWalk ? 0.f : 150.f), Stage.Y, Z + 25.f), At = View ? FVector(Stage.X + 980.f, Stage.Y + 90.f, Z - 20.f) : Look + FVector(330.f, 1150.f, 60.f);
	Eye->GetCameraComponent()->SetFieldOfView(View ? 75.f : 50.f);
	Eye->SetActorLocationAndRotation(At, ((View ? B->GetActorLocation() + FVector(0, 0, 60.f) : Look) - At).Rotation());
	Since += Dt;
	if (bWalk && Since > -0.6f) B->AddMovementInput(FVector::ForwardVector);
	if (bStart && A) B->StartAction(ESutureActionType::Attack, FName(*Name), 0.f);
	else if (bStart && !bWalk) B->StartAction(bDeath ? ESutureActionType::Death : ESutureActionType::GuardBreak, NAME_None, 0.f);
	if (B->GetLocalAction().Type == ESutureActionType::Attack && B->GetLocalAction().Serial != LastSerial && B->GetAttackRow()) { LastSerial = B->GetLocalAction().Serial; Prepare(B->GetLocalAction().Attack, *B->GetAttackRow()); }
	const float W = A ? A->Windup : 0.f, R = A ? A->Active + A->Recovery : bDeath ? 4.2f : bWalk ? 1.45f : 1.5f;
	const float When[] = { W * 0.25f, W * 0.55f, W * 0.8f, W * 0.94f, W + 0.03f, W + R * 0.15f, W + R * 0.5f, W + R * 0.95f };
	const float T = A ? When[FMath::Min(Shot, 7)] : R * (FMath::Min(Shot, 7) + 0.5f) / 8.f;
	if (Shot < 8 && Since >= T)
	{
		FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/ocea%d_%s_%d.png"), View, *Name, Shot), false, false);
		++Shot;
	}
	else if (Shot == 8 && Since > W + R + 0.5f)
	{
		if (bDeath) { B->ClearAction(); }
		++Which;
		Shot = 0;
		Since = -1.f;
	}
	return true;
}

void USutureBossOceanus::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B || Study(Dt)) return;
	const FSutureAction& Do = B->GetLocalAction();
	const FSutureAttackRow* Row = B->GetAttackRow();
	if (B->HasAuthority() && Tide)
	{
		if (!B->IsAlive()) { Tide->Drain(); Tide = nullptr; return; }
		if (Do.Type == ESutureActionType::Attack && Row)
		{
			if (Do.Serial != LastSerial) { LastSerial = Do.Serial; Prepare(Do.Attack, *Row); }
			if (!Follow.IsNone() && B->GetActionElapsed() > FollowAt)
			{
				const FName Next = Follow;
				Follow = NAME_None;
				const ASutureCharacter* T = Target();
				if (T && T->IsAlive() && !bTurn && FVector::Dist2D(T->GetActorLocation(), B->GetActorLocation()) < 780.f)
				{
					UE_LOG(LogSuture, Display, TEXT("[TIDE] host chain %s then %s"), *Do.Attack.ToString(), *Next.ToString());
					B->Use(Next);
					return;
				}
			}
			// He keeps facing the line he announced.
			if (Do.Attack == "Ocea_3" || Do.Attack == "Ocea_5") for (const FSutureSwell& S : Tide->Swells) if ((S.Kind == ESutureSwell::Line || S.Kind == ESutureSwell::Chain) && S.Start > Tide->Now()) B->SetActorRotation(FRotator(0, S.Yaw, 0));
			if (Do.Attack == "Ocea_7" && Steps < 3 && B->GetActionElapsed() > Row->Windup + Steps * 0.95f)
			{
				++Steps;
				for (ASutureCharacter* P : PlayersNear(Tide->GetActorLocation(), Tide->Radius))
				{
					// One hand under each player, one where he may run to.
					Tide->AddSwell(ESutureSwell::Hand, P->GetActorLocation(), FMath::FRandRange(0.f, 360.f), 1.1f);
					if (Steps > 1) Tide->AddSwell(ESutureSwell::Hand, P->GetActorLocation() + FVector(Way(FMath::FRandRange(0.f, 360.f)) * 430.f, 0.f), FMath::FRandRange(0.f, 360.f), 1.25f);
				}
			}
		}
	}
	if (B->HasAuthority() && Tide && Do.Type == ESutureActionType::None)
	{
		if (bTurn) { bTurn = false; Behind = 0.f; B->Use("Ocea_10"); return; }
		if (Behind > 1.5f && Tide->Now() > NextStomp && Has("Ocea_9") && !Tide->Swells.ContainsByPredicate([](const FSutureSwell& S) { return S.Kind == ESutureSwell::Great; }))
		{
			NextStomp = Tide->Now() + 6.5f;
			Behind = 0.f;
			B->Use("Ocea_9");
			return;
		}
	}
	if (B->HasAuthority() && Tide)
	{
		// Who stays behind his legs hears his foot.
		bool bAny = false;
		for (const ASutureCharacter* P : PlayersNear(B->GetActorLocation(), 440.f)) bAny |= FVector::DotProduct((P->GetActorLocation() - B->GetActorLocation()).GetSafeNormal2D(), B->GetActorForwardVector()) < -0.1f;
		Behind = bAny ? Behind + Dt : FMath::Max(0.f, Behind - Dt * 0.7f);
	}
	Walk();
	// The cry of the scene is a long breath in, then the groan at the moment of the blow.
	if (Do.Type == ESutureActionType::Attack && Row && Do.Attack == "Ocea_10" && Do.Serial != Cried && B->GetActionElapsed() > Row->Windup - 1.75f)
	{
		Cried = Do.Serial;
		Lib::Sound(this, "Oceanus_Breath", B->GetActorLocation(), 1.f);
	}
	// Water runs from his beard and his arms, more of it while he rises.
	if (!B->IsAlive() || !Lib::CanShow(this) || (Rain -= Dt) > 0.f) return;
	const bool bRises = Do.Type == ESutureActionType::Taunt;
	Rain = bRises ? 0.05f : 0.16f;
	const FVector Chin = B->GetMesh()->GetSocketLocation("head") + B->GetActorForwardVector() * 45.f - FVector(0, 0, 45.f);
	const float Floor = B->GetActorLocation().Z - B->GetSimpleCollisionHalfHeight();
	Lib::Emit(this, { .Frame = Sp::Streak, .Count = bRises ? 9 : 2, .At = Chin, .Box = FVector(24, 24, 40), .Speed0 = 5.f, .Speed1 = 40.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 7.f, .Size1 = 5.f, .Gravity = 980.f, .Stretch = 0.035f, .Alpha = 0.55f, .Over = 0.1f, .Floor = Floor, .Color = Foamy });
	for (const TCHAR* Bone : { TEXT("lowerarm_l"), TEXT("lowerarm_r"), TEXT("pelvis") }) Lib::Emit(this, { .Frame = Sp::Streak, .Count = bRises ? 3 : 1, .At = B->GetMesh()->GetSocketLocation(Bone), .Box = FVector(30, 30, 20), .Speed1 = 25.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 6.f, .Size1 = 4.f, .Gravity = 980.f, .Stretch = 0.03f, .Alpha = 0.5f, .Over = 0.12f, .Floor = Floor, .Color = Foamy });
}

bool USutureBossOceanus::Has(FName Attack) const { return USutureData::Get(Boss())->Attack(Attack) != nullptr; }

float USutureBossOceanus::PauseScale() const { return bLong ? 1.9f : 1.f; }

void USutureBossOceanus::Walk()
{
	// Every step weighs: water jumps, the ground answers.
	ASutureEnemy* B = Boss();
	if (!B->IsAlive() || !Lib::CanShow(this)) return;
	const float Floor = B->GetActorLocation().Z - B->GetSimpleCollisionHalfHeight();
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector Foot = B->GetMesh()->GetSocketLocation(i ? TEXT("foot_l") : TEXT("foot_r"));
		const float H = Foot.Z - Floor;
		if (H > 40.f) bUp[i] = true;
		else if (bUp[i] && H < 30.f)
		{
			bUp[i] = false;
			const FVector At(Foot.X, Foot.Y, Floor);
			Splash(this, At, 46.f, 6, 330.f);
			Lib::Sound(this, "Oceanus_Step", At, 0.55f, FMath::FRandRange(0.9f, 1.08f));
			Lib::Shake(this, At, 0.14f, 1500.f);
		}
	}
}

const FBossShow* USutureBossOceanus::GetShow() const
{
	// The beard that drips, the knee that leaves the ground, then the whole colossus and his wreck against the sky.
	static const FBossShow S = { "Oceanus", NAME_None, 0.66f, "Oceanus_Rise", 1.8f, 1.4f, {
		{ 0.32f, FVector(0.95f, -0.32f, 0.22f), FVector(0.72f, -0.18f, 0.30f), 42, 38, 1.f, 1.f },
		{ 0.62f, FVector(1.05f, 0.85f, 0.10f), FVector(1.35f, 0.62f, 0.12f), 50, 52, 0.55f, 0.75f },
		{ 1.00f, FVector(1.60f, -0.25f, 0.06f), FVector(2.30f, 0.30f, 0.14f), 54, 58, 0.90f, 0.80f } } };
	return &S;
}

void USutureBossOceanus::EndPlay(const EEndPlayReason::Type Reason)
{
	// The fight ends or starts again: the water goes with him.
	if (Tide && Boss() && Boss()->HasAuthority()) Tide->Destroy();
	Tide = nullptr;
	Super::EndPlay(Reason);
}
