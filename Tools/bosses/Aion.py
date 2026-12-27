# Aïon, keeper of the hours: lion head, four wings, a snake round the body. Rules in SutureBossAion: his attacks come back as golden echoes, and domes slow the time.
# Aion_6 (dome) and Aion_7 (procession) do no damage by themselves: the rules place the dome and the echoes.
_gold = col(1, .62, .16)
_ = dict(Stamina=0, bArmored="True", Color=_gold)
attack("Aion_1", "A_Aion_Sweep", Windup=.85, Active=.2, Recovery=.8, Damage=1., PoiseDamage=45, Range=320, Angle=150, Lunge=160, MaxRange=400, Sound="SwingHeavy", **_)
attack("Aion_2", "A_Aion_Key", Windup=1., Active=.18, Recovery=.95, Damage=1.2, PoiseDamage=55, Range=360, Angle=45, Lunge=700, MinRange=300, MaxRange=1000, Cooldown=5, Sound="Aion_Key", **_)
attack("Aion_3", "A_Aion_Wings", Windup=1.05, Active=.2, Recovery=.95, Damage=.8, PoiseDamage=40, Range=430, Angle=200, Lunge=0, MaxRange=360, Cooldown=8, Knockback=900, bParryable="False", Sound="Aion_Wing", **_)
attack("Aion_4", "A_Aion_Snake", Type="Area", Windup=1., Recovery=1.05, Damage=1.05, PoiseDamage=40, Range=900, Radius=170, Lunge=0, MinRange=320, MaxRange=950, Cooldown=6, Duration=.35, bParryable="False", Sound="Aion_Bite", **_)
attack("Aion_5", "A_Aion_Dive", Type="Area", Windup=1.55, Recovery=1.1, Damage=1.4, PoiseDamage=70, Range=0, Radius=370, Lunge=0, MinRange=400, MaxRange=1500, Cooldown=10, bParryable="False", Sound="Explosion", **_)
attack("Aion_6", "A_Aion_Dome", Type="Heal", Windup=1.1, Recovery=.9, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=0, MaxRange=1600, Cooldown=24, Weight=2.5, Sound="Aion_Time", **_)
attack("Aion_7", "A_Aion_Procession", Type="Heal", Windup=1.5, Recovery=2.2, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MinRange=0, MaxRange=2000, Cooldown=22, Weight=3, Sound="Aion_Time", **_)
attack("Aion_8", "A_Aion_Feathers", Type="Area", Windup=1.15, Recovery=1., Damage=.85, PoiseDamage=30, Range=1500, Radius=165, Count=7, Spread=430, Lunge=0, MinRange=150, MaxRange=1700, Cooldown=9, Duration=.75, bParryable="False", Sound="Aion_Wing", **_)
# The second set of clips has to be in the game before the table names it.
_more = os.path.exists(os.path.join(ROOT, "..", "Content", "Anims", "A_Aion_Cry.uasset"))
if _more:
    # Aion_9: the cry between the two halves of the fight. Aion_10 only follows Aion_1. Aion_11 answers a player who stays behind him.
    attack("Aion_9", "A_Aion_Cry", Type="Heal", Windup=1.5, Recovery=1.9, Damage=0, PoiseDamage=0, Range=0, Radius=10, Lunge=0, MaxRange=0, Sound="Aion_Time", **_)
    attack("Aion_10", "A_Aion_Back", Windup=.62, Active=.2, Recovery=1.05, Damage=.95, PoiseDamage=45, Range=330, Angle=160, Lunge=260, MaxRange=0, Sound="SwingHeavy", **_)
    attack("Aion_11", "A_Aion_Turn", Windup=.8, Active=.28, Recovery=1., Damage=.95, PoiseDamage=45, Range=310, Angle=360, Lunge=0, MaxRange=420, Weight=6, Cooldown=5, Sound="SwingHeavy", **_)
    LOCO_SETS["Aion"] = lambda: {**man, "Idle": A.format("A_Idle_Aion"), **{f"{g}{d}": A.format(f"A_Aion_Glide{d}") for g in ("Walk", "Jog") for d in "FBLR"}, "JogF": A.format("A_Aion_RushF"),
        "Stagger": A.format("A_Aion_Stagger"), "GuardBreak": A.format("A_Aion_Broken"), "Death": A.format("A_Aion_Death"), "WalkSpeed": 100, "JogSpeed": 250}
else: LOCO_SETS["Aion"] = lambda: {**man, "Idle": A.format("A_Idle_Aion"), "WalkSpeed": 165}
FOES["Aion"] = lambda: foe("Aïon, Gardien des Heures", "Aion", "Aion_Weapon", 1900, 39, 250, 170, 420, [f"Aion_{i}" for i in range(1, 7)] + (["Aion_11"] if _more else []), 2000, Title="Il n'oublie aucune heure, et les rend toutes", Offhand=W.format("Aion_Cle"), Loco="Aion",
    Scale=1.7, CapsuleRadius=75, CapsuleHalfHeight=156, Aggro=6000, Leash=6000, AttackDelay=1.25, TurnRate=200, Phase2=arr(["Aion_7", "Aion_8"]), Phase2At=.5, Intro=A.format("A_Intro_Aion"), bBoss="True", Seal=10, Color=_gold, Logic="Aion")
