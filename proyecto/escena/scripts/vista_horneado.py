"""Render de control del taller horneado (texturas sin iluminar, como en la web).
Uso: blender -b inciso_lab_horneado.blend -P vista_horneado.py -- nombre x y z yaw pitch [lens]
yaw/pitch en grados (yaw 0 = mirando +Y, positivo gira a la izquierda)."""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from comun import *
a = sys.argv[sys.argv.index("--") + 1:]
nombre = a[0]
sc = bpy.context.scene
cam = sc.camera
if len(a) >= 6:
    x, y, z, yaw, pitch = map(float, a[1:6])
    cam = cam.copy(); cam.data = cam.data.copy(); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (x, y, z); cam.rotation_euler = (math.radians(90 + pitch), 0, math.radians(yaw))
    if len(a) > 6: cam.data.lens = float(a[6])
for o in sc.objects:
    if o.type == 'MESH' and not (o.name.startswith("SM_") or o.name.startswith("TH_") or o.name.startswith("bombilla") or o.name.startswith("INC")):
        o.hide_render = True
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'FLAT'; sh.color_type = 'TEXTURE'
sc.view_settings.view_transform = 'Standard'
sc.render.resolution_percentage = 50
sc.render.filepath = str(RENDER / f"{nombre}.png")
bpy.ops.render.render(write_still=True)
