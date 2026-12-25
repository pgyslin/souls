"""Downloads the CC0 textures and models used by the game from Poly Haven into ArtSource/PolyHaven."""
import json, os, sys, urllib.request, hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ArtSource", "PolyHaven")
UA = {"User-Agent": "asset-fetch/1.0"}
TEX = "rock_face_03 brown_mud_leaves_01 withered_grass gravel_floor_02 burned_ground_01 castle_brick_07 castle_wall_slates monastery_stone_floor mossy_stone_wall dark_wooden_planks rusty_metal_02 metal_plate brown_leather rough_linen concrete_moss pine_bark".split()
# Layers of the ground, with their height maps.
GROUND = "forrest_ground_01 withered_grass rocky_trail leaves_forest_ground ganges_river_pebbles mud_cracked_dry_riverbed_002 snow_02 cliff_side dark_rock mossy_rock".split()
MOD = "boulder_01 namaqualand_cliff_02 rock_moss_set_01 rock_moss_set_02 rock_face_01 dead_tree_trunk_02 tree_stump_01 fir_tree_01 pine_tree_01 dead_quiver_trunk grass_medium_01 shrub_02 fern_02 dry_branches_medium_01 root_cluster_01 gothic_statue stone_fire_pit coastal_cliff_04 flower_gazania flower_ursinia flower_empodium shrub_sorrel_01 mountainside rock_face_02 quiver_tree_02".split()
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def save(job):
    url, path, md5 = job
    if os.path.exists(path): return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    d = get(url)
    if md5 and hashlib.md5(d).hexdigest() != md5: raise RuntimeError("bad checksum " + url)
    open(path, "wb").write(d); return len(d)
def files(a):
    try: return a, json.loads(get("https://api.polyhaven.com/files/" + a))
    except Exception as e: print("missing", a, e); return a, None
jobs = []
with ThreadPoolExecutor(8) as ex:
    for a, f in ex.map(files, GROUND):
        for m in ("Diffuse", "nor_dx", "arm", "Displacement"): x = f[m]["2k"]["jpg"]; jobs.append((x["url"], f"{ROOT}/Ground/{a}_{m}.jpg", x["md5"]))
    # Opacity masks of the plants, which the glTF files leave out.
    for a in ("flower_gazania", "flower_ursinia", "flower_empodium", "shrub_sorrel_01", "quiver_tree_02"):
        f = files(a)[1]; k = "Alpha" if "Alpha" in f else "Mask"; x = f[k]["1k"]["png"]; jobs.append((x["url"], f"{ROOT}/Alpha/{a}_alpha_1k.png", x["md5"]))
    f = files("jacaranda_tree")[1]
    for m in ("diff", "alpha", "nor_dx", "arm"): x = f["leaves_" + m]["1k"]["png" if m == "alpha" else "jpg"]; jobs.append((x["url"], f"{ROOT}/Leaves/leaves_{m}.{'png' if m == 'alpha' else 'jpg'}", x["md5"]))
    for a, f in ex.map(files, TEX):
        if not f: continue
        for m in ("Diffuse", "nor_dx", "arm"):
            if m not in f: print("no", m, a); continue
            x = f[m]["2k"]["jpg"]; jobs.append((x["url"], f"{ROOT}/Textures/{a}/{a}_{m}.jpg", x["md5"]))
    for a, f in ex.map(files, MOD):
        if not f: continue
        res = "2k" if a in ("boulder_01", "namaqualand_cliff_02", "coastal_cliff_04", "gothic_statue") else "1k"
        g = f["gltf"][res]["gltf"]
        size = (g["size"] + sum(i["size"] for i in g["include"].values())) / 1e6
        print(f"{a} {res} {size:.1f} MB")
        if size > 160: print("  skipped, too large"); continue
        jobs.append((g["url"], f"{ROOT}/Models/{a}/{a}.gltf", g["md5"]))
        for p, i in g["include"].items(): jobs.append((i["url"], f"{ROOT}/Models/{a}/{p}", i["md5"]))
    print("total MB", sum(ex.map(save, jobs)) / 1e6)
