# L'Écorché: flayed skeleton that holds up his own heart. Rules in SutureBossEcorche: the heart is the weak point, his blows and threads steal life.
# Attacks 4, 5, 7 and 8 show the heart and leave it in the air for a moment. Ecor_9 is not an attack: he gets up from his knees.
_ = dict(Stamina=0, bArmored="True", Color=BLOOD)
attack("Ecor_1", "A_Ecorche_Lunge", Windup=.95, Recovery=.95, Damage=1.25, PoiseDamage=55, Range=330, Angle=50, Lunge=760, MinRange=300, MaxRange=1000, Cooldown=5, Sound="Ecorche_Needle", **_)
attack("Ecor_2", "A_Ecorche_Sweep", Windup=.85, Active=.22, Recovery=.75, Damage=1., PoiseDamage=45, Range=400, Angle=230, Lunge=160, MaxRange=430, Sound="Ecorche_Whip", **_)
attack("Ecor_3", "A_Ecorche_Harpoon", Type="Projectile", Contact=.42, Windup=1.0, Recovery=1.05, Damage=.85, PoiseDamage=22, Speed=2300, Radius=22, Lunge=0, MinRange=380, MaxRange=1500, Cooldown=8, Sound="Ecorche_Needle", **_)
attack("Ecor_4", "A_Ecorche_Drain", Type="Melee", Contact=.24, Windup=1.25, Active=4.4, Recovery=.6, Damage=.13, PoiseDamage=1, Radius=0, Range=-100, Lunge=0, MaxRange=1000, Cooldown=15, bParryable="False", Sound="Ecorche_Rise", **_)
attack("Ecor_5", "A_Ecorche_Circle", Type="Area", Windup=1.2, Recovery=.8, Damage=1.15, PoiseDamage=45, Range=1500, Radius=250, Count=6, Spread=450, Lunge=0, Duration=.85, MaxRange=1600, Cooldown=9, bParryable="False", Sound="Ecorche_Rise", **_)
attack("Ecor_6", "A_Ecorche_Leap", Type="Area", Windup=1.2, Recovery=1.05, Damage=1.4, PoiseDamage=70, Range=0, Radius=370, Lunge=0, MinRange=350, MaxRange=1400, Cooldown=8, bParryable="False", Sound="Explosion", **_)
attack("Ecor_7", "A_Ecorche_Waves", Type="Melee", Contact=.24, Windup=1.3, Active=3.5, Recovery=.6, Damage=.8, PoiseDamage=25, Radius=0, Range=-100, Lunge=0, MaxRange=1600, Cooldown=16, bParryable="False", Sound="Ecorche_Rise", **_)
attack("Ecor_8", "A_Ecorche_Threads", Type="Melee", Contact=.24, Windup=1.35, Active=4.4, Recovery=.6, Damage=.12, PoiseDamage=1, Radius=0, Range=-100, Lunge=0, MaxRange=1400, Cooldown=20, bParryable="False", Sound="Ecorche_Rise", **_)
attack("Ecor_9", "A_Ecorche_Rise", Type="Melee", Windup=.9, Active=.1, Recovery=.8, Damage=0, PoiseDamage=0, Radius=0, Range=-100, Lunge=0, MaxRange=0, Weight=0, bParryable="False", Sound="Ecorche_Bone", **_)
for _i in (1, 2, 5, 6): at[f"Ecor_{_i}"]["Style"] = "Mois"
LOCO_SETS["Ecorche"] = lambda: {**man, "Idle": A.format("A_Idle_Ecorche"), "Block": A.format("A_Ecorche_Hide"), "GuardBreak": A.format("A_Ecorche_Kneel"), "Death": A.format("A_Ecorche_Death"), "WalkSpeed": 165}
FOES["Ecorche"] = lambda: foe("L'Écorché", "Ecorche", "Ecorche_Weapon", 1600, 40, 200, 190, 440, ["Ecor_1", "Ecor_2", "Ecor_3", "Ecor_4", "Ecor_5", "Ecor_6"], 1800, Title="Il a donné son cœur, et le reprend à qui l'approche",
    Offhand=W.format("Ecorche_Coeur"), Loco="Ecorche", Scale=1.6, CapsuleRadius=66, CapsuleHalfHeight=147, Aggro=6000, Leash=6000, AttackDelay=1.15, TurnRate=210,
    Phase2=arr(["Ecor_7", "Ecor_8"]), Phase2At=.5, Intro=A.format("A_Intro_Ecorche"), bBoss="True", Seal=7, Color=BLOOD, Logic="Ecorche")
