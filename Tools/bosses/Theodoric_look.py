# Theodoric: dark bronze, green in the hollows, bright on the edges; old gold for the crown and the staples. The cracks (Crack, CrackOpen) and the eyes get their power from USutureBossTheodoric.
_T = dict(tex="Bronze", Tint=(.150, .082, .034), WearColor=(.62, .40, .19), Metal=1, Tiling=2.6, Rough=.95, RoughAdd=.02, Contrast=1., Bump=1., Stain=.9, Scratch=.6, Wear=1.25, Dirt=1.5, DirtColor=(.030, .105, .078), TrimOn=0)
_H = dict(GlowColor=(1., .20, .025), GlowPower=0)
LOOKS["Theodoric"] = dict(Metal=mix(_T, **_H), Metal2=mix(_T, Tint=(.095, .054, .026), Dirt=1.7), CrackLip=mix(_T, Tint=(.10, .045, .022), Wear=1.6, **_H),
    Trim=mix(_T, Tint=(.50, .30, .095), WearColor=(.95, .70, .33), Dirt=1.2, Rough=.85, **_H), Rivet=mix(_T, Tint=(.42, .25, .085), WearColor=(.9, .66, .30)),
    Mail=mix(MAIL, Tint=(.115, .075, .036), WearColor=(.55, .38, .19), Dirt=1.4, DirtColor=(.030, .095, .070)), Blade=mix(_T, Tint=(.40, .25, .115), WearColor=(1., .78, .46), Rough=.75, Dirt=.7, **_H),
    Leather=mix(LEATHER, Tint=(.045, .028, .018)), Leather2=mix(_T, Tint=(.085, .048, .024)), Sole=mix(_T, Tint=(.07, .042, .022)), Thread=mix(_T, Tint=(.5, .3, .1)), Black=mix(_T, Wear=0, Tint=(.010, .009, .008)),
    Suture=mix(GOLD, Tint=(.95, .62, .20), WearColor=(1., .84, .46), Rough=.7, Dirt=.3), Gem=mix(_T, Metal=0, Rough=.3, Wear=0, Dirt=0, Tint=(.30, .012, .010)),
    Crack=dict(glow=(1., .22, .03), power=0, parent="M_Embers"), CrackOpen=dict(glow=(1., .22, .03), power=0, parent="M_Embers"), Eye=dict(glow=(1., .42, .08), power=0))
