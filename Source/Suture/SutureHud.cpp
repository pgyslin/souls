#include "SutureUI.h"
#include "SutureCinematic.h"
#include "SutureEnemy.h"
#include "SutureLife.h"
#include "SuturePlayer.h"
#include "SutureSettings.h"
#include "SutureStyle.h"
#include "SutureWorld.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "Widgets/SLeafWidget.h"

using namespace SutureUI;

/** Everything shown during play. Painted by hand each frame, from the state of the game. */
class SSutureHud : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SSutureHud) {}
	SLATE_END_ARGS()

	void Construct(const FArguments&, ASuturePlayerController* InPC)
	{
		PC = InPC;
		SetVisibility(EVisibility::HitTestInvisible);
		SetCanTick(true);
		auto Make = [](const TCHAR* Name) { return MakeShared<FInk>(Name); };
		Portrait = Make(TEXT("M_UI_Slot")); Portrait->Set("Zoom", 0.58f);
		for (TSharedPtr<FInk>& S : Slots) S = Make(TEXT("M_UI_Slot"));
		Seal = Make(TEXT("M_UI_Slot"));
		Health = Make(TEXT("M_UI_Bar"));
		Focus = Make(TEXT("M_UI_Bar")); Focus->Set("Color", FLinearColor(0.045f, 0.16f, 0.52f)); Focus->Set("Trail", 0.f);
		Stamina = Make(TEXT("M_UI_Bar")); Stamina->Set("Color", FLinearColor(0.12f, 0.36f, 0.07f)); Stamina->Set("Trail", 0.f);
		Boss = Make(TEXT("M_UI_Bar")); Boss->Set("Both", 1.f); Boss->Set("Taper", 1.4f);
		for (int32 i = 0; i < 3; ++i) { Mates[i] = Make(TEXT("M_UI_Bar")); MateIcons[i] = Make(TEXT("M_UI_Slot")); }
		Wound = Make(TEXT("M_UI_Wound"));
	}
	virtual FVector2D ComputeDesiredSize(float) const override { return FVector2D(1920, 1080); }

	virtual void Tick(const FGeometry& G, const double Now, const float Dt) override
	{
		SLeafWidget::Tick(G, Now, Dt);
		Invalidate(EInvalidateWidgetReason::Paint);
		if (!PC.IsValid()) return;
		const ASuturePlayer* P = PC->Body();
		const ASutureGameState* GS = PC->GetWorld()->GetGameState<ASutureGameState>();
		const USutureGameInstance* GI = USutureGameInstance::Get(PC.Get());
		Fps = FMath::Lerp(Fps, 1.f / FMath::Max(0.0005f, Dt), 0.06f);
		if (P)
		{
			Awake += Dt;
			const float Ratio = P->Health / FMath::Max(1.f, P->MaxHealth);
			HealthTrail = FMath::Max(Ratio, HealthTrail - Dt * 0.35f);
			const bool bWeak = P->IsAlive() && Ratio < 0.3f;
			Low = FMath::FInterpTo(Low, bWeak ? 1.f - Ratio : P->IsAlive() ? 0.f : 1.f, Dt, 3.f);
			Beat = bWeak ? Beat + Dt : 0.f;
			if (Beat > 1.05f) { Beat = 0.f; PlayUi(PC.Get(), TEXT("Low"), 0.55f); }
			if (const FSutureClassRow* Row = P->GetClassRow())
			{
				const FName Ids[2] = { Row->SkillA, Row->SkillB };
				for (int32 i = 0; i < 2; ++i)
				{
					const float Cool = P->GetCooldown(Ids[i]);
					if (Cool <= 0.f && Cooling[i] > 0.f) { Flash[i + 1] = 1.f; PlayUi(PC.Get(), TEXT("Ready"), 0.7f, i ? 1.12f : 1.f); }
					Cooling[i] = Cool;
				}
			}
			if (P->Flasks != Flasks) { if (Flasks >= 0) Flash[0] = 1.f; Flasks = P->Flasks; }
		}
		for (float& F : Flash) F = FMath::Max(0.f, F - Dt * 2.2f);
		BossTrail = GS && GS->ActiveBoss ? FMath::Max(GS->ActiveBoss->Health / FMath::Max(1.f, GS->ActiveBoss->MaxHealth), BossTrail - Dt * 0.18f) : 1.f;
		BossIn = GS && GS->ActiveBoss && !PC->GetScene() ? FMath::Min(1.f, BossIn + Dt * 1.4f) : 0.f;
		if (const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>(); PS && PS->bReady)
		{
			if (Shards < 0) { Shards = PS->Profile.Shards; ShownShards = Shards; }
			if (PS->Profile.Shards != Shards)
			{
				Gain = PS->Profile.Shards > Shards && Now - GainAt < 2.5 ? Gain + PS->Profile.Shards - Shards : PS->Profile.Shards - Shards;
				Shards = PS->Profile.Shards;
				GainAt = Now;
			}
			ShownShards = FMath::FInterpTo(ShownShards, float(Shards), Dt, 5.f);
			if (FMath::Abs(ShownShards - Shards) < 0.6f) ShownShards = float(Shards);
		}
		if (GS)
		{
			for (const FSutureQuestState& Q : GS->Quests)
			{
				const int32 Now_ = int32(Q.Stage) * 1000 + Q.Count, *Old = Seen.Find(Q.Id);
				if (Old && *Old == Now_) continue;
				if (bLooked) { ChangedAt.Add(Q.Id, Now); if (!Old || *Old / 1000 != Now_ / 1000) PlayUi(PC.Get(), TEXT("Quest"), 0.7f); }
				Seen.Add(Q.Id, Now_);
			}
			if (P) bLooked = true;
		}
		// The bars slide in when a menu closes.
		const bool bHide = PC->GetScreen() != ESutureScreen::None || !GI;
		Shown = FMath::FInterpConstantTo(Shown, bHide ? 0.f : 1.f, Dt, bHide ? 8.f : 4.f);
	}

	virtual int32 OnPaint(const FPaintArgs&, const FGeometry& G, const FSlateRect&, FSlateWindowElementList& Out, int32 Layer, const FWidgetStyle&, bool) const override
	{
		if (!PC.IsValid() || PC->GetScreen() == ESutureScreen::Cinematic) return Layer;
		FPen Pen{ Out, G, Layer };
		const FVector2f Size = FVector2f(G.GetLocalSize());
		const float U = Pen.Unit();
		const FSutureOptions& Op = USutureGameInstance::Get(PC.Get())->Save->Options;
		if (const ASutureBossScene* Scene = PC->GetScene()) { DrawScene(Pen, Size, *Scene); return Pen.Layer; }

		const float Hurt = PC->HurtFlash * (Op.bCalmFlashes ? 0.35f : 1.f);
		if (Hurt > 0.01f || Low > 0.01f)
		{
			Wound->Set("Hurt", Hurt);
			Wound->Set("Low", Low * (Op.bCalmFlashes ? 0.5f : 0.62f + 0.38f * FMath::Exp(-Beat * 4.f)));
			Pen.Brush(Wound->Brush(U), 0, 0, Size.X, Size.Y);
		}
		const ASuturePlayer* P = PC->Body();
		const ASuturePlayerState* PS = PC->GetPlayerState<ASuturePlayerState>();
		const ASutureGameState* GS = PC->GetWorld()->GetGameState<ASutureGameState>();
		if (const float Dark = 1.f - Awake / 1.6f; Dark > 0.f) Pen.Box(0, 0, Size.X, Size.Y, FLinearColor(0, 0, 0, FMath::Min(1.f, Dark * 1.4f)));
		if (Op.bShowFps) Pen.Text(FString::Printf(TEXT("%d images/s"), FMath::RoundToInt32(Fps)), Size.X - 10.f, 4.f, Body(9, EFace::Medium), Fade(Bone, 0.7f), 1.f);
		if (Shown <= 0.f) return Pen.Layer;
		Pen.Alpha = Op.UiOpacity * Shown;

		if (P && PS && P->GetClassRow())
		{
			DrawMarks(Pen, *P, GS, Op);
			DrawStatus(Pen, *P, *PS);
			DrawParty(Pen, *P);
			DrawSlots(Pen, Size, *P);
			DrawShards(Pen, Size);
			Compass.Reset();
			if (GS) DrawQuests(Pen, Size, *P, *GS, Op);
			if (Op.bCompass) DrawCompass(Pen, Size);
			if (GS) DrawVeil(Pen, Size, *P, *GS);
			DrawPrompt(Pen, Size, *P, GS);
			DrawLesson(Pen, Size);
			if (!P->IsAlive() && GS && GS->PartySize > 1) Pen.Text(TEXT("Vous reviendrez à la fin du combat"), Size.X * 0.5f, Size.Y * 0.62f, Body(15, EFace::Medium), Bone, 0.5f);
		}
		DrawSpeech(Pen, Size, Op);
		if (GS) DrawBoss(Pen, Size, *GS);
		DrawToast(Pen, Size);
		DrawBanner(Pen, Size);
		return Pen.Layer;
	}

private:
	struct FMark { float Yaw; int32 Icon; FString Letter; FLinearColor Color; float Size; float Far; };

	static FString Metres(float Cm) { return FString::Printf(TEXT("%d m"), FMath::RoundToInt32(Cm / 100.f)); }
	bool Project(const FVector& At, FVector2f& S, const FPen& Pen) const
	{
		FVector2D V;
		if (!PC->ProjectWorldLocationToScreen(At, V)) return false;
		S = FVector2f(V) / FMath::Max(0.01f, Pen.Unit());
		return true;
	}

	void DrawScene(FPen& Pen, const FVector2f& Size, const ASutureBossScene& Scene) const
	{
		const ASutureEnemy* Enemy = Scene.GetBoss();
		const FSutureEnemyRow* Row = Enemy ? Enemy->GetRow() : nullptr;
		const float H = Size.Y * 0.115f * Scene.Bars();
		Pen.Box(0, 0, Size.X, H, FLinearColor::Black);
		Pen.Box(0, Size.Y - H, Size.X, H, FLinearColor::Black);
		if (const float A = Scene.Name(); Row && A > 0.f)
		{
			const TCHAR* Rank[] = { TEXT(""), TEXT("GARDIEN DU PREMIER SCEAU"), TEXT("GARDIENNE DU DEUXIÈME SCEAU"), TEXT("GARDIEN DU TROISIÈME SCEAU"), TEXT("CELUI QUI A TOUT MANGÉ"), TEXT("GARDIEN DU SCEAU DE BRONZE"), TEXT("GARDIENS DU SCEAU DE PIERRE"), TEXT("GARDIEN DU SCEAU DE CHAIR"), TEXT("GARDIEN DU SCEAU DE SEL"), TEXT("GARDIEN DU SCEAU DES EAUX"), TEXT("GARDIEN DU SCEAU DES HEURES") };
			FString Main, Rest;
			if (!Row->DisplayName.Split(TEXT(", "), &Main, &Rest)) Main = Row->DisplayName;
			const int32 S = FMath::Clamp(Row->Seal, 0, 10);
			const FLinearColor C = Row->Color.GetClamped(0.f, 1.f);
			const float X = Size.X * 0.075f - 40.f * (1.f - A), Y = Size.Y * 0.60f;
			Pen.Ink(TEXT("M_UI_Brush"), X - 210.f, Y - 74.f, Size.X * 0.80f, 268.f, FLinearColor(0, 0, 0, A));
			Seal->Set("Frame", float(IconOf(FName(*FString::Printf(TEXT("Seal%d"), FMath::Max(1, S)))))); Seal->Set("Color", C);
			Pen.Brush(Seal->Brush(Pen.Unit()), X, Y + 4.f, 92.f, 92.f, C.CopyWithNewOpacity(A));
			const float Tx = X + 112.f;
			Pen.Text(Rank[S], Tx + 4.f, Y - 14.f, Body(13, EFace::Bold), C.CopyWithNewOpacity(A));
			int32 Fs = 64;
			while (Fs > 30 && Measure(Main.ToUpper(), Title(Fs)) > Size.X * 0.56f) Fs -= 2;
			Pen.Text(Main.ToUpper(), Tx, Y + (64 - Fs) * 1.2f, Title(Fs), FLinearColor(0.95f, 0.89f, 0.76f, A));
			Pen.Ink(TEXT("M_UI_Seam"), Tx - Size.X * 0.22f, Y + 90.f, Size.X * 0.86f, 14.f, C.CopyWithNewOpacity(A));
			if (!Rest.IsEmpty()) Pen.Text(Rest.Left(1).ToUpper() + Rest.Mid(1), Tx + 4.f, Y + 106.f, Title(21), Bone.CopyWithNewOpacity(A));
			Pen.Text(Row->Title, Tx + 4.f, Y + (Rest.IsEmpty() ? 108.f : 140.f), Body(16, EFace::Italic), (Dim * 1.7f).CopyWithNewOpacity(A));
		}
		if (Scene.CanSkip()) Pen.Rich(TEXT("{Dodge}  passer"), Size.X - 40.f, 30.f, Body(12), Dim.CopyWithNewOpacity(Scene.Bars()), 22.f, 1.f);
	}

	void DrawStatus(FPen& Pen, const ASuturePlayer& P, const ASuturePlayerState& PS) const
	{
		const FSutureClassRow* Row = P.GetClassRow();
		const float X = 30.f - 60.f * (1.f - Shown), Y = 26.f, U = Pen.Unit(), Ratio = P.Health / FMath::Max(1.f, P.MaxHealth);
		const FLinearColor C = Row->Color.GetClamped(0.f, 1.f);
		const float Bx = X + 84.f;
		Pen.Text(PS.Profile.Name, Bx + 2.f, Y - 4.f, Body(12, EFace::Bold), Bone);
		Health->Set("Color", FMath::Lerp(FLinearColor(0.46f, 0.022f, 0.016f), FLinearColor(0.62f, 0.04f, 0.02f), Low)); Health->Set("Fill", Ratio); Health->Set("Trail", HealthTrail); Health->Set("Alarm", Ratio < 0.3f && P.IsAlive() ? 0.5f : 0.f);
		Focus->Set("Fill", P.Focus / FMath::Max(1.f, P.MaxFocus)); Stamina->Set("Fill", P.Stamina / FMath::Max(1.f, P.MaxStamina));
		Pen.Brush(Health->Brush(U), Bx - 6.f, Y + 14.f, FMath::Clamp(P.MaxHealth * 1.75f, 210.f, 430.f), 21.f, Gold);
		Pen.Brush(Focus->Brush(U), Bx - 3.f, Y + 36.f, FMath::Clamp(P.MaxFocus * 1.75f, 150.f, 360.f), 13.f, Gold);
		Pen.Brush(Stamina->Brush(U), Bx - 6.f, Y + 50.f, FMath::Clamp(P.MaxStamina * 1.75f, 170.f, 390.f), 13.f, Gold);
		Portrait->Set("Frame", float(IconOf(PS.Profile.Class))); Portrait->Set("Color", C); Portrait->Set("Usable", P.IsAlive() ? 1.f : 0.f);
		Portrait->Set("Level", FMath::Clamp(float(PS.Profile.Shards) / FMath::Max(1, PS.Profile.NextCost()), 0.f, 1.f));
		Pen.Brush(Portrait->Brush(U), X, Y - 4.f, 82.f, 82.f, Gold);
		// Level, on a small plate under the medallion.
		const FString Level = FString::FromInt(PS.Profile.Level());
		const float W = FMath::Max(26.f, Measure(Level, Title(12)) + 16.f);
		Pen.Brush(Round(), X + 41.f - W * 0.5f, Y + 64.f, W, 19.f);
		Pen.Text(Level, X + 41.f, Y + 64.5f, Title(12), Bone, 0.5f);
	}

	void DrawParty(FPen& Pen, const ASuturePlayer& Me) const
	{
		float Y = 124.f;
		int32 i = 0;
		for (TActorIterator<ASuturePlayer> It(PC->GetWorld()); It && i < 3; ++It)
		{
			const ASuturePlayerState* MS = It->GetPlayerState<ASuturePlayerState>();
			if (*It == &Me || !MS || !It->GetClassRow()) continue;
			const bool bAlive = It->IsAlive();
			MateIcons[i]->Set("Frame", float(IconOf(MS->Profile.Class))); MateIcons[i]->Set("Color", It->GetClassRow()->Color.GetClamped(0.f, 1.f)); MateIcons[i]->Set("Usable", bAlive ? 1.f : 0.f);
			Mates[i]->Set("Fill", It->Health / FMath::Max(1.f, It->MaxHealth)); Mates[i]->Set("Trail", 0.f);
			Pen.Text(MS->Profile.Name + (bAlive ? TEXT("") : TEXT(", dévoré")), 78.f, Y - 1.f, Body(11, EFace::Medium), bAlive ? Bone : Alarm);
			Pen.Brush(Mates[i]->Brush(Pen.Unit()), 72.f, Y + 15.f, 170.f, 11.f, Gold);
			Pen.Brush(MateIcons[i]->Brush(Pen.Unit()), 38.f, Y - 6.f, 40.f, 40.f, Gold);
			Y += 44.f;
			++i;
		}
	}

	void DrawSlots(FPen& Pen, const FVector2f& Size, const ASuturePlayer& P) const
	{
		const FSutureClassRow* Row = P.GetClassRow();
		const float U = Pen.Unit(), Cy = Size.Y - 84.f + 50.f * (1.f - Shown);
		float X = 34.f;
		auto Slot = [&](int32 i, FName Command, int32 Icon, float D, float Cool, float Max, bool bUsable, const FLinearColor& C, const FString& Count)
		{
			FInk& S = *Slots[i];
			S.Set("Frame", float(Icon)); S.Set("Cool", Max > 0.f ? FMath::Clamp(Cool / Max, 0.f, 1.f) : 0.f); S.Set("Usable", bUsable ? 1.f : 0.f); S.Set("Color", C.GetClamped(0.f, 1.f)); S.Set("Flash", Flash[i]);
			const float Grow = D * 0.10f * Flash[i];
			Pen.Brush(S.Brush(U), X - Grow, Cy - D * 0.5f - Grow, D + Grow * 2.f, D + Grow * 2.f, Gold);
			if (Cool > 0.f) Pen.Text(FString::Printf(TEXT("%.0f"), FMath::CeilToFloat(Cool)), X + D * 0.5f, Cy - 15.f, Title(18), Bone, 0.5f);
			if (!Count.IsEmpty()) { Pen.Brush(Round(), X + D - 25.f, Cy - D * 0.5f - 1.f, 22.f, 22.f); Pen.Text(Count, X + D - 14.f, Cy - D * 0.5f - 0.5f, Body(13, EFace::Bold), P.Flasks > 0 ? Bone : Alarm, 0.5f); }
			float W = 0.f;
			const TArray<FKey> Keys = KeysOf(Command);
			for (const FKey& K : Keys) W += FPen::KeyWidth(K, 24.f);
			float Kx = X + D * 0.5f - W * 0.5f;
			for (const FKey& K : Keys) Kx += Pen.Key(K, Kx, Cy + D * 0.5f + 11.f, 24.f);
			X += D + 14.f;
		};
		Slot(0, "Heal", IconOf("Flask"), 66.f, 0.f, 0.f, P.Flasks > 0, FLinearColor(1.f, 0.42f, 0.10f), FString::FromInt(P.Flasks));
		const FName Ids[2] = { Row->SkillA, Row->SkillB }, Commands[2] = { "SkillA", "SkillB" };
		for (int32 i = 0; i < 2; ++i) if (const FSutureAttackRow* A = USutureData::Get(PC.Get())->Attack(Ids[i])) Slot(i + 1, Commands[i], IconOf(Ids[i]), 76.f, P.GetCooldown(Ids[i]), A->Cooldown, P.Focus >= A->Focus, A->Color, FString());
	}

	void DrawShards(FPen& Pen, const FVector2f& Size) const
	{
		const FString S = FString::FromInt(FMath::RoundToInt32(ShownShards));
		const float X = Size.X - 34.f, Y = Size.Y - 66.f + 50.f * (1.f - Shown), W = Measure(S, Title(21));
		Pen.Ink(TEXT("M_UI_Brush"), X - W - 96.f, Y - 14.f, W + 140.f, 58.f, FLinearColor(0, 0, 0, 0.8f));
		Pen.Text(S, X, Y, Title(21), Bone, 1.f);
		Pen.Icon(IconOf("Shard"), X - W - 32.f, Y + 2.f, 25.f, FLinearColor(0.62f, 0.86f, 1.f));
		const float Age = float(FSlateApplication::Get().GetCurrentTime() - GainAt);
		if (Gain != 0 && Age < 2.6f) Pen.Text(FString::Printf(TEXT("%+d"), Gain), X, Y - 24.f - 8.f * FMath::Min(1.f, Age * 2.f), Title(15), (Gain > 0 ? Gold : Dim).CopyWithNewOpacity(FMath::Clamp((2.6f - Age) / 0.7f, 0.f, 1.f)), 1.f);
	}

	void DrawMarks(FPen& Pen, const ASuturePlayer& P, const ASutureGameState* GS, const FSutureOptions& Op) const
	{
		const FVector2f Size = FVector2f(Pen.G.GetLocalSize());
		if (P.IsAlive() && !P.GetLockTarget() && P.GetClassRow()->bRanged)
		{
			const float X = Size.X * 0.5f, Y = Size.Y * 0.5f;
			const FLinearColor C(1.f, 0.94f, 0.82f, 0.75f), K(0, 0, 0, 0.45f);
			for (int32 i = 0; i < 2; ++i)
			{
				const FLinearColor& Q = i ? C : K;
				const float O = i ? 0.f : 1.f;
				Pen.Box(X - 12 + O, Y - 0.8f + O, 7, 1.6f, Q); Pen.Box(X + 5 + O, Y - 0.8f + O, 7, 1.6f, Q); Pen.Box(X - 0.8f + O, Y - 12 + O, 1.6f, 7, Q); Pen.Box(X - 0.8f + O, Y + 5 + O, 1.6f, 7, Q);
			}
			Pen.Box(X - 1.f, Y - 1.f, 2.f, 2.f, C);
		}
		for (TActorIterator<ASutureEnemy> It(PC->GetWorld()); It; ++It)
		{
			if (!It->IsAlive() || It->bDormant) continue;
			const bool bLocked = P.GetLockTarget() == *It, bBoss = It->GetRow() && It->GetRow()->bBoss;
			FVector2f S;
			if (bLocked && Project(It->GetAimLocation(), S, Pen)) Pen.Ink(TEXT("M_UI_Lock"), S.X - 17.f, S.Y - 17.f, 34.f, 34.f, FLinearColor(1.f, 0.62f, 0.26f));
			const float Far = FVector::Dist(It->GetActorLocation(), P.GetActorLocation());
			if (!Op.bEnemyBars || bBoss || (!bLocked && It->Health >= It->MaxHealth) || Far > 2600.f) continue;
			if (!Project(It->GetActorLocation() + FVector(0, 0, It->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 24.f), S, Pen)) continue;
			const bool bElite = It->MaxHealth > 450.f && It->EnemyId != "Pantin";
			const float W = bElite ? 150.f : 88.f, H = bElite ? 6.f : 4.5f, Ratio = FMath::Clamp(It->Health / FMath::Max(1.f, It->MaxHealth), 0.f, 1.f);
			if (bElite && It->GetRow()) Pen.Text(It->GetRow()->DisplayName, S.X, S.Y - 21.f, Title(12), Bone, 0.5f);
			Pen.Box(S.X - W * 0.5f - 1.5f, S.Y - 1.5f, W + 3.f, H + 3.f, FLinearColor(0.01f, 0.008f, 0.01f, 0.85f));
			Pen.Box(S.X - W * 0.5f, S.Y, W * Ratio, H, FLinearColor(0.60f, 0.035f, 0.02f));
			Pen.Box(S.X - W * 0.5f, S.Y, W * Ratio, H * 0.4f, FLinearColor(1.f, 0.35f, 0.2f, 0.35f));
		}
		// Sign above the people who have a quest to give or to close.
		if (GS && PC->Speech.IsEmpty()) for (TActorIterator<ASutureNpc> It(PC->GetWorld()); It; ++It)
		{
			const float D = FVector::Dist(It->GetActorLocation(), P.GetActorLocation());
			if (D > 3500.f || !PC->LineOfSightTo(*It)) continue;
			const FName Quest = GS->QuestOf(It->NpcId);
			const ESutureQuestStage Stage = GS->QuestStage(Quest);
			FVector2f S;
			if (Quest.IsNone() || Stage == ESutureQuestStage::Active || !Project(It->GetActorLocation() + FVector(0, 0, 135), S, Pen)) continue;
			const FSutureQuestRow* Told = USutureData::Get(PC.Get())->Quest(Quest);
			const FLinearColor C = Told && Told->bMain ? Ember : Side;
			const float Bob = 3.f * FMath::Sin(PC->GetWorld()->GetTimeSeconds() * 2.4f), K = D < 1500.f ? 1.f : 0.72f;
			Pen.Text(Stage == ESutureQuestStage::Ready ? TEXT("?") : TEXT("!"), S.X, S.Y - 34.f * K + Bob, Title(FMath::RoundToInt32(27 * K)), C, 0.5f);
		}
	}

	void DrawPrompt(FPen& Pen, const FVector2f& Size, const ASuturePlayer& P, const ASutureGameState* GS) const
	{
		if (!P.IsAlive() || P.IsBusy() || !PC->Speech.IsEmpty()) return;
		// The same order of priority as ASuturePlayer::Interact().
		FString Prompt;
		if (const ASutureFind* F = P.FindObject()) Prompt = F->Prompt;
		else if (const ASutureNpc* N = P.FindNpc()) Prompt = N->GetRow() ? TEXT("Parler : ") + N->GetRow()->DisplayName : FString();
		else if (const ASutureAnchor* A = P.FindAnchor(); A && !(GS && GS->bInCombat)) Prompt = TEXT("Se reposer : ") + A->DisplayName;
		if (Prompt.IsEmpty()) return;
		const FString S = TEXT("{Interact}   ") + Prompt;
		const FSlateFontInfo F = Body(16, EFace::Medium);
		const float W = Pen.Rich(S, 0, 0, F, Bone, 30.f, 0.f, false) + 190.f, Y = Size.Y * 0.745f;
		Pen.Ink(TEXT("M_UI_Brush"), (Size.X - W) * 0.5f, Y - 30.f, W, 60.f, FLinearColor::Black);
		Pen.Rich(S, Size.X * 0.5f, Y, F, Bone, 30.f, 0.5f);
	}

	void DrawQuests(FPen& Pen, const FVector2f& Size, const ASuturePlayer& P, const ASutureGameState& GS, const FSutureOptions& Op) const
	{
		const UWorld* World = PC->GetWorld();
		const USutureData* Data = USutureData::Get(World);
		const double Now = FSlateApplication::Get().GetCurrentTime();
		const bool bFull = PC->bJournal, bDraw = Op.bJournal || bFull;
		const float W = bFull ? 360.f : 290.f, X = Size.X - W - 30.f + 70.f * (1.f - Shown);
		float Y = 34.f;
		auto YawTo = [&](const FVector& At) { return float((At - P.GetActorLocation()).Rotation().Yaw); };
		auto Far = [&](const FVector& At) { return float(FVector::Dist2D(At, P.GetActorLocation())); };
		if (!GS.bVictory) for (TActorIterator<ASutureArena> It(World); It; ++It)
		{
			if (GS.HasSeal(It->Seal) || It->IsSealed()) continue;
			if (GS.Quests.ContainsByPredicate([&](const FSutureQuestState& Q) { const FSutureQuestRow* R = Data->Quest(Q.Id); return R && R->bMain && Q.Stage == ESutureQuestStage::Active && R->Target == It->BossId; })) continue;
			Compass.Add({ YawTo(It->GetActorLocation()), IconOf(FName(*FString::Printf(TEXT("Seal%d"), It->Seal))), FString(), Alarm, 17.f, Far(It->GetActorLocation()) });
		}
		FVector Goal;
		if (PC->Tutorial && PC->Tutorial->Goal(Goal)) Compass.Add({ YawTo(Goal), IconOf("Thread"), FString(), Side, 19.f, Far(Goal) });

		auto NameOf = [&](FName Npc) { const FSutureNpcRow* R = Data->Npc(Npc); return R ? R->DisplayName : FString(TEXT("?")); };
		int32 Sides = 0;
		auto Entry = [&](const FSutureQuestRow& Quest, FName Id, const FString& Objective, const FString& Hint, const AActor* At)
		{
			const FLinearColor C = Quest.bMain ? Ember : Side;
			if (At) Compass.Add({ YawTo(At->GetActorLocation()), IconOf(Quest.bMain ? "Quest" : "Map"), FString(), C, Quest.bMain ? 21.f : 17.f, Far(At->GetActorLocation()) });
			if (!bDraw || (!Quest.bMain && !bFull && ++Sides > 2)) return;
			const double* Changed = ChangedAt.Find(Id);
			const float Age = Changed ? float(Now - *Changed) : 100.f, Glow = FMath::Clamp(1.f - Age / 1.6f, 0.f, 1.f);
			const TArray<FString> Lines = Wrap(Objective, Body(13, EFace::Medium), W - 34.f);
			const TArray<FString> More = !Hint.IsEmpty() && (bFull || Age < 18.f) ? Wrap(Hint, Body(12, EFace::Medium), W - 34.f) : TArray<FString>();
			const float H = 30.f + Lines.Num() * 18.f + More.Num() * 16.f + (Quest.bMain ? 14.f : 0.f) + 8.f;
			Pen.Ink(TEXT("M_UI_Brush"), X - 90.f, Y - 34.f, W + 260.f, H + (More.Num() ? 92.f : 62.f), FMath::Lerp(FLinearColor(0, 0, 0, bFull ? 1.f : 0.9f), FLinearColor(C.R * 0.25f, C.G * 0.25f, C.B * 0.25f, 1.f), Glow));
			Pen.Icon(IconOf(Quest.bMain ? "Quest" : "Map"), X, Y + (Quest.bMain ? 10.f : 0.f), 24.f, C);
			if (Quest.bMain) { Pen.Text(TEXT("QUÊTE PRINCIPALE"), X + 34.f, Y - 2.f, Body(9, EFace::Bold), Dim * 1.6f); if (At) Pen.Text(Metres(Far(At->GetActorLocation())), X + W, Y - 4.f, Body(12, EFace::Medium), Dim * 1.6f, 1.f); Y += 13.f; }
			int32 Large = Quest.bMain ? 16 : 14;
			while (Large > 10 && Measure(Quest.DisplayName, Title(Large)) > W - 34.f) --Large;
			Pen.Text(Quest.DisplayName, X + 34.f, Y - 1.f, Title(Large), FMath::Lerp(Quest.bMain ? FLinearColor(1.f, 0.72f, 0.40f) : Bone, FLinearColor::White, Glow));
			Y += Quest.bMain ? 25.f : 22.f;
			for (const FString& L : Lines) { Pen.Text(L, X + 34.f, Y, Body(13, EFace::Medium), Bone); Y += 18.f; }
			for (const FString& L : More) { Pen.Text(L, X + 34.f, Y, Body(12, EFace::Medium), FLinearColor(0.80f, 0.62f, 0.42f)); Y += 16.f; }
			Y += 16.f;
		};
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			for (const FSutureQuestState& Q : GS.Quests)
			{
				const FSutureQuestRow* Quest = Data->Quest(Q.Id);
				if (!Quest || Quest->bMain != (Pass == 0) || (Q.Stage != ESutureQuestStage::Active && Q.Stage != ESutureQuestStage::Ready)) continue;
				const AActor* Best = nullptr;
				auto Try = [&](const AActor* A) { if (!Best || FVector::Dist(A->GetActorLocation(), P.GetActorLocation()) < FVector::Dist(Best->GetActorLocation(), P.GetActorLocation())) Best = A; };
				if (Q.Stage == ESutureQuestStage::Ready)
				{
					for (TActorIterator<ASutureNpc> It(World); It; ++It) if (It->NpcId == Quest->End()) Try(*It);
					Entry(*Quest, Q.Id, Quest->Type == ESutureQuestType::Talk ? Quest->Objective : TEXT("Allez voir : ") + NameOf(Quest->End()), FString(), Best);
					continue;
				}
				if (Quest->Type == ESutureQuestType::Find) { for (TActorIterator<ASutureFind> It(World); It; ++It) if (It->QuestId == Q.Id && It->CanTake()) Try(*It); }
				else
				{
					// Arenas are known everywhere, even when the boss is too far away to be sent to this machine.
					for (TActorIterator<ASutureArena> It(World); It; ++It) if (It->BossId == Quest->Target) Try(*It);
					if (!Best) for (TActorIterator<ASutureEnemy> It(World); It; ++It) if (It->EnemyId == Quest->Target && It->IsAlive()) Try(*It);
				}
				FString Hint = Quest->Hint;
				if (!Best && World->GetNetMode() != NM_Client && Quest->Type != ESutureQuestType::Find) Hint = TEXT("Il n'en reste plus. Reposez-vous à une Ancre : ils reviendront.");
				Entry(*Quest, Q.Id, Quest->Count > 1 ? FString::Printf(TEXT("%s   %d / %d"), *Quest->Objective, Q.Count, Quest->Count) : Quest->Objective, Hint, Best);
			}
			// Nobody has given the next step yet: say who will.
			if (const FSutureQuestRow* Next = Pass == 0 && !GS.bVictory ? Data->Quest(GS.NextMain()) : nullptr)
			{
				const AActor* At = nullptr;
				for (TActorIterator<ASutureNpc> It(World); It; ++It) if (It->NpcId == Next->Giver) At = *It;
				Entry(*Next, GS.NextMain(), TEXT("Parlez à : ") + NameOf(Next->Giver), FString(), At);
			}
		}
		if (bDraw && !bFull && Sides > 2) Pen.Rich(FString::Printf(TEXT("{Journal}   %d autres quêtes"), Sides - 2), Size.X - 30.f, Y + 6.f, Body(12), Dim * 1.4f, 20.f, 1.f);
	}

	void DrawCompass(FPen& Pen, const FVector2f& Size) const
	{
		const float Yaw = PC->GetControlRotation().Yaw, W = 460.f, Cx = Size.X * 0.5f, Y = 26.f - 40.f * (1.f - Shown);
		Pen.Ink(TEXT("M_UI_Brush"), Cx - W * 0.62f, Y - 13.f, W * 1.24f, 46.f, FLinearColor(0, 0, 0, 0.92f));
		Pen.Ink(TEXT("M_UI_Seam"), Cx - W * 0.56f, Y + 17.f, W * 1.12f, 12.f, Gold);
		auto Place = [&](float At, float& X, float& A) { const float D = FMath::FindDeltaAngleDegrees(Yaw, At); X = Cx + D / 65.f * W * 0.5f; A = FMath::Clamp((65.f - FMath::Abs(D)) / 18.f, 0.f, 1.f); return A > 0.f; };
		float X, A;
		for (int32 i = 0; i < 24; ++i)
		{
			if (!Place(i * 15.f, X, A) || i % 6 == 0) continue;
			const float H = i % 3 == 0 ? 8.f : 5.f;
			Pen.Box(X - 0.6f, Y + 12.f - H, 1.2f, H, Fade(Dim, A * 0.9f));
		}
		static const TCHAR* Letters[4] = { TEXT("N"), TEXT("E"), TEXT("S"), TEXT("O") };
		for (int32 i = 0; i < 4; ++i) if (Place(i * 90.f, X, A)) Pen.Text(Letters[i], X, Y - 7.f, Title(14), Fade(i ? Bone : FLinearColor(1.f, 0.85f, 0.55f), A), 0.5f);
		// The mark closest to the middle gives its distance.
		const FMark* Aim = nullptr;
		for (const FMark& M : Compass)
		{
			// A goal behind the player stays at the end of the band.
			const float D = FMath::FindDeltaAngleDegrees(Yaw, M.Yaw), C = FMath::Clamp(D, -62.f, 62.f);
			X = Cx + C / 65.f * W * 0.5f;
			Pen.Icon(M.Icon, X - M.Size * 0.5f, Y + 4.f - M.Size * 0.5f, M.Size, Fade(M.Color, FMath::Abs(D) > 62.f ? 0.45f : 1.f));
			if (FMath::Abs(D) < 9.f && (!Aim || FMath::Abs(D) < FMath::Abs(FMath::FindDeltaAngleDegrees(Yaw, Aim->Yaw)))) Aim = &M;
		}
		if (Aim) Pen.Text(Metres(Aim->Far), Cx + FMath::FindDeltaAngleDegrees(Yaw, Aim->Yaw) / 65.f * W * 0.5f, Y + 27.f, Body(12, EFace::Bold), Fade(Bone, 0.95f), 0.5f);
	}

	void DrawVeil(FPen& Pen, const FVector2f& Size, const ASuturePlayer& P, const ASutureGameState& GS) const
	{
		for (TActorIterator<ASutureArena> It(PC->GetWorld()); It; ++It)
		{
			if (!It->IsSealed() || FVector::Dist2D(It->GetActorLocation(), P.GetActorLocation()) > It->Radius + 700.f) continue;
			const FSutureQuestRow* Veil = USutureData::Get(PC.Get())->Quest(GS.VeilOf(It->BossId));
			const float Y = Size.Y * 0.62f;
			Pen.Ink(TEXT("M_UI_Brush"), Size.X * 0.5f - 330.f, Y - 26.f, 660.f, 118.f, FLinearColor::Black);
			Pen.Icon(IconOf("Lock"), Size.X * 0.5f - 13.f, Y - 14.f, 26.f, Ember);
			Pen.Text(TEXT("LE VOILE EST FERMÉ"), Size.X * 0.5f, Y + 13.f, Title(22), Ember, 0.5f);
			Pen.Text(It->bNeedsSeals && !GS.AllSeals() ? FString(TEXT("Les autres sceaux le retiennent. Brisez-les d'abord.")) : Veil ? TEXT("Il s'ouvrira après la quête : ") + Veil->DisplayName : FString(), Size.X * 0.5f, Y + 45.f, Body(14, EFace::Medium), Bone, 0.5f);
		}
	}

	void DrawToast(FPen& Pen, const FVector2f& Size) const
	{
		const float Since = PC->GetWorld()->GetTimeSeconds() - PC->ItemStart;
		if (Since >= 3.f) return;
		const float A = FMath::Clamp(Since / 0.25f, 0.f, 1.f) * FMath::Clamp((3.f - Since) / 0.6f, 0.f, 1.f), W = Measure(PC->ItemText, Title(18)) + 260.f, Y = Size.Y * 0.655f - 10.f * FMath::Min(1.f, Since * 3.f);
		Pen.Ink(TEXT("M_UI_Brush"), (Size.X - W) * 0.5f, Y - 17.f, W, 62.f, FLinearColor(0.03f, 0.013f, 0.004f, A));
		Pen.Text(PC->ItemText, Size.X * 0.5f, Y, Title(18), FLinearColor(1.f, 0.72f, 0.40f, A), 0.5f);
	}

	void DrawLesson(FPen& Pen, const FVector2f& Size) const
	{
		const USutureTutorial* L = PC->Tutorial;
		if (!L || !L->IsRunning() || !PC->Speech.IsEmpty()) return;
		const float W = 540.f, X = (Size.X - W) * 0.5f, Y = 84.f - 30.f * (1.f - Shown), Glow = FMath::Clamp(1.f - L->SinceStep() / 0.9f, 0.f, 1.f);
		const TArray<FString> Lines = Wrap(L->Text(), Body(14, EFace::Medium), W - 56.f);
		const float H = 100.f + Lines.Num() * 19.f;
		Pen.Ink(TEXT("M_UI_Panel"), X, Y, W, H, FMath::Lerp(Gold, FLinearColor(1.f, 0.9f, 0.7f), Glow));
		if (Glow > 0.f) Pen.Box(X + 12, Y + 12, W - 24, H - 24, FLinearColor(1.f, 0.55f, 0.15f, 0.16f * Glow));
		Pen.Text(L->Title(), X + 28.f, Y + 17.f, Title(18), Bone);
		Pen.Text(FString::Printf(TEXT("%d / %d"), L->GetStep() + 1, L->GetStepCount()), X + W - 28.f, Y + 22.f, Body(12, EFace::Medium), Dim * 1.4f, 1.f);
		float Ly = Y + 45.f;
		for (const FString& S : Lines) { Pen.Text(S, X + 28.f, Ly, Body(14, EFace::Medium), Bone); Ly += 19.f; }
		Pen.Rich(L->Keys(), X + 28.f, Ly + 19.f, Body(14, EFace::Bold), Ember, 28.f);
		Pen.Box(X + W - 190.f, Ly + 18.f, 162.f, 3.f, FLinearColor(0.05f, 0.04f, 0.035f));
		Pen.Box(X + W - 190.f, Ly + 18.f, 162.f * L->Progress(), 3.f, Ember);
	}

	void DrawSpeech(FPen& Pen, const FVector2f& Size, const FSutureOptions& Op) const
	{
		if (PC->Speech.IsEmpty() || !PC->Speech.IsValidIndex(PC->SpeechLine)) return;
		const FSutureNpcRow* Who = PC->Speaker.IsValid() ? PC->Speaker->GetRow() : nullptr;
		const FSlateFontInfo F = Body(FMath::RoundToInt32(16 * Op.SubtitleScale), EFace::Medium);
		const float Step = 23.f * Op.SubtitleScale, W = 800.f;
		const TArray<FString> Lines = Wrap(PC->Speech[PC->SpeechLine], F, W - 76.f);
		const float H = 92.f + FMath::Max(2, Lines.Num()) * Step, X = (Size.X - W) * 0.5f, Y = Size.Y - H - 128.f;
		Pen.Ink(TEXT("M_UI_Panel"), X, Y, W, H, Gold);
		if (Who)
		{
			const float N = Measure(Who->DisplayName, Title(17));
			Pen.Ink(TEXT("M_UI_Brush"), X - 20.f, Y - 22.f, N + 150.f, 50.f, FLinearColor::Black);
			Pen.Icon(IconOf("Talk"), X + 22.f, Y - 8.f, 22.f, Ember);
			Pen.Text(Who->DisplayName, X + 52.f, Y - 9.f, Title(17), FLinearColor(1.f, 0.72f, 0.40f));
		}
		// The line appears letter by letter.
		int32 Left = int32((PC->GetWorld()->GetTimeSeconds() - PC->SpeechStart) * 60.f);
		float Ly = Y + 36.f;
		for (const FString& L : Lines) { if (Left <= 0) break; Pen.Text(L.Left(Left), X + 38.f, Ly, F, Bone); Left -= L.Len(); Ly += Step; }
		Pen.Rich(PC->SpeechLine + 1 < PC->Speech.Num() ? TEXT("{Interact}   suite") : TEXT("{Interact}   fin"), X + W - 28.f, Y + H - 28.f, Body(13), Dim * 1.5f, 24.f, 1.f);
		for (int32 i = 0; i < PC->Speech.Num() && PC->Speech.Num() > 1; ++i) Pen.Box(X + 38.f + i * 12.f, Y + H - 30.f, 6.f, 3.f, i <= PC->SpeechLine ? Ember : Fade(Dim, 0.6f));
	}

	void DrawBoss(FPen& Pen, const FVector2f& Size, const ASutureGameState& GS) const
	{
		const ASutureEnemy* E = GS.ActiveBoss;
		const FSutureEnemyRow* Row = E ? E->GetRow() : nullptr;
		if (!Row || E->Health <= 0.f || !PC->Speech.IsEmpty()) return;
		const float W = FMath::Min(640.f, Size.X * 0.48f), X = (Size.X - W) * 0.5f, Y = Size.Y - 82.f + 40.f * (1.f - BossIn), Ratio = E->Health / FMath::Max(1.f, E->MaxHealth);
		const float Old = Pen.Alpha;
		Pen.Alpha *= BossIn;
		const FLinearColor C = Row->Color.GetClamped(0.f, 1.f);
		Pen.Ink(TEXT("M_UI_Brush"), X - 90.f, Y - 46.f, W + 180.f, 98.f, FLinearColor(0, 0, 0, 0.9f));
		Boss->Set("Color", FMath::Lerp(FLinearColor(0.50f, 0.022f, 0.014f), C * 0.5f, 0.18f)); Boss->Set("Fill", Ratio * FMath::SmoothStep(0.15f, 1.f, BossIn)); Boss->Set("Trail", BossTrail); Boss->Set("Mark1", Row->Phase2At); Boss->Set("Mark2", Row->Phase3At);
		Pen.Brush(Boss->Brush(Pen.Unit()), X, Y, W, 22.f, Gold);
		Pen.Text(Row->DisplayName, Size.X * 0.5f, Y - 28.f, Title(18), FLinearColor(0.94f, 0.87f, 0.73f), 0.5f);
		Seal->Set("Frame", float(IconOf(FName(*FString::Printf(TEXT("Seal%d"), FMath::Clamp(Row->Seal, 1, 10)))))); Seal->Set("Color", C); Seal->Set("Usable", 1.f);
		Pen.Brush(Seal->Brush(Pen.Unit()), X - 40.f, Y - 15.f, 52.f, 52.f, Gold);
		if (const ASutureEnemy* S = GS.SecondBoss; S && S->GetRow() && S->Health > 0.f)
		{
			// The companion: a thinner bar above, with its own name.
			const float Up = Y - 66.f, Share = S->Health / FMath::Max(1.f, S->MaxHealth);
			Pen.Text(S->GetRow()->DisplayName, Size.X * 0.5f, Up - 22.f, Title(15), FLinearColor(0.94f, 0.87f, 0.73f), 0.5f);
			Pen.Box(X + 40.f, Up, W - 80.f, 10.f, FLinearColor(0.f, 0.f, 0.f, 0.75f));
			Pen.Box(X + 41.f, Up + 1.f, (W - 82.f) * Share, 8.f, FMath::Lerp(FLinearColor(0.50f, 0.022f, 0.014f), S->GetRow()->Color.GetClamped(0.f, 1.f) * 0.5f, 0.35f));
		}
		Pen.Alpha = Old;
	}

	void DrawBanner(FPen& Pen, const FVector2f& Size) const
	{
		const float Age = PC->GetWorld()->GetTimeSeconds() - PC->BannerStart;
		if (Age >= 5.f || PC->BannerTitle.IsEmpty()) return;
		const bool bDeath = PC->BannerTitle == TEXT("DÉVORÉ");
		const float A = FMath::Clamp(Age / 0.7f, 0.f, 1.f) * FMath::Clamp((5.f - Age) / 1.2f, 0.f, 1.f), E = 1.f - FMath::Pow(1.f - FMath::Clamp(Age / 1.1f, 0.f, 1.f), 3.f), Y = Size.Y * 0.36f;
		int32 Fs = bDeath ? 62 : 44;
		while (Fs > 22 && Measure(PC->BannerTitle, Title(Fs)) > Size.X * 0.76f) Fs -= 2;
		const float H = Fs * 1.9f + (PC->BannerSub.IsEmpty() ? 20.f : 52.f);
		if (bDeath) Pen.Box(0, 0, Size.X, Size.Y, FLinearColor(0.012f, 0.f, 0.f, 0.55f * A));
		Pen.Ink(TEXT("M_UI_Brush"), -Size.X * 0.08f, Y - 34.f, Size.X * 1.16f, H + 40.f, FLinearColor(0, 0, 0, A));
		Pen.Ink(TEXT("M_UI_Seam"), Size.X * 0.14f, Y - 20.f, Size.X * 0.72f, 14.f, PC->BannerColor.CopyWithNewOpacity(E * A));
		Pen.Ink(TEXT("M_UI_Seam"), Size.X * 0.14f, Y + H - 16.f, Size.X * 0.72f, 14.f, PC->BannerColor.CopyWithNewOpacity(E * A));
		Pen.Text(PC->BannerTitle, Size.X * 0.5f, Y + 2.f, Title(Fs), PC->BannerColor.CopyWithNewOpacity(A), 0.5f);
		if (!PC->BannerSub.IsEmpty()) Pen.Text(PC->BannerSub, Size.X * 0.5f, Y + Fs * 1.55f + 6.f, Body(17, EFace::Medium), Bone.CopyWithNewOpacity(A * FMath::Clamp((Age - 0.4f) / 0.5f, 0.f, 1.f)), 0.5f);
	}

	TWeakObjectPtr<ASuturePlayerController> PC;
	TSharedPtr<FInk> Portrait, Slots[3], Seal, Health, Focus, Stamina, Boss, Mates[3], MateIcons[3], Wound;
	mutable TArray<FMark> Compass;
	TMap<FName, int32> Seen;
	TMap<FName, double> ChangedAt;
	bool bLooked = false;
	float HealthTrail = 1.f, BossTrail = 1.f, BossIn = 0.f, Low = 0.f, Beat = 0.f, Awake = 0.f, Shown = 0.f, Fps = 60.f, ShownShards = 0.f;
	float Flash[3] = { 0.f, 0.f, 0.f }, Cooling[2] = { 0.f, 0.f };
	int32 Flasks = -1, Shards = -1, Gain = 0;
	double GainAt = -100.0;
};

TSharedRef<SWidget> MakeSutureHud(ASuturePlayerController* PC) { return SNew(SSutureHud, PC); }
