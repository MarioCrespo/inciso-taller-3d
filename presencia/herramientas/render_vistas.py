# -*- coding: utf-8 -*-
"""Renders de comprobacion (NO son capturas de juego): frontal, lateral, cenital, suelo
y criaturas. Uso: blender --background --python-exit-code 1 --python herramientas/render_vistas.py"""
import math, os, bpy
from mathutils import Vector
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(RAIZ, "pruebas", "vistas_blender")
os.makedirs(OUT, exist_ok=True)

def preparar(sc):
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_shadows = True
    sh.show_cavity = True; sh.cavity_type = 'BOTH'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.image_settings.file_format = 'PNG'
    for o in sc.objects:
        if o.name.endswith("-colonly"):
            o.hide_render = True

def cam(sc, nombre, pos, mirar, lente=24, orto=None):
    c = bpy.data.cameras.new(nombre); c.lens = lente
    if orto: c.type = 'ORTHO'; c.ortho_scale = orto
    c.clip_start = 0.02
    o = bpy.data.objects.new(nombre, c); sc.collection.objects.link(o)
    o.location = pos
    d = Vector(mirar) - Vector(pos)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = o
    return o

def render(sc, nombre):
    sc.render.filepath = os.path.join(OUT, nombre + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", sc.render.filepath)

bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "modelos", "laboratorio.blend"))
sc = bpy.context.scene; preparar(sc)
techo = bpy.data.objects.get("Lab_techo")
cam(sc, "frontal", (0, 0.75, 1.7), (0, 1.95, 0.9), 22); render(sc, "01_frontal_banco")
cam(sc, "lateral_e", (-0.6, 0.6, 1.5), (2.2, 0.5, 0.9), 20); render(sc, "02_lateral_prensa")
cam(sc, "detras", (0.3, 0.6, 1.6), (-1.6, -2.4, 0.8), 20); render(sc, "03_detras_tubos_cajonera")
cam(sc, "techo", (0.2, 0.9, 1.6), (-0.55, 0.25, 2.4), 20); render(sc, "04_techo_capullo_tubo")
cam(sc, "oeste", (1.0, 0.3, 1.6), (-2.8, 0.4, 1.0), 22); render(sc, "05_oeste_cajonera")
if techo: techo.hide_render = True
for o in sc.objects:
    if o.name == "Lab_pared": o.hide_render = True
cam(sc, "cenital", (0, 0, 12), (0, 0.001, 0), 50, orto=6.6); render(sc, "06_planta_cenital")
cam(sc, "suelo", (0.5, -0.5, 0.4), (1.6, 0.6, 0.05), 20); render(sc, "07_suelo_ranura_prensa")
for n in ("libro_abierto", "capullo", "patas", "cola"):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "modelos", n + ".blend"))
    sc = bpy.context.scene; preparar(sc)
    if n == "patas": sc.frame_set(8)
    if n == "cola": sc.frame_set(6)
    objs = [o for o in sc.objects if o.type == 'MESH']
    mn = Vector((min(min((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for o in objs) for i in range(3)))
    mx = Vector((max(max((o.matrix_world @ Vector(c))[i] for c in o.bound_box) for o in objs) for i in range(3)))
    ctr = (mn + mx) / 2; r = (mx - mn).length
    cam(sc, n, ctr + Vector((r * 0.9, -r * 1.1, r * 0.7)), ctr, 50)
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    render(sc, "criatura_" + n)
print("VISTAS_OK")
