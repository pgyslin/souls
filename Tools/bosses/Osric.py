# Osric, seven kings in one body (USutureBossOsric). Each king lends one attack with its own rhythm; the letters b and c are the answers of the next kings.
_O = dict(Stamina=0, bArmored="True", Sound="SwingHeavy"); _o = "A_Osric_"; _pale = col(.62, .44, 1)
_N = dict(Type="Summon", Damage=0, PoiseDamage=0, Range=0, Lunge=0, Count=-1, SummonId="None", bParryable="False", Color=_pale)   # The rules do the work, the row only gives the times.
attack("Osrk_1", _o + "Sweep", Windup=.95, Recovery=.62, PoiseDamage=50, Range=310, Angle=160, Lunge=230, MaxRange=400, **_O)
attack("Osrk_1b", _o + "Back", Windup=.62, Recovery=.80, PoiseDamage=50, Range=310, Angle=170, Lunge=200, MaxRange=400, **_O)
attack("Osrk_1c", _o + "United", Windup=1.30, Recovery=1.35, Damage=1.5, PoiseDamage=85, Range=350, Angle=70, Lunge=320, MinRange=60, MaxRange=560, Cooldown=5, **_O)
attack("Osrk_2", _o + "Lance", Windup=1.0, Active=.2, Recovery=1.1, Damage=1.25, PoiseDamage=60, Range=330, Angle=45, Lunge=820, MinRange=420, MaxRange=1150, Cooldown=5, Weight=1.3, **_O)
attack("Osrk_3", _o + "Kneel", Type="Area", Windup=1.2, Recovery=1.25, Damage=1.2, PoiseDamage=75, Range=0, Radius=420, Lunge=0, MaxRange=300, Cooldown=10, bParryable="False", Color=_pale, Knockback=400, **_O)
attack("Osrk_4", _o + "Vanish", Windup=.70, Recovery=2.0, MinRange=380, MaxRange=2600, Cooldown=9, Weight=1.4, **{**_O, **_N, "Sound": "Osric_Fade"})
attack("Osrk_4b", _o + "Return", Type="Area", Windup=.85, Recovery=1.25, Damage=1.35, PoiseDamage=70, Range=0, Radius=330, Lunge=0, bParryable="False", Color=_pale, **_O)
attack("Osrk_5", _o + "Raise", Windup=1.4, Recovery=1.3, MaxRange=2600, Cooldown=30, Weight=2, **{**_O, **_N, "Sound": "Cast"})
attack("Osrk_6", _o + "Whirl", Windup=.80, Active=.25, Recovery=1.0, Damage=1.1, PoiseDamage=55, Range=310, Angle=360, Lunge=0, MaxRange=330, Cooldown=6, Knockback=450, Weight=1.8, **_O)
# From 60 %: the kings leave the body.
attack("Osrk_P", _o + "Unravel", Windup=1.7, Recovery=1.9, **{**_O, **_N, "Sound": "Roar"})
attack("Osrk_7", _o + "Procession", Windup=1.2, Recovery=3.4, MaxRange=2600, Cooldown=20, Weight=2, **{**_O, **_N, "Sound": "Cast"})
attack("Osrk_9", _o + "Seven", Windup=2.3, Recovery=1.9, Damage=1.9, PoiseDamage=110, Range=420, Angle=60, Lunge=180, MaxRange=1500, MinRange=0, Cooldown=21, Weight=1.5, bParryable="False", Color=GOLD, **_O)
attack("Osrk_F", "", Type="Area", Damage=.75, PoiseDamage=40, Range=0, Radius=135, Lunge=0, bParryable="False", Color=GOLD, **_O)
# Ghosts: Range is the distance from the ghost to the middle of its circle.
for _i, _c in enumerate(("King1", "King2", "King3", "King1", "King2", "King3")): attack(f"Osrk_K{_i + 1}", _o + _c, Type="Area", Damage=.75, PoiseDamage=34, Range=200, Radius=205, Lunge=0, Recovery=1.2, bParryable="False", Color=_pale, **_O)
attack("Osrk_E1", _o + "United", Type="Area", Damage=.8, PoiseDamage=45, Range=250, Radius=225, Lunge=0, bParryable="False", Color=_pale, **_O)
attack("Osrk_E2", _o + "Back", Type="Area", Damage=.7, PoiseDamage=35, Range=170, Radius=290, Lunge=0, bParryable="False", Color=_pale, **_O)
attack("Osrk_E3", _o + "Lance", Type="Area", Damage=.7, PoiseDamage=35, Range=300, Radius=200, Lunge=0, bParryable="False", Color=_pale, **_O)
for _i in ("Osrk_1", "Osrk_1b", "Osrk_1c", "Osrk_2", "Osrk_6", "Osrk_9"): at[_i]["Style"] = "Guer"; at[_i]["Color"] = GOLD if _i == "Osrk_9" else col(.95, .72, .52)
FOES["Osric"] = lambda: foe("Osric, le Roi Cousu", "Osric", "Osric_Maul" if os.path.exists("Content/Meshes/Weapons/SM_Osric_Maul.uasset") else "KingMaul", 1750, 39, 210, 200, 480, ["Osrk_1", "Osrk_1c", "Osrk_2", "Osrk_3", "Osrk_4", "Osrk_5", "Osrk_6"], 2800, Title="Sept rois dans une seule couronne", Loco="Osric", Scale=1.6, CapsuleRadius=74, CapsuleHalfHeight=147,
    Aggro=6000, Leash=6000, AttackDelay=1.15, Phase2=arr(["Osrk_7", "Osrk_9"]), Phase2At=.6, Intro=A.format("A_Intro_Osric2"), bBoss="True", Seal=3, Color=VOID, TurnRate=200, Logic="Osric")
LOCO_SETS["Osric"] = lambda: {**man, "Idle": A.format("A_Idle_Osric"), "WalkF": A.format("A_Osric_Walk"), **{q + d: A.format("A_Osric_Walk" + d) for q in ("Walk", "Jog") for d in "BLR" if q + d in man}, "JogF": A.format("A_Osric_Run"), "Stagger": A.format("A_Osric_Stagger"), "GuardBreak": A.format("A_Osric_Break"), "Death": A.format("A_Osric_Death"), "WalkSpeed": 105, "JogSpeed": 290}
