"""Writes Saved/tmp/story.txt: a scripted run through the whole main story, for Tools/script.sh.
Positions come from the world files, so that the script stays right when the map changes."""
import json, math, sys
L = json.load(open("ArtSource/World/life.json", encoding="utf-8")); D = json.load(open("ArtSource/World/layout.json", encoding="utf-8"))
NPC = {n[0]: n for n in L["npcs"]}; ARENA = {a[0]: a for a in D["arenas"]}; out = ["wait 24"]
def say(name, shot=None, lines=0):
    _, x, y, z, w, _ = NPC[name]; a = math.radians(w); out.append(f"tp {x + 1.7 * math.cos(a):.2f} {y + 1.7 * math.sin(a):.2f} {w + 180:.0f} {z + 1.6:.1f}"); out.append("wait 1.2"); out.append("tap E"); out.append("wait 1.3" if shot else "wait .5")
    if shot: out.append(f"shot {shot}")
    for _ in range(lines): out.extend(["wait .3", "tap E"])
    out.append(f"tp {x + 9 * math.cos(a):.2f} {y + 9 * math.sin(a):.2f} {w + 180:.0f}"); out.append("wait .3")  # Walking away ends the conversation.
def slay(name, n, shot=None):
    for i in range(n):
        out.extend([f"kill {name}", "wait .35"])
        if shot and i == 1: out.append(f"shot {shot}")
def veil(name, shot):
    x, y, r = ARENA[name][2], ARENA[name][3], ARENA[name][5]; d = math.hypot(x, y); k = (r + 5) / d; out.extend([f"tp {x - x * k:.1f} {y - y * k:.1f} {math.degrees(math.atan2(y, x)):.0f}", "wait 1.6", f"shot {shot}"])
say("Passeuse", "st_01_passeuse", 4); out += ["wait 1", "shot st_02_journal"]
say("Tavernier", "st_03_tavernier", 5); slay("Molosse", 5, "st_04_cuir"); say("Tavernier", "st_05_secret"); say("Forgeron", "st_06_forgeron")
veil("Vharn", "st_07_voile"); slay("Soldat", 4); say("Forgeron"); veil("Vharn", "st_08_ouvert"); out += [f"tp {ARENA['Vharn'][2] + 9} {ARENA['Vharn'][3]} 180", "wait 3", "shot st_08b_scene", "tap SpaceBar", "wait 2.2", "shot st_08c_passe"]; slay("Vharn", 1); out += ["wait 1", "shot st_09_sceau"]; say("Tavernier"); slay("Theodoric", 1); out += ["wait 1", "shot st_09b_bronze"]; slay("Karkinos", 1); say("Veilleur", "st_09c_karkinos")
say("Veilleur", "st_10_veilleur"); slay("Drone", 4); say("Veilleur")
for q, i, m, t, x, y, z, b in L["finds"]:
    if q == "Vannes": out += [f"tp {x - 1.6:.1f} {y - .4:.1f} 0", "wait 1.2"] + ([f"shot st_11_vanne"] if i == 0 else []) + ["tap E", "wait .5"]
out += ["tp -56 338 0", "wait 7"]  # Far from the drones: a death would reset the couple.
slay("Matriarche", 1); say("Fossoyeuse", "st_12_fossoyeuse"); slay("GisantRoi", 1); out.append("wait 2"); slay("GisantReine", 1); out += ["wait 1", "shot st_12b_gisants"]; say("Fossoyeuse"); slay("Husk", 5); say("Fossoyeuse"); slay("Osric", 1); slay("Ecorche", 1); say("Tavernier", "st_12c_ecorche"); slay("Oceanus", 1); slay("Aion", 1); out += ["wait 1", "shot st_12d_aion"]; say("Tavernier"); veil("Ouroth", "st_13_dernier_voile"); say("Passeuse", "st_14_fil"); veil("Ouroth", "st_15_ouvert"); slay("Ouroth", 1); out += ["wait 2", "shot st_16_fin", "wait 1"]
open("Saved/tmp/story.txt", "w").write("\n".join(out)); print(len(out), "lines", sum(float(o.split()[1]) for o in out if o.startswith("wait")), "s")

# A second player watches: Tools/script.sh plays this one at the same time with -SutureJoin.
open("Saved/tmp/guest.txt", "w").write("\n".join(["wait 12"] + [x for i in range(17) for x in (f"shot guest_{i:02d}", "wait 4.5")]))
