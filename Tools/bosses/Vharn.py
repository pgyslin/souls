# Vharn, knight of the anchor (USutureBossVharn). Slow blows that say when they land; the anchor leaves the hand; at 55 % the gold wakes up.
class _Own(dict):
    """The table gives one style and one colour to every Vhar_ row further down; these rows keep their own: plain iron for the anchor, gold for what cannot be parried."""
    def __setitem__(s, k, v):
        if k not in ("Style", "Color"): super().__setitem__(k, v)
_K = dict(Color=col(.34, .27, .20), Stamina=0, bArmored="True", Sound="Vharn_Creak"); _a = "A_Vharn_"; _G = dict(Color=GOLD, bParryable="False")
attack("Vhar_1", _a + "Sweep", Windup=1.0, Recovery=.30, PoiseDamage=45, Range=370, Angle=160, Lunge=220, MaxRange=450, **_K)
attack("Vhar_1b", _a + "SweepBack", Windup=.68, Recovery=1.0, PoiseDamage=45, Range=370, Angle=160, Lunge=240, MaxRange=500, **_K)
attack("Vhar_1c", _a + "SweepLate", Windup=1.10, Recovery=1.05, Damage=1.15, PoiseDamage=50, Range=370, Angle=160, Lunge=260, MaxRange=500, **_K)
attack("Vhar_2", _a + "Beat", Windup=.85, Recovery=.35, Damage=1.05, PoiseDamage=50, Range=360, Angle=70, Lunge=260, MaxRange=520, Cooldown=4, **_K)
attack("Vhar_2b", _a + "BeatLate", Windup=1.28, Recovery=1.25, Damage=1.4, PoiseDamage=75, Range=370, Angle=70, Lunge=240, MaxRange=560, **_K)
attack("Vhar_3", _a + "Fall", Windup=1.5, Recovery=1.7, Damage=1.75, PoiseDamage=95, Range=380, Angle=60, Lunge=320, MaxRange=560, Cooldown=8, **_K)
attack("Vhar_4", _a + "Charge", Windup=1.0, Active=.35, Recovery=1.15, Damage=1.2, PoiseDamage=80, Range=260, Angle=100, Lunge=1000, MinRange=480, MaxRange=1300, Cooldown=8, Knockback=800, **_K)
attack("Vhar_5", _a + "Throw", Contact=.30, Windup=1.05, Active=.1, Recovery=2.2, Damage=1.1, PoiseDamage=60, Range=0, Angle=1, Lunge=0, MinRange=380, MaxRange=1500, Cooldown=9, bParryable="False", **_K)
attack("Vhar_6", _a + "Whirl", Windup=1.1, Recovery=1.0, Damage=1.1, PoiseDamage=60, Range=420, Angle=360, Lunge=60, MaxRange=360, Cooldown=9, **_K)
attack("Vhar_6b", _a + "Orbit", Contact=.20, Windup=1.6, Active=.1, Recovery=4.7, Damage=1.0, PoiseDamage=60, Range=0, Angle=1, Lunge=0, MaxRange=900, **{**_K, **_G})
attack("Vhar_7", _a + "Moor", Contact=.30, Windup=2.2, Active=.1, Recovery=5.1, Damage=1.3, PoiseDamage=80, Range=0, Angle=1, Lunge=0, MaxRange=700, Cooldown=32, **{**_K, **_G})
attack("Vhar_8", _a + "Swell", Windup=1.35, Recovery=1.6, Damage=1.1, PoiseDamage=45, Range=0, Angle=1, Lunge=0, MaxRange=1400, Cooldown=9, **{**_K, **_G})
attack("Vhar_9", _a + "Fall", Type="Area", Windup=1.5, Recovery=1, Damage=.8, PoiseDamage=40, Range=0, Radius=100, Lunge=0, MaxRange=0, **{**_K, **_G})
attack("Vhar_9b", _a + "Moor", Type="Area", Windup=1.5, Recovery=1, Damage=.75, PoiseDamage=40, Range=0, Radius=100, Lunge=0, MaxRange=0, **{**_K, **_G})
for _i in [i for i in at if i.startswith("Vhar_")]:
    at[_i]["Style"] = "Chev" if at[_i]["Color"] == GOLD else "None"
    at[_i] = _Own(at[_i])
FOES["Vharn"] = lambda: foe("Vharn, Chevalier de l'Ancre", "Vharn", "Vharn_Anchor", 1500, 40, 190, 190, 430, ["Vhar_1", "Vhar_2", "Vhar_3", "Vhar_4", "Vhar_5", "Vhar_6"], 1100, Title="Il garde une porte qui n'existe plus", Loco="Vharn", Scale=1.55, CapsuleRadius=70, CapsuleHalfHeight=143,
    Aggro=6000, Leash=6000, AttackDelay=1.15, Phase2=arr(["Vhar_7", "Vhar_8"]), Phase2At=.55, Intro=A.format("A_Intro_Vharn"), bBoss="True", Seal=1, Color=GOLD, TurnRate=200, Logic="Vharn")
LOCO_SETS["Vharn"] = lambda: {**man, "Idle": A.format("A_Idle_Vharn"), **{"Walk" + d: A.format("A_Vharn_Walk" + d) for d in "FBLR"}, "JogF": A.format("A_Vharn_RunF"), "JogB": "", "JogL": "", "JogR": "", "Stagger": A.format("A_Vharn_Stagger"), "GuardBreak": A.format("A_Vharn_Break"), "Death": A.format("A_Vharn_Death"), "WalkSpeed": 123, "JogSpeed": 277}
