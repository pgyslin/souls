#include "SutureFx.h"
#include "SutureCharacter.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"

#define FXMESH(N) TEXT("/Game/FX/" N "." N)
#define ARMS(N) TEXT("/Game/Meshes/Weapons/" N "." N)
#define GHOST TEXT("/Game/FX/M_FxGhost.M_FxGhost")
#define WARP TEXT("/Game/FX/M_FxWarp.M_FxWarp")
#define VOIDMAT TEXT("/Game/FX/M_FxVoid.M_FxVoid")
#define CARD TEXT("/Game/FX/M_FxCard.M_FxCard")

namespace Sp = SutureSprite;
namespace Sg = SutureSigil;
using Lib = USutureFxLib;

namespace
{
	enum class EStyle : uint8 { None, Chev, Guer, Vole, Pist, Sorc, Cler, Guns, Tiss, Forg, Mois, Chro };

	/** Colours and main ground circle of a style. */
	struct FKit { FLinearColor Main; FLinearColor Core; FLinearColor Dust; int32 Sigil; };

	const FKit Kits[] = {
		{ FLinearColor(1.f, 0.75f, 0.4f), FLinearColor(1.f, 0.95f, 0.85f), FLinearColor(0.06f, 0.055f, 0.05f), Sg::Cracks },
		{ FLinearColor(1.f, 0.56f, 0.13f), FLinearColor(1.f, 0.93f, 0.70f), FLinearColor(0.10f, 0.08f, 0.05f), Sg::Anchor },
		{ FLinearColor(1.f, 0.23f, 0.03f), FLinearColor(1.f, 0.78f, 0.35f), FLinearColor(0.06f, 0.045f, 0.035f), Sg::Cracks },
		{ FLinearColor(0.30f, 1.f, 0.08f), FLinearColor(0.85f, 1.f, 0.60f), FLinearColor(0.035f, 0.015f, 0.06f), Sg::Shadow },
		{ FLinearColor(0.32f, 0.95f, 0.55f), FLinearColor(0.90f, 1.f, 0.85f), FLinearColor(0.07f, 0.08f, 0.06f), Sg::Wind },
		{ FLinearColor(0.16f, 0.42f, 1.f), FLinearColor(0.80f, 0.92f, 1.f), FLinearColor(0.02f, 0.03f, 0.08f), Sg::Stars },
		{ FLinearColor(1.f, 0.70f, 0.24f), FLinearColor(1.f, 0.97f, 0.86f), FLinearColor(0.10f, 0.09f, 0.07f), Sg::Sun },
		{ FLinearColor(1.f, 0.36f, 0.06f), FLinearColor(1.f, 0.86f, 0.55f), FLinearColor(0.07f, 0.065f, 0.06f), Sg::Wheel },
		{ FLinearColor(0.48f, 0.10f, 1.f), FLinearColor(1.f, 0.72f, 1.f), FLinearColor(0.03f, 0.01f, 0.06f), Sg::Rift },
		{ FLinearColor(1.f, 0.26f, 0.02f), FLinearColor(1.f, 0.85f, 0.40f), FLinearColor(0.12f, 0.12f, 0.12f), Sg::Wheel },
		{ FLinearColor(1.f, 0.02f, 0.05f), FLinearColor(1.f, 0.52f, 0.42f), FLinearColor(0.05f, 0.005f, 0.01f), Sg::Thorns },
		{ FLinearColor(0.05f, 0.85f, 0.72f), FLinearColor(0.80f, 1.f, 0.93f), FLinearColor(0.03f, 0.06f, 0.06f), Sg::Clock },
	};

	EStyle StyleOf(const FSutureAttackRow& Row)
	{
		static const TMap<FName, EStyle> All = {
			{ "Chev", EStyle::Chev }, { "Guer", EStyle::Guer }, { "Vole", EStyle::Vole }, { "Pist", EStyle::Pist }, { "Sorc", EStyle::Sorc }, { "Cler", EStyle::Cler },
			{ "Guns", EStyle::Guns }, { "Tiss", EStyle::Tiss }, { "Forg", EStyle::Forg }, { "Mois", EStyle::Mois }, { "Chro", EStyle::Chro }
		};
		const EStyle* S = All.Find(Row.Style);
		return S ? *S : EStyle::None;
	}

	/** Everything a recipe needs to know about one attack. */
	struct FCast
	{
		const UObject* World;
		const FSutureAttackRow& Row;
		EStyle Style;
		FKit Kit;
		/** L for the light chain, H for the heavy blow, A and B for the skills. */
		TCHAR Slot = 'L';
		int32 Step = 1;

		FCast(const UObject* InWorld, FName Id, const FSutureAttackRow& InRow) : World(InWorld), Row(InRow), Style(StyleOf(InRow)), Kit(Kits[int32(Style)])
		{
			const FString Name = Id.ToString();
			int32 Cut = 0;
			const bool bOwn = Style != EStyle::None && Name.StartsWith(InRow.Style.ToString() + TEXT("_"));
			if (bOwn && Name.FindLastChar('_', Cut) && Name.IsValidIndex(Cut + 1))
			{
				Slot = Name[Cut + 1];
				if (Name.IsValidIndex(Cut + 2)) Step = FCString::Atoi(&Name[Cut + 2]);
			}
			else
			{
				// Enemies borrow a style and keep their own colour.
				Kit.Main = InRow.Color;
				Kit.Core = FMath::Lerp(InRow.Color, FLinearColor::White, 0.7f);
				if (InRow.PoiseDamage >= 60.f) Slot = 'H';
			}
		}
	};

	/** The place of the caster and the plane of the cut. */
	struct FPose
	{
		FVector At, Feet, Fwd, Right, Hand, Tip;
		float Half, Reach;
		FRotator Swing;
		bool bThrust = false;

		FPose(ASutureCharacter* C, const FSutureAttackRow& Row)
		{
			Half = C->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			At = C->GetActorLocation();
			Feet = At - FVector(0, 0, Half - 6.f);
			Fwd = C->GetActorForwardVector();
			Right = C->GetActorRightVector();
			Reach = Row.Range + C->GetCapsuleComponent()->GetScaledCapsuleRadius();
			FVector Base;
			if (!ASutureTrail::Edge(C->WeaponMesh, Base, Tip)) { Base = At + Fwd * 50.f; Tip = At + Fwd * 90.f + FVector(0, 0, Half * 0.4f); }
			Hand = C->WeaponMesh->GetStaticMesh() ? C->WeaponMesh->GetComponentLocation() : Tip;
			const FVector V = C->BladeVelocity;
			const FVector Side = V - Fwd * FVector::DotProduct(V, Fwd);
			if (V.Size() > 200.f)
			{
				bThrust = Side.Size() < V.Size() * 0.55f;
				Swing = FRotationMatrix::MakeFromXY(Fwd, -Side.GetSafeNormal(UE_SMALL_NUMBER, Right)).Rotator();
			}
			else
			{
				const float Roll = (GetTypeHash(C->GetLocalAction().Attack) % 5) * 22.f - 44.f;
				Swing = FRotator(0.f, C->GetActorRotation().Yaw, Roll);
			}
		}
		/** Direction of the blade when it crosses the front. */
		FVector Along() const { return -FRotationMatrix(Swing).GetUnitAxis(EAxis::Y); }
		FVector Chest(float Forward = 0.f) const { return At + FVector(0, 0, Half * 0.25f) + Fwd * Forward; }
	};

	/** Curved blade of light in the plane of the cut. */
	void Crescent(const UObject* W, const FPose& P, const FKit& K, float Size, float Life, float Power, float Roll = 0.f, float Delay = 0.f, float Push = 0.f, float Tile = 2.f)
	{
		FRotator R = (P.Swing.Quaternion() * FRotator(0, 0, Roll).Quaternion()).Rotator();
		if (ASutureFxActor* Fx = ASutureFxActor::Make(W, P.Chest(), R))
		{
			const float S = P.Reach / 100.f * Size;
			Fx->Shape({ .Mesh = FXMESH("SM_Crescent"), .Move = FVector(Push, 0, 0), .Size0 = FVector(S * 0.86f), .Size1 = FVector(S * 1.08f), .Ease = 0.6f, .Delay = Delay, .Life = Life, .Out = 0.45f, .Sweep0 = 0.15f, .Sweep1 = 1.7f, .Tail = 0.95f, .Erode0 = 0.f, .Erode1 = 0.75f, .Power = Power, .Edge = 1.7f, .TileU = Tile, .Scroll = 1.2f, .Color = K.Main, .Core = K.Core });
		}
	}

	/** Particles thrown along the cut. */
	void Spray(const UObject* W, const FPose& P, FSutureEmit E, float Arc = 75.f)
	{
		const FMatrix M = FRotationMatrix(P.Swing);
		const FVector X = M.GetUnitAxis(EAxis::X), Y = -M.GetUnitAxis(EAxis::Y);
		const int32 Total = E.Count;
		const float Over = E.Over;
		E.Count = 1;
		for (int32 i = 0; i < Total; ++i)
		{
			const float T = (i + FMath::FRand()) / Total;
			const float A = FMath::DegreesToRadians(FMath::Lerp(-Arc, Arc, T));
			const FVector Out = X * FMath::Cos(A) + Y * FMath::Sin(A);
			const FVector Tangent = Y * FMath::Cos(A) - X * FMath::Sin(A);
			E.At = P.Chest() + Out * P.Reach * FMath::FRandRange(0.65f, 1.f);
			E.Dir = Tangent * 0.8f + Out * 0.6f;
			E.Cone = 22.f;
			E.Delay = T * 0.09f;
			E.Over = Over;
			Lib::Emit(W, E);
		}
	}

	void Light(const UObject* W, const FVector& At, const FLinearColor& C, float Power, float Radius, float Life)
	{
		if (ASutureFxActor* Fx = ASutureFxActor::Make(W, At)) Fx->Glow(C, Power, Radius, Life);
	}

	/** Flash and flying sparks shared by most blows. */
	void Sparks(const UObject* W, const FVector& At, const FVector& Dir, const FLinearColor& C, int32 Count, float Speed, float Cone = 60.f)
	{
		Lib::Emit(W, { .Frame = Sp::Streak, .Count = Count, .At = At, .Dir = Dir, .Cone = Cone, .Speed0 = Speed * 0.25f, .Speed1 = Speed, .Life0 = 0.2f, .Life1 = 0.55f, .Size0 = 11.f, .Size1 = 2.f, .Gravity = 900.f, .Drag = 1.2f, .Stretch = 0.035f, .Color = C });
	}

	void Dust(const UObject* W, const FVector& Low, const FLinearColor& C, float Radius, int32 Count, float Alpha = 0.5f)
	{
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = Count, .At = Low + FVector(0, 0, 22), .Circle = Radius * 0.35f, .Speed0 = Radius * 0.4f, .Speed1 = Radius * 1.4f, .Up = 70.f, .Life0 = 0.6f, .Life1 = 1.5f, .Size0 = 60.f + Radius * 0.15f, .Size1 = 130.f + Radius * 0.35f, .Drag = 2.6f, .Spin = 35.f, .Alpha = Alpha, .Color = C, .bSmoke = true });
	}

	void Debris(const UObject* W, const FVector& Low, float Radius, int32 Count, float Speed)
	{
		Lib::Emit(W, { .Frame = Sp::Rock, .Count = Count, .At = Low + FVector(0, 0, 8), .Box = FVector(Radius * 0.4f, Radius * 0.4f, 0), .Dir = FVector::UpVector, .Cone = 48.f, .Speed0 = Speed * 0.35f, .Speed1 = Speed, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 17.f, .Size1 = 8.f, .Gravity = 1500.f, .Spin = 540.f, .Floor = float(Low.Z + 4.f), .Color = FLinearColor(0.10f, 0.085f, 0.07f), .bSmoke = true });
	}

	/** Rocks that burst out of the ground, wait, then sink. */
	void Spikes(ASutureFxActor* Fx, float Radius, int32 Count, float Size, float Lean, float Delay = 0.f, float Life = 1.5f)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float Yaw = i * 360.f / Count + FMath::FRandRange(-14.f, 14.f);
			const FVector Dir = FRotator(0, Yaw, 0).Vector();
			const float S = Size * FMath::FRandRange(0.7f, 1.25f);
			FVector Low = Lib::Ground(Fx, Fx->World(Dir * Radius) + FVector(0, 0, 80));
			Low = Fx->GetActorTransform().InverseTransformPosition(Low);
			const FRotator R = (FRotator(0, Yaw, 0).Quaternion() * FRotator(-Lean, 0, 0).Quaternion() * FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Quaternion()).Rotator();
			Fx->Shape({ .Mesh = FXMESH("SM_Spike"), .At = Low - FVector(0, 0, 120.f * S), .Rot = R, .Move = FVector(0, 0, 120.f * S / 0.09f), .Size0 = FVector(S), .Size1 = FVector(S), .Delay = Delay, .Life = 0.09f, .bSolid = true });
			Fx->Shape({ .Mesh = FXMESH("SM_Spike"), .At = Low, .Rot = R, .Size0 = FVector(S), .Size1 = FVector(S), .Delay = Delay + 0.09f, .Life = Life * 0.6f, .bSolid = true });
			Fx->Shape({ .Mesh = FXMESH("SM_Spike"), .At = Low, .Rot = R, .Move = FVector(0, 0, -170.f * S / (Life * 0.4f)), .Size0 = FVector(S), .Size1 = FVector(S * 0.9f), .Delay = Delay + 0.09f + Life * 0.6f, .Life = Life * 0.4f, .bSolid = true });
		}
	}

	/** Column of light coming from the sky. */
	void Pillar(ASutureFxActor* Fx, const FKit& K, float Radius, float Height, float Life, float Power, float Delay = 0.f, const FVector& At = FVector::ZeroVector)
	{
		const float R = Radius / 100.f, H = Height / 100.f;
		Fx->Shape({ .Mesh = FXMESH("SM_Pillar"), .At = At, .Turn = FRotator(0, 60, 0), .Size0 = FVector(R * 0.25f, R * 0.25f, H), .Size1 = FVector(R, R, H), .Ease = 0.35f, .Delay = Delay, .Life = Life, .Out = 0.35f, .Erode1 = 0.7f, .Power = Power, .Edge = 0.7f, .TileU = 5.f, .TileV = 0.7f, .Scroll = 1.4f, .Color = K.Main, .Core = K.Core });
		Fx->Shape({ .Mesh = FXMESH("SM_Pillar"), .At = At, .Turn = FRotator(0, -80, 0), .Size0 = FVector(R * 0.5f, R * 0.5f, H), .Size1 = FVector(R * 0.18f, R * 0.18f, H), .Ease = 0.6f, .Delay = Delay, .Life = Life * 0.8f, .Out = 0.4f, .Erode1 = 0.4f, .Power = Power * 1.3f, .Edge = 0.35f, .TileU = 3.f, .TileV = 0.5f, .Scroll = 2.f, .Color = FMath::Lerp(K.Main, K.Core, 0.45f), .Core = K.Core });
	}

	void Ring(ASutureFxActor* Fx, const FKit& K, float Radius, float Life, float Power, float Delay = 0.f, const FVector& At = FVector(0, 0, 14), const FRotator& Rot = FRotator::ZeroRotator)
	{
		const float R = Radius / 100.f;
		Fx->Shape({ .At = At, .Rot = Rot, .Size0 = FVector(R * 0.12f, R * 0.12f, 1.f), .Size1 = FVector(R * 1.1f, R * 1.1f, 1.f), .Ease = 0.42f, .Delay = Delay, .Life = Life, .Out = 0.35f, .Erode1 = 0.85f, .Power = Power, .Edge = 2.2f, .TileU = 7.f, .Color = K.Main, .Core = K.Core });
	}

	void Warp(ASutureFxActor* Fx, float Radius, float Life, const FVector& At = FVector::ZeroVector, float Delay = 0.f)
	{
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = WARP, .At = At, .Size0 = FVector(Radius * 0.002f), .Size1 = FVector(Radius * 0.01f), .Ease = 0.5f, .Delay = Delay, .Life = Life });
	}

	/** A floating magic circle, upright in front of Rot. */
	void Card(ASutureFxActor* Fx, const FKit& K, int32 Frame, float Radius, float Life, const FVector& At, float Turn, float Power = 4.f, float Delay = 0.f, const FRotator& Rot = FRotator::ZeroRotator)
	{
		Fx->Shape({ .Mesh = FXMESH("SM_Quad"), .Material = CARD, .At = At, .Rot = Rot, .Turn = FRotator(0, 0, Turn), .Size0 = FVector(1.f, -Radius * 0.012f, Radius * 0.012f), .Size1 = FVector(1.f, -Radius * 0.02f, Radius * 0.02f), .Ease = 0.4f, .Delay = Delay, .Life = Life, .In = 0.2f, .Out = 0.55f, .Erode1 = 0.7f, .Power = Power, .Frame = Frame, .Color = K.Main, .Core = K.Core });
	}

	/** Weapon of light, many times its size. */
	FSutureShape Giant(const FKit& K, const TCHAR* Mesh, float Size, float Life)
	{
		return { .Mesh = Mesh, .Material = GHOST, .Size0 = FVector(Size), .Size1 = FVector(Size), .Ease = 1.f, .Life = Life, .In = 0.15f, .Out = 0.5f, .Erode1 = 0.9f, .Power = 3.4f, .Edge = 1.2f, .Color = K.Main, .Core = K.Core };
	}

	/** A weapon of light falls from the sky and stays planted for a moment. */
	void Planted(ASutureFxActor* Fx, const FKit& K, const TCHAR* Mesh, float Size, float Length, float Fall, float Stay, float Delay = 0.f, float Yaw = 0.f)
	{
		const FRotator Down = (FRotator(0, Yaw, 0).Quaternion() * FRotator(0, 0, 180).Quaternion()).Rotator();
		const float Top = Length * Size;
		FSutureShape S = Giant(K, Mesh, Size, Fall);
		S.Delay = Delay; S.Rot = Down; S.At = FVector(0, 0, Top + 900.f); S.Move = FVector(0, 0, -900.f / Fall); S.Out = 1.f; S.Erode1 = 0.f;
		Fx->Shape(S);
		S.Delay = Delay + Fall; S.Life = Stay; S.At = FVector(0, 0, Top * 0.88f); S.Move = FVector::ZeroVector; S.In = 0.f; S.Out = 0.4f; S.Erode1 = 1.f; S.Power = 5.f;
		Fx->Shape(S);
	}

	void Bolts(const UObject* W, const FVector& At, float Radius, int32 Count, const FLinearColor& C, float Life = 0.16f)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			FVector D = FMath::VRand();
			D.Z = FMath::Abs(D.Z) * 0.8f;
			Lib::Beam(W, At, At + D * Radius * FMath::FRandRange(0.6f, 1.f), C, 2.2f, Life, Radius * 0.12f, i * 0.035f);
		}
	}

	void Flames(const UObject* W, const FVector& At, const FVector& Box, int32 Count, float Size, float Up, const FKit& K, float Over = 0.15f, const FVector& Dir = FVector::ZeroVector, float Speed = 90.f)
	{
		Lib::Emit(W, { .Frame = Sp::Flame, .Count = Count, .At = At, .Box = Box, .Dir = Dir, .Cone = 16.f, .Speed0 = Speed * 0.4f, .Speed1 = Speed, .Up = Up, .Life0 = 0.25f, .Life1 = 0.6f, .Size0 = Size, .Size1 = Size * 0.35f, .Drag = 1.8f, .Spin = 40.f, .Alpha = 0.8f, .Over = Over, .Color = FMath::Lerp(K.Main, K.Core, 0.3f), .End = K.Main * 0.6f });
	}

	void Rising(const UObject* W, int32 Frame, const FVector& Low, float Radius, int32 Count, float Up, float Size, const FLinearColor& C, float Over, float Life = 1.2f)
	{
		Lib::Emit(W, { .Frame = Frame, .Count = Count, .At = Low + FVector(0, 0, 15), .Box = FVector(Radius * 0.7f, Radius * 0.7f, 10.f), .Up = Up, .Life0 = Life * 0.6f, .Life1 = Life, .Size0 = Size, .Size1 = Size * 0.2f, .Drag = 0.5f, .Spin = 90.f, .Over = Over, .Color = C });
	}

	// --- Light chain, heavy blow and close skills ------------------------------------

	void Melee(ASutureCharacter* C, const FCast& Q)
	{
		const UObject* W = Q.World;
		const FPose P(C, Q.Row);
		const FKit& K = Q.Kit;
		const bool bHeavy = Q.Slot == 'H';
		const bool bSkill = Q.Slot == 'A' || Q.Slot == 'B';
		const bool bLast = Q.Slot == 'L' && Q.Step == 3;
		const float Force = bHeavy || bSkill ? 1.f : bLast ? 0.6f : 0.3f;
		const FVector Front = P.Feet + P.Fwd * P.Reach * 0.7f;
		ASutureFxActor* Fx = ASutureFxActor::Make(W, P.Feet, C->GetActorRotation());
		if (!Fx) return;
		const FVector Mid(0, 0, P.Half * 1.2f);
		Lib::Shake(W, P.At, 0.15f + Force * 0.45f, 900.f);

		// A thrust draws a spear of light instead of a cut.
		if (P.bThrust && Q.Style == EStyle::None)
		{
			// A common enemy only leaves a thin streak: the bright spear belongs to the players.
			const float L = P.Reach / 100.f;
			Fx->Shape({ .Mesh = FXMESH("SM_Cone"), .At = Mid + FVector(P.Reach * 1.1f, 0, 0), .Rot = FRotator(0, 180, 0), .Size0 = FVector(L * 0.4f, 0.08f, 0.08f), .Size1 = FVector(L * 0.9f, 0.14f, 0.14f), .Ease = 0.35f, .Life = 0.18f, .Out = 0.3f, .Power = 1.4f, .Edge = 0.9f, .TileU = 4.f, .Scroll = 2.5f, .Color = K.Main, .Core = K.Main });
			Sparks(W, P.Chest(P.Reach * 0.8f), P.Fwd, K.Main, 8, 900.f, 9.f);
		}
		else if (P.bThrust && Q.Slot != 'A')
		{
			const float L = P.Reach / 100.f;
			Fx->Shape({ .Mesh = FXMESH("SM_Cone"), .At = Mid + FVector(P.Reach * 1.25f, 0, 0), .Rot = FRotator(0, 180, 0), .Size0 = FVector(L * 0.5f, 0.25f, 0.25f), .Size1 = FVector(L * 1.25f, 0.5f, 0.5f), .Ease = 0.35f, .Life = 0.26f, .Out = 0.3f, .Power = 5.f, .Edge = 0.9f, .TileU = 4.f, .Scroll = 2.5f, .Color = K.Main, .Core = K.Core });
			Ring(Fx, K, 70.f + 60.f * Force, 0.28f, 6.f, 0.f, Mid + FVector(P.Reach * 0.6f, 0, 0), FRotator(90, 0, 0));
			Ring(Fx, K, 45.f + 40.f * Force, 0.28f, 6.f, 0.05f, Mid + FVector(P.Reach * 0.95f, 0, 0), FRotator(90, 0, 0));
			Sparks(W, P.Chest(P.Reach * 0.8f), P.Fwd, K.Main, 26, 1500.f, 14.f);
			Lib::Emit(W, { .Frame = Sp::Star, .Count = 1, .At = P.Chest(P.Reach), .Life0 = 0.14f, .Life1 = 0.15f, .Size0 = 210.f, .Size1 = 50.f, .Color = K.Main });
		}
		Fx->Glow(K.Main, 14.f + 40.f * Force, 500.f + 500.f * Force, 0.3f);

		switch (Q.Style)
		{
		case EStyle::Chev:
			if (Q.Slot == 'A')
			{
				// A shield of light twice the size of a man runs ahead of the knight.
				FSutureShape S = Giant(K, ARMS("SM_KiteShield"), 2.6f, 0.45f);
				S.At = Mid + FVector(50, 0, 0); S.Rot = FRotator(0, -90, 0); S.Move = FVector(520, 0, 0);
				Fx->Shape(S);
				Warp(Fx, 260.f, 0.35f, Mid + FVector(110, 0, 0));
				Ring(Fx, K, 230.f, 0.4f, 8.f, 0.f, Mid + FVector(110, 0, 0), FRotator(90, 0, 0));
				Ring(Fx, K, 150.f, 0.4f, 8.f, 0.08f, Mid + FVector(190, 0, 0), FRotator(90, 0, 0));
				Card(Fx, K, Sg::Anchor, 95.f, 0.5f, Mid + FVector(90, 0, 0), 40.f, 4.f);
				Sparks(W, P.Chest(110.f), P.Fwd, K.Main, 60, 1500.f, 55.f);
				Dust(W, P.Feet, K.Dust, 160.f, 8);
				break;
			}
			if (!P.bThrust) Crescent(W, P, K, 1.f, 0.28f, 4.5f);
			if (bHeavy || bLast) Crescent(W, P, K, 1.25f, 0.36f, 3.f, 0.f, 0.05f, 180.f);
			Spray(W, P, { .Frame = Sp::Star, .Count = bHeavy ? 22 : 10, .Speed0 = 60.f, .Speed1 = 320.f, .Life0 = 0.25f, .Life1 = 0.6f, .Size0 = 26.f, .Size1 = 2.f, .Drag = 3.f, .Color = K.Main });
			if (bHeavy)
			{
				ASutureFxActor* G = ASutureFxActor::Make(W, Lib::Ground(W, Front), C->GetActorRotation());
				if (!G) break;
				Planted(G, K, ARMS("SM_Longsword"), 3.4f, 98.f, 0.07f, 0.75f);
				G->Mark({ .Frame = Sg::Anchor, .Radius = 190.f, .Life = 1.1f, .Reveal = 0.15f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
				Ring(G, K, 260.f, 0.45f, 7.f, 0.07f);
				Pillar(G, K, 70.f, 700.f, 0.4f, 3.f, 0.05f);
				Rising(W, Sp::Feather, Front, 160.f, 14, 160.f, 20.f, K.Core, 0.2f);
				Debris(W, Front, 120.f, 10, 620.f);
			}
			break;

		case EStyle::Guer:
			if (Q.Slot == 'A')
			{
				// Whirlwind of embers that climbs around the warrior.
				for (int32 i = 0; i < 3; ++i)
				{
					Fx->Shape({ .Mesh = FXMESH("SM_Helix"), .Rot = FRotator(0, i * 120.f, 0), .Turn = FRotator(0, -760, 0), .Size0 = FVector(1.3f, 1.3f, 1.4f), .Size1 = FVector(P.Reach / 95.f, P.Reach / 95.f, 3.4f), .Ease = 0.8f, .Delay = i * 0.05f, .Life = 0.75f, .Out = 0.5f, .Sweep0 = 0.f, .Sweep1 = 1.9f, .Tail = 1.f, .Power = 6.f, .Edge = 1.f, .TileU = 5.f, .Scroll = 1.6f, .Color = K.Main, .Core = K.Core });
					FPose R = P;
					R.Swing = FRotator(FMath::FRandRange(-8.f, 8.f), C->GetActorRotation().Yaw + i * 120.f, FMath::FRandRange(-10.f, 10.f));
					Crescent(W, R, K, 1.05f, 0.34f, 5.f, 0.f, i * 0.09f, 0.f, 4.f);
				}
				Fx->Mark({ .Frame = Sg::Wind, .Radius = P.Reach, .Life = 1.1f, .Reveal = 0.15f, .Turn = -260.f, .Power = 5.f, .Dark = 0.5f, .Color = K.Main, .Core = K.Core });
				Lib::Emit(W, { .Frame = Sp::Flame, .Count = 60, .At = P.Feet + FVector(0, 0, 40), .Circle = P.Reach * 0.55f, .Dir = FVector::UpVector, .Cone = 70.f, .Speed0 = 100.f, .Speed1 = 420.f, .Up = 260.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 70.f, .Size1 = 20.f, .Drag = 1.6f, .Alpha = 0.8f, .Over = 0.35f, .Color = K.Core, .End = K.Main * 0.5f });
				Dust(W, P.Feet, K.Dust, P.Reach, 14);
				Debris(W, P.Feet, P.Reach, 18, 700.f);
				Lib::Shake(W, P.At, 0.7f, 1200.f);
				break;
			}
			Crescent(W, P, K, 1.02f, 0.34f, 5.5f, 0.f, 0.f, 0.f, 4.f);
			Crescent(W, P, K, 0.8f, 0.30f, 3.f, 8.f, 0.03f, 0.f, 6.f);
			Spray(W, P, { .Frame = Sp::Flame, .Count = bHeavy ? 34 : 18, .Speed0 = 60.f, .Speed1 = 360.f, .Up = 90.f, .Life0 = 0.25f, .Life1 = 0.6f, .Size0 = 58.f, .Size1 = 14.f, .Drag = 2.4f, .Alpha = 0.75f, .Color = K.Core, .End = K.Main * 0.5f });
			Spray(W, P, { .Frame = Sp::Streak, .Count = 26, .Speed0 = 200.f, .Speed1 = 900.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 9.f, .Size1 = 2.f, .Gravity = 800.f, .Stretch = 0.03f, .Color = K.Main });
			if (bHeavy || bLast)
			{
				ASutureFxActor* G = ASutureFxActor::Make(W, Lib::Ground(W, Front), C->GetActorRotation());
				if (!G) break;
				const float R = bHeavy ? 260.f : 160.f;
				G->Mark({ .Frame = Sg::Cracks, .Radius = R, .Life = 2.6f, .Reveal = 0.05f, .Out = 0.3f, .Power = 7.f, .Dark = 1.f, .Color = K.Main, .Core = K.Core });
				Ring(G, K, R * 1.2f, 0.4f, 6.f);
				// A row of rocks runs away from the blow.
				for (int32 i = 0; i < (bHeavy ? 4 : 2); ++i)
				{
					if (ASutureFxActor* L = ASutureFxActor::Make(W, Front + P.Fwd * (40.f + i * 95.f), C->GetActorRotation())) Spikes(L, 30.f + i * 12.f, 2, 0.75f + i * 0.22f, 22.f, i * 0.06f, 1.3f);
				}
				Debris(W, Front, R * 0.7f, bHeavy ? 26 : 12, 900.f);
				Dust(W, Front, K.Dust, R, bHeavy ? 14 : 7, 0.6f);
				Lib::Shake(W, P.At, bHeavy ? 0.9f : 0.5f, 1300.f);
			}
			break;

		case EStyle::Vole:
		{
			FKit Dark = K;
			Dark.Main = FLinearColor(0.30f, 0.06f, 0.75f);
			if (!P.bThrust)
			{
				Crescent(W, P, K, 0.95f, 0.2f, 5.f);
				Crescent(W, P, Dark, 1.08f, 0.24f, 4.f, bLast ? 90.f : 38.f, 0.04f);
			}
			if (bHeavy)
			{
				// Two crossed wounds stay in the air.
				for (int32 i = -1; i <= 1; i += 2) Lib::Beam(W, P.Chest(P.Reach) + (P.Right * i + FVector::UpVector) * 95.f, P.Chest(P.Reach) - (P.Right * i + FVector::UpVector) * 95.f, i < 0 ? K.Main : Dark.Main, 5.f, 0.34f, 0.f, 0.04f);
				Lib::Emit(W, { .Frame = Sp::Splat, .Count = 12, .At = P.Chest(P.Reach), .Dir = P.Fwd, .Cone = 40.f, .Speed0 = 100.f, .Speed1 = 520.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 34.f, .Size1 = 14.f, .Gravity = 700.f, .Color = K.Main * 0.8f });
			}
			if (bHeavy || bLast) ASutureGhost::Leave(C, Dark.Main, K.Main, 0.4f, -P.Fwd * 60.f);
			Spray(W, P, { .Frame = Sp::Splat, .Count = 8, .Speed0 = 60.f, .Speed1 = 320.f, .Life0 = 0.25f, .Life1 = 0.55f, .Size0 = 18.f, .Size1 = 6.f, .Gravity = 600.f, .Color = K.Main });
			Spray(W, P, { .Frame = Sp::SmokeA, .Count = 7, .Speed0 = 30.f, .Speed1 = 130.f, .Life0 = 0.35f, .Life1 = 0.7f, .Size0 = 40.f, .Size1 = 90.f, .Drag = 3.f, .Spin = 60.f, .Alpha = 0.55f, .Color = K.Dust, .bSmoke = true });
			break;
		}

		case EStyle::Cler:
			Crescent(W, P, K, 1.f, 0.32f, 4.5f, 0.f, 0.f, 0.f, 1.5f);
			Spray(W, P, { .Frame = Sp::Feather, .Count = 9, .Speed0 = 40.f, .Speed1 = 220.f, .Up = 60.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 24.f, .Size1 = 10.f, .Gravity = 60.f, .Drag = 2.4f, .Spin = 160.f, .Color = K.Core });
			if (ASutureFxActor* G = ASutureFxActor::Make(W, Lib::Ground(W, Front), C->GetActorRotation()))
			{
				if (!bHeavy) G->Mark({ .Frame = Sg::Sun, .Radius = bLast ? 170.f : 105.f, .Life = 0.7f, .Reveal = 0.12f, .Turn = 35.f, .Power = 4.f, .Color = K.Main, .Core = K.Core });
				if (bLast) Pillar(G, K, 60.f, 620.f, 0.4f, 3.5f);
				if (bHeavy)
				{
					G->Mark({ .Frame = Sg::Sun, .Radius = 260.f, .Life = 1.3f, .Reveal = 0.12f, .Turn = 45.f, .Power = 6.f, .Color = K.Main, .Core = K.Core });
					Pillar(G, K, 130.f, 1400.f, 0.6f, 4.5f);
					Ring(G, K, 300.f, 0.5f, 7.f);
					Warp(G, 260.f, 0.35f);
					FSutureShape S = Giant(K, ARMS("SM_Mace"), 5.f, 0.5f);
					S.Rot = FRotator(0, 0, 180); S.At = FVector(0, 0, 330.f); S.In = 0.f; S.Out = 0.15f;
					G->Shape(S);
					Debris(W, Front, 150.f, 16, 760.f);
					Rising(W, Sp::Glow, Front, 220.f, 40, 420.f, 15.f, K.Main, 0.35f);
					Lib::Shake(W, P.At, 0.9f, 1300.f);
				}
			}
			break;

		case EStyle::Forg:
		{
			const FVector Fist = P.Chest(P.Reach * 0.55f);
			Fx->Shape({ .Mesh = FXMESH("SM_Cone"), .At = Mid + FVector(35, 0, 0), .Size0 = FVector(0.6f, 0.4f, 0.4f), .Size1 = FVector(P.Reach / 62.f, 1.5f + Force, 1.5f + Force), .Ease = 0.4f, .Life = 0.3f, .Out = 0.3f, .Erode0 = 0.05f, .Erode1 = 0.9f, .Power = 7.f, .Edge = 0.8f, .TileU = 4.f, .TileV = 1.2f, .Scroll = 2.4f, .Color = K.Main, .Core = K.Core });
			Flames(W, Fist, FVector(20), 18 + int32(26 * Force), 62.f, 60.f, K, 0.06f, P.Fwd, 700.f);
			Sparks(W, Fist, P.Fwd, K.Main, 24 + int32(30 * Force), 1300.f, 35.f);
			// Steam leaves the valves on both sides.
			for (int32 i = -1; i <= 1; i += 2) Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 5, .At = P.Chest(-10.f) + P.Right * i * 30.f, .Dir = P.Right * i - P.Fwd * 0.7f + FVector(0, 0, 0.35f), .Cone = 14.f, .Speed0 = 220.f, .Speed1 = 520.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 26.f, .Size1 = 120.f, .Drag = 3.f, .Spin = 50.f, .Alpha = 0.35f, .Color = FLinearColor(0.22f, 0.21f, 0.20f), .bSmoke = true });
			Ring(Fx, K, 90.f + 130.f * Force, 0.32f, 7.f, 0.f, Mid + FVector(P.Reach * 0.5f, 0, 0), FRotator(90, 0, 0));
			if (bHeavy)
			{
				FSutureShape S = Giant(K, ARMS("SM_Gauntlet"), 5.5f, 0.42f);
				S.At = Mid + FVector(40, 0, 0); S.Move = FVector(900, 0, 0); S.In = 0.05f; S.Power = 5.f;
				Fx->Shape(S);
				Warp(Fx, 320.f, 0.35f, Mid + FVector(150, 0, 0));
				Lib::Shake(W, P.At, 1.f, 1300.f);
			}
			if (bLast)
			{
				if (ASutureFxActor* G = ASutureFxActor::Make(W, Lib::Ground(W, Front)))
				{
					G->Mark({ .Frame = Sg::Cracks, .Radius = 190.f, .Life = 2.2f, .Reveal = 0.05f, .Out = 0.35f, .Power = 7.f, .Dark = 1.f, .Color = K.Main, .Core = K.Core });
					Ring(G, K, 230.f, 0.4f, 6.f);
				}
				Debris(W, Front, 100.f, 12, 700.f);
				Dust(W, Front, K.Dust, 180.f, 8);
			}
			break;
		}

		case EStyle::Mois:
			if (Q.Slot == 'A')
			{
				// A scythe of blood taller than a house crosses the field.
				FSutureShape S = Giant(K, ARMS("SM_Scythe"), 2.9f, 0.42f);
				S.At = Mid; S.Rot = FRotator(-82, 95, 0); S.In = 0.f; S.Power = 5.f; S.Ease = 0.7f;
				Fx->Shape(S);
				Crescent(W, P, K, 1.15f, 0.42f, 7.f, 0.f, 0.f, 120.f, 3.f);
				Crescent(W, P, K, 0.85f, 0.36f, 4.f, -10.f, 0.05f, 60.f, 5.f);
				Lib::Emit(W, { .Frame = Sp::Skull, .Count = 12, .At = P.Chest(P.Reach * 0.9f), .Box = FVector(140, 140, 40), .Up = 160.f, .Life0 = 0.6f, .Life1 = 1.f, .Size0 = 46.f, .Size1 = 12.f, .Drag = 1.5f, .Over = 0.15f, .Pull = 1800.f, .PullAt = P.Chest(), .Color = K.Main });
				Lib::Shake(W, P.At, 0.6f, 1000.f);
			}
			else if (bHeavy || bLast)
			{
				for (int32 i = 0; i < (bHeavy ? 3 : 2); ++i)
				{
					FPose R = P;
					R.Swing = FRotator(0, C->GetActorRotation().Yaw + i * 150.f, i * 9.f - 9.f);
					Crescent(W, R, K, 1.05f + i * 0.05f, 0.4f, 6.f, 0.f, i * 0.07f, 0.f, 3.f);
				}
				Fx->Mark({ .Frame = Sg::Thorns, .Radius = P.Reach, .Life = 1.2f, .Reveal = 0.15f, .Turn = -120.f, .Power = 5.f, .Dark = 0.4f, .Color = K.Main, .Core = K.Core });
				Lib::Emit(W, { .Frame = Sp::Splat, .Count = 34, .At = P.Chest(), .Circle = P.Reach * 0.7f, .Speed0 = 100.f, .Speed1 = 520.f, .Up = 180.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 30.f, .Size1 = 10.f, .Gravity = 900.f, .Floor = float(P.Feet.Z), .Color = K.Main * 0.7f });
			}
			else
			{
				Crescent(W, P, K, 1.f, 0.34f, 5.5f, 0.f, 0.f, 0.f, 3.f);
				Crescent(W, P, K, 0.78f, 0.3f, 3.f, -7.f, 0.04f, 0.f, 5.f);
			}
			Spray(W, P, { .Frame = Sp::Splat, .Count = 14, .Speed0 = 80.f, .Speed1 = 420.f, .Up = 60.f, .Life0 = 0.3f, .Life1 = 0.75f, .Size0 = 24.f, .Size1 = 8.f, .Gravity = 900.f, .Color = K.Main * 0.75f });
			Spray(W, P, { .Frame = Sp::SmokeA, .Count = 6, .Speed0 = 30.f, .Speed1 = 120.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 50.f, .Size1 = 110.f, .Drag = 3.f, .Spin = 50.f, .Alpha = 0.5f, .Color = K.Dust, .bSmoke = true });
			break;

		case EStyle::Tiss:
			if (!P.bThrust)
			{
				Crescent(W, P, K, 1.f, 0.26f, 5.5f, 0.f, 0.f, 0.f, 3.f);
				// The cut stays open for an instant, slightly shifted.
				Crescent(W, P, K, 1.12f, 0.42f, 2.4f, 5.f, 0.10f, 0.f, 6.f);
			}
			Warp(Fx, P.Reach * 0.8f, 0.3f, Mid + FVector(P.Reach * 0.5f, 0, 0));
			Spray(W, P, { .Frame = Sp::Glass, .Count = 16 + int32(20 * Force), .Speed0 = 40.f, .Speed1 = 380.f, .Life0 = 0.35f, .Life1 = 0.9f, .Size0 = 26.f, .Size1 = 4.f, .Drag = 3.f, .Spin = 300.f, .Color = K.Main });
			break;

		case EStyle::Chro:
		{
			// Every cut comes back a moment later, as an echo.
			Crescent(W, P, K, 1.f, 0.28f, 5.f);
			FKit Echo = K;
			Echo.Main = K.Main * 0.6f;
			Crescent(W, P, Echo, 1.f, 0.3f, 3.2f, 0.f, 0.12f);
			Crescent(W, P, Echo, 1.f, 0.32f, 2.f, 0.f, 0.24f);
			ASutureGhost::Leave(C, K.Main, K.Core, 0.42f, FVector::ZeroVector);
			Card(Fx, K, Sg::Clock, bHeavy ? 130.f : 62.f, 0.45f, Mid + FVector(P.Reach * 0.55f, 0, 0), bHeavy ? -180.f : -90.f, 2.6f);
			Spray(W, P, { .Frame = Sp::Hand, .Count = 7, .Speed0 = 30.f, .Speed1 = 180.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 34.f, .Size1 = 10.f, .Drag = 3.f, .Spin = 420.f, .Color = K.Main });
			if (bHeavy)
			{
				if (ASutureFxActor* G = ASutureFxActor::Make(W, Lib::Ground(W, Front), C->GetActorRotation()))
				{
					G->Mark({ .Frame = Sg::Clock, .Radius = 240.f, .Life = 1.4f, .Reveal = 0.12f, .Turn = -150.f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
					Ring(G, K, 280.f, 0.4f, 6.f);
					Ring(G, K, 280.f, 0.4f, 4.f, 0.14f);
					Ring(G, K, 280.f, 0.4f, 2.5f, 0.28f);
				}
				Lib::Shake(W, P.At, 0.7f, 1000.f);
			}
			break;
		}

		default:
			if (!P.bThrust) Crescent(W, P, K, 1.f, 0.24f + 0.1f * Force, 2.2f + 2.5f * Force);
			if (bHeavy)
			{
				Dust(W, Front, K.Dust, 170.f, 7);
				Debris(W, Front, 90.f, 8, 560.f);
			}
			break;
		}
	}

	// --- Departure of spells and shots -------------------------------------------------

	void Release(ASutureCharacter* C, const FCast& Q)
	{
		const UObject* W = Q.World;
		const FPose P(C, Q.Row);
		const FKit& K = Q.Kit;
		const FVector Muzzle = P.At + P.Fwd * 95.f + FVector(0, 0, P.Half * 0.42f);
		ASutureFxActor* Fx = ASutureFxActor::Make(W, Muzzle, C->GetActorRotation());
		if (!Fx) return;
		const FRotator Up(90, 0, 0);
		const bool bBig = Q.Slot != 'L';
		switch (Q.Style)
		{
		case EStyle::Pist:
			if (Q.Slot == 'B')
			{
				// The volley climbs to the clouds.
				for (int32 i = 0; i < 7; ++i) Lib::Beam(W, Muzzle, Muzzle + FVector(P.Fwd * 260.f + FVector(0, 0, 1500.f)) + FMath::VRand() * 260.f, FLinearColor(1.f, 0.7f, 0.25f), 3.f, 0.4f, 0.f, i * 0.03f);
				Card(Fx, K, Sg::Wind, 90.f, 0.6f, FVector(-20, 0, 60), 120.f, 4.f, 0.f, FRotator(60, 0, 0));
			}
			for (int32 i = 0; i < (bBig ? 4 : 2); ++i) Ring(Fx, K, 55.f + i * 26.f + (bBig ? 40.f : 0.f), 0.32f, 4.5f, i * 0.035f, FVector(i * 95.f, 0, 0), Up);
			Lib::Emit(W, { .Frame = Sp::Leaf, .Count = bBig ? 26 : 10, .At = Muzzle, .Dir = P.Fwd, .Cone = 40.f, .Speed0 = 120.f, .Speed1 = 760.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 15.f, .Size1 = 8.f, .Gravity = 140.f, .Drag = 2.6f, .Spin = 500.f, .Color = K.Main });
			Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 5, .At = Muzzle, .Dir = P.Fwd, .Cone = 25.f, .Speed0 = 100.f, .Speed1 = 420.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 26.f, .Size1 = 90.f, .Drag = 3.f, .Spin = 60.f, .Alpha = 0.25f, .Color = FLinearColor(0.2f, 0.22f, 0.2f), .bSmoke = true });
			if (Q.Slot == 'H') { Warp(Fx, 200.f, 0.3f); Lib::Shake(W, P.At, 0.6f, 800.f); }
			Fx->Glow(K.Main, bBig ? 30.f : 12.f, 600.f, 0.2f);
			break;

		case EStyle::Sorc:
			Card(Fx, K, Sg::Stars, bBig ? 115.f : 60.f, bBig ? 0.7f : 0.42f, FVector(-10, 0, 0), bBig ? 90.f : 45.f, 4.5f);
			if (bBig) Card(Fx, K, Sg::Stars, 70.f, 0.6f, FVector(45, 0, 0), -140.f, 4.f, 0.05f);
			Lib::Emit(W, { .Frame = Sp::Star, .Count = bBig ? 26 : 12, .At = Muzzle, .Dir = P.Fwd, .Cone = 70.f, .Speed0 = 60.f, .Speed1 = 460.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 28.f, .Size1 = 2.f, .Drag = 3.f, .Color = K.Main });
			Bolts(W, P.Tip, bBig ? 150.f : 80.f, bBig ? 5 : 2, K.Main, 0.12f);
			Fx->Glow(K.Main, bBig ? 60.f : 24.f, 900.f, 0.3f);
			if (bBig) Lib::Shake(W, P.At, 0.4f, 800.f);
			break;

		case EStyle::Guns:
		{
			const FVector Mouth = P.Hand + P.Fwd * 34.f + FVector(0, 0, 6);
			const float S = bBig ? 1.9f : 1.f;
			Fx->SetActorLocation(Mouth);
			Lib::Emit(W, { .Frame = Sp::Star, .Count = 1, .At = Mouth, .Life0 = 0.07f, .Life1 = 0.08f, .Size0 = 170.f * S, .Size1 = 60.f, .Color = K.Core });
			Fx->Shape({ .Mesh = FXMESH("SM_Cone"), .Size0 = FVector(0.4f * S, 0.25f, 0.25f), .Size1 = FVector(1.5f * S, 0.9f * S, 0.9f * S), .Ease = 0.35f, .Life = 0.13f, .Out = 0.4f, .Power = 9.f, .Edge = 0.9f, .TileU = 3.f, .TileV = 1.4f, .Scroll = 4.f, .Color = K.Main, .Core = K.Core });
			Ring(Fx, K, 48.f * S, 0.2f, 6.f, 0.f, FVector(12, 0, 0), Up);
			Sparks(W, Mouth, P.Fwd, K.Core, 14 * int32(S + 0.5f), 1700.f, 18.f);
			Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = int32(6 * S), .At = Mouth, .Dir = P.Fwd, .Cone = 22.f, .Speed0 = 80.f, .Speed1 = 460.f, .Up = 50.f, .Life0 = 0.5f, .Life1 = 1.3f, .Size0 = 16.f, .Size1 = 100.f * S, .Drag = 3.4f, .Spin = 50.f, .Alpha = 0.45f, .Color = FLinearColor(0.13f, 0.12f, 0.11f), .bSmoke = true });
			// Empty case.
			Lib::Emit(W, { .Frame = Sp::Streak, .Count = Q.Slot == 'A' ? 6 : 1, .At = P.Hand, .Dir = P.Right + FVector(0, 0, 1.2f), .Cone = 16.f, .Speed0 = 220.f, .Speed1 = 330.f, .Life0 = 0.7f, .Life1 = 1.f, .Size0 = 16.f, .Size1 = 14.f, .Gravity = 980.f, .Spin = 900.f, .White = 0.3f, .Floor = float(P.Feet.Z), .Color = FLinearColor(0.8f, 0.45f, 0.12f) });
			if (bBig) { Card(Fx, K, Sg::Wheel, 78.f, 0.4f, FVector(6, 0, 0), 160.f, 4.f); Warp(Fx, 150.f, 0.22f); }
			Fx->Glow(K.Main, 40.f * S, 900.f, 0.12f);
			Lib::Shake(W, P.At, bBig ? 0.75f : 0.22f, 900.f);
			break;
		}

		case EStyle::Forg:
			// Breath of the forge.
			for (int32 i = 0; i < 3; ++i) Fx->Shape({ .Mesh = FXMESH("SM_Cone"), .At = FVector(-30, 0, 0), .Turn = FRotator(0, 0, 120), .Size0 = FVector(1.5f, 1.f, 1.f), .Size1 = FVector(8.f, 6.2f, 3.6f), .Ease = 0.6f, .Delay = i * 0.1f, .Life = 0.5f, .Out = 0.3f, .Erode0 = 0.05f, .Erode1 = 0.8f, .Power = 5.f, .Edge = 0.55f, .TileU = 5.f, .TileV = 2.f, .Scroll = 2.6f, .Color = K.Main, .Core = K.Core });
			Lib::Emit(W, { .Frame = Sp::Flame, .Count = 110, .At = Muzzle, .Box = FVector(15), .Dir = P.Fwd, .Cone = 24.f, .Speed0 = 700.f, .Speed1 = 1700.f, .Up = 60.f, .Life0 = 0.3f, .Life1 = 0.75f, .Size0 = 50.f, .Size1 = 190.f, .Drag = 1.6f, .Alpha = 0.55f, .Over = 0.3f, .Color = K.Core, .End = K.Main * 0.35f });
			Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 16, .At = Muzzle + P.Fwd * 200.f, .Box = FVector(120), .Dir = P.Fwd, .Cone = 30.f, .Speed0 = 200.f, .Speed1 = 600.f, .Up = 160.f, .Life0 = 0.8f, .Life1 = 1.6f, .Size0 = 90.f, .Size1 = 260.f, .Drag = 2.f, .Spin = 40.f, .Alpha = 0.4f, .Over = 0.35f, .Color = FLinearColor(0.04f, 0.035f, 0.03f), .bSmoke = true });
			Sparks(W, Muzzle, P.Fwd, K.Main, 50, 1900.f, 26.f);
			Fx->Glow(K.Main, 90.f, 1500.f, 0.6f);
			Lib::Shake(W, P.At, 0.5f, 900.f);
			break;

		case EStyle::Mois:
			// The choir answers: skulls rise from a circle of thorns.
			Fx->Mark({ .Frame = Sg::Thorns, .At = FVector(-95, 0, -P.Half * 1.42f), .Radius = 330.f, .Life = 1.6f, .Reveal = 0.12f, .Turn = -90.f, .Power = 6.f, .Dark = 0.5f, .Color = K.Main, .Core = K.Core });
			for (int32 i = 0; i < 2; ++i) Fx->Shape({ .Mesh = FXMESH("SM_Helix"), .At = FVector(-95, 0, -P.Half * 1.4f), .Rot = FRotator(0, i * 180.f, 0), .Turn = FRotator(0, 420, 0), .Size0 = FVector(1.f, 1.f, 2.f), .Size1 = FVector(2.6f, 2.6f, 5.f), .Life = 0.9f, .Sweep0 = 0.f, .Sweep1 = 1.8f, .Tail = 0.9f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
			Rising(W, Sp::Skull, P.Feet, 240.f, 22, 420.f, 44.f, K.Main, 0.4f);
			Fx->Glow(K.Main, 60.f, 1100.f, 0.8f);
			break;

		case EStyle::Chro:
			Card(Fx, K, Sg::Clock, 105.f, 0.6f, FVector::ZeroVector, -240.f, 4.5f);
			for (int32 i = 0; i < 3; ++i) Ring(Fx, K, 90.f, 0.35f, 4.f - i, i * 0.1f, FVector(i * 40.f, 0, 0), Up);
			ASutureGhost::Leave(C, K.Main, K.Core, 0.5f, -P.Fwd * 90.f);
			Lib::Emit(W, { .Frame = Sp::Hand, .Count = 10, .At = Muzzle, .Speed0 = 60.f, .Speed1 = 260.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 34.f, .Size1 = 8.f, .Drag = 3.f, .Spin = 540.f, .Color = K.Main });
			Fx->Glow(K.Main, 34.f, 800.f, 0.35f);
			break;

		case EStyle::Vole:
			for (int32 i = 0; i < 3; ++i) Ring(Fx, K, 60.f + i * 40.f, 0.26f, 4.f, i * 0.03f, FVector(-30.f + i * 40.f, 0, 0), Up);
			Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 10, .At = Muzzle, .Dir = P.Fwd, .Cone = 60.f, .Speed0 = 100.f, .Speed1 = 420.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 40.f, .Size1 = 130.f, .Drag = 3.f, .Spin = 60.f, .Alpha = 0.6f, .Color = K.Dust, .bSmoke = true });
			Sparks(W, Muzzle, P.Fwd, K.Main, 30, 1500.f, 34.f);
			ASutureGhost::Leave(C, FLinearColor(0.30f, 0.06f, 0.75f), K.Main, 0.4f, -P.Fwd * 120.f);
			Fx->Glow(K.Main, 24.f, 700.f, 0.25f);
			break;

		default:
			Lib::Burst(W, ESutureFx::Muzzle, Muzzle, K.Main, 1.f, C->GetActorRotation());
			Sparks(W, Muzzle, P.Fwd, K.Main, 12, 900.f, 25.f);
			break;
		}
	}

	/** A tear in the air, at both ends of a step through the rift. */
	void Tear(const UObject* W, const FVector& At, const FRotator& Rot, const FKit& K, float Delay = 0.f)
	{
		ASutureFxActor* Fx = ASutureFxActor::Make(W, At, Rot);
		if (!Fx) return;
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = VOIDMAT, .Size0 = FVector(0.5f, 0.42f, 1.5f), .Size1 = FVector(0.02f, 0.02f, 1.9f), .Ease = 1.4f, .Delay = Delay, .Life = 0.42f, .Out = 0.8f, .Color = K.Main, .Core = K.Core });
		Warp(Fx, 230.f, 0.35f, FVector::ZeroVector, Delay);
		Lib::Beam(W, At + FVector(0, 0, 170), At - FVector(0, 0, 120), K.Main, 5.f, 0.4f, 16.f, Delay);
		Lib::Beam(W, At + FVector(0, 0, 150), At - FVector(0, 0, 110), K.Core, 3.f, 0.3f, 26.f, Delay);
		Lib::Emit(W, { .Frame = Sp::Glass, .Count = 28, .At = At, .Box = FVector(20, 20, 90), .Speed0 = 80.f, .Speed1 = 520.f, .Life0 = 0.4f, .Life1 = 1.f, .Size0 = 28.f, .Size1 = 4.f, .Drag = 2.8f, .Spin = 360.f, .Delay = Delay, .Color = K.Main });
		Fx->Glow(K.Main, 46.f, 900.f, 0.45f, Delay);
	}
}

// --- Wind-up -------------------------------------------------------------------------------

void FSutureSpell::Windup(ASutureCharacter* C, FName Id, const FSutureAttackRow& Row)
{
	if (!Lib::CanShow(C)) return;
	const FCast Q(C, Id, Row);
	const FKit& K = Q.Kit;
	const FPose P(C, Row);
	const bool bLight = Q.Slot == 'L';
	if (Row.Type == ESutureAttackType::Melee || Row.Type == ESutureAttackType::Blink || (Row.Type == ESutureAttackType::Area && Row.Range < 1.f))
	{
		const float End = Row.Windup + Row.Active + 0.16f;
		const float Keep = bLight ? 0.17f : 0.26f;
		ASutureTrail::Start(C, C->WeaponMesh, K.Main, K.Core, Row.Windup * 0.6f, End, Keep);
		const UStaticMesh* Off = C->OffhandMesh->GetStaticMesh();
		if (Off && !Off->GetName().Contains(TEXT("Shield"))) ASutureTrail::Start(C, C->OffhandMesh, Q.Style == EStyle::Vole ? FLinearColor(0.35f, 0.08f, 0.9f) : K.Main, K.Core, Row.Windup * 0.6f, End, Keep);
	}
	if (Q.Style == EStyle::None && bLight) return;

	// The weapon itself lights up for the strong attacks.
	if (!bLight && C->WeaponMesh->GetStaticMesh())
	{
		if (UMaterialInterface* Base = Lib::Asset<UMaterialInterface>(GHOST))
		{
			UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, C);
			M->SetVectorParameterValue("Color", K.Main);
			M->SetVectorParameterValue("Core", K.Core);
			M->SetScalarParameterValue("Fill", 0.7f);
			M->SetScalarParameterValue("Power", 2.2f);
			C->WeaponMesh->SetOverlayMaterial(M);
		}
	}
	if (bLight || Q.Style == EStyle::None) return;

	const bool bSpell = Q.Slot == 'B' || Row.Type == ESutureAttackType::Heal;
	const float Life = Row.Windup + 0.12f;
	ASutureFxActor* Fx = ASutureFxActor::Make(C, P.Feet, C->GetActorRotation());
	if (!Fx) return;
	Fx->AttachToActor(C, FAttachmentTransformRules::KeepWorldTransform);
	Fx->Mark({ .Frame = K.Sigil == Sg::Cracks ? int32(Sg::Wind) : K.Sigil, .Radius = bSpell ? 230.f : 140.f, .Life = Life, .Reveal = 0.6f, .Out = 0.8f, .Turn = bSpell ? 140.f : 70.f, .Power = 4.f, .Color = K.Main, .Core = K.Core });
	Fx->Glow(K.Main, bSpell ? 26.f : 14.f, 700.f, Life * 1.4f);
	const int32 Mote = Q.Style == EStyle::Sorc ? Sp::Star : Q.Style == EStyle::Pist ? Sp::Leaf : Q.Style == EStyle::Cler || Q.Style == EStyle::Chev ? Sp::Feather
		: Q.Style == EStyle::Tiss ? Sp::Glass : Q.Style == EStyle::Chro ? Sp::Hand : Q.Style == EStyle::Mois ? Sp::Splat : Q.Style == EStyle::Guns ? Sp::Gear : Q.Style == EStyle::Vole ? Sp::Splat : Sp::Flame;
	// Everything around is drawn to the weapon.
	Lib::Emit(C, { .Frame = Sp::Streak, .Count = bSpell ? 40 : 22, .At = P.Tip, .Box = FVector(150), .Life0 = 0.25f, .Life1 = 0.45f, .Size0 = 9.f, .Size1 = 3.f, .Drag = 1.f, .Stretch = 0.05f, .Over = Row.Windup * 0.7f, .Pull = 2600.f, .PullAt = P.Tip, .Color = K.Main });
	Rising(C, Mote, P.Feet, bSpell ? 190.f : 110.f, bSpell ? 26 : 12, 260.f, Mote == Sp::Flame ? 46.f : 24.f, K.Main, Row.Windup * 0.7f, 0.9f);
	if (bSpell) Fx->Shape({ .Mesh = FXMESH("SM_Helix"), .Turn = FRotator(0, 540, 0), .Size0 = FVector(1.7f, 1.7f, 0.5f), .Size1 = FVector(0.7f, 0.7f, 2.4f), .Ease = 1.f, .Life = Life, .In = 0.2f, .Out = 0.8f, .Sweep0 = 0.f, .Sweep1 = 1.5f, .Tail = 1.f, .Erode1 = 0.4f, .Power = 4.f, .TileU = 4.f, .Color = K.Main, .Core = K.Core });
}

// --- Strike -----------------------------------------------------------------------------------

void FSutureSpell::Strike(ASutureCharacter* C, FName Id, const FSutureAttackRow& Row)
{
	const FVector At = C->GetActorLocation();
	const FCast Q(C, Id, Row);
	// A heavy attack plays the sound of the class lower, over a deep swing.
	const bool bHeavy = Q.Slot == 'H' && Row.Sound == Row.Style && !Row.Sound.IsNone();
	Lib::Sound(C, Row.Sound, At, 1.f, bHeavy ? 0.78f : 1.f);
	if (bHeavy) Lib::Sound(C, "SwingHeavy", At, 0.8f, 0.85f);
	if (!Lib::CanShow(C)) return;
	const FKit& K = Q.Kit;
	const FPose P(C, Row);
	switch (Row.Type)
	{
	case ESutureAttackType::Melee:
		Melee(C, Q);
		break;

	case ESutureAttackType::Projectile:
		Release(C, Q);
		break;

	case ESutureAttackType::Blink:
	{
		// The images stay on the way, the tears at both ends. The server moves the body right after.
		const FVector Goal = C->AimPoint.IsNearlyZero() ? At + P.Fwd * Row.Lunge : C->AimPoint;
		const float Dist = FMath::Clamp(FVector::Dist2D(Goal, At) - 110.f, 60.f, Row.Lunge);
		const FVector To = At + (Goal - At).GetSafeNormal2D() * Dist;
		const bool bShadow = Q.Style == EStyle::Vole;
		const FLinearColor Shade = bShadow ? FLinearColor(0.30f, 0.06f, 0.75f) : K.Main;
		for (int32 i = 0; i < 4; ++i) ASutureGhost::Leave(C, Shade, K.Core, 0.45f, (To - At) * (i * 0.55f), i * 0.035f);
		if (bShadow)
		{
			for (int32 i = 0; i < 6; ++i) Lib::Emit(C, { .Frame = Sp::SmokeA, .Count = 4, .At = FMath::Lerp(At, To, i / 5.f), .Box = FVector(25, 25, 60), .Speed0 = 30.f, .Speed1 = 150.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 70.f, .Size1 = 160.f, .Drag = 3.f, .Spin = 50.f, .Alpha = 0.7f, .Delay = i * 0.02f, .Color = K.Dust, .bSmoke = true });
			for (int32 i = 0; i < 5; ++i)
			{
				const FVector D = FRotator(FMath::FRandRange(-50.f, 50.f), C->GetActorRotation().Yaw + 90.f, 0).Vector() * 150.f;
				Lib::Beam(C, To + P.Fwd * 60.f - D, To + P.Fwd * 60.f + D, i % 2 ? K.Main : FLinearColor(0.45f, 0.1f, 1.f), 3.5f, 0.2f, 0.f, 0.06f + i * 0.035f);
			}
			if (ASutureFxActor* Fx = ASutureFxActor::Make(C, Lib::Ground(C, To))) Fx->Mark({ .Frame = Sg::Shadow, .Radius = 220.f, .Life = 1.2f, .Reveal = 0.1f, .Turn = 60.f, .Power = 4.f, .Dark = 0.9f, .Color = K.Main, .Core = K.Core });
		}
		else
		{
			Tear(C, At, C->GetActorRotation(), K);
			Tear(C, To, C->GetActorRotation(), K, 0.05f);
			Lib::Beam(C, At, To, K.Main, 6.f, 0.3f, 34.f);
			Lib::Beam(C, At, To, K.Core, 3.f, 0.24f, 50.f, 0.03f);
			FPose R = P;
			R.At = To;
			Crescent(C, R, K, 1.1f, 0.34f, 6.f, 0.f, 0.05f, 0.f, 3.f);
			if (Q.Slot == 'A') Crescent(C, R, K, 1.2f, 0.36f, 5.f, 90.f, 0.11f, 0.f, 3.f);
		}
		Lib::Shake(C, At, 0.4f, 900.f);
		break;
	}

	case ESutureAttackType::Slow:
	{
		// The hour stops: a dial the size of the field and a dome that freezes everything.
		ASutureFxActor* Fx = ASutureFxActor::Make(C, P.Feet, C->GetActorRotation());
		if (!Fx) break;
		const float R = Row.Radius;
		Fx->Mark({ .Frame = Sg::Clock, .Radius = R, .Life = FMath::Max(2.f, Row.Duration), .Reveal = 0.12f, .Out = 0.75f, .Turn = -70.f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
		Fx->Mark({ .Frame = Sg::Clock, .Radius = R * 0.45f, .Life = FMath::Max(2.f, Row.Duration), .Reveal = 0.08f, .Out = 0.7f, .Turn = 220.f, .Power = 4.f, .Color = K.Main, .Core = K.Core });
		Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Size0 = FVector(0.3f), .Size1 = FVector(R / 100.f), .Ease = 0.35f, .Life = 1.1f, .Out = 0.35f, .Erode1 = 0.7f, .Power = 3.f, .Edge = 3.f, .TileU = 9.f, .TileV = 3.f, .Scroll = 0.2f, .Color = K.Main, .Core = K.Core });
		for (int32 i = 0; i < 3; ++i) Ring(Fx, K, R, 0.8f, 6.f - i * 1.5f, i * 0.13f);
		Card(Fx, K, Sg::Clock, 190.f, 1.1f, FVector(-60, 0, 260), -360.f, 4.f);
		Warp(Fx, R * 0.7f, 0.6f, FVector(0, 0, 100));
		// Frozen hands hang in the air.
		Lib::Emit(C, { .Frame = Sp::Hand, .Count = 46, .At = P.At + FVector(0, 0, 60), .Box = FVector(R * 0.7f, R * 0.7f, 130), .Speed0 = 5.f, .Speed1 = 25.f, .Life0 = 1.4f, .Life1 = 3.2f, .Size0 = 52.f, .Size1 = 40.f, .Spin = 24.f, .Over = 0.3f, .Color = K.Main });
		Fx->Glow(K.Main, 120.f, R * 1.6f, 1.1f);
		Lib::Sound(C, "Impact", At, 0.7f, 0.7f);
		Lib::Shake(C, At, 0.8f, 1800.f);
		break;
	}

	case ESutureAttackType::Pull:
	{
		ASutureFxActor* Fx = ASutureFxActor::Make(C, P.Feet, C->GetActorRotation());
		if (!Fx) break;
		const float R = Row.Radius;
		const FVector Heart = P.At + FVector(0, 0, 150);
		const FVector Local(0, 0, P.Half + 150.f);
		Fx->Mark({ .Frame = Sg::Rift, .Radius = R, .Life = 1.5f, .Reveal = 0.1f, .Out = 0.5f, .Turn = 300.f, .Power = 6.f, .Dark = 0.7f, .Color = K.Main, .Core = K.Core });
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = VOIDMAT, .At = Local, .Size0 = FVector(0.1f), .Size1 = FVector(1.0f), .Ease = 0.4f, .Life = 0.75f, .Out = 0.9f, .Color = K.Main, .Core = K.Core });
		for (int32 i = 0; i < 3; ++i)
		{
			Fx->Shape({ .At = Local, .Rot = FRotator(FMath::FRandRange(-40.f, 40.f), 0, i * 50.f - 50.f), .Turn = FRotator(0, 500, 0), .Size0 = FVector(R / 160.f, R / 160.f, 1.f), .Size1 = FVector(0.9f, 0.9f, 1.f), .Ease = 0.7f, .Delay = i * 0.08f, .Life = 0.65f, .In = 0.1f, .Out = 0.8f, .Erode1 = 0.2f, .Power = 5.f, .Edge = 3.f, .TileU = 5.f, .Color = K.Main, .Core = K.Core });
			Fx->Shape({ .Size0 = FVector(R / 100.f, R / 100.f, 1.f), .Size1 = FVector(0.1f, 0.1f, 1.f), .Ease = 1.5f, .Delay = i * 0.13f, .Life = 0.5f, .Out = 0.85f, .Erode1 = 0.1f, .Power = 5.f, .TileU = 7.f, .Color = K.Main, .Core = K.Core });
		}
		Warp(Fx, 380.f, 0.7f, Local);
		Lib::Emit(C, { .Frame = Sp::Glass, .Count = 70, .At = P.Feet + FVector(0, 0, 60), .Circle = R * 0.8f, .Dir = FVector::UpVector, .Cone = 80.f, .Speed0 = 60.f, .Speed1 = 320.f, .Life0 = 0.5f, .Life1 = 0.85f, .Size0 = 34.f, .Size1 = 6.f, .Drag = 0.8f, .Spin = 400.f, .Pull = 4200.f, .PullAt = Heart, .Color = K.Main });
		Lib::Emit(C, { .Frame = Sp::Rock, .Count = 24, .At = P.Feet, .Circle = R * 0.6f, .Up = 200.f, .Life0 = 0.5f, .Life1 = 0.9f, .Size0 = 20.f, .Size1 = 6.f, .Spin = 500.f, .Pull = 3000.f, .PullAt = Heart, .Color = FLinearColor(0.08f, 0.07f, 0.08f), .bSmoke = true });
		Lib::Emit(C, { .Frame = Sp::Star, .Count = 1, .At = Heart, .Life0 = 0.3f, .Life1 = 0.32f, .Size0 = 60.f, .Size1 = 720.f, .Delay = 0.72f, .Color = K.Core });
		Bolts(C, Heart, 420.f, 9, K.Main, 0.2f);
		Fx->Glow(K.Main, 130.f, R * 1.5f, 1.f);
		Lib::Sound(C, "Implode", At, 1.f);
		Lib::Shake(C, At, 0.9f, 1600.f);
		break;
	}

	case ESutureAttackType::Heal:
	{
		ASutureFxActor* Fx = ASutureFxActor::Make(C, P.Feet, C->GetActorRotation());
		if (!Fx) break;
		const float R = Row.Radius;
		Fx->Mark({ .Frame = K.Sigil, .Radius = R, .Life = 2.4f, .Reveal = 0.16f, .Out = 0.5f, .Turn = 40.f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
		Pillar(Fx, K, 150.f, 1600.f, 1.1f, 4.f);
		Ring(Fx, K, R, 0.9f, 6.f);
		Ring(Fx, K, R * 0.7f, 0.9f, 4.f, 0.15f);
		if (Q.Style == EStyle::Chev)
		{
			// The oath: seven swords of light stand around the knight.
			Planted(Fx, K, ARMS("SM_Longsword"), 4.6f, 98.f, 0.1f, 1.5f);
			for (int32 i = 0; i < 6; ++i)
			{
				if (ASutureFxActor* S = ASutureFxActor::Make(C, Lib::Ground(C, P.Feet + FRotator(0, i * 60.f, 0).Vector() * R * 0.62f + FVector(0, 0, 150)), FRotator(0, i * 60.f, 0)))
				{
					Planted(S, K, ARMS("SM_Longsword"), 2.4f, 98.f, 0.09f, 1.3f, 0.12f + i * 0.05f);
					Ring(S, K, 130.f, 0.4f, 5.f, 0.2f + i * 0.05f);
				}
			}
			Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Size0 = FVector(0.5f), .Size1 = FVector(R / 100.f), .Ease = 0.4f, .Delay = 0.1f, .Life = 1.2f, .Out = 0.3f, .Power = 2.6f, .Edge = 3.2f, .TileU = 8.f, .TileV = 2.f, .Scroll = 0.3f, .Color = K.Main, .Core = K.Core });
			Lib::Sound(C, "Impact", At, 0.8f);
			Lib::Shake(C, At, 0.8f, 1500.f);
		}
		else
		{
			// The prayer: a great sun above, and light that falls like snow.
			Card(Fx, K, Sg::Sun, 230.f, 1.6f, FVector(-90, 0, 330), 60.f, 4.5f);
			for (int32 i = 0; i < 2; ++i) Fx->Shape({ .Mesh = FXMESH("SM_Helix"), .Rot = FRotator(0, i * 180.f, 0), .Turn = FRotator(0, 400, 0), .Size0 = FVector(1.2f, 1.2f, 2.f), .Size1 = FVector(1.8f, 1.8f, 7.f), .Life = 1.4f, .Sweep0 = 0.f, .Sweep1 = 1.7f, .Tail = 0.9f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
		}
		Lib::Emit(C, { .Frame = Sp::Feather, .Count = 46, .At = P.At + FVector(0, 0, 330), .Box = FVector(R * 0.5f, R * 0.5f, 110), .Speed0 = 10.f, .Speed1 = 60.f, .Life0 = 1.3f, .Life1 = 2.4f, .Size0 = 30.f, .Size1 = 18.f, .Gravity = 95.f, .Drag = 0.6f, .Spin = 110.f, .Over = 0.5f, .Color = K.Core });
		Rising(C, Sp::Glow, P.Feet, R * 0.8f, 60, 330.f, 16.f, K.Main, 0.7f, 1.8f);
		Fx->Glow(K.Main, 110.f, FMath::Min(R * 1.4f, 1500.f), 1.5f);
		break;
	}

	case ESutureAttackType::Area:
		// Ground strikes at the caster's feet are drawn by Blast; thrown ones start here.
		if (Row.Range > 1.f) Release(C, Q);
		if (Q.Style == EStyle::Sorc || Q.Style == EStyle::Cler)
		{
			for (int32 i = 0; i < 3; ++i) Lib::Beam(C, P.Tip, P.Tip + FVector(0, 0, 1400) + FMath::VRand() * 120.f, K.Main, 4.f - i, 0.4f, i * 40.f, i * 0.04f);
			if (ASutureFxActor* Fx = ASutureFxActor::Make(C, P.Tip)) Fx->Glow(K.Main, 60.f, 900.f, 0.5f);
		}
		break;

	default:
		Lib::Burst(C, ESutureFx::Cast, P.Chest(), K.Main, 1.2f);
		break;
	}
}

// --- Hits ----------------------------------------------------------------------------------------

void FSutureSpell::Hit(const UObject* W, FName Id, const FSutureAttackRow& Row, const FVector& At, const FVector& Dir, float Amount)
{
	Lib::Sound(W, "Hit", At, 1.f);
	if (!Lib::CanShow(W)) return;
	const FCast Q(W, Id, Row);
	const FKit& K = Q.Kit;
	const float S = Q.Slot == 'L' ? 1.f : 1.5f;
	const FRotator Face = Dir.Rotation();
	Lib::Emit(W, { .Frame = Sp::Star, .Count = 1, .At = At, .Life0 = 0.12f, .Life1 = 0.14f, .Size0 = 190.f * S, .Size1 = 50.f, .Color = K.Main });
	Sparks(W, At, -Dir + FVector(0, 0, 0.4f), K.Main, int32(16 * S), 900.f * S, 70.f);
	if (Amount > 0.f) Lib::Emit(W, { .Frame = Sp::Splat, .Count = int32(7 * S), .At = At, .Dir = Dir + FVector(0, 0, 0.5f), .Cone = 45.f, .Speed0 = 120.f, .Speed1 = 480.f, .Life0 = 0.35f, .Life1 = 0.7f, .Size0 = 22.f, .Size1 = 12.f, .Gravity = 1100.f, .Alpha = 0.85f, .Color = FLinearColor(0.12f, 0.004f, 0.004f), .bSmoke = true });
	ASutureFxActor* Fx = ASutureFxActor::Make(W, At, Face);
	if (!Fx) return;
	Fx->Glow(K.Main, 16.f * S, 480.f * S, 0.22f);
	const FRotator Up(90, 0, 0);
	switch (Q.Style)
	{
	case EStyle::Chev: Card(Fx, K, Sg::Anchor, 48.f * S, 0.3f, FVector(-15, 0, 0), 40.f, 4.f); break;
	case EStyle::Cler: Card(Fx, K, Sg::Sun, 60.f * S, 0.36f, FVector(-15, 0, 0), 60.f, 4.5f); Ring(Fx, K, 110.f * S, 0.25f, 5.f, 0.f, FVector::ZeroVector, Up); break;
	case EStyle::Guer: case EStyle::Forg: Flames(W, At, FVector(14), int32(12 * S), 60.f, 80.f, K, 0.04f, Dir, 420.f); Ring(Fx, K, 100.f * S, 0.24f, 6.f, 0.f, FVector::ZeroVector, Up); break;
	case EStyle::Vole: Lib::Emit(W, { .Frame = Sp::Splat, .Count = int32(8 * S), .At = At, .Speed0 = 60.f, .Speed1 = 330.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 24.f, .Size1 = 8.f, .Gravity = 600.f, .Color = K.Main * 0.8f }); break;
	case EStyle::Pist: Ring(Fx, K, 85.f * S, 0.26f, 5.f, 0.f, FVector::ZeroVector, Up); Lib::Emit(W, { .Frame = Sp::Leaf, .Count = int32(9 * S), .At = At, .Speed0 = 80.f, .Speed1 = 420.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 15.f, .Size1 = 8.f, .Gravity = 200.f, .Drag = 2.f, .Spin = 500.f, .Color = K.Main });
		if (Q.Slot == 'A') // Roots hold the prey.
		{
			const FVector Low = Lib::Ground(W, At + Dir * 40.f);
			if (ASutureFxActor* G = ASutureFxActor::Make(W, Low))
			{
				G->Mark({ .Frame = Sg::Thorns, .Radius = 170.f, .Life = FMath::Max(1.5f, Row.Duration), .Reveal = 0.1f, .Out = 0.75f, .Turn = 40.f, .Power = 5.f, .Dark = 0.5f, .Color = K.Main, .Core = K.Core });
				G->Shape({ .Mesh = FXMESH("SM_Helix"), .Turn = FRotator(0, 200, 0), .Size0 = FVector(1.3f, 1.3f, 0.3f), .Size1 = FVector(0.7f, 0.7f, 2.f), .Life = 1.2f, .Sweep0 = 0.f, .Sweep1 = 1.f, .Tail = 2.f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
			}
		}
		break;
	case EStyle::Sorc: Bolts(W, At, 130.f * S, int32(3 * S), K.Main, 0.14f); Lib::Emit(W, { .Frame = Sp::Star, .Count = int32(9 * S), .At = At, .Speed0 = 100.f, .Speed1 = 520.f, .Life0 = 0.3f, .Life1 = 0.7f, .Size0 = 30.f, .Size1 = 3.f, .Drag = 3.f, .Color = K.Main });
		if (Q.Slot == 'H') { Ring(Fx, K, 260.f, 0.4f, 7.f, 0.f, FVector::ZeroVector, Up); Warp(Fx, 260.f, 0.3f); Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Size0 = FVector(0.3f), .Size1 = FVector(2.1f), .Ease = 0.35f, .Life = 0.32f, .Out = 0.2f, .Power = 5.f, .Edge = 0.6f, .TileU = 4.f, .Color = K.Main, .Core = K.Core }); Lib::Shake(W, At, 0.6f); }
		break;
	case EStyle::Guns: Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 4, .At = At, .Dir = -Dir, .Cone = 40.f, .Speed0 = 60.f, .Speed1 = 260.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 20.f, .Size1 = 80.f * S, .Drag = 3.f, .Alpha = 0.4f, .Color = K.Dust, .bSmoke = true }); if (Q.Slot == 'H') { Ring(Fx, K, 170.f, 0.3f, 7.f, 0.f, FVector::ZeroVector, Up); Card(Fx, K, Sg::Wheel, 80.f, 0.35f, FVector(-15, 0, 0), 180.f); Lib::Shake(W, At, 0.4f); } break;
	case EStyle::Tiss: Lib::Beam(W, At + FVector(0, 0, 90) + Face.RotateVector(FVector(0, 50, 0)), At - FVector(0, 0, 90) - Face.RotateVector(FVector(0, 50, 0)), K.Core, 4.f, 0.24f, 12.f); Lib::Emit(W, { .Frame = Sp::Glass, .Count = int32(10 * S), .At = At, .Speed0 = 80.f, .Speed1 = 460.f, .Life0 = 0.3f, .Life1 = 0.8f, .Size0 = 24.f, .Size1 = 4.f, .Drag = 2.5f, .Spin = 400.f, .Color = K.Main }); break;
	case EStyle::Mois: Lib::Emit(W, { .Frame = Sp::Splat, .Count = int32(12 * S), .At = At, .Speed0 = 100.f, .Speed1 = 520.f, .Up = 120.f, .Life0 = 0.35f, .Life1 = 0.8f, .Size0 = 30.f, .Size1 = 10.f, .Gravity = 1000.f, .Color = K.Main * 0.7f }); Lib::Emit(W, { .Frame = Sp::Skull, .Count = 1, .At = At, .Up = 150.f, .Life0 = 0.5f, .Life1 = 0.6f, .Size0 = 60.f * S, .Size1 = 90.f * S, .Alpha = 0.7f, .Color = K.Main }); break;
	case EStyle::Chro: Card(Fx, K, Sg::Clock, 60.f * S, 0.5f, FVector(-15, 0, 0), -200.f, 4.f); Ring(Fx, K, 100.f, 0.3f, 4.f, 0.12f, FVector::ZeroVector, Up); break;
	default: break;
	}
}

// --- Projectiles -------------------------------------------------------------------------------------

void FSutureSpell::Body(AActor* A, UStaticMeshComponent* Mesh, FName Id, const FSutureAttackRow& Row)
{
	const FCast Q(A, Id, Row);
	const FKit& K = Q.Kit;
	const float Size = FMath::Max(Row.Radius, 8.f) / 50.f;
	const TCHAR* Shape = FXMESH("SM_Bolt");
	const TCHAR* Skin = TEXT("/Game/FX/M_FX.M_FX");
	FVector Scale(Size * FMath::Clamp(Row.Speed / 1200.f, 1.f, 5.f), Size, Size);
	FRotator Rot = FRotator::ZeroRotator;
	switch (Q.Style)
	{
	case EStyle::Pist: Shape = FXMESH("SM_Arrow"); Skin = nullptr; Scale = FVector(Q.Slot == 'H' ? 1.5f : 1.15f); break;
	case EStyle::Vole: Shape = ARMS("SM_Dagger"); Skin = nullptr; Scale = FVector(1.2f); Rot = FRotator(-90, 0, 0); break;
	case EStyle::Sorc: Shape = FXMESH("SM_Ball"); Skin = VOIDMAT; Scale = FVector(Row.Radius / 100.f * 0.75f); break;
	case EStyle::Chro: Shape = FXMESH("SM_Quad"); Skin = CARD; Scale = FVector(1.f, -1.5f, 1.5f); break;
	case EStyle::Forg: case EStyle::Mois: Shape = nullptr; break;
	default: break;
	}
	Mesh->SetRelativeTransform(FTransform(Rot, FVector::ZeroVector, Scale));
	if (!Shape) return;
	Mesh->SetStaticMesh(Lib::Asset<UStaticMesh>(Shape));
	UMaterialInterface* Base = Skin ? Lib::Asset<UMaterialInterface>(Skin) : nullptr;
	if (!Base) return;
	UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(Base, A);
	M->SetVectorParameterValue("Color", K.Main);
	M->SetVectorParameterValue("Core", K.Core);
	M->SetScalarParameterValue("Frame", Sg::Clock);
	Mesh->SetMaterial(0, M);
}

void FSutureSpell::Fly(AActor* Shot, FName Id, const FSutureAttackRow& Row, const FVector& A, const FVector& B, float Age)
{
	if (!Lib::CanShow(Shot)) return;
	const FCast Q(Shot, Id, Row);
	const FKit& K = Q.Kit;
	const FVector Dir = (B - A).GetSafeNormal();
	const float Dist = FVector::Dist(A, B);
	if (Dist < 1.f) return;
	const FVector Side = FVector::CrossProduct(Dir, FVector::UpVector).GetSafeNormal();
	const FVector Over = FVector::CrossProduct(Side, Dir);
	const bool bBig = Q.Slot == 'H';
	auto Along = [&](float Gap, TFunctionRef<void(const FVector&)> Do) { const int32 N = FMath::Clamp(int32(Dist / Gap + FMath::FRand()), 0, 10); for (int32 i = 0; i < N; ++i) Do(FMath::Lerp(A, B, (i + FMath::FRand()) / N)); };
	switch (Q.Style)
	{
	case EStyle::Pist:
		Lib::Beam(Shot, A, B, K.Main, bBig ? 5.f : 2.4f, bBig ? 0.32f : 0.2f);
		// The wind turns around the arrow.
		Along(bBig ? 34.f : 55.f, [&](const FVector& P) { const float T = Age * 38.f + FVector::Dist(A, P) * 0.03f; const FVector O = Side * FMath::Cos(T) + Over * FMath::Sin(T); Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P + O * (bBig ? 26.f : 13.f), .Dir = O, .Cone = 5.f, .Speed0 = 40.f, .Speed1 = 80.f, .Life0 = 0.25f, .Life1 = 0.4f, .Size0 = bBig ? 20.f : 12.f, .Size1 = 2.f, .Color = K.Main }); });
		if (bBig) Along(160.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Leaf, .Count = 2, .At = P, .Speed0 = 60.f, .Speed1 = 260.f, .Life0 = 0.5f, .Life1 = 1.f, .Size0 = 15.f, .Size1 = 8.f, .Gravity = 120.f, .Drag = 2.f, .Spin = 500.f, .Color = K.Main }); });
		break;
	case EStyle::Vole:
		Lib::Beam(Shot, A, B, K.Main, 2.6f, 0.16f);
		Along(60.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::SmokeA, .Count = 1, .At = P, .Speed0 = 5.f, .Speed1 = 40.f, .Life0 = 0.3f, .Life1 = 0.5f, .Size0 = 16.f, .Size1 = 46.f, .Spin = 60.f, .Alpha = 0.35f, .Color = K.Dust, .bSmoke = true }); });
		break;
	case EStyle::Sorc:
	{
		const float S = Row.Radius / 22.f;
		Lib::Emit(Shot, { .Frame = Sp::Star, .Count = 1, .At = B, .Life0 = 0.05f, .Life1 = 0.06f, .Size0 = 105.f * S, .Size1 = 90.f * S, .Color = K.Main });
		Along(22.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P, .Speed0 = 4.f, .Speed1 = 26.f, .Life0 = 0.25f, .Life1 = 0.5f, .Size0 = 34.f * S, .Size1 = 3.f, .Color = K.Main }); });
		Along(110.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Star, .Count = 1, .At = P, .Speed0 = 30.f, .Speed1 = 130.f, .Life0 = 0.4f, .Life1 = 0.9f, .Size0 = 24.f, .Size1 = 2.f, .Drag = 2.f, .Color = K.Main }); });
		if (bBig && FMath::FRand() < 0.6f) Bolts(Shot, B, 90.f, 1, K.Core, 0.09f);
		break;
	}
	case EStyle::Guns: case EStyle::None:
		Lib::Beam(Shot, A, B, K.Main, Q.Style == EStyle::Guns ? (bBig ? 4.5f : 2.2f) : 1.8f, bBig ? 0.22f : 0.12f);
		if (Q.Style == EStyle::None) Along(70.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P, .Speed0 = 5.f, .Speed1 = 40.f, .Life0 = 0.2f, .Life1 = 0.4f, .Size0 = 14.f, .Size1 = 2.f, .Color = K.Main }); });
		else Along(140.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::SmokeA, .Count = 1, .At = P, .Speed0 = 4.f, .Speed1 = 20.f, .Life0 = 0.4f, .Life1 = 0.8f, .Size0 = 8.f, .Size1 = bBig ? 44.f : 22.f, .Alpha = 0.22f, .Color = FLinearColor(0.12f, 0.11f, 0.1f), .bSmoke = true }); });
		break;
	case EStyle::Forg:
		Along(75.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Flame, .Count = 1, .At = P, .Box = FVector(18), .Dir = Dir, .Cone = 30.f, .Speed0 = 100.f, .Speed1 = 420.f, .Up = 60.f, .Life0 = 0.22f, .Life1 = 0.45f, .Size0 = 60.f + Age * 190.f, .Size1 = 30.f, .Alpha = 0.6f, .Color = K.Core, .End = K.Main * 0.4f }); });
		break;
	case EStyle::Mois:
		Lib::Emit(Shot, { .Frame = Sp::Skull, .Count = 1, .At = B, .Life0 = 0.05f, .Life1 = 0.06f, .Size0 = 66.f, .Size1 = 62.f, .Color = K.Main });
		Along(16.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P, .Speed0 = 5.f, .Speed1 = 35.f, .Life0 = 0.3f, .Life1 = 0.6f, .Size0 = 34.f, .Size1 = 4.f, .Alpha = 0.7f, .Color = K.Main }); });
		break;
	case EStyle::Chro:
		Along(26.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P, .Speed0 = 4.f, .Speed1 = 30.f, .Life0 = 0.25f, .Life1 = 0.5f, .Size0 = 28.f, .Size1 = 3.f, .Color = K.Main }); });
		Along(100.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Ring, .Count = 1, .At = P, .Life0 = 0.4f, .Life1 = 0.5f, .Size0 = 110.f, .Size1 = 40.f, .Alpha = 0.6f, .Color = K.Main }); });
		break;
	default:
		Along(30.f, [&](const FVector& P) { Lib::Emit(Shot, { .Frame = Sp::Glow, .Count = 1, .At = P, .Speed0 = 5.f, .Speed1 = 40.f, .Life0 = 0.25f, .Life1 = 0.5f, .Size0 = 26.f, .Size1 = 3.f, .Color = K.Main }); });
		break;
	}
}

// --- Ground strikes ------------------------------------------------------------------------------------

void FSutureSpell::Warn(const UObject* W, FName Id, const FSutureAttackRow& Row, const FVector& At, float Delay)
{
	if (!Lib::CanShow(W)) return;
	const FCast Q(W, Id, Row);
	const FKit& K = Q.Kit;
	Lib::Burst(W, ESutureFx::Telegraph, At, K.Main, Row.Radius / 100.f, FRotator::ZeroRotator, Delay);
	if (Q.Style == EStyle::None) return;
	ASutureFxActor* Fx = ASutureFxActor::Make(W, At);
	if (!Fx) return;
	Fx->Mark({ .Frame = K.Sigil, .Radius = Row.Radius, .Life = Delay + 0.15f, .Reveal = 0.7f, .Out = 0.9f, .Turn = 60.f, .Power = 4.f, .Color = K.Main, .Core = K.Core });
	switch (Q.Style)
	{
	case EStyle::Sorc: // The star gathers everything before it collapses.
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = VOIDMAT, .At = FVector(0, 0, 420), .Move = FVector(0, 0, -300.f / Delay), .Size0 = FVector(0.15f), .Size1 = FVector(1.25f), .Ease = 0.8f, .Life = Delay, .In = 0.2f, .Out = 1.f, .Color = K.Main, .Core = K.Core });
		Lib::Emit(W, { .Frame = Sp::Star, .Count = 60, .At = At + FVector(0, 0, 200), .Box = FVector(Row.Radius, Row.Radius, 260), .Life0 = Delay * 0.5f, .Life1 = Delay * 0.8f, .Size0 = 30.f, .Size1 = 6.f, .Over = Delay * 0.35f, .Pull = 2600.f, .PullAt = At + FVector(0, 0, 200), .Color = K.Main });
		break;
	case EStyle::Cler:
		Card(Fx, K, Sg::Sun, Row.Radius * 0.55f, Delay + 0.3f, FVector(0, 0, 900), 60.f, 4.f, 0.f, FRotator(90, 0, 0));
		Rising(W, Sp::Glow, At, Row.Radius, 30, 420.f, 14.f, K.Main, Delay * 0.7f, 0.7f);
		break;
	case EStyle::Guns: // The charge ticks and spits.
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = GHOST, .At = FVector(0, 0, 18), .Turn = FRotator(0, 720, 0), .Size0 = FVector(0.22f), .Size1 = FVector(0.34f), .Ease = 1.f, .Life = Delay, .Out = 1.f, .Erode1 = 0.f, .Power = 7.f, .Color = K.Main, .Core = K.Core });
		Lib::Emit(W, { .Frame = Sp::Streak, .Count = 50, .At = At + FVector(0, 0, 25), .Dir = FVector::UpVector, .Cone = 60.f, .Speed0 = 150.f, .Speed1 = 520.f, .Life0 = 0.2f, .Life1 = 0.45f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 900.f, .Stretch = 0.03f, .Over = Delay * 0.8f, .Color = K.Core });
		Rising(W, Sp::Gear, At, 90.f, 8, 200.f, 34.f, K.Main, Delay * 0.6f, 0.6f);
		break;
	default: break;
	}
}

void FSutureSpell::Blast(const UObject* W, FName Id, const FSutureAttackRow& Row, const FVector& At)
{
	const FCast Q(W, Id, Row);
	const FKit& K = Q.Kit;
	const float R = Row.Radius;
	// A salvo of many circles keeps a simple blast, so that the ground stays readable.
	const bool bSalvo = Row.Count > 1 && Q.Style != EStyle::Pist;
	if (Q.Style == EStyle::None || bSalvo || !Lib::CanShow(W))
	{
		Lib::Burst(W, ESutureFx::Explosion, At, Row.Color, R / 100.f);
		if (!bSalvo) return;
		if (ASutureFxActor* Fx = ASutureFxActor::Make(W, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0)))
		{
			Pillar(Fx, K, R * 0.35f, 1100.f, 0.5f, 3.5f);
			Fx->Mark({ .Frame = K.Sigil, .Radius = R, .Life = 1.1f, .Reveal = 0.08f, .Out = 0.4f, .Turn = 50.f, .Power = 5.f, .Color = K.Main, .Core = K.Core });
			if (Q.Style == EStyle::Chev) Planted(Fx, K, ARMS("SM_Anchorblade"), 2.6f, 150.f, 0.05f, 0.7f);
			if (Q.Style == EStyle::Sorc) Bolts(W, At + FVector(0, 0, 60), R, 4, K.Core);
		}
		return;
	}
	if (Q.Style == EStyle::Pist && Lib::FindSound("Pist_Land")) Lib::Sound(W, "Pist_Land", At, 0.6f);
	else Lib::Sound(W, Row.Sound != Id && Lib::FindSound(Id) ? Id : FName("Explosion"), At, 1.f);
	ASutureFxActor* Fx = ASutureFxActor::Make(W, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0));
	if (!Fx) return;
	const FVector Low = At - FVector(0, 0, 10);
	switch (Q.Style)
	{
	case EStyle::Pist:
	{
		// Rain of arrows made of light.
		const FLinearColor Gold(1.f, 0.7f, 0.25f);
		for (int32 i = 0; i < 9; ++i)
		{
			const FVector To = At + FRotator(0, FMath::FRandRange(0.f, 360.f), 0).Vector() * R * FMath::Sqrt(FMath::FRand());
			const float Wait = i * 0.03f;
			Lib::Beam(W, To + FVector(120, 60, 1100), To, i % 2 ? Gold : K.Main, 3.2f, 0.2f, 0.f, Wait);
			Lib::Emit(W, { .Frame = Sp::Star, .Count = 1, .At = To + FVector(0, 0, 10), .Life0 = 0.12f, .Life1 = 0.15f, .Size0 = 120.f, .Size1 = 20.f, .Delay = Wait + 0.05f, .Color = Gold });
			Lib::Emit(W, { .Frame = Sp::Streak, .Count = 5, .At = To, .Dir = FVector::UpVector, .Cone = 55.f, .Speed0 = 150.f, .Speed1 = 620.f, .Life0 = 0.2f, .Life1 = 0.5f, .Size0 = 9.f, .Size1 = 2.f, .Gravity = 1000.f, .Stretch = 0.03f, .Delay = Wait + 0.05f, .Color = Gold });
			Fx->Shape({ .Mesh = FXMESH("SM_Arrow"), .At = Fx->GetActorTransform().InverseTransformPosition(To + FVector(8, 4, 34)), .Rot = FRotator(-82, FMath::FRandRange(0.f, 360.f), 0), .Size0 = FVector(1.1f), .Size1 = FVector(1.1f), .Delay = Wait + 0.05f, .Life = 1.4f, .bSolid = true });
		}
		Ring(Fx, K, R, 0.4f, 4.f);
		Dust(W, Low, K.Dust, R * 0.8f, 5, 0.4f);
		Fx->Glow(Gold, 24.f, R * 2.5f, 0.35f);
		Lib::Shake(W, At, 0.3f);
		break;
	}
	case EStyle::Sorc:
	{
		Fx->Shape({ .Mesh = FXMESH("SM_Ball"), .Material = VOIDMAT, .At = FVector(0, 0, 120), .Size0 = FVector(1.25f), .Size1 = FVector(0.02f), .Ease = 2.f, .Life = 0.12f, .Out = 1.f, .Color = K.Main, .Core = K.Core });
		for (int32 i = 0; i < 2; ++i) Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Turn = FRotator(0, i ? -90 : 90, 0), .Size0 = FVector(0.2f), .Size1 = FVector(R / 100.f * (1.f - i * 0.3f)), .Ease = 0.35f, .Delay = 0.1f + i * 0.05f, .Life = 0.75f, .Out = 0.2f, .Erode1 = 0.9f, .Power = 6.f, .Edge = 1.3f, .TileU = 6.f, .TileV = 2.f, .Color = i ? K.Main : FLinearColor(0.38f, 0.14f, 1.f), .Core = K.Core });
		Pillar(Fx, K, R * 0.4f, 2200.f, 0.8f, 6.f, 0.1f);
		for (int32 i = 0; i < 3; ++i) Ring(Fx, K, R * (1.f + i * 0.18f), 0.6f, 7.f - i * 2.f, 0.1f + i * 0.07f);
		Fx->Mark({ .Frame = Sg::Stars, .Radius = R * 1.1f, .Life = 2.4f, .Reveal = 0.06f, .Out = 0.4f, .Turn = 80.f, .Power = 7.f, .Dark = 0.9f, .Color = K.Main, .Core = K.Core });
		Warp(Fx, R * 1.2f, 0.5f, FVector(0, 0, 60), 0.1f);
		Bolts(W, At + FVector(0, 0, 120), R * 1.1f, 14, K.Core, 0.2f);
		Lib::Emit(W, { .Frame = Sp::Star, .Count = 80, .At = At + FVector(0, 0, 100), .Speed0 = 200.f, .Speed1 = 1500.f, .Up = 200.f, .Life0 = 0.5f, .Life1 = 1.4f, .Size0 = 40.f, .Size1 = 3.f, .Gravity = 300.f, .Drag = 2.4f, .Delay = 0.1f, .Floor = float(Low.Z), .Color = K.Main });
		Fx->Glow(K.Main, 260.f, R * 4.f, 0.9f, 0.08f);
		Lib::Shake(W, At, 1.f, 2600.f);
		break;
	}
	case EStyle::Cler:
	{
		// Judgement: the sky opens on a mace the size of a tower.
		Planted(Fx, K, ARMS("SM_Mace"), 9.f, 68.f, 0.05f, 0.9f);
		Pillar(Fx, K, R * 0.85f, 2600.f, 1.f, 5.f, 0.03f);
		for (int32 i = 0; i < 2; ++i) Ring(Fx, K, R * (1.05f + i * 0.2f), 0.6f, 8.f - i * 3.f, 0.05f + i * 0.09f);
		Fx->Mark({ .Frame = Sg::Sun, .Radius = R * 1.1f, .Life = 2.2f, .Reveal = 0.05f, .Out = 0.4f, .Turn = 50.f, .Power = 8.f, .Dark = 0.4f, .Color = K.Main, .Core = K.Core });
		// Rays leave the centre in every direction.
		for (int32 i = 0; i < 12; ++i) { const FVector D = FRotator(0, i * 30.f, 0).Vector(); Lib::Beam(W, At + D * 60.f + FVector(0, 0, 30), At + D * R * 1.35f + FVector(0, 0, 30), K.Core, 4.f, 0.35f, 0.f, 0.05f); }
		Rising(W, Sp::Glow, Low, R, 70, 700.f, 20.f, K.Main, 0.4f, 1.4f);
		Lib::Emit(W, { .Frame = Sp::Feather, .Count = 34, .At = At + FVector(0, 0, 200), .Box = FVector(R * 0.5f, R * 0.5f, 150), .Speed0 = 60.f, .Speed1 = 420.f, .Life0 = 1.f, .Life1 = 2.2f, .Size0 = 30.f, .Size1 = 16.f, .Gravity = 110.f, .Drag = 1.6f, .Spin = 160.f, .Color = K.Core });
		Warp(Fx, R, 0.45f);
		Debris(W, Low, R * 0.7f, 22, 900.f);
		Fx->Glow(K.Main, 240.f, R * 4.f, 1.f);
		Lib::Shake(W, At, 1.f, 2400.f);
		break;
	}
	case EStyle::Guns:
		for (int32 i = 0; i < 2; ++i) Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Size0 = FVector(0.2f), .Size1 = FVector(R / 100.f * (0.95f - i * 0.3f)), .Ease = 0.3f, .Delay = i * 0.05f, .Life = 0.5f, .Out = 0.2f, .Erode1 = 0.95f, .Power = 8.f, .Edge = 1.6f, .TileU = 6.f, .TileV = 3.f, .Color = K.Main, .Core = K.Core });
		Fx->Mark({ .Frame = Sg::Wheel, .Radius = R, .Life = 2.f, .Reveal = 0.05f, .Out = 0.35f, .Turn = 200.f, .Power = 6.f, .Dark = 0.9f, .Color = K.Main, .Core = K.Core });
		Ring(Fx, K, R * 1.2f, 0.5f, 9.f);
		Flames(W, At + FVector(0, 0, 60), FVector(R * 0.4f, R * 0.4f, 60), 60, 150.f, 420.f, K, 0.12f);
		Lib::Emit(W, { .Frame = Sp::Gear, .Count = 26, .At = At + FVector(0, 0, 40), .Dir = FVector::UpVector, .Cone = 70.f, .Speed0 = 400.f, .Speed1 = 1300.f, .Life0 = 0.8f, .Life1 = 1.7f, .Size0 = 46.f, .Size1 = 22.f, .Gravity = 1300.f, .Spin = 700.f, .Floor = float(Low.Z + 6.f), .Color = K.Main });
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 22, .At = At + FVector(0, 0, 80), .Box = FVector(R * 0.35f, R * 0.35f, 60), .Speed0 = 100.f, .Speed1 = 420.f, .Up = 380.f, .Life0 = 1.f, .Life1 = 2.4f, .Size0 = 120.f, .Size1 = 420.f, .Drag = 1.8f, .Spin = 30.f, .Alpha = 0.6f, .Color = FLinearColor(0.035f, 0.03f, 0.028f), .bSmoke = true });
		Sparks(W, At + FVector(0, 0, 40), FVector::UpVector, K.Core, 90, 2200.f, 85.f);
		Warp(Fx, R * 1.1f, 0.4f);
		Debris(W, Low, R * 0.5f, 26, 1100.f);
		Fx->Glow(K.Main, 260.f, R * 4.f, 0.7f);
		Lib::Shake(W, At, 1.f, 2600.f);
		break;
	case EStyle::Forg:
		// Overheating: a ring of furnaces opens around the smith.
		Fx->Mark({ .Frame = Sg::Wheel, .Radius = R * 0.55f, .Life = 2.4f, .Reveal = 0.08f, .Out = 0.5f, .Turn = 220.f, .Power = 6.f, .Color = K.Main, .Core = K.Core });
		Fx->Mark({ .Frame = Sg::Cracks, .Radius = R * 1.05f, .Life = 3.f, .Reveal = 0.05f, .Out = 0.4f, .Power = 9.f, .Dark = 1.f, .Color = K.Main, .Core = K.Core });
		for (int32 i = 0; i < 9; ++i)
		{
			const FVector D = FRotator(0, i * 40.f, 0).Vector() * R * 0.72f;
			Pillar(Fx, K, 55.f, 420.f, 0.7f, 7.f, 0.05f + i * 0.03f, D);
			Flames(W, Fx->World(D) + FVector(0, 0, 40), FVector(26, 26, 20), 9, 120.f, 620.f, K, 0.4f);
		}
		Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Size0 = FVector(0.3f), .Size1 = FVector(R / 100.f), .Ease = 0.35f, .Life = 0.6f, .Out = 0.2f, .Erode1 = 0.9f, .Power = 7.f, .Edge = 1.8f, .TileU = 7.f, .TileV = 3.f, .Scroll = 1.8f, .Color = K.Main, .Core = K.Core });
		Ring(Fx, K, R * 1.2f, 0.5f, 9.f);
		Lib::Emit(W, { .Frame = Sp::SmokeA, .Count = 26, .At = At + FVector(0, 0, 50), .Circle = R * 0.4f, .Speed0 = 200.f, .Speed1 = 700.f, .Up = 260.f, .Life0 = 0.8f, .Life1 = 1.8f, .Size0 = 110.f, .Size1 = 360.f, .Drag = 2.2f, .Spin = 40.f, .Alpha = 0.4f, .Color = FLinearColor(0.2f, 0.19f, 0.18f), .bSmoke = true });
		Sparks(W, At + FVector(0, 0, 60), FVector::UpVector, K.Main, 90, 1900.f, 80.f);
		Warp(Fx, R, 0.45f);
		Debris(W, Low, R * 0.6f, 24, 900.f);
		Fx->Glow(K.Main, 260.f, R * 3.f, 0.9f);
		Lib::Shake(W, At, 1.f, 2200.f);
		break;
	case EStyle::Guer:
	{
		// The world breaks: three rings of rock and a sword as tall as the walls.
		Planted(Fx, K, ARMS("SM_Greatsword"), 3.6f, 155.f, 0.05f, 1.f, 0.f, 90.f);
		Fx->Mark({ .Frame = Sg::Cracks, .Radius = R * 1.25f, .Life = 4.f, .Reveal = 0.05f, .Out = 0.4f, .Power = 9.f, .Dark = 1.f, .Color = K.Main, .Core = K.Core });
		Spikes(Fx, R * 0.42f, 7, 0.9f, 26.f, 0.02f, 1.7f);
		Spikes(Fx, R * 0.70f, 10, 1.25f, 32.f, 0.09f, 1.6f);
		Spikes(Fx, R * 0.98f, 14, 1.6f, 38.f, 0.17f, 1.5f);
		for (int32 i = 0; i < 2; ++i) Ring(Fx, K, R * (1.1f + i * 0.25f), 0.55f, 8.f - i * 3.f, i * 0.08f);
		Fx->Shape({ .Mesh = FXMESH("SM_Dome"), .Size0 = FVector(0.2f), .Size1 = FVector(R / 105.f), .Ease = 0.3f, .Life = 0.5f, .Out = 0.2f, .Erode1 = 0.95f, .Power = 5.f, .Edge = 1.8f, .TileU = 6.f, .TileV = 2.f, .Color = K.Main, .Core = K.Core });
		Flames(W, At + FVector(0, 0, 40), FVector(R * 0.6f, R * 0.6f, 20), 60, 110.f, 520.f, K, 0.4f);
		Debris(W, Low, R, 60, 1400.f);
		Dust(W, Low, K.Dust, R * 1.2f, 26, 0.65f);
		Rising(W, Sp::Glow, Low, R, 60, 520.f, 12.f, K.Main, 1.f, 2.f);
		Warp(Fx, R * 1.1f, 0.45f);
		Fx->Glow(K.Main, 260.f, R * 3.4f, 1.f);
		Lib::Shake(W, At, 1.f, 2800.f);
		break;
	}
	default:
		Lib::Burst(W, ESutureFx::Explosion, At, K.Main, R / 100.f);
		Fx->Mark({ .Frame = K.Sigil, .Radius = R, .Life = 1.8f, .Reveal = 0.08f, .Out = 0.4f, .Turn = 60.f, .Power = 6.f, .Dark = 0.4f, .Color = K.Main, .Core = K.Core });
		Pillar(Fx, K, R * 0.5f, 900.f, 0.6f, 4.f);
		break;
	}
}
