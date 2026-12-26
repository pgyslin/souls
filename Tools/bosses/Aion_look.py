# Aion: basalt, old gilding, amber. Nothing of the clockmaker: no enamel, no violet, no light blue.
_G = dict(tex="Gold", Metal=1, Tiling=3, Rough=1.05, RoughAdd=.10, Contrast=.75, Bump=.8, Scratch=.45)
LOOKS["Aion"] = dict(
    Stone=dict(tex="SteelPit", Tint=(.052, .049, .047), WearColor=(.17, .155, .14), Metal=0, Tiling=2.4, Rough=1.15, RoughAdd=.10, Contrast=.9, Bump=1.3, Stain=.7, Scratch=.3, Wear=1.1, Dirt=1.1, DirtColor=(.030, .024, .018), Specular=.5),
    Gold=dict(_G, Tint=(.46, .265, .085), WearColor=(.86, .62, .28), Wear=1.1, Stain=.85, Dirt=1.6, DirtColor=(.030, .022, .014)),
    Carved=dict(_G, tex="Bronze", Tint=(.165, .105, .050), WearColor=(.82, .56, .22), Wear=1.15, Stain=.8, Dirt=1.7, DirtColor=(.020, .016, .012)),
    Mane=dict(_G, Tint=(.30, .165, .055), WearColor=(.88, .60, .24), Wear=1.1, Stain=.8, Dirt=1.7, DirtColor=(.024, .017, .011)),
    Vane=dict(_G, tex="Bronze", Tint=(.085, .062, .042), WearColor=(.62, .40, .15), Wear=1., Stain=.7, Dirt=1.2, DirtColor=(.022, .017, .012)),
    Scale=dict(tex="SteelPit", Tint=(.040, .036, .030), WearColor=(.80, .52, .18), Metal=.75, Tiling=5, Rough=.72, RoughAdd=.02, Contrast=.7, Bump=.7, Stain=.5, Scratch=.2, Wear=1.1, Dirt=1.3, DirtColor=(.016, .012, .009), Specular=.6),
    Trim=dict(Tint=(.62, .370, .115), WearColor=(.92, .70, .36), Stain=.6, Dirt=1.6), Rivet=dict(Tint=(.74, .46, .16)),
    Metal2=dict(_G, tex="Bronze", Tint=(.11, .075, .045), WearColor=(.55, .38, .18), Wear=1., Stain=.6, Dirt=1.4, DirtColor=(.02, .015, .01)),
    Maw=dict(tex="LeatherSmooth", Tint=(.055, .016, .010), WearColor=(.16, .05, .03), Rough=.6, Contrast=.5, Bump=.6, Stain=.5, Wear=.6, Dirt=1.),
    ClothA=dict(tex="Wool", Tint=(.030, .0175, .0110), WearColor=(.085, .055, .032), Wear=.8, Tiling=7, Fuzz=.0, FuzzAmount=.12, Contrast=.9, Bump=1.5, Dirt=1.1, DirtColor=(.022, .017, .012), Stain=.7),
    Hem=dict(Tint=(.36, .215, .070), WearColor=(.60, .42, .18)), Leather2=dict(Tint=(.034, .021, .013), WearColor=(.14, .09, .05)), Bone=dict(Tint=(.50, .40, .25)), Glow=dict(glow=(1., .46, .09), power=9))
