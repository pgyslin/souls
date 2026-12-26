# Theodoric, the bronze king. Slow and guarded, then split and burning (USutureBossTheodoric).
_K = dict(Stamina=0, bArmored="True", Sound="Theodoric_Creak"); _a = "A_Theodoric_"
attack("Theo_1", _a + "Sweep", Windup=1.0, Recovery=.8, PoiseDamage=48, Range=340, Angle=150, Lunge=200, MaxRange=420, **_K)
attack("Theo_2", _a + "Fall", Windup=1.25, Recovery=1.1, Damage=1.55, PoiseDamage=80, Range=370, Angle=60, Lunge=380, MinRange=120, MaxRange=650, Cooldown=4, **_K)
attack("Theo_3", _a + "Bash", Windup=.62, Recovery=.85, Damage=.8, PoiseDamage=70, Range=290, Angle=100, Lunge=260, MaxRange=300, Cooldown=6, Knockback=700, **_K)
attack("Theo_4", _a + "Charge", Windup=1.05, Active=.25, Recovery=1.15, Damage=1.25, PoiseDamage=80, Range=280, Angle=90, Lunge=950, MinRange=550, MaxRange=1400, Cooldown=8, Knockback=800, **_K)
attack("Theo_5", _a + "Thrust", Windup=.95, Recovery=.9, Damage=1.3, PoiseDamage=55, Range=390, Angle=40, Lunge=520, MinRange=250, MaxRange=850, Cooldown=5, **_K)
attack("Theo_6", _a + "Stomp", Type="Area", Windup=1.15, Recovery=.9, Damage=1.1, PoiseDamage=70, Range=0, Radius=430, Lunge=0, MaxRange=330, Cooldown=9, bParryable="False", Color=STEEL, **_K)
attack("Theo_7", _a + "Raze", Windup=.8, Recovery=.12, Damage=.8, PoiseDamage=40, Range=340, Angle=150, Lunge=260, MaxRange=450, Cooldown=7, Color=EMBER, **_K)
attack("Theo_7b", _a + "RazeBack", Windup=.55, Recovery=.12, Damage=.8, PoiseDamage=40, Range=340, Angle=150, Lunge=260, MaxRange=450, Color=EMBER, **_K)
attack("Theo_7c", _a + "RazeDown", Windup=.85, Recovery=1.3, Damage=1.4, PoiseDamage=80, Range=360, Angle=70, Lunge=360, MaxRange=700, Color=EMBER, **_K)
attack("Theo_8", _a + "Erupt", Type="Area", Windup=1.9, Recovery=1.4, Damage=1.7, PoiseDamage=95, Range=0, Radius=620, Lunge=0, MaxRange=700, Cooldown=16, bParryable="False", Color=EMBER, **_K)
attack("Theo_9", _a + "Drag", Windup=.9, Active=.25, Recovery=1.0, Damage=1.35, PoiseDamage=70, Range=350, Angle=110, Lunge=1050, MinRange=500, MaxRange=1500, Cooldown=7, Color=EMBER, **_K)
attack("Theo_0", _a + "Erupt", Type="Area", Windup=1, Recovery=1, Damage=.2, PoiseDamage=0, Range=0, Radius=115, Lunge=0, MaxRange=0, bParryable="False", Color=EMBER, **_K)
for _i in ("Theo_7", "Theo_7b", "Theo_7c", "Theo_8", "Theo_9"): at[_i]["Style"] = "Forg"
for _i in ("Theo_1", "Theo_2", "Theo_5", "Theo_6"): at[_i]["Style"] = "Guer"
FOES["Theodoric"] = lambda: foe("Théodoric, Roi de Bronze", "Theodoric", "Theodoric_Weapon", 1700, 40, 230, 170, 400, ["Theo_1", "Theo_2", "Theo_3", "Theo_4", "Theo_5", "Theo_6"], 2600, Title="Il veille encore sur un tombeau vide", Offhand=W.format("Theodoric_Shield"), Loco="Theodoric", Scale=1.6, CapsuleRadius=72, CapsuleHalfHeight=147,
    Aggro=6000, Leash=6000, AttackDelay=1.25, Phase2=arr(["Theo_7", "Theo_8", "Theo_9"]), Phase2At=.5, Intro=A.format("A_Intro_Theodoric"), bBoss="True", Seal=5, Color=EMBER, TurnRate=170, Logic="Theodoric")
LOCO_SETS["Theodoric"] = lambda: {**man, "Idle": A.format("A_Idle_Theodoric"), "Block": A.format("A_Block_Theodoric")}
