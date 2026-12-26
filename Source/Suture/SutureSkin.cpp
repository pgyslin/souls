#include "SutureSkin.h"
#include "SutureTypes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Materials/Material.h"
#include "Materials/MaterialInstanceConstant.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"

using EPart = ESutureSkinPart;

// --- Choices ---------------------------------------------------------------

/** Colours are the real albedo of the main material of the part, so that the swatch and the costume agree. */
static TArray<FSutureSkinOption> SkinList(EPart Part)
{
	TArray<FSutureSkinOption> L;
	auto Add = [&L](const TCHAR* Name, float R = .4f, float G = .4f, float B = .4f) { L.Add({ Name, FLinearColor(R, G, B) }); };
	Add(TEXT("D'origine"));
	switch (Part)
	{
	case EPart::Metal:
		Add(TEXT("Acier poli"), .56f, .57f, .585f);
		Add(TEXT("Fer froid"), .23f, .238f, .255f);
		Add(TEXT("Acier noirci"), .060f, .060f, .065f);
		Add(TEXT("Acier bleui"), .050f, .078f, .145f);
		Add(TEXT("Argent lunaire"), .69f, .71f, .755f);
		Add(TEXT("Bronze ancien"), .30f, .175f, .078f);
		Add(TEXT("Laiton terni"), .45f, .325f, .135f);
		Add(TEXT("Cuivre sombre"), .33f, .135f, .068f);
		Add(TEXT("Or fané"), .60f, .39f, .155f);
		Add(TEXT("Fer de sang"), .165f, .046f, .040f);
		break;
	case EPart::Trim:
		Add(TEXT("Or vieux"), .70f, .42f, .14f);
		Add(TEXT("Or pâle"), .76f, .60f, .33f);
		Add(TEXT("Or rouge"), .62f, .27f, .115f);
		Add(TEXT("Argent"), .66f, .675f, .71f);
		Add(TEXT("Étain"), .34f, .34f, .345f);
		Add(TEXT("Bronze"), .27f, .15f, .065f);
		Add(TEXT("Cuivre verni"), .43f, .17f, .080f);
		Add(TEXT("Laiton"), .52f, .38f, .15f);
		Add(TEXT("Fer noir"), .055f, .054f, .058f);
		Add(TEXT("Acier bleui"), .060f, .092f, .165f);
		break;
	case EPart::ClothA:
	case EPart::ClothB:
		Add(TEXT("Noir de suie"), .0075f, .0074f, .0082f);
		Add(TEXT("Gris cendre"), .062f, .060f, .060f);
		Add(TEXT("Blanc linceul"), .43f, .40f, .345f);
		Add(TEXT("Bleu nuit"), .0080f, .0175f, .052f);
		Add(TEXT("Bleu pétrole"), .0050f, .0270f, .0320f);
		Add(TEXT("Vert sapin"), .0085f, .0250f, .0130f);
		Add(TEXT("Bordeaux"), .054f, .0070f, .0100f);
		Add(TEXT("Pourpre"), .030f, .0090f, .0400f);
		Add(TEXT("Rouille"), .108f, .031f, .0110f);
		Add(TEXT("Ocre"), .155f, .083f, .020f);
		Add(TEXT("Brun terre"), .041f, .0245f, .0140f);
		break;
	case EPart::Leather:
		Add(TEXT("Fauve"), .110f, .049f, .0190f);
		Add(TEXT("Brun sombre"), .031f, .0175f, .0110f);
		Add(TEXT("Noir"), .0110f, .0102f, .0100f);
		Add(TEXT("Acajou"), .062f, .0165f, .0100f);
		Add(TEXT("Sang de bœuf"), .038f, .0068f, .0070f);
		Add(TEXT("Gris d'ardoise"), .044f, .044f, .048f);
		Add(TEXT("Olive"), .034f, .031f, .0140f);
		Add(TEXT("Bleu d'encre"), .0105f, .0165f, .0330f);
		Add(TEXT("Sable"), .205f, .135f, .072f);
		Add(TEXT("Parchemin"), .34f, .265f, .170f);
		break;
	case EPart::Glow:
		Add(TEXT("Or"), 1.f, .60f, .18f);
		Add(TEXT("Braise"), 1.f, .26f, .050f);
		Add(TEXT("Sang"), 1.f, .050f, .028f);
		Add(TEXT("Azur"), .26f, .55f, 1.f);
		Add(TEXT("Givre"), .58f, .86f, 1.f);
		Add(TEXT("Abysse"), .16f, 1.f, .76f);
		Add(TEXT("Poison"), .38f, 1.f, .18f);
		Add(TEXT("Faille"), .46f, .13f, 1.f);
		Add(TEXT("Rose fanée"), 1.f, .30f, .46f);
		Add(TEXT("Lune"), 1.f, .93f, .80f);
		break;
	case EPart::Emblem:
		for (const TCHAR* N : { TEXT("Soleil"), TEXT("Trèfle"), TEXT("Feuille"), TEXT("Épée"), TEXT("Œil"), TEXT("Croix"), TEXT("Cornes"), TEXT("Faille"), TEXT("Enclume"), TEXT("Faucille"), TEXT("Horloge"), TEXT("Ailes"), TEXT("Couronne"), TEXT("Crâne"), TEXT("Rose des vents"), TEXT("Serpents jumeaux") }) Add(N);
		break;
	case EPart::Wear:
		Add(TEXT("Neuf"), .70f, .70f, .70f);
		Add(TEXT("Usé"), .28f, .25f, .22f);
		Add(TEXT("Ruiné"), .085f, .062f, .045f);
		break;
	default: break;
	}
	return L;
}

const TArray<FSutureSkinOption>& SutureSkins::Options(EPart Part)
{
	static const TArray<TArray<FSutureSkinOption>> All = [] { TArray<TArray<FSutureSkinOption>> A; for (int32 i = 0; i <= int32(EPart::Num); ++i) A.Add(SkinList(EPart(i))); return A; }();
	return All[FMath::Min(int32(Part), int32(EPart::Num))];
}

FString SutureSkins::PartName(EPart Part)
{
	static const TCHAR* Names[] = { TEXT("Métal"), TEXT("Ornements"), TEXT("Étoffe principale"), TEXT("Étoffe secondaire"), TEXT("Cuir"), TEXT("Lueur"), TEXT("Emblème"), TEXT("Usure") };
	return Part < EPart::Num ? Names[int32(Part)] : TEXT("");
}

uint8& SutureSkins::Value(FSutureSkin& S, EPart Part)
{
	uint8* All[] = { &S.Metal, &S.Trim, &S.ClothA, &S.ClothB, &S.Leather, &S.Glow, &S.Emblem, &S.Wear };
	return *All[FMath::Min(int32(Part), int32(EPart::Num) - 1)];
}

void FSutureSkin::Clamp()
{
	for (int32 i = 0; i < int32(EPart::Num); ++i) if (uint8& V = SutureSkins::Value(*this, EPart(i)); V >= SutureSkins::Options(EPart(i)).Num()) V = 0;
}

FString FSutureSkin::ToString() const { return FString::Printf(TEXT("%d,%d,%d,%d,%d,%d,%d,%d"), Metal, Trim, ClothA, ClothB, Leather, Glow, Emblem, Wear); }

FSutureSkin FSutureSkin::Parse(const FString& Text)
{
	FSutureSkin S;
	TArray<FString> Bits;
	Text.ParseIntoArray(Bits, TEXT(","), false);
	for (int32 i = 0; i < FMath::Min(Bits.Num(), int32(EPart::Num)); ++i) SutureSkins::Value(S, EPart(i)) = uint8(FMath::Clamp(FCString::Atoi(*Bits[i]), 0, 255));
	S.Clamp();
	return S;
}

// --- Materials -------------------------------------------------------------

/** Kinds of material of each colour part. The first one found on the costume sets the reference of its family. */
static const TArray<FString>& SkinKinds(EPart Part)
{
	static const TArray<FString> Kinds[] = {
		{ TEXT("Metal"), TEXT("Metal2"), TEXT("Blade"), TEXT("Mail"), TEXT("Rust") },
		{ TEXT("Trim"), TEXT("Trim2"), TEXT("Rivet"), TEXT("Rivet2"), TEXT("Hem") },
		{ TEXT("ClothA"), TEXT("Paint"), TEXT("Plume"), TEXT("Feather") },
		{ TEXT("ClothB"), TEXT("ClothC"), TEXT("ClothD") },
		{ TEXT("Leather"), TEXT("Leather2"), TEXT("Sole") },
		{ TEXT("Glow"), TEXT("Gem"), TEXT("Crystal") } };
	return Kinds[int32(Part)];
}

struct FSkinSlot
{
	UMaterialInterface* Base = nullptr;
	FString Kind;
	/** Num: this material keeps its colour. */
	EPart Part = EPart::Num;
	/** The material answers to the parameters of the heroes. */
	bool bHero = false;
	/** Light, held in glass or in coal. */
	bool bLight = false;
	bool bEmblem = false;
};

static float SkinNumber(const UMaterialInterface* M, const TCHAR* Name) { float V = 0.f; M->GetScalarParameterValue(FHashedMaterialParameterInfo(Name), V); return V; }
static FLinearColor SkinColor(const UMaterialInterface* M, const TCHAR* Name) { FLinearColor V = FLinearColor::Black; M->GetVectorParameterValue(FHashedMaterialParameterInfo(Name), V); return V; }

static FSkinSlot SkinSlot(UMaterialInterface* M)
{
	FSkinSlot S;
	S.Base = M;
	const UMaterial* Root = M ? M->GetMaterial() : nullptr;
	if (!Root || !Cast<UMaterialInstanceConstant>(M)) return S;
	const FString Parent = Root->GetName();
	S.bLight = Parent == TEXT("M_HeroGlow") || Parent == TEXT("M_Embers");
	S.bHero = Parent == TEXT("M_Hero") || Parent == TEXT("M_HeroCloth") || Parent == TEXT("M_HeroMask");
	if (!S.bLight && !S.bHero) return S;
	// MI_<Class>_<Kind>
	FString Left;
	if (!M->GetName().Split(TEXT("_"), &Left, &S.Kind, ESearchCase::CaseSensitive, ESearchDir::FromEnd)) { S.bHero = S.bLight = false; return S; }
	if (S.bLight) { S.Part = EPart::Glow; return S; }
	for (int32 i = 0; i <= int32(EPart::Glow); ++i) if (SkinKinds(EPart(i)).Contains(S.Kind)) S.Part = EPart(i);
	S.bEmblem = SkinNumber(M, TEXT("EmblemOn")) > 0.f;
	return S;
}

static void SkinSlots(const USkeletalMesh* Mesh, TArray<FSkinSlot>& Out) { if (Mesh) for (const FSkeletalMaterial& M : Mesh->GetMaterials()) Out.Add(SkinSlot(M.MaterialInterface)); }
static void SkinSlots(const UStaticMesh* Mesh, TArray<FSkinSlot>& Out) { if (Mesh) for (const FStaticMaterial& M : Mesh->GetStaticMaterials()) Out.Add(SkinSlot(M.MaterialInterface)); }

/** Colour that stands for a whole family on this costume. */
static bool SkinReference(const TArray<FSkinSlot>& Slots, EPart Part, FLinearColor& Out)
{
	if (Part > EPart::Glow) return false;
	if (Part == EPart::Glow) for (const FSkinSlot& S : Slots) if (S.bLight) { Out = SkinColor(S.Base, TEXT("Color")); if (Out.GetLuminance() <= 0.f) Out = FLinearColor(1.f, .26f, .05f); return true; }
	for (const FString& K : SkinKinds(Part)) for (const FSkinSlot& S : Slots) if (S.bHero && S.Kind == K) { Out = SkinColor(S.Base, TEXT("Tint")); return true; }
	return false;
}

struct FSkinInfo { uint32 Parts = 0; FLinearColor Colors[int32(EPart::Num)]; };

/** What a class can show, read from its real meshes: a new costume needs no list here. */
static const FSkinInfo& SkinInfo(FName Class)
{
	static TMap<FName, FSkinInfo> Known;
	if (const FSkinInfo* I = Known.Find(Class)) return *I;
	FSkinInfo I;
	for (FLinearColor& C : I.Colors) C = FLinearColor(.4f, .4f, .4f);
	const UDataTable* Table = LoadObject<UDataTable>(nullptr, TEXT("/Game/Data/DT_Classes.DT_Classes"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (const FSutureClassRow* Row = Table ? Table->FindRow<FSutureClassRow>(Class, TEXT("Skin"), false) : nullptr)
	{
		TArray<FSkinSlot> Slots;
		SkinSlots(Row->Mesh.LoadSynchronous(), Slots);
		SkinSlots(Row->Weapon.LoadSynchronous(), Slots);
		SkinSlots(Row->Offhand.LoadSynchronous(), Slots);
		for (int32 i = 0; i <= int32(EPart::Glow); ++i) if (SkinReference(Slots, EPart(i), I.Colors[i])) I.Parts |= 1 << i;
		for (const FSkinSlot& S : Slots)
		{
			if (S.bEmblem) { I.Parts |= 1 << int32(EPart::Emblem); I.Colors[int32(EPart::Emblem)] = SkinColor(S.Base, TEXT("EmblemColor")); }
			if (S.bHero) I.Parts |= 1 << int32(EPart::Wear);
		}
	}
	return Known.Add(Class, I);
}

bool SutureSkins::Has(FName Class, EPart Part) { return Part < EPart::Num && (SkinInfo(Class).Parts & (1 << int32(Part))) != 0; }
FLinearColor SutureSkins::Original(FName Class, EPart Part) { return Part < EPart::Num ? SkinInfo(Class).Colors[int32(Part)] : FLinearColor::Gray; }

FSutureSkin SutureSkins::Random(FName Class)
{
	FSutureSkin S;
	for (int32 i = 0; i < int32(EPart::Num); ++i) if (Has(Class, EPart(i))) Value(S, EPart(i)) = uint8(FMath::RandHelper(Options(EPart(i)).Num()));
	return S;
}

/** New colour of one material: the choice, as much lighter or darker as this material was in its family. */
static FLinearColor SkinShade(const FLinearColor& Choice, const FLinearColor& Was, const FLinearColor& Reference)
{
	const float Ratio = FMath::Pow(FMath::Max(Was.GetLuminance(), .0005f) / FMath::Max(Reference.GetLuminance(), .0005f), .75f);
	FLinearColor C = Choice * FMath::Clamp(Ratio, .22f, 3.f);
	// Nothing in this world is whiter than bone.
	if (const float Top = C.GetMax(); Top > .78f) C *= .78f / Top;
	C.A = 1.f;
	return C;
}

/** Rubbed edges: bare metal, faded cloth, or pale leather under the dye. */
static FLinearColor SkinEdge(const FLinearColor& Tint, EPart Part)
{
	const FLinearColor Hue = Tint * (1.f / FMath::Max(Tint.GetMax(), .001f));
	if (Part == EPart::Metal || Part == EPart::Trim) { FLinearColor C = FMath::Lerp(FLinearColor(.74f, .74f, .74f), Hue * .74f, .55f); C.A = 1.f; return C; }
	const float Gain = Part == EPart::Leather ? 2.3f : 1.5f, Dust = Part == EPart::Leather ? .022f : .017f;
	return FLinearColor(FMath::Min(Tint.R * Gain + Dust, .75f), FMath::Min(Tint.G * Gain + Dust * .92f, .75f), FMath::Min(Tint.B * Gain + Dust * .84f, .75f));
}

/** Settings of one dynamic material. */
static void SkinDress(UMaterialInstanceDynamic* Mid, const FSkinSlot& S, FSutureSkin Skin, const TArray<FSkinSlot>& Slots)
{
	auto Choice = [&Skin](EPart P) { return SutureSkins::Value(Skin, P); };
	auto New = [&](EPart P, const FLinearColor& Was, FLinearColor& Out) { FLinearColor Ref; if (!Choice(P) || !SkinReference(Slots, P, Ref)) return false; Out = SkinShade(SutureSkins::Options(P)[Choice(P)].Swatch, Was, Ref); return true; };
	if (S.Part == EPart::Glow && Choice(EPart::Glow))
	{
		const FLinearColor C = SutureSkins::Options(EPart::Glow)[Choice(EPart::Glow)].Swatch;
		if (S.bLight)
		{
			// The coals are orange by themselves and their colour only multiplies: take the orange out first.
			const bool bCoal = S.Base->GetMaterial()->GetName() == TEXT("M_Embers");
			Mid->SetVectorParameterValue("Color", bCoal ? FLinearColor(C.R, C.G / .22f, C.B / .032f) * (.36f / FMath::Max(C.GetLuminance(), .12f)) : C);
			return;
		}
		// Cut stones are dark and deep: the square of the light.
		FLinearColor T = C * C * SkinColor(S.Base, TEXT("Tint")).GetMax();
		T.A = 1.f;
		Mid->SetVectorParameterValue("Tint", T);
		Mid->SetVectorParameterValue("WearColor", T * 1.8f);
	}
	FLinearColor C;
	if (S.Part < EPart::Glow && New(S.Part, SkinColor(S.Base, TEXT("Tint")), C))
	{
		Mid->SetVectorParameterValue("Tint", C);
		Mid->SetVectorParameterValue("WearColor", SkinEdge(C, S.Part));
	}
	// Embroidered hems: the ground is the cloth they are sewn on.
	if (SkinNumber(S.Base, TEXT("TrimCloth")) > .5f)
	{
		const FLinearColor Back = SkinColor(S.Base, TEXT("TrimBack"));
		FLinearColor A = FLinearColor::Black, B = A;
		SkinReference(Slots, EPart::ClothA, A);
		SkinReference(Slots, EPart::ClothB, B);
		const bool bSecond = FLinearColor::Dist(Back, B) < .01f && FLinearColor::Dist(Back, B) < FLinearColor::Dist(Back, A);
		const EPart Under = bSecond ? EPart::ClothB : EPart::ClothA;
		if (New(Under, bSecond ? B : A, C)) Mid->SetVectorParameterValue("TrimBack", C);
	}
	if (S.bEmblem)
	{
		if (Skin.Emblem) Mid->SetScalarParameterValue("EmblemIndex", Skin.Emblem - 1);
		const FLinearColor Was = SkinColor(S.Base, TEXT("EmblemColor"));
		if (New(EPart::Trim, Was, C)) Mid->SetVectorParameterValue("EmblemColor", C);
	}
	if (Skin.Wear)
	{
		// New, worn, ruined.
		static const float Rub[] = { 1.f, .22f, 1.45f, 2.1f }, Soil[] = { 1.f, .25f, 1.35f, 1.9f }, Spot[] = { 1.f, .45f, 1.3f, 1.8f }, Cut[] = { 1.f, .12f, 1.5f, 2.2f }, Dull[] = { 0.f, -.035f, .03f, .085f };
		const int32 W = Skin.Wear;
		auto Scale = [&](const TCHAR* Name, float By, float Top) { Mid->SetScalarParameterValue(Name, FMath::Min(SkinNumber(S.Base, Name) * By, Top)); };
		Scale(TEXT("Wear"), Rub[W], 2.4f);
		Scale(TEXT("Dirt"), Soil[W], 2.4f);
		Scale(TEXT("Stain"), Spot[W], 1.2f);
		Scale(TEXT("Scratch"), Cut[W], 1.8f);
		Mid->SetScalarParameterValue("RoughAdd", SkinNumber(S.Base, TEXT("RoughAdd")) + Dull[W]);
	}
}

/** True if this skin changes anything on this material. */
static bool SkinTouches(const FSkinSlot& S, const FSutureSkin& Skin)
{
	FSutureSkin K = Skin;
	if (S.bLight) return Skin.Glow != 0;
	if (!S.bHero) return false;
	if (S.Part < EPart::Num && (SutureSkins::Value(K, S.Part) || Skin.Wear)) return true;
	if (S.bEmblem && (Skin.Emblem || Skin.Trim)) return true;
	return (Skin.ClothA || Skin.ClothB) && SkinNumber(S.Base, TEXT("TrimCloth")) > .5f;
}

void SutureSkins::Apply(USkeletalMeshComponent* Body, UStaticMeshComponent* Weapon, UStaticMeshComponent* Offhand, FName Class, const FSutureSkin& In)
{
	if (!FApp::CanEverRender()) return;
	FSutureSkin Skin = In;
	Skin.Clamp();
	UMeshComponent* Parts[] = { Body, Weapon, Offhand };
	TArray<FSkinSlot> Slots[3], All;
	if (Body) SkinSlots(Body->GetSkeletalMeshAsset(), Slots[0]);
	if (Weapon) SkinSlots(Weapon->GetStaticMesh(), Slots[1]);
	if (Offhand) SkinSlots(Offhand->GetStaticMesh(), Slots[2]);
	for (const TArray<FSkinSlot>& L : Slots) All.Append(L);
	// One dynamic material for each source, shared by the body and the weapons. Those of the last skin serve again.
	TMap<UMaterialInterface*, UMaterialInstanceDynamic*> Made, Old;
	for (UMeshComponent* P : Parts)
	{
		if (!P) continue;
		bool bMine = false;
		for (UMaterialInterface* M : P->OverrideMaterials) if (UMaterialInstanceDynamic* Mid = Cast<UMaterialInstanceDynamic>(M)) { Old.Add(Mid->Parent, Mid); bMine = true; }
		if (bMine) P->EmptyOverrideMaterials();
	}
	if (Skin.IsOriginal()) { if (Old.Num()) UE_LOG(LogSuture, Display, TEXT("[SKIN] %s original, 0 dynamic materials"), *Class.ToString()); return; }
	for (int32 p = 0; p < 3; ++p) for (int32 i = 0; i < Slots[p].Num(); ++i)
	{
		const FSkinSlot& S = Slots[p][i];
		if (!SkinTouches(S, Skin)) continue;
		UMaterialInstanceDynamic*& Mid = Made.FindOrAdd(S.Base);
		if (!Mid)
		{
			UMaterialInstanceDynamic** Again = Old.Find(S.Base);
			Mid = Again ? *Again : UMaterialInstanceDynamic::Create(S.Base, GetTransientPackage());
			if (Again) Mid->ClearParameterValues();
			SkinDress(Mid, S, Skin, All);
		}
		Parts[p]->SetMaterial(i, Mid);
	}
	UE_LOG(LogSuture, Display, TEXT("[SKIN] %s %s: %d dynamic materials for %d slots"), *Class.ToString(), *Skin.ToString(), Made.Num(), All.Num());
}
