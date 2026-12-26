"""Brings playable characters into the game in one go: materials, body, weapons, then the studio.
Usage (RENDER=1): ue_hero.py Class ... [--no-body] [--no-arms] [--looks] [--tex=X] [--master]. Run it through Tools/hero.sh."""
import sys, unreal, traceback
R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()) + "Tools/"; ARG = sys.argv[1:]; C = [a for a in ARG if not a.startswith("--")]
def step(f, *a):
    sys.argv = [f, *a]
    try: exec(compile(open(R + f, encoding="utf8").read(), f, "exec"), {"__name__": "__main__", "__file__": R + f})
    except SystemExit: pass
    except Exception: unreal.log("@@ FAILED " + f + " " + traceback.format_exc().replace("\n", " | "))
step("ue_hero_materials.py", *C, *[a for a in ARG if a.startswith(("--tex", "--master", "--force"))])
names = [p for c in C for p in ([] if "--no-body" in ARG else ["SK_" + c]) + ([] if "--no-arms" in ARG else [f"SM_{c}_"])]
if "--looks" not in ARG and names: step("ue_import_meshes.py", *names)
if "--looks" not in ARG: step("ue_import_anims.py", "human", "only=A_Idle_"); step("ue_import_data.py")
step("ue_studio.py", *[a for a in ARG if a == "--floor"])
