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
    Duration=0, Knockback=0, bParryable="True", bArmored="False", Color=STEEL, Sound="Swing", MinRange=0, MaxRange=260, Weight=1, SummonId="None", Anim="")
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
write("DT_Attacks", at)

man = dict(Idle=M.format("Unarmed", "MM_Idle"), **{f"Walk{d}": M.format("Unarmed/Walk", f"MF_Unarmed_Walk_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    **{f"Jog{d}": M.format("Unarmed/Jog", f"MF_Unarmed_Jog_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    Fall=M.format("Unarmed/Jump", "MM_Fall_Loop"), Block=A.format("A_Block"), Dodge=A.format("A_Roll"), Stagger=M.format("Rifle/HitReact", "MM_HitReact_Front_Hvy_01"),
    GuardBreak=A.format("A_GuardBreak"), Heal=A.format("A_Drink"), Rest=A.format("A_Rest"), Death=M.format("Death", "MM_Death_Back_01"), WalkSpeed=200, JogSpeed=500, UpperBone="spine_01")
pistol = {**man, "Idle": M.format("Pistol", "MF_Pistol_Idle_ADS"), **{f"Walk{d}": M.format("Pistol/Walk", f"MF_Pistol_Walk_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])},
    **{f"Jog{d}": M.format("Pistol/Jog", f"MF_Pistol_Jog_{n}") for d, n in zip("FBLR", ["Fwd", "Bwd", "Left", "Right"])}}
def beast(p, walk, bone, hasjog=False):
    r = {k: "" for k in man}
    r.update(Idle=A.format(f"A_{p}_Idle"), WalkF=A.format(f"A_{p}_Walk"), Stagger=A.format(f"A_{p}_Stagger"), GuardBreak=A.format(f"A_{p}_Stagger"), Death=A.format(f"A_{p}_Death"), WalkSpeed=walk, JogSpeed=walk * 2, UpperBone=bone)
    return r
write("DT_Locos", {"Human": man, "Pistol": pistol, "Knight": {**man, "Idle": A.format("A_Idle_Knight")}, "Spider": beast("Spider", 260, "body"), "Drone": beast("Drone", 200, "body"), "Ouroth": beast("Ouroth", 220, "spine")})

SK = "/Game/Meshes/Characters/SK_{0}.SK_{0}"
W = "/Game/Meshes/Weapons/SM_{0}.SM_{0}"
def cls(p, name, desc, weapon, off, hp, st, fo, pw, poise, df, bl, sp, fl, color, ranged=False, loco="Human"):
    return dict(DisplayName=name, Description=desc, Mesh=SK.format(p), Weapon=W.format(weapon), Offhand=W.format(off) if off else "", Loco=loco, Health=hp, Stamina=st, Focus=fo, Power=pw,
        Poise=poise, Defense=df, Block=bl, MoveSpeed=sp, Flasks=fl, Light=arr([f"{p[:4]}_L{i}" for i in (1, 2, 3)]), Heavy=f"{p[:4]}_H", SkillA=f"{p[:4]}_A", SkillB=f"{p[:4]}_B", bRanged=str(ranged), Color=color)
write("DT_Classes", {
    "Chevalier": cls("Chevalier", "Chevalier", "Épée et grand bouclier. Encaisse, pare et protège ses alliés.", "Longsword", "KiteShield", 150, 105, 80, 30, 60, .18, .88, 460, 4, GOLD),
    "Guerrier": cls("Guerrier", "Guerrier", "Espadon à deux mains. Lent, mais chaque coup fait plier l'ennemi.", "Greatsword", "", 160, 115, 70, 31, 70, .12, .62, 460, 4, EMBER),
    "Voleur": cls("Voleur", "Voleur", "Deux dagues, des coups rapides et un pas dans l'ombre pour frapper de près.", "Dagger", "Dagger", 110, 125, 90, 28, 35, .04, .45, 530, 5, POISON),
    "Pisteur": cls("Pisteur", "Pisteur", "Grand arc. Entrave ses proies et couvre le terrain de fer.", "Dagger", "Bow", 115, 115, 90, 30, 35, .05, .42, 500, 5, POISON, True),
    "Sorcier": cls("Sorcier", "Sorcier", "Magie stellaire. Fragile, redoutable à distance.", "Staff", "", 100, 100, 140, 30, 30, .03, .4, 470, 5, ARC, True),
    "Clerc": cls("Clerc", "Clerc", "Masse et foi. Soigne tout le groupe et punit de loin.", "Mace", "RoundShield", 135, 100, 125, 28, 50, .12, .75, 460, 5, GOLD),
    "Gunslinger": cls("Gunslinger", "Gunslinger", "Pistolet à rouages. Chaque tir coûte de l'endurance ; de loin, les balles perdent leur force.", "Revolver", "", 112, 120, 90, 30, 35, .05, .42, 510, 5, EMBER, True, "Pistol"),
    "TisseFaille": cls("TisseFaille", "Tisse-Faille", "Coud l'espace avec sa lame : apparaît sur sa cible et attire les autres.", "RiftBlade", "", 118, 115, 115, 29, 40, .06, .5, 505, 4, VOID),
    "ForgeAme": cls("ForgeAme", "Forge-Âme", "Gantelet à vapeur d'un monde de fonderies. Brise l'équilibre et crache le feu.", "Gauntlet", "", 148, 110, 85, 30, 65, .14, .66, 465, 4, EMBER),
    "Moissonneur": cls("Moissonneur", "Moissonneur d'Échos", "Longue faux. Vole la vie et rappelle les voix des mondes morts.", "Scythe", "", 118, 110, 105, 29, 42, .05, .5, 480, 3, BLOOD),
    "Chronarque": cls("Chronarque", "Chronarque", "Lame d'horloger. Ralentit l'ennemi et vole ses secondes.", "ClockBlade", "", 122, 112, 115, 29, 42, .07, .55, 490, 4, TIME),
})

def foe(name, mesh, weapon, hp, pw, poise, walk, run, attacks, shards, **k):
    return {**dict(DisplayName=name, Title="", Mesh=SK.format(mesh), Weapon=W.format(weapon) if weapon else "", Offhand="", Loco="Human", Scale=1, CapsuleRadius=40, CapsuleHalfHeight=92, Health=hp, Power=pw, Poise=poise,
        WalkSpeed=walk, RunSpeed=run, TurnRate=260, Aggro=1500, Leash=4500, AttackDelay=1.3, Shards=shards, Attacks=arr(attacks), Phase2="", Phase3="", Phase2At=0, Phase3At=0, bBoss="False", Seal=0, Color=EMBER), **k}
write("DT_Enemies", {
    "Husk": foe("Recousu", "Husk", "RustSword", 95, 24, 22, 130, 380, ["Husk_1", "Husk_2"], 32, AttackDelay=1.6),
    "Soldat": foe("Soldat de l'Ancre", "Soldat", "Longsword", 165, 30, 45, 160, 440, ["Sold_1", "Sold_2", "Sold_3"], 60, Offhand=W.format("RoundShield")),
    "Arbaletrier": foe("Tireur à rouages", "Soldat", "Revolver", 105, 27, 26, 150, 400, ["Arba_1", "Arba_2"], 50, Aggro=2100, AttackDelay=1.9, Loco="Pistol"),
    "Brute": foe("Brute de chantier", "Brute", "Maul", 380, 44, 110, 150, 360, ["Brut_1", "Brut_2"], 170, Scale=1.35, CapsuleRadius=60, CapsuleHalfHeight=124, TurnRate=170, AttackDelay=1.8),
    "Drone": foe("Veilleur", "Drone", "", 70, 20, 18, 150, 300, ["Dron_1"], 38, Loco="Drone", CapsuleRadius=45, CapsuleHalfHeight=92, Aggro=2000, AttackDelay=1.9, Color=ARC),
    "Vharn": foe("Vharn, Chevalier de l'Ancre", "Vharn", "Anchorblade", 1500, 40, 190, 190, 430, ["Vhar_1", "Vhar_2", "Vhar_3", "Vhar_4"], 1100, Title="Il garde une porte qui n'existe plus", Scale=1.55, CapsuleRadius=70, CapsuleHalfHeight=143,
        Aggro=6000, Leash=6000, AttackDelay=1.15, Phase2=arr(["Vhar_5", "Vhar_6"]), Phase2At=.55, bBoss="True", Seal=1, Color=GOLD, TurnRate=200),
    "Matriarche": foe("La Matriarche des Câbles", "Matriarche", "", 1750, 39, 220, 260, 560, ["Matr_1", "Matr_2", "Matr_3", "Matr_4"], 1500, Title="Elle répare ce qui respire encore", Loco="Spider", CapsuleRadius=150, CapsuleHalfHeight=170,
        Aggro=6000, Leash=6000, AttackDelay=1.2, Phase2=arr(["Matr_5", "Matr_6"]), Phase2At=.6, bBoss="True", Seal=2, Color=ARC, TurnRate=170),
    "Osric": foe("Osric, le Roi Cousu", "Osric", "KingMaul", 1950, 43, 210, 200, 500, ["Osri_1", "Osri_2", "Osri_3"], 1900, Title="Sept rois dans une seule couronne", Scale=1.6, CapsuleRadius=74, CapsuleHalfHeight=147,
        Aggro=6000, Leash=6000, AttackDelay=1.1, Phase2=arr(["Osri_4", "Osri_5", "Osri_6"]), Phase2At=.6, bBoss="True", Seal=3, Color=VOID, TurnRate=220),
    "Ouroth": foe("Ouroth, le Dévoreur d'Univers", "Ouroth", "", 3000, 46, 320, 220, 520, ["Ouro_1", "Ouro_2", "Ouro_4"], 6000, Title="Tout ce qui fut est en lui", Loco="Ouroth", CapsuleRadius=230, CapsuleHalfHeight=330,
        Aggro=9000, Leash=9000, AttackDelay=1.2, Phase2=arr(["Ouro_3", "Ouro_6"]), Phase3=arr(["Ouro_5"]), Phase2At=.68, Phase3At=.34, bBoss="True", Seal=4, Color=VOID, TurnRate=130),
})
write("DT_Difficulties", {
    "Facile": dict(DisplayName="Facile", EnemyDamage=.55, EnemyHealth=.7, ParryWindow=.32, HealthPerPlayer=.55, DamagePerPlayer=.04, PoisePerPlayer=.3),
    "Normal": dict(DisplayName="Normal", EnemyDamage=.8, EnemyHealth=.87, ParryWindow=.24, HealthPerPlayer=.62, DamagePerPlayer=.05, PoisePerPlayer=.35),
    "Dur": dict(DisplayName="Dur", EnemyDamage=1.08, EnemyHealth=1.0, ParryWindow=.17, HealthPerPlayer=.7, DamagePerPlayer=.07, PoisePerPlayer=.4),
})
print("attacks", len(at))
