"""Habitación IDÉNTICA al boceto 03: volúmenes 3D anclados a los píxeles del dibujo + tinta del propio boceto.

El boceto no es una perspectiva coherente (ver boceto03/camara_03.json): cada objeto se ancla a sus propios
píxeles desde la cámara del boceto. Mundo = el de la calibración escalado por s alrededor del origen (suelo bajo
la mujer) para que la mujer mida 1,70 m (s no cambia la imagen: escalar alrededor del suelo con la cámara también
escalada conserva la proyección).

Salidas:
  proyecto/assets/bocetos/03.png                  boceto (desde referencias/03-mujer-habitacion.webp)
  proyecto/assets/bocetos/03_profundidad.png      profundidad de vista desde la cámara del boceto, 16 bits en R,G
  proyecto/assets/habitacion_boceto/volumenes.glb volúmenes (receptores de la tinta proyectada)
  proyecto/assets/habitacion_boceto/guia.json     cámara del boceto, colisiones, inicio
  herramientas/fuente_blender/habitacion_boceto.blend

Uso: blender --background --python-exit-code 1 --python herramientas/construir_habitacion_boceto.py
"""
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from boceto3d import CamaraBoceto

RAIZ = os.path.dirname(AQUI)
DATOS = os.path.join(AQUI, "boceto03")
SALIDA = os.path.join(RAIZ, "proyecto", "assets", "habitacion_boceto")
BOC = os.path.join(RAIZ, "proyecto", "assets", "bocetos")
W, H = 1672, 941


def cargar(n):
    return json.load(open(os.path.join(DATOS, n), encoding="utf-8"))


CAM = cargar("camara_03.json")
OBJ = cargar("calco_objetos_03.json")["objetos"]
CAB = cargar("calco_cabeza.json")
PELO = cargar("calco_pelo.json")
TOR = cargar("calco_torso.json")
FAL = cargar("calco_falda.json")

ALTURA_CAMARA = 0.58
S = ALTURA_CAMARA / CAM["posicion"][1]
C = np.array(CAM["posicion"]) * S
YAW = math.radians(CAM["yaw_grados"])
ADELANTE = np.array([-math.sin(YAW), 0.0, -math.cos(YAW)])
FOCAL = CAM["focal_px"]
FOV = math.degrees(2 * math.atan((H / 2) / FOCAL))
SHIFT = (CAM["centro_optico_px"][1] - H / 2) / H
cam = CamaraBoceto(C, C + ADELANTE, FOV, W, H, shift_y=SHIFT)

TRIS = []          # (nombre, [v0, v1, v2]) en coordenadas Godot
COLISIONES = []    # cajas {centro, tam, yaw}


def P(o):
    return [float(o[0]) * S, float(o[1]) * S, float(o[2]) * S]


# ------------------------------------------------------------------ geometría
def rayo(u, v):
    return cam.rayo(u, v)


def en_suelo(u, v, y=0.0):
    o, d = rayo(u, v)
    t = (y - o[1]) / d[1]
    return o + d * t


def plano_frontal(punto):
    n = np.array(C) - np.array(punto); n[1] = 0.0
    return np.array(punto, dtype=float), n / np.linalg.norm(n)


def sobre(u, v, punto, normal):
    return cam.sobre_plano(u, v, punto, normal)


def quad(nombre, a, b, c, d):
    TRIS.append((nombre, [a, b, c])); TRIS.append((nombre, [a, c, d]))


def caja(nombre, centro, tam, yaw=0.0, colision=True):
    cx, cy, cz = centro; sx, sy, sz = [t / 2 for t in tam]
    cs, sn = math.cos(yaw), math.sin(yaw)
    def pt(x, y, z):
        return np.array([cx + x * cs + z * sn, cy + y, cz - x * sn + z * cs])
    v = [pt(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    for f in caras:
        quad(nombre, *[v[i] for i in f])
    if colision:
        COLISIONES.append({"centro": [round(float(c), 3) for c in centro], "tam": [round(float(t), 3) for t in tam],
                           "yaw": round(yaw, 4), "nombre": nombre})


def tubo(nombre, a, b, r, lados=8):
    a = np.array(a, float); b = np.array(b, float)
    eje = b - a; L = np.linalg.norm(eje); eje /= L
    t = np.cross(eje, [0, 1, 0]) if abs(eje[1]) < 0.9 else np.cross(eje, [1, 0, 0])
    t /= np.linalg.norm(t); bb = np.cross(eje, t)
    anillo = lambda c: [c + (t * math.cos(2 * math.pi * k / lados) + bb * math.sin(2 * math.pi * k / lados)) * r for k in range(lados)]
    A, B = anillo(a), anillo(b)
    for k in range(lados):
        quad(nombre, A[k], A[(k + 1) % lados], B[(k + 1) % lados], B[k])


def rellenar(poligono, w=W, h=H):
    """Máscara de un polígono (píxeles del boceto), regla par-impar por filas."""
    m = np.zeros((h, w), bool)
    pts = np.array(poligono, float)
    x0, y0 = pts.min(0); x1, y1 = pts.max(0)
    xs = np.arange(max(0, int(x0)), min(w, int(x1) + 2)) + 0.5
    for y in range(max(0, int(y0)), min(h, int(y1) + 2)):
        yc = y + 0.5
        dentro = np.zeros(len(xs), bool)
        a = pts; b = np.roll(pts, -1, axis=0)
        cruza = ((a[:, 1] <= yc) & (b[:, 1] > yc)) | ((b[:, 1] <= yc) & (a[:, 1] > yc))
        for (xa, ya), (xb, yb) in zip(a[cruza], b[cruza]):
            xc = xa + (yc - ya) * (xb - xa) / (yb - ya)
            dentro ^= xs < xc
        m[y, xs.astype(int)[dentro]] = True
    return m


def envolvente(puntos):
    """Envolvente convexa (Andrew) de una lista de puntos 2D."""
    p = sorted(set((float(x), float(y)) for x, y in puntos))
    if len(p) < 3:
        return p
    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    inf, sup = [], []
    for q in p:
        while len(inf) >= 2 and cr(inf[-2], inf[-1], q) <= 0:
            inf.pop()
        inf.append(q)
    for q in reversed(p):
        while len(sup) >= 2 and cr(sup[-2], sup[-1], q) <= 0:
            sup.pop()
        sup.append(q)
    return inf[:-1] + sup[:-1]


def todos_los_puntos(d):
    out = []
    if isinstance(d, dict):
        for v in d.values():
            out += todos_los_puntos(v)
    elif isinstance(d, list):
        if len(d) >= 2 and all(isinstance(c, (int, float)) for c in d[:2]) and len(d) <= 3:
            out.append(d[:2])
        else:
            for v in d:
                out += todos_los_puntos(v)
    return out


# ------------------------------------------------------------------ mujer: volumen desde su silueta del boceto
def mascara_mujer():
    m = rellenar(PELO["envolvente"])
    m |= rellenar(envolvente(todos_los_puntos(CAB["trazos"])))
    m |= rellenar(envolvente(todos_los_puntos(TOR["trazos"])))
    t = FAL["trazos"]
    falda = t["falda_contorno_izq"] + t["falda_bajo"] + list(reversed(t["falda_contorno_der"]))
    m |= rellenar(falda)
    for lado in ("pierna_izq", "pierna_der"):
        m |= rellenar(t[lado]["borde_ext"] + list(reversed(t[lado]["borde_int"])))
    for lado in ("pie_izq", "pie_der"):
        m |= rellenar(t[lado]["contorno"])
    return m


def mujer():
    m = mascara_mujer()
    pies_px = CAM["objetos_3d"]["mujer"]["pies_px"]
    base = en_suelo(pies_px[0], FAL["datos"]["y_planta_pies"])
    p0, n = plano_frontal(base)
    filas = [y for y in range(0, H, 3) if m[y].any()]
    anillos = []
    lados = 20
    for y in filas:
        xs = np.nonzero(m[y])[0]
        xl, xr = xs.min() - 0.5, xs.max() + 1.5
        L = sobre(xl, y + 0.5, p0, n); R = sobre(xr, y + 0.5, p0, n)
        M = (L + R) / 2; a = np.linalg.norm(R - L) / 2
        der = (R - L) / max(np.linalg.norm(R - L), 1e-6)
        pelo = y < 410
        b = max(0.035, a * (0.62 if pelo else 0.5))
        hacia = n
        anillos.append([M + der * math.cos(2 * math.pi * k / lados) * a + hacia * math.sin(2 * math.pi * k / lados) * b
                        for k in range(lados)])
    for A, B in zip(anillos, anillos[1:]):
        for k in range(lados):
            quad("mujer", A[k], A[(k + 1) % lados], B[(k + 1) % lados], B[k])
    # tapas
    for anillo in (anillos[0], anillos[-1]):
        c = sum(anillo) / len(anillo)
        for k in range(lados):
            TRIS.append(("mujer", [c, anillo[k], anillo[(k + 1) % lados]]))
    COLISIONES.append({"centro": [round(float(base[0]), 3), 0.85, round(float(base[2]), 3)], "tam": [0.4, 1.7, 0.35],
                       "yaw": 0.0, "nombre": "mujer"})
    return base


# ------------------------------------------------------------------ objetos
def sala():
    caja("suelo", (0.3, -0.05, -1.0), (8.0, 0.1, 8.0), colision=True)
    caja("techo", (0.3, 2.95, -1.0), (8.0, 0.1, 8.0), colision=False)
    caja("pared_izq", (X_PARED - 0.05, 1.45, -1.0), (0.1, 2.9, 8.0))
    caja("pared_fondo", (0.3, 1.45, Z_FONDO - 0.05), (8.0, 2.9, 0.1))
    caja("pared_der", (2.9, 1.45, -1.0), (0.1, 2.9, 8.0))
    # pared de la puerta (el espectador mira desde el umbral): jambas y dintel en el plano de la puerta
    zp = CAM["objetos_3d"]["puerta"]["plano_Z"] * S
    ji = CAM["objetos_3d"]["puerta"]["jamba_izq_X"] * S; jd = CAM["objetos_3d"]["puerta"]["jamba_der_X"] * S
    caja("pared_puerta_izq", ((X_PARED + ji - 0.08) / 2, 1.45, zp + 0.06), (ji - 0.08 - X_PARED, 2.9, 0.12))
    caja("jamba_izq", (ji - 0.04, 1.1, zp + 0.06), (0.08, 2.2, 0.16))
    caja("dintel", ((ji + jd) / 2, 2.25, zp + 0.06), (jd - ji + 0.16, 0.1, 0.16), colision=False)
    caja("pared_puerta_der", ((jd + 0.4 + 2.9) / 2, 1.45, zp + 0.06), (2.9 - jd - 0.4, 2.9, 0.12))
    caja("sobre_puerta", ((ji + jd) / 2, 2.6, zp + 0.06), (jd - ji + 0.2, 0.6, 0.12), colision=False)
    # hoja de la puerta entreabierta hacia dentro, a la derecha (moldura y pomo del boceto)
    caja("hoja_puerta", (jd + 0.02, 1.02, zp - 0.2), (0.04, 2.04, 0.42), yaw=0.0)
    pomo = P(CAM["objetos_3d"]["puerta"]["pomo_aprox"])
    tubo("pomo", (pomo[0] - 0.0, pomo[1], pomo[2] - 0.06), (pomo[0] - 0.0, pomo[1], pomo[2] - 0.13), 0.03)
    return zp


def escritorio():
    e = CAM["objetos_3d"]["escritorio"]
    esq = [P(p) for p in e["esquinas_tablero"]]
    x0 = min(p[0] for p in esq); x1 = max(p[0] for p in esq)
    z0 = min(p[2] for p in esq); z1 = max(p[2] for p in esq)
    y = esq[0][1]
    caja("escritorio_tablero", ((x0 + x1) / 2, y - 0.02, (z0 + z1) / 2), (x1 - x0, 0.04, z1 - z0))
    caja("escritorio_faldon", ((x0 + x1) / 2, y - 0.1, (z0 + z1) / 2), (x1 - x0 - 0.04, 0.12, z1 - z0 - 0.04), colision=False)
    for p in e["patas"]:
        q = P(p)
        tubo("escritorio_pata", (q[0], 0.0, q[2]), (q[0], y - 0.04, q[2]), 0.025)
    # taza, jarrón y libro sobre el tablero (anclados a sus píxeles en el plano del tablero)
    def sobre_tablero(u, v):
        return sobre(u, v, np.array([0, y, 0.0]), np.array([0, 1.0, 0]))
    t = OBJ["escritorio"]["trazos"]
    for nombre, r, alto in (("taza", 0.04, 0.1), ("jarron", 0.035, 0.18)):
        pts = np.array(t[nombre], float)
        base = sobre_tablero(pts[:, 0].mean(), pts[:, 1].max())
        tubo(nombre, base, base + np.array([0, alto, 0]), r)
    lb = np.array(t["libro_abierto"], float)
    c = sobre_tablero(lb[:, 0].mean(), lb[:, 1].mean())
    caja("libro_abierto", (c[0], y + 0.012, c[2]), (0.22, 0.024, 0.3), colision=False)
    return x0


def estante():
    t = OBJ["estante"]["trazos"]
    pared = X_PARED + 0.01
    def en_pared(u, v):
        return sobre(u, v, np.array([pared, 0, 0.0]), np.array([1.0, 0, 0]))
    a = en_pared(*t["tabla_borde_pared"][0]); b = en_pared(*t["tabla_borde_pared"][-1])
    y = (a[1] + b[1]) / 2
    z0, z1 = sorted([a[2], b[2]])
    caja("estante", (pared + 0.11, y, (z0 + z1) / 2), (0.22, 0.03, z1 - z0), colision=False)
    lt = np.array(t["libro_tapa_sup"], float)
    zc = (en_pared(lt[:, 0].min(), lt[:, 1].mean())[2] + en_pared(lt[:, 0].max(), lt[:, 1].mean())[2]) / 2
    caja("libro_estante", (pared + 0.12, y + 0.05, zc), (0.2, 0.07, 0.3), colision=False)


def silla():
    s = CAM["objetos_3d"]["silla_patas_suelo"]
    patas = {k: P(v) for k, v in s.items() if k != "centro"}
    alto_asiento = 0.45
    for k, q in patas.items():
        tope = alto_asiento if k.startswith("del") else 0.95
        tubo("silla_pata", (q[0], 0.0, q[2]), (q[0], tope, q[2]), 0.018)
    pd = [patas["del_izq"], patas["del_der"], patas["tras_der"], patas["tras_izq"]]
    c = np.mean(pd, axis=0)
    v = np.array(patas["tras_der"]) - np.array(patas["tras_izq"]); yaw = math.atan2(-v[2], v[0])
    ancho = np.linalg.norm(v); fondo = np.linalg.norm(np.array(patas["del_izq"]) - np.array(patas["tras_izq"]))
    caja("silla_asiento", (c[0], alto_asiento, c[2]), (ancho + 0.04, 0.04, fondo + 0.04), yaw=yaw)
    ti, td = np.array(patas["tras_izq"]), np.array(patas["tras_der"])
    tubo("silla_respaldo", (ti[0], 0.92, ti[2]), (td[0], 0.92, td[2]), 0.03)
    for f in (0.25, 0.5, 0.75):
        q = ti + (td - ti) * f
        tubo("silla_barrote", (q[0], alto_asiento, q[2]), (q[0], 0.92, q[2]), 0.012)


def cama():
    cb = CAM["objetos_3d"]["cama"]
    a = np.array(P(cb["pata_cabecero_izq"])); b = np.array(P(cb["pata_pies_izq_px_1440_785"]))
    largo = np.linalg.norm(b - a); eje = (b - a) / largo
    yaw = math.atan2(eje[0], eje[2])
    ancho = 1.0
    lado = np.array([math.cos(yaw), 0, -math.sin(yaw)])
    c = (a + b) / 2 + lado * ancho / 2
    caja("cama_colchon", (c[0], 0.42, c[2]), (ancho, 0.24, largo), yaw=yaw)
    caja("cama_colcha", (c[0], 0.33, c[2]), (ancho + 0.08, 0.36, largo - 0.05), yaw=yaw, colision=False)
    alto = cb["alto_poste_cabecero"] * S
    for p in (a, a + lado * ancho, b, b + lado * ancho):
        tubo("cama_poste", (p[0], 0, p[2]), (p[0], alto, p[2]), 0.02)
    tubo("cama_cabecero", (a[0], alto * 0.9, a[2]), ((a + lado * ancho)[0], alto * 0.9, (a + lado * ancho)[2]), 0.015)
    tubo("cama_pie", (b[0], alto * 0.75, b[2]), ((b + lado * ancho)[0], alto * 0.75, (b + lado * ancho)[2]), 0.015)


def cortina():
    """Visillo: superficie ondulada colgada delante de la parte izquierda de la ventana, abombada hacia la sala."""
    t = OBJ["cortina"]["trazos"]
    pared = X_PARED + 0.04
    ci = np.array(t["contorno_izq"], float); cd = np.array(t["contorno_der"], float)
    def en_pared(u, v):
        return sobre(u, v, np.array([pared, 0, 0.0]), np.array([1.0, 0, 0]))
    za = en_pared(ci[:, 0].min(), 100)[2]; zb = en_pared(cd[:, 0].max(), 100)[2]
    filas, cols = 24, 14
    malla = []
    for i in range(filas + 1):
        y = 2.85 * (1 - i / filas)
        fila = []
        for j in range(cols + 1):
            z = za + (zb - za) * j / cols
            abombe = 0.12 * max(0.0, (1.6 - y) / 1.6) ** 1.2
            x = pared + 0.02 + abombe + 0.025 * math.sin(j * 1.9)
            fila.append(np.array([x, y, z]))
        malla.append(fila)
    for i in range(filas):
        for j in range(cols):
            quad("cortina", malla[i][j], malla[i][j + 1], malla[i + 1][j + 1], malla[i + 1][j])


def corrientes():
    """Hileras de letras en el aire: cintas finas en las que se proyectan las letras que flotan."""
    t = OBJ["corrientes_letras"]["trazos"]
    base = en_suelo(990, 835)
    for nombre, pts in t.items():
        pts = np.array(pts, float)
        if len(pts) < 2:
            continue
        # profundidad: a la altura de la mujer, un poco por delante
        p0, n = plano_frontal(base + ADELANTE * -0.3)
        prev = None
        for (u, v) in pts:
            a = sobre(u, v - 9, p0, n); b = sobre(u, v + 9, p0, n)
            if prev is not None:
                quad("corriente", prev[0], a, b, prev[1])
            prev = (a, b)


# ------------------------------------------------------------------ profundidad desde la cámara del boceto
def profundidad():
    verts, polys = [], []
    for nm, tri in TRIS:
        if objeto_de(nm) != "sala":
            continue
        k = len(verts)
        verts += [Vector(tuple(float(c) for c in p)) for p in tri]
        polys.append((k, k + 1, k + 2))
    bvh = BVHTree.FromPolygons(verts, polys)
    Z = np.zeros((H, W), np.float32)
    o = Vector(tuple(C))
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    D = np.stack([(xs - cam.cx) / cam.focal, -(ys - cam.cy) / cam.focal, -np.ones_like(xs)], axis=-1) @ cam.R
    D /= np.linalg.norm(D, axis=-1, keepdims=True)
    adelante = Vector(tuple(ADELANTE)); rc = bvh.ray_cast
    for y in range(H):
        fila = D[y].tolist()
        for x in range(W):
            hit = rc(o, Vector(fila[x]), 40.0)[0]
            if hit is not None:
                Z[y, x] = (hit - o).dot(adelante)
    return Z


def guardar_profundidad(Z, ruta, maximo=12.0):
    q = (np.clip(Z / maximo, 0, 1) * 65535).astype(np.uint32)
    r = (q >> 8).astype(np.float32) / 255.0; g = (q & 255).astype(np.float32) / 255.0
    rgba = np.stack([r, g, np.zeros_like(r), np.ones_like(r)], axis=2)[::-1]
    im = bpy.data.images.new("prof", Z.shape[1], Z.shape[0], alpha=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels[:] = rgba.ravel()
    im.filepath_raw = ruta; im.file_format = "PNG"; im.save()


def convertir_boceto():
    src = os.path.join(RAIZ, "referencias", "03-mujer-habitacion.webp")
    im = bpy.data.images.load(src)
    w, h = im.size                                    # fuerza la lectura (carga perezosa)
    assert (w, h) == (W, H), (w, h)
    px = list(im.pixels[:])
    out = bpy.data.images.new("boceto03", w, h, alpha=True)
    out.pixels[:] = px
    out.filepath_raw = os.path.join(BOC, "03.png"); out.file_format = "PNG"; out.save()
    return
    im.filepath_raw = os.path.join(BOC, "03.png"); im.file_format = "PNG"; im.save()


def exportar_glb(ruta, mallas=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    grupos = {}
    for nombre, tri in TRIS:
        if objeto_de(nombre) != "sala":
            continue
        grupos.setdefault("obj_%d_%s" % (IDS[objeto_de(nombre)], objeto_de(nombre)), []).append(tri)
    for nombre, tris in grupos.items():
        bm = bmesh.new()
        for tri in tris:
            vs = [bm.verts.new((float(p[0]), -float(p[2]), float(p[1]))) for p in tri]
            try:
                bm.faces.new(vs)
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    for nombre, verts, caras in mallas:
        malla_blender(nombre, verts, caras)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "fuente_blender", "habitacion_boceto.blend"))
    bpy.ops.export_scene.gltf(filepath=ruta, export_format="GLB", export_normals=False, export_materials="NONE")


# ------------------------------------------------------------------ máscaras dibujadas, identidades y fondo
# Cada volumen solo lleva tinta dentro de su silueta DIBUJADA (casco visual): fuera de ella se recorta y deja ver
# lo de detrás. Las paredes y el suelo, donde el boceto pinta un objeto delante, llevan el fondo reconstruido.
IDS = {"sala": 0, "mujer": 1, "silla": 2, "escritorio": 3, "estante": 4, "cortina": 5, "cama": 6, "puerta": 7,
       "corriente": 8}
PREFIJOS = {"mujer": "mujer", "silla": "silla", "escritorio": "escritorio", "taza": "escritorio", "jarron": "escritorio",
            "libro_abierto": "escritorio", "estante": "estante", "libro_estante": "estante", "cortina": "cortina",
            "cama": "cama", "hoja_puerta": "puerta", "pomo": "puerta", "jamba_izq": "puerta", "pared_puerta_izq": "puerta",
            "pared_puerta_der": "puerta", "dintel": "puerta", "sobre_puerta": "puerta", "corriente": "corriente"}
ORDEN_DELANTE = ["puerta", "silla", "escritorio", "estante", "mujer", "corriente", "cama", "cortina"]


def objeto_de(nombre):
    for pre in sorted(PREFIJOS, key=len, reverse=True):
        if nombre.startswith(pre):
            return PREFIJOS[pre]
    return "sala"


def dilatar(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out |= np.roll(np.roll(m, dy, 0), dx, 1)
    return out


def mascaras(tinta):
    hay = tinta > 0.12
    def casco(trazos, r=5):
        return rellenar(envolvente(todos_los_puntos(trazos))) & dilatar(hay, r)
    def ceñido(trazos, r=2, umbral=0.25):
        # muebles finos: solo el trazo (cerrado para que el relleno de letras sea macizo); entre barrotes, la sala
        m = dilatar(tinta > umbral, r)
        m = ~dilatar(~m, r)
        return rellenar(envolvente(todos_los_puntos(trazos))) & m
    M = {}
    M["mujer"] = mascara_mujer()
    M["silla"] = ceñido(OBJ["silla"]["trazos"])
    M["escritorio"] = ceñido(OBJ["escritorio"]["trazos"])
    M["estante"] = ceñido(OBJ["estante"]["trazos"])
    M["cortina"] = casco(OBJ["cortina"]["trazos"], 4)
    M["cama"] = casco(OBJ["cama"]["trazos"], 6)
    t = OBJ["puerta"]["trazos"]
    izq = [p for k, v in t.items() if k.startswith("marco_izq") for p in v]
    der = [p for k, v in t.items() if k.startswith("hoja_der") for p in v]
    puerta = rellenar(envolvente(izq + [[0, 0], [0, H]])) | rellenar(envolvente(der + [[W, 0], [W, H]]))
    pomo = np.array(t["pomo"], float)
    puerta |= rellenar(envolvente(pomo.tolist()))
    M["puerta"] = puerta
    cor = np.zeros((H, W), bool)
    for pts in OBJ["corrientes_letras"]["trazos"].values():
        for (u, v) in pts:
            cor[max(0, int(v) - 11):int(v) + 11, max(0, int(u) - 11):int(u) + 11] = True
    M["corriente"] = cor & dilatar(hay, 2) & ~M["mujer"]
    return M


def mapa_ids(M):
    """R: bits de los objetos cuya silueta dibujada cubre el píxel; G: objeto delante (id)."""
    bits = np.zeros((H, W), np.uint32); delante = np.zeros((H, W), np.uint32)
    for nombre in reversed(ORDEN_DELANTE):
        m = M[nombre]; i = IDS[nombre]
        bits |= (m.astype(np.uint32) << (i - 1))
        delante[m] = i
    return bits, delante


def _subir(col, h, w):
    """Reescalado bilineal (sin bloques) de col a (h, w)."""
    hc, wc = col.shape[:2]
    ys = np.clip((np.arange(h) + 0.5) * hc / h - 0.5, 0, hc - 1); xs = np.clip((np.arange(w) + 0.5) * wc / w - 0.5, 0, wc - 1)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, hc - 1); x1 = np.minimum(x0 + 1, wc - 1)
    fy = (ys - y0)[:, None, None]; fx = (xs - x0)[None, :, None]
    return (col[y0][:, x0] * (1 - fx) + col[y0][:, x1] * fx) * (1 - fy) + (col[y1][:, x0] * (1 - fx) + col[y1][:, x1] * fx) * fy


def rellenar_fondo(img, hueco, tinta=None):
    """Empuja-tira multiescala con reescalado bilineal: rellena el hueco con el tono del papel de alrededor. Los
    píxeles con tinta pesan poco, para propagar papel y luz, no letras."""
    w = (~hueco).astype(np.float32)
    if tinta is not None:
        w *= (1.0 - np.clip(tinta, 0, 1)) ** 3
    niveles = []
    a = img * w[..., None]
    while min(a.shape[:2]) > 4:
        niveles.append((a, w))
        h2, w2 = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a = a[:h2, :w2]; w = w[:h2, :w2]
        a = (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2])
        w = (w[0::2, 0::2] + w[1::2, 0::2] + w[0::2, 1::2] + w[1::2, 1::2])
    col = a / np.maximum(w, 1e-6)[..., None]
    for a_l, w_l in reversed(niveles):
        up = _subir(col, a_l.shape[0], a_l.shape[1])
        conocido = a_l / np.maximum(w_l, 1e-6)[..., None]
        f = np.clip(w_l, 0, 1)[..., None]
        col = conocido * f + up * (1 - f)
    # dentro del hueco: solo el tono reconstruido; fuera, el boceto original intacto
    return np.where(hueco[..., None], col, img)


def guardar_rgb(px, ruta, no_color=False):
    h, w = px.shape[:2]
    rgba = np.concatenate([px, np.ones((h, w, 1), np.float32)], axis=2)[::-1]
    im = bpy.data.images.new(os.path.basename(ruta), w, h, alpha=True)
    if no_color:
        im.colorspace_settings.name = "Non-Color"
    im.pixels[:] = np.clip(rgba, 0, 1).ravel()
    im.filepath_raw = ruta; im.file_format = "PNG"; im.save()


# ------------------------------------------------------------------ relieve píxel a píxel (vista idéntica)
# Cada celda de 2x2 px del boceto se convierte en un trozo de superficie a la profundidad del objeto que el boceto
# pinta delante en ella (su volumen da la profundidad; donde el volumen no llega, se interpola dentro del objeto).
# Desde la cámara del boceto, cada celda cubre exactamente sus píxeles: la imagen es la del boceto por construcción.
# Al moverse, los objetos se separan entre sí (no comparten vértices) y por los huecos se ve la sala con el fondo
# reconstruido. Los saltos de profundidad dentro de un objeto van en «faldas» que solo se ven en el punto exacto.
PASO = 2
PLANOS = {"silla", "escritorio", "estante", "cama", "corriente"}


def direcciones(xs, ys):
    D = np.stack([(xs - cam.cx) / cam.focal, -(ys - cam.cy) / cam.focal, -np.ones_like(xs)], axis=-1) @ cam.R
    return D / np.linalg.norm(D, axis=-1, keepdims=True)


def bvh_de(filtro):
    verts, polys = [], []
    for n, tri in TRIS:
        if filtro(objeto_de(n)):
            k = len(verts)
            verts += [Vector(tuple(float(c) for c in p)) for p in tri]
            polys.append((k, k + 1, k + 2))
    return BVHTree.FromPolygons(verts, polys) if polys else None


def lanzar(bvh, D):
    o = Vector(tuple(C)); a = Vector(tuple(ADELANTE)); rc = bvh.ray_cast
    out = np.zeros(len(D), np.float32)
    for i, d in enumerate(D.tolist()):
        hit = rc(o, Vector(d), 40.0)[0]
        if hit is not None:
            out[i] = (hit - o).dot(a)
    return out


def relieves(delante_px):
    GX = W // PASO + 1; GY = -(-H // PASO) + 1
    xs = np.minimum(np.arange(GX) * PASO, W).astype(np.float64)
    ys = np.minimum(np.arange(GY) * PASO, H).astype(np.float64)
    XX, YY = np.meshgrid(xs, ys)
    D = direcciones(XX, YY)
    cosang = D @ ADELANTE
    cx = np.clip(((xs[:-1] + xs[1:]) / 2).astype(int), 0, W - 1)
    cy = np.clip(((ys[:-1] + ys[1:]) / 2).astype(int), 0, H - 1)
    dueno = delante_px[cy][:, cx]
    Zs = lanzar(bvh_de(lambda o: o == "sala"), D.reshape(-1, 3)).reshape(GY, GX)
    mallas = []
    for nombre, i in IDS.items():
        if i == 0:
            continue
        celdas = dueno == i
        if not celdas.any():
            continue
        usa = np.zeros((GY, GX), bool)
        usa[:-1, :-1] |= celdas; usa[1:, :-1] |= celdas; usa[:-1, 1:] |= celdas; usa[1:, 1:] |= celdas
        zona = dilatar(usa, 4)
        bvh = bvh_de(lambda o, n=nombre: o == n)
        Zo = np.zeros((GY, GX), np.float32)
        if bvh is not None:
            Zo[zona] = lanzar(bvh, D[zona])
        valido = Zo > 0
        if nombre in PLANOS and valido.sum() >= 3:
            # plano en 3D ajustado a lo que el volumen sí toca (1/Z es lineal en la imagen para un plano)
            sel = valido & usa if (valido & usa).sum() >= 20 else valido
            A = np.stack([XX[sel], YY[sel], np.ones(int(sel.sum()))], 1)
            k = np.linalg.lstsq(A, 1.0 / Zo[sel], rcond=None)[0]
            Zo = (1.0 / np.maximum(k[0] * XX + k[1] * YY + k[2], 1e-3)).astype(np.float32)
            valido = np.ones_like(valido)
        if valido.sum() < 3:
            Zf = Zs * 0.97
        else:
            Zf = rellenar_fondo(Zo[..., None].astype(np.float32), ~valido)[..., 0]
        Zf = np.where(Zs > 0, np.minimum(Zf, Zs - 0.03), Zf)
        Zf = np.maximum(Zf, 0.15)
        Pm = C[None, None, :] + D * (Zf / cosang)[..., None]
        vid = -np.ones((GY, GX), np.int64); vid[usa] = np.arange(int(usa.sum()))
        verts = Pm[usa]
        fy, fx = np.nonzero(celdas)
        q = np.stack([vid[fy, fx], vid[fy + 1, fx], vid[fy + 1, fx + 1], vid[fy, fx + 1]], 1)
        zc = np.stack([Zf[fy, fx], Zf[fy + 1, fx], Zf[fy + 1, fx + 1], Zf[fy, fx + 1]], 1)
        salto = zc.max(1) / zc.min(1) > 1.06
        mallas.append(("rel_%d_%s" % (i, nombre), verts, q[~salto]))
        if salto.any():
            mallas.append(("falda_%d_%s" % (i, nombre), verts, q[salto]))
        print("RELIEVE", nombre, "celdas", int(celdas.sum()), "faldas", int(salto.sum()), "sin volumen",
              int((usa & ~valido).sum()))
    # dueño por píxel (celda que lo pinta), para que la sala sepa qué píxeles le tocan
    py = np.minimum(np.arange(H) // PASO, GY - 2); pxx = np.minimum(np.arange(W) // PASO, GX - 2)
    return mallas, dueno[py][:, pxx]


def malla_blender(nombre, verts, caras):
    vb = np.stack([verts[:, 0], -verts[:, 2], verts[:, 1]], 1)
    usados = np.unique(caras)
    remap = -np.ones(len(vb), np.int64); remap[usados] = np.arange(len(usados))
    vb = vb[usados]; caras = remap[caras]
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(len(vb)); me.vertices.foreach_set("co", vb.astype(np.float32).ravel())
    n = len(caras)
    me.loops.add(n * 4); me.loops.foreach_set("vertex_index", caras.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", (np.arange(n) * 4).astype(np.int32))
    me.polygons.foreach_set("loop_total", np.full(n, 4, np.int32))
    me.update(); me.validate()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)


X_PARED = -1.36
Z_FONDO = -4.3


def principal():
    os.makedirs(SALIDA, exist_ok=True); os.makedirs(BOC, exist_ok=True)
    convertir_boceto()
    base = mujer()
    zp = sala(); escritorio(); estante(); silla(); cama(); cortina(); corrientes()
    print("CAMARA", C, "fov", FOV, "shift", SHIFT, "mujer", base, "triangulos", len(TRIS))
    Z = profundidad()
    print("PROFUNDIDAD cubierta", float((Z > 0).mean()), "min", float(Z[Z > 0].min()), "max", float(Z.max()))
    guardar_profundidad(Z, os.path.join(BOC, "03_profundidad.png"))
    from boceto3d import MapaBoceto
    mapa = MapaBoceto(os.path.join(BOC, "03.png"), radio=0)
    M = mascaras(mapa.trazo)
    bits, delante = mapa_ids(M)
    mallas, delante = relieves(delante)
    guardar_rgb(np.stack([bits / 255.0, delante / 255.0, np.zeros_like(bits, np.float32)], -1).astype(np.float32),
                os.path.join(BOC, "03_ids.png"), no_color=True)
    import bpy as _b
    im = _b.data.images.load(os.path.join(BOC, "03.png"))
    px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[::-1, :, :3]
    hueco = dilatar(delante > 0, 2)
    guardar_rgb(rellenar_fondo(px, hueco, mapa.trazo).astype(np.float32), os.path.join(BOC, "03_fondo.png"))
    print("MASCARAS", {k: int(v.sum()) for k, v in M.items()})
    guia = {"camara_boceto": cam.a_dict(C + ADELANTE), "boceto": {"ancho": W, "alto": H, "focal": FOCAL,
            "cx": cam.cx, "cy": cam.cy, "profundidad_max": 12.0},
            "colisiones": COLISIONES, "inicio": [round(float(C[0]), 3), 0.0, round(float(C[2]), 3)],
            "altura_ojos_boceto": ALTURA_CAMARA, "mujer": {"pos": [round(float(c), 3) for c in base]},
            "sala": {"x0": X_PARED, "x1": 2.9, "z0": Z_FONDO, "z1": round(float(zp), 3), "alto": 2.9},
            "escala": S, "lineas": [],
            "silla": {"pos": [round(float(c), 3) for c in P(CAM["objetos_3d"]["silla_patas_suelo"]["centro"])]}}
    json.dump(guia, open(os.path.join(SALIDA, "guia.json"), "w", encoding="utf-8"), indent=1)
    exportar_glb(os.path.join(SALIDA, "volumenes.glb"), mallas)
    print("LISTO")


if __name__ == "__main__":
    principal()
