# L'Écorché: old carved stone and dried leather, a shroud the colour of dust, gold staples, red thread. Never flesh.
LOOKS["Ecorche"] = dict(
    Skin=dict(tex="LeatherCracked", Tint=(.150, .108, .070), WearColor=(.46, .39, .29), Rough=.95, Tiling=2.6, Contrast=.85, Bump=1.2, Stain=.6, Wear=1.25, Dirt=1.6, DirtColor=(.030, .018, .011), Specular=.4),
    Bone=dict(tex="LeatherCracked", Tint=(.40, .33, .225), WearColor=(.68, .60, .47), Rough=.85, Tiling=3, Dirt=1.4, DirtColor=(.055, .032, .017)),
    Heart=dict(tex="LeatherCracked", Tint=(.085, .0135, .0110), WearColor=(.34, .110, .075), Rough=.62, Tiling=5, Contrast=.9, Bump=1.3, Stain=.5, Wear=1.1, Dirt=1.1, DirtColor=(.018, .007, .006), Specular=.6),
    ClothA=dict(tex="Linen", Tint=(.150, .130, .102), WearColor=(.30, .27, .22), Wear=.9, Tiling=6, Contrast=1., Bump=1.6, Fuzz=.0, FuzzAmount=.12, Dirt=1.5, DirtColor=(.030, .020, .014), Stain=1.),
    ClothB=dict(tex="Linen", Tint=(.070, .056, .045), WearColor=(.165, .140, .112), Wear=.9, Tiling=6, Contrast=1., Bump=1.6, Fuzz=.0, FuzzAmount=.12, Dirt=1.4, DirtColor=(.020, .013, .010), Stain=1.),
    ThreadR=mix(COMMON["Thread"], Tint=(.300, .0110, .0085), WearColor=(.46, .040, .028)),
    Thread=dict(Tint=(.46, .32, .12)), Rivet=dict(Tint=(.72, .46, .15), WearColor=(.92, .74, .42)), Trim=dict(TrimOn=0, tex="Bronze", Tint=(.52, .31, .10), WearColor=(.86, .64, .32), Wear=1.1, Stain=.7, Dirt=1.3),
    Glow=dict(glow=(1., .035, .018), power=11))
