"""Lists the material slots of the playable classes and the settings of the skins. Usage: ue_skins.py [Class ...]"""
import unreal, csv, sys, os
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); M = unreal.MaterialEditingLibrary
for r in csv.DictReader(open(R + "Data/DT_Classes.csv", encoding="utf8")):
    if len(sys.argv) > 1 and r["---"] not in sys.argv[1:]: continue
    for k in ("Mesh", "Weapon", "Offhand"):
        if not r[k]: continue
        a = unreal.load_asset(r[k])
        if not a: unreal.log(f"@@ {r['---']} {k} MISSING {r[k]}"); continue
        ms = [m.material_interface for m in (a.materials if k == "Mesh" else a.static_materials)]; o = []
        for m in ms:
            if not m: o.append("NONE"); continue
            b = m.get_base_material().get_name(); e = isinstance(m, unreal.MaterialInstanceConstant) and b.startswith("M_Hero") and b != "M_HeroGlow" and M.get_material_instance_scalar_parameter_value(m, "EmblemOn")
            o.append(m.get_name().replace("MI_", "") + ("*" if e else "") + ("" if b.startswith("M_Hero") else f"[{b}]"))
        unreal.log(f"@@ {r['---']} {k}: " + " ".join(o))
