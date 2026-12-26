"""Fase (d): animaciones de Inciso + exportación GLB.
Uso:  blender -b inciso_character.blend -P anim_inciso.py
Clips (30 fps): idle (respiración, micromovimientos), work (cuchilla sobre la caja de tipos),
greet (saludo con la mano izquierda), point (señala la estación), explain (índice alzado, hoja 15),
y 'talk' se hace procedural en la web (mandíbula). lookAt también es procedural (cabeza/cuello).
Gestos inspirados en las hojas de poses originales (02_ilustraciones_originales_png/04, 15) y el tráiler.
"""
import bpy, math, sys, os
from mathutils import Vector, Matrix, Quaternion, Euler
sys.path.insert(0, os.path.dirname(__file__))
from comun import ESCENA, ROOT

rig = bpy.data.objects["RIG_inciso"]
sc = bpy.context.scene
sc.render.fps = 30
for pb in rig.pose.bones:
    pb.rotation_mode = 'QUATERNION'
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')

REST_DIR = {}
for b in rig.data.bones:
    REST_DIR[b.name] = (b.tail_local - b.head_local).normalized()
DEDOS = ["indice", "medio", "anular", "menique"]


def upd():
    bpy.context.view_layer.update()


def reset():
    for pb in rig.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    upd()


def euler(nombre, x=0, y=0, z=0):
    """Rotación local (grados) sobre la pose actual del hueso (columna/cabeza)."""
    pb = rig.pose.bones[nombre]
    pb.rotation_quaternion = Euler((math.radians(x), math.radians(y), math.radians(z))).to_quaternion()
    upd()


def apuntar(nombre, d, giro=0.0):
    """Orienta el hueso (espacio armadura = mundo) hacia la dirección d conservando su cabeza."""
    pb = rig.pose.bones[nombre]
    d = Vector(d).normalized()
    cur = pb.matrix.to_3x3()
    yv = cur.col[1].normalized()
    q = yv.rotation_difference(d)
    M = q.to_matrix() @ cur
    if giro:
        M = Matrix.Rotation(math.radians(giro), 3, d) @ M
    M4 = M.to_4x4(); M4.translation = pb.head
    pb.matrix = M4
    upd()


def mano_frame(lado):
    """Ejes actuales de la mano: abajo (dirección del hueso) y 'c' (lado de la palma)."""
    s = "R" if lado < 0 else "L"
    pb = rig.pose.bones[f"hand.{s}"]; b = rig.data.bones[f"hand.{s}"]
    delta = pb.matrix.to_3x3() @ b.matrix_local.to_3x3().inverted()
    c_rest = Vector((-lado * 0.69, 0.72, 0)).normalized()
    a_rest = Vector((lado * 0.72, 0.69, 0)).normalized()
    return (pb.matrix.to_3x3().col[1].normalized(), (delta @ c_rest).normalized(), (delta @ a_rest).normalized())


def dedos(lado, curl=(25, 25, 25, 25), indice_recto=False, pulgar=20):
    s = "R" if lado < 0 else "L"
    down, c, a = mano_frame(lado)
    for i, dn in enumerate(DEDOS):
        base = curl[i] if not (indice_recto and dn == "indice") else 0
        for k in range(3):
            ang = math.radians(base * (k + 1) * 0.8 + (4 if base else 0))
            d = (down * math.cos(ang) + c * math.sin(ang)).normalized()
            apuntar(f"{dn}{k + 1}.{s}", d)
    for k in range(2):
        ang = math.radians(pulgar * (k + 1))
        d = (down * 0.6 - a * 0.5 - c * 0.3).normalized()
        d = (d * math.cos(ang) + c * math.sin(ang)).normalized()
        apuntar(f"pulgar{k + 1}.{s}", d)


def brazo(lado, sup, ant, mano=None, giro_mano=0.0):
    s = "R" if lado < 0 else "L"
    apuntar(f"upper_arm.{s}", sup)
    apuntar(f"forearm.{s}", ant)
    apuntar(f"hand.{s}", mano or ant, giro_mano)


def brazo_reposo(lado, dx=0.0, dz=0.0):
    s = "R" if lado < 0 else "L"
    sup = REST_DIR[f"upper_arm.{s}"] + Vector((lado * dx, 0, dz))
    ant = REST_DIR[f"forearm.{s}"] + Vector((lado * dx * 0.5, 0, 0))
    brazo(lado, sup, ant, REST_DIR[f"hand.{s}"])


def clave(f):
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=f)
        if pb.name in ("hips", "root"):
            pb.keyframe_insert("location", frame=f)


def nueva_accion(nombre):
    act = bpy.data.actions.new(nombre)
    rig.animation_data_create()
    rig.animation_data.action = act
    return act


def columna(inclina=0, cuello=0, cabeza=0, giro_cab=0, lateral=0, respira=0.0):
    euler("spine", inclina * 0.5 + respira, 0, lateral * 0.5)
    euler("chest", inclina * 0.5 - respira * 0.6, 0, lateral * 0.5)
    euler("neck", cuello, giro_cab * 0.4, 0)
    euler("head", cabeza, giro_cab * 0.6, -lateral * 0.6)


# ------------------------------------------------------------------ clips
def idle():
    act = nueva_accion("idle")
    for f, r, g, dz in [(1, 0.0, 0, 0.0), (31, 2.2, 4, 0.01), (61, 0.0, -2, 0.0), (91, 2.0, -6, 0.012), (121, 0.0, 0, 0.0)]:
        reset()
        rig.pose.bones["hips"].location = (0, 0, 0.0012 * (r / 2.2))
        columna(inclina=4, cuello=-6, cabeza=6 + r * 0.6, giro_cab=g, lateral=0.8 * math.sin(f / 20), respira=r)
        brazo_reposo(-1, 0.02 * r / 2.2, dz); brazo_reposo(1, 0.025 * r / 2.2, dz)
        dedos(-1, (40, 45, 48, 50)); dedos(1, (25 + r * 4, 30, 34, 38))
        clave(f)
    return act


def work():
    act = nueva_accion("work")
    claves = [(1, 0), (13, 1), (19, 2), (37, 0), (49, 1), (55, 2), (73, 0)]
    for f, fase in claves:
        reset()
        columna(inclina=22, cuello=6, cabeza=16 + (4 if fase == 2 else 0), giro_cab=-8, lateral=-2)
        # derecha con cuchilla: arriba (1) → golpe (2)
        if fase == 0:
            brazo(-1, (-0.35, -0.55, -0.76), (-0.1, -0.8, -0.59), (-0.05, -0.7, -0.71))
        elif fase == 1:
            brazo(-1, (-0.4, -0.65, -0.55), (-0.15, -0.6, 0.2), (-0.1, -0.85, -0.2))
        else:
            brazo(-1, (-0.3, -0.5, -0.81), (-0.05, -0.5, -0.86), (0.0, -0.35, -0.94))
        dedos(-1, (70, 75, 78, 80), pulgar=45)
        # izquierda sujeta el manuscrito/tipos y recoloca
        brazo(1, (0.3, -0.5, -0.81), (0.05, -0.75, -0.66), (0.0, -0.6, -0.8), 10 * math.sin(f / 6))
        dedos(1, (20 + 15 * math.sin(f / 4), 25, 30, 35))
        clave(f)
    return act


def greet():
    act = nueva_accion("greet")
    claves = [(1, "ini"), (12, "arriba"), (20, "a"), (28, "b"), (36, "a"), (44, "b"), (52, "a"), (64, "baja"), (76, "fin")]
    for f, est in claves:
        reset()
        if est in ("ini", "fin"):
            columna(inclina=4, cuello=-6, cabeza=6); brazo_reposo(-1); brazo_reposo(1)
            dedos(-1, (40, 45, 48, 50)); dedos(1, (25, 30, 34, 38))
        else:
            columna(inclina=-2, cuello=-10, cabeza=-6, lateral=-3)
            brazo_reposo(-1, 0.03)
            dedos(-1, (60, 62, 65, 68), pulgar=40)
            if est == "baja":
                brazo(1, (0.6, -0.3, -0.2), (0.4, -0.5, 0.3)); dedos(1, (20, 22, 25, 28))
            else:
                ant = {"arriba": (0.2, -0.3, 0.93), "a": (0.45, -0.25, 0.86), "b": (-0.05, -0.3, 0.95)}[est]
                brazo(1, (0.7, -0.35, 0.25), ant, ant, 0)
                dedos(1, (5, 5, 8, 10), pulgar=5)
        clave(f)
    return act


def point():
    act = nueva_accion("point")
    for f, est in [(1, 0), (14, 1), (60, 2)]:
        reset()
        if est == 0:
            columna(inclina=4, cuello=-6, cabeza=6); brazo_reposo(-1); brazo_reposo(1)
            dedos(-1, (40, 45, 48, 50)); dedos(1, (25, 30, 34, 38))
        else:
            k = 1 if est == 1 else 1.04
            columna(inclina=10, cuello=-4, cabeza=0, giro_cab=-22 * k, lateral=2)
            d = Vector((0.55, -0.82, 0.12 * k))
            brazo(1, d + Vector((0, 0, -0.1)), d, d)
            dedos(1, (0, 85, 90, 95), indice_recto=True, pulgar=55)
            brazo(-1, (-0.45, -0.4, -0.8), (-0.3, -0.75, -0.3))   # cuchilla delante, a medio gesto
            dedos(-1, (70, 75, 78, 80), pulgar=45)
        clave(f)
    return act


def explain():
    act = nueva_accion("explain")
    for f, t in [(1, 0), (23, 1), (46, 0), (68, 1), (91, 0)]:
        reset()
        columna(inclina=2, cuello=-8, cabeza=-4 + 3 * t, giro_cab=6 * t - 3, lateral=2 * t)
        brazo(1, (0.6, -0.35, -0.3), (0.12, -0.4, 0.9 + 0.05 * t), (0.08, -0.3, 0.95))       # índice alzado
        dedos(1, (0, 80, 85, 90), indice_recto=True, pulgar=50)
        brazo(-1, (-0.55, -0.55, -0.6 + 0.1 * t), (-0.6, -0.75, 0.0 + 0.12 * t))           # mano abierta
        dedos(-1, (15, 18, 22, 25), pulgar=10)
        clave(f)
    return act


def exportar(acciones):
    rig.animation_data.action = None
    for act in acciones:
        tr = rig.animation_data.nla_tracks.new(); tr.name = act.name
        st = tr.strips.new(act.name, int(act.frame_range[0]), act)
        tr.mute = True
    bpy.ops.object.mode_set(mode='OBJECT')
    reset()
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in bpy.data.objects:
        if o.name.startswith("INC_") or o.name == "RIG_inciso":
            o.select_set(True)
    out = ROOT / "web" / "assets" / "inciso.glb"
    bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True,
                              export_animations=True, export_animation_mode='NLA_TRACKS',
                              export_force_sampling=True, export_frame_step=1,
                              export_skins=True, export_def_bones=False, export_extras=True,
                              export_image_format='JPEG', export_yup=True, export_apply=False)
    print("[anim] exportado", out, flush=True)


acts = [idle(), work(), greet(), point(), explain()]
for a in acts:
    a.use_fake_user = True
print("[anim] acciones:", [(a.name, tuple(a.frame_range)) for a in acts], flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ESCENA / "inciso_character_anim.blend"))
exportar(acts)
