"""Habitación de la mujer (referencia 03-mujer-habitacion): geometría de ESCRITURA + cáscara de la sala.

Uso (reproducible):
  blender --background --python-exit-code 1 --python tipografico/herramientas/construir_habitacion.py

Salidas:
  proyecto/assets/habitacion/habitacion_guia.json    líneas de escritura (coordenadas Godot)
  proyecto/assets/habitacion/habitacion_cascara.glb  paredes, suelo y techo (papel; reciben y proyectan sombra)
  herramientas/fuente_blender/habitacion.blend       fuente editable (curvas y cáscara)
  evidencias/habitacion/blender_*.png                vistas de comprobación (Workbench, NO son capturas del juego)

Planta (metros, Godot): sala x -2..2, z -2,6..2,2, alto 2,8. Ventana en la pared izquierda (x = -2),
mesa y estante delante de ella, cama contra la pared derecha, puerta en la pared del espectador (z = 2,2)
abierta hacia fuera; el jugador empieza en el umbral. La silla de palabras se coloca en Godot (escultura_silla).
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import escritura3d as E
from escritura3d import V, tubo, caja, superficie, revolucion, elipsoide, linea, remuestrear, catmull

TIPO = os.path.dirname(AQUI)
DEST = os.path.join(TIPO, "proyecto", "assets", "habitacion")
VISTAS = os.path.join(TIPO, "evidencias", "habitacion")
rng = E.rng
E.reiniciar(1913)

X0, X1, Z0, Z1, ALTO_SALA = -2.0, 2.0, -2.6, 2.2, 2.8
VENT = dict(z0=-1.95, z1=-0.45, y0=0.8, y1=2.55)
PUERTA = dict(x0=-0.25, x1=0.75, y1=2.05)
SILLA = dict(pos=(-1.08, 0.0, -0.32), yaw=math.radians(58))
MUJER = dict(pos=(0.15, 0.0, -1.05), yaw=math.atan2(-0.75, 0.65))
SOL_DIR = Vector((-0.75, 0.62, -0.10)).normalized()      # hacia la luz (entra por la ventana)
A = 0.042                                                # alto de palabra de los muebles


def RY(a):
    return Matrix.Rotation(a, 4, "Y")


def RX(a):
    return Matrix.Rotation(a, 4, "X")


def TR(p):
    return Matrix.Translation(V(p))


# ================================================================== ventana y cortinas
def ventana():
    x = X0 + 0.03
    z0, z1, y0, y1 = VENT["z0"], VENT["z1"], VENT["y0"], VENT["y1"]
    marco = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1), (x, y0, z0)]
    for a, b in zip(marco, marco[1:]):
        tubo([a, b], 0.03, g="ventana", alto=A, tinta=0.95)
    for zc in (z0 + (z1 - z0) / 3, z0 + 2 * (z1 - z0) / 3):
        tubo([(x, y0, zc), (x, y1, zc)], 0.016, g="ventana", alto=A * 0.85, k=4)
    for yc in (y0 + (y1 - y0) * f for f in (0.25, 0.5, 0.75)):
        tubo([(x, yc, z0), (x, yc, z1)], 0.016, g="ventana", alto=A * 0.85, k=4)
    caja((X0 + 0.1, y0 - 0.02, (z0 + z1) / 2), (0.24, 0.04, z1 - z0 + 0.22), "ventana", "sala", alto=A * 0.9,
         caras=("y+", "x+"))
    # sombras nítidas del enrejado (cajas invisibles que solo proyectan sombra)
    E.SOMBRAS.append({"centro": [X0 + 0.03, (y0 + y1) / 2, z0 + (z1 - z0) / 3], "tam": [0.04, y1 - y0, 0.028]})
    E.SOMBRAS.append({"centro": [X0 + 0.03, (y0 + y1) / 2, z0 + 2 * (z1 - z0) / 3], "tam": [0.04, y1 - y0, 0.028]})
    for f in (0.25, 0.5, 0.75):
        E.SOMBRAS.append({"centro": [X0 + 0.03, y0 + (y1 - y0) * f, (z0 + z1) / 2], "tam": [0.04, 0.028, z1 - z0]})
    # barra de la cortina
    tubo([(X0 + 0.14, 2.66, z0 - 0.2), (X0 + 0.14, 2.66, z1 + 0.18)], 0.012, g="cortina", alto=A * 0.8, k=3)


def cortinas():
    # cortina de la izquierda: hinchada por el viento hacia la sala; líneas verticales de escritura translúcida
    def P1(u, v):
        z = VENT["z0"] - 0.15 + u * 0.95 + 0.30 * v * v * u
        hinchado = 0.55 * math.sin(math.pi * min(1.0, v * 1.05)) * (0.25 + 0.75 * u)
        pl = 0.035 * math.sin(u * 2 * math.pi * 6.5 + v * 2.2) + 0.012 * math.sin(u * 2 * math.pi * 17 + v * 5)
        return Vector((X0 + 0.15 + hinchado + pl, 2.64 - v * 2.45, z))
    fv = lambda u, v: 0.25 * v * v + 0.2 * smooth(0.75, 1.0, v)
    ft = lambda u, v: 0.55 + 0.45 * (1 - v)
    superficie(P1, 0.0, 1.0, 0.0, 1.0, 0.024, "cortina", "cortina", A * 0.85, familia="v", tinta=1.0, hueco=0.06,
               fn_vol=fv, fn_tinta=ft)
    superficie(P1, 0.0, 1.0, 0.05, 0.95, 0.09, "cortina", "cortina", A * 0.75, familia="u", tinta=0.45, hueco=0.4)
    # cortina de la derecha: recogida, cae casi recta
    def P2(u, v):
        z = VENT["z1"] + 0.12 - u * 0.4
        pl = 0.03 * math.sin(u * 2 * math.pi * 5 + v * 1.4)
        return Vector((X0 + 0.16 + pl + 0.06 * math.sin(math.pi * v) * u, 2.64 - v * 2.5, z))
    superficie(P2, 0.0, 1.0, 0.0, 1.0, 0.028, "cortina", "cortina", A * 0.85, familia="v", tinta=0.9, hueco=0.08,
               fn_vol=lambda u, v: 0.15 * v, fn_tinta=ft)


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


# ================================================================== mesa, estante y objetos
def mesa():
    xa, xb, za, zb, h = -1.98, -1.42, -0.05, 1.25, 0.76
    caja(((xa + xb) / 2, h - 0.02, (za + zb) / 2), (xb - xa, 0.04, zb - za), "mesa", "sala", alto=A, caras=("y+", "x+", "z+", "z-"))
    caja(((xa + xb) / 2 + 0.02, h - 0.1, (za + zb) / 2), (xb - xa - 0.08, 0.1, zb - za - 0.1), "mesa", "sala", alto=A * 0.9,
         caras=("x+",), aristas=False, tinta=0.7)
    for x in (xa + 0.04, xb - 0.04):
        for z in (za + 0.04, zb - 0.04):
            tubo([(x, 0.0, z), (x, h - 0.04, z)], 0.02, 0.017, g="mesa", alto=A, libres=(True, False), deshacer=0.08)
    for x in (xa + 0.04, xb - 0.04):
        tubo([(x, 0.2, za + 0.04), (x, 0.2, zb - 0.04)], 0.011, g="mesa", alto=A * 0.85, k=3)
    # cajón: tirador
    elipsoide(TR((xb + 0.005, h - 0.1, (za + zb) / 2)), 0.012, 0.012, 0.012, "mesa", "sala", 0.012, 0.008, tinta=1.0)
    # libro abierto: dos páginas curvas con renglones de texto diminuto
    c = Vector((-1.66, h + 0.006, 0.42))
    for lado in (-1, 1):
        def P(u, v, lado=lado):
            return c + Vector((v - 0.11, 0.018 * math.sin(math.pi * u) + 0.004, lado * (0.008 + u * 0.15)))
        superficie(P, 0.0, 1.0, 0.0, 0.22, 0.012, "libro", "sala", 0.011, familia="u", tinta=0.8, hueco=0.12)
        pts = [P(1.0, v) for v in [i / 20 * 0.22 for i in range(21)]]
        linea(remuestrear(pts, E.PASO), [Vector((0, 1, 0))] * len(remuestrear(pts, E.PASO)), "libro", "sala", 0.014, tinta=0.95, minimo=0.05)
    # vaso de lápices
    cv = Vector((-1.86, h, 1.05))
    revolucion([(0.0, 0.034, 0.034), (0.11, 0.038, 0.038)], TR(cv), "lapices", "sala", 0.016, 0.014, meridianos=0, tinta=0.85)
    for ang, inc in ((0.3, 0.12), (2.2, -0.18), (4.0, 0.2), (5.2, -0.1)):
        a = cv + Vector((0.015 * math.cos(ang), 0.02, 0.015 * math.sin(ang)))
        b = a + Vector((inc * 0.5 * math.cos(ang), 0.17, inc * 0.5 * math.sin(ang)))
        tubo([a, b], 0.0045, g="lapices", alto=0.013, k=2, capas=False, libres=(False, True), deshacer=0.03)
    # jarrón con ramas
    cj = Vector((-1.84, h, 0.72))
    revolucion([(0.0, 0.03, 0.03), (0.035, 0.046, 0.046), (0.085, 0.04, 0.04), (0.135, 0.018, 0.018), (0.17, 0.014, 0.014),
                (0.19, 0.021, 0.021)], TR(cj), "jarron", "sala", 0.014, 0.011, meridianos=8, tinta=0.6)
    for i in range(5):
        ang = i * 1.3 + 0.4
        base = cj + Vector((0, 0.18, 0))
        p1 = base + Vector((0.03 * math.cos(ang), 0.12, 0.03 * math.sin(ang)))
        p2 = base + Vector((0.08 * math.cos(ang), 0.26 + 0.04 * (i % 2), 0.08 * math.sin(ang)))
        p3 = base + Vector((0.13 * math.cos(ang + 0.3), 0.33 + 0.05 * (i % 3), 0.13 * math.sin(ang + 0.3)))
        tubo([base, p1, p2, p3], 0.0035, g="jarron", alto=0.012, k=2, capas=False, libres=(False, True), deshacer=0.06)
        for t in (0.45, 0.75):
            q = p1.lerp(p2, t) if t < 0.6 else p2.lerp(p3, t)
            r = q + Vector((0.04 * math.cos(ang + 1.2), 0.04, 0.04 * math.sin(ang + 1.2)))
            tubo([q, r], 0.0025, g="jarron", alto=0.01, k=1, capas=False, libres=(False, True), deshacer=0.03)


def estante():
    y = 1.6
    caja((-1.88, y, 0.55), (0.24, 0.03, 1.15), "estante", "sala", alto=A, caras=("y+", "y-", "x+"))
    for z in (0.12, 0.98):
        tubo([(X0, y - 0.2, z), (X0 + 0.1, y - 0.12, z), (X0 + 0.2, y - 0.02, z)], 0.01, g="estante", alto=A * 0.8, k=3)
    # libros: un par tumbados y unos cuantos de pie
    caja((-1.87, y + 0.04, 0.32), (0.2, 0.05, 0.28), "libro", "sala", alto=0.024, caras=("y+", "x+", "z+"), r_arista=0.004)
    caja((-1.87, y + 0.085, 0.33), (0.18, 0.04, 0.25), "libro", "sala", alto=0.022, yaw=0.12, caras=("y+", "x+", "z-"), r_arista=0.004)
    z = 0.62
    for i in range(6):
        w = rng.uniform(0.03, 0.045); hh = rng.uniform(0.18, 0.25)
        caja((-1.89, y + 0.015 + hh / 2, z + w / 2), (0.17, hh, w), "libro", "sala", alto=0.02, caras=("x+",),
             yaw=0.0, r_arista=0.0035, tinta=0.8)
        z += w + 0.004
    caja((-1.89, y + 0.13, z + 0.06), (0.17, 0.22, 0.035), "libro", "sala", alto=0.02, caras=("x+",), r_arista=0.0035,
         M=TR((0, 0, 0)) @ Matrix.Rotation(0.0, 4, "Z"))


# ================================================================== cama
def cama():
    xa, xb, za, zb = 0.9, 1.95, -2.52, -0.5
    for z, hp, nb in ((za, 1.05, 7), (zb, 0.78, 6)):
        for x in (xa, xb):
            tubo([(x, 0, z), (x, hp, z)], 0.02, g="cama", alto=A, libres=(True, False), deshacer=0.06)
            elipsoide(TR((x, hp + 0.02, z)), 0.026, 0.026, 0.026, "cama", "sala", 0.014, 0.01, tinta=0.9)
        # barandal superior curvo y barrotes
        tubo([(xa, hp - 0.04, z), ((xa + xb) / 2, hp + 0.05, z), (xb, hp - 0.04, z)], 0.014, g="cama", alto=A * 0.9)
        tubo([(xa, 0.4, z), (xb, 0.4, z)], 0.013, g="cama", alto=A * 0.9, k=3)
        for i in range(1, nb):
            x = xa + (xb - xa) * i / nb
            top = hp - 0.04 + 0.09 * math.sin(math.pi * i / nb)
            tubo([(x, 0.4, z), (x, top - 0.02, z)], 0.0075, g="cama", alto=A * 0.75, k=2, capas=False)
    for x in (xa, xb):
        tubo([(x, 0.34, za), (x, 0.34, zb)], 0.014, g="cama", alto=A * 0.9, k=3)
    caja(((xa + xb) / 2, 0.43, (za + zb) / 2), (xb - xa - 0.04, 0.16, zb - za - 0.06), "cama", "sala", alto=A * 0.9,
         caras=("z+",), aristas=False, tinta=0.6)
    # almohada
    elipsoide(TR(((xa + xb) / 2, 0.58, za + 0.24)), 0.36, 0.06, 0.16, "cama", "sala", 0.026, 0.02, tinta=0.65)
    # colcha: cubre el colchón y cae por el lado de la sala y por los pies, con pliegues
    yt = 0.53
    def P(u, v):
        # u: a lo largo de la cama (0 cabecero .. 1 pies + caída), v: de la pared (0) al borde de la sala y caída (1)
        z = za + 0.42 + u * (zb - za - 0.42)
        ancho = xb - xa
        if v < 0.72:
            x = xb - 0.03 - v / 0.72 * (ancho - 0.06)
            y = yt + 0.03 * math.sin(v * 9 + u * 3) * v
        else:
            w = (v - 0.72) / 0.28
            x = xa + 0.02 - 0.05 * w - 0.03 * math.sin(u * 2 * math.pi * 5) * w
            y = yt - w * (yt - 0.14)
        caida = smooth(0.85, 1.0, u)
        z += caida * 0.0
        pl = 0.02 * math.sin(u * 2 * math.pi * 4 + v * 3) * (0.3 + v)
        return Vector((x, y + pl * 0.5, z + pl))
    superficie(P, 0.0, 1.0, 0.0, 1.0, 0.03, "cama", "cama", A * 0.9, familia="u", tinta=0.7, hueco=0.12,
               fn_vol=lambda u, v: 0.25 * smooth(0.8, 1.0, v))
    superficie(P, 0.0, 1.0, 0.0, 1.0, 0.11, "cama", "cama", A * 0.8, familia="v", tinta=0.4, hueco=0.35)
    # embozo: sábana doblada bajo la almohada
    tubo([(xb - 0.04, yt + 0.035, za + 0.42), (xa + 0.03, yt + 0.035, za + 0.42)], 0.02, g="cama", alto=A * 0.85, k=4)


# ================================================================== puerta (marco y hoja abierta)
def puerta():
    x0, x1, y1, z = PUERTA["x0"], PUERTA["x1"], PUERTA["y1"], Z1
    caja((x0 - 0.05, (y1 + 0.1) / 2, z), (0.1, y1 + 0.1, 0.18), "puerta", "sala", alto=A * 0.5, caras=("x+", "z+", "z-"), tinta=0.42, hueco=0.35)
    caja((x1 + 0.05, (y1 + 0.1) / 2, z), (0.1, y1 + 0.1, 0.18), "puerta", "sala", alto=A * 0.5, caras=("x-", "z+", "z-"), tinta=0.42, hueco=0.35)
    caja(((x0 + x1) / 2, y1 + 0.05, z), (x1 - x0 + 0.2, 0.1, 0.18), "puerta", "sala", alto=A * 0.5, caras=("y-", "z+", "z-"), tinta=0.42, hueco=0.35)
    # hoja abierta hacia fuera unos 100°: bisagra en x1, se extiende hacia el espectador
    ang = math.radians(100)
    d = Vector((-math.cos(ang), 0, math.sin(ang)))
    bis = Vector((x1, 0, z + 0.09))
    ancho = x1 - x0 - 0.02
    c = bis + d * (ancho / 2) + Vector((0, (y1 - 0.02) / 2, 0))
    yaw = math.atan2(d.x, d.z) - math.pi / 2
    M = TR(c) @ RY(yaw)
    caja((0, 0, 0), (ancho, y1 - 0.02, 0.045), "puerta", "sala", alto=A * 0.5, caras=("z+", "z-", "x+", "x-"), M=M, tinta=0.38, r_arista=0.008, esp=A * 1.6, hueco=0.35)
    # cuarterones (en las dos caras) y pomo
    for cz in (0.026, -0.026):
        for (py, ph) in ((0.42, 0.55), (-0.38, 0.75)):
            pw = ancho * 0.32
            for px in (-ancho * 0.22, ancho * 0.22):
                q = [(px - pw / 2, py - ph / 2, cz), (px + pw / 2, py - ph / 2, cz), (px + pw / 2, py + ph / 2, cz), (px - pw / 2, py + ph / 2, cz), (px - pw / 2, py - ph / 2, cz)]
                for a, b in zip(q, q[1:]):
                    tubo([a, b], 0.006, g="puerta", alto=A * 0.8, k=2, capas=False, M=M, tinta=0.95)
    for cz in (0.045, -0.045):
        pk = M @ Vector((ancho * 0.42, -0.03 - (y1 - 0.02) / 2 + 0.95, cz * 1.6))
        elipsoide(TR(pk), 0.032, 0.032, 0.032, "puerta", "sala", 0.014, 0.009, tinta=1.0)
        tubo([M @ Vector((ancho * 0.42, -(y1 - 0.02) / 2 + 0.92, cz * 0.5)), pk], 0.01, g="puerta", alto=0.012, k=2, capas=False)


# ================================================================== aristas de la sala
def sala():
    esquinas = [(X0, Z0), (X1, Z0)]
    for x, z in esquinas:
        tubo([(x + (0.02 if x < 0 else -0.02), 0.0, z + 0.02), (x + (0.02 if x < 0 else -0.02), ALTO_SALA, z + 0.02)], 0.012,
             g="pared", alto=A, k=3, tinta=0.55, capas=False)
    for x in (X0, X1):
        tubo([(x + (0.02 if x < 0 else -0.02), ALTO_SALA - 0.02, Z0 + 0.02), (x + (0.02 if x < 0 else -0.02), ALTO_SALA - 0.02, Z1)],
             0.01, g="pared", alto=A, k=2, tinta=0.35, capas=False)
    tubo([(X0 + 0.02, ALTO_SALA - 0.02, Z0 + 0.02), (X1 - 0.02, ALTO_SALA - 0.02, Z0 + 0.02)], 0.01, g="pared", alto=A, k=2, tinta=0.35, capas=False)
    # rodapié: dos renglones a lo largo de cada pared
    for (a, b, n) in (((X0 + 0.01, Z0 + 0.01), (X1 - 0.01, Z0 + 0.01), (0, 0, 1)), ((X0 + 0.01, Z0 + 0.01), (X0 + 0.01, Z1), (1, 0, 0)),
                      ((X1 - 0.01, Z0 + 0.01), (X1 - 0.01, Z1), (-1, 0, 0))):
        for y in (0.04, 0.09):
            pts = remuestrear([Vector((a[0], y, a[1])), Vector((b[0], y, b[1]))], E.PASO)
            linea(pts, [Vector(n)] * len(pts), "pared", "sala", A * 0.85, tinta=0.45, hueco=0.3)
    # unos pocos renglones que se desvanecen en las paredes (el papel se adivina escrito)
    for i in range(14):
        pared = rng.choice(["fondo", "der", "izq"])
        y = rng.uniform(0.3, 2.6)
        L = rng.uniform(0.4, 1.3)
        if pared == "fondo":
            x = rng.uniform(X0 + 0.3, X1 - 0.3 - L)
            a, b, n = Vector((x, y, Z0 + 0.012)), Vector((x + L, y + rng.uniform(-0.05, 0.05), Z0 + 0.012)), Vector((0, 0, 1))
        elif pared == "der":
            zz = rng.uniform(-0.3, Z1 - 0.4 - L)
            a, b, n = Vector((X1 - 0.012, y, zz)), Vector((X1 - 0.012, y + rng.uniform(-0.05, 0.05), zz + L)), Vector((-1, 0, 0))
        else:
            zz = rng.uniform(VENT["z1"] + 0.1, Z1 - 0.3 - L)
            if y < 1.9:
                y = rng.uniform(1.95, 2.6)
            a, b, n = Vector((X0 + 0.012, y, zz)), Vector((X0 + 0.012, y, zz + L)), Vector((1, 0, 0))
        pts = remuestrear([a, b], E.PASO)
        m = len(pts)
        tt = [0.32 * max(0.0, math.sin(math.pi * k / (m - 1))) ** 1.5 for k in range(m)]
        linea(pts, [n] * m, rng.choice(["pared", "sueno", "silla_idiomas"]), "sala", A * 0.9, tintas=tt, hueco=0.35)


# ================================================================== la mujer
def mujer():
    M = TR(MUJER["pos"]) @ RY(MUJER["yaw"])
    # --- vestido: sólido de revolución con pliegues que se abren hacia el bajo
    perfil = [(0.06, 0.30, 0.27), (0.30, 0.26, 0.23), (0.60, 0.21, 0.18), (0.88, 0.165, 0.125), (1.02, 0.125, 0.093),
              (1.15, 0.14, 0.108), (1.25, 0.152, 0.116), (1.33, 0.158, 0.1), (1.375, 0.14, 0.082)]
    fase = [rng.uniform(0, 6.28) for _ in range(3)]
    def pliegues(th, y):
        amp = 0.085 * smooth(0.95, 0.15, y) + 0.012
        return 1 + amp * (0.6 * math.sin(9 * th + 1.6 * math.sin(3.1 * y + fase[0])) + 0.4 * math.sin(5 * th + fase[1] + 2 * y))
    fv = lambda th, y: 0.45 * smooth(0.2, 0.06, y)
    ft = lambda th, y: 1.0 - 0.4 * smooth(0.22, 0.06, y)
    revolucion(perfil, M, "vestido", "mujer_vestido", 0.036, 0.032, meridianos=16, pliegues=pliegues, tinta=0.9, hueco=0.08,
               fn_vol=fv, fn_tinta=ft)
    # cintura
    ce = [(math.sin(t) * 0.13, 1.02, math.cos(t) * 0.097) for t in [i / 16 * 2 * math.pi for i in range(17)]]
    tubo(ce, 0.006, g="vestido", rg="mujer_vestido", alto=0.022, k=2, capas=False, M=M, tinta=1.0)
    # --- brazos: mangas sueltas hasta el codo, antebrazos y manos entrelazadas delante
    for s in (-1, 1):
        tubo([(s * 0.155, 1.34, -0.01), (s * 0.2, 1.23, 0.01), (s * 0.215, 1.1, 0.04)], 0.05, 0.072, g="vestido",
             rg="mujer", alto=0.026, libres=(False, True), deshacer=0.05, M=M)
        tubo([(s * 0.205, 1.1, 0.05), (s * 0.15, 1.04, 0.12), (s * 0.06, 1.0, 0.155)], 0.026, 0.02, g="mujer", rg="mujer",
             alto=0.02, M=M, tinta=0.85)
        tubo([(s * 0.06, 1.0, 0.155), (-s * 0.0, 0.985, 0.172), (-s * 0.045, 0.975, 0.165)], 0.02, 0.014, g="mujer",
             rg="mujer", alto=0.014, M=M, libres=(False, True), deshacer=0.03, tinta=0.9)
    # pies asomando bajo el vestido
    for s in (-1, 1):
        tubo([(s * 0.07, 0.03, 0.04), (s * 0.085, 0.025, 0.17)], 0.03, 0.022, g="mujer", rg="mujer", alto=0.02, M=M, capas=False)
    # cuello
    tubo([(0, 1.35, -0.005), (0, 1.47, 0.018)], 0.041, 0.038, g="mujer", rg="mujer", alto=0.018, M=M, tinta=0.7)
    # --- cabeza: girada hacia la ventana y alzada
    cy, cp = MUJER.get("cabeza", (-0.62, -0.42))
    MC = M @ TR((0, 1.47, 0.015)) @ RY(cy) @ RX(cp) @ TR((0, 0.09, 0.012))
    rx, ry, rz = 0.071, 0.104, 0.09
    def ft_cara(th, y):
        frente = math.cos(th) > 0.45 and -0.09 < y < 0.07
        return 0.05 if frente else 0.7
    elipsoide(MC, rx, ry, rz, "rostro", "mujer", 0.016, 0.012, fn_tinta=ft_cara, hueco=0.1)
    rasgos(MC, rx, ry, rz)
    pelo(M, MC, rx, ry, rz)


def sobre_cara(MC, rx, ry, rz, x, y, relieve=0.0):
    q = 1 - (x / rx) ** 2 - (y / ry) ** 2
    z = rz * math.sqrt(max(q, 0.0)) + 0.002 + relieve
    n = Vector((x / rx ** 2, y / ry ** 2, z / rz ** 2)).normalized()
    return MC @ Vector((x, y, z)), (MC.to_3x3() @ n).normalized()


def rasgos(MC, rx, ry, rz):
    """Rasgos del rostro trazados con letras diminutas (bucles 'e', 'l', 'o'), como el plumín del boceto:
    cejas, párpados y pestañas, iris, nariz, labios y óvalo. Dos pasadas casi superpuestas = trazo más firme."""
    def trazo(puntos2d, alto=0.013, relieve=None, pasadas=1, tinta=1.0):
        for k in range(pasadas):
            P, N = [], []
            for (x, y) in puntos2d:
                r = relieve(x, y) if relieve else 0.0
                p, n = sobre_cara(MC, rx, ry, rz, x + k * 0.0012, y + k * 0.0008, r + 0.001 * k)
                P.append(p); N.append(n)
            P = catmull(P, 0.003)
            N = [sobre_cara(MC, rx, ry, rz, 0, 0)[1]] * len(P) if len(P) else []
            # normal por punto: la de la superficie más cercana (aprox.: la del punto 2D interpolado)
            N2 = []
            for i in range(len(P)):
                f = i / max(1, len(P) - 1)
                j = min(len(puntos2d) - 2, int(f * (len(puntos2d) - 1)))
                g = f * (len(puntos2d) - 1) - j
                x = puntos2d[j][0] * (1 - g) + puntos2d[j + 1][0] * g
                y = puntos2d[j][1] * (1 - g) + puntos2d[j + 1][1] * g
                N2.append(sobre_cara(MC, rx, ry, rz, x, y)[1])
            linea(P, N2, "trazo", "mujer_rasgos", alto * 0.19, tinta=tinta, hueco=0.0, vol=0.0, minimo=0.004)
    nariz = lambda x, y: 0.018 * math.exp(-(x * x) / 0.00012) * smooth(0.012, -0.02, y) * smooth(-0.05, -0.034, y)
    for s in (-1, 1):
        trazo([(s * 0.014, 0.025), (s * 0.026, 0.0295), (s * 0.038, 0.029), (s * 0.047, 0.023)], alto=0.007, tinta=0.55)  # ceja
        trazo([(s * 0.011, 0.002), (s * 0.019, 0.01), (s * 0.03, 0.012), (s * 0.04, 0.008), (s * 0.046, 0.002)],
              alto=0.011, tinta=0.7)                                                                       # párpado superior
        trazo([(s * 0.040, 0.008), (s * 0.046, 0.004), (s * 0.051, 0.0065)], alto=0.008, tinta=0.7)          # remate (pestaña)
        trazo([(s * 0.015, 0.0), (s * 0.028, -0.004), (s * 0.042, 0.0)], alto=0.006, tinta=0.4)              # párpado inferior
        trazo([(s * 0.024, 0.009), (s * 0.026, 0.004), (s * 0.03, 0.002), (s * 0.034, 0.005), (s * 0.035, 0.01)],
              alto=0.011, tinta=0.9)                                                                       # iris (mira arriba)
        trazo([(s * 0.028, 0.0075), (s * 0.0295, 0.0055), (s * 0.031, 0.0075)], alto=0.009, tinta=0.95)     # pupila: ojos abiertos
        ovalo = [(s * 0.066, 0.02), (s * 0.064, -0.025), (s * 0.054, -0.062), (s * 0.034, -0.09), (s * 0.012, -0.102)]
        if s < 0:
            ovalo = [(s * 0.063, -0.03)] + ovalo[2:]                                                       # lado iluminado: sin sien
        trazo(ovalo, alto=0.01, tinta=0.6 if s > 0 else 0.3)                                               # óvalo
    # nariz asimétrica: caballete y aleta en el lado de sombra, apenas una fosa en el de luz
    trazo([(0.008, -0.002), (0.009, -0.018), (0.010, -0.031), (0.007, -0.038)], relieve=nariz, alto=0.007, tinta=0.45)
    trazo([(-0.004, -0.044), (0.001, -0.046), (0.006, -0.045), (0.011, -0.041)], relieve=nariz, alto=0.007, tinta=0.65)
    trazo([(-0.010, -0.041), (-0.006, -0.044)], alto=0.006, tinta=0.4)
    # boca entreabierta: labio superior leve, comisura partida (lo más oscuro), sombra del labio inferior
    trazo([(-0.014, -0.0595), (-0.006, -0.0565), (-0.002, -0.0575), (0.0, -0.0565), (0.002, -0.0575), (0.006, -0.0565), (0.014, -0.0595)],
          alto=0.008, tinta=0.55)
    trazo([(-0.015, -0.060), (-0.005, -0.0615), (-0.0012, -0.061)], alto=0.008, tinta=0.95)
    trazo([(0.0012, -0.061), (0.005, -0.0615), (0.015, -0.060)], alto=0.008, tinta=0.95)
    trazo([(-0.007, -0.0685), (0.0, -0.0705), (0.007, -0.0685)], alto=0.006, tinta=0.4)
    trazo([(-0.006, -0.082), (0.0, -0.084), (0.006, -0.082)], alto=0.006, tinta=0.35)                      # barbilla


def pelo(M, MC, rx, ry, rz):
    """Mechones ondulados: nacen en el cuero cabelludo, rodean la cabeza dejando libre la cara y caen por la
    espalda y sobre los hombros hasta la cintura. Coordenadas locales de la mujer (M) salvo la raíz (MC)."""
    Mi = M.inverted()
    def en_craneo(phi, e, k=1.06):
        # phi: 0 = frente, e: elevación (-1..1)
        c = math.cos(e * math.pi / 2)
        return Mi @ (MC @ Vector((math.sin(phi) * rx * c * k, math.sin(e * math.pi / 2) * ry * k, math.cos(phi) * rz * c * k)))
    def r_cuerpo(phi_l, y):
        rxb, rzb = (0.17, 0.115) if y < 1.38 else (0.075, 0.07)
        return 1.0 / math.sqrt((math.sin(phi_l) / rxb) ** 2 + (math.cos(phi_l) / rzb) ** 2)
    N_MECHONES = 110
    for i in range(N_MECHONES):
        phi0 = rng.uniform(0.18, 2 * math.pi - 0.18)
        if phi0 > math.pi:
            phi0 -= 2 * math.pi            # -pi..pi, 0 = frente
        frontal = abs(phi0) < 0.5 * math.pi
        e0 = rng.uniform(0.72, 0.98) if frontal else rng.uniform(0.05, 0.95)
        # 1) sobre el cráneo hacia abajo, apartándose de la cara
        ctrl = []
        destino_phi = math.copysign(max(abs(phi0), rng.uniform(0.5, 0.85) * math.pi), phi0 if phi0 != 0 else 1)
        volumen = rng.uniform(0.02, 0.1)
        for k in range(7):
            t = k / 6
            phi = phi0 + (destino_phi - phi0) * smooth(0, 1, t * (3.0 if frontal else 1.3))
            e = e0 + (-0.35 - e0) * t
            if abs(phi) < 0.56 * math.pi and e < 0.78:
                phi = math.copysign(0.56 * math.pi, phi if phi != 0 else 1)   # nunca sobre el rostro
            ctrl.append(en_craneo(phi, e, 1.07 + volumen * t))
        # 2) cae desde el cráneo sin estrecharse en la nuca: radio inicial = el de la cabeza; se abre en abanico
        #    hacia abajo, se apoya en hombros y espalda y algunos mechones caen por delante de los hombros
        ult = ctrl[-1]
        phi_l = math.atan2(ult.x, ult.z) + rng.uniform(-0.12, 0.12)
        r_ini = math.hypot(ult.x, ult.z) + rng.uniform(0.0, 0.02)
        lado = abs(math.sin(phi_l)) > 0.7 and rng.random() < 0.2
        phi_obj = math.copysign(rng.uniform(0.55, 1.05), phi_l)
        deriva = rng.uniform(-0.25, 0.25)
        y_fin = rng.uniform(0.92, 1.2) if not lado else rng.uniform(1.0, 1.18)
        amp = rng.uniform(0.012, 0.04)
        lam = rng.uniform(0.09, 0.17)
        fase = rng.uniform(0, 6.28)
        abanico = rng.uniform(0.02, 0.2)
        extra = rng.uniform(0.012, 0.05)
        y = ult.y
        while y > y_fin:
            y -= 0.03
            caida = ult.y - y
            r = max(r_cuerpo(phi_l, y) + extra, r_ini) + abanico * caida * caida * 2.0
            if lado and y < 1.37:
                if abs(phi_l) > abs(phi_obj):
                    phi_l -= math.copysign(0.035, phi_l)
                r = r_cuerpo(phi_l, y) + extra * 0.6 + 0.02
            else:
                phi_l += deriva * 0.03
            tang = Vector((math.cos(phi_l), 0, -math.sin(phi_l)))
            ond = amp * min(1.0, caida / 0.25) * math.sin(caida / lam * 2 * math.pi + fase)
            ctrl.append(Vector((math.sin(phi_l) * r, y, math.cos(phi_l) * r)) + tang * ond)
        pts = catmull([M @ p for p in ctrl])
        if len(pts) < 3:
            continue
        cen = M @ Vector((0, 0, 0))
        nor = []
        for p in pts:
            q = M.inverted() @ p
            n = Vector((q.x, 0.0 if q.y < 1.45 else (q.y - 1.56) * 0.8, q.z))
            nor.append((M.to_3x3() @ n).normalized() if n.length > 1e-6 else Vector((0, 1, 0)))
        m = len(pts)
        vol = [0.06 + 0.5 * smooth(0.75, 1.0, k / (m - 1)) for k in range(m)]
        ti = [rng.uniform(0.34, 0.6) - 0.25 * smooth(0.8, 1.0, k / (m - 1)) for k in range(m)]
        # la cara queda despejada: un mechón que pase por delante del rostro apenas deja tinta
        MCi = MC.inverted()
        for k, p in enumerate(pts):
            q = MCi @ p
            if q.z > 0 and abs(q.x) < rx * 0.8 and -0.09 < q.y < 0.04:
                ti[k] *= 0.25
        linea(pts, nor, "pelo", "mujer_pelo", rng.uniform(0.022, 0.029), tintas=ti, vols=vol, hueco=0.25 if frontal else 0.12)


# ================================================================== cáscara (Blender)
def cascara():
    bm = bmesh.new()
    def caja_bm(c, t):
        # c, t en Godot -> Blender (x, -z, y)
        cb = Vector((c[0], -c[2], c[1])); tb = Vector((t[0], t[2], t[1]))
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((v.co.x * tb.x, v.co.y * tb.y, v.co.z * tb.z)) + cb
    g = 0.1
    caja_bm(((X0 + X1) / 2, -g / 2, (Z0 + Z1) / 2 + 0.6), (X1 - X0 + 2 * g + 4, g, Z1 - Z0 + 2 * g + 6))   # suelo amplio (pasillo)
    caja_bm(((X0 + X1) / 2, ALTO_SALA + g / 2, (Z0 + Z1) / 2), (X1 - X0 + 2 * g, g, Z1 - Z0 + 2 * g))       # techo
    caja_bm(((X0 + X1) / 2, ALTO_SALA / 2, Z0 - g / 2), (X1 - X0 + 2 * g, ALTO_SALA, g))                     # fondo
    caja_bm((X1 + g / 2, ALTO_SALA / 2, (Z0 + Z1) / 2), (g, ALTO_SALA, Z1 - Z0 + 2 * g))                      # derecha
    # izquierda con hueco de ventana
    xw = X0 - g / 2
    caja_bm((xw, ALTO_SALA / 2, (Z0 - g + VENT["z0"]) / 2), (g, ALTO_SALA, VENT["z0"] - Z0 + g))
    caja_bm((xw, ALTO_SALA / 2, (VENT["z1"] + Z1 + g) / 2), (g, ALTO_SALA, Z1 + g - VENT["z1"]))
    caja_bm((xw, VENT["y0"] / 2, (VENT["z0"] + VENT["z1"]) / 2), (g, VENT["y0"], VENT["z1"] - VENT["z0"]))
    caja_bm((xw, (VENT["y1"] + ALTO_SALA) / 2, (VENT["z0"] + VENT["z1"]) / 2), (g, ALTO_SALA - VENT["y1"], VENT["z1"] - VENT["z0"]))
    # pared del espectador con hueco de puerta
    zp = Z1 + g / 2
    caja_bm(((X0 - g + PUERTA["x0"] - 0.1) / 2, ALTO_SALA / 2, zp), (PUERTA["x0"] - 0.1 - X0 + g, ALTO_SALA, g))
    caja_bm(((PUERTA["x1"] + 0.1 + X1 + g) / 2, ALTO_SALA / 2, zp), (X1 + g - PUERTA["x1"] - 0.1, ALTO_SALA, g))
    caja_bm(((PUERTA["x0"] + PUERTA["x1"]) / 2, (PUERTA["y1"] + 0.1 + ALTO_SALA) / 2, zp),
            (PUERTA["x1"] - PUERTA["x0"] + 0.2, ALTO_SALA - PUERTA["y1"] - 0.1, g))
    me = bpy.data.meshes.new("cascara")
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new("cascara", me)
    mat = bpy.data.materials.new("papel_sala")
    mat.diffuse_color = (0.95, 0.91, 0.85, 1)
    me.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    # UV simples (proyección cúbica) para que el glTF lleve UV
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def vistas(cascara_ob):
    import bpy
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "OBJECT"
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.display.shading.show_backface_culling = True
    for ob in sc.objects:
        if ob.type == "CURVE":
            ob.color = (0.32, 0.19, 0.09, 1)
    cascara_ob.color = (0.95, 0.91, 0.85, 1)
    cam_d = bpy.data.cameras.new("cam"); cam_d.lens_unit = "FOV"; cam_d.angle = math.radians(70)
    cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
    os.makedirs(VISTAS, exist_ok=True)
    def toma(nombre, pos, mira):
        p = E.a_blender(pos); m = E.a_blender(mira)
        cam.location = p
        cam.rotation_euler = (m - p).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(VISTAS, "blender_" + nombre + ".png")
        bpy.ops.render.render(write_still=True)
    toma("umbral", (0.25, 1.6, 3.7), (-1.0, 1.35, -1.3))
    toma("mujer", (-0.9, 1.45, 0.4), (0.15, 1.2, -1.05))
    toma("cara", (-0.25, 1.62, -0.55), (0.12, 1.6, -1.02))
    toma("planta", (0.0, 7.5, -0.2), (0.0, 0.0, -0.21))


def principal():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    ventana(); cortinas(); mesa(); estante(); cama(); puerta(); sala(); mujer()
    extra = {"sala": {"x": [X0, X1], "z": [Z0, Z1], "alto": ALTO_SALA}, "ventana": VENT, "puerta": PUERTA,
             "silla": {"pos": list(SILLA["pos"]), "yaw": SILLA["yaw"]},
             "mujer": {"pos": list(MUJER["pos"]), "yaw": MUJER["yaw"]},
             "sol_hacia_luz": list(SOL_DIR), "inicio": [0.25, 0.0, 2.9]}
    E.escribir_guia(os.path.join(DEST, "habitacion_guia.json"), extra)
    por_g = {}
    for l in E.LINEAS:
        por_g[l["rg"]] = por_g.get(l["rg"], 0) + len(l["p"])
    print("PUNTOS_POR_GRUPO", por_g)
    ob = cascara()
    E.objetos_blender("escritura")
    os.makedirs(os.path.join(AQUI, "fuente_blender"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "fuente_blender", "habitacion.blend"))
    # glTF solo de la cáscara
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(DEST, "habitacion_cascara.glb"), use_selection=True,
                              export_format="GLB", export_apply=True)
    if "--sin_vistas" not in sys.argv:
        vistas(ob)
    print("HABITACION_OK")


if __name__ == "__main__":
    principal()
