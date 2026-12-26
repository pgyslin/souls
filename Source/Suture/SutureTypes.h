#pragma once

#include "CoreMinimal.h"
#include "Engine/DataTable.h"
#include "SutureSkin.h"
#include "SutureTypes.generated.h"

class UAnimSequence;
class USkeletalMesh;
class UStaticMesh;

DECLARE_LOG_CATEGORY_EXTERN(LogSuture, Log, All);

UENUM(BlueprintType)
enum class ESutureAttackType : uint8
{
	Melee,       // Arc in front of the attacker
	Projectile,  // One or more projectiles
	Area,        // Circle on the ground at the target or around the attacker
	Blink,       // Teleport towards the target, then melee arc
	Heal,        // Heals nearby allies
	Slow,        // Slows enemies in a radius
	Summon,      // Boss only: spawns minions
	Pull         // Draws opponents in, then damages
};

UENUM(BlueprintType)
enum class ESutureActionType : uint8 { None, Attack, Dodge, Stagger, GuardBreak, Heal, Rest, Death, Taunt };

UENUM(BlueprintType)
enum class ESutureAttribute : uint8 { Vitality, Endurance, Power, Will };

/** One attack, for players and for enemies. Times are in seconds, distances in cm. */
USTRUCT(BlueprintType)
struct FSutureAttackRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	UPROPERTY(EditAnywhere) ESutureAttackType Type = ESutureAttackType::Melee;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Anim;
	/** Fraction of the animation where the blow lands. */
	UPROPERTY(EditAnywhere) float Contact = 0.45f;
	UPROPERTY(EditAnywhere) float Windup = 0.35f;
	UPROPERTY(EditAnywhere) float Active = 0.12f;
	UPROPERTY(EditAnywhere) float Recovery = 0.45f;
	/** Multiplier on the attacker's power. */
	UPROPERTY(EditAnywhere) float Damage = 1.f;
	UPROPERTY(EditAnywhere) float PoiseDamage = 20.f;
	UPROPERTY(EditAnywhere) float Stamina = 15.f;
	UPROPERTY(EditAnywhere) float Focus = 0.f;
	UPROPERTY(EditAnywhere) float Cooldown = 0.f;
	UPROPERTY(EditAnywhere) float Range = 200.f;
	UPROPERTY(EditAnywhere) float Angle = 110.f;
	UPROPERTY(EditAnywhere) float Radius = 0.f;
	UPROPERTY(EditAnywhere) float Lunge = 120.f;
	UPROPERTY(EditAnywhere) int32 Count = 1;
	UPROPERTY(EditAnywhere) float Spread = 0.f;
	UPROPERTY(EditAnywhere) float Speed = 0.f;
	UPROPERTY(EditAnywhere) float Homing = 0.f;
	UPROPERTY(EditAnywhere) float FalloffStart = 0.f;
	UPROPERTY(EditAnywhere) float FalloffEnd = 0.f;
	UPROPERTY(EditAnywhere) float FalloffMin = 1.f;
	/** Fraction of max health healed (Heal) or of damage dealt returned (other types). */
	UPROPERTY(EditAnywhere) float Heal = 0.f;
	UPROPERTY(EditAnywhere) float Duration = 0.f;
	UPROPERTY(EditAnywhere) float Knockback = 0.f;
	UPROPERTY(EditAnywhere) bool bParryable = true;
	UPROPERTY(EditAnywhere) bool bArmored = false;
	UPROPERTY(EditAnywhere) FLinearColor Color = FLinearColor(1.f, 0.75f, 0.4f);
	UPROPERTY(EditAnywhere) FName Sound = "Swing";
	/** Enemy choice: distance band and weight. */
	UPROPERTY(EditAnywhere) float MinRange = 0.f;
	UPROPERTY(EditAnywhere) float MaxRange = 260.f;
	UPROPERTY(EditAnywhere) float Weight = 1.f;
	UPROPERTY(EditAnywhere) FName SummonId;
	/** Look of the attack, see FSutureSpell. */
	UPROPERTY(EditAnywhere) FName Style;
	/** Name of the row, filled when the table is loaded. */
	FName Id;

	float TotalTime() const { return Windup + Active + Recovery; }
};

/** Animation set shared by characters that use one skeleton. */
USTRUCT(BlueprintType)
struct FSutureLocoRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Idle;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> WalkF;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> WalkB;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> WalkL;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> WalkR;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> JogF;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> JogB;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> JogL;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> JogR;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Fall;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Block;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Dodge;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Stagger;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> GuardBreak;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Heal;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Rest;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Death;
	/** Ground speeds the walk and jog cycles were authored for. */
	UPROPERTY(EditAnywhere) float WalkSpeed = 200.f;
	UPROPERTY(EditAnywhere) float JogSpeed = 500.f;
	/** First bone of the upper body, used to layer the guard over the legs. */
	UPROPERTY(EditAnywhere) FName UpperBone = "spine_01";
};

USTRUCT(BlueprintType)
struct FSutureClassRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	UPROPERTY(EditAnywhere) FString Description;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UStaticMesh> Weapon;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UStaticMesh> Offhand;
	UPROPERTY(EditAnywhere) FName Loco = "Human";
	UPROPERTY(EditAnywhere) float Health = 100.f;
	UPROPERTY(EditAnywhere) float Stamina = 100.f;
	UPROPERTY(EditAnywhere) float Focus = 100.f;
	UPROPERTY(EditAnywhere) float Power = 30.f;
	UPROPERTY(EditAnywhere) float Poise = 40.f;
	UPROPERTY(EditAnywhere) float Defense = 0.f;
	UPROPERTY(EditAnywhere) float Block = 0.6f;
	UPROPERTY(EditAnywhere) float MoveSpeed = 480.f;
	UPROPERTY(EditAnywhere) int32 Flasks = 4;
	UPROPERTY(EditAnywhere) TArray<FName> Light;
	UPROPERTY(EditAnywhere) FName Heavy;
	UPROPERTY(EditAnywhere) FName SkillA;
	UPROPERTY(EditAnywhere) FName SkillB;
	UPROPERTY(EditAnywhere) bool bRanged = false;
	UPROPERTY(EditAnywhere) FLinearColor Color = FLinearColor::White;
};

USTRUCT(BlueprintType)
struct FSutureEnemyRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UStaticMesh> Weapon;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UStaticMesh> Offhand;
	UPROPERTY(EditAnywhere) FName Loco = "Human";
	UPROPERTY(EditAnywhere) float Scale = 1.f;
	UPROPERTY(EditAnywhere) float CapsuleRadius = 40.f;
	UPROPERTY(EditAnywhere) float CapsuleHalfHeight = 92.f;
	UPROPERTY(EditAnywhere) float Health = 100.f;
	UPROPERTY(EditAnywhere) float Power = 20.f;
	UPROPERTY(EditAnywhere) float Poise = 30.f;
	UPROPERTY(EditAnywhere) float WalkSpeed = 160.f;
	UPROPERTY(EditAnywhere) float RunSpeed = 420.f;
	UPROPERTY(EditAnywhere) float TurnRate = 240.f;
	UPROPERTY(EditAnywhere) float Aggro = 1400.f;
	UPROPERTY(EditAnywhere) float Leash = 4500.f;
	UPROPERTY(EditAnywhere) float AttackDelay = 1.2f;
	UPROPERTY(EditAnywhere) int32 Shards = 40;
	UPROPERTY(EditAnywhere) TArray<FName> Attacks;
	UPROPERTY(EditAnywhere) TArray<FName> Phase2;
	UPROPERTY(EditAnywhere) TArray<FName> Phase3;
	/** Health fraction that starts each phase. Zero disables it. */
	UPROPERTY(EditAnywhere) float Phase2At = 0.f;
	UPROPERTY(EditAnywhere) float Phase3At = 0.f;
	UPROPERTY(EditAnywhere) bool bBoss = false;
	/** Seal broken on death. 4 ends the game; every other seal must be broken to reach it. */
	UPROPERTY(EditAnywhere) int32 Seal = 0;
	UPROPERTY(EditAnywhere) FString Title;
	UPROPERTY(EditAnywhere) FLinearColor Color = FLinearColor(1.f, 0.2f, 0.1f);
	/** Played once when a boss notices the party. The boss cannot be hurt meanwhile. */
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Intro;
	/** Wild beasts run from players instead of fighting. */
	UPROPERTY(EditAnywhere) bool bFlees = false;
	/** Special rules of a boss: see USutureBossLogic. */
	UPROPERTY(EditAnywhere) FString Logic;
};

USTRUCT(BlueprintType)
struct FSutureDifficultyRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	UPROPERTY(EditAnywhere) float EnemyDamage = 1.f;
	UPROPERTY(EditAnywhere) float EnemyHealth = 1.f;
	/** Seconds before a hit during which raising the guard parries it. */
	UPROPERTY(EditAnywhere) float ParryWindow = 0.2f;
	/** Added per extra player. */
	UPROPERTY(EditAnywhere) float HealthPerPlayer = 0.6f;
	UPROPERTY(EditAnywhere) float DamagePerPlayer = 0.06f;
	UPROPERTY(EditAnywhere) float PoisePerPlayer = 0.35f;
};

/** Somebody to talk to. */
USTRUCT(BlueprintType)
struct FSutureNpcRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<USkeletalMesh> Mesh;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UStaticMesh> Weapon;
	UPROPERTY(EditAnywhere) TSoftObjectPtr<UAnimSequence> Anim;
	/** Said when this person has no quest to give or to close. */
	UPROPERTY(EditAnywhere) TArray<FString> Lines;
};

UENUM(BlueprintType)
enum class ESutureQuestType : uint8 { Kill, Find, Collect, Talk };

/** A quest. The host owns its progress, and the whole party shares it. */
USTRUCT(BlueprintType)
struct FSutureQuestRow : public FTableRowBase
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere) FString DisplayName;
	/** Person who offers the quest. None: it starts by itself after the previous one. */
	UPROPERTY(EditAnywhere) FName Giver;
	/** Person who closes the quest, if somebody else than the giver. */
	UPROPERTY(EditAnywhere) FName Closer;
	/** Step of the main story, from the Threshold to Ouroth. */
	UPROPERTY(EditAnywhere) bool bMain = false;
	/** Quest that must be finished first. */
	UPROPERTY(EditAnywhere) FName After;
	UPROPERTY(EditAnywhere) ESutureQuestType Type = ESutureQuestType::Kill;
	/** Enemy to kill or to take an item from, or kind of object to find. */
	UPROPERTY(EditAnywhere) FName Target;
	UPROPERTY(EditAnywhere) int32 Count = 1;
	UPROPERTY(EditAnywhere) FString Objective;
	/** Name of the item to bring back. */
	UPROPERTY(EditAnywhere) FString Item;
	/** Advice shown under the objective. */
	UPROPERTY(EditAnywhere) FString Hint;
	/** Boss whose arena stays veiled until this quest is done. */
	UPROPERTY(EditAnywhere) FName Opens;
	UPROPERTY(EditAnywhere) TArray<FString> Offer;
	UPROPERTY(EditAnywhere) TArray<FString> During;
	UPROPERTY(EditAnywhere) TArray<FString> Done;
	UPROPERTY(EditAnywhere) int32 Shards = 0;
	/** Bit of FSutureProfile::Relics given at the end, or 0. */
	UPROPERTY(EditAnywhere) int32 Relic = 0;
	UPROPERTY(EditAnywhere) FString RelicText;

	/** None: the quest closes by itself. */
	FName End() const { return Closer.IsNone() ? Giver : Closer; }
};

UENUM()
enum class ESutureQuestStage : uint8 { None, Active, Ready, Done };

USTRUCT()
struct FSutureQuestState
{
	GENERATED_BODY()

	UPROPERTY() FName Id;
	UPROPERTY() ESutureQuestStage Stage = ESutureQuestStage::None;
	UPROPERTY() int32 Count = 0;
	/** One bit for each object already found. */
	UPROPERTY() int32 Found = 0;
};

/** Permanent gifts of the side quests. Values are bits, so that a gift never counts twice. */
namespace SutureRelic
{
	constexpr int32 Life = 1, Strength = 2, Breath = 4, Mind = 8, Flask = 16, All = 31;
}

/** Settings chosen by the host. They can differ from the preset. */
USTRUCT(BlueprintType)
struct FSutureDifficulty
{
	GENERATED_BODY()

	UPROPERTY() FName Preset = "Dur";
	UPROPERTY() float EnemyDamage = 1.f;
	UPROPERTY() float EnemyHealth = 1.f;
	UPROPERTY() float ParryWindow = 0.2f;
	UPROPERTY() float HealthPerPlayer = 0.6f;
	UPROPERTY() float DamagePerPlayer = 0.06f;
	UPROPERTY() float PoisePerPlayer = 0.35f;
};

/** Replicated description of what a character is doing. */
USTRUCT()
struct FSutureAction
{
	GENERATED_BODY()

	UPROPERTY() ESutureActionType Type = ESutureActionType::None;
	UPROPERTY() FName Attack;
	UPROPERTY() float Yaw = 0.f;
	UPROPERTY() uint8 Serial = 0;
};

struct FSutureHit
{
	TWeakObjectPtr<class ASutureCharacter> Attacker;
	FVector Origin = FVector::ZeroVector;
	float Damage = 0.f;
	float Poise = 0.f;
	float Knockback = 0.f;
	bool bParryable = true;
	bool bRanged = false;
	FLinearColor Color = FLinearColor::White;
	FName Attack;
};

/** Character choice and progress, sent by each client to the host. */
USTRUCT()
struct FSutureProfile
{
	GENERATED_BODY()

	UPROPERTY() FString Name = TEXT("Rescapé");
	UPROPERTY() FName Class = "Chevalier";
	UPROPERTY() int32 Vitality = 0;
	UPROPERTY() int32 Endurance = 0;
	UPROPERTY() int32 Power = 0;
	UPROPERTY() int32 Will = 0;
	UPROPERTY() int32 Shards = 0;
	UPROPERTY() int32 Relics = 0;
	/** Appearance of this class. Saves made before it existed give the original look. */
	UPROPERTY() FSutureSkin Skin;

	bool Has(int32 Relic) const { return (Relics & Relic) != 0; }
	int32 Level() const { return 1 + Vitality + Endurance + Power + Will; }
	int32 NextCost() const { return FMath::RoundToInt(70.f * FMath::Pow(1.1f, float(Level() - 1))); }
};
