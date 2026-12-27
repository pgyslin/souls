"""Ouroth, le Dévoreur d'Univers: a colossus of nine swallowed worlds, sewn with gold. Shape in boss_Ouroth_base.py, flesh in boss_Ouroth_body.py, clips in boss_Ouroth_anims.py.
Usage: boss_Ouroth.py [--view] [--close] [--draft] [--nomodel] [--noanim] [--anim=Part] [--poses]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from boss_Ouroth_body import *
import time, creatures
EX = OUT + "export/"; os.makedirs(EX, exist_ok=True)  # Looked at here first, copied to ArtSource/Export when the whole set is ready.
COLO = {SKIN: (.50, .44, .40, 0, .5), CHAR: (.035, .028, .035, 0, .4), BONE: (.52, .45, .33, 0, .6), GOLD: (.80, .50, .16, 1, .3), FLESH: (.22, .025, .03, 0, .25), TENT: (.060, .035, .060, 0, .35), STONE: (.22, .21, .20, 0, .85), STEEL: (.12, .11, .11, .8, .6), CLOTH: (.13, .012, .016, 0, .9), CLOTH2: (.34, .29, .21, 0, .9), BLACK: (.004, .004, .005, 0, .9), "Ouroth_Sea": (.01, .07, .12, 0, .1), "Ouroth_Moss": (.05, .075, .02, 0, .9)}
GCOL = dict(Core=(1., .62, .25), White=(.75, .88, 1.), Ember=(1., .30, .05), Arc=(.25, .6, 1.), Time=(.2, 1., .75), Void=(.55, .2, 1.), Blood=(1., .06, .04), Leaf=(.5, 1., .2))
def finish(m, ob):
    """UV sets read by the hero materials: trims, emblem, then the dark of the limbs and the tone of the part."""
    me = ob.data; L = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", L); n = sum(len(v) for v in m.v); dark = np.zeros(n); off = np.cumsum([0] + [len(v) for v in m.v])
    for i, x in m.info.items(): dark[off[i]:off[i] + len(x)] = x
    tone = (m.W.argmax(1) * .377 + .2) % 1 * .35 + .3
    for k in ("Trim", "Emblem"): me.uv_layers.new(name=k)
    me.uv_layers.new(name="Info").data.foreach_set("uv", np.stack([dark, tone], 1)[L].astype(np.float32).ravel()); me.uv_layers[0].active = True; me.uv_layers[0].active_render = True
def clean(m):
    """The pressed faces lie close to the skin: the rays that look for dark corners would blacken them."""
    for i in m.info: m.c[i][:, 1] = 1 - (1 - m.c[i][:, 1]) * .45  # Large soft skin: strong shadows there would turn into patches of dirt.
    for i, dk in m.clean: m.c[i][:, 1] = np.maximum(m.c[i][:, 1], .85 * (1 - dk))
def statics():
    """The nine worlds as loose pieces (radius half a metre), and a tower that falls point first."""
    meta = {}
    def one(name, go):
        m = Beast({"root": (None, (0, 0, 0), (0, 0, 1))}); m.info = {}; go(m); m.occlude(6, .3); o = m.build(name, 45); finish(m, o); export_static(o, f"{EX}{name}.fbx"); meta[name] = dict(folder="/Game/Meshes/World", nanite=False, collision="none"); print("@@", name, o["tris"], flush=True); bpy.data.objects.remove(o)
    for i in range(9): one(f"SM_Ouroth_World{i}", lambda m, i=i: world(m, i, A3(0, 0, 0), .5, "root"))
    def tower(m):
        r = .55; F = np.diag([1., -1., -1.]); o = A3(0, 0, 3.2); m.lathe([(r * 1.2, -.9), (r * 1.1, -.2), (r, 0), (r * .97, 1.5), (r * 1.3, 1.7), (r * 1.3, 2.05), (r * .8, 2.3), (r * .32, 3.0), (.01, 3.6)], STONE, "root", 18, o, F, wear=.8)
        for j in range(10): a = W2 * j / 10; q = np.stack([A3(-S(a), C(a), 0), A3(C(a), S(a), 0), Z3]); m.box(A3(C(a) * r * 1.3, S(a) * r * 1.3, 1.35), (.20, .16, .22), STONE, "root", frame=q, bevel=.2); m.box(A3(C(a) * r, S(a) * r, 2.0 + .7 * (j % 3) / 2), (.10, .08, .28), G["Ember"], "root", frame=q, bevel=.3, glow=1.)
        rng = np.random.default_rng(3); [m.box(A3(*(rng.normal(size=2) * .35), 4.0 + rng.random() * .35), (.3, .25, .22), STONE, "root", frame=np.array(Euler(rng.random(3) * 3).to_matrix()), bevel=.3) for _ in range(12)]
    one("SM_Ouroth_Tower", tower); json.dump(meta, open(f"{EX}boss_Ouroth.json", "w"), indent=1)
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
    a = sys.argv[sys.argv.index("--") + 1:]; t0 = time.time(); clear()
    if "--statics" in a: statics(); clear()
    if "--clips" in a:  # Clips on the model saved before.
        bpy.ops.wm.open_mainfile(filepath=OUT + "ouroth.blend"); from boss_Ouroth_anims import clips; clips(bones_(), a, EX); print(f"@@ clips {time.time() - t0:.0f}s", flush=True); sys.exit(0)
    m, bones = model(); print(f"@@ parts done {time.time() - t0:.0f}s", flush=True)
    m.occlude(5 if QUICK else 8, .55); clean(m); ob = m.build("SK_Ouroth", 50); arm = make_armature(bones); finish(m, ob); m.skin(ob, arm); V = np.concatenate(m.v); print(f"@@ tris {ob['tris']} bones {len(bones)} box {V.min(0).round(2)} {V.max(0).round(2)} {time.time() - t0:.0f}s", flush=True)
    if "--nomodel" not in a: export_skeletal(ob, arm, f"{EX}SK_Ouroth.fbx")
    if "--save" in a: bpy.ops.wm.save_as_mainfile(filepath=OUT + "ouroth.blend")
    if "--view" in a: shot(ob, "body.png", (2000, 1500), ((-25, 5), (155, 10)), (0, -.3, 4.1), 9.6)
    if "--close" in a:
        for i, (yaw, pit, c, sp) in enumerate(((-25, 0, (0, -1.7, 5.4), 3.2), (0, 5, (0, -1., 3.6), 3.6), (-60, 25, (2.0, -2.3, .7), 3.6), (165, 15, (0, .8, 4.4), 4.6), (-40, 15, (0, 0, 1.2), 8.))): shot(ob, f"close{i}.png", (1000, 900), ((yaw, pit),), c, sp)
