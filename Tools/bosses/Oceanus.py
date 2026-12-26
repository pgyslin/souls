# Océanus le Noyé: drowned marble colossus. Rules in SutureBossOceanus: the water rises with every step of his defeat, dry circles shrink from 4 to 2.
# Attacks 3 to 7 hurt through the water (ASutureOceanusTide), so their own radius is zero.
OCEAN = col(.12, .70, .66)
_ = dict(Stamina=0, bArmored="True", Color=OCEAN)
attack("Ocea_1", "A_Oceanus_Sweep", Windup=1.15, Active=.25, Recovery=1.0, Damage=1.1, PoiseDamage=60, Range=560, Angle=200, Lunge=160, MaxRange=620, Knockback=420, Sound="SwingHeavy", **_)
attack("Ocea_2", "A_Oceanus_Slam", Type="Area", Windup=1.35, Recovery=1.2, Damage=1.45, PoiseDamage=80, Range=0, Radius=430, Lunge=220, MaxRange=720, Cooldown=6, bParryable="False", Sound="SwingHeavy", **_)
attack("Ocea_3", "A_Oceanus_Wave", Type="Pull", Windup=1.55, Active=.2, Recovery=1.1, Damage=1., PoiseDamage=50, Range=0, Radius=0, Lunge=0, MinRange=420, MaxRange=2600, Cooldown=9, bParryable="False", Sound="SwingHeavy", **_)
attack("Ocea_4", "A_Oceanus_Whirl", Type="Pull", Contact=.36, Windup=1.6, Active=1.2, Recovery=.9, Damage=1., PoiseDamage=12, Range=0, Radius=0, Lunge=0, MinRange=0, MaxRange=2600, Cooldown=17, bParryable="False", Sound="SwingHeavy", **_)
attack("Ocea_5", "A_Oceanus_Chain", Type="Pull", Windup=1.3, Active=.5, Recovery=1.0, Damage=.95, PoiseDamage=45, Range=0, Radius=0, Lunge=0, MinRange=520, MaxRange=1700, Cooldown=9, bParryable="False", Sound="SwingHeavy", **_)
attack("Ocea_6", "A_Oceanus_Great", Type="Pull", Contact=.62, Windup=3.1, Active=.4, Recovery=1.5, Damage=1.7, PoiseDamage=90, Range=0, Radius=0, Lunge=0, MinRange=0, MaxRange=3200, Cooldown=26, Weight=1.3, bParryable="False", Sound="SwingHeavy", **_)
attack("Ocea_7", "A_Oceanus_Hands", Type="Pull", Contact=.30, Windup=1.3, Active=2.5, Recovery=.9, Damage=.75, PoiseDamage=35, Range=0, Radius=0, Lunge=0, MinRange=0, MaxRange=3200, Cooldown=17, bParryable="False", Sound="SwingHeavy", **_)
LOCO_SETS["Oceanus"] = lambda: {**man, "Idle": A.format("A_Idle_Oceanus"), "WalkSpeed": 150}
FOES["Oceanus"] = lambda: foe("Océanus le Noyé", "Oceanus", "Oceanus_Weapon", 1800, 40, 230, 175, 360, ["Ocea_1", "Ocea_2", "Ocea_3", "Ocea_4", "Ocea_5"], 2000, Title="La mer l'a pris sans pouvoir le digérer",
    Loco="Oceanus", Scale=2.3, CapsuleRadius=98, CapsuleHalfHeight=212, Aggro=6000, Leash=6000, AttackDelay=1.35, TurnRate=130,
    Phase2=arr(["Ocea_6", "Ocea_7"]), Phase2At=.5, Intro=A.format("A_Intro_Oceanus"), bBoss="True", Seal=9, Color=OCEAN, Logic="Oceanus")
