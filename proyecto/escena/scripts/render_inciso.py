"""Renders de control del personaje: frente / perfil / espalda / 3/4 (y opcionalmente una pose).
Uso: blender -b inciso_character.blend -P render_inciso.py -- salida_prefijo [accion frame] [--plano]"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from comun import *
a = sys.argv[sys.argv.index("--") + 1:]
pref = a[0]
plano = "--plano" in a
a = [x for x in a if x != "--plano"]
sc = bpy.context.scene
rig = bpy.data.objects.get("RIG_inciso")
if len(a) >= 3 and rig:
    act = bpy.data.actions.get(a[1])
    rig.animation_data_create(); rig.animation_data.action = act
    if act.slots: rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(int(a[2]))
if plano:
    sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.light = 'FLAT'; sc.display.shading.color_type = 'TEXTURE'
    sc.view_settings.view_transform = 'Standard'
else:
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.25, 0.25, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    for nm, loc, e, c in [("key", (-0.6, -0.8, 1.0), 25, (1, 0.85, 0.7)), ("rim", (0.6, 0.8, 0.8), 15, (0.6, 0.75, 1))]:
        ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = e; ld.color = c; ld.size = 0.6
        lo = bpy.data.objects.new(nm, ld); sc.collection.objects.link(lo); lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 0.25)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new("c"); cd.type = 'ORTHO'; cd.ortho_scale = 0.56
cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = 420, 600; sc.render.resolution_percentage = 100
sc.render.film_transparent = False
outs = []
vistas = [("frente", 0), ("perfil", 90), ("espalda", 180), ("tres_cuartos", 35)]
if len(a) >= 3: vistas = [("tres_cuartos", 30)]
for nombre, ang in vistas:
    r = 1.5; t = math.radians(ang)
    # ang 0: cámara en -Y mirando +Y; 90: cámara en +X (perfil izquierdo, como la hoja)
    cam.location = (r * math.sin(t), -r * math.cos(t), 0.25)
    cam.rotation_euler = (math.radians(90), 0, t)
    sc.render.filepath = str(RENDER / f"{pref}_{nombre}.png"); outs.append(sc.render.filepath)
    bpy.ops.render.render(write_still=True)
print("RENDERS", outs)
