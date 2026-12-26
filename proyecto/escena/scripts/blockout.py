"""Fase (b): blockout del taller en el marco de la cámara original + render de comparación.
Uso: blender -b -P blockout.py -- [salida.png]
Las posiciones se anclan con P(px, py, D): píxel del canon (1672x941) y profundidad D (m).
"""
import bpy, math, sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from comun import *

K = CAM_SENSOR / CAM_LENS / RES[0]          # tan por píxel


def P(px, py, D):
    return Vector(((px - RES[0] / 2) * K * D, D, CAM_LOC[2] - (py - RES[1] / 2) * K * D))


# Ejes del banco (deducidos del borde frontal del tablero en el canon)
BENCH_TOP = 1.0
E1 = Vector((-0.285, 1.96)); E2 = Vector((0.30, 1.21))
DIR = (E2 - E1).normalized()                  # a lo largo del banco (hacia la cámara, derecha)
NRM = Vector((DIR.y * -1, DIR.x)) * -1        # hacia el fondo
if NRM.dot(Vector((0, 1))) < 0: NRM = -NRM
ANG = math.atan2(DIR.y, DIR.x)


def en_banco(t, n, z=BENCH_TOP):
    """t: metros a lo largo del borde frontal desde E1; n: metros hacia el fondo."""
    p = E1 + DIR * t + NRM * n
    return Vector((p.x, p.y, z))


def construir(col):
    caja("floor", col, (0, 3, -0.05), (16, 16, 0.1))
    # banco
    BL, BD = 3.8, 0.9
    c = en_banco(0.5, BD / 2, BENCH_TOP - 0.04)
    caja("bench_top", col, c, (BL, BD, 0.08), ANG)
    for t in (-1.3, 2.2):
        for n in (0.08, BD - 0.08):
            caja("bench_leg", col, en_banco(t, n, BENCH_TOP / 2 - 0.04), (0.1, 0.1, BENCH_TOP - 0.08), ANG)
    # caja de tipos (Inciso de pie encima)
    p = P(1195, 750, 1.75)
    caja("type_case", col, (p.x, 1.9, BENCH_TOP + 0.055), (0.5, 0.3, 0.11), math.radians(-4))
    # libros
    p = P(822, 700, 2.15)
    for i, (dx, rz) in enumerate([(0.0, 0.03), (0.01, -0.02), (-0.03, 0.05)]):
        caja(f"book{i}", col, (p.x + dx, 2.2, BENCH_TOP + 0.042 + i * 0.084), (0.34, 0.25, 0.08), rz)
    # frascos y mortero
    p = P(915, 730, 1.85); cilindro("ink_bottle", col, (p.x, 1.85, BENCH_TOP + 0.07), 0.05, 0.14)
    p = P(1360, 820, 1.3); cilindro("mortar", col, (p.x, 1.3, BENCH_TOP + 0.05), 0.1, 0.1)
    p = P(1615, 720, 1.35); cilindro("red_jar", col, (p.x, 1.35, BENCH_TOP + 0.09), 0.07, 0.18)
    # prensa: volante, rodillo, peine, platina, columnas
    w = P(1360, 310, 2.8)
    cilindro("press_wheel", col, w, 0.65, 0.05, rot=(math.radians(90), 0, ANG + math.radians(90)), verts=48)
    r0 = P(1365, 315, 2.45); r1 = P(1620, 245, 2.0)
    mid = (r0 + r1) / 2; L = (r1 - r0).length; d = (r1 - r0).normalized()
    cyl = cilindro("press_roller", col, mid, 0.085, L)
    cyl.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    p = P(1420, 400, 2.3); caja("press_comb", col, p, (0.12, 0.45, 0.1), ANG + math.radians(90))
    p = P(1440, 650, 2.1); caja("press_bed", col, (p.x, p.y, 1.13), (0.5, 0.7, 0.06), ANG)
    p = P(1640, 500, 1.95); caja("press_col", col, (p.x, p.y, 1.2), (0.12, 0.12, 2.4))
    p = P(1355, 500, 2.35); caja("press_col2", col, (p.x, p.y, 1.2), (0.1, 0.1, 2.4))
    # lámpara
    s = P(1105, 190, 2.6); cilindro("lamp_shade", col, s, 0.1, 0.08, r2=0.03)
    # muro derecho (papel pintado) paralelo al banco
    wc = en_banco(1.0, BD + 0.75, 1.8)
    caja("wall_right", col, wc, (6, 0.1, 3.6), ANG)
    # pasillo de archivadores (fondo, centro-izquierda)
    for i, (px, D, h) in enumerate([(560, 2.6, 3.0), (745, 4.2, 2.4), (690, 6.5, 3.2), (800, 8.0, 2.6)]):
        p = P(px, 470, D); caja(f"cabinet{i}", col, (p.x, D, h / 2), (0.6, 0.5, h))
    for i, (px, D) in enumerate([(930, 5.5), (1000, 7.5)]):
        p = P(px, 470, D); caja(f"cabinetR{i}", col, (p.x, D, 1.5), (0.6, 0.5, 3.0))
    caja("back_wall", col, (0, 11, 2.5), (12, 0.2, 5))
    # tuberías altas
    p = P(745, 120, 4.2); tubo_curva("pipe0", col, [(p.x, 4.2, 0), (p.x, 4.2, p.z), (p.x + 1.5, 4.6, p.z)], 0.07)
    # masa oscura izquierda
    caja("left_mass", col, (-1.4, 2.5, 1.6), (0.6, 3.5, 3.2))


if __name__ == "__main__":
    limpiar()
    col = coleccion("Blockout")
    construir(col)
    cam = camara_original()
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'; sc.display.shading.color_type = 'RANDOM'
    sc.display.shading.show_object_outline = True
    sc.render.resolution_percentage = 50
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else str(RENDER / "blockout_cam.png")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(ESCENA / "blockout.blend"))
