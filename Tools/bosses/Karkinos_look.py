# Slots of Karkinos and of its loose pieces: MI_Karkinos_<Kind>.
LOOKS["Karkinos"] = dict(
    Shell=dict(tex="LeatherCracked", Tint=(.105, .044, .028), WearColor=(.33, .20, .125), Tiling=2.2, Rough=.82, RoughAdd=.02, Contrast=1., Bump=1.5, Stain=.75, Wear=1.0, Scratch=.6, Dirt=1.2, DirtColor=(.045, .040, .026), Specular=.6),
    Under=dict(tex="LeatherScale", Tint=(.060, .034, .026), WearColor=(.20, .125, .085), Tiling=3, Rough=.8, Contrast=1., Bump=1.3, Stain=.6, Wear=.9, Dirt=1.2, DirtColor=(.11, .085, .055)),
    Spine=dict(tex="LeatherCracked", Tint=(.20, .125, .070), WearColor=(.56, .46, .33), Tiling=4, Rough=.7, Contrast=.7, Bump=.8, Stain=.6, Wear=1.1, Dirt=1.3, DirtColor=(.05, .03, .018)),
    Barnacle=dict(tex="LeatherCracked", Tint=(.36, .33, .27), WearColor=(.56, .54, .48), Tiling=6, Rough=1., Contrast=.8, Bump=1., Stain=.5, Dirt=1.4, DirtColor=(.05, .055, .035)),
    Gold=mix(GOLD, TrimOn=0, Rough=.75), Flesh=dict(tex="LeatherSmooth", Tint=(.22, .034, .040), WearColor=(.46, .15, .13), Tiling=2, Rough=.42, Contrast=.7, Bump=1., Stain=.6, Wear=.8, Dirt=1.2, DirtColor=(.05, .008, .012), Specular=.8),
    Joint=dict(tex="LeatherBlack", Tint=(.026, .015, .014), WearColor=(.09, .055, .045), Tiling=3, Rough=.7, Contrast=.8, Bump=1., Stain=.5, Wear=.6, Dirt=.9, DirtColor=(.03, .024, .016)),
    Rust=mix(STEEL, tex="Iron", Tint=(.115, .058, .032), WearColor=(.30, .19, .12), Metal=.6, Stain=.9, Dirt=1.6, DirtColor=(.085, .033, .014), Wear=.8, RoughAdd=.2), Wood=dict(tex="LeatherOld", Tint=(.070, .050, .036), WearColor=(.19, .155, .12), Tiling=1.4, Rough=1.1, Contrast=1., Bump=1.6, Stain=.7, Wear=1., Dirt=1.2, DirtColor=(.03, .034, .02)),
    Weed=mix(CLOTH, tex="Linen", Tint=(.020, .036, .010), WearColor=(.06, .085, .03), Tiling=2, Rough=.6, Sway=5, Dirt=.8, DirtColor=(.02, .02, .01)), Sail=mix(CLOTH, tex="Canvas", Tint=(.24, .205, .155), WearColor=(.34, .30, .24), Tiling=4, Sway=6, Stain=.9, Dirt=1.4, DirtColor=(.05, .042, .028)),
    Eye=dict(glow=(1., .30, .03), power=2.6), Glow=dict(glow=(1., .50, .12), power=3.5),
    Sand=dict(tex="RustSpot", Tint=(.175, .135, .088), WearColor=(.26, .21, .145), Tiling=1.6, Rough=1.2, RoughAdd=.1, Contrast=.6, Bump=1.4, Stain=.7, Wear=.3, Dirt=.7, DirtColor=(.07, .052, .034), Specular=.2))
