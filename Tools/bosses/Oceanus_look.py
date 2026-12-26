# Looks of Oceanus: marble eaten by the sea, weed, wet rope, wreck timber, rusted anchor, gold in the breaks.
LOOKS["Oceanus"] = dict(
    Stone=dict(tex="LeatherCracked", Tint=(.300, .305, .275), WearColor=(.56, .55, .49), Tiling=1.6, Rough=.62, RoughAdd=.02, Contrast=.55, Bump=.45, Stain=.75, Wear=.9, Dirt=1.35, DirtColor=(.030, .052, .030), Specular=.55, Crease=0),
    Gold=mix(GOLD, TrimOn=0, Tint=(.86, .56, .17), WearColor=(1., .80, .42), Rough=.55, Dirt=.35, Wear=1.1, Stain=.2),
    Iron=mix(STEEL, tex="SteelPit", Tint=(.150, .098, .068), WearColor=(.40, .33, .28), Stain=.9, Dirt=1.4, DirtColor=(.105, .036, .012), Wear=.8, RoughAdd=.10),
    Wreck=dict(tex="LeatherOld", Tint=(.070, .054, .040), WearColor=(.210, .180, .140), Rough=.72, Tiling=1.6, Contrast=1.1, Bump=1.5, Stain=.8, Wear=1.1, Dirt=1.2, DirtColor=(.020, .034, .018)),
    Wreck2=dict(tex="LeatherOld", Tint=(.095, .082, .066), WearColor=(.260, .235, .195), Rough=.80, Tiling=1.4, Contrast=1.1, Bump=1.5, Stain=.9, Wear=1.1, Dirt=1.2, DirtColor=(.018, .030, .017)),
    Rope=mix(CLOTH, tex="Twill", Tint=(.190, .150, .092), WearColor=(.33, .28, .19), Tiling=14, Fuzz=.1, FuzzAmount=.2, Dirt=1.1, DirtColor=(.030, .036, .018), Rough=.85),
    Net=mix(CLOTH, tex="Twill", Tint=(.088, .092, .064), WearColor=(.17, .17, .12), Tiling=16, Fuzz=0, FuzzAmount=.1, Dirt=.9, DirtColor=(.020, .032, .018), Rough=.8, Sway=2),
    Sail=mix(CLOTH, tex="Canvas", Tint=(.098, .112, .098), WearColor=(.22, .23, .19), Tiling=5, Fuzz=0, FuzzAmount=.1, Contrast=1., Bump=1.5, Stain=1., Dirt=1.4, DirtColor=(.018, .030, .020), Rough=.75, Sway=2),
    Weed=dict(tex="LeatherSmooth", Tint=(.022, .040, .010), WearColor=(.085, .110, .022), Tiling=3, Rough=.34, RoughAdd=0, Contrast=.8, Bump=.8, Stain=.4, Wear=1., Dirt=.3, Specular=.75),
    Weed2=dict(tex="LeatherSmooth", Tint=(.050, .022, .010), WearColor=(.150, .075, .020), Tiling=3, Rough=.36, RoughAdd=0, Contrast=.8, Bump=.8, Stain=.4, Wear=1., Dirt=.3, Specular=.7),
    Barnacle=dict(tex="LeatherCracked", Tint=(.36, .35, .30), WearColor=(.66, .65, .58), Tiling=6, Rough=.9, Contrast=.7, Bump=.8, Stain=.6, Wear=1., Dirt=1.2, DirtColor=(.03, .035, .022)),
    Mussel=dict(tex="Fine", Tint=(.012, .016, .030), WearColor=(.12, .13, .18), Rough=.28, Contrast=.4, Bump=.4, Wear=.8, Dirt=.5, Specular=.7),
    Shell=dict(tex="LeatherSmooth", Tint=(.42, .29, .20), WearColor=(.72, .60, .48), Tiling=5, Rough=.5, Contrast=.5, Bump=.4, Wear=1., Stain=.5, Dirt=.8, DirtColor=(.05, .04, .025), Specular=.5),
    Glow=dict(glow=(.20, .95, .85), power=9))
