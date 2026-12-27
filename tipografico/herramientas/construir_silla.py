"""Silla de escritura de husillos: geometría GUÍA (no se dibuja en el juego).

Uso (reproducible):
  blender --background --python-exit-code 1 --python tipografico/herramientas/construir_silla.py

Salidas:
  tipografico/herramientas/fuente_blender/silla.blend      fuente editable (curvas con radio por punto)
  tipografico/proyecto/assets/silla/silla_guia.glb         malla guía con UV (invisible en Godot; referencia/depuración)
  tipografico/proyecto/assets/silla/silla_guia.json        piezas muestreadas cada 8 mm en coordenadas Godot
  tipografico/evidencias/capturas/blender_*.png            vistas de comprobación (Workbench)

Coordenadas: Blender Z arriba, frente de la silla hacia -Y.  Godot: (x, z, -y), frente hacia +Z.
Medidas en metros, proporciones de una silla de escritorio real (asiento a 45 cm, respaldo a 93 cm).
"""
import bpy, bmesh, json, math, os
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
TIPO = os.path.dirname(AQUI)
SALIDA_BLEND = os.path.join(AQUI, "fuente_blender", "silla.blend")
SALIDA_GLB = os.path.join(TIPO, "proyecto", "assets", "silla", "silla_guia.glb")
SALIDA_JSON = os.path.join(TIPO, "proyecto", "assets", "silla", "silla_guia.json")
SALIDA_VISTAS = os.path.join(TIPO, "evidencias", "capturas")
PASO = 0.008


def catmull(pts, paso):
    """Catmull-Rom centrípeta por los puntos de control, remuestreada a longitud de arco constante."""
    P = [Vector(p) for p in pts]
    if len(P) == 2:
        denso = [P[0].lerp(P[1], t / 200) for t in range(201)]
    else:
        ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
        denso = []
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            def tj(ti, a, b):
                return ti + max((b - a).length, 1e-6) ** 0.5
            t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
            for k in range(60):
                t = t1 + (t2 - t1) * k / 60
                a1 = p0 * ((t1 - t) / (t1 - t0)) + p1 * ((t - t0) / (t1 - t0))
                a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
                a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
                b1 = a1 * ((t2 - t) / (t2 - t0)) + a2 * ((t - t0) / (t2 - t0))
                b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
                denso.append(b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1)))
        denso.append(P[-1])
    # longitud de arco
    L = [0.0]
    for a, b in zip(denso, denso[1:]):
        L.append(L[-1] + (b - a).length)
    total = L[-1]
    n = max(2, int(round(total / paso)) + 1)
    out, j = [], 0
    for k in range(n):
        s = total * k / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        f = (s - L[j]) / max(L[j + 1] - L[j], 1e-9)
        out.append(denso[j].lerp(denso[j + 1], f))
    return out, total


# ---------------------------------------------------------------- definición de piezas
PIEZAS = []


def pieza(nombre, comp, ctrl, r0, r1=None, libres=(False, False), perfil=None):
    PIEZAS.append(dict(nombre=nombre, componente=comp, ctrl=ctrl, r0=r0, r1=r0 if r1 is None else r1,
                       libres=list(libres), perfil=perfil))


ALTO_ASIENTO = 0.445
for lado, sx in (("izq", -1), ("der", 1)):
    # patas delanteras: ligeramente abiertas y algo más finas en el pie (torneado suave)
    pieza(f"pata_delantera_{lado}", "patas",
          [(sx * 0.218, -0.207, 0.0), (sx * 0.211, -0.197, 0.22), (sx * 0.205, -0.19, ALTO_ASIENTO)],
          0.0115, 0.0155, libres=(True, False))
    # pata trasera que continúa en poste del respaldo, curvándose hacia atrás
    pieza(f"poste_trasero_{lado}", "respaldo",
          [(sx * 0.197, 0.238, 0.0), (sx * 0.192, 0.214, 0.24), (sx * 0.19, 0.2, ALTO_ASIENTO),
           (sx * 0.186, 0.214, 0.66), (sx * 0.18, 0.262, 0.9)],
          0.0125, 0.0135, libres=(True, True))
    # travesaño lateral bajo
    pieza(f"travesano_lateral_{lado}", "travesaño",
          [(sx * 0.214, -0.201, 0.15), (sx * 0.204, 0.012, 0.158), (sx * 0.195, 0.226, 0.15)], 0.0085)
    # bastidor lateral del asiento
    pieza(f"bastidor_lateral_{lado}", "asiento",
          [(sx * 0.205, -0.19, 0.43), (sx * 0.199, 0.005, 0.432), (sx * 0.19, 0.2, 0.43)], 0.0125)

# copete curvo (sobresale un poco de los postes, arqueado hacia arriba y hacia atrás)
COPETE = [(-0.208, 0.255, 0.902), (-0.17, 0.268, 0.912), (-0.09, 0.284, 0.928), (0.0, 0.29, 0.933),
          (0.09, 0.284, 0.928), (0.17, 0.268, 0.912), (0.208, 0.255, 0.902)]
pieza("copete", "respaldo", COPETE, 0.0165, libres=(True, True), perfil="plano")


def y_copete(x):
    return 0.29 - 0.86 * x * x


def z_copete(x):
    return 0.933 - 0.75 * x * x


# husillos del respaldo: del bastidor trasero al copete, siguiendo la curva del respaldo
for i, x in enumerate((-0.118, -0.059, 0.0, 0.059, 0.118)):
    pieza(f"husillo_{i}", "respaldo",
          [(x, 0.2, 0.442), (x * 0.99, 0.207, 0.56), (x * 0.985, 0.226, 0.72), (x * 0.98, y_copete(x) - 0.004, z_copete(x) - 0.012)],
          0.0068, 0.006)

pieza("bastidor_delantero", "asiento", [(-0.205, -0.19, 0.43), (0.0, -0.196, 0.428), (0.205, -0.19, 0.43)], 0.0135)
pieza("bastidor_trasero", "asiento", [(-0.19, 0.2, 0.43), (0.19, 0.2, 0.43)], 0.0125)
pieza("travesano_central", "travesaño", [(-0.204, 0.012, 0.158), (0.0, 0.01, 0.162), (0.204, 0.012, 0.158)], 0.008)
pieza("travesano_delantero", "travesaño", [(-0.209, -0.195, 0.26), (0.0, -0.199, 0.262), (0.209, -0.195, 0.26)], 0.0078)

# asiento: superficie ligeramente cóncava (trenzado de palabras en Godot)
ASIENTO = dict(esquinas=[(-0.205, -0.19), (0.205, -0.19), (0.19, 0.2), (-0.19, 0.2)], altura=ALTO_ASIENTO,
               concavidad=0.012, redondeo_frontal=0.018)


def a_godot(v):
    return [round(v[0], 5), round(v[2], 5), round(-v[1], 5)]


# ---------------------------------------------------------------- escena Blender
bpy.ops.wm.read_factory_settings(use_empty=True)
col = bpy.data.collections.new("SillaGuia")
bpy.context.scene.collection.children.link(col)

datos = {"version": 1, "unidades": "metros", "sistema": "godot (x, y arriba, z hacia el frente)",
         "paso_muestreo": PASO, "piezas": [], "asiento": None, "colision": None}

for p in PIEZAS:
    pts, L = catmull(p["ctrl"], PASO)
    n = len(pts)
    radios = [p["r0"] + (p["r1"] - p["r0"]) * k / max(n - 1, 1) for k in range(n)]
    # curva Blender editable con radio por punto
    cu = bpy.data.curves.new(p["nombre"], "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(n - 1)
    for k, (v, r) in enumerate(zip(pts, radios)):
        sp.points[k].co = (v.x, v.y, v.z, 1.0)
        sp.points[k].radius = r
    ob = bpy.data.objects.new(p["nombre"], cu)
    ob["componente"] = p["componente"]
    col.objects.link(ob)
    datos["piezas"].append({
        "nombre": p["nombre"], "componente": p["componente"], "longitud": round(L, 4),
        "extremos_libres": p["libres"], "perfil": p["perfil"] or "redondo",
        "puntos": [a_godot(v) for v in pts], "radios": [round(r, 5) for r in radios]})

# asiento como malla guía (rejilla cóncava con UV)
bm = bmesh.new()
E = [Vector((x, y, 0)) for x, y in ASIENTO["esquinas"]]
N = 16
verts = {}
for i in range(N + 1):
    for j in range(N + 1):
        u, v = i / N, j / N
        p = (E[0] * (1 - u) + E[1] * u) * (1 - v) + (E[3] * (1 - u) + E[2] * u) * v
        z = ASIENTO["altura"] - ASIENTO["concavidad"] * math.sin(math.pi * u) * math.sin(math.pi * v)
        verts[i, j] = bm.verts.new((p.x, p.y, z))
uvl = bm.loops.layers.uv.new("UVMap")
for i in range(N):
    for j in range(N):
        f = bm.faces.new((verts[i, j], verts[i + 1, j], verts[i + 1, j + 1], verts[i, j + 1]))
        for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            lp[uvl].uv = (a / N, b / N)
me = bpy.data.meshes.new("asiento")
bm.to_mesh(me)
bm.free()
ob = bpy.data.objects.new("asiento", me)
ob["componente"] = "asiento"
col.objects.link(ob)
datos["asiento"] = {"esquinas": [a_godot((x, y, ASIENTO["altura"])) for x, y in ASIENTO["esquinas"]],
                    "altura": ASIENTO["altura"], "concavidad": ASIENTO["concavidad"],
                    "redondeo_frontal": ASIENTO["redondeo_frontal"]}

# colisión simple (caja que envuelve la silla), separada del arte
xs = [v[0] for p in datos["piezas"] for v in p["puntos"]]
ys = [v[1] for p in datos["piezas"] for v in p["puntos"]]
zs = [v[2] for p in datos["piezas"] for v in p["puntos"]]
datos["colision"] = {"centro": [round((min(xs) + max(xs)) / 2, 4), round(max(ys) / 2, 4), round((min(zs) + max(zs)) / 2, 4)],
                     "tamano": [round(max(xs) - min(xs) + 0.04, 4), round(max(ys), 4), round(max(zs) - min(zs) + 0.04, 4)]}

os.makedirs(os.path.dirname(SALIDA_BLEND), exist_ok=True)
os.makedirs(os.path.dirname(SALIDA_GLB), exist_ok=True)
os.makedirs(SALIDA_VISTAS, exist_ok=True)
with open(SALIDA_JSON, "w", encoding="utf-8") as f:
    json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
bpy.ops.wm.save_as_mainfile(filepath=SALIDA_BLEND)

# GLB guía: copias convertidas a malla (con UV del bisel)
bpy.ops.object.select_all(action="DESELECT")
for ob in list(col.objects):
    ob.select_set(True)
bpy.context.view_layer.objects.active = col.objects[0]
bpy.ops.export_scene.gltf(filepath=SALIDA_GLB, export_format="GLB", use_selection=True,
                          export_apply=True, export_texcoords=True, export_normals=True,
                          export_materials="NONE", export_yup=True)

# vistas de comprobación Workbench
esc = bpy.context.scene
esc.render.engine = "BLENDER_WORKBENCH"
esc.render.resolution_x, esc.render.resolution_y = 640, 640
esc.display.shading.light = "STUDIO"
esc.display.shading.color_type = "SINGLE"
esc.display.shading.single_color = (0.55, 0.4, 0.28)
esc.world = bpy.data.worlds.new("w")
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
esc.collection.objects.link(cam)
esc.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.15
for nombre, pos, rot in (("frontal", (0, -3, 0.47), (90, 0, 0)), ("lateral", (3, 0, 0.47), (90, 0, 90)),
                         ("trasera", (0, 3, 0.47), (90, 0, 180)), ("tres_cuartos", (2.2, -2.2, 1.4), (68, 0, 45))):
    cam.location = pos
    cam.rotation_euler = [math.radians(a) for a in rot]
    cam.data.type = "PERSP" if nombre == "tres_cuartos" else "ORTHO"
    cam.data.lens = 85
    if nombre == "tres_cuartos":
        d = Vector((0, 0, 0.47)) - cam.location
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    esc.render.filepath = os.path.join(SALIDA_VISTAS, f"blender_guia_{nombre}.png")
    bpy.ops.render.render(write_still=True)

print("SILLA_OK piezas=%d puntos=%d" % (len(datos["piezas"]), sum(len(p["puntos"]) for p in datos["piezas"])))
