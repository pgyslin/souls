#pragma once

#include "CoreMinimal.h"
#include "SutureSkin.generated.h"

class USkeletalMeshComponent;
class UStaticMeshComponent;

/** Parts of a costume that the player may change. */
UENUM()
enum class ESutureSkinPart : uint8 { Metal, Trim, ClothA, ClothB, Leather, Glow, Emblem, Wear, Num };

/** Appearance chosen for one class. Each value is a choice of SutureSkins::Options; 0 is always the original look. */
USTRUCT()
struct SUTURE_API FSutureSkin
{
	GENERATED_BODY()

	UPROPERTY() uint8 Metal = 0;
	UPROPERTY() uint8 Trim = 0;
	UPROPERTY() uint8 ClothA = 0;
	UPROPERTY() uint8 ClothB = 0;
	UPROPERTY() uint8 Leather = 0;
	UPROPERTY() uint8 Glow = 0;
	UPROPERTY() uint8 Emblem = 0;
	UPROPERTY() uint8 Wear = 0;

	bool operator==(const FSutureSkin& O) const { return Metal == O.Metal && Trim == O.Trim && ClothA == O.ClothA && ClothB == O.ClothB && Leather == O.Leather && Glow == O.Glow && Emblem == O.Emblem && Wear == O.Wear; }
	bool operator!=(const FSutureSkin& O) const { return !(*this == O); }
	bool IsOriginal() const { return *this == FSutureSkin(); }
	/** Choices that do not exist become the original look. */
	void Clamp();
	/** "1,2,3,4,5,6,7,1", in the order of ESutureSkinPart. */
	FString ToString() const;
	static FSutureSkin Parse(const FString& Text);
};

struct FSutureSkinOption
{
	FString Name;
	/** Linear colour. Emblems and wear have a neutral one. */
	FLinearColor Swatch = FLinearColor::Gray;
};

namespace SutureSkins
{
	/** Choices of a part. The first one is the original look. */
	SUTURE_API const TArray<FSutureSkinOption>& Options(ESutureSkinPart Part);
	SUTURE_API FString PartName(ESutureSkinPart Part);
	/** False if nothing on this class shows this part. Loads the meshes of the class the first time. */
	SUTURE_API bool Has(FName Class, ESutureSkinPart Part);
	/** Colour that choice 0 stands for on this class. */
	SUTURE_API FLinearColor Original(FName Class, ESutureSkinPart Part);
	SUTURE_API uint8& Value(FSutureSkin& Skin, ESutureSkinPart Part);
	/** Dresses these meshes, any of which may be null. Call again after a mesh changes. The original look leaves no dynamic material. */
	SUTURE_API void Apply(USkeletalMeshComponent* Body, UStaticMeshComponent* Weapon, UStaticMeshComponent* Offhand, FName Class, const FSutureSkin& Skin);
	SUTURE_API FSutureSkin Random(FName Class);
}
