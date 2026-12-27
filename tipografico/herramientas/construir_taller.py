"""Taller-laboratorio donde vive el bicho (referencia 04-taller-sin-imprenta), escrito con palabras.

Uso (reproducible):
  blender --background --python-exit-code 1 --python tipografico/herramientas/construir_taller.py

Salidas:
  proyecto/assets/taller/taller_guia.json     líneas de escritura (coordenadas Godot)
  proyecto/assets/taller/taller_cascara.glb   paredes, suelo de baldosas y techo (papel)
  herramientas/fuente_blender/taller.blend    fuente editable
  evidencias/taller/blender_*.png             vistas de comprobación (Workbench, NO son capturas del juego)

Planta (m, Godot): x -3..3, z -3,2..2,6, alto 3,2. Estanterías con frascos y libros en la pared izquierda,
cajonera debajo, mesa larga con libro abierto y frascos, taburete, lámpara colgante encendida, ventana en
arco al fondo a la derecha, armario alto a la derecha, papeles en el suelo y un rastro de tinta que nadie
explica. La mujer, en el centro, mira hacia la lámpara. El bicho no tiene geometría: solo se oye.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import escritura3d as E
from escritura3d import V, tubo, caja, superficie, revolucion, elipsoide, linea, remuestrear, catmull
import construir_habitacion as CH

TIPO = os.path.dirname(AQUI)
DEST = os.path.join(TIPO, "proyecto", "assets", "taller")
VISTAS = os.path.join(TIPO, "evidencias", "taller")
rng = E.rng

X0, X1, Z0, Z1, H = -3.0, 3.0, -3.2, 2.6, 3.2
VENT = dict(x0=1.45, x1=2.45, y0=1.55, y1=2.45)          # rectángulo; el arco corona hasta y1 + radio
R_ARCO = (VENT["x1"] - VENT["x0"]) / 2
LAMPARA = Vector((-1.1, 2.2, 0.15))
SOL_DIR = Vector((0.35, 0.62, -0.70)).normalized()
A = 0.036
TR, RY = CH.TR, CH.RY


def smooth(a, b, x):
    return CH.smooth(a, b, x)


def botella(c, alto, ancho, cuello=0.35, tinta=0.8, tapon=False):
    r = ancho / 2
    perfil = [(0.0, r * 0.9, r * 0.9), (alto * 0.05, r, r), (alto * (1 - cuello) * 0.92, r, r), (alto * (1 - cuello), r * 0.55, r * 0.55),
              (alto * (1 - cuello * 0.6), r * 0.32, r * 0.32), (alto * 0.96, r * 0.3, r * 0.3), (alto, r * 0.38, r * 0.38)]
    revolucion(perfil, TR(c), "taller", "sala", min(0.02, alto * 0.11), min(0.016, alto * 0.08), meridianos=6, tinta=tinta, hueco=0.12)
    if tapon:
        elipsoide(TR(V(c) + Vector((0, alto + 0.012, 0))), r * 0.35, 0.014, r * 0.35, "taller", "sala", 0.01, 0.008, tinta=0.9)


def estanterias():
    xa, za, zb = X0 + 0.02, -2.75, -0.55
    prof = 0.32
    baldas = [1.28, 1.72, 2.16, 2.58]
    for z in (za, (za + zb) / 2, zb):
        for x in (xa + 0.02, xa + prof - 0.02):
            tubo([(x, 1.05, z), (x, 2.85, z)], 0.018, g="estante", alto=A, libres=(False, True), deshacer=0.1)
    for y in baldas:
        caja((xa + prof / 2, y, (za + zb) / 2), (prof, 0.03, zb - za + 0.1), "estante", "sala", alto=A, caras=("y+", "x+"))
    # frascos, botellas y libros en las baldas
    for bi, y in enumerate(baldas):
        z = za + 0.12
        while z < zb - 0.12:
            tipo = rng.random()
            x = xa + rng.uniform(0.09, prof - 0.1)
            if tipo < 0.45:
                h = rng.uniform(0.14, 0.32); w = rng.uniform(0.06, 0.1)
                botella((x, y + 0.016, z), h, w, cuello=rng.uniform(0.25, 0.45), tapon=rng.random() < 0.5)
                z += w + rng.uniform(0.04, 0.12)
            elif tipo < 0.8:
                n = rng.randint(3, 7)
                for k in range(n):
                    w = rng.uniform(0.03, 0.05); hh = rng.uniform(0.18, 0.3)
                    if y + hh > (baldas[bi + 1] if bi + 1 < len(baldas) else 3.0) - 0.04:
                        hh = 0.16
                    caja((xa + 0.16, y + 0.016 + hh / 2, z + w / 2), (0.22, hh, w), "libro", "sala", alto=0.02, caras=("x+",),
                         r_arista=0.0035, tinta=0.8, yaw=rng.uniform(-0.04, 0.04))
                    z += w + 0.004
                z += 0.05
            else:
                w = rng.uniform(0.1, 0.16)
                revolucion([(0.0, w / 2, w / 2), (0.12, w / 2, w / 2), (0.13, w / 2 * 0.9, w / 2 * 0.9)], TR((x, y + 0.016, z + w / 2)),
                           "taller", "sala", 0.016, 0.014, meridianos=5, tinta=0.7)
                z += w + 0.08
    # cajonera bajo las estanterías
    cx, cz0, cz1, ch = xa + 0.27, -2.75, -1.15, 1.0
    caja((cx, ch / 2, (cz0 + cz1) / 2), (0.54, ch, cz1 - cz0), "taller", "sala", alto=A, caras=("x+", "y+", "z+"), tinta=0.7, esp=A * 1.9, hueco=0.25)
    filas = 3; cols = 2
    for i in range(filas):
        for j in range(cols):
            y0 = 0.08 + i * (ch - 0.12) / filas; y1 = y0 + (ch - 0.12) / filas - 0.03
            z0 = cz0 + 0.04 + j * (cz1 - cz0 - 0.08) / cols; z1 = z0 + (cz1 - cz0 - 0.08) / cols - 0.03
            x = cx + 0.275
            q = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0), (x, y0, z0)]
            for a, b in zip(q, q[1:]):
                tubo([a, b], 0.006, g="taller", alto=A * 0.8, k=2, capas=False, tinta=0.95)
            elipsoide(TR((x + 0.015, (y0 + y1) / 2, (z0 + z1) / 2)), 0.018, 0.018, 0.018, "taller", "sala", 0.011, 0.008, tinta=1.0)


def mesa():
    xa, xb, za, zb, h = -2.75, -0.25, 0.0, 0.85, 0.86
    caja(((xa + xb) / 2, h - 0.025, (za + zb) / 2), (xb - xa, 0.05, zb - za), "mesa", "sala", alto=A, caras=("y+", "z+", "x+", "x-"))
    for x in (xa + 0.08, xb - 0.08):
        for z in (za + 0.06, zb - 0.06):
            tubo([(x, 0.0, z), (x, h - 0.05, z)], 0.028, 0.024, g="mesa", alto=A, libres=(True, False), deshacer=0.08)
    tubo([(xa + 0.08, 0.22, (za + zb) / 2), (xb - 0.08, 0.22, (za + zb) / 2)], 0.016, g="mesa", alto=A * 0.9, k=4)
    for x in (xa + 0.08, xb - 0.08):
        tubo([(x, 0.22, za + 0.06), (x, 0.22, zb - 0.06)], 0.014, g="mesa", alto=A * 0.9, k=3)
    # libro abierto, libros apilados, papeles y dos frascos
    c = Vector((-1.25, h + 0.006, 0.45))
    for lado in (-1, 1):
        def P(u, v, lado=lado):
            return c + Vector((lado * (0.01 + u * 0.2), 0.022 * math.sin(math.pi * u) + 0.004, v - 0.14))
        superficie(P, 0.0, 1.0, 0.0, 0.28, 0.013, "libro", "sala", 0.012, familia="u", tinta=0.85, hueco=0.1)
    for k in range(3):
        caja((-2.05, h + 0.025 + k * 0.05, 0.35), (0.3 - k * 0.02, 0.045, 0.22 - k * 0.01), "libro", "sala", alto=0.022, yaw=0.15 * k - 0.1,
             caras=("y+", "z+", "x+"), r_arista=0.004)
    botella((-1.62, h, 0.22), 0.27, 0.09, cuello=0.4, tapon=True)
    botella((-1.45, h, 0.15), 0.2, 0.075, cuello=0.35)
    for i in range(4):
        cc = Vector((rng.uniform(-0.95, -0.5), h + 0.003 + i * 0.001, rng.uniform(0.15, 0.7)))
        yaw = rng.uniform(-0.6, 0.6)
        R = Matrix.Rotation(yaw, 3, "Y")
        def P(u, v, cc=cc, R=R):
            return cc + R @ Vector((u, 0.004 * math.sin(u * 9), v))
        superficie(P, -0.1, 0.1, -0.14, 0.14, 0.016, "taller", "sala", 0.011, familia="u", tinta=0.6, hueco=0.25)


def taburete():
    c = Vector((-0.95, 0.0, 1.3))
    revolucion([(0.6, 0.18, 0.18), (0.63, 0.2, 0.2), (0.65, 0.195, 0.195)], TR(c), "silla", "sala", 0.026, 0.02, meridianos=0, tinta=0.85)
    def P(u, v):
        return c + Vector((math.cos(u) * v, 0.652, math.sin(u) * v))
    superficie(P, 0, 2 * math.pi, 0.02, 0.19, 0.028, "silla", "sala", 0.026, familia="u", tinta=0.7)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        top = c + Vector((math.cos(a) * 0.13, 0.6, math.sin(a) * 0.13))
        pie = c + Vector((math.cos(a) * 0.2, 0.0, math.sin(a) * 0.2))
        tubo([pie, top], 0.017, 0.015, g="silla", alto=A, libres=(True, False), deshacer=0.06)
    anillo = [c + Vector((math.cos(t) * 0.175, 0.22, math.sin(t) * 0.175)) for t in [i / 16 * 2 * math.pi for i in range(17)]]
    tubo(anillo, 0.009, g="silla", alto=A * 0.85, k=3)


def lampara():
    tope = Vector((LAMPARA.x, H, LAMPARA.z))
    # cadena: eslabones alternos (pequeños anillos de letras)
    y = H
    k = 0
    while y > LAMPARA.y + 0.2:
        rot = (k % 2) * math.pi / 2
        pts = [Vector((LAMPARA.x + 0.012 * math.cos(t) * math.cos(rot), y - 0.028 + 0.028 * math.sin(t), LAMPARA.z + 0.012 * math.cos(t) * math.sin(rot)))
               for t in [i / 10 * 2 * math.pi for i in range(11)]]
        tubo(pts, 0.004, g="taller", rg="lampara", alto=0.012, k=2, capas=False, tinta=0.95)
        y -= 0.045; k += 1
    # pantalla cónica con borde y bombilla
    revolucion([(0.0, 0.25, 0.25), (0.03, 0.235, 0.235), (0.14, 0.12, 0.12), (0.2, 0.05, 0.05), (0.22, 0.035, 0.035)],
               TR(LAMPARA + Vector((0, -0.02, 0))), "taller", "lampara", 0.022, 0.016, meridianos=18, tinta=0.85, hueco=0.06)
    elipsoide(TR(LAMPARA + Vector((0, -0.05, 0))), 0.04, 0.05, 0.04, "taller", "lampara", 0.012, 0.012, tinta=0.35, hueco=0.3)


def ventana_arco():
    z = Z0 + 0.03
    x0, x1, y0, y1 = VENT["x0"], VENT["x1"], VENT["y0"], VENT["y1"]
    cx = (x0 + x1) / 2
    arco = [(cx + R_ARCO * math.cos(t), y1 + R_ARCO * math.sin(t), z) for t in [i / 16 * math.pi for i in range(17)]]
    tubo([(x1, y0, z), (x1, y1, z)] , 0.03, g="ventana", alto=A)
    tubo([(x0, y0, z), (x0, y1, z)], 0.03, g="ventana", alto=A)
    tubo([(x0, y0, z), (x1, y0, z)], 0.03, g="ventana", alto=A)
    tubo(arco, 0.03, g="ventana", alto=A)
    tubo([(cx, y0, z), (cx, y1 + R_ARCO, z)], 0.015, g="ventana", alto=A * 0.85, k=4)
    for f in (0.33, 0.66, 1.0):
        y = y0 + (y1 - y0) * f
        tubo([(x0, y, z), (x1, y, z)], 0.015, g="ventana", alto=A * 0.85, k=4)
    for t in (math.pi * 0.25, math.pi * 0.75):
        tubo([(cx, y1, z), (cx + R_ARCO * math.cos(t), y1 + R_ARCO * math.sin(t), z)], 0.013, g="ventana", alto=A * 0.8, k=3)
    caja((cx, y0 - 0.03, z + 0.08), (x1 - x0 + 0.2, 0.05, 0.2), "ventana", "sala", alto=A * 0.9, caras=("y+", "z+"))
    # sombras nítidas del enrejado y del arco
    E.SOMBRAS.append({"centro": [cx, (y0 + y1 + R_ARCO) / 2, Z0 + 0.03], "tam": [0.03, y1 + R_ARCO - y0, 0.04]})
    for f in (0.33, 0.66, 1.0):
        E.SOMBRAS.append({"centro": [cx, y0 + (y1 - y0) * f, Z0 + 0.03], "tam": [x1 - x0, 0.03, 0.04]})
    # esquinas sobre el arco (el hueco del muro es rectangular): cajas de sombra escalonadas
    for i in range(6):
        a = (i + 0.5) / 6 * math.pi / 2
        hx = R_ARCO * (1 - math.cos(a)) / 2 + 0.02
        for s in (-1, 1):
            E.SOMBRAS.append({"centro": [cx + s * (R_ARCO - hx), y1 + R_ARCO * math.sin(a) + R_ARCO / 12, Z0 - 0.05],
                              "tam": [2 * hx, R_ARCO / 6 + 0.01, 0.1]})


def armario():
    xa, xb, za, zb, h = 2.35, 2.95, -1.75, -0.85, 2.2
    caja(((xa + xb) / 2, h / 2, (za + zb) / 2), (xb - xa, h, zb - za), "taller", "sala", alto=A, caras=("x-", "z+", "y+"), tinta=0.7, esp=A * 1.9, hueco=0.25)
    n = 6
    for i in range(n):
        y0 = 0.1 + i * (h - 0.15) / n; y1 = y0 + (h - 0.15) / n - 0.04
        q = [(xa - 0.004, y0, za + 0.05), (xa - 0.004, y0, zb - 0.05), (xa - 0.004, y1, zb - 0.05), (xa - 0.004, y1, za + 0.05), (xa - 0.004, y0, za + 0.05)]
        for a, b in zip(q, q[1:]):
            tubo([a, b], 0.006, g="taller", alto=A * 0.8, k=2, capas=False, tinta=0.95)
        elipsoide(TR((xa - 0.02, (y0 + y1) / 2, (za + zb) / 2)), 0.02, 0.02, 0.02, "taller", "sala", 0.011, 0.008, tinta=1.0)
    for k in range(3):
        caja(((xa + xb) / 2 + rng.uniform(-0.04, 0.04), h + 0.1 + k * 0.17, (za + zb) / 2), (0.5 - k * 0.06, 0.16, 0.7 - k * 0.1), "taller", "sala",
             alto=0.026, yaw=rng.uniform(-0.1, 0.1), caras=("x-", "z+"), r_arista=0.005, tinta=0.75)


def papeles_y_rastro():
    for i in range(11):
        cc = Vector((rng.uniform(0.3, 2.3), 0.004 + i * 0.0005, rng.uniform(-0.6, 1.8)))
        yaw = rng.uniform(0, 6.28)
        R = Matrix.Rotation(yaw, 3, "Y")
        def P(u, v, cc=cc, R=R):
            return cc + R @ Vector((u, 0.006 * math.sin(u * 14 + v * 3), v))
        superficie(P, -0.105, 0.105, -0.148, 0.148, 0.017, "papel_suelo" if False else "taller", "sala", 0.012, familia="u",
                   tinta=0.55, hueco=0.25)
        for a, b in (((-0.105, -0.148), (0.105, -0.148)), ((0.105, -0.148), (0.105, 0.148)), ((0.105, 0.148), (-0.105, 0.148)), ((-0.105, 0.148), (-0.105, -0.148))):
            pts = remuestrear([P(*a), P(*b)], E.PASO)
            linea(pts, [Vector((0, 1, 0))] * len(pts), "taller", "sala", 0.01, tinta=0.6, hueco=0.1, minimo=0.05)
    # rastro: algo arrastró tinta desde debajo del armario hasta la sombra de la mesa (nadie lo ha visto)
    ctrl = [(2.3, 0.004, -1.3), (1.6, 0.004, -0.6), (1.1, 0.004, 0.4), (0.2, 0.004, 0.9), (-0.6, 0.004, 0.55), (-1.3, 0.004, 0.45)]
    C = catmull(ctrl, E.PASO)
    for desp in (-0.06, 0.0, 0.05):
        pts = []
        for i, p in enumerate(C):
            q0 = C[max(i - 1, 0)]; q1 = C[min(i + 1, len(C) - 1)]
            t = (q1 - q0).normalized()
            lado = t.cross(Vector((0, 1, 0)))
            pts.append(p + lado * (desp + 0.015 * math.sin(i * 0.9)))
        m = len(pts)
        ti = [0.55 * (0.4 + 0.6 * abs(math.sin(i * 0.23))) * smooth(0.0, 0.15, i / m) for i in range(m)]
        linea(pts, [Vector((0, 1, 0))] * m, "rasgo", "sala", 0.022, tintas=ti, hueco=0.45, vol=0.1)


def sala():
    for x, z in ((X0, Z0), (X1, Z0)):
        sx = 0.02 if x < 0 else -0.02
        tubo([(x + sx, 0.0, z + 0.02), (x + sx, H, z + 0.02)], 0.014, g="pared", alto=A, k=3, tinta=0.6, capas=False)
    for x in (X0, X1):
        sx = 0.02 if x < 0 else -0.02
        tubo([(x + sx, H - 0.02, Z0 + 0.02), (x + sx, H - 0.02, Z1)], 0.01, g="pared", alto=A, k=2, tinta=0.4, capas=False)
    tubo([(X0, H - 0.02, Z0 + 0.02), (X1, H - 0.02, Z0 + 0.02)], 0.01, g="pared", alto=A, k=2, tinta=0.4, capas=False)
    for z in (-2.0, -0.4, 1.2):                       # vigas del techo
        tubo([(X0, H - 0.08, z), (X1, H - 0.08, z)], 0.05, g="taller", alto=A, k=6, tinta=0.5, capas=False)
    for i in range(16):
        pared = rng.choice(["fondo", "izq", "der"])
        y = rng.uniform(0.3, 3.0); L = rng.uniform(0.5, 1.4)
        if pared == "fondo":
            x = rng.uniform(X0 + 0.4, X1 - 0.4 - L)
            if VENT["x0"] - 0.2 < x + L and x < VENT["x1"] + 0.2 and y > 1.3:
                continue
            a, b, n = Vector((x, y, Z0 + 0.012)), Vector((x + L, y, Z0 + 0.012)), Vector((0, 0, 1))
        elif pared == "der":
            zz = rng.uniform(-0.6, Z1 - 0.4 - L)
            a, b, n = Vector((X1 - 0.012, y, zz)), Vector((X1 - 0.012, y, zz + L)), Vector((-1, 0, 0))
        else:
            zz = rng.uniform(-0.3, Z1 - 0.4 - L)
            a, b, n = Vector((X0 + 0.012, y, zz)), Vector((X0 + 0.012, y, zz + L)), Vector((1, 0, 0))
        pts = remuestrear([a, b], E.PASO)
        m = len(pts)
        linea(pts, [n] * m, rng.choice(["pared", "taller", "sueno"]), "sala", A * 0.9,
              tintas=[0.3 * max(0.0, math.sin(math.pi * k / (m - 1))) ** 1.5 for k in range(m)], hueco=0.35)


def cascara():
    bm = bmesh.new()
    def caja_bm(c, t):
        cb = Vector((c[0], -c[2], c[1])); tb = Vector((t[0], t[2], t[1]))
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * tb.x, v.co.y * tb.y, v.co.z * tb.z)) + cb
    g = 0.12
    caja_bm(((X0 + X1) / 2, -g / 2, (Z0 + Z1) / 2), (X1 - X0 + 2 * g, g, Z1 - Z0 + 2 * g))
    caja_bm(((X0 + X1) / 2, H + g / 2, (Z0 + Z1) / 2), (X1 - X0 + 2 * g, g, Z1 - Z0 + 2 * g))
    caja_bm((X0 - g / 2, H / 2, (Z0 + Z1) / 2), (g, H, Z1 - Z0 + 2 * g))
    caja_bm((X1 + g / 2, H / 2, (Z0 + Z1) / 2), (g, H, Z1 - Z0 + 2 * g))
    caja_bm(((X0 + X1) / 2, H / 2, Z1 + g / 2), (X1 - X0 + 2 * g, H, g))
    zf = Z0 - g / 2
    vy1 = VENT["y1"] + R_ARCO
    caja_bm(((X0 - g + VENT["x0"]) / 2, H / 2, zf), (VENT["x0"] - X0 + g, H, g))
    caja_bm(((VENT["x1"] + X1 + g) / 2, H / 2, zf), (X1 + g - VENT["x1"], H, g))
    caja_bm(((VENT["x0"] + VENT["x1"]) / 2, VENT["y0"] / 2, zf), (VENT["x1"] - VENT["x0"], VENT["y0"], g))
    caja_bm(((VENT["x0"] + VENT["x1"]) / 2, (vy1 + H) / 2, zf), (VENT["x1"] - VENT["x0"], H - vy1, g))
    me = bpy.data.meshes.new("cascara_taller")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("cascara_taller", me)
    mat = bpy.data.materials.new("papel_taller"); mat.diffuse_color = (0.95, 0.91, 0.85, 1)
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def vistas(ob):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.color_type = "OBJECT"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.display.shading.show_backface_culling = True
    for o in sc.objects:
        if o.type == "CURVE":
            o.color = (0.32, 0.19, 0.09, 1)
    ob.color = (0.95, 0.91, 0.85, 1)
    cd = bpy.data.cameras.new("cam"); cd.lens_unit = "FOV"; cd.angle = math.radians(70)
    cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    os.makedirs(VISTAS, exist_ok=True)
    for nombre, pos, mira in (("inicio", (1.3, 1.6, 2.2), (-0.6, 1.2, -2.0)), ("planta", (0, 9, -0.3), (0, 0, -0.31))):
        p = E.a_blender(pos); m = E.a_blender(mira)
        cam.location = p
        cam.rotation_euler = (m - p).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(VISTAS, "blender_" + nombre + ".png")
        bpy.ops.render.render(write_still=True)


def principal():
    E.reiniciar(1914)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    estanterias(); mesa(); taburete(); lampara(); ventana_arco(); armario(); papeles_y_rastro(); sala()
    CH.MUJER = dict(pos=(0.55, 0.0, -0.95), yaw=math.atan2(-0.55, 0.83), cabeza=(-0.75, -0.5))
    CH.mujer()
    extra = {"sala": {"x": [X0, X1], "z": [Z0, Z1], "alto": H}, "ventana": VENT, "lampara": list(LAMPARA),
             "mujer": {"pos": list(CH.MUJER["pos"]), "yaw": CH.MUJER["yaw"]},
             "sol_hacia_luz": list(SOL_DIR), "inicio": [1.3, 0.0, 2.15], "mirar": [-0.6, 1.2, -2.0],
             "obstaculos": [[[-1.5, 0.43, 0.42], [2.6, 0.86, 0.95]], [[-2.7, 0.5, -1.95], [0.6, 1.0, 1.7]],
                            [[-2.82, 1.9, -1.65], [0.36, 1.9, 2.3]], [[2.65, 1.1, -1.3], [0.62, 2.2, 0.92]],
                            [[-0.95, 0.33, 1.3], [0.42, 0.66, 0.42]]]}
    E.escribir_guia(os.path.join(DEST, "taller_guia.json"), extra)
    ob = cascara()
    E.objetos_blender("escritura")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "fuente_blender", "taller.blend"))
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(DEST, "taller_cascara.glb"), use_selection=True, export_format="GLB", export_apply=True)
    if "--sin_vistas" not in sys.argv:
        vistas(ob)
    print("TALLER_OK")


principal()
