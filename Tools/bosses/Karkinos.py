# Karkinos, the giant crab that hunts under the sand. Rules in SutureBossKarkinos.cpp.
KSAND = col(.95, .66, .28)
KB_ = dict(Stamina=0, bArmored="True", Sound="SwingHeavy", Color=KSAND)
# Summon with a count of -1 calls nobody: the rules of the boss make the blow themselves, in front of the claws or around the body.
KOWN = dict(KB_, Type="Summon", Count=-1, Lunge=0, bParryable="False")
attack("Kark_1", "A_Karkinos_SweepL", Windup=.95, Active=.16, Recovery=.85, PoiseDamage=45, Range=310, Angle=170, Lunge=120, MaxRange=360, Knockback=350, **KB_)
attack("Kark_2", "A_Karkinos_SweepR", Windup=.95, Active=.16, Recovery=.85, PoiseDamage=45, Range=310, Angle=170, Lunge=120, MaxRange=360, Knockback=350, **KB_)
attack("Kark_3", "A_Karkinos_Pinch", Windup=1.05, Active=.12, Recovery=.95, Damage=1.45, PoiseDamage=60, Range=330, Angle=56, Lunge=360, MinRange=120, MaxRange=620, Cooldown=5, **KB_)
attack("Kark_4", "A_Karkinos_Slam", Windup=1.2, Recovery=1.0, Damage=1.4, PoiseDamage=75, Range=480, Radius=300, MaxRange=430, Cooldown=6, **KOWN)
attack("Kark_5", "A_Karkinos_Spray", Type="Projectile", Windup=1.0, Recovery=.9, Damage=.6, PoiseDamage=16, Speed=1500, Radius=24, Count=7, Spread=30, Lunge=0, MinRange=300, MaxRange=2600, Cooldown=6, **KB_)
attack("Kark_6", "A_Karkinos_Bury", Windup=1.1, Active=.05, Recovery=1.0, Damage=0, Range=0, MaxRange=3000, Cooldown=4, Weight=6, **KOWN)
attack("Kark_7", "A_Karkinos_Emerge", Windup=.65, Active=.1, Recovery=.95, Damage=1.4, PoiseDamage=80, Range=300, Radius=300, Knockback=650, **KOWN)
attack("Kark_8", "A_Karkinos_Rush", Windup=1.0, Active=.55, Recovery=.9, Damage=1.2, PoiseDamage=60, Range=90, Angle=170, Lunge=1350, MinRange=350, MaxRange=1300, Cooldown=8, Knockback=600, **{**KB_, "bParryable": "False"})
attack("Kark_9", "A_Karkinos_Stab", Windup=.8, Active=.14, Recovery=.75, Damage=1.1, PoiseDamage=40, Range=260, Angle=80, Lunge=220, MaxRange=430, **KB_)
attack("Kark_10", "A_Karkinos_Crush", Windup=1.15, Recovery=1.05, Damage=1.35, PoiseDamage=75, Range=430, Radius=430, MaxRange=330, Cooldown=8, **KOWN)
attack("Kark_11", "A_Karkinos_Geyser", Windup=1.0, Recovery=1.0, Damage=1., PoiseDamage=45, Range=0, Radius=200, MinRange=150, MaxRange=3000, Cooldown=11, **KOWN)
# Started by the rules alone: the second blow of a chain, the back legs, the shell that bursts.
for _i, _c in ((12, "HammerL"), (13, "HammerR")): attack(f"Kark_{_i}", f"A_Karkinos_{_c}", Windup=.78, Recovery=1.05, Damage=1.25, PoiseDamage=60, Range=470, Radius=215, **KOWN)
attack("Kark_14", "A_Karkinos_Kick", Windup=.85, Recovery=.85, Damage=1.15, PoiseDamage=55, Range=300, Radius=250, Knockback=500, **KOWN)
attack("Kark_15", "A_Karkinos_Rage", Windup=1.45, Active=.1, Recovery=1.65, Damage=0, Range=0, **KOWN)
def _karkinos_loco():
    k = lambda n: A.format(f"A_Karkinos_{n}")
    return {**beast("Karkinos", 230, "body"), "WalkB": k("WalkB"), "WalkL": k("WalkL"), "WalkR": k("WalkR"), "GuardBreak": k("Break"), "Rest": k("Buried")}
LOCO_SETS["Karkinos"] = _karkinos_loco
FOES["Karkinos"] = lambda: foe("Karkinos, la Faim des Sables", "Karkinos", "", 1800, 38, 240, 230, 430, ["Kark_1", "Kark_2", "Kark_3", "Kark_4", "Kark_5", "Kark_6", "Kark_9", "Kark_10"], 2400, Title="Il a cousu l'épave à son dos", Loco="Karkinos",
    CapsuleRadius=138, CapsuleHalfHeight=140, Aggro=6000, Leash=6000, AttackDelay=1.15, Phase2=arr(["Kark_8", "Kark_11"]), Phase2At=.5, Intro=A.format("A_Karkinos_Intro"), bBoss="True", Seal=8, Color=KSAND, TurnRate=115, Logic="Karkinos")
