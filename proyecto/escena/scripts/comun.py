"""Utilidades comunes para los scripts bpy del taller de Inciso (Blender 5.x, CLI)."""
import bpy, bmesh, math
from mathutils import Vector, Matrix, Euler
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # trabajo/
ESCENA = ROOT / "escena"
TEX = ESCENA / "texturas"
RENDER = ESCENA / "render"
REF = ROOT.parent / "referencias"

# Cámara original: estimada a partir del canon (1672x941). Horizontal (sin cabeceo),
# objetivo 35 mm sobre sensor de 36 mm. Hipótesis documentada en DECISIONES.md.
CAM_LOC = (0.0, 0.0, 1.35)
CAM_LENS = 35.0
CAM_SENSOR = 36.0
RES = (1672, 941)


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


def coleccion(nombre, padre=None):
    c = bpy.data.collections.get(nombre) or bpy.data.collections.new(nombre)
    if c.name not in (padre or bpy.context.scene.collection).children:
        (padre or bpy.context.scene.collection).children.link(c)
    return c


def link(ob, col):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    col.objects.link(ob)
    return ob


def mesh_obj(nombre, bm, col):
    me = bpy.data.meshes.new(nombre)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    return ob


def caja(nombre, col, centro, tam, rotz=0.0, bevel=0.0, segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * tam[0], v.co.y * tam[1], v.co.z * tam[2]))
    ob = mesh_obj(nombre, bm, col)
    ob.location = centro
    ob.rotation_euler = (0, 0, rotz)
    if bevel > 0:
        m = ob.modifiers.new("bevel", 'BEVEL'); m.width = bevel; m.segments = segs
        m.limit_method = 'ANGLE'
    return ob


def cilindro(nombre, col, centro, r, h, rot=(0, 0, 0), verts=32, r2=None, cap=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=verts,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_obj(nombre, bm, col)
    ob.location = centro; ob.rotation_euler = rot
    return ob


def torno(nombre, col, perfil, centro, verts=48, rot=(0, 0, 0)):
    """Sólido de revolución a partir de un perfil [(r, z), ...] (eje Z)."""
    bm = bmesh.new()
    rings = []
    for i in range(verts):
        a = 2 * math.pi * i / verts
        rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for r, z in perfil])
    for i in range(verts):
        A, B = rings[i], rings[(i + 1) % verts]
        for j in range(len(perfil) - 1):
            bm.faces.new((A[j], B[j], B[j + 1], A[j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_obj(nombre, bm, col)
    ob.location = centro; ob.rotation_euler = rot
    return ob


def tubo_curva(nombre, col, puntos, radio, res=12, cerrado=False):
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radio; cu.bevel_resolution = max(2, res // 4)
    cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(puntos) - 1)
    for p, co in zip(sp.points, puntos):
        p.co = (co[0], co[1], co[2], 1)
    sp.use_cyclic_u = cerrado
    ob = bpy.data.objects.new(nombre, cu); col.objects.link(ob)
    return ob


def bezier(nombre, col, puntos, radio, res=12):
    cu = bpy.data.curves.new(nombre, 'CURVE')
    cu.dimensions = '3D'; cu.bevel_depth = radio; cu.bevel_resolution = 3
    cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(puntos) - 1)
    for p, co in zip(sp.bezier_points, puntos):
        p.co = co; p.handle_left_type = p.handle_right_type = 'AUTO'
    ob = bpy.data.objects.new(nombre, cu); col.objects.link(ob)
    return ob


def camara_original(col=None):
    cam = bpy.data.cameras.new("CamOriginal")
    cam.lens = CAM_LENS; cam.sensor_width = CAM_SENSOR; cam.sensor_fit = 'HORIZONTAL'
    cam.clip_start = 0.02; cam.clip_end = 60
    ob = bpy.data.objects.new("CamOriginal", cam)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.location = CAM_LOC
    ob.rotation_euler = (math.radians(90), 0, 0)  # mira hacia +Y, horizontal
    bpy.context.scene.camera = ob
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = RES
    return ob


def aplicar_todo(ob):
    """Convierte curvas/modificadores a malla final."""
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    if ob.type == 'CURVE':
        bpy.ops.object.convert(target='MESH')
    else:
        for m in list(ob.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    return bpy.context.view_layer.objects.active
