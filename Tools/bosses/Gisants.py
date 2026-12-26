# The two gisants: a couple of stone, one row each, the same rules (USutureBossGisants). The king is the boss of the arena and brings the queen.
_cold, _gold = col(.42, .72, 1), col(1, .72, .26)
_k = dict(Stamina=0, bArmored="True", Sound="SwingHeavy", Color=_gold, Style="Guer")
_q = dict(Stamina=0, bArmored="True", Sound="Cast", Color=_cold, Style="Cler")
_r, _s = "GisantRoi_{0}".format, "GisantReine_{0}".format
# King: slow and heavy. A sweep, its return, a chop that opens a crack, a charge, a fall on the sword.
attack("Giro_1", "A_" + _r(1), Windup=1.0, Recovery=.6, PoiseDamage=48, Range=330, Angle=160, Lunge=220, MaxRange=420, Knockback=200, **_k)
attack("Giro_2", "A_" + _r(2), Windup=.7, Recovery=.75, Damage=.95, PoiseDamage=45, Range=330, Angle=160, Lunge=230, MaxRange=430, Weight=.8, **_k)
attack("Giro_3", "A_" + _r(3), Windup=1.2, Recovery=1.25, Damage=1.45, PoiseDamage=75, Range=350, Angle=60, Lunge=260, MinRange=120, MaxRange=1100, Cooldown=7, **_k)
attack("Giro_4", "A_" + _r(4), Windup=1.05, Active=.3, Recovery=1.0, Damage=1.3, PoiseDamage=60, Range=250, Angle=80, Lunge=950, MinRange=500, MaxRange=1300, Cooldown=7, Knockback=550, **_k)
attack("Giro_5", "A_" + _r(5), Type="Area", Windup=1.15, Recovery=1.15, Damage=1.4, PoiseDamage=80, Range=0, Radius=400, Lunge=480, MinRange=150, MaxRange=750, Cooldown=9, Duration=.12, bParryable="False", **_k)
# The thrust that ends the chain, and the heel for whoever hugs his legs. Giro_2 and Giro_6 only follow another blow (see ChainTick).
attack("Giro_6", "A_" + _r(6), Windup=1.05, Recovery=1.2, Damage=1.25, PoiseDamage=60, Range=470, Angle=34, Lunge=330, MaxRange=560, Knockback=420, **_k)
attack("Giro_7", "A_" + _r(7), Type="Area", Windup=.8, Recovery=.8, Damage=.75, PoiseDamage=55, Range=0, Radius=330, Lunge=0, MaxRange=110, Cooldown=6, Knockback=520, Duration=.12, bParryable="False", **_k)
attack("Giro_F", "", Type="Area", Damage=.8, PoiseDamage=35, Range=1, Radius=135, Duration=.38, bParryable="False", **_k)
attack("Giro_K", "A_" + _r("K"), Type="Heal", Contact=.60, Windup=2.4, Recovery=1.5, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, **{**_k, "Sound": "Cast"})
# Queen: circles that follow, tombstones, a wide turn when somebody is close, flames of the candelabrum, the prayer for the king.
attack("Gire_1", "A_" + _s(1), Type="Heal", Windup=1.0, Recovery=.9, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=150, MaxRange=2600, Cooldown=9, **_q)
attack("Gire_C", "", Type="Area", Damage=.85, PoiseDamage=30, Range=1, Radius=215, Duration=.95, bParryable="False", **_q)
attack("Gire_2", "A_" + _s(2), Type="Heal", Windup=1.1, Recovery=1.0, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=300, MaxRange=1900, Cooldown=8, **_q)
attack("Gire_S", "", Type="Area", Damage=1.1, PoiseDamage=45, Range=1, Radius=115, Knockback=260, Duration=.75, bParryable="False", **_q)
attack("Gire_3", "A_" + _s(3), Windup=.8, Active=.2, Recovery=.9, Damage=1.0, PoiseDamage=40, Range=290, Angle=230, Lunge=60, MaxRange=280, Cooldown=4, Knockback=520, **{**_q, "Sound": "SwingHeavy"})
attack("Gire_4", "A_" + _s(4), Type="Projectile", Windup=.95, Recovery=.8, Damage=.6, PoiseDamage=16, Speed=1350, Radius=26, Homing=24, Count=3, Spread=16, Lunge=0, MinRange=250, MaxRange=2400, Cooldown=4, **_q)
attack("Gire_5", "A_" + _s(5), Type="Heal", Contact=.62, Windup=3.0, Recovery=1.0, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=350, MaxRange=3000, Cooldown=24, Weight=1.6, **{**_q, "bArmored": "False", "Color": _gold})
# The thread: a line of light between the two bodies, for five seconds.
attack("Gire_6", "A_" + _s(6), Type="Heal", Windup=1.3, Recovery=.9, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=200, MaxRange=3000, Cooldown=16, Weight=1.3, **_q)
attack("Gire_T", "", Type="Area", Damage=.6, PoiseDamage=30, Range=1, Radius=60, Duration=.1, bParryable="False", **_q)
attack("Gire_K", "A_" + _s("K"), Type="Heal", Contact=.60, Windup=2.4, Recovery=1.5, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, **_q)
_body = lambda n: n if os.path.exists(os.path.join(ROOT, "..", "ArtSource", "Export", f"SK_{n}.fbx")) else "Vharn"
_arm = lambda n, o: n + "_Weapon" if os.path.exists(os.path.join(ROOT, "..", "ArtSource", "Export", f"SM_{n}_Weapon.fbx")) else o
LOCO_SETS["GisantRoi"] = lambda: {**man, "Idle": A.format("A_Idle_GisantRoi"), "Stagger": A.format("A_GisantRoi_Stagger"), "GuardBreak": A.format("A_GisantRoi_Broken"), "Death": A.format("A_GisantRoi_Death")}
LOCO_SETS["GisantReine"] = lambda: {**man, "Idle": A.format("A_Idle_GisantReine"), "Stagger": A.format("A_GisantReine_Stagger"), "GuardBreak": A.format("A_GisantReine_Broken"), "Death": A.format("A_GisantReine_Death"), "WalkSpeed": 170}
_both = dict(Aggro=6000, Leash=6000, bBoss="True", Seal=6, Logic="Gisants")
FOES["GisantRoi"] = lambda: foe("Le Gisant, Roi sans nom", _body("GisantRoi"), _arm("GisantRoi", "Anchorblade"), 1050, 38, 190, 165, 400, [f"Giro_{i}" for i in (1, 3, 4, 5, 7)], 1100, Loco="GisantRoi", Title="Ils ont juré de ne mourir qu'ensemble", Scale=1.5, CapsuleRadius=68, CapsuleHalfHeight=138,
    AttackDelay=1.25, Phase2=arr(["Gire_1", "Gire_2", "Gire_4"]), Phase2At=0, Intro=A.format("A_GisantRoi_Intro"), TurnRate=185, Color=_gold, **_both)
FOES["GisantReine"] = lambda: foe("La Gisante, Reine sans visage", _body("GisantReine"), _arm("GisantReine", "KingMaul"), 850, 34, 170, 175, 380, [f"Gire_{i}" for i in range(1, 7)], 1100, Loco="GisantReine", Title="Elle tient encore sa main", Scale=1.42, CapsuleRadius=60, CapsuleHalfHeight=131,
    AttackDelay=1.7, Phase2=arr(["Giro_1", "Giro_3", "Giro_5"]), Phase2At=0, Intro=A.format("A_GisantReine_Intro"), TurnRate=220, Color=_cold, **_both)
