#include "SutureBossTheodoric.h"
#include "SutureCharacter.h"
#include "SutureEnemy.h"
#include "SutureFx.h"
#include "SutureGame.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace
{
	const FName TheoSweep_("Theo_1"), TheoFall_("Theo_2"), TheoBash_("Theo_3"), TheoCharge_("Theo_4"), TheoThrust_("Theo_5"), TheoRaze_("Theo_7"), TheoRazeBack_("Theo_7b"), TheoRazeDown_("Theo_7c"), TheoErupt_("Theo_8"), TheoDrag_("Theo_9"), TheoBurn_("Theo_0");
	/** Share of the damage that the shield keeps, and what it can take before the guard breaks. */
	constexpr float TheoBlockRatio = 0.8f, TheoGuard = 130.f;
	/** Blocked blows before the shield answers. */
	constexpr float TheoPatience = 3.f, TheoBashEvery = 5.f;
	constexpr float TheoFireRadius = 115.f, TheoFireEvery = 0.55f;
	const FLinearColor TheoHot(1.f, 0.30f, 0.05f), TheoCore(1.f, 0.72f, 0.30f), TheoDust(0.20f, 0.17f, 0.12f), TheoGold(1.f, 0.72f, 0.25f);
}

void USutureBossTheodoric::OnSetup()
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	if (B->HasAuthority())
	{
		B->BlockRatio = TheoBlockRatio;
		B->MaxStamina = B->Stamina = TheoGuard;
	}
	if (!FApp::CanEverRender()) return;
	// The cracks, the eyes and the glow of the bronze beside the cracks are driven from here.
	const TArray<FName> Slots = B->GetMesh()->GetMaterialSlotNames();
	for (int32 i = 0; i < Slots.Num(); ++i)
	{
		const FString S = Slots[i].ToString();
		auto Mid = [&](TArray<TObjectPtr<UMaterialInstanceDynamic>>& To) { if (UMaterialInstanceDynamic* M = B->GetMesh()->CreateDynamicMaterialInstance(i)) To.Add(M); };
		if (S.EndsWith(TEXT("_Crack")) || S.EndsWith(TEXT("_CrackOpen"))) Mid(Cracks);
		else if (S.EndsWith(TEXT("_Eye"))) Mid(Eyes);
		else if (S.EndsWith(TEXT("_Metal")) || S.EndsWith(TEXT("_Trim")) || S.EndsWith(TEXT("_CrackLip"))) Mid(Skin);
	}
	const TArray<FName> Blade = B->WeaponMesh->GetMaterialSlotNames();
	for (int32 i = 0; i < Blade.Num(); ++i) if (Blade[i].ToString().EndsWith(TEXT("_Blade"))) if (UMaterialInstanceDynamic* M = B->WeaponMesh->CreateDynamicMaterialInstance(i)) Skin.Add(M);
	SetPower(Cracks, "Power", 0.f);
	SetPower(Eyes, "Power", 0.f);
	SetPower(Skin, "GlowPower", 0.f);
	ShowSlots(TEXT("_CrackOpen"), false);
	ShowSlots(TEXT("_CrackLip"), false);
	Heat = NewObject<UPointLightComponent>(B);
	Heat->SetupAttachment(B->GetMesh(), "spine_04");
	Heat->SetIntensityUnits(ELightUnits::Candelas);
	Heat->SetLightColor(TheoHot);
	Heat->SetAttenuationRadius(700.f);
	Heat->SetCastShadows(false);
	Heat->SetIntensity(0.f);
	Heat->RegisterComponent();
}

void USutureBossTheodoric::EndPlay(const EEndPlayReason::Type Reason)
{
	for (FFire& F : Fires) if (F.Fx.IsValid()) F.Fx->Destroy();
	Fires.Reset();
	Super::EndPlay(Reason);
}

void USutureBossTheodoric::OnTick(float Dt)
{
	ASutureEnemy* B = Boss();
	if (!B) return;
	if (B->HasAuthority() && B->IsAlive())
	{
		TickGuard();
		// The next blow of a chain starts as soon as the present one ends.
		if (!Next.IsNone() && !B->IsBusy() && !B->bDormant)
		{
			const FName Id = Next;
			Next = NAME_None;
			if (Target()) B->Use(Id);
		}
		// The dragged blade draws a line of fire behind the charge.
		if (B->GetLocalAction().Type == ESutureActionType::Attack && B->GetLocalAction().Attack == TheoDrag_ && B->GetAttackRow() && B->GetActionElapsed() > B->GetAttackRow()->Windup * 0.75f && FVector::Dist2D(LastTrail, B->GetActorLocation()) > 190.f)
		{
			LastTrail = B->GetActorLocation();
			Fire(LastTrail - B->GetActorForwardVector() * 60.f, 3.5f);
		}
	}
	TickFires();
	if (!FApp::CanEverRender()) return;
	TickEntrance();
	TickLook(Dt);
}

// --- Guard, on the server --------------------------------------------------------------------

void USutureBossTheodoric::TickGuard()
{
	ASutureEnemy* B = Boss();
	const bool bGuard = B->GetPhase() == 1 && !B->bDormant && !B->IsBusy() && Target() != nullptr;
	if (B->bBlocking != bGuard) B->bBlocking = bGuard;
	Blocked = FMath::Max(0.f, Blocked - 0.25f * GetWorld()->GetDeltaSeconds());
}

void USutureBossTheodoric::OnHit(FSutureHit& Hit)
{
	ASutureEnemy* B = Boss();
	if (!B->IsAlive() || Hit.Damage <= 0.f) return;
	const FVector To = (Hit.Origin - B->GetActorLocation()).GetSafeNormal2D();
	const bool bBlocked = B->bBlocking && !B->IsBusy() && FVector::DotProduct(To, B->GetActorForwardVector()) > 0.15f;
	MultiStruck(B->GetActorLocation() + To * 60.f + FVector(0, 0, 50), bBlocked);
	if (!bBlocked) return;
	Blocked += 1.f;
	if (Blocked < TheoPatience || Now() < NextBash || FVector::Dist2D(Hit.Origin, B->GetActorLocation()) > 480.f) return;
	Blocked = 0.f;
	NextBash = Now() + TheoBashEvery;
	Next = TheoBash_;
}

bool USutureBossTheodoric::CanUse(FName Attack, const FSutureAttackRow& Row) const
{
	if (!Next.IsNone()) return false;
	// Without a shield these two make no sense.
	return Boss()->GetPhase() == 1 || (Attack != TheoBash_ && Attack != TheoCharge_);
}

float USutureBossTheodoric::SpeedScale() const { return Boss() && Boss()->GetPhase() > 1 ? 1.3f : 1.f; }
float USutureBossTheodoric::PauseScale() const { return Boss() && Boss()->GetPhase() > 1 ? 0.8f : 1.f; }

// --- Attacks ---------------------------------------------------------------------------------

void USutureBossTheodoric::OnStrike(const FSutureAttackRow& Row)
{
	ASutureEnemy* B = Boss();
	const FName Id = B->GetLocalAction().Attack;
	const FVector Front = Ground(B->GetActorLocation() + B->GetActorForwardVector() * 260.f);
	if (Id == TheoBash_ || Id == TheoCharge_) USutureFxLib::Sound(this, "Theodoric_Shield", Front, 1.f, 0.95f);
	else if (Id == TheoFall_ || Id == TheoRazeDown_)
	{
		// The blade ends in the ground.
		USutureFxLib::Sound(this, "Theodoric_Blow", Front, 1.f, FMath::FRandRange(0.94f, 1.04f));
		USutureFxLib::Shake(this, Front, 0.6f, 1500.f);
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Rock, .Count = 16, .At = Front, .Dir = FVector::UpVector, .Cone = 60.f, .Speed0 = 200.f, .Speed1 = 700.f, .Life0 = 0.5f, .Life1 = 1.1f, .Size0 = 14.f, .Size1 = 7.f, .Gravity = 1100.f, .Spin = 400.f, .Floor = float(Front.Z), .Color = TheoDust, .bSmoke = true });
		USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeA, .Count = 12, .At = Front + FVector(0, 0, 20), .Circle = 70.f, .Speed0 = 80.f, .Speed1 = 320.f, .Life0 = 0.6f, .Life1 = 1.3f, .Size0 = 60.f, .Size1 = 190.f, .Drag = 2.f, .Spin = 30.f, .Alpha = 0.4f, .Color = TheoDust, .bSmoke = true });
	}
	else USutureFxLib::Sound(this, "Theodoric_Swing", Front, 0.9f, B->GetPhase() > 1 ? 1.12f : 0.95f);
	if (!B->HasAuthority()) return;
	if (Id == TheoRaze_) Next = TheoRazeBack_;
	else if (Id == TheoRazeBack_) Next = TheoRazeDown_;
	if (B->GetPhase() > 1) LightFires(Id);
}

void USutureBossTheodoric::LightFires(FName Id)
{
	const ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation(), F = B->GetActorForwardVector();
	auto Arc = [&](float Reach, std::initializer_list<float> Angles, float Life) { for (const float A : Angles) Fire(At + F.RotateAngleAxis(A, FVector::UpVector) * Reach, Life); };
	if (Id == TheoErupt_) Arc(520.f, { 0.f, 60.f, 120.f, 180.f, 240.f, 300.f }, 5.f);
	else if (Id == TheoFall_ || Id == TheoRazeDown_) for (const float D : { 240.f, 420.f, 600.f }) Fire(At + F * D, 4.5f);
	else if (Id == TheoThrust_) for (const float D : { 260.f, 440.f }) Fire(At + F * D, 3.5f);
	else if (Id == TheoSweep_ || Id == TheoRaze_ || Id == TheoRazeBack_) Arc(310.f, { -45.f, 0.f, 45.f }, 3.f);
}

void USutureBossTheodoric::Fire(const FVector& At, float Life)
{
	// Two patches never lie on each other: the burn would count twice.
	for (const FFire& F : Fires) if (F.Until > Now() + 0.5f && FVector::Dist2D(F.At, At) < TheoFireRadius) return;
	if (Fires.Num() < 26) MultiFire(Ground(At), Life);
}

void USutureBossTheodoric::MultiFire_Implementation(FVector_NetQuantize At, float Life)
{
	if (!GetWorld()) return;
	// The first burn waits: the player who just dodged the blade can step out.
	FFire& F = Fires.Add_GetRef({ At, Now() + Life, Now() + 0.7f, 0.f, nullptr });
	if (!USutureFxLib::CanShow(this)) return;
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At, FRotator(0, FMath::FRandRange(0.f, 360.f), 0)))
	{
		Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = TheoFireRadius * 1.15f, .Life = Life, .Reveal = 0.08f, .Out = 0.7f, .Power = 9.f, .Dark = 0.9f, .Color = TheoHot, .Core = TheoCore });
		Fx->Glow(TheoHot, 26.f, 420.f, Life);
		F.Fx = Fx;
	}
	USutureFxLib::Sound(this, "Theodoric_Fire", At, 0.5f, FMath::FRandRange(0.9f, 1.15f));
}

void USutureBossTheodoric::TickFires()
{
	const bool bServer = Boss()->HasAuthority(), bShow = USutureFxLib::CanShow(this);
	const float T = Now();
	for (int32 i = Fires.Num() - 1; i >= 0; --i)
	{
		FFire& F = Fires[i];
		if (T > F.Until || !Boss()->IsAlive()) { Fires.RemoveAtSwap(i); continue; }
		if (bServer && T > F.NextHurt) { F.NextHurt = T + TheoFireEvery; HurtCircle(F.At, TheoFireRadius - 34.f, TheoBurn_); }
		if (!bShow || T < F.NextFlame) continue;
		F.NextFlame = T + 0.09f;
		USutureFxLib::Emit(this, { .Frame = SutureSprite::Flame, .Count = 2, .At = F.At + FVector(0, 0, 16), .Box = FVector(TheoFireRadius * 0.6f, TheoFireRadius * 0.6f, 6), .Speed0 = 10.f, .Speed1 = 40.f, .Up = 170.f, .Life0 = 0.35f, .Life1 = 0.7f, .Size0 = 60.f, .Size1 = 12.f, .Spin = 40.f, .Alpha = 0.8f, .Color = TheoCore, .End = TheoHot });
	}
}

void USutureBossTheodoric::MultiStruck_Implementation(FVector_NetQuantize At, bool bBlocked)
{
	if (!USutureFxLib::CanShow(this)) return;
	USutureFxLib::Sound(this, bBlocked ? "Theodoric_Clang" : "Theodoric_Hit", At, bBlocked ? 0.9f : 0.75f, FMath::FRandRange(0.92f, 1.08f));
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = bBlocked ? 22 : 12, .At = At, .Speed0 = 200.f, .Speed1 = 900.f, .Life0 = 0.15f, .Life1 = 0.45f, .Size0 = 8.f, .Size1 = 2.f, .Gravity = 900.f, .Stretch = 0.03f, .Color = bSplit ? TheoHot : TheoGold });
}

// --- Look, on every machine ------------------------------------------------------------------

void USutureBossTheodoric::SetPower(TArray<TObjectPtr<UMaterialInstanceDynamic>>& List, FName Param, float Value)
{
	for (UMaterialInstanceDynamic* M : List) if (M) M->SetScalarParameterValue(Param, Value);
}

void USutureBossTheodoric::ShowSlots(const TCHAR* Name, bool bShow)
{
	USkeletalMeshComponent* M = Boss()->GetMesh();
	const TArray<FName> Slots = M->GetMaterialSlotNames();
	for (int32 i = 0; i < Slots.Num(); ++i) if (Slots[i].ToString().EndsWith(Name)) for (int32 Lod = 0; Lod < M->GetNumLODs(); ++Lod) M->ShowMaterialSection(i, i, bShow, Lod);
}

void USutureBossTheodoric::BreakShield()
{
	ASutureEnemy* B = Boss();
	UStaticMeshComponent* S = B->OffhandMesh;
	if (!S || !S->IsVisible()) return;
	const FVector At = S->Bounds.Origin;
	S->SetVisibility(false);
	if (!USutureFxLib::CanShow(this)) return;
	// Three pieces of the same shield fly away.
	static const TCHAR* Pieces[3] = { TEXT("/Game/Meshes/Weapons/SM_Theodoric_Shard1.SM_Theodoric_Shard1"), TEXT("/Game/Meshes/Weapons/SM_Theodoric_Shard2.SM_Theodoric_Shard2"), TEXT("/Game/Meshes/Weapons/SM_Theodoric_Shard3.SM_Theodoric_Shard3") };
	if (ASutureFxActor* Fx = ASutureFxActor::Make(this, At, B->GetActorRotation()))
		for (int32 i = 0; i < 3; ++i)
			Fx->Shape({ .Mesh = Pieces[i], .Rot = FRotator(0, 180, 0), .Turn = FRotator(340 - i * 260, 120, i * 300 - 260), .Move = FVector(520 - i * 90, (i - 1) * 420, 30 - i * 45), .Size0 = FVector(1.6f), .Size1 = FVector(1.55f), .Ease = 0.8f, .Life = 1.5f, .Out = 0.2f, .bSolid = true });
}

void USutureBossTheodoric::OnPhase(int32 Phase)
{
	if (Phase < 2 || bSplit) return;
	bSplit = true;
	ASutureEnemy* B = Boss();
	const FVector At = B->GetActorLocation();
	if (B->HasAuthority())
	{
		// The eruption opens the second half of the fight.
		B->bBlocking = false;
		Next = TheoErupt_;
	}
	BreakShield();
	if (!FApp::CanEverRender()) return;
	ShowSlots(TEXT("_Suture"), false);
	ShowSlots(TEXT("_Crack"), false);
	ShowSlots(TEXT("_CrackOpen"), true);
	ShowSlots(TEXT("_CrackLip"), true);
	if (!USutureFxLib::CanShow(this)) return;
	USutureFxLib::Sound(this, "Theodoric_Split", At, 1.f);
	USutureFxLib::Shake(this, At, 1.f, 2600.f);
	// The staples of old gold burst off.
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Streak, .Count = 70, .At = At + FVector(0, 0, 40), .Box = FVector(50, 50, 120), .Speed0 = 400.f, .Speed1 = 1500.f, .Up = 200.f, .Life0 = 0.5f, .Life1 = 1.2f, .Size0 = 16.f, .Size1 = 4.f, .Gravity = 1000.f, .Stretch = 0.02f, .Color = TheoGold });
	USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeA, .Count = 18, .At = At, .Box = FVector(50, 50, 110), .Speed0 = 60.f, .Speed1 = 260.f, .Up = 160.f, .Life0 = 0.8f, .Life1 = 1.8f, .Size0 = 70.f, .Size1 = 260.f, .Drag = 1.8f, .Spin = 30.f, .Alpha = 0.35f, .Color = TheoDust, .bSmoke = true });
}

void USutureBossTheodoric::TickLook(float Dt)
{
	ASutureEnemy* B = Boss();
	const bool bAwake = !B->bDormant && (B->GetLocalAction().Type != ESutureActionType::Taunt || B->GetActionElapsed() > 0.9f);
	const float EyeGoal = B->IsAlive() && bAwake ? 1.f : 0.f, HotGoal = bSplit && B->IsAlive() ? 1.f : 0.f;
	const float WasEye = EyeLight, WasMolten = Molten;
	EyeLight = FMath::FInterpConstantTo(EyeLight, EyeGoal, Dt, 1.4f);
	Molten = FMath::FInterpConstantTo(Molten, HotGoal, Dt, HotGoal > 0.f ? 1.6f : 0.35f);
	if (EyeLight != WasEye || bSplit) SetPower(Eyes, "Power", EyeLight * (bSplit ? 24.f : 12.f));
	if (Molten <= 0.f && WasMolten <= 0.f) return;
	// The metal breathes slowly and flares when an attack starts.
	const float Beat = 0.85f + 0.15f * FMath::Sin(Now() * 3.1f), Flare = B->GetLocalAction().Type == ESutureActionType::Attack ? 1.35f : 1.f, P = Molten * Beat * Flare;
	SetPower(Cracks, "Power", 14.f * P);
	SetPower(Skin, "GlowPower", 5.f * P);
	if (Heat) Heat->SetIntensity(30.f * P);
	if (Molten < 0.3f || Now() < NextEmber || !USutureFxLib::CanShow(this)) return;
	NextEmber = Now() + 0.14f;
	static const FName Bones[] = { "spine_04", "upperarm_l", "upperarm_r", "thigh_l", "thigh_r", "head", "lowerarm_r" };
	USutureFxLib::Emit(this, { .Frame = SutureSprite::Glow, .Count = 2, .At = B->GetMesh()->GetSocketLocation(Bones[FMath::RandHelper(UE_ARRAY_COUNT(Bones))]), .Box = FVector(18, 18, 18), .Speed0 = 10.f, .Speed1 = 60.f, .Up = 90.f, .Life0 = 0.6f, .Life1 = 1.4f, .Size0 = 7.f, .Size1 = 1.f, .Drag = 0.6f, .Color = TheoHot });
}

void USutureBossTheodoric::TickEntrance()
{
	ASutureEnemy* B = Boss();
	if (B->GetLocalAction().Type != ESutureActionType::Taunt) { EntranceStep = 0; return; }
	const float T = B->GetActionElapsed();
	const FVector Feet = Ground(B->GetActorLocation()), Head = B->GetMesh()->GetSocketLocation("head");
	if (EntranceStep == 0 && T > 0.9f) { EntranceStep = 1; USutureFxLib::Sound(this, "Theodoric_Wake", Head, 1.f); }
	if (EntranceStep == 1 && T > 1.45f)
	{
		// Centuries of dust leave the shoulders when the head rises.
		EntranceStep = 2;
		USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeB, .Count = 26, .At = Head - FVector(0, 0, 40), .Box = FVector(50, 70, 20), .Speed0 = 10.f, .Speed1 = 60.f, .Life0 = 0.9f, .Life1 = 1.9f, .Size0 = 24.f, .Size1 = 90.f, .Gravity = 130.f, .Drag = 1.2f, .Spin = 25.f, .Alpha = 0.4f, .Over = 0.7f, .Color = TheoDust, .bSmoke = true });
	}
	if (EntranceStep == 2 && T > 2.38f)
	{
		EntranceStep = 3;
		USutureFxLib::Emit(this, { .Frame = SutureSprite::SmokeA, .Count = 20, .At = Feet + FVector(0, 0, 15) + B->GetActorForwardVector() * 60.f, .Circle = 40.f, .Speed0 = 120.f, .Speed1 = 420.f, .Life0 = 0.7f, .Life1 = 1.5f, .Size0 = 50.f, .Size1 = 200.f, .Drag = 2.2f, .Spin = 30.f, .Alpha = 0.45f, .Color = TheoDust, .bSmoke = true });
		if (ASutureFxActor* Fx = ASutureFxActor::Make(this, Feet + B->GetActorForwardVector() * 60.f)) Fx->Mark({ .Frame = SutureSigil::Cracks, .Radius = 170.f, .Life = 5.f, .Reveal = 0.04f, .Out = 0.5f, .Power = 0.2f, .Dark = 1.f, .Color = TheoDust, .Core = TheoDust });
	}
	if (EntranceStep == 3 && T > 3.6f) { EntranceStep = 4; USutureFxLib::Sound(this, "Theodoric_Raise", Head, 1.f); }
}

const FBossShow* USutureBossTheodoric::GetShow() const
{
	// The eyes that light under the crown, the step that breaks the floor, the king from below with his sword up.
	static const FBossShow Show{ "Theodoric", NAME_None, 2.38f, "Theodoric_Step", 1.1f, 0.5f, {
		{ 0.36f, FVector(0.62f, -0.10f, 0.92f), FVector(0.48f, 0.02f, 0.93f), 34, 30, 0.93f, 0.93f },
		{ 0.58f, FVector(1.05f, 0.40f, 0.10f), FVector(1.00f, 0.34f, 0.12f), 46, 44, 0.16f, 0.30f },
		{ 1.f, FVector(1.55f, -0.45f, 0.14f), FVector(1.80f, -0.30f, 0.22f), 46, 52, 0.72f, 0.80f } } };
	return &Show;
}
