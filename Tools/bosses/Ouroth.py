# Ouroth, le Dévoreur d'Univers. Rules in SutureBossOuroth.cpp. The names start with Ourt_: the old rows (Ouro_) are no longer used.
UGOLD = col(1., .66, .22)
UB_ = dict(Stamina=0, bArmored="True", Sound="SwingHeavy", Color=UGOLD)
# Summon with a count of -1 calls nobody: the rules of the boss strike themselves, where the hands, the teeth and the worlds fall.
UOWN = dict(UB_, Type="Summon", Count=-1, Lunge=0, bParryable="False")
_u = lambda n: f"A_Ouroth_{n}"
_claw = dict(UB_, Active=.20, Damage=1.05, PoiseDamage=60, Range=410, Angle=165, Lunge=230, MaxRange=620, Knockback=420)
attack("Ourt_ClawR", _u("Claw"), Windup=1.0, Recovery=1.0, **_claw)
attack("Ourt_ClawL", _u("ClawL"), Windup=.92, Recovery=1.05, **_claw)
# The same hands, held longer in the air: they catch those who dodge by habit.
attack("Ourt_LateR", _u("Claw"), Windup=1.5, Recovery=1.05, **{**_claw, "Damage": 1.2})
attack("Ourt_LateL", _u("ClawL"), Windup=1.5, Recovery=1.05, **{**_claw, "Damage": 1.2})
attack("Ourt_Slam", _u("Slam"), Windup=1.35, Recovery=1.6, Damage=1.45, PoiseDamage=90, Range=0, Radius=360, MaxRange=560, Cooldown=6, Knockback=550, **UOWN)
attack("Ourt_Hammer", _u("Hammer"), Windup=1.25, Recovery=1.65, Damage=1.15, PoiseDamage=70, Range=0, Radius=290, MaxRange=480, Cooldown=8, Knockback=400, **UOWN)
attack("Ourt_Sweep", _u("Sweep"), Windup=1.15, Recovery=1.45, Damage=1.05, PoiseDamage=65, Range=0, Radius=610, MaxRange=170, Cooldown=5, Weight=2.5, Knockback=750, **UOWN)
attack("Ourt_Bite", _u("Bite"), Windup=1.15, Recovery=1.45, Damage=1.5, PoiseDamage=80, Range=0, Radius=265, MaxRange=430, Cooldown=6, Knockback=350, **UOWN)
attack("Ourt_Bite2", _u("Bite2"), Windup=.85, Recovery=1.5, Damage=1.4, PoiseDamage=80, Range=0, Radius=265, Knockback=350, **UOWN)
attack("Ourt_Throw", _u("Throw"), Windup=1.35, Recovery=1.2, Damage=0, Range=0, MinRange=350, MaxRange=4500, Cooldown=5, Weight=1.4, **UOWN)
attack("Ourt_Throw2", _u("Throw2"), Windup=1.5, Recovery=2.1, Damage=0, Range=0, MinRange=300, MaxRange=4500, Cooldown=13, **UOWN)
# Blow of the worlds, used by the circles they open in the ground.
attack("Ourt_World", "", Windup=.1, Damage=.95, PoiseDamage=45, Range=0, Radius=250, Knockback=250, **UOWN)
attack("Ourt_Inhale", _u("Inhale"), Windup=1.5, Active=4.0, Recovery=1.9, Damage=2.1, PoiseDamage=100, Range=0, Radius=660, MinRange=0, MaxRange=4500, Cooldown=26, Weight=1.2, Knockback=800, **UOWN)
attack("Ourt_Rush", _u("Rush"), Windup=1.25, Active=1.25, Recovery=1.35, Damage=1.25, PoiseDamage=80, Range=70, Angle=190, Lunge=1500, MinRange=650, MaxRange=2600, Cooldown=9, Weight=1.5, Knockback=750, **{**UB_, "bParryable": "False"})
attack("Ourt_Rain", _u("Rain"), Windup=1.4, Recovery=2.4, Damage=1.2, PoiseDamage=60, Range=0, Radius=235, MinRange=0, MaxRange=4500, Cooldown=20, Knockback=300, **UOWN)
attack("Ourt_Seams", _u("Seams"), Windup=1.9, Recovery=3.0, Damage=1.5, PoiseDamage=80, Range=0, MinRange=0, MaxRange=4500, Cooldown=17, Weight=2.2, Knockback=450, **UOWN)
attack("Ourt_TurnL", _u("TurnL"), Windup=.55, Recovery=.60, Damage=0, Range=0, **UOWN)
attack("Ourt_TurnR", _u("TurnR"), Windup=.55, Recovery=.60, Damage=0, Range=0, **UOWN)
attack("Ourt_Phase2", _u("Phase2"), Windup=2.7, Recovery=3.3, Damage=.6, PoiseDamage=20, Range=0, Knockback=700, **UOWN)
attack("Ourt_Phase3", _u("Phase3"), Windup=3.0, Recovery=3.6, Damage=.7, PoiseDamage=20, Range=0, Knockback=800, **UOWN)
def _ouroth_loco():
    k = lambda n: A.format(_u(n))
    return {**beast("Ouroth", 200, "spine", True), "WalkB": k("WalkB"), "WalkL": k("WalkL"), "WalkR": k("WalkR"), "JogF": k("Run"), "JogSpeed": 620, "GuardBreak": k("Break")}
LOCO_SETS["Devoreur"] = _ouroth_loco
FOES["Ouroth"] = lambda: foe("Ouroth, le Dévoreur d'Univers", "Ouroth", "", 4200, 40, 340, 210, 560, ["Ourt_ClawR", "Ourt_ClawL", "Ourt_Slam", "Ourt_Sweep", "Ourt_Bite", "Ourt_Throw", "Ourt_Rush"], 6000, Title="Tout ce qui fut est en lui", Loco="Devoreur",
    CapsuleRadius=230, CapsuleHalfHeight=330, Aggro=9000, Leash=9000, AttackDelay=1.15, Phase2=arr(["Ourt_Inhale", "Ourt_Hammer", "Ourt_Rain", "Ourt_Throw2"]), Phase3=arr(["Ourt_Seams"]), Phase2At=.68, Phase3At=.34, Intro=A.format("A_Ouroth_Intro"), bBoss="True", Seal=4, Color=UGOLD, TurnRate=95, Logic="Ouroth")
