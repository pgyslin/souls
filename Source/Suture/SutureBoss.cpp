#include "SutureBoss.h"
#include "SutureEnemy.h"
#include "SutureGame.h"
#include "SuturePlayer.h"
#include "SutureWorld.h"
#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"

USutureBossLogic::USutureBossLogic()
{
	SetIsReplicatedByDefault(true);
	PrimaryComponentTick.bCanEverTick = false;
}

UClass* USutureBossLogic::Find(const FString& Name)
{
	if (Name.IsEmpty()) return nullptr;
	UClass* C = FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/Suture.SutureBoss%s"), *Name));
	if (!C || !C->IsChildOf(StaticClass()))
	{
		UE_LOG(LogSuture, Error, TEXT("Rules of boss %s are missing"), *Name);
		return nullptr;
	}
	return C;
}

ASutureEnemy* USutureBossLogic::Boss() const { return Cast<ASutureEnemy>(GetOwner()); }
ASutureArena* USutureBossLogic::Arena() const
{
	// The owner of a boss is its AI controller once it is possessed, so the arena is found by its place.
	if (ArenaSeen.IsValid() || !GetOwner() || !GetWorld()) return ArenaSeen.Get();
	float Best = MAX_flt;
	for (TActorIterator<ASutureArena> It(GetWorld()); It; ++It)
	{
		const float D = FVector::Dist2D(It->GetActorLocation(), GetOwner()->GetActorLocation());
		if (D < It->Radius + 600.f && D < Best) { Best = D; ArenaSeen = *It; }
	}
	return ArenaSeen.Get();
}
ASutureCharacter* USutureBossLogic::Target() const { return Boss() ? Boss()->GetTarget() : nullptr; }

TArray<ASutureCharacter*> USutureBossLogic::PlayersNear(const FVector& At, float Radius) const
{
	TArray<ASutureCharacter*> Out;
	for (TActorIterator<ASuturePlayer> It(GetWorld()); It; ++It) if (It->IsAlive() && FVector::Dist2D(It->GetActorLocation(), At) <= Radius) Out.Add(*It);
	return Out;
}

float USutureBossLogic::Hurt(ASutureCharacter* Who, FName Attack, float Scale, bool bRanged) const
{
	const FSutureAttackRow* Row = USutureData::Get(this)->Attack(Attack);
	ASutureEnemy* B = Boss();
	return Row && B && Who && B->HasAuthority() ? B->Hurt(Who, *Row, Scale, bRanged) : 0.f;
}

void USutureBossLogic::HurtCircle(const FVector& At, float Radius, FName Attack, float Scale) const
{
	for (ASutureCharacter* P : PlayersNear(At, Radius + 34.f)) if (FMath::Abs(P->GetActorLocation().Z - At.Z) < 320.f) Hurt(P, Attack, Scale);
}

FVector USutureBossLogic::Ground(const FVector& At) const
{
	FHitResult Hit;
	return GetWorld()->LineTraceSingleByObjectType(Hit, At + FVector(0, 0, 400), At - FVector(0, 0, 2000), FCollisionObjectQueryParams(ECC_WorldStatic)) ? Hit.Location : At;
}
