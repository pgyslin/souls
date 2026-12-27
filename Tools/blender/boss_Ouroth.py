"""Ouroth, le Dévoreur d'Univers: a colossus of nine swallowed worlds, sewn with gold. Shape in boss_Ouroth_base.py, flesh in boss_Ouroth_body.py, clips in boss_Ouroth_anims.py.
Usage: boss_Ouroth.py [--view] [--close] [--draft] [--nomodel] [--noanim] [--anim=Part] [--poses]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_Ouroth_body import *
import time
COLO = {SKIN: (.50, .44, .40, 0, .5), CHAR: (.035, .028, .035, 0, .4), BONE: (.52, .45, .33, 0, .6), GOLD: (.80, .50, .16, 1, .3), FLESH: (.22, .025, .03, 0, .25), TENT: (.060, .035, .060, 0, .35), STONE: (.22, .21, .20, 0, .85), STEEL: (.12, .11, .11, .8, .6), CLOTH: (.13, .012, .016, 0, .9), CLOTH2: (.34, .29, .21, 0, .9), BLACK: (.004, .004, .005, 0, .9), "Ouroth_Sea": (.01, .07, .12, 0, .1), "Ouroth_Moss": (.05, .075, .02, 0, .9)}
GCOL = dict(Core=(1., .62, .25), White=(.75, .88, 1.), Ember=(1., .30, .05), Arc=(.25, .6, 1.), Time=(.2, 1., .75), Void=(.55, .2, 1.), Blood=(1., .06, .04), Leaf=(.5, 1., .2))
def finish(m, ob):
    """UV sets read by the hero materials: trims, emblem, then the dark of the limbs and the tone of the part."""
    me = ob.data; L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L); n = sum(len(v) for v in m.v); dark = np.zeros(n); off = np.cumsum([0] + [len(v) for v in m.v])
    for i, x in m.info.items(): dark[off[i]:off[i] + len(x)] = x
    tone = (m.W.argmax(1) * .377 + .2) % 1 * .35 + .3
    for k in ("Trim", "Emblem"): me.uv_layers.new(name=k)
    me.uv_layers.new(name="Info").data.foreach_set("uv", np.stack([dark, tone], 1)[L].astype(np.float32).ravel()); me.uv_layers[0].active = True; me.uv_layers[0].active_render = True
def look_at():
    """Simple colours for the pictures of Blender."""
    for m in bpy.data.materials:
        if "Glow" in m.name: m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); g = GCOL[m.name.split("Glow")[1]]; b.inputs["Emission Color"].default_value = (*g, 1); b.inputs["Emission Strength"].default_value = 5; b.inputs["Base Color"].default_value = (*g, 1)
def shot(ob, name, size, views, c, span):
    glow = [m for m in bpy.data.materials if "Glow" in m.name]; names = [m.name for m in glow]; COLK = dict(COLO)
    for m in glow: k = m.name.split("Glow")[1]; m.name = "Glow" + k; COLK["Glow" + k] = GCOL[k]
    for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]: bpy.data.objects.remove(o)
    preview([ob], OUT + name, size, views, c, span, COLK)
    for m, n in zip(glow, names): m.name = n
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; t0 = time.time(); clear(); m, bones = model(); print(f"@@ parts done {time.time() - t0:.0f}s", flush=True)
    m.occlude(5 if QUICK else 8, .55); ob = m.build("SK_Ouroth", 50); arm = make_armature(bones); finish(m, ob); m.skin(ob, arm); V = np.concatenate(m.v); print(f"@@ tris {ob['tris']} bones {len(bones)} box {V.min(0).round(2)} {V.max(0).round(2)} {time.time() - t0:.0f}s", flush=True)
    if "--nomodel" not in a: export_skeletal(ob, arm, f"{EXP}SK_Ouroth.fbx")
    if "--save" in a: bpy.ops.wm.save_as_mainfile(filepath=OUT + "ouroth.blend")
    if "--view" in a: shot(ob, "body.png", (2000, 1500), ((-25, 5), (155, 10)), (0, -.3, 4.1), 9.6)
    if "--close" in a:
        for i, (yaw, pit, c, sp) in enumerate(((-25, 0, (0, -1.7, 5.4), 3.2), (0, 5, (0, -1., 3.6), 3.6), (-60, 25, (2.0, -2.3, .7), 3.6), (165, 15, (0, .8, 4.4), 4.6), (-40, 15, (0, 0, 1.2), 8.))): shot(ob, f"close{i}.png", (1000, 900), ((yaw, pit),), c, sp)
