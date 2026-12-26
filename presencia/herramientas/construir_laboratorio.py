# -*- coding: utf-8 -*-
"""Construye el laboratorio de Inciso en Blender y exporta los GLB para Godot.

Uso (desde la carpeta Inciso_GOAT_01):
  blender --background --python-exit-code 1 --python herramientas/construir_laboratorio.py

Genera:
  modelos/laboratorio.blend, modelos/criaturas.blend (editables)
  proyecto/assets/modelos/laboratorio.glb   sala estatica + colisiones + marcadores
  proyecto/assets/modelos/libro_abierto.glb  libro del banco
  proyecto/assets/modelos/capullo.glb        capullo con libro (animacion "latido")
  proyecto/assets/modelos/patas.glb          fragmento de patas (animacion "asomar")
  proyecto/assets/modelos/cola.glb           seccion de cola (animacion "deslizar")

Coordenadas Blender: X este, Y norte, Z arriba, metros. En Godot: (x, z, -y).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import inciso_materiales as IM  # noqa: E402
import inciso_util as U  # noqa: E402

R = random.Random(1907)
RAIZ = U.RAIZ
GLB = os.path.join(RAIZ, "proyecto", "assets", "modelos")
BLEND = os.path.join(RAIZ, "modelos")

# Dimensiones de la sala
SX, SY, H = 3.0, 2.6, 3.0
BANCO_Z = 0.94          # altura del tablero
LIBRO_POS = (0.0, 1.95, BANCO_Z)


# ---------------------------------------------------------------------------
# Acumulador por material
# ---------------------------------------------------------------------------
class Grupos:
    def __init__(self, M):
        self.M = M
        self.g = {}

    def add(self, clave, bm, uv=0.5, rot=False):
        if clave not in self.g:
            self.g[clave] = bmesh.new()
        U.uv_caja(bm, uv, rot, R.random())
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        bm.free()
        self.g[clave].from_mesh(me)
        bpy.data.meshes.remove(me)

    def volcar(self, col, prefijo="Lab"):
        obs = []
        for clave, bm in self.g.items():
            me = bpy.data.meshes.new(f"{prefijo}_{clave}")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(self.M[clave])
            U.aplicar_sombreado(me, 35.0)
            ob = bpy.data.objects.new(f"{prefijo}_{clave}", me)
            col.objects.link(ob)
            obs.append(ob)
        self.g = {}
        return obs


def torno(perfil, seg=24, centro=(0, 0, 0), tapa_inf=True, tapa_sup=False):
    """Superficie de revolucion alrededor de Z a partir de [(r, z), ...]."""
    bm = bmesh.new()
    anillos = []
    for r, z in perfil:
        anillo = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            anillo.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        anillos.append(anillo)
    for i in range(len(anillos) - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            bm.faces.new((anillos[i][j], anillos[i][j2], anillos[i + 1][j2], anillos[i + 1][j]))
    if tapa_inf:
        bm.faces.new(list(reversed(anillos[0])))
    if tapa_sup:
        bm.faces.new(anillos[-1])
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return bm


def perfil_extruido(pts_xz, y0, y1):
    """Extruye un poligono del plano XZ entre y0 e y1."""
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts_xz]
    b = [bm.verts.new((x, y1, z)) for x, z in pts_xz]
    n = len(pts_xz)
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(n):
        i2 = (i + 1) % n
        bm.faces.new((a[i], a[i2], b[i2], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rastro(puntos, z, anchos, alto=0.004, seg_ancho=4):
    """Rastro organico de tinta: cinta lenticular discontinua + goterones aplastados."""
    bm = _rastro_cinta(puntos, z, anchos, alto, seg_ancho)
    rnd = random.Random(int(puntos[0][0] * 1000) ^ int(puntos[-1][1] * 1000))
    for i, p in enumerate(puntos):
        if rnd.random() < 0.55:
            w = anchos[i] * rnd.uniform(0.8, 2.2) + 0.006
            off = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)) * anchos[i] * 1.5
            gb = U.esfera((p[0] + off.x, p[1] + off.y, z), w, (1.0, rnd.uniform(0.6, 1.0), 0.12), 1)
            me = bpy.data.meshes.new("g"); gb.to_mesh(me); gb.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    return bm


def _rastro_cinta(puntos, z, anchos, alto=0.004, seg_ancho=4):
    bm = bmesh.new()
    pts = [Vector((p[0], p[1], z)) for p in puntos]
    filas = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        nrm = Vector((-t.y, t.x, 0))
        w = anchos[i]
        fila = []
        for k in range(seg_ancho + 1):
            s = -1 + 2 * k / seg_ancho
            h = alto * (1 - s * s) * (0.6 + 0.4 * min(1.0, w / 0.04))
            fila.append(bm.verts.new(p + nrm * (s * w) + Vector((0, 0, h + 0.0005))))
        filas.append(fila)
    for i in range(len(filas) - 1):
        for k in range(seg_ancho):
            bm.faces.new((filas[i][k], filas[i][k + 1], filas[i + 1][k + 1], filas[i + 1][k]))
    return bm


def camino(p0, p1, n, amp, semilla):
    rnd = random.Random(semilla)
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    nrm = Vector((-d.y, d.x)).normalized()
    fase = rnd.uniform(0, 6)
    out = []
    for i in range(n):
        t = i / (n - 1)
        off = amp * (math.sin(t * 7 + fase) * 0.6 + math.sin(t * 17 + fase * 2) * 0.3)
        q = p0 + d * t + nrm * off
        out.append((q.x, q.y))
    return out


def anchos_rastro(n, w, semilla):
    w *= 0.6
    rnd = random.Random(semilla)
    out = []
    for i in range(n):
        t = i / (n - 1)
        fin = min(1.0, t * 6, (1 - t) * 6)
        hueco = 0.15 if rnd.random() < 0.25 else 1.0     # rastro interrumpido
        out.append(max(0.002, w * hueco * (0.35 + 0.65 * abs(math.sin(i * 0.9 + rnd.random() * 3))) * fin))
    return out


def gota_colgante(x, y, ztop, largo, r=0.006):
    """Gota alargada colgando (tinta blanca que chorrea)."""
    perfil = [(0.0001, ztop - largo - r), (r * 0.9, ztop - largo - r * 0.3), (r * 0.6, ztop - largo + r),
              (r * 0.35, ztop - largo * 0.5), (r * 0.5, ztop - 0.002), (r * 0.9, ztop)]
    return torno(perfil, 8, (x, y, 0), tapa_inf=False, tapa_sup=True)


# ---------------------------------------------------------------------------
# Piezas
# ---------------------------------------------------------------------------

def sala(G):
    # Suelo y techo
    G.add("suelo", U.caja((0, 0, -0.05), (2 * SX + 0.4, 2 * SY + 0.4, 0.1), 0), uv=3.0)
    G.add("techo", U.caja((0, 0, H + 0.04), (2 * SX + 0.4, 2 * SY + 0.4, 0.08), 0), uv=2.0, rot=True)
    # Vigas
    for x in (-2.1, -0.8, 0.5, 1.8):
        G.add("techo", U.caja((x, 0, H - 0.1), (0.16, 2 * SY, 0.2), 0.01), uv=2.0, rot=False)
    # Paredes (cajas gruesas; la cara interior esta en +-SX / +-SY)
    G.add("pared", U.caja((0, SY + 0.1, H / 2), (2 * SX + 0.4, 0.2, H), 0), uv=(4.0, 3.0))
    G.add("pared", U.caja((-SX - 0.1, 0, H / 2), (0.2, 2 * SY + 0.4, H), 0), uv=(4.0, 3.0))
    G.add("pared", U.caja((SX + 0.1, 0, H / 2), (0.2, 2 * SY + 0.4, H), 0), uv=(4.0, 3.0))
    # Pared sur con hueco de puerta (x 0.8..1.8, z 0..2.1)
    G.add("pared", U.caja(((-SX - 0.2 + 0.8) / 2, -SY - 0.1, H / 2), (0.8 + SX + 0.2, 0.2, H), 0), uv=(4.0, 3.0))
    G.add("pared", U.caja(((1.8 + SX + 0.2) / 2, -SY - 0.1, H / 2), (SX + 0.2 - 1.8, 0.2, H), 0), uv=(4.0, 3.0))
    G.add("pared", U.caja((1.3, -SY - 0.1, (2.1 + H) / 2), (1.0, 0.2, H - 2.1), 0), uv=(4.0, 3.0))
    # Pilastras de ladrillo en esquinas y zocalo de humedad irregular
    for x, y in ((-SX + 0.12, SY - 0.12), (SX - 0.12, SY - 0.12), (-SX + 0.12, -SY + 0.12), (SX - 0.12, -SY + 0.12)):
        G.add("pared", U.caja((x, y, H / 2), (0.3, 0.3, H), 0.02), uv=(4.0, 3.0))
    # Puerta: marco de madera, hoja con tablones y herrajes
    for x in (0.83, 1.77):
        G.add("madera_mueble", U.caja((x, -SY + 0.02, 1.07), (0.08, 0.14, 2.14), 0.01), uv=1.0, rot=True)
    G.add("madera_mueble", U.caja((1.3, -SY + 0.02, 2.12), (1.02, 0.14, 0.1), 0.01), uv=1.0)
    for i in range(6):
        x = 0.9 + 0.8 / 6 * (i + 0.5)
        G.add("madera_mueble", U.caja((x, -SY - 0.02, 1.04), (0.128, 0.05, 2.06), 0.006), uv=1.0, rot=True)
    for z in (0.35, 1.0, 1.75):
        G.add("hierro", U.caja((1.3, -SY + 0.012, z), (0.84, 0.012, 0.07), 0.003), uv=0.5)
        for x in (0.95, 1.65):
            G.add("hierro", U.esfera((x, -SY + 0.02, z), 0.012, (1, 0.6, 1), 1), uv=0.3)
    G.add("hierro", U.cilindro((1.62, -SY + 0.02, 1.05), (1.62, -SY + 0.09, 1.05), 0.012, seg=10), uv=0.3)
    G.add("hierro", U.toro((1.62, -SY + 0.1, 1.0), 0.05, 0.008, 'Y', 20, 6), uv=0.3)


def banco(G):
    x0, x1, y0, y1 = -1.3, 1.3, 1.62, 2.42
    # Tablero de 4 tablones con juntas y alturas ligeramente distintas
    anchos = [0.21, 0.19, 0.2, 0.2]
    y = y0
    for i, w in enumerate(anchos):
        dz = R.uniform(-0.003, 0.003)
        G.add("madera_banco", U.caja(((x0 + x1) / 2, y + w / 2, BANCO_Z - 0.04 + dz),
                                     (x1 - x0, w - 0.006, 0.08), 0.008, rot_z=R.uniform(-0.004, 0.004)), uv=2.0)
        y += w
    # Patas, travesanos y faldon
    for x in (x0 + 0.08, x1 - 0.08):
        for yy in (y0 + 0.08, y1 - 0.08):
            G.add("madera_banco", U.caja((x, yy, (BANCO_Z - 0.08) / 2), (0.1, 0.1, BANCO_Z - 0.08), 0.008), uv=2.0, rot=True)
        G.add("madera_banco", U.caja((x, (y0 + y1) / 2, 0.18), (0.07, y1 - y0 - 0.16, 0.08), 0.006), uv=2.0)
    G.add("madera_banco", U.caja(((x0 + x1) / 2, y0 + 0.04, BANCO_Z - 0.14), (x1 - x0 - 0.1, 0.03, 0.12), 0.006), uv=2.0)
    # Balda inferior con cajas y libros viejos
    G.add("madera_banco", U.caja(((x0 + x1) / 2, (y0 + y1) / 2 + 0.05, 0.23), (x1 - x0 - 0.24, y1 - y0 - 0.25, 0.03), 0.005), uv=2.0)
    for i in range(5):
        cx = -1.0 + i * 0.25 + R.uniform(-0.03, 0.03)
        libro_cerrado(G, (cx, 2.05, 0.245), R.uniform(0.15, 0.2), R.uniform(0.22, 0.26), R.uniform(0.04, 0.07),
                      R.uniform(-0.3, 0.3), tumbado=True)
    caja_madera(G, (0.6, 2.0, 0.245), (0.42, 0.34, 0.24))
    # Trasera y baldas de pared con mensulas
    G.add("madera_banco", U.caja((-0.1, 2.5, 1.12), (2.3, 0.025, 0.36), 0.005), uv=2.0)
    for zb in (1.55, 1.95):
        G.add("madera_banco", U.caja((-0.1, 2.44, zb), (2.2, 0.3, 0.03), 0.006), uv=2.0)
        for xm in (-1.0, 0.0, 0.85):
            bm = perfil_extruido([(xm - 0.01, zb - 0.015), (xm + 0.01, zb - 0.015), (xm + 0.01, zb - 0.2), (xm - 0.01, zb - 0.2)],
                                 2.59, 2.32)
            G.add("hierro", bm, uv=0.3)
            G.add("hierro", U.cilindro((xm, 2.32, zb - 0.02), (xm, 2.56, zb - 0.19), 0.007, seg=6), uv=0.3)
    # Objetos de las baldas
    for i in range(7):
        libro_cerrado(G, (-1.05 + i * 0.07, 2.47, 1.565), 0.055, 0.2, R.uniform(0.25, 0.3), R.uniform(-0.05, 0.05),
                      tumbado=False)
    for x in (-0.45, -0.3, -0.12, 0.15, 0.32, 0.6, 0.78):
        frasco(G, (x + R.uniform(-0.02, 0.02), 2.45 + R.uniform(-0.03, 0.03), 1.565), R.uniform(0.035, 0.06),
               R.uniform(0.1, 0.2), R.choice(["liquido", "liquido_ambar", "tinta", None]))
    for i in range(4):
        libro_cerrado(G, (0.55 + i * 0.12, 2.45, 1.965), 0.17, 0.24, 0.06, R.uniform(-0.4, 0.4), tumbado=True,
                      apilar=i)
    for x in (-0.95, -0.75, -0.2, 0.05):
        frasco(G, (x, 2.46, 1.965), R.uniform(0.04, 0.07), R.uniform(0.14, 0.24), R.choice(["liquido", "liquido_ambar"]))
    caja_madera(G, (-0.5, 2.45, 1.965), (0.26, 0.22, 0.16))


def objetos_banco(G):
    z = BANCO_Z
    # Frascos sobre la mesa (como la referencia 02)
    frasco(G, (-0.46, 2.12, z), 0.055, 0.2, "liquido", tinta_rebosa=True)
    frasco(G, (-0.6, 2.28, z), 0.04, 0.15, "liquido_ambar")
    frasco(G, (0.52, 2.25, z), 0.045, 0.24, "tinta")
    frasco(G, (0.36, 2.32, z), 0.03, 0.11, None)
    # Cubo de madera con herramientas
    G.add("madera_mueble", torno([(0.07, 0), (0.08, 0.13), (0.075, 0.13), (0.065, 0.01)], 18, (-0.22, 2.3, z),
                                  tapa_inf=True), uv=0.4)
    for i in range(4):
        a = i * 1.6
        p0 = (-0.22 + 0.03 * math.cos(a), 2.3 + 0.03 * math.sin(a), z + 0.02)
        p1 = (p0[0] + 0.05 * math.cos(a), p0[1] + 0.05 * math.sin(a), z + 0.24 + R.uniform(0, 0.05))
        G.add("madera_mueble" if i % 2 else "hierro", U.cilindro(p0, p1, 0.008, seg=8), uv=0.3)
    # Tipos sueltos delante a la izquierda + caja de tipos a la derecha
    letras = "aeinorstlucdmpqvbfghjyzAENRL"
    for i in range(13):
        tipo(G, (-0.42 + R.uniform(-0.12, 0.16), 1.74 + R.uniform(-0.04, 0.08), z), R.choice(letras),
             R.uniform(0, 6.28), tumbado=R.random() < 0.3)
    caja_tipos(G, (0.78, 2.0, z))
    # Mortero, maza y cuchilla
    G.add("ceramica", torno([(0.05, 0), (0.075, 0.02), (0.085, 0.08), (0.075, 0.085), (0.06, 0.03), (0.0, 0.025)],
                             20, (0.98, 1.78, z), tapa_inf=True), uv=0.3)
    G.add("ceramica", U.cilindro((0.96, 1.79, z + 0.04), (1.02, 1.74, z + 0.17), 0.014, 0.02, seg=10), uv=0.3)
    G.add("madera_mueble", U.caja((0.42, 1.72, z + 0.03), (0.12, 0.06, 0.06), 0.008, rot_z=0.4), uv=0.3)
    G.add("madera_mueble", U.cilindro((0.42, 1.72, z + 0.03), (0.6, 1.8, z + 0.02), 0.012, seg=8), uv=0.3)
    G.add("hierro", U.caja((0.24, 1.8, z + 0.003), (0.14, 0.03, 0.004), 0.001, rot_z=-0.6), uv=0.2)
    G.add("madera_mueble", U.caja((0.15, 1.87, z + 0.01), (0.09, 0.022, 0.02), 0.004, rot_z=-0.6), uv=0.2)
    # Papeles sobre el banco
    for i in range(4):
        papel(G, (R.uniform(-0.9, 0.8), R.uniform(1.75, 2.3), z + 0.002), R.uniform(0.15, 0.22), R.uniform(0.2, 0.28),
              R.uniform(0, 6.28), 0.004)
    # Tinta blanca: charco delante del libro y chorreo por el canto del banco
    pts = camino((0.05, 1.82), (0.2, 1.63), 12, 0.02, 5)
    G.add("tinta", rastro(pts, z, anchos_rastro(12, 0.035, 5), 0.005), uv=0.3)
    G.add("tinta", U.esfera((0.1, 1.86, z), 0.05, (1.0, 0.7, 0.07), 2), uv=0.3)
    for k, (x, L) in enumerate([(0.19, 0.06), (0.22, 0.14), (0.17, 0.03), (0.25, 0.09)]):
        G.add("tinta", gota_colgante(x, 1.615, z - 0.005, L, 0.0035 + 0.001 * (k % 2)), uv=0.3)
    G.add("tinta_seca", rastro(camino((0.2, 1.55), (0.3, 1.2), 10, 0.03, 9), 0.0, anchos_rastro(10, 0.05, 9), 0.003), uv=0.3)


def libro_cerrado(G, pos, ancho, alto, grosor, rot, tumbado=True, apilar=0):
    x, y, z = pos
    if tumbado:
        z += apilar * grosor
        c = U.caja((x, y, z + grosor / 2), (ancho, alto, grosor), 0.004, rot_z=rot)
        p = U.caja((x + 0.004, y, z + grosor / 2), (ancho - 0.004, alto - 0.012, grosor - 0.008), 0.002, rot_z=rot)
    else:
        c = U.caja((x, y, z + alto / 2), (grosor, ancho * 3, alto), 0.004, rot_z=rot)
        p = U.caja((x, y - 0.004, z + alto / 2), (grosor - 0.008, ancho * 3 - 0.004, alto - 0.012), 0.002, rot_z=rot)
    G.add("cuero", c, uv=0.3)
    G.add("papel", p, uv=0.15)


def frasco(G, pos, r, h, liquido, tinta_rebosa=False):
    x, y, z = pos
    cuello = r * 0.45
    perfil = [(r * 0.9, 0), (r, 0.01), (r, h * 0.62), (r * 0.8, h * 0.75), (cuello, h * 0.85), (cuello, h),
              (cuello * 1.15, h + 0.004)]
    G.add("vidrio", torno(perfil, 20, (x, y, z), tapa_inf=True), uv=0.3)
    if liquido:
        nivel = R.uniform(0.25, 0.6) * h
        G.add(liquido, torno([(r * 0.86, 0.004), (r * 0.94, 0.012), (r * 0.94, nivel)], 18, (x, y, z),
                             tapa_inf=True, tapa_sup=True), uv=0.3)
    if R.random() < 0.7:
        G.add("corcho", U.cilindro((x, y, z + h - 0.012), (x, y, z + h + 0.018), cuello * 1.05, cuello * 1.2, seg=12), uv=0.2)
    if tinta_rebosa:
        for k in range(3):
            a = k * 2.1
            G.add("tinta", gota_colgante(x + r * 1.02 * math.cos(a), y + r * 1.02 * math.sin(a), z + h * 0.7,
                                         h * R.uniform(0.3, 0.6), 0.005), uv=0.3)
        G.add("tinta", U.esfera((x, y, z), r * 1.6, (1, 1, 0.05), 2), uv=0.3)


def tipo(G, pos, letra, rot, tumbado=False):
    x, y, z = pos
    a, b, h = 0.018, 0.016, 0.024
    bm = U.caja((0, 0, h / 2), (a, b, h), 0.0015)
    ltr = U.texto_malla(letra, 0.016, 0.0012)
    bmesh.ops.scale(ltr, vec=(-1, 1, 1), verts=ltr.verts)
    bmesh.ops.reverse_faces(ltr, faces=ltr.faces)
    bmesh.ops.translate(ltr, vec=(0, 0, h + 0.0012), verts=ltr.verts)
    me = bpy.data.meshes.new("t"); ltr.to_mesh(me); ltr.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z')
    if tumbado:
        m = Matrix.Translation((x, y, z + b / 2)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X') \
            @ Matrix.Translation((0, 0, -h / 2))
    U.transformar(bm, m)
    G.add("plomo", bm, uv=0.05)


def caja_tipos(G, pos):
    x, y, z = pos
    w, d, h = 0.36, 0.3, 0.05
    G.add("madera_mueble", U.caja((x, y, z + 0.006), (w, d, 0.012), 0.003), uv=0.5)
    for s in (-1, 1):
        G.add("madera_mueble", U.caja((x + s * w / 2, y, z + h / 2), (0.012, d, h), 0.002), uv=0.5)
        G.add("madera_mueble", U.caja((x, y + s * d / 2, z + h / 2), (w, 0.012, h), 0.002), uv=0.5)
    for i in range(1, 4):
        G.add("madera_mueble", U.caja((x - w / 2 + i * w / 4, y, z + h * 0.4), (0.006, d, h * 0.8), 0.001), uv=0.5)
    for j in range(1, 3):
        G.add("madera_mueble", U.caja((x, y - d / 2 + j * d / 3, z + h * 0.4), (w, 0.006, h * 0.8), 0.001), uv=0.5)
    letras = "eaosrnidlctumpbgvyqhfzjx"
    for i in range(4):
        for j in range(3):
            cx = x - w / 2 + (i + 0.5) * w / 4
            cy = y - d / 2 + (j + 0.5) * d / 3
            for k in range(R.randint(2, 5)):
                tipo(G, (cx + R.uniform(-0.025, 0.025), cy + R.uniform(-0.03, 0.03), z + 0.012),
                     R.choice(letras), R.uniform(0, 6.28), tumbado=True)


def caja_madera(G, pos, dim):
    x, y, z = pos
    w, d, h = dim
    G.add("madera_mueble", U.caja((x, y, z + 0.01), (w, d, 0.02), 0.003), uv=0.8)
    for s in (-1, 1):
        G.add("madera_mueble", U.caja((x + s * (w / 2 - 0.01), y, z + h / 2), (0.02, d, h), 0.003), uv=0.8, rot=True)
        G.add("madera_mueble", U.caja((x, y + s * (d / 2 - 0.01), z + h / 2), (w, 0.02, h), 0.003), uv=0.8)
    G.add("papel", U.caja((x, y, z + h * 0.6), (w - 0.05, d - 0.05, 0.04), 0.01), uv=0.3)


def papel(G, pos, w, h, rot, curva=0.01, colgado=False):
    bm = bmesh.new()
    nx, ny = 6, 8
    vs = []
    for j in range(ny + 1):
        fila = []
        for i in range(nx + 1):
            u, v = i / nx - 0.5, j / ny - 0.5
            zz = curva * (math.sin(u * 3 + rot) * 0.6 + v * v * 2 + R.uniform(-0.2, 0.2))
            fila.append(bm.verts.new((u * w, v * h, abs(zz))))
        vs.append(fila)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.0012)
    m = Matrix.Translation(pos) @ Matrix.Rotation(rot, 4, 'Z')
    if colgado:
        m = Matrix.Translation(pos) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X') \
            @ Matrix.Translation((0, -h / 2, 0))
    U.transformar(bm, m)
    G.add("papel", bm, uv=0.25)


def prensa(G):
    """Prensa pesada contra la pared este. Frente hacia -X (hacia la sala)."""
    xf = 1.66              # plano del frente
    xb = 2.9
    ya, yb = -0.3, 1.5
    # Patas y base elevada (deja una ranura de 12 cm al suelo)
    for yy in (ya + 0.08, yb - 0.08):
        for xx in (xf + 0.08, xb - 0.08):
            G.add("hierro", U.caja((xx, yy, 0.06), (0.14, 0.14, 0.12), 0.01), uv=0.6)
    G.add("hierro", U.caja(((xf + xb) / 2, (ya + yb) / 2, 0.27), (xb - xf, yb - ya, 0.3), 0.015), uv=0.8)
    G.add("negro", U.caja(((xf + xb) / 2 + 0.25, (ya + yb) / 2, 0.06), (xb - xf - 0.5, yb - ya - 0.3, 0.115), 0), uv=1)
    # Cajones con tirador de copa de laton
    for i, (y0, y1) in enumerate(((ya + 0.04, 0.58), (0.62, yb - 0.04))):
        G.add("hierro", U.caja((xf - 0.015, (y0 + y1) / 2, 0.57), (0.05, y1 - y0, 0.26), 0.012), uv=0.6)
        G.add("hierro", U.caja((xf - 0.045, (y0 + y1) / 2, 0.57), (0.012, y1 - y0 - 0.08, 0.18), 0.004), uv=0.6)
        cy = (y0 + y1) / 2
        bm = torno([(0.0, 0.0), (0.04, 0.0), (0.045, 0.012), (0.04, 0.018)], 16, (0, 0, 0), tapa_inf=True)
        U.transformar(bm, Matrix.Translation((xf - 0.055, cy, 0.6)) @ Matrix.Rotation(-math.pi / 2, 4, 'Y')
                      @ Matrix.Scale(1.0, 4))
        G.add("laton", bm, uv=0.2)
        G.add("laton", U.caja((xf - 0.052, cy, 0.53), (0.004, 0.06, 0.03), 0.001), uv=0.2)
    G.add("hierro", U.caja(((xf + xb) / 2, (ya + yb) / 2, 0.57), (xb - xf - 0.06, yb - ya, 0.3), 0.01), uv=0.8)
    # Platina (bed) con papel y marco de tipos
    G.add("hierro", U.caja(((xf + xb) / 2 - 0.03, (ya + yb) / 2, 0.84), (xb - xf + 0.06, yb - ya + 0.06, 0.24), 0.02), uv=0.8)
    G.add("hierro", U.caja(((xf + xb) / 2 - 0.05, (ya + yb) / 2, 0.98), (xb - xf - 0.1, yb - ya - 0.3, 0.04), 0.008), uv=0.8)
    papel(G, (2.0, 0.55, 1.002), 0.42, 0.62, 0.05, 0.003)
    # Mejillas laterales con perfil curvo
    perfil = [(xf + 0.05, 0.96), (xf + 0.05, 1.25), (xf + 0.14, 1.32), (xf + 0.14, 1.9), (xf + 0.25, 2.12),
              (xb - 0.15, 2.18), (xb - 0.05, 2.0), (xb - 0.05, 0.96)]
    hueco = [(xf + 0.35, 1.25), (xb - 0.3, 1.25), (xb - 0.3, 1.85), (xf + 0.35, 1.85)]
    for y0, y1 in ((ya, ya + 0.09), (yb - 0.09, yb)):
        G.add("hierro", perfil_extruido(perfil, y0, y1), uv=0.8)
        G.add("negro", perfil_extruido(hueco, y0 - 0.002, y1 + 0.002), uv=1)
    # Travesano superior y tornillo central
    G.add("hierro", U.caja(((xf + xb) / 2 + 0.05, (ya + yb) / 2, 2.1), (xb - xf - 0.35, yb - ya + 0.02, 0.14), 0.015), uv=0.8)
    for yy in (0.25, 0.95):
        G.add("hierro", U.cilindro((2.25, yy, 1.35), (2.25, yy, 2.03), 0.05, seg=16), uv=0.5)
        for k in range(10):
            G.add("hierro", U.toro((2.25, yy, 1.42 + k * 0.06), 0.05, 0.008, 'Z', 16, 6), uv=0.3)
    # Rodillo rojo con ejes y cojinetes
    G.add("rodillo", U.cilindro((1.95, ya + 0.1, 1.62), (1.95, yb - 0.1, 1.62), 0.16, seg=32), uv=0.6, rot=True)
    G.add("hierro", U.cilindro((1.95, ya - 0.02, 1.62), (1.95, yb + 0.02, 1.62), 0.045, seg=14), uv=0.3)
    for yy in (ya + 0.1, yb - 0.1):
        G.add("hierro", U.cilindro((1.95, yy - 0.01, 1.62), (1.95, yy + 0.01, 1.62), 0.17, seg=32), uv=0.3)
    # Platina superior y fila de "dientes" (lingotes de tipos) bajo el rodillo
    G.add("hierro", U.caja((1.98, 0.6, 1.3), (0.5, 1.6, 0.06), 0.01), uv=0.8)
    G.add("hierro", U.caja((1.73, 0.6, 1.24), (0.06, 1.62, 0.06), 0.008), uv=0.8)
    for k in range(15):
        yy = ya + 0.18 + k * (yb - ya - 0.36) / 14
        G.add("plomo", U.caja((1.72, yy, 1.16), (0.05, 0.055, 0.1 + R.uniform(-0.01, 0.01)), 0.004), uv=0.1)
    # Gotas de tinta blanca colgando de la platina y del cajon
    for k in range(7):
        yy = R.uniform(ya + 0.15, yb - 0.15)
        G.add("tinta", gota_colgante(xf - 0.065, yy, 0.72, R.uniform(0.03, 0.12), 0.0045), uv=0.3)
        G.add("tinta", gota_colgante(1.7, yy, 1.1, R.uniform(0.02, 0.08), 0.004), uv=0.3)
    # Volante (rueda grande) en el extremo sur, plano XZ, eje Y
    c = Vector((2.2, ya - 0.22, 1.15))
    G.add("hierro", U.toro(c, 0.68, 0.045, 'Y', 48, 10), uv=0.5)
    G.add("hierro", U.toro(c, 0.62, 0.025, 'Y', 48, 8), uv=0.5)
    G.add("hierro", U.cilindro(c + Vector((0, -0.07, 0)), c + Vector((0, 0.32, 0)), 0.05, seg=16, bisel=0.008), uv=0.3)
    G.add("hierro", U.cilindro(c + Vector((0, -0.05, 0)), c + Vector((0, 0.05, 0)), 0.11, seg=20, bisel=0.01), uv=0.3)
    for k in range(6):
        a = k * math.pi / 3
        pts = []
        for t in range(7):
            s = t / 6
            rr = 0.1 + s * 0.55
            aa = a + 0.35 * math.sin(s * math.pi)
            pts.append(c + Vector((rr * math.cos(aa), 0, rr * math.sin(aa))))
        G.add("hierro", U.tubo_por_puntos(pts, 0.022, 8), uv=0.3)
    # Engranaje lateral pequeno
    c2 = Vector((2.55, ya - 0.05, 1.62))
    G.add("hierro", U.cilindro(c2 + Vector((0, -0.03, 0)), c2 + Vector((0, 0.03, 0)), 0.2, seg=32, bisel=0.006), uv=0.3)
    for k in range(24):
        a = k * 2 * math.pi / 24
        G.add("hierro", _diente(c2, a), uv=0.3)
    # Rastro de tinta saliendo de la ranura de la prensa
    pts = camino((1.6, 0.5), (0.9, 1.25), 16, 0.06, 21)
    G.add("tinta_seca", rastro(pts, 0.0, anchos_rastro(16, 0.03, 21), 0.003), uv=0.3)
    pts = camino((1.62, 0.1), (1.2, -0.6), 14, 0.05, 22)
    G.add("tinta", rastro(pts, 0.0, anchos_rastro(14, 0.022, 22), 0.004), uv=0.3)


def _diente(c, a):
    bm = U.caja((0, 0, 0), (0.035, 0.05, 0.024), 0.003)
    U.transformar(bm, Matrix.Translation((c.x + 0.215 * math.cos(a), c.y, c.z + 0.215 * math.sin(a)))
                  @ Matrix.Rotation(-a, 4, 'Y'))
    return bm


def cajonera_alta(G):
    x0, x1, y0, y1, h = -2.97, -2.5, -0.5, 1.3, 2.1
    G.add("madera_mueble", U.caja(((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h), 0.01), uv=1.2, rot=True)
    G.add("madera_mueble", U.caja(((x0 + x1) / 2 + 0.02, (y0 + y1) / 2, h + 0.03), (x1 - x0 + 0.06, y1 - y0 + 0.06, 0.06), 0.01), uv=1.2)
    G.add("madera_mueble", U.caja(((x0 + x1) / 2 + 0.01, (y0 + y1) / 2, 0.04), (x1 - x0 + 0.03, y1 - y0 + 0.03, 0.08), 0.01), uv=1.2)
    cols, filas = 6, 9
    cw = (y1 - y0 - 0.06) / cols
    fh = (h - 0.2) / filas
    for i in range(cols):
        for j in range(filas):
            cy = y0 + 0.03 + (i + 0.5) * cw
            cz = 0.12 + (j + 0.5) * fh
            sale = R.uniform(0.0, 0.012) if R.random() < 0.3 else 0.0
            G.add("madera_mueble", U.caja((x1 + 0.008 + sale, cy, cz), (0.02, cw - 0.012, fh - 0.012), 0.004), uv=1.2)
            G.add("laton", U.caja((x1 + 0.02 + sale, cy, cz + fh * 0.22), (0.004, 0.06, 0.025), 0.001), uv=0.1)
            G.add("papel", U.caja((x1 + 0.019 + sale, cy, cz + fh * 0.22), (0.002, 0.05, 0.017), 0), uv=0.1)
            bm = torno([(0.0, 0.0), (0.018, 0.0), (0.02, 0.008), (0.017, 0.012)], 10, (0, 0, 0), tapa_inf=True)
            U.transformar(bm, Matrix.Translation((x1 + 0.019 + sale, cy, cz - fh * 0.08)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'))
            G.add("laton", bm, uv=0.1)
    # encima: cajas y fajos de papel
    caja_madera(G, (-2.75, 0.0, h + 0.06), (0.38, 0.5, 0.25))
    for k in range(3):
        libro_cerrado(G, (-2.73, 0.85, h + 0.06), 0.3, 0.4, 0.05, R.uniform(-0.2, 0.2), True, k)


def cajonera_baja(G, col, M):
    """Mueble bajo detras del jugador (pared sur). Devuelve el cajon movil aparte."""
    x0, x1, y0, y1, h = -1.5, -0.2, -2.6, -2.15, 0.95
    G.add("madera_mueble", U.caja(((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h), 0.01), uv=1.2)
    G.add("madera_banco", U.caja(((x0 + x1) / 2, (y0 + y1) / 2 + 0.02, h + 0.025), (x1 - x0 + 0.05, y1 - y0 + 0.06, 0.05), 0.008), uv=2.0)
    cols, filas = 3, 3
    cw = (x1 - x0 - 0.06) / cols
    fh = (h - 0.12) / filas
    movil = None
    for i in range(cols):
        for j in range(filas):
            cx = x0 + 0.03 + (i + 0.5) * cw
            cz = 0.08 + (j + 0.5) * fh
            g = Grupos(M) if (i == 1 and j == 2) else G
            g.add("madera_mueble", U.caja((cx, y1 + 0.01, cz), (cw - 0.014, 0.024, fh - 0.014), 0.005), uv=1.2)
            g.add("laton", U.caja((cx, y1 + 0.03, cz + 0.02), (0.12, 0.012, 0.018), 0.003), uv=0.1)
            for s in (-1, 1):
                g.add("laton", U.cilindro((cx + s * 0.05, y1 + 0.02, cz + 0.02), (cx + s * 0.05, y1 + 0.03, cz + 0.02), 0.008, seg=8), uv=0.1)
            if g is not G:
                # caja interior del cajon (visible al abrirse unos cm)
                g.add("madera_mueble", U.caja((cx, y1 - 0.18, cz - 0.02), (cw - 0.05, 0.36, fh - 0.06), 0.003), uv=1.0)
                obs = g.volcar(col, "CajonMovil")
                movil = _unir_objetos(obs, "CajonMovil", col)
                # origen en el centro del frente
                piv = Vector((cx, y1, cz))
                movil.data.transform(Matrix.Translation(-piv))
                movil.location = piv
    # objetos encima: frascos, papeles
    frasco(G, (-1.3, -2.35, h + 0.05), 0.05, 0.18, "liquido")
    frasco(G, (-0.45, -2.4, h + 0.05), 0.035, 0.12, "tinta")
    for i in range(3):
        libro_cerrado(G, (-0.85, -2.37, h + 0.05), 0.2, 0.28, 0.05, R.uniform(-0.3, 0.3), True, i)
    return movil


def _unir_objetos(obs, nombre, col):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = nombre
    o.data.name = nombre
    return o


def estanteria_ne(G):
    x0, x1, y0, y1, h = 1.45, 2.85, 2.2, 2.58, 2.3
    for x in (x0, x1):
        G.add("madera_mueble", U.caja((x, (y0 + y1) / 2, h / 2), (0.04, y1 - y0, h), 0.006), uv=1.2, rot=True)
    for k, z in enumerate((0.08, 0.6, 1.1, 1.6, 2.1)):
        G.add("madera_mueble", U.caja(((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, 0.03), 0.005), uv=1.2)
        x = x0 + 0.06
        while x < x1 - 0.1:
            r = R.random()
            if r < 0.55:
                g = R.uniform(0.04, 0.08)
                libro_cerrado(G, (x + g / 2, (y0 + y1) / 2, z + 0.015), R.uniform(0.07, 0.09), 0.25, g,
                              R.uniform(-0.05, 0.05), tumbado=False)
                x += g + 0.005
            elif r < 0.8:
                rr = R.uniform(0.035, 0.06)
                frasco(G, (x + rr, (y0 + y1) / 2, z + 0.015), rr, R.uniform(0.1, 0.25),
                       R.choice(["liquido", "liquido_ambar", "tinta"]))
                x += 2 * rr + 0.02
            else:
                x += R.uniform(0.05, 0.15)


def rincon_no(G):
    # Cajas apiladas, fardos de papel atados, cubo
    caja_madera(G, (-2.55, 2.25, 0), (0.6, 0.5, 0.45))
    caja_madera(G, (-2.5, 2.2, 0.45), (0.5, 0.42, 0.35))
    caja_madera(G, (-1.95, 2.35, 0), (0.42, 0.36, 0.32))
    for k in range(4):
        G.add("papel", U.caja((-1.6, 2.3, 0.05 + k * 0.1), (0.3, 0.22, 0.095), 0.01, rot_z=R.uniform(-0.2, 0.2)), uv=0.3)
    G.add("cuerda", U.toro((-1.6, 2.3, 0.2), 0.16, 0.005, 'X', 24, 5), uv=0.2)
    G.add("hierro", torno([(0.13, 0), (0.16, 0.32), (0.155, 0.32), (0.125, 0.01)], 20, (-1.25, 2.3, 0), True), uv=0.5)


def tuberias(G):
    def tubo(pts, r, flanges=True):
        # tramos rectos con codos redondeados y bridas
        pv = [Vector(p) for p in pts]
        dens = []
        for i in range(len(pv) - 1):
            a, b = pv[i], pv[i + 1]
            n = max(2, int((b - a).length / 0.25))
            for k in range(n):
                dens.append(a.lerp(b, k / n))
        dens.append(pv[-1])
        G.add("tubo", U.tubo_por_puntos(dens, r, 14), uv=0.6)
        if flanges:
            for i in range(len(pv)):
                if i == 0 or i == len(pv) - 1:
                    d = (pv[1] - pv[0]) if i == 0 else (pv[-1] - pv[-2])
                    d.normalize()
                    G.add("tubo", U.cilindro(pv[i] - d * 0.015 + d * (0.0 if i else 0.03), pv[i] + d * 0.015 + d * (0.0 if i else 0.03),
                                             r * 1.5, seg=16, bisel=0.004), uv=0.3)
                else:
                    G.add("tubo", U.esfera(pv[i], r * 1.25, (1, 1, 1), 2), uv=0.3)
            for i in range(len(pv) - 1):
                a, b = pv[i], pv[i + 1]
                L = (b - a).length
                d = (b - a).normalized()
                k = 0.9
                while k < L - 0.3:
                    G.add("tubo", U.cilindro(a + d * (k - 0.012), a + d * (k + 0.012), r * 1.45, seg=16, bisel=0.003), uv=0.3)
                    k += R.uniform(0.9, 1.4)

    # P1: principal del techo (este-oeste), baja por la pared oeste hasta la esquina SO
    tubo([(SX - 0.05, 0.25, 2.72), (-2.78, 0.25, 2.72), (-2.78, -2.42, 2.72), (-2.78, -2.42, 0.0)], 0.07)
    # P2: horizontal baja en pared sur y sube
    tubo([(-2.9, -2.47, 0.5), (-1.7, -2.47, 0.5), (-1.7, -2.47, 2.55), (-1.7, 0.25 - 0.09, 2.55)], 0.045)
    # P3: bajante fina junto a la esquina
    tubo([(-2.45, -2.5, 0.0), (-2.45, -2.5, H - 0.05)], 0.035)
    # P4: techo este (norte-sur)
    tubo([(2.7, -SY + 0.05, 2.6), (2.7, SY - 0.05, 2.6)], 0.05)
    # P5: bajante de la prensa
    tubo([(2.7, 1.7, 2.6), (2.75, 1.7, 1.2), (2.75, 1.5, 1.2)], 0.035)
    # Abrazaderas a pared
    for p in ((-2.9, -2.42, 1.6), (-2.9, -2.42, 0.8), (-2.9, 0.25, 2.72)):
        G.add("hierro", U.caja(p, (0.2, 0.03, 0.03), 0.004), uv=0.3)
    # Valvula de volante en P2
    c = Vector((-1.7, -2.39, 1.25))
    G.add("hierro", U.cilindro(c, c + Vector((0, 0.1, 0)), 0.012, seg=8), uv=0.3)
    G.add("rodillo", U.toro(c + Vector((0, 0.1, 0)), 0.08, 0.009, 'Y', 24, 6), uv=0.3)
    for k in range(4):
        a = k * math.pi / 2
        G.add("rodillo", U.cilindro(c + Vector((0, 0.1, 0)),
                                    c + Vector((0.08 * math.cos(a), 0.1, 0.08 * math.sin(a))), 0.006, seg=6), uv=0.3)
    # Gotas y chorreones bajo los tubos
    for p in ((-2.78, -1.2, 2.65), (-1.0, 0.25, 2.65), (0.9, 0.25, 2.65)):
        G.add("tinta_seca", gota_colgante(p[0], p[1], p[2], R.uniform(0.04, 0.1), 0.006), uv=0.3)
    # Rastro desde la esquina de las tuberias
    pts = camino((-2.55, -2.2), (-1.4, -1.0), 16, 0.07, 31)
    G.add("tinta", rastro(pts, 0.0, anchos_rastro(16, 0.03, 31), 0.004), uv=0.3)


def lampara(G):
    """Lampara industrial de brazo, APAGADA (emision casi nula)."""
    G.add("hierro", U.caja((0.35, SY - 0.01, 2.3), (0.12, 0.02, 0.16), 0.004), uv=0.3)
    pts = [(0.35, SY - 0.02, 2.3), (0.35, 2.3, 2.38), (0.35, 2.06, 2.3), (0.35, 2.02, 2.18)]
    G.add("hierro", U.tubo_por_puntos([Vector(p) for p in pts], 0.014, 10), uv=0.3)
    c = Vector((0.35, 2.02, 2.1))
    G.add("hierro", torno([(0.02, 0.08), (0.05, 0.06), (0.16, -0.04), (0.165, -0.06), (0.158, -0.06), (0.045, 0.052)],
                          28, c, tapa_inf=False, tapa_sup=False), uv=0.3)
    G.add("bombilla", U.esfera(c + Vector((0, 0, -0.06)), 0.04, (1, 1, 1.3), 2), uv=0.2)
    G.add("vidrio", torno([(0.13, -0.06), (0.12, -0.12), (0.08, -0.17), (0.0, -0.18)], 20, c, tapa_inf=False), uv=0.3)
    for k in range(6):
        a = k * math.pi / 3
        G.add("hierro", U.tubo_por_puntos([c + Vector((0.135 * math.cos(a), 0.135 * math.sin(a), -0.06)),
                                           c + Vector((0.125 * math.cos(a), 0.125 * math.sin(a), -0.12)),
                                           c + Vector((0.08 * math.cos(a), 0.08 * math.sin(a), -0.175)),
                                           c + Vector((0, 0, -0.185))], 0.004, 5), uv=0.2)
    G.add("hierro", U.toro(c + Vector((0, 0, -0.12)), 0.123, 0.004, 'Z', 24, 5), uv=0.2)


def tendedero(G):
    a = Vector((-2.5, 1.15, 2.4)); b = Vector((1.55, 1.15, 2.36))
    pts = []
    for i in range(21):
        t = i / 20
        p = a.lerp(b, t)
        p.z -= 0.12 * math.sin(t * math.pi)
        pts.append(p)
    G.add("cuerda", U.tubo_por_puntos(pts, 0.003, 5), uv=0.2)
    for t in (0.12, 0.25, 0.4, 0.55, 0.71, 0.86):
        p = a.lerp(b, t)
        p.z -= 0.12 * math.sin(t * math.pi)
        w, h = R.uniform(0.15, 0.2), R.uniform(0.2, 0.26)
        papel(G, (p.x, p.y, p.z - 0.005), w, h, R.uniform(-0.15, 0.15), 0.008, colgado=True)
        G.add("madera_mueble", U.caja((p.x, p.y, p.z), (0.012, 0.01, 0.06), 0.002), uv=0.1)


def suelo_detalles(G):
    for i in range(11):
        x = R.uniform(-2.3, 1.4); y = R.uniform(-2.0, 1.4)
        if abs(x) < 0.5 and abs(y - 0.75) < 0.5:
            continue
        papel(G, (x, y, 0.001), R.uniform(0.15, 0.22), R.uniform(0.2, 0.28), R.uniform(0, 6.28), 0.012)
    # Charco bajo el capullo
    G.add("tinta", U.esfera((-0.55, 0.25, 0.0), 0.14, (1.0, 0.8, 0.025), 2), uv=0.3)
    G.add("tinta", U.esfera((-0.42, 0.33, 0.0), 0.05, (1.0, 1.0, 0.03), 2), uv=0.3)
    # Rejilla de desague en el suelo
    G.add("hierro", U.caja((-0.9, -1.2, 0.004), (0.3, 0.3, 0.01), 0.003), uv=0.3)
    for k in range(6):
        G.add("negro", U.caja((-0.9 - 0.11 + k * 0.044, -1.2, 0.006), (0.02, 0.24, 0.008), 0), uv=1)


def rastro_libro(col, M):
    """Rastro que queda en el banco cuando el libro desaparece (oculto al inicio en Godot)."""
    G = Grupos(M)
    x, y, z = LIBRO_POS
    pts = camino((x, y - 0.05), (x + 0.15, 2.42), 10, 0.03, 41)
    G.add("tinta", rastro(pts, z, anchos_rastro(10, 0.05, 41), 0.005), uv=0.3)
    for k in range(4):
        G.add("tinta", gota_colgante(x + 0.1 + k * 0.03, 2.425, z - 0.01, R.uniform(0.1, 0.35), 0.006), uv=0.3)
    obs = G.volcar(col, "RastroLibro")
    return _unir_objetos(obs, "RastroLibro", col)


def marcadores(col):
    """Empties exportados como Node3D: el director de presencia los busca por nombre.
    Para patas y cola el eje +X local apunta hacia la sala (direccion de salida)."""
    datos = {
        # nombre: (pos, rot_z grados)
        "M_JugadorInicio": ((0.0, 1.0, 0.0), 90),
        "M_Libro": (LIBRO_POS, 0),
        "M_SonidoDetras": ((0.9, -2.2, 0.15), 0),
        "M_CajonBajo": ((-0.85, -2.15, 0.8), 0),
        "M_PatasPrensaA": ((1.66, 0.15, 0.0), 180),
        "M_PatasPrensaB": ((1.66, 1.15, 0.0), 180),
        "M_PatasCajonera": ((-2.48, 0.9, 0.0), 0),
        "M_PatasBanco": ((-0.9, 2.2, 0.0), -90),
        "M_PapelPrensa": ((1.7, 0.6, 0.1), 0),
        "M_ColaTuboA": ((-2.66, -2.2, 0.02), 35),
        "M_ColaTuboB": ((-1.78, -2.36, 0.02), 140),
        "M_Capullo": ((-0.55, 0.25, 2.65), 0),
        "M_Arriba": ((-0.55, 0.25, 2.6), 0),
        "M_AmbienteTubos": ((-2.6, -2.3, 1.5), 0),
        "M_AmbientePrensa": ((2.6, 1.8, 2.4), 0),
        "M_BajoBanco": ((0.15, 2.5, 0.3), 0),
        "M_Puerta": ((1.3, -2.5, 1.0), 0),
    }
    for n, (p, rz) in datos.items():
        e = bpy.data.objects.new(n, None)
        e.empty_display_type = 'ARROWS'
        e.empty_display_size = 0.2
        e.location = p
        e.rotation_euler = (0, 0, math.radians(rz))
        col.objects.link(e)


def colisiones(col):
    c = U.collider
    c("ColParedN", (0, SY + 0.1, H / 2), (2 * SX + 0.4, 0.2, H), col)
    c("ColParedS", (0, -SY - 0.1, H / 2), (2 * SX + 0.4, 0.2, H), col)
    c("ColParedE", (SX + 0.1, 0, H / 2), (0.2, 2 * SY + 0.4, H), col)
    c("ColParedO", (-SX - 0.1, 0, H / 2), (0.2, 2 * SY + 0.4, H), col)
    c("ColBanco", (0.0, 2.1, 0.5), (2.65, 1.0, 1.0), col)
    c("ColPrensa", (2.27, 0.45, 1.1), (1.3, 2.4, 2.2), col)
    c("ColVolante", (2.2, -0.6, 1.1), (0.4, 0.5, 2.0), col)
    c("ColCajonera", (-2.73, 0.4, 1.1), (0.5, 1.85, 2.2), col)
    c("ColCajoneraBaja", (-0.85, -2.37, 0.5), (1.35, 0.5, 1.0), col)
    c("ColEstanteria", (2.15, 2.4, 1.15), (1.45, 0.45, 2.3), col)
    c("ColRinconNO", (-2.1, 2.3, 0.4), (1.9, 0.6, 0.8), col)
    c("ColTubos", (-2.65, -2.4, 1.5), (0.6, 0.45, 3.0), col)
    c("ColTuboP2", (-1.7, -2.45, 1.5), (0.15, 0.2, 3.0), col)
    c("ColPuerta", (1.3, -SY - 0.02, 1.05), (1.0, 0.1, 2.1), col)


# ---------------------------------------------------------------------------
# Criaturas, libro y capullo
# ---------------------------------------------------------------------------

def construir_libro(M, col):
    """Libro abierto, humedo, con chorreos de tinta blanca. Origen en la base del libro."""
    G = Grupos(M)
    W, D, T = 0.21, 0.29, 0.03        # ancho pagina, alto pagina, grosor bloque (folio viejo)
    # Tapas de cuero (ligeramente mayores)
    for s in (-1, 1):
        bm = U.caja((s * (W / 2 + 0.006), 0, 0.003), (W + 0.012, D + 0.014, 0.006), 0.002)
        G.add("cuero", bm, uv=0.3)
    G.add("cuero", U.cilindro((0, -D / 2 - 0.007, 0.004), (0, D / 2 + 0.007, 0.004), 0.012, seg=12), uv=0.3)
    # Superficie de paginas curvada con UV propias (doble pagina)
    bm = bmesh.new()
    nx, ny = 40, 16
    uvl = bm.loops.layers.uv.new("UVMap")
    vs = []
    from mathutils import noise

    def altura(x, y):
        ax = abs(x) / W
        h = T * (0.25 + 0.75 * (1 - math.exp(-ax * 9))) * (1 - 0.25 * ax)
        h += 0.006 * math.sin(ax * math.pi) * (1 + 0.3 * math.sin(y * 20))
        h += 0.0025 * noise.noise(Vector((x * 30, y * 30, 0.5)))
        # esquinas exteriores abarquilladas por la humedad
        h += 0.012 * max(0, ax - 0.8) ** 2 * 25 * (abs(y) / (D / 2)) ** 2
        return h + 0.006

    for j in range(ny + 1):
        fila = []
        for i in range(nx + 1):
            x = -W + 2 * W * i / nx
            y = -D / 2 + D * j / ny
            fila.append(bm.verts.new((x, y, altura(x, y))))
        vs.append(fila)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
            for l in f.loops:
                co = l.vert.co
                l[uvl].uv = ((co.x + W) / (2 * W), (co.y + D / 2) / D)
    # cantos del bloque de paginas
    for fila_idx, ys in ((0, -D / 2), (ny, D / 2)):
        fila = vs[fila_idx]
        for i in range(nx):
            a, b = fila[i], fila[i + 1]
            a2 = bm.verts.new((a.co.x, a.co.y, 0.006)); b2 = bm.verts.new((b.co.x, b.co.y, 0.006))
            f = bm.faces.new((a, b, b2, a2) if fila_idx == 0 else (b, a, a2, b2))
            for l in f.loops:
                l[uvl].uv = (0.02, 0.5)
    for col_idx in (0, nx):
        for j in range(ny):
            a, b = vs[j][col_idx], vs[j + 1][col_idx]
            a2 = bm.verts.new((a.co.x, a.co.y, 0.006)); b2 = bm.verts.new((b.co.x, b.co.y, 0.006))
            f = bm.faces.new((b, a, a2, b2) if col_idx == 0 else (a, b, b2, a2))
            for l in f.loops:
                l[uvl].uv = (0.01, 0.5)
    me = bpy.data.meshes.new("LibroPaginas")
    bm.to_mesh(me); bm.free()
    me.materials.append(M["pagina"])
    U.aplicar_sombreado(me, 60)
    pag = bpy.data.objects.new("LibroPaginas", me)
    col.objects.link(pag)
    # chorreos de tinta blanca desde el canto delantero y charquito
    for k, (x, L) in enumerate([(-0.12, 0.016), (-0.05, 0.012), (0.06, 0.02), (0.13, 0.014)]):
        G.add("tinta", gota_colgante(x, -D / 2 - 0.004, 0.018, L, 0.004), uv=0.2)
    G.add("tinta", rastro(camino((0.04, -D / 2 + 0.03), (0.08, -D / 2 - 0.03), 8, 0.01, 51), 0.026,
                          anchos_rastro(8, 0.02, 51), 0.003), uv=0.2)
    obs = G.volcar(col, "Libro")
    obs.append(pag)
    libro = _unir_objetos(obs, "LibroAbierto", col)
    return libro


def construir_capullo(M, col):
    """Capullo organico de fibras con un libro dentro. Origen = punto de anclaje (arriba)."""
    G = Grupos(M)
    # Libro cerrado dentro, inclinado
    bm = U.caja((0, 0, 0), (0.15, 0.04, 0.21), 0.004)
    U.transformar(bm, Matrix.Translation((0, 0, -0.38)) @ Matrix.Rotation(0.25, 4, 'Y') @ Matrix.Rotation(0.3, 4, 'Z'))
    G.add("cuero", bm, uv=0.2)
    bm = U.caja((0.004, 0, 0), (0.14, 0.032, 0.2), 0.002)
    U.transformar(bm, Matrix.Translation((0, 0, -0.38)) @ Matrix.Rotation(0.25, 4, 'Y') @ Matrix.Rotation(0.3, 4, 'Z'))
    G.add("pagina", bm, uv=0.2)
    # Fibras: espirales sobre un elipsoide deformado
    rnd = random.Random(61)
    from mathutils import noise
    for k in range(120):
        pts = []
        a0 = rnd.uniform(0, 6.28)
        giro = rnd.uniform(-2.5, 2.5)
        for i in range(26):
            t = i / 25
            z = -0.08 - 0.52 * t
            rad = 0.16 * math.sin(min(1.0, t * 1.15) * math.pi) ** 0.8 + 0.01
            if t < 0.12:
                rad = 0.02 + t * 0.9
            a = a0 + giro * t
            p = Vector((rad * math.cos(a), rad * math.sin(a) * 0.8, z))
            p += noise.noise_vector(p * 8 + Vector((k, 0, 0))) * 0.012
            pts.append(p)
        r = rnd.uniform(0.0012, 0.0032)
        G.add("capullo", U.tubo_por_puntos(pts, r, 4), uv=0.1)
    # Membrana interior palida y humeda (deja ver el libro entre fibras)
    bm = U.esfera((0, 0, -0.36), 0.15, (1.0, 0.75, 1.45), 3)
    U.perturbar(bm, 0.02, 3, 9)
    G.add("membrana", bm, uv=0.3)
    # Hilos de anclaje hasta la tuberia
    for k in range(7):
        a = k * 0.9
        G.add("capullo", U.tubo_por_puntos([Vector((0.03 * math.cos(a), 0.03 * math.sin(a), -0.12)),
                                            Vector((0.05 * math.cos(a), 0.05 * math.sin(a), -0.04)),
                                            Vector((0.08 * math.cos(a) * 1.3, 0.04 * math.sin(a), 0.02))], 0.003, 4), uv=0.1)
    # Gotas colgando del fondo
    for k in range(6):
        a = k * 1.1
        rr = 0.03 + 0.02 * (k % 3)
        G.add("tinta", gota_colgante(rr * math.cos(a), rr * math.sin(a), -0.58 + rr * 0.6, 0.03 + 0.03 * (k % 2), 0.005), uv=0.2)
    obs = G.volcar(col, "Capullo")
    cap = _unir_objetos(obs, "CapulloMalla", col)
    # Jerarquia animada: Capullo (raiz) > Nucleo (latido)
    raiz = bpy.data.objects.new("Capullo", None); col.objects.link(raiz)
    nucleo = bpy.data.objects.new("Nucleo", None); col.objects.link(nucleo)
    nucleo.parent = raiz
    nucleo.location = (0, 0, -0.06)
    cap.parent = nucleo
    cap.location = (0, 0, 0.06)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 90
    for f, s, rz in ((1, 1.0, 0.0), (30, 1.045, 0.03), (45, 0.99, 0.0), (75, 1.03, -0.02), (90, 1.0, 0.0)):
        nucleo.scale = (s, 1.0 + (s - 1) * 1.3, 1.0 / (1 + (s - 1) * 0.5))
        nucleo.rotation_euler = (0, 0, rz)
        nucleo.keyframe_insert("scale", frame=f)
        nucleo.keyframe_insert("rotation_euler", frame=f)
    return raiz


def _segmento_pata(G, p0, p1, r0, r1):
    G.add("quitina", U.cilindro(p0, p1, r0, r1, seg=8), uv=0.05)
    G.add("quitina", U.esfera(p0, r0 * 1.15, (1, 1, 1), 1), uv=0.05)


def construir_patas(M, col):
    """Fragmento de 4 patas cortas quitinosas que asoman de una ranura (+X = hacia fuera).
    Jerarquia de empties animada a mano: Patas > Base > Pata_i > Femur_i > Tibia_i."""
    raiz = bpy.data.objects.new("Patas", None); col.objects.link(raiz)
    escala = bpy.data.objects.new("Escala", None); col.objects.link(escala); escala.parent = raiz
    escala.scale = (1.7, 1.7, 1.7)   # escala fija de la criatura (patas de ~25 cm)
    base = bpy.data.objects.new("Base", None); col.objects.link(base); base.parent = escala
    # borde del caparazon (casi siempre dentro de la ranura)
    G = Grupos(M)
    bm = U.esfera((-0.09, 0, 0.035), 0.09, (1.0, 1.4, 0.35), 2)
    U.perturbar(bm, 0.006, 7, 20)
    G.add("quitina", bm, uv=0.1)
    for k in range(3):
        bm = U.esfera((-0.04 - k * 0.035, 0, 0.05 + k * 0.004), 0.05, (0.45, 1.35 - k * 0.1, 0.3), 2)
        U.perturbar(bm, 0.004, 11 + k, 25)
        G.add("quitina", bm, uv=0.1)
    caparazon = _unir_objetos(G.volcar(col, "Caparazon"), "Caparazon", col)
    caparazon.parent = base
    patas = []
    ys = [-0.07, -0.025, 0.025, 0.07]
    for i, y in enumerate(ys):
        lado = -1 if y < 0 else 1
        cadera = bpy.data.objects.new(f"Cadera{i}", None); col.objects.link(cadera)
        cadera.parent = base; cadera.location = (-0.02, y, 0.04)
        G = Grupos(M)
        _segmento_pata(G, (0, 0, 0), (0.045, lado * 0.012, 0.03), 0.009, 0.007)
        o = _unir_objetos(G.volcar(col, f"Coxa{i}"), f"Coxa{i}", col); o.parent = cadera
        femur = bpy.data.objects.new(f"Femur{i}", None); col.objects.link(femur)
        femur.parent = cadera; femur.location = (0.045, lado * 0.012, 0.03)
        G = Grupos(M)
        _segmento_pata(G, (0, 0, 0), (0.06, lado * 0.01, -0.02), 0.007, 0.005)
        # espinas
        for s in range(3):
            q = Vector((0.015 + s * 0.016, lado * 0.003, 0.004))
            G.add("quitina", U.cilindro(q, q + Vector((0.006, lado * 0.004, 0.008)), 0.0018, 0.0002, seg=5), uv=0.05)
        o = _unir_objetos(G.volcar(col, f"FemurM{i}"), f"FemurM{i}", col); o.parent = femur
        tibia = bpy.data.objects.new(f"Tibia{i}", None); col.objects.link(tibia)
        tibia.parent = femur; tibia.location = (0.06, lado * 0.01, -0.02)
        G = Grupos(M)
        _segmento_pata(G, (0, 0, 0), (0.04, lado * 0.004, -0.035), 0.005, 0.0025)
        G.add("quitina", U.cilindro((0.04, lado * 0.004, -0.035), (0.05, lado * 0.002, -0.044), 0.0025, 0.0003, seg=6), uv=0.05)
        o = _unir_objetos(G.volcar(col, f"TibiaM{i}"), f"TibiaM{i}", col); o.parent = tibia
        patas.append((cadera, femur, tibia, lado))
    # Animacion "asomar": 0.6 s a 30 fps. Sale, tantea, araña y huye rapido.
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 19
    claves_base = {1: -0.16, 4: -0.03, 6: 0.0, 11: 0.01, 13: -0.02, 16: -0.17, 19: -0.2}
    for f, x in claves_base.items():
        base.location = (x, 0, 0)
        base.keyframe_insert("location", frame=f)
    rnd = random.Random(71)
    for i, (cad, fem, tib, lado) in enumerate(patas):
        fase = i * 1.3
        for f in range(1, 20, 2):
            t = f / 19
            act = 1.0 if 3 <= f <= 13 else 0.2
            sw = math.sin(f * 0.9 + fase) * act
            cad.rotation_euler = (0, 0.15 * sw, lado * (0.5 + 0.35 * sw))
            fem.rotation_euler = (0, -0.5 + 0.6 * math.sin(f * 1.1 + fase) * act, 0)
            tib.rotation_euler = (0, 0.4 + 0.5 * math.cos(f * 1.2 + fase) * act, 0)
            if f >= 14:   # repliegue al huir
                cad.rotation_euler = (0, 0, lado * 1.2)
                fem.rotation_euler = (0, -1.2, 0)
                tib.rotation_euler = (0, 1.3, 0)
            for o in (cad, fem, tib):
                o.keyframe_insert("rotation_euler", frame=f)
    return raiz


def construir_cola(M, col):
    """Seccion de cola quitinosa segmentada terminada en garfio. +X = hacia fuera."""
    raiz = bpy.data.objects.new("Cola", None); col.objects.link(raiz)
    n = 10
    L = 0.065
    padre = raiz
    segs = []
    for i in range(n):
        e = bpy.data.objects.new(f"Seg{i}", None); col.objects.link(e)
        e.parent = padre
        e.location = (L if i else -0.3, 0, 0)
        G = Grupos(M)
        r0 = 0.045 * (1 - i / n) + 0.006
        r1 = 0.045 * (1 - (i + 1) / n) + 0.006
        bm = U.cilindro((0, 0, 0), (L * 1.05, 0, 0), r0, r1, seg=12)
        bmesh.ops.scale(bm, vec=(1, 1, 0.7), verts=bm.verts)
        G.add("quitina", bm, uv=0.05)
        G.add("quitina", U.toro((0.004, 0, 0), r0 * 1.02, r0 * 0.12, 'X', 14, 5), uv=0.05)
        # placa dorsal
        bm = U.esfera((L * 0.5, 0, r0 * 0.45), r0 * 0.8, (1.0, 0.7, 0.35), 1)
        G.add("quitina", bm, uv=0.05)
        if i == n - 1:
            pts = [Vector((L, 0, 0)), Vector((L + 0.05, 0, 0.01)), Vector((L + 0.09, 0, 0.04)), Vector((L + 0.1, 0, 0.075))]
            G.add("quitina", U.tubo_por_puntos(pts, 0.006, 8, radios=[0.008, 0.006, 0.0035, 0.0005]), uv=0.05)
        o = _unir_objetos(G.volcar(col, f"SegM{i}"), f"SegM{i}", col)
        o.parent = e
        segs.append(e)
        padre = e
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, 25
    # La raiz retrocede: la cola se escurre detras del tubo con ondulacion lateral
    for f, x in {1: 0.0, 6: 0.06, 12: -0.04, 18: -0.45, 22: -0.8, 25: -0.9}.items():
        segs[0].location = (-0.3 + x, 0, 0)
        segs[0].keyframe_insert("location", frame=f)
    for f in range(1, 26, 2):
        for i, s in enumerate(segs):
            amp = 0.22 if f < 14 else 0.35
            s.rotation_euler = (0, -0.05 * math.sin(f * 0.3), amp * math.sin(f * 0.55 - i * 0.7))
            s.keyframe_insert("rotation_euler", frame=f)
    return raiz


# ---------------------------------------------------------------------------

def construir_sala():
    U.escena_vacia()
    M = IM.crear_materiales()
    col = U.coleccion("Laboratorio")
    colc = U.coleccion("Colisiones")
    colm = U.coleccion("Marcadores")
    G = Grupos(M)
    sala(G)
    banco(G)
    objetos_banco(G)
    prensa(G)
    cajonera_alta(G)
    movil = cajonera_baja(G, col, M)
    estanteria_ne(G)
    rincon_no(G)
    tuberias(G)
    lampara(G)
    tendedero(G)
    suelo_detalles(G)
    obs = G.volcar(col)
    rl = rastro_libro(col, M)
    marcadores(colm)
    colisiones(colc)
    tris = sum(len(o.data.polygons) for o in col.objects if o.type == 'MESH')
    print("SALA objetos:", len(col.objects), "caras:", tris, "materiales:", len(obs))
    U.guardar_blend(os.path.join(BLEND, "laboratorio.blend"))
    U.exportar_glb(os.path.join(GLB, "laboratorio.glb"), animaciones=False)


def construir_criaturas():
    for nombre, f in (("libro_abierto", construir_libro), ("capullo", construir_capullo),
                      ("patas", construir_patas), ("cola", construir_cola)):
        U.escena_vacia()
        IM._CACHE.clear()
        M = IM.crear_materiales()
        col = U.coleccion(nombre)
        f(M, col)
        bpy.context.scene.name = {"capullo": "latido", "patas": "asomar", "cola": "deslizar"}.get(nombre, nombre)
        U.guardar_blend(os.path.join(BLEND, nombre + ".blend"))
        kw_anim = nombre != "libro_abierto"
        _exportar_con_anim(os.path.join(GLB, nombre + ".glb"), kw_anim)


def _exportar_con_anim(ruta, anim):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    kw = dict(filepath=ruta, export_format='GLB', export_apply=True, export_yup=True,
              export_materials='EXPORT', export_image_format='AUTO', export_animations=anim,
              export_cameras=False, export_lights=False)
    if anim:
        kw["export_animation_mode"] = 'SCENE'
        kw["export_force_sampling"] = True
    bpy.ops.export_scene.gltf(**kw)
    print("EXPORTADO", ruta, os.path.getsize(ruta) // 1024, "KB")


if __name__ == "__main__":
    solo = os.environ.get("INCISO_SOLO", "")
    if solo in ("", "sala"):
        construir_sala()
    if solo in ("", "criaturas"):
        construir_criaturas()
    print("INCISO_CONSTRUCCION_OK")
