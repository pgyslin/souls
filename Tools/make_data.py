"""Writes the balance tables in Data/*.csv. Edit the numbers here, then run Tools/ue_import_data.py in Unreal."""
import csv, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Data")
A = "/Game/Anims/{0}.{0}"
M = "/Game/Characters/Mannequins/Anims/{0}/{1}.{1}"
col = lambda r, g, b: f"(R={r},G={g},B={b},A=1.0)"
STEEL, EMBER, ARC, VOID = col(1, .82, .6), col(1, .38, .08), col(.3, .65, 1), col(.55, .18, 1)
GOLD, BLOOD, TIME, POISON = col(1, .74, .25), col(1, .06, .05), col(.25, 1, .8), col(.45, .9, .15)
arr = lambda xs: "(" + ",".join(f'"{x}"' for x in xs) + ")" if xs else ""

def write(name, rows):
    keys = []
    for r in rows.values():
        for k in r:
            if k not in keys: keys.append(k)
    defaults = {k: next(r[k] for r in rows.values() if k in r) for k in keys}
    with open(os.path.join(ROOT, name + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        w.writerow(["---"] + keys)
        for n, r in rows.items():
            w.writerow([n] + [r.get(k, DEF.get(name, {}).get(k, defaults[k] if not isinstance(defaults[k], str) else "")) for k in keys])

DEF = {}
DEF["DT_Attacks"] = dict(DisplayName="", Type="Melee", Contact=.45, Windup=.35, Active=.12, Recovery=.45, Damage=1, PoiseDamage=20, Stamina=15, Focus=0,
    Cooldown=0, Range=200, Angle=110, Radius=0, Lunge=120, Count=1, Spread=0, Speed=0, Homing=0, FalloffStart=0, FalloffEnd=0, FalloffMin=1, Heal=0,
    Duration=0, Knockback=0, bParryable="True", bArmored="False", Color=STEEL, Sound="Swing", MinRange=0, MaxRange=260, Weight=1, SummonId="None", Anim="", Style="None")
at = {}
def attack(id, anim, **k): at[id] = {**DEF["DT_Attacks"], "Anim": A.format(anim) if anim else "", **k}
def chain(prefix, anims, wind, rec, dmg, poise, stam, rng, **k):
    for i, a in enumerate(anims):
        last = i == len(anims) - 1
        attack(f"{prefix}_L{i+1}", a, Windup=wind * (1.15 if last else 1), Recovery=rec * (1.2 if last else 1), Damage=dmg * (1.25 if last else 1),
               PoiseDamage=poise * (1.3 if last else 1), Stamina=stam, Range=rng, **k)

SL = ["A_Slash_R", "A_Slash_L", "A_Slash_Down"]
# --- Players
chain("Chev", SL, .34, .42, 1, 18, 15, 190)
attack("Chev_H", "A_Heavy_Down", Windup=.62, Recovery=.6, Damage=2.1, PoiseDamage=48, Stamina=28, Range=210, Angle=80, Lunge=190, bArmored="True", Sound="SwingHeavy")
attack("Chev_A", "A_Bash", DisplayName="Heurt de bouclier", Windup=.24, Recovery=.42, Damage=1.0, PoiseDamage=62, Stamina=16, Focus=18, Cooldown=6, Range=150, Angle=100, Lunge=280, Knockback=420, Color=GOLD, bArmored="True")
attack("Chev_B", "A_Cast_Up", DisplayName="Serment de l'Ancre", Type="Heal", Windup=.7, Recovery=.6, Damage=1.4, PoiseDamage=40, Stamina=10, Focus=55, Cooldown=28, Radius=650, Heal=.3, Range=0, Lunge=0, Color=GOLD, Sound="Cast")
chain("Guer", ["A_Heavy_R", "A_Heavy_L", "A_Heavy_Down"], .5, .5, 1.45, 36, 22, 240, bArmored="True", Sound="SwingHeavy", Angle=130)
attack("Guer_H", "A_Heavy_Down", Windup=.85, Recovery=.7, Damage=3.0, PoiseDamage=80, Stamina=36, Range=260, Angle=80, Lunge=240, bArmored="True", Sound="SwingHeavy", Knockback=300)
attack("Guer_A", "A_Spin", DisplayName="Tourbillon", Windup=.42, Active=.3, Recovery=.55, Damage=1.9, PoiseDamage=45, Stamina=24, Focus=24, Cooldown=8, Range=290, Angle=360, Lunge=220, bArmored="True", Color=EMBER, Sound="SwingHeavy")
attack("Guer_B", "A_Heavy_Down", DisplayName="Brise-Monde", Type="Area", Windup=.8, Recovery=.75, Damage=3.4, PoiseDamage=95, Stamina=30, Focus=50, Cooldown=20, Range=0, Radius=430, Lunge=260, bArmored="True", Color=EMBER, Sound="SwingHeavy")
chain("Vole", ["A_Slash_R", "A_Slash_L", "A_Stab"], .2, .26, .92, 11, 10, 155, Lunge=150)
attack("Vole_H", "A_Stab", Windup=.4, Recovery=.42, Damage=2.1, PoiseDamage=26, Stamina=20, Range=170, Angle=70, Lunge=300)
attack("Vole_A", "A_Stab", DisplayName="Pas de l'ombre", Type="Blink", Windup=.2, Recovery=.35, Damage=2.0, PoiseDamage=26, Stamina=14, Focus=22, Cooldown=6, Range=190, Angle=200, Lunge=900, Color=VOID, Sound="Blink")
attack("Vole_B", "A_Throw", DisplayName="Éventail de lames", Type="Projectile", Windup=.28, Recovery=.4, Damage=.85, PoiseDamage=14, Stamina=16, Focus=34, Cooldown=10, Count=7, Spread=26, Speed=2600, Radius=16, Lunge=0, FalloffStart=700, FalloffEnd=1800, FalloffMin=.4, Color=POISON, Sound="Throw")
for i, a in enumerate(["A_Bow", "A_Bow", "A_Bow"]):
    attack(f"Pist_L{i+1}", a, Type="Projectile", Contact=.6, Windup=.42 if i < 2 else .5, Recovery=.32, Damage=1.05 if i < 2 else 1.35, PoiseDamage=14, Stamina=14, Speed=5200, Radius=12, Lunge=0, FalloffStart=2400, FalloffEnd=4800, FalloffMin=.55, Sound="Bow")
attack("Pist_H", "A_Bow", Type="Projectile", Contact=.6, Windup=.95, Recovery=.45, Damage=2.8, PoiseDamage=45, Stamina=28, Speed=7500, Radius=16, Lunge=0, FalloffStart=3000, FalloffEnd=5500, FalloffMin=.6, Color=GOLD, Sound="Bow")
attack("Pist_A", "A_Bow", DisplayName="Flèche entravante", Type="Projectile", Contact=.6, Windup=.4, Recovery=.35, Damage=1.3, PoiseDamage=25, Stamina=14, Focus=22, Cooldown=9, Speed=5200, Radius=20, Lunge=0, Duration=3.5, Color=POISON, Sound="Bow")
attack("Pist_B", "A_Bow", DisplayName="Pluie de fer", Type="Area", Contact=.6, Windup=.6, Recovery=.5, Damage=1.2, PoiseDamage=22, Stamina=18, Focus=45, Cooldown=18, Range=1800, Radius=260, Count=7, Spread=240, Lunge=0, Duration=.35, Color=GOLD, Sound="Bow")
for i in range(3):
    attack(f"Sorc_L{i+1}", "A_Cast_Fwd", Type="Projectile", Windup=.38 if i < 2 else .52, Recovery=.36, Damage=1.0 if i < 2 else 1.5, PoiseDamage=13, Stamina=13, Speed=2300, Radius=22, Homing=65, Lunge=0, FalloffStart=2000, FalloffEnd=3600, FalloffMin=.6, Color=ARC, Sound="Cast")
attack("Sorc_H", "A_Cast_Fwd", Type="Projectile", Windup=.8, Recovery=.5, Damage=2.7, PoiseDamage=42, Stamina=26, Speed=2700, Radius=42, Homing=40, Lunge=0, Color=ARC, Sound="Cast")
attack("Sorc_A", "A_Cast_Fwd", DisplayName="Constellation", Type="Projectile", Windup=.5, Recovery=.45, Damage=.8, PoiseDamage=12, Stamina=14, Focus=26, Cooldown=7, Count=5, Spread=32, Speed=1500, Radius=22, Homing=190, Lunge=0, Color=ARC, Sound="Cast")
attack("Sorc_B", "A_Cast_Up", DisplayName="Étoile effondrée", Type="Area", Windup=.8, Recovery=.6, Damage=4.4, PoiseDamage=85, Stamina=22, Focus=58, Cooldown=18, Range=2000, Radius=420, Lunge=0, Duration=.65, Color=VOID, Sound="Cast")
chain("Cler", ["A_Slash_R", "A_Slash_L", "A_Heavy_Down"], .4, .44, 1.08, 26, 16, 185)
attack("Cler_H", "A_Heavy_Down", Windup=.68, Recovery=.6, Damage=2.2, PoiseDamage=60, Stamina=27, Range=200, Angle=90, Lunge=180, bArmored="True", Sound="SwingHeavy")
attack("Cler_A", "A_Cast_Up", DisplayName="Prière partagée", Type="Heal", Windup=.65, Recovery=.5, Damage=0, Stamina=8, Focus=38, Cooldown=12, Radius=1200, Heal=.38, Range=0, Lunge=0, Color=GOLD, Sound="Cast")
attack("Cler_B", "A_Cast_Up", DisplayName="Jugement", Type="Area", Windup=.7, Recovery=.6, Damage=3.0, PoiseDamage=70, Stamina=18, Focus=45, Cooldown=14, Range=1500, Radius=360, Lunge=0, Duration=.5, Color=GOLD, Sound="Cast")
for i in range(3):
    attack(f"Guns_L{i+1}", "A_Pistol", Type="Projectile", Contact=.2, Windup=.16, Active=.06, Recovery=.26 if i < 2 else .42, Damage=.92, PoiseDamage=11, Stamina=13, Speed=9000, Radius=10, Lunge=0, FalloffStart=900, FalloffEnd=2800, FalloffMin=.3, Color=EMBER, Sound="Gun")
attack("Guns_H", "A_Pistol", Type="Projectile", Contact=.2, Windup=.5, Active=.06, Recovery=.55, Damage=2.6, PoiseDamage=55, Stamina=32, Speed=11000, Radius=16, Lunge=0, FalloffStart=1100, FalloffEnd=3200, FalloffMin=.35, Knockback=260, Color=EMBER, Sound="GunHeavy")
attack("Guns_A", "A_Pistol", DisplayName="Décharge", Type="Projectile", Contact=.2, Windup=.22, Active=.06, Recovery=.45, Damage=.62, PoiseDamage=16, Stamina=22, Focus=20, Cooldown=6, Count=7, Spread=11, Speed=8000, Radius=12, Lunge=0, FalloffStart=350, FalloffEnd=1200, FalloffMin=.15, Color=EMBER, Sound="GunHeavy")
attack("Guns_B", "A_Throw", DisplayName="Charge à rouages", Type="Area", Windup=.4, Recovery=.4, Damage=3.6, PoiseDamage=80, Stamina=18, Focus=42, Cooldown=15, Range=1400, Radius=380, Lunge=0, Duration=.8, Color=EMBER, Sound="Throw")
chain("Tiss", ["A_Slash_L", "A_Slash_R", "A_Stab"], .27, .32, .98, 15, 13, 200, Color=VOID)
attack("Tiss_H", "A_Heavy_R", Type="Blink", Windup=.42, Recovery=.45, Damage=1.95, PoiseDamage=36, Stamina=25, Range=220, Angle=160, Lunge=520, Color=VOID, Sound="Blink")
attack("Tiss_A", "A_Slash_R", DisplayName="Point de faille", Type="Blink", Windup=.18, Recovery=.3, Damage=1.8, PoiseDamage=32, Stamina=12, Focus=20, Cooldown=4.5, Range=260, Angle=300, Lunge=1300, Color=VOID, Sound="Blink")
attack("Tiss_B", "A_Cast_Up", DisplayName="Nœud gravitique", Type="Pull", Windup=.55, Recovery=.45, Damage=2.4, PoiseDamage=60, Stamina=18, Focus=46, Cooldown=15, Range=0, Radius=850, Lunge=0, Color=VOID, Sound="Cast")
chain("Forg", ["A_Punch_R", "A_Punch_L", "A_Heavy_Down"], .33, .36, 1.15, 32, 16, 150, Color=EMBER, Lunge=170, Sound="Steam")
attack("Forg_H", "A_Punch_R", Windup=.7, Recovery=.55, Damage=2.6, PoiseDamage=85, Stamina=30, Range=180, Angle=90, Lunge=380, bArmored="True", Knockback=520, Color=EMBER, Sound="Steam")
attack("Forg_A", "A_Cast_Fwd", DisplayName="Souffle de forge", Type="Projectile", Windup=.4, Recovery=.45, Damage=.5, PoiseDamage=12, Stamina=16, Focus=22, Cooldown=7, Count=9, Spread=22, Speed=1500, Radius=38, Lunge=0, FalloffStart=300, FalloffEnd=900, FalloffMin=.1, Color=EMBER, Sound="Fire")
attack("Forg_B", "A_Heavy_Down", DisplayName="Surchauffe", Type="Area", Windup=.6, Recovery=.6, Damage=3.2, PoiseDamage=100, Stamina=22, Focus=48, Cooldown=17, Range=0, Radius=480, Lunge=0, bArmored="True", Color=EMBER, Sound="Steam")
chain("Mois", ["A_Heavy_R", "A_Heavy_L", "A_Spin"], .42, .44, 1.12, 22, 18, 270, Angle=170, Heal=.05, Color=BLOOD)
attack("Mois_H", "A_Spin", Windup=.65, Active=.25, Recovery=.6, Damage=2.1, PoiseDamage=45, Stamina=28, Range=310, Angle=360, Lunge=120, Heal=.07, Color=BLOOD, Sound="SwingHeavy")
attack("Mois_A", "A_Heavy_R", DisplayName="Fauche d'âme", Windup=.4, Recovery=.45, Damage=1.9, PoiseDamage=35, Stamina=16, Focus=24, Cooldown=7, Range=340, Angle=190, Lunge=200, Heal=.28, Color=BLOOD, Sound="SwingHeavy")
attack("Mois_B", "A_Cast_Up", DisplayName="Chœur des échos", Type="Projectile", Windup=.6, Recovery=.5, Damage=.72, PoiseDamage=14, Stamina=18, Focus=48, Cooldown=15, Count=8, Spread=80, Speed=1100, Radius=28, Homing=230, Lunge=0, Heal=.15, Color=BLOOD, Sound="Cast")
chain("Chro", ["A_Slash_R", "A_Slash_L", "A_Slash_Down"], .32, .36, 1.0, 17, 14, 205, Color=TIME)
attack("Chro_H", "A_Heavy_Down", Windup=.58, Recovery=.52, Damage=2.05, PoiseDamage=44, Stamina=26, Range=220, Angle=90, Lunge=200, Color=TIME, Sound="SwingHeavy")
attack("Chro_A", "A_Cast_Fwd", DisplayName="Seconde volée", Type="Projectile", Windup=.34, Recovery=.36, Damage=1.5, PoiseDamage=24, Stamina=13, Focus=20, Cooldown=6, Speed=2600, Radius=28, Homing=90, Lunge=0, Duration=3, Color=TIME, Sound="Cast")
attack("Chro_B", "A_Cast_Up", DisplayName="Heure suspendue", Type="Slow", Windup=.5, Recovery=.45, Damage=1.6, PoiseDamage=40, Stamina=16, Focus=50, Cooldown=20, Range=0, Radius=1000, Lunge=0, Duration=5, Color=TIME, Sound="Cast")

# Every class has its own animations, named after the attacks, and its own style of effects.
for i, a in at.items(): a["Anim"] = A.format(f"A_{i}"); a["Style"] = i[:4]
# They also have their own sounds: S_<Class> for the plain attacks and S_<Class>_<A|B> for the skills. The sound of a delayed area is played by its blast, so the release keeps a short one.
for i, a in at.items():
    if i[5:] in "AB": a["Sound"] = a["Sound"] if i in ("Sorc_B", "Cler_B", "Guns_B", "Guer_B", "Forg_B") else i
    elif i[:4] != "Guns": a["Sound"] = i[:4]

# --- Enemies
E = dict(Stamina=0)
attack("Husk_1", "A_Slash_R", Windup=.62, Recovery=.7, PoiseDamage=16, Range=170, Lunge=120, MaxRange=190, **E)
attack("Husk_2", "A_Slash_Down", Windup=.75, Recovery=.8, Damage=1.35, PoiseDamage=24, Range=180, Angle=80, Lunge=200, MinRange=60, MaxRange=300, **E)
attack("Sold_1", "A_Slash_R", Windup=.52, Recovery=.55, PoiseDamage=20, Range=190, Lunge=140, MaxRange=220, **E)
attack("Sold_2", "A_Slash_L", Windup=.45, Recovery=.6, PoiseDamage=20, Range=190, Lunge=140, MaxRange=220, **E)
attack("Sold_3", "A_Stab", Windup=.7, Recovery=.7, Damage=1.5, PoiseDamage=28, Range=210, Angle=60, Lunge=340, MinRange=180, MaxRange=450, Cooldown=4, **E)
attack("Arba_1", "A_Pistol", Type="Projectile", Contact=.2, Windup=.95, Recovery=.9, PoiseDamage=18, Speed=3000, Radius=14, Lunge=0, MinRange=250, MaxRange=1900, Color=EMBER, Sound="Bow", **E)
attack("Arba_2", "A_Punch_R", Windup=.5, Recovery=.7, Damage=.8, PoiseDamage=22, Range=150, Knockback=350, MaxRange=170, **E)
attack("Brut_1", "A_Heavy_R", Windup=.95, Recovery=.9, PoiseDamage=55, Range=260, Angle=150, Lunge=180, MaxRange=330, bArmored="True", Knockback=300, Sound="SwingHeavy", **E)
attack("Brut_2", "A_Heavy_Down", Type="Area", Windup=1.15, Recovery=1.0, Damage=1.4, PoiseDamage=70, Range=0, Radius=330, Lunge=260, MinRange=80, MaxRange=420, bParryable="False", bArmored="True", Cooldown=6, Color=EMBER, Sound="SwingHeavy", **E)
attack("Dron_1", "A_Drone_Attack", Type="Projectile", Windup=.8, Recovery=.6, PoiseDamage=12, Speed=1900, Radius=20, Homing=25, Lunge=0, MinRange=0, MaxRange=1700, Color=ARC, Sound="Zap", **E)
# Side of the road: training ground, beasts, camps
attack("Vete_1", "A_Slash_Down", Windup=1.15, Recovery=1.2, Damage=1, PoiseDamage=12, Range=190, Angle=80, Lunge=140, MaxRange=230, Color=GOLD, **E)
attack("Molo_1", "A_Hound_Bite", Sound="Growl", Windup=.5, Recovery=.55, PoiseDamage=14, Range=170, Angle=80, Lunge=170, MaxRange=230, **E)
attack("Molo_2", "A_Hound_Leap", Sound="Growl", Windup=.62, Recovery=.75, Damage=1.4, PoiseDamage=26, Range=170, Angle=80, Lunge=480, MinRange=250, MaxRange=600, Cooldown=4, **E)
attack("Fila_1", "A_Spider_Strike", Windup=.55, Recovery=.6, PoiseDamage=14, Range=170, Angle=90, Lunge=160, MaxRange=220, Color=ARC, **E)
attack("Fila_2", "A_Spider_Strike", Windup=.7, Recovery=.8, Damage=1.3, PoiseDamage=22, Range=170, Angle=90, Lunge=430, MinRange=230, MaxRange=560, Cooldown=5, Color=ARC, **E)
G = dict(Stamina=0, bArmored="True", Sound="SwingHeavy")
attack("Aldr_1", "A_Heavy_R", Windup=.8, Recovery=.55, PoiseDamage=42, Range=290, Angle=150, Lunge=200, MaxRange=350, **G)
attack("Aldr_2", "A_Heavy_L", Windup=.55, Recovery=.7, PoiseDamage=42, Range=290, Angle=150, Lunge=200, MaxRange=350, **G)
attack("Aldr_3", "A_Heavy_Down", Windup=1.0, Recovery=.95, Damage=1.5, PoiseDamage=65, Range=300, Angle=70, Lunge=420, MinRange=200, MaxRange=700, Cooldown=5, **G)
# Vharn
B = dict(Stamina=0, bArmored="True", Sound="SwingHeavy")
attack("Vhar_1", "A_Heavy_R", Windup=.85, Recovery=.55, PoiseDamage=45, Range=330, Angle=150, Lunge=220, MaxRange=420, **B)
attack("Vhar_2", "A_Heavy_L", Windup=.6, Recovery=.65, PoiseDamage=45, Range=330, Angle=150, Lunge=220, MaxRange=420, **B)
attack("Vhar_3", "A_Heavy_Down", Windup=1.1, Recovery=.95, Damage=1.55, PoiseDamage=75, Range=360, Angle=70, Lunge=420, MinRange=150, MaxRange=700, Cooldown=4, **B)
attack("Vhar_4", "A_Stab", Windup=.9, Recovery=.9, Damage=1.4, PoiseDamage=60, Range=340, Angle=50, Lunge=900, MinRange=550, MaxRange=1300, Cooldown=6, **B)
attack("Vhar_5", "A_Spin", Windup=.8, Active=.3, Recovery=.9, Damage=1.2, PoiseDamage=60, Range=400, Angle=360, Lunge=100, MaxRange=350, Cooldown=7, Knockback=500, **B)
attack("Vhar_6", "A_Heavy_Down", Type="Area", Windup=1.2, Recovery=.9, Damage=1.4, PoiseDamage=80, Range=1500, Radius=300, Count=5, Spread=480, Lunge=0, Duration=.55, MinRange=200, MaxRange=1600, Cooldown=10, bParryable="False", Color=GOLD, **B)
# Matriarch
attack("Matr_1", "A_Spider_Strike", Windup=.65, Recovery=.55, PoiseDamage=35, Range=360, Angle=90, Lunge=200, MaxRange=430, **B)
attack("Matr_2", "A_Spider_Slam", Type="Area", Windup=1.0, Recovery=.9, Damage=1.4, PoiseDamage=70, Range=0, Radius=560, Lunge=0, MaxRange=450, Cooldown=7, bParryable="False", Color=ARC, **B)
attack("Matr_3", "A_Spider_Strike", Windup=.95, Recovery=1.0, Damage=1.5, PoiseDamage=65, Range=360, Angle=100, Lunge=1300, MinRange=600, MaxRange=1700, Cooldown=6, Knockback=600, **B)
attack("Matr_4", "A_Spider_Shoot", Type="Projectile", Windup=.8, Recovery=.6, Damage=.65, PoiseDamage=14, Speed=1700, Radius=28, Homing=30, Count=5, Spread=28, Lunge=0, MinRange=350, MaxRange=2400, Cooldown=5, Color=ARC, Stamina=0, bArmored="True", Sound="Zap")
attack("Matr_5", "A_Spider_Shoot", Type="Summon", Windup=1.1, Recovery=.8, Damage=0, Range=0, Lunge=0, Count=2, SummonId="Drone", MaxRange=2600, Cooldown=26, Color=ARC, Stamina=0, bArmored="True", Sound="Zap")
attack("Matr_6", "A_Spider_Slam", Type="Area", Windup=1.0, Recovery=.8, Damage=1.0, PoiseDamage=40, Range=1800, Radius=260, Count=7, Spread=560, Lunge=0, Duration=.6, MinRange=0, MaxRange=2200, Cooldown=9, bParryable="False", Color=ARC, Stamina=0, bArmored="True", Sound="Zap")
# Osric
attack("Osri_1", "A_Heavy_R", Windup=.75, Recovery=.6, PoiseDamage=50, Range=300, Angle=160, Lunge=240, MaxRange=420, **B)
attack("Osri_2", "A_Heavy_L", Windup=.55, Recovery=.6, PoiseDamage=50, Range=300, Angle=160, Lunge=240, MaxRange=420, **B)
attack("Osri_3", "A_Heavy_Down", Type="Area", Windup=1.1, Recovery=.9, Damage=1.55, PoiseDamage=85, Range=0, Radius=420, Lunge=420, MinRange=100, MaxRange=700, Cooldown=5, bParryable="False", Color=VOID, **B)
attack("Osri_4", "A_Cast_Up", Type="Summon", Windup=1.2, Recovery=.8, Damage=0, Range=0, Lunge=0, Count=2, SummonId="Husk", MaxRange=2600, Cooldown=30, Color=VOID, **B)
attack("Osri_5", "A_Spin", Windup=.6, Active=.35, Recovery=.7, Damage=1.2, PoiseDamage=55, Range=370, Angle=360, Lunge=420, MaxRange=600, Cooldown=6, **B)
attack("Osri_6", "A_Heavy_R", Type="Blink", Windup=.7, Recovery=.6, Damage=1.3, PoiseDamage=50, Range=330, Angle=200, Lunge=1600, MinRange=500, MaxRange=1900, Cooldown=6, Color=VOID, **B)
# Ouroth
attack("Ouro_1", "A_Ouroth_Claw", Windup=.95, Recovery=.7, PoiseDamage=60, Range=560, Angle=150, Lunge=250, MaxRange=700, Knockback=400, **B)
attack("Ouro_2", "A_Ouroth_Slam", Type="Area", Windup=1.25, Recovery=1.0, Damage=1.5, PoiseDamage=90, Range=0, Radius=820, Lunge=0, MaxRange=750, Cooldown=7, bParryable="False", Color=VOID, **B)
attack("Ouro_3", "A_Ouroth_Roar", Type="Pull", Windup=1.4, Recovery=1.0, Damage=.9, PoiseDamage=40, Range=0, Radius=2200, Lunge=0, MinRange=300, MaxRange=2400, Cooldown=14, bParryable="False", Color=VOID, **B)
attack("Ouro_4", "A_Ouroth_Roar", Type="Projectile", Windup=1.0, Recovery=.8, Damage=.6, PoiseDamage=16, Speed=1500, Radius=45, Homing=45, Count=9, Spread=60, Lunge=0, MinRange=400, MaxRange=3200, Cooldown=7, Color=BLOOD, Stamina=0, bArmored="True", Sound="Cast")
attack("Ouro_5", "A_Ouroth_Slam", Type="Area", Windup=1.1, Recovery=.8, Damage=1.2, PoiseDamage=50, Range=2600, Radius=330, Count=9, Spread=720, Lunge=0, Duration=.75, MaxRange=3000, Cooldown=9, bParryable="False", Color=BLOOD, **B)
attack("Ouro_6", "A_Ouroth_Claw", Windup=.8, Recovery=.7, Damage=1.35, PoiseDamage=70, Range=560, Angle=160, Lunge=1500, MinRange=700, MaxRange=2200, Cooldown=6, **B)
# Bosses written apart, one file each in Tools/bosses: attacks at once, FOES and LOCO_SETS as functions called further down.
import glob
FOES, LOCO_SETS = {}, {}
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bosses", "*.py"))):
    if "_" in os.path.basename(f): continue
    try: exec(compile(open(f, encoding="utf8").read(), f, "exec"), globals())
    except Exception as e: print("@@ SKIPPED", os.path.basename(f), repr(e))
# Enemies borrow the effects of a class and keep their own colour. Plain soldiers have none.
for p, style, color in (("Brut", "Guer", EMBER), ("Aldr", "Guer", BLOOD), ("Vhar", "Chev", GOLD), ("Matr", "Sorc", ARC), ("Fila", "Sorc", ARC), ("Dron", "Sorc", ARC), ("Osri", "Tiss", VOID), ("Ouro", "Mois", BLOOD), ("Arba", "Guns", EMBER)):
    for i, a in at.items():
        if i.startswith(p + "_"): a["Style"] = style; a["Color"] = color if a["Color"] == STEEL else a["Color"]
write("DT_Attacks", at)

man = dict(Idle=M.format("Unarmed", "MM_Idle"), **{f"Walk{d}": M.format("Unarmed/Walk", f"MF_Unarmed_Walk_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    **{f"Jog{d}": M.format("Unarmed/Jog", f"MF_Unarmed_Jog_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    Fall=M.format("Unarmed/Jump", "MM_Fall_Loop"), Block=A.format("A_Block"), Dodge=A.format("A_Roll"), Stagger=M.format("Rifle/HitReact", "MM_HitReact_Front_Hvy_01"),
    GuardBreak=A.format("A_GuardBreak"), Heal=A.format("A_Drink"), Rest=A.format("A_Rest"), Death=A.format("A_Death"), WalkSpeed=200, JogSpeed=500, UpperBone="spine_01")
pistol = {**man, "Idle": M.format("Pistol", "MF_Pistol_Idle_ADS"), **{f"Walk{d}": M.format("Pistol/Walk", f"MF_Pistol_Walk_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    **{f"Jog{d}": M.format("Pistol/Jog", f"MF_Pistol_Jog_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])}}
def beast(p, walk, bone, hasjog=False):
    r = {k: "" for k in man}
    r.update(Idle=A.format(f"A_{p}_Idle"), WalkF=A.format(f"A_{p}_Walk"), Stagger=A.format(f"A_{p}_Stagger"), GuardBreak=A.format(f"A_{p}_Stagger"), Death=A.format(f"A_{p}_Death"), WalkSpeed=walk, JogSpeed=walk * 2, UpperBone=bone)
    return r
# Classes with their own stance.
STANCE = {c: (pistol if c == "Gunslinger" else man) for c in ("Chevalier", "Guerrier", "Clerc", "ForgeAme", "Sorcier", "Moissonneur", "Chronarque", "TisseFaille", "Voleur", "Pisteur", "Gunslinger")}
write("DT_Locos", {**{n: f() for n, f in LOCO_SETS.items()}, **{c: {**r, "Idle": A.format(f"A_Idle_{c}")} for c, r in STANCE.items()}, "Human": man, "Pistol": pistol, "Knight": {**man, "Idle": A.format("A_Idle_Knight")}, "Spider": beast("Spider", 260, "body"), "Drone": beast("Drone", 200, "body"), "Ouroth": beast("Ouroth", 220, "spine"),
    "Dummy": {**man, "Idle": A.format("A_Npc_Dummy")}, "Hound": {**beast("Hound", 91, "body"), "JogF": A.format("A_Hound_Run"), "JogSpeed": 435}, "Stag": {**beast("Stag", 101, "body"), "JogF": A.format("A_Stag_Run"), "JogSpeed": 560}})

SK = "/Game/Meshes/Characters/SK_{0}.SK_{0}"
W = "/Game/Meshes/Weapons/SM_{0}.SM_{0}"
def cls(p, name, desc, weapon, off, hp, st, fo, pw, poise, df, bl, sp, fl, color, ranged=False, loco="Human"):
    return dict(DisplayName=name, Description=desc, Mesh=SK.format(p), Weapon=W.format(weapon), Offhand=W.format(off) if off else "", Loco=p if p in STANCE else loco, Health=hp, Stamina=st, Focus=fo, Power=pw,
        Poise=poise, Defense=df, Block=bl, MoveSpeed=sp, Flasks=fl, Light=arr([f"{p[:4]}_L{i}" for i in (1, 2, 3)]), Heavy=f"{p[:4]}_H", SkillA=f"{p[:4]}_A", SkillB=f"{p[:4]}_B", bRanged=str(ranged), Color=color)
write("DT_Classes", {
    "Chevalier": cls("Chevalier", "Chevalier", "Épée et grand bouclier. Encaisse, pare et protège ses alliés.", "Chevalier_Weapon", "Chevalier_Shield", 150, 105, 80, 38, 60, .18, .88, 460, 4, GOLD),
    "Guerrier": cls("Guerrier", "Guerrier", "Espadon à deux mains. Lent, mais chaque coup fait plier l'ennemi.", "Guerrier_Weapon", "", 160, 115, 70, 31, 70, .12, .62, 460, 4, EMBER),
    "Voleur": cls("Voleur", "Voleur", "Deux dagues, des coups rapides et un pas dans l'ombre pour frapper de près.", "Voleur_Weapon", "Voleur_Left", 110, 125, 90, 28, 35, .04, .45, 530, 5, POISON),
    "Pisteur": cls("Pisteur", "Pisteur", "Grand arc. Entrave ses proies et couvre le terrain de fer.", "Pisteur_Weapon", "", 115, 115, 90, 34, 35, .05, .42, 500, 5, POISON, True),
    "Sorcier": cls("Sorcier", "Sorcier", "Magie stellaire. Fragile, redoutable à distance.", "Sorcier_Weapon", "", 100, 100, 140, 34, 30, .03, .4, 470, 5, ARC, True),
    "Clerc": cls("Clerc", "Clerc", "Masse et foi. Soigne tout le groupe et punit de loin.", "Clerc_Weapon", "Clerc_Shield", 135, 100, 125, 33, 50, .12, .75, 460, 5, GOLD),
    "Gunslinger": cls("Gunslinger", "Gunslinger", "Pistolet à rouages. Chaque tir coûte de l'endurance ; de loin, les balles perdent leur force.", "Gunslinger_Weapon", "", 112, 120, 90, 24, 35, .05, .42, 510, 5, EMBER, True, "Pistol"),
    "TisseFaille": cls("TisseFaille", "Tisse-Faille", "Coud l'espace avec sa lame : apparaît sur sa cible et attire les autres.", "TisseFaille_Weapon", "", 118, 115, 115, 29, 40, .06, .5, 505, 4, VOID),
    "ForgeAme": cls("ForgeAme", "Forge-Âme", "Gantelet à vapeur d'un monde de fonderies. Brise l'équilibre et crache le feu.", "ForgeAme_Weapon", "", 148, 110, 85, 26, 65, .14, .66, 465, 4, EMBER),
    "Moissonneur": cls("Moissonneur", "Moissonneur d'Échos", "Longue faux. Vole la vie et rappelle les voix des mondes morts.", "Moissonneur_Weapon", "", 118, 110, 105, 31, 42, .05, .5, 480, 3, BLOOD),
    "Chronarque": cls("Chronarque", "Chronarque", "Lame d'horloger. Ralentit l'ennemi et vole ses secondes.", "Chronarque_Weapon", "", 122, 112, 115, 33, 42, .07, .55, 490, 4, TIME),
})

def foe(name, mesh, weapon, hp, pw, poise, walk, run, attacks, shards, **k):
    return {**dict(DisplayName=name, Title="", Mesh=SK.format(mesh), Weapon=W.format(weapon) if weapon else "", Offhand="", Loco="Human", Scale=1, CapsuleRadius=40, CapsuleHalfHeight=92, Health=hp, Power=pw, Poise=poise,
        WalkSpeed=walk, RunSpeed=run, TurnRate=260, Aggro=1500, Leash=4500, AttackDelay=1.3, Shards=shards, Attacks=arr(attacks), Phase2="", Phase3="", Phase2At=0, Phase3At=0, bBoss="False", Seal=0, Color=EMBER, Intro="", bFlees="False", Logic=""), **k}
write("DT_Enemies", {
    "Husk": foe("Recousu", "Husk", "RustSword", 95, 24, 22, 130, 380, ["Husk_1", "Husk_2"], 32, AttackDelay=1.6),
    "Soldat": foe("Soldat de l'Ancre", "Soldat", "Longsword", 165, 30, 45, 160, 440, ["Sold_1", "Sold_2", "Sold_3"], 60, Offhand=W.format("RoundShield")),
    "Arbaletrier": foe("Tireur à rouages", "Arbaletrier", "Revolver", 105, 27, 26, 150, 400, ["Arba_1", "Arba_2"], 50, Aggro=2100, AttackDelay=1.9, Loco="Pistol"),
    "Brute": foe("Brute de chantier", "Brute", "Maul", 380, 44, 110, 150, 360, ["Brut_1", "Brut_2"], 170, Scale=1.35, CapsuleRadius=60, CapsuleHalfHeight=124, TurnRate=170, AttackDelay=1.8),
    "Drone": foe("Veilleur", "Drone", "", 70, 20, 18, 150, 300, ["Dron_1"], 38, Loco="Drone", CapsuleRadius=45, CapsuleHalfHeight=92, Aggro=2000, AttackDelay=1.9, Color=ARC),
    "Vharn": foe("Vharn, Chevalier de l'Ancre", "Vharn", "Anchorblade", 1500, 40, 190, 190, 430, ["Vhar_1", "Vhar_2", "Vhar_3", "Vhar_4"], 1100, Title="Il garde une porte qui n'existe plus", Scale=1.55, CapsuleRadius=70, CapsuleHalfHeight=143,
        Aggro=6000, Leash=6000, AttackDelay=1.15, Phase2=arr(["Vhar_5", "Vhar_6"]), Phase2At=.55, Intro=A.format("A_Intro_Vharn"), bBoss="True", Seal=1, Color=GOLD, TurnRate=200),
    "Matriarche": foe("La Matriarche des Câbles", "Matriarche", "", 1300, 33, 220, 260, 560, ["Matr_1", "Matr_2", "Matr_3", "Matr_4"], 2000, Title="Elle répare ce qui respire encore", Loco="Spider", CapsuleRadius=150, CapsuleHalfHeight=170,
        Aggro=6000, Leash=6000, AttackDelay=1.2, Phase2=arr(["Matr_5", "Matr_6"]), Phase2At=.6, Intro=A.format("A_Spider_Intro"), bBoss="True", Seal=2, Color=ARC, TurnRate=170),
    "Osric": foe("Osric, le Roi Cousu", "Osric", "KingMaul", 1750, 39, 210, 200, 500, ["Osri_1", "Osri_2", "Osri_3"], 2800, Title="Sept rois dans une seule couronne", Scale=1.6, CapsuleRadius=74, CapsuleHalfHeight=147,
        Aggro=6000, Leash=6000, AttackDelay=1.1, Phase2=arr(["Osri_4", "Osri_5", "Osri_6"]), Phase2At=.6, Intro=A.format("A_Intro_Osric"), bBoss="True", Seal=3, Color=VOID, TurnRate=220),
    "Ouroth": foe("Ouroth, le Dévoreur d'Univers", "Ouroth", "", 2900, 40, 320, 220, 520, ["Ouro_1", "Ouro_2", "Ouro_4"], 6000, Title="Tout ce qui fut est en lui", Loco="Ouroth", CapsuleRadius=230, CapsuleHalfHeight=330,
        Aggro=9000, Leash=9000, AttackDelay=1.2, Phase2=arr(["Ouro_3", "Ouro_6"]), Phase3=arr(["Ouro_5"]), Phase2At=.68, Phase3At=.34, Intro=A.format("A_Ouroth_Intro"), bBoss="True", Seal=4, Color=VOID, TurnRate=130),
    # Training ground
    "Pantin": foe("Pantin d'entraînement", "Pantin", "", 900, 0, 9999, 0, 0, [], 0, Loco="Dummy", Aggro=0, TurnRate=0),
    "Veteran": foe("Vétéran du Seuil", "Veteran", "Longsword", 150, 9, 60, 110, 260, ["Vete_1"], 40, Aggro=600, Leash=1600, AttackDelay=2.0, Color=GOLD),
    # Beasts
    "Molosse": foe("Molosse recousu", "Molosse", "", 80, 21, 16, 95, 520, ["Molo_1", "Molo_2"], 30, Loco="Hound", CapsuleRadius=45, CapsuleHalfHeight=62, Aggro=1300, Leash=4000, AttackDelay=1.5, TurnRate=330),
    "Meneuse": foe("La Meneuse", "Meneuse", "", 520, 34, 90, 130, 600, ["Molo_1", "Molo_2"], 350, Loco="Hound", Scale=1.45, CapsuleRadius=62, CapsuleHalfHeight=88, Aggro=1500, AttackDelay=1.0, TurnRate=300, Color=BLOOD),
    "Tisseuse": foe("Fileuse de câbles", "Fileuse", "", 110, 22, 24, 130, 400, ["Fila_1", "Fila_2"], 45, Loco="Spider", Scale=.3, CapsuleRadius=52, CapsuleHalfHeight=58, Aggro=1400, AttackDelay=1.6, Color=ARC, TurnRate=300),
    "Cerf": foe("Cerf d'écorce", "Cerf", "", 60, 0, 10, 100, 640, [], 12, Loco="Stag", CapsuleRadius=50, CapsuleHalfHeight=92, Aggro=1500, Leash=9000, TurnRate=320, bFlees="True"),
    # Leader of the deserters
    "Aldric": foe("Aldric le Parjure", "Aldric", "Greatsword", 780, 38, 130, 170, 440, ["Aldr_1", "Aldr_2", "Aldr_3"], 600, Scale=1.25, CapsuleRadius=52, CapsuleHalfHeight=115, TurnRate=210, AttackDelay=1.2, Color=BLOOD),
    # Last, so that a file of Tools/bosses can replace a row written above.
    **{n: f() for n, f in FOES.items()},
})
def npc(name, mesh, anim, lines, weapon=""): return dict(DisplayName=name, Mesh=SK.format(mesh), Weapon=W.format(weapon) if weapon else "", Anim=A.format(anim), Lines=arr(lines))
write("DT_Npcs", {
    "Passeuse": npc("La Passeuse", "Passeuse", "A_Npc_Stand", ["Te voilà debout. Les Ancres ne ramènent pas toujours les gens entiers.",
        "Ici, c'est le Seuil. Les pantins ne rendent pas les coups, le Vétéran si. Prends ton temps avec eux.",
        "Ensuite, suis les lanternes jusqu'à l'Ancre de la Lande. La route de la gueule d'Ouroth commence là.",
        "Des gens vivent encore dans la vallée. Au sud d'ici, sous le moulin. Ils ont peu, mais ils savent remercier."]),
    "Tavernier": npc("Gaspard, du Dernier Feu", "Tavernier", "A_Npc_Stand", ["Le Dernier Feu ne ferme jamais. Il n'y a plus personne pour le rallumer, alors je veille.", "La soupe est claire, mais elle est chaude. Assieds-toi quand tu veux."]),
    "Paysan": npc("Bastien, du moulin", "Paysan", "A_Npc_Sit", ["Le moulin tourne, la terre donne un peu. C'est déjà beaucoup, par ici.", "Repose-toi près du puits si tu passes."]),
    "Forgeron": npc("Maître Orsène", "Forgeron", "A_Npc_Hammer", ["J'ai forgé pour neuf mondes. Le fer sonne pareil dans tous.", "Garde ta lame sèche."], "Mace"),
    "Veilleur": npc("Iselin, le guetteur", "Veilleur", "A_Npc_Staff", ["D'ici, je vois les feux. Tant qu'ils brûlent, personne ne marche seul.", "Vers l'ouest, l'air tremble. Ne traîne pas près de la gueule."], "Staff"),
    "Fossoyeuse": npc("Sœur Maugane", "Fossoyeuse", "A_Npc_Pray", ["Je creuse pour des gens dont le ciel n'existe plus.", "Marche doucement entre les tombes. Certaines écoutent."]),
})
def quest(name, giver, kind, target, count, goal, offer, during, done, shards, relic=0, gift="", after="None", closer="None", main=False, item="", hint="", opens="None"):
    return dict(DisplayName=name, Giver=giver, Closer=closer, bMain=str(main), Item=item, Hint=hint, Opens=opens, After=after, Type=kind, Target=target, Count=count, Objective=goal, Offer=arr(offer), During=arr(during), Done=arr(done), Shards=shards, Relic=relic, RelicText=gift)
def step(name, giver, kind, target, count, goal, after, shards, offer=(), during=(), done=(), **k): return quest(name, giver, kind, target, count, goal, list(offer), list(during), list(done), shards, after=after, main=True, **k)
# The main story, from the Threshold to Ouroth. It comes first: people talk about it before anything else.
STORY = {
    "Feu": step("Le Dernier Feu", "Passeuse", "Talk", "Tavernier", 1, "Trouver Gaspard à l'auberge du Dernier Feu", "None", 100, closer="Tavernier", offer=[
        "Te voilà debout. Les Ancres ne ramènent pas toujours les gens entiers.",
        "Écoute-moi bien. Ouroth a avalé neuf mondes, et il digère le dixième. Quelqu'un doit descendre dans sa gueule. Ce sera toi.",
        "Des sceaux la ferment. Un gardien porte chacun d'eux, et un voile protège les plus vieux. La force seule n'ouvre pas un voile.",
        "Entraîne-toi ici d'abord. Puis suis les lanternes, et va au hameau du Moulin. Gaspard tient l'auberge du Dernier Feu : il entend tout."],
        done=["Entre, entre ! Enfin, reste dehors, le plancher est fatigué.", "C'est la Passeuse qui t'envoie ? Alors tu cherches les gardiens. Je sais des choses sur le premier. Mais ici, rien n'est gratuit."]),
    "Cuirs": step("Du cuir contre un secret", "Tavernier", "Collect", "Molosse", 5, "Rapporter des cuirs de chien au tavernier", "Feu", 200, item="Cuir de chien", hint="Les molosses rôdent par trois autour du hameau.",
        offer=["Des molosses rôdent autour du hameau. Leur cuir est le meilleur de la vallée, quand on enlève les agrafes.", "Rapporte-m'en cinq. Je répare mes outres, et toi tu apprends comment atteindre Vharn."],
        during=["Cinq cuirs, pas un de moins. Les molosses tournent autour du hameau, par groupes de trois."],
        done=["Regarde-moi cette couture ! Du beau travail. Une promesse est une promesse.", "Vharn garde le fort, au sud d'ici. Son voile ne s'ouvre que devant les insignes de sa garnison.", "Orsène, le forgeron, a coulé ces insignes autrefois. Il travaille au bord de la route, au sud de la Croisée. Va le voir."]),
    "Insignes": step("La garnison sans porte", "Forgeron", "Collect", "Soldat", 4, "Prendre des insignes aux soldats du fort", "Cuirs", 300, item="Insigne de la garnison", opens="Vharn", hint="Les soldats gardent la Croisée et le fort, au sud.",
        offer=["Gaspard parle trop. Mais il dit vrai : j'ai coulé les insignes de Vharn.", "Il m'en faut quatre pour refaire une clé. Les soldats du fort les portent encore. Eux ne savent plus pourquoi."],
        during=["Quatre insignes. Les soldats du fort ne les donneront pas."],
        done=["Bouge pas. Un coup, deux coups... Voilà. Ta clé.", "Un conseil sur Vharn. Quand il lève son ancre très haut, écarte-toi : le coup est lent, et il met du temps à se relever. C'est là qu'il faut frapper.", "Et quand le sol devient doré, ne cherche pas à parer. Personne ne pare le sol."]),
    "Vharn": step("Le premier sceau", "None", "Kill", "Vharn", 1, "Vaincre Vharn, Chevalier de l'Ancre", "Insignes", 400, closer="Tavernier", hint="Frappez après son grand coup vertical. Ne parez pas les ondes dorées.",
        done=["J'ai entendu l'ancre tomber d'ici. Les verres ont tremblé. Le mien était plein, quel gâchis.", "Mais le bruit a réveillé quelqu'un. Théodoric, le Roi de Bronze. Sa statue veillait sur la prairie, à l'ouest du fort. Elle ne veille plus : elle marche.", "Son pas a remué la rive du lac, et le crabe qui dormait dessous a faim. Trois barques, cette année. Karkinos, on l'appelle.", "Après eux, va au nord, dans le ravin. La Matriarche y voit tout ce qui bouge. Iselin, le guetteur, la surveille depuis sa tour, au nord de la Croisée. Dis-lui que je paie sa prochaine tournée."]),
    "Bronze": step("Le roi qui marche", "None", "Kill", "Theodoric", 1, "Vaincre Théodoric, Roi de Bronze", "Vharn", 450, hint="Son bouclier arrête tout ce qui vient de face : contournez-le. Quand le bronze se fend, regardez où vous marchez."),
    "Karkinos": step("La faim des sables", "None", "Kill", "Karkinos", 1, "Vaincre Karkinos sur la rive du lac", "Bronze", 480, closer="Veilleur", hint="Placez-vous devant une pince pour la briser. Quand le sable bouge, courez. Sa chair est molle sous la carapace du dos.",
        done=["La plage est redevenue plate, je l'ai vu d'ici. Trois barques, cette année. On n'avait retrouvé que les cordes.", "Il portait une épave sur le dos. Quelqu'un la lui avait cousue avec du fil d'or, pour qu'il ait moins froid."]),
    "Yeux": step("Les yeux du ravin", "Veilleur", "Collect", "Drone", 4, "Prendre des yeux aux drones", "Karkinos", 300, item="Œil de drone", hint="Les drones volent dans le ravin, au nord.",
        offer=["Gaspard, payer une tournée ? Alors c'est vraiment la fin du monde.", "La Matriarche regarde par ses drones. Rapporte-moi quatre de leurs yeux. Je verrai ce qu'elle voit."],
        during=["Quatre yeux de drone. Vise la lumière, elle ne cligne jamais."],
        done=["Attends... Je la vois. Elle coud. Elle répare des gens qui ne l'ont pas demandé.", "Son voile est branché sur trois vannes, dans le ravin. Ferme-les, et il tombera."]),
    "Vannes": step("Couper le courant", "None", "Find", "Valve", 3, "Fermer les vannes du ravin", "Yeux", 300, opens="Matriarche", hint="Une lueur bleue marque chaque vanne."),
    "Matriarche": step("Le deuxième sceau", "None", "Kill", "Matriarche", 1, "Vaincre la Matriarche des Câbles", "Vannes", 500, closer="Fossoyeuse", hint="Restez près de ses pattes et tuez vite les drones qu'elle appelle. Reculez quand elle se dresse.",
        done=["Les câbles se sont tus. Merci. Beaucoup de mes morts étaient encore branchés.", "Osric dort au fond de la nécropole, juste à côté. Mais deux autres se sont levés avant lui : les Gisants. Un roi et une reine de pierre, qui se tenaient la main depuis mille ans.", "Leur tombeau est ouvert, au bord de la route qui descend ici. Recouche-les, puis reviens me voir."]),
    "Gisants": step("Ceux qui se tenaient la main", "None", "Kill", "GisantRoi", 1, "Vaincre les Gisants", "Matriarche", 550, hint="La reine prie pour réparer le roi : coupez ses prières. Quand l'un tombe, l'autre prend tous ses pouvoirs."),
    "Couronne": step("Le nom du roi", "Fossoyeuse", "Collect", "Husk", 5, "Reprendre des éclats de couronne aux carcasses", "Gisants", 400, item="Éclat de couronne", opens="Osric", hint="Les carcasses errent dans toute la vallée, surtout près de la nécropole.",
        offer=["Ils dorment de nouveau. Merci. Reste Osric, le Roi Cousu. Sept rois dans une seule couronne, et aucun ne sait plus son nom.", "Ses serviteurs portent des éclats de la vraie couronne. Le nom du premier roi est gravé dessus.", "Rapporte-m'en cinq, et je lirai ce nom. Un roi qui entend son nom doit ouvrir sa porte."],
        during=["Il me manque des éclats. Les carcasses les serrent dans leur main, même mortes. Surtout mortes."],
        done=["Os... Osmaël. Il s'appelait Osmaël. Ils ont cousu les autres par-dessus.", "Dis son nom devant le voile, il s'ouvrira. Mais Osric sait disparaître : s'il s'efface, il revient toujours tout près de toi.", "Et il relève les morts pendant le combat. Couche-les d'abord. Avec douceur, si tu peux."]),
    "Osric": step("Le troisième sceau", "None", "Kill", "Osric", 1, "Vaincre Osric, le Roi Cousu", "Couronne", 600, hint="S'il disparaît, esquivez : il revient en frappant. Tuez d'abord les morts qu'il relève."),
    "Ecorche": step("Le cœur dans la main", "None", "Kill", "Ecorche", 1, "Vaincre l'Écorché", "Osric", 650, closer="Tavernier", hint="Frappez de face quand il brandit son cœur. Quand un fil vous tient, éloignez-vous ou frappez le cœur.",
        done=["Il tenait son propre cœur dans la main, et il courait encore ? Je ne sers plus de vin ce soir.", "Il reste deux gardiens. Océanus, d'abord : ils l'avaient sculpté pour calmer la mer, et la mer l'a pris. Il marche sur la grève, de l'autre côté du lac, et l'eau le suit.", "Puis Aïon, sur la terrasse de l'Observatoire. Un lion, des ailes, un serpent. Il garde les heures passées, et il n'en a perdu aucune."]),
    "Oceanus": step("Ce que la mer a rendu", "None", "Kill", "Oceanus", 1, "Vaincre Océanus le Noyé sur la grève du lac", "Ecorche", 700, hint="Quand l'eau monte, gagnez un cercle sec avant qu'il ne coule, ou restez contre lui : la mer s'écarte de ses pas."),
    "Aion": step("Les Heures rendues", "None", "Kill", "Aion", 1, "Vaincre Aïon, Gardien des Heures", "Oceanus", 750, closer="Tavernier", hint="Ce qu'il a fait revient. Retenez où il a frappé, et ne restez pas là. Quand la poussière s'arrête en l'air, brisez le sceau de lumière.",
        done=["Le serpent s'est dénoué ? Alors l'heure qui passe ne reviendra pas. Je vais enfin vieillir.", "Tous les sceaux. Tous ! J'avais parié contre toi, tu sais. Je n'ai jamais été aussi content de perdre."]),
    "Adieu": step("Ce que sait la Passeuse", "Tavernier", "Talk", "Passeuse", 1, "Retrouver la Passeuse au Seuil", "Aion", 300, closer="Passeuse", opens="Ouroth",
        offer=["Il reste la gueule. Et là, je ne sais rien. Personne n'en est revenu pour me raconter.", "Sauf une. Retourne au Seuil, et demande à la Passeuse qui elle était avant. L'Ancre t'y mènera."],
        done=["Gaspard a parlé. Bien. J'étais du premier monde. Le premier qu'Ouroth a mangé.", "Je suis sortie de lui en suivant un fil. Prends-le. Il ouvre le dernier voile, et il te ramènera si tu tiens bon.",
              "Ouroth attire ce qu'il veut mordre. Quand il rugit, ne lutte pas : esquive au dernier moment. Quand il se dresse, éloigne-toi de lui.", "Va. Découds-le."]),
    "Ouroth": step("Découdre le Dévoreur", "None", "Kill", "Ouroth", 1, "Vaincre Ouroth, le Dévoreur d'Univers", "Adieu", 2000, hint="Quand il rugit, il vous attire : esquivez. Quand il se dresse, éloignez-vous."),
}
write("DT_Quests", {**STORY,
    "Meute": quest("La meute recousue", "Paysan", "Kill", "Molosse", 6, "Tuer les molosses autour du moulin",
        ["Tu entends, la nuit ? Des chiens. Enfin, des morceaux de chiens, agrafés ensemble.", "Ils ont pris mes bêtes, puis mon frère. Ils rôdent tout autour du moulin.", "Tues-en six, et la vallée dormira un peu."],
        ["Les molosses rôdent toujours. Ils chassent par trois : ne te laisse pas encercler."],
        ["Le silence. Je l'avais oublié.", "Prends ce cœur de blé tressé. Ma mère disait qu'il garde le sang à l'intérieur."], 250, 1, "Cœur de blé : +10 % de vie"),
    "Meneuse": quest("Celle qui mène", "Paysan", "Kill", "Meneuse", 1, "Tuer la Meneuse, dans le cercle de pierres au sud",
        ["J'ai cru que c'était fini. Mais la meute avait une mère.", "Elle dort dans un cercle de pierres, au sud d'ici. Elle est grosse comme un bœuf.", "Je ne te demande rien. Je te dis seulement où elle est."],
        ["Elle est dans le cercle de pierres. Esquive quand elle se ramasse : elle va bondir."],
        ["Tu sens le chien brûlé. C'est la plus belle odeur du monde.", "Voilà tout ce que le village a mis de côté. C'est à toi."], 1200, after="Meute"),
    "Acier": quest("L'acier des anciens mondes", "Forgeron", "Find", "IronPiece", 4, "Retrouver l'acier ancien près des ruines",
        ["Ta lame est honnête, mais elle date d'un monde mort. Je peux la réveiller.", "Il me faut de l'acier ancien. Quatre morceaux. Il brille près des ruines, entre la Lande et la Croisée."],
        ["Cherche près des vieux murs, des tours et de la coque échouée. Il brille un peu."],
        ["Ça, c'est du métal. Donne ton arme, et bouche-toi les oreilles.", "Elle mordra plus fort, maintenant. Elle se souvient de son premier feu."], 300, 2, "Acier réveillé : +8 % de puissance"),
    "Balises": quest("Trois feux dans la brume", "Veilleur", "Find", "Beacon", 3, "Rallumer les trois balises de la vallée",
        ["Avant, trois balises guidaient les perdus. Une au nord, une loin au sud, une à l'ouest, près de la gueule.", "Mes jambes ne me portent plus si loin. Les tiennes, oui.", "Rallume-les. Que les prochains Rescapés voient où marcher."],
        ["Je guette. Il manque encore des feux."],
        ["Trois feux ! Je les vois tous les trois. Regarde, petit monde, regarde !", "Prends ma vieille corne. Je n'ai plus le souffle, et toi tu en auras besoin."], 300, 4, "Corne du guetteur : +10 % d'endurance"),
    "Aldric": quest("Le Parjure", "Veilleur", "Kill", "Aldric", 1, "Vaincre Aldric dans son camp, au sud de la nécropole",
        ["Les feux ont montré autre chose. Un camp, au sud de la nécropole.", "Aldric. Il gardait la vallée avec moi. Il a vendu les autres à Vharn contre une place derrière le mur.", "Il se bat bien. Il se battait mieux quand il avait honte."],
        ["Aldric est toujours dans son camp, avec ses déserteurs."],
        ["Alors c'est fait. Je ne dirai pas que je suis content.", "Il portait cette fiole. Elle était à moi, avant. Bois-la à notre santé."], 800, 16, "Fiole du guetteur : +1 fiole", "Balises"),
    "Medaillons": quest("Les noms perdus", "Fossoyeuse", "Find", "Medallion", 5, "Retrouver les médaillons de la nécropole",
        ["Osric relève les morts sans demander leur nom. Moi, je les note tous.", "Il me manque cinq médaillons, tombés parmi les tombes. Sans eux, cinq personnes n'ont jamais existé."],
        ["Cinq médaillons, entre les cryptes. Méfie-toi de ce qui se relève."],
        ["Anselme. Ysée. Tomas. Brune. Et la petite Odile. Merci.", "Ils se souviendront de toi. Écoute : ils te prêtent un peu de leur volonté."], 300, 8, "Voix des nommés : +10 % de volonté"),
})
write("DT_Difficulties", {
    "Facile": dict(DisplayName="Facile", EnemyDamage=.55, EnemyHealth=.7, ParryWindow=.32, HealthPerPlayer=.65, DamagePerPlayer=.05, PoisePerPlayer=.3),
    "Normal": dict(DisplayName="Normal", EnemyDamage=.8, EnemyHealth=.87, ParryWindow=.24, HealthPerPlayer=.78, DamagePerPlayer=.07, PoisePerPlayer=.35),
    "Dur": dict(DisplayName="Dur", EnemyDamage=1.3, EnemyHealth=1.1, ParryWindow=.17, HealthPerPlayer=.8, DamagePerPlayer=.08, PoisePerPlayer=.4),
})
print("attacks", len(at))
