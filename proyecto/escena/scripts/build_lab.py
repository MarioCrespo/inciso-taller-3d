"""Fase (c): construye el taller de Inciso con geometría detallada y materiales procedimentales.
Uso:  blender -b -P build_lab.py -- [--render]
Genera trabajo/escena/inciso_lab.blend (+ render de control desde la cámara original).
Marco: cámara original en (0,0,1.35) mirando +Y. Unidades: metros (hipótesis de escala en DECISIONES.md).
"""
import bpy, bmesh, math, random, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from comun import *
import materiales as M

random.seed(7)
K = CAM_SENSOR / CAM_LENS / RES[0]


def P(px, py, D):
    return Vector(((px - RES[0] / 2) * K * D, D, CAM_LOC[2] - (py - RES[1] / 2) * K * D))


BENCH_TOP = 1.0
E1 = Vector((-0.285, 1.96)); E2 = Vector((0.30, 1.21))
DIR = (E2 - E1).normalized()
NRM = Vector((-DIR.y, DIR.x))
if NRM.y < 0: NRM = -NRM
ANG = math.atan2(DIR.y, DIR.x)
BD = 0.9          # fondo del banco
T0, T1 = -0.35, 2.2   # extensión del banco a lo largo del borde
N_WALL = 1.8      # muro de la prensa


def B(t, n, z=0.0):
    p = E1 + DIR * t + NRM * n
    return Vector((p.x, p.y, z))


COLLIDERS = []   # cajas orientadas para la web: centro xy, semiejes, ángulo, zmin, zmax


def collider(nombre, centro, hx, hy, ang, zmin=0.0, zmax=3.0):
    COLLIDERS.append(dict(name=nombre, x=round(centro[0], 4), y=round(centro[1], 4),
                          hx=round(hx, 4), hy=round(hy, 4), ang=round(ang, 5), zmin=zmin, zmax=zmax))


def unir(objs, nombre):
    objs = [aplicar_todo(o) for o in objs]
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = nombre; ob.data.name = nombre
    return ob


def mat(ob, m):
    return M.asignar(ob, m)


def bev(ob, w=0.004, s=2):
    m = ob.modifiers.new("bev", 'BEVEL'); m.width = w; m.segments = s; m.limit_method = 'ANGLE'
    return ob


# ---------------------------------------------------------------- materiales
MAT = {}


def materiales():
    MAT['madera'] = M.madera("madera_banco", 0.0, (1, 1, 14))
    MAT['madera_osc'] = M.madera("madera_oscura", 0.45, (1, 1, 10))
    MAT['madera_caja'] = M.madera("madera_caja", -0.25, (1, 1, 22))
    MAT['hierro'] = M.hierro("hierro_prensa", 0.6)
    MAT['hierro_osc'] = M.hierro("hierro_oscuro", 0.3, (0.025, 0.028, 0.03))
    MAT['laton'] = M.laton("laton")
    MAT['plomo'] = M.color("plomo_tipos", (0.22, 0.21, 0.2), 0.45, 0.8, 0.25, escala=60)
    MAT['papel'] = M.color("papel_viejo", (0.62, 0.52, 0.36), 0.8, 0, 0.25, escala=20)
    MAT['papel_blanco'] = M.color("papel_blanco", (0.78, 0.74, 0.66), 0.7, 0, 0.1)
    MAT['cuero'] = M.color("cuero_libro", (0.17, 0.08, 0.04), 0.65, 0, 0.35, escala=18)
    MAT['cuero2'] = M.color("cuero_libro2", (0.12, 0.07, 0.04), 0.65, 0, 0.35, escala=18)
    MAT['paginas'] = M.color("paginas", (0.45, 0.36, 0.22), 0.85, 0, 0.3, escala=90)
    MAT['ambar'] = M.color("vidrio_ambar", (0.22, 0.09, 0.02), 0.15, 0, 0.2)
    MAT['rojo'] = M.color("tinta_roja", (0.28, 0.02, 0.015), 0.2, 0, 0.2)
    MAT['corcho'] = M.color("corcho", (0.2, 0.12, 0.07), 0.9, 0, 0.3, escala=60)
    MAT['ceramica'] = M.color("mortero", (0.13, 0.07, 0.045), 0.7, 0, 0.3)
    MAT['rodillo'] = M.color("rodillo_rojo", (0.30, 0.05, 0.03), 0.4, 0, 0.35, escala=8)
    MAT['pared'] = M.papel_pintado()
    MAT['yeso'] = M.color("yeso_azul", (0.05, 0.07, 0.085), 0.9, 0, 0.3, escala=4)
    MAT['suelo'] = M.suelo()
    MAT['archivo'] = M.color("archivador", (0.06, 0.075, 0.085), 0.55, 0.5, 0.25, escala=10)
    MAT['tubo'] = M.hierro("tuberia", 0.4, (0.04, 0.05, 0.055))
    MAT['tinta_blanca'] = M.color("tinta_blanca", (0.85, 0.82, 0.74), 0.25, 0, 0.05)
    MAT['bombilla'] = M.emisivo("bombilla", (1.0, 0.65, 0.3), 40)
    MAT['cuerda'] = M.color("cuerda", (0.05, 0.045, 0.04), 0.9)
    MAT['vidrio_azul'] = M.color("vidrio_azul", (0.03, 0.08, 0.12), 0.15)
    MAT['vidrio_verde'] = M.color("vidrio_verde", (0.03, 0.1, 0.05), 0.15)
    MAT['tela'] = M.color("tela", (0.25, 0.2, 0.14), 0.95, 0, 0.3, escala=40)


# ---------------------------------------------------------------- banco y objetos
def banco(col):
    objs = []
    L = T1 - T0
    # tablones con pequeñas diferencias
    n_tab = 6; w = BD / n_tab
    for i in range(n_tab):
        c = B((T0 + T1) / 2 + random.uniform(-0.01, 0.01), w * (i + 0.5), BENCH_TOP - 0.03 + random.uniform(-0.003, 0.003))
        o = caja("tablon", col, c, (L, w - 0.006, 0.06), ANG + random.uniform(-0.003, 0.003))
        o.rotation_euler.x = random.uniform(-0.006, 0.006)
        bev(o, 0.006); objs.append(mat(o, MAT['madera']))
    # faldón frontal y trasero
    for n in (0.02, BD - 0.02):
        o = caja("faldon", col, B((T0 + T1) / 2, n, BENCH_TOP - 0.13), (L - 0.1, 0.04, 0.14), ANG)
        bev(o, 0.008); objs.append(mat(o, MAT['madera_osc']))
    # patas y travesaños
    for t in (T0 + 0.1, T1 - 0.1):
        for n in (0.07, BD - 0.07):
            o = caja("pata", col, B(t, n, (BENCH_TOP - 0.06) / 2), (0.11, 0.11, BENCH_TOP - 0.06), ANG)
            bev(o, 0.01); objs.append(mat(o, MAT['madera_osc']))
        o = caja("trav", col, B(t, BD / 2, 0.18), (0.06, BD - 0.1, 0.06), ANG); objs.append(mat(o, MAT['madera_osc']))
    # balda inferior con cajas
    o = caja("balda", col, B((T0 + T1) / 2, BD / 2, 0.22), (L - 0.25, BD - 0.15, 0.04), ANG)
    objs.append(mat(o, MAT['madera_osc']))
    for i, t in enumerate([0.2, 0.75, 1.5]):
        o = caja("caja_baja", col, B(t, BD / 2, 0.36), (0.42, 0.5, 0.24), ANG + random.uniform(-0.1, 0.1))
        bev(o, 0.01); objs.append(mat(o, MAT['madera_caja']))
    ob = unir(objs, "SM_banco")
    collider("banco", B((T0 + T1) / 2, BD / 2), (T1 - T0) / 2, BD / 2, ANG, 0, BENCH_TOP)
    return ob


def caja_tipos(col):
    objs = []
    c = Vector((0.386, 1.9, BENCH_TOP))
    W, D, H = 0.5, 0.3, 0.11
    rz = math.radians(-4)
    rot = Matrix.Rotation(rz, 4, 'Z')
    def loc(x, y, z):
        return c + (rot @ Vector((x, y, z)))
    # paredes (caja hueca) y fondo
    th = 0.014
    for (x, y, sx, sy) in [(0, -D / 2 + th / 2, W, th), (0, D / 2 - th / 2, W, th),
                           (-W / 2 + th / 2, 0, th, D), (W / 2 - th / 2, 0, th, D)]:
        o = caja("pared_caja", col, loc(x, y, H / 2), (sx, sy, H), rz); bev(o, 0.002); objs.append(mat(o, MAT['madera_caja']))
    o = caja("fondo_caja", col, loc(0, 0, H - 0.03), (W - 0.02, D - 0.02, 0.01), rz); objs.append(mat(o, MAT['madera_osc']))
    # cajetines
    for i in range(1, 8):
        x = -W / 2 + i * W / 8
        o = caja("sep", col, loc(x, 0, H - 0.015), (0.005, D - 0.02, 0.03), rz); objs.append(mat(o, MAT['madera_caja']))
    for j in range(1, 4):
        y = -D / 2 + j * D / 4
        o = caja("sep", col, loc(0, y, H - 0.015), (W - 0.02, 0.005, 0.03), rz); objs.append(mat(o, MAT['madera_caja']))
    # colas de milano (cuñas en las esquinas delanteras)
    for sx in (-1, 1):
        for k in range(3):
            o = caja("cola", col, loc(sx * (W / 2 - 0.004), -D / 2 + 0.03, 0.02 + k * 0.035), (0.01, 0.05, 0.018), rz)
            objs.append(mat(o, MAT['madera_osc']))
    # tipos dentro de los cajetines
    for i in range(8):
        for j in range(4):
            for k in range(random.randint(2, 5)):
                x = -W / 2 + (i + 0.5) * W / 8 + random.uniform(-0.018, 0.018)
                y = -D / 2 + (j + 0.5) * D / 4 + random.uniform(-0.025, 0.025)
                o = caja("tipo", col, loc(x, y, H - 0.022), (0.014, 0.014, 0.022), rz + random.uniform(-0.4, 0.4))
                objs.append(mat(o, MAT['plomo']))
    ob = unir(objs, "SM_caja_tipos")
    collider("caja_tipos", c, W / 2, D / 2, rz, BENCH_TOP, BENCH_TOP + H)
    return ob


def libro(col, c, rz, w=0.34, d=0.25, h=0.082, cuero='cuero'):
    objs = []
    rot = Matrix.Rotation(rz, 4, 'Z')
    L = lambda x, y, z: c + rot @ Vector((x, y, z))
    o = caja("tapa", col, L(0, 0, -h / 2 + 0.006), (w, d, 0.012), rz); bev(o, 0.004); objs.append(mat(o, MAT[cuero]))
    o = caja("tapa", col, L(0, 0, h / 2 - 0.006), (w, d, 0.012), rz); bev(o, 0.004); objs.append(mat(o, MAT[cuero]))
    o = caja("hojas", col, L(0.006, 0.004, 0), (w - 0.02, d - 0.012, h - 0.022), rz); objs.append(mat(o, MAT['paginas']))
    # lomo redondeado hacia la cámara (-y local)
    o = cilindro("lomo", col, L(0, -d / 2 + 0.006, 0), h / 2, w, rot=(0, math.radians(90), rz), verts=20)
    o.scale = (1, 0.45, 1); objs.append(mat(o, MAT[cuero]))
    for k in (-0.11, -0.04, 0.04, 0.11):
        o = cilindro("nervio", col, L(k, -d / 2 + 0.003, 0), h / 2 + 0.004, 0.012, rot=(0, math.radians(90), rz), verts=16)
        o.scale = (1, 0.5, 1); objs.append(mat(o, MAT['cuero2']))
    return objs


def objetos_banco(col):
    objs = []
    p = P(822, 700, 2.15)
    for i, (dx, rz, cu) in enumerate([(0.0, 0.03, 'cuero'), (0.012, -0.03, 'cuero2'), (-0.03, 0.06, 'cuero')]):
        objs += libro(col, Vector((p.x + dx, 2.2, BENCH_TOP + 0.041 + i * 0.083)), rz, cuero=cu)
    collider("libros", (p.x, 2.2), 0.2, 0.15, 0, BENCH_TOP, BENCH_TOP + 0.25)
    # frasco ámbar (torno)
    p = P(915, 730, 1.85)
    prof = [(0.0, 0), (0.05, 0), (0.054, 0.01), (0.054, 0.085), (0.045, 0.105), (0.022, 0.115), (0.02, 0.13), (0.024, 0.135), (0.0, 0.135)]
    o = torno("frasco", col, prof, (p.x, 1.85, BENCH_TOP)); objs.append(mat(o, MAT['ambar']))
    o = cilindro("corcho", col, (p.x, 1.85, BENCH_TOP + 0.15), 0.02, 0.035, r2=0.023); objs.append(mat(o, MAT['corcho']))
    # mortero y mano
    p = P(1360, 820, 1.3)
    prof = [(0.0, 0.0), (0.085, 0.0), (0.1, 0.03), (0.105, 0.085), (0.098, 0.1), (0.088, 0.1), (0.08, 0.05), (0.0, 0.035)]
    o = torno("mortero", col, prof, (p.x, 1.3, BENCH_TOP)); objs.append(mat(o, MAT['ceramica']))
    o = cilindro("mano", col, (p.x + 0.04, 1.32, BENCH_TOP + 0.11), 0.018, 0.2, rot=(math.radians(-15), math.radians(40), 0), r2=0.026)
    objs.append(mat(o, MAT['madera_osc']))
    # frasco de tinta roja en primer término
    p = P(1615, 720, 1.35)
    prof = [(0.0, 0), (0.07, 0), (0.075, 0.015), (0.075, 0.15), (0.06, 0.17), (0.045, 0.175), (0.045, 0.195), (0.0, 0.195)]
    o = torno("frasco_rojo", col, prof, (p.x, 1.35, BENCH_TOP)); objs.append(mat(o, MAT['rojo']))
    # tipos sueltos sobre el banco (posiciones del canon)
    for (px, py, D) in [(815, 770, 2.0), (985, 795, 1.8), (1035, 797, 1.8), (1100, 830, 1.62),
                        (1200, 850, 1.5), (1520, 790, 1.45), (1570, 830, 1.38), (720, 760, 2.1)]:
        q = P(px, py, D)
        o = caja("tipo_suelto", col, (q.x, D, BENCH_TOP + 0.014), (0.04, 0.03, 0.028), random.uniform(-0.5, 0.5))
        bev(o, 0.002); objs.append(mat(o, MAT['plomo']))
    # letras con tinta blanca (e, a, n) junto a la prensa
    for ch, (px, py, D, s) in {'e': (1462, 492, 2.1, 0.06), 'a': (1510, 562, 2.05, 0.06), 'n': (1447, 612, 2.04, 0.065)}.items():
        q = P(px, py, D)
        cu = bpy.data.curves.new("letra_" + ch, 'FONT'); cu.body = ch; cu.size = s; cu.extrude = 0.006
        cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        lo = bpy.data.objects.new("letra_" + ch, cu); col.objects.link(lo)
        lo.location = q; lo.rotation_euler = (math.radians(90), 0, ANG + math.radians(55))
        objs.append(mat(lo, MAT['hierro_osc']))
        o = cilindro("gota", col, q - Vector((0, 0, s * 0.45)), 0.0035, s * 0.5, r2=0.002); objs.append(mat(o, MAT['tinta_blanca']))
        o = bpy.data.objects.new("gota_b", bpy.data.meshes.new("gb")); col.objects.link(o)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.005); bm.to_mesh(o.data); bm.free()
        o.location = q - Vector((0, 0, s * 0.75)); objs.append(mat(o, MAT['tinta_blanca']))
    # hoja blanca bajo la n, sobre la platina
    q = P(1440, 640, 2.04)
    o = caja("hoja", col, (q.x, q.y, 1.161), (0.22, 0.16, 0.002), ANG); objs.append(mat(o, MAT['papel_blanco']))
    return unir(objs, "SM_objetos_banco")


# ---------------------------------------------------------------- prensa
def prensa(col):
    objs = []
    n_c = 1.28
    # base sobre el suelo (dos bastidores laterales de hierro con arco)
    for t in (0.33, 1.95):
        o = caja("bastidor", col, B(t, n_c, 0.55), (0.1, 0.8, 1.1), ANG); bev(o, 0.015); objs.append(mat(o, MAT['hierro']))
        o = caja("pie", col, B(t, n_c, 0.05), (0.2, 0.95, 0.1), ANG); bev(o, 0.01); objs.append(mat(o, MAT['hierro_osc']))
    # cuerpo bajo entre bastidores
    o = caja("cuerpo", col, B(1.14, n_c, 0.75), (1.6, 0.55, 0.6), ANG); bev(o, 0.02); objs.append(mat(o, MAT['hierro_osc']))
    # platina (mesa de impresión) sobre la trasera del banco
    o = caja("platina", col, B(1.12, 1.2, 1.12), (1.75, 0.72, 0.07), ANG); bev(o, 0.01); objs.append(mat(o, MAT['hierro']))
    o = caja("platina_borde", col, B(1.12, 0.86, 1.10), (1.75, 0.05, 0.11), ANG); bev(o, 0.006); objs.append(mat(o, MAT['madera_osc']))
    # columnas
    for t in (0.37, 0.75, 1.55, 1.95):
        o = cilindro("columna", col, B(t, 1.0, 1.65), 0.045, 1.05, verts=24); objs.append(mat(o, MAT['hierro']))
        for z in (1.18, 1.45, 2.15):
            o = cilindro("anillo", col, B(t, 1.0, z), 0.062, 0.05, verts=24); bev(o, 0.008); objs.append(mat(o, MAT['hierro_osc']))
        o = caja("zocalo_col", col, B(t, 1.0, 1.24), (0.12, 0.12, 0.08), ANG); bev(o, 0.01); objs.append(mat(o, MAT['hierro_osc']))
        o = cilindro("columna_tr", col, B(t, 1.55, 1.65), 0.04, 1.05, verts=16); objs.append(mat(o, MAT['hierro']))
    # cabezal superior
    o = caja("cabezal", col, B(1.16, 1.28, 2.24), (1.75, 0.7, 0.16), ANG); bev(o, 0.02); objs.append(mat(o, MAT['hierro']))
    o = caja("viga", col, B(1.16, 1.0, 1.82), (1.7, 0.1, 0.09), ANG); bev(o, 0.01); objs.append(mat(o, MAT['hierro']))
    # peine dorado de tipos (dientes) bajo la viga
    o = caja("peine", col, B(0.85, 1.02, 1.43), (1.0, 0.1, 0.04), ANG); bev(o, 0.005); objs.append(mat(o, MAT['laton']))
    for k in range(22):
        t = 0.38 + k * 0.045
        o = caja("diente", col, B(t, 0.99, 1.38), (0.022, 0.04, 0.07 + random.uniform(-0.01, 0.01)), ANG)
        bev(o, 0.003); objs.append(mat(o, MAT['laton']))
    # rodillo rojo con ejes
    a, b = B(0.37, 1.05, 1.585), B(1.55, 1.05, 1.585)
    mid = (a + b) / 2; d = (b - a).normalized()
    o = cilindro("rodillo", col, mid, 0.088, (b - a).length - 0.08, verts=40); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['rodillo']))
    o = cilindro("eje", col, mid, 0.022, (b - a).length + 0.12, verts=16); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['hierro_osc']))
    for e in (a, b):
        o = cilindro("tapa_rod", col, e + d * (0.04 if e is a else -0.04), 0.07, 0.03, verts=24); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        objs.append(mat(o, MAT['hierro']))
    # volante (plano perpendicular al banco)
    wc = B(0.27, 1.19, 1.6)
    WANG = ANG + math.radians(10)          # más de canto, como la elipse del canon (≈0,41)
    WDIR = Vector((math.cos(WANG), math.sin(WANG), 0))
    R = 0.585
    rot = Euler((0, 0, WANG)).to_matrix().to_4x4()
    def wl(u, v, w=0.0):   # u: a lo largo de NRM, v: z, w: a lo largo de DIR
        return wc + rot @ Vector((w, u, v))
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, segments=64, radius=R)
    rim = bpy.data.objects.new("llanta", bpy.data.meshes.new("llanta")); col.objects.link(rim)
    bm.to_mesh(rim.data); bm.free()
    rim.location = wc; rim.rotation_euler = (0, math.radians(90), ANG)
    sk = rim.modifiers.new("sk", 'SOLIDIFY'); sk.thickness = 0.06
    sc = rim.modifiers.new("sc", 'SCREW')  # no-op placeholder removed below
    rim.modifiers.remove(sc)
    o = bpy.data.objects.new("llanta_t", None)
    # llanta como tubo toroidal aplanado
    tor = bpy.data.meshes.new("llanta_m"); bm = bmesh.new()
    segs, rs = 72, 12
    ring = []
    for i in range(segs):
        a0 = 2 * math.pi * i / segs
        rr = []
        for j in range(rs):
            b0 = 2 * math.pi * j / rs
            r_ = R + 0.035 * math.cos(b0); h_ = 0.028 * math.sin(b0)
            rr.append(bm.verts.new((h_, r_ * math.cos(a0), r_ * math.sin(a0))))
        ring.append(rr)
    for i in range(segs):
        A, Bv = ring[i], ring[(i + 1) % segs]
        for j in range(rs):
            bm.faces.new((A[j], Bv[j], Bv[(j + 1) % rs], A[(j + 1) % rs]))
    bm.to_mesh(tor); bm.free()
    bpy.data.objects.remove(rim)
    rimo = bpy.data.objects.new("llanta", tor); col.objects.link(rimo)
    rimo.location = wc; rimo.rotation_euler = (0, 0, WANG); objs.append(mat(rimo, MAT['hierro']))
    # radios curvos (6) y cubo
    for k in range(6):
        a0 = 2 * math.pi * k / 6 + 0.3
        pts = []
        for s in range(7):
            f = s / 6
            ang = a0 + 0.35 * math.sin(f * math.pi)
            r_ = 0.07 + f * (R - 0.09)
            pts.append(wl(r_ * math.cos(ang), r_ * math.sin(ang), 0))
        o = tubo_curva("radio", col, pts, 0.018); objs.append(mat(o, MAT['hierro']))
    # disco interior tras los radios: recibe la pintura del volante en lugar del muro (evita fantasmas)
    o = cilindro("disco_volante", col, wc + WDIR * 0.03, R - 0.01, 0.008, verts=64); o.rotation_euler = WDIR.to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['hierro_osc']))
    o = cilindro("cubo", col, wc, 0.08, 0.12, verts=24); o.rotation_euler = WDIR.to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['hierro_osc']))
    o = cilindro("eje_vol", col, wl(0, 0, 0.2), 0.03, 0.45, verts=16); o.rotation_euler = WDIR.to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['hierro_osc']))
    # engranaje en el lado del volante
    g = wl(0.05, 0.42, 0.13)
    o = cilindro("engranaje", col, g, 0.14, 0.04, verts=40); o.rotation_euler = DIR.to_3d().to_track_quat('Z', 'Y').to_euler()
    objs.append(mat(o, MAT['hierro']))
    for k in range(20):
        a0 = 2 * math.pi * k / 20
        q = wl(0.05 + 0.15 * math.cos(a0), 0.42 + 0.15 * math.sin(a0), 0.13)
        o = caja("diente_eng", col, q, (0.025, 0.025, 0.035), ANG); objs.append(mat(o, MAT['hierro']))
    ob = unir(objs, "SM_prensa")
    collider("prensa", B(1.14, n_c), 0.95, 0.5, ANG, 0, 2.4)
    collider("volante", B(0.245, 1.19), 0.12, 0.6, ANG, 0, 2.2)
    return ob


# ---------------------------------------------------------------- lámpara
def lampara(col, thin):
    objs = []
    s = P(1105, 190, 2.75)                       # centro de la pantalla
    prof = [(0.0, 0.07), (0.03, 0.068), (0.045, 0.055), (0.085, 0.02), (0.105, -0.005), (0.11, -0.012), (0.1, -0.012), (0.08, 0.012), (0.03, 0.05), (0.0, 0.055)]
    o = torno("pantalla", col, prof, s, verts=48); objs.append(mat(o, MAT['hierro']))
    o = cilindro("casquillo", col, s + Vector((0, 0, 0.09)), 0.022, 0.05, verts=16); objs.append(mat(o, MAT['laton']))
    # brazo hasta el muro
    wall = P(1265, 65, 3.38)
    top = s + Vector((0, 0, 0.13))
    pts = [s + Vector((0, 0, 0.1)), top, top + Vector((0.0, 0.05, 0.06)), top + Vector((0.08, 0.15, 0.1)),
           wall + Vector((-0.05, -0.02, 0.02)), wall]
    o = bezier("brazo", col, pts, 0.011, 16); objs.append(mat(o, MAT['hierro_osc']))
    o = caja("placa_muro", col, wall, (0.09, 0.02, 0.14), ANG); bev(o, 0.005); objs.append(mat(o, MAT['hierro_osc']))
    # bombilla
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.032)
    bo = mesh_obj("bombilla", bm, col); bo.location = s - Vector((0, 0, 0.04)); mat(bo, MAT['bombilla'])
    bo["web_emissive"] = True
    # jaula de alambre (fina: no se hornea)
    cage = []
    c0 = s - Vector((0, 0, 0.01))
    for k in range(8):
        a = 2 * math.pi * k / 8
        pts = [c0 + Vector((0.075 * math.cos(a), 0.075 * math.sin(a), 0)),
               c0 + Vector((0.07 * math.cos(a), 0.07 * math.sin(a), -0.045)),
               c0 + Vector((0.04 * math.cos(a), 0.04 * math.sin(a), -0.085)),
               c0 + Vector((0.0, 0.0, -0.095))]
        cage.append(bezier("alambre", thin, pts, 0.0022, 8))
    for z, r in ((-0.03, 0.073), (-0.065, 0.058)):
        pts = [c0 + Vector((r * math.cos(2 * math.pi * i / 24), r * math.sin(2 * math.pi * i / 24), z)) for i in range(24)]
        cage.append(tubo_curva("aro", thin, pts, 0.0022, cerrado=True))
    for c in cage: mat(c, MAT['hierro_osc'])
    jaula = unir(cage, "TH_jaula")
    return unir(objs, "SM_lampara"), bo, jaula, s - Vector((0, 0, 0.04))


# ---------------------------------------------------------------- archivadores
def archivador(col, c, rz, w=0.6, d=0.5, h=2.4, filas=8, cols=2, frente=-1):
    """frente: dirección local Y de la cara con cajones (+1 / -1)."""
    objs = []
    rot = Matrix.Rotation(rz, 4, 'Z')
    L = lambda x, y, z: Vector(c) + rot @ Vector((x, y, z))
    o = caja("cuerpo", None or bpy.context.scene.collection, L(0, 0, h / 2), (w, d, h), rz)
    link(o, col); bev(o, 0.006); objs.append(mat(o, MAT['archivo']))
    ch = (h - 0.1) / filas; cw = (w - 0.04) / cols
    for i in range(filas):
        for j in range(cols):
            x = -w / 2 + 0.02 + cw * (j + 0.5); z = 0.08 + ch * (i + 0.5)
            yf = frente * (d / 2 + 0.008)
            o = caja("cajon", col, L(x, yf, z), (cw - 0.02, 0.016, ch - 0.02), rz); bev(o, 0.004); objs.append(mat(o, MAT['archivo']))
            o = caja("asa", col, L(x, yf + frente * 0.014, z - ch * 0.15), (cw * 0.3, 0.012, 0.012), rz); objs.append(mat(o, MAT['laton']))
            o = caja("etiqueta", col, L(x, yf + frente * 0.009, z + ch * 0.18), (cw * 0.28, 0.004, ch * 0.18), rz); objs.append(mat(o, MAT['papel']))
    return objs


def pasillo(col):
    objs = []
    # fila izquierda (frentes hacia +x)
    y = 3.2
    while y < 10.2:
        h = random.choice([2.6, 3.0, 3.4, 2.8])
        objs += archivador(col, (-0.85, y + 0.3, 0), math.radians(90), 0.6, 0.5, h, int(h / 0.32), 2, frente=-1)
        collider("arch_izq", (-0.85, y + 0.3), 0.25, 0.3, 0)
        y += 0.62
    # fila derecha (frentes hacia -x)
    y = 3.9
    while y < 10.2:
        h = random.choice([2.4, 2.9, 3.3])
        objs += archivador(col, (0.72, y + 0.3, 0), math.radians(90), 0.6, 0.5, h, int(h / 0.32), 2, frente=1)
        collider("arch_der", (0.72, y + 0.3), 0.25, 0.3, 0)
        y += 0.62
    # isla central (archivador del canon, de frente)
    objs += archivador(col, (-0.17, 4.55, 0), 0.0, 0.42, 0.4, 2.35, 7, 1, frente=-1)
    collider("arch_isla", (-0.17, 4.55), 0.21, 0.2, 0)
    collider("pasillo_fin", (0.0, 4.9), 1.2, 0.2, 0)   # barrera: el fondo no es accesible
    # muro del fondo
    o = caja("fondo", col, (0, 10.6, 2.6), (6, 0.2, 5.2)); objs.append(mat(o, MAT['yeso']))
    return unir(objs, "SM_pasillo")


def tuberias(col, thin):
    objs = []
    # tubería principal que baja (canon: codos sobre el pasillo)
    p = P(735, 100, 3.6)
    pts = [(p.x, 3.6, 0.0), (p.x, 3.6, 2.9), (p.x, 3.6, 3.25), (p.x + 0.25, 3.6, 3.45), (p.x + 2.0, 3.6, 3.45)]
    o = tubo_curva("tubo1", col, pts, 0.07); objs.append(mat(o, MAT['tubo']))
    for z in (1.0, 2.0, 2.9):
        o = cilindro("brida", col, (p.x, 3.6, z), 0.095, 0.04); objs.append(mat(o, MAT['tubo']))
    p2 = P(800, 60, 4.6)
    o = tubo_curva("tubo2", col, [(p2.x - 3, 4.6, 3.55), (p2.x, 4.6, 3.55), (p2.x + 0.2, 4.6, 3.35), (p2.x + 0.2, 4.6, 0)], 0.06)
    objs.append(mat(o, MAT['tubo']))
    o = tubo_curva("tubo3", col, [(-3.4, 0.5, 3.8), (2.6, 0.5, 3.8)], 0.08); objs.append(mat(o, MAT['tubo']))
    o = tubo_curva("tubo4", col, [(-0.3, -3.2, 3.6), (-0.3, 10.5, 3.6)], 0.05); objs.append(mat(o, MAT['tubo']))
    # cordeles con papeles (catenaria) — canon: dos cordeles sobre el pasillo
    papeles = []
    cuerdas = []
    for (a, b, sag, n) in [(P(740, 175, 3.4), P(1030, 160, 3.0), 0.16, 6), (P(700, 340, 4.0), P(1000, 330, 3.3), 0.12, 5)]:
        pts = []
        for i in range(21):
            f = i / 20
            q = a.lerp(b, f); q.z -= sag * 4 * f * (1 - f)
            pts.append(q)
        cuerdas.append(mat(tubo_curva("cordel", thin, pts, 0.003), MAT['cuerda']))
        for k in range(n):
            f = (k + 0.5) / n + random.uniform(-0.03, 0.03)
            q = a.lerp(b, f); q.z -= sag * 4 * f * (1 - f)
            w, h = random.uniform(0.05, 0.075), random.uniform(0.065, 0.095)
            o = caja("papel", col, q - Vector((0, 0, h / 2)), (w, 0.002, h), random.uniform(-0.3, 0.3))
            o.rotation_euler.x = random.uniform(-0.1, 0.1); papeles.append(mat(o, MAT['papel']))
            o = caja("pinza", col, q - Vector((0, 0, 0.012)), (0.012, 0.01, 0.03), 0); papeles.append(mat(o, MAT['madera']))
    return unir(objs + papeles, "SM_tuberias"), unir(cuerdas, "TH_cordeles")


# ---------------------------------------------------------------- sala (muros, suelo, techo) y zona oculta
def sala(col):
    objs = []
    o = caja("suelo", col, (-0.4, 3.6, -0.05), (7.2, 14.6, 0.1)); objs.append(mat(o, MAT['suelo']))
    suelo = unir([o], "SM_suelo"); objs = []
    # muro de la prensa (papel pintado), entre esquina C1 y el muro derecho
    s_l, s_r = -1.19, 2.6
    a, b = B(s_l, N_WALL), B(s_r, N_WALL)
    c = (a + b) / 2; L = (b - a).length
    o = caja("muro_prensa", col, (c.x, c.y, 2.1), (L, 0.12, 4.2), ANG); objs.append(mat(o, MAT['pared']))
    o = caja("zocalo", col, (c.x, c.y, 0.45), (L, 0.16, 0.9), ANG); objs.append(mat(o, MAT['madera_osc']))
    collider("muro_prensa", (c.x, c.y), L / 2, 0.1, ANG)
    # muros de la sala
    for nombre, cen, tam in [("muro_izq", (-3.5, 3.6, 2.1), (0.2, 14.6, 4.2)),
                             ("muro_atras", (-0.4, -3.3, 2.1), (7.2, 0.2, 4.2)),
                             ("muro_der", (2.7, -1.2, 2.1), (0.2, 4.4, 4.2)),
                             ("muro_pasillo_der", (1.25, 7.2, 2.1), (0.2, 7.0, 4.2))]:
        o = caja(nombre, col, cen, tam); objs.append(mat(o, MAT['yeso']))
        collider(nombre, cen[:2], tam[0] / 2, tam[1] / 2, 0)
    o = caja("techo", col, (-0.4, 3.6, 4.25), (7.2, 14.6, 0.1)); objs.append(mat(o, MAT['yeso']))
    for y in range(-3, 11, 2):
        o = caja("viga_techo", col, (-0.4, y, 4.05), (7.2, 0.2, 0.3)); objs.append(mat(o, MAT['madera_osc']))
    return suelo, unir(objs, "SM_muros")


def zona_oculta(col, thin):
    """Propuesta artística para lo que el canon no muestra (detrás y a la izquierda de la cámara)."""
    objs = []
    # chibalete (mueble de cajas de tipos inclinadas) contra el muro izquierdo
    for i in range(3):
        y = -1.6 + i * 1.05
        o = caja("chibalete", col, (-3.1, y, 0.55), (0.6, 1.0, 1.1)); bev(o, 0.01); objs.append(mat(o, MAT['madera_osc']))
        for k in range(8):
            o = caja("cajon_tipos", col, (-2.79, y, 0.12 + k * 0.12), (0.03, 0.9, 0.1)); objs.append(mat(o, MAT['madera_caja']))
            o = caja("tirador", col, (-2.77, y, 0.15 + k * 0.12), (0.02, 0.12, 0.02)); objs.append(mat(o, MAT['laton']))
        o = caja("pupitre", col, (-2.95, y, 1.18), (0.75, 1.0, 0.05)); o.rotation_euler.y = math.radians(-14); objs.append(mat(o, MAT['madera']))
        for k in range(30):   # tipos en la caja inclinada
            o = caja("t", col, (-3.2 + random.uniform(0, 0.55), y + random.uniform(-0.42, 0.42), 1.17 + random.uniform(0.0, 0.1)),
                     (0.02, 0.02, 0.02), random.uniform(0, 1)); objs.append(mat(o, MAT['plomo']))
        collider("chibalete", (-3.1, y), 0.38, 0.5, 0)
    # estantería de frascos de tinta contra el muro trasero
    for k, z in enumerate([0.5, 1.1, 1.7, 2.3]):
        o = caja("estante", col, (-1.2, -3.0, z), (2.6, 0.35, 0.04)); objs.append(mat(o, MAT['madera_osc']))
        for i in range(12):
            x = -2.35 + i * 0.2 + random.uniform(-0.03, 0.03)
            h = random.uniform(0.12, 0.26); r = random.uniform(0.04, 0.07)
            prof = [(0, 0), (r, 0), (r, h * 0.75), (r * 0.5, h * 0.85), (r * 0.45, h), (0, h)]
            o = torno("frasco", col, prof, (x, -3.0 + random.uniform(-0.05, 0.05), z + 0.02), verts=16)
            objs.append(mat(o, MAT[random.choice(['ambar', 'rojo', 'vidrio_azul', 'vidrio_verde', 'ambar'])]))
    for x in (-2.5, 0.1):
        o = caja("montante", col, (x, -3.0, 1.3), (0.05, 0.35, 2.6)); objs.append(mat(o, MAT['madera_osc']))
    collider("estanteria", (-1.2, -3.0), 1.35, 0.25, 0)
    # puerta en el muro trasero
    o = caja("puerta", col, (1.4, -3.18, 1.1), (1.0, 0.08, 2.2)); bev(o, 0.01); objs.append(mat(o, MAT['madera']))
    for z in (0.5, 1.1, 1.7):
        o = caja("refuerzo", col, (1.4, -3.13, z), (1.0, 0.03, 0.08)); objs.append(mat(o, MAT['hierro_osc']))
    o = cilindro("pomo", col, (1.05, -3.1, 1.05), 0.03, 0.05, rot=(math.radians(90), 0, 0)); objs.append(mat(o, MAT['laton']))
    # mesa auxiliar con guillotina de papel y resmas
    o = caja("mesa_aux", col, (-2.0, -1.9, 0.84), (1.1, 0.7, 0.06)); bev(o, 0.01); objs.append(mat(o, MAT['madera']))
    for dx in (-0.48, 0.48):
        for dy in (-0.28, 0.28):
            o = caja("pata_aux", col, (-2.0 + dx, -1.9 + dy, 0.41), (0.07, 0.07, 0.82)); objs.append(mat(o, MAT['madera_osc']))
    o = caja("guillotina_base", col, (-2.1, -1.9, 0.9), (0.5, 0.45, 0.06)); objs.append(mat(o, MAT['hierro']))
    o = caja("cuchilla", col, (-2.1, -2.12, 1.05), (0.55, 0.02, 0.22)); o.rotation_euler.y = math.radians(25); objs.append(mat(o, MAT['hierro_osc']))
    for i in range(4):
        o = caja("resma", col, (-1.7, -1.85, 0.9 + i * 0.045), (0.3, 0.22, 0.04), random.uniform(-0.2, 0.2)); objs.append(mat(o, MAT['papel']))
    collider("mesa_aux", (-2.0, -1.9), 0.6, 0.4, 0, 0, 1.2)
    # cajas y pilas de papel en el suelo
    for (x, y, s) in [(-2.9, 1.9, 0.5), (-2.4, 2.3, 0.4), (1.9, -2.5, 0.55), (2.2, -1.8, 0.45)]:
        o = caja("cajon", col, (x, y, s / 2), (s, s * 0.8, s), random.uniform(-0.3, 0.3)); bev(o, 0.01); objs.append(mat(o, MAT['madera_caja']))
        collider("cajon", (x, y), s * 0.55, s * 0.55, 0)
    for (x, y) in [(-1.6, 2.9), (2.1, -0.6)]:
        for i in range(8):
            o = caja("pila", col, (x + random.uniform(-0.02, 0.02), y, 0.03 + i * 0.06), (0.4, 0.3, 0.055), random.uniform(-0.15, 0.15)); objs.append(mat(o, MAT['papel']))
        collider("pila", (x, y), 0.25, 0.22, 0)
    # taburete
    o = cilindro("asiento", col, (-0.9, 0.9, 0.62), 0.17, 0.04); objs.append(mat(o, MAT['madera']))
    for k in range(3):
        a = 2 * math.pi * k / 3
        o = cilindro("pata_tab", col, (-0.9 + 0.12 * math.cos(a), 0.9 + 0.12 * math.sin(a), 0.3), 0.018, 0.62); o.rotation_euler = (0.12 * math.sin(a), -0.12 * math.cos(a), 0)
        objs.append(mat(o, MAT['madera_osc']))
    collider("taburete", (-0.9, 0.9), 0.2, 0.2, 0, 0, 0.65)
    # segunda lámpara (izquierda), más tenue
    s2 = Vector((-2.4, -1.0, 2.1))
    prof = [(0.0, 0.07), (0.04, 0.06), (0.1, 0.0), (0.11, -0.01), (0.0, 0.05)]
    o = torno("pantalla2", col, prof, s2, verts=32); objs.append(mat(o, MAT['hierro']))
    o = tubo_curva("cable2", col, [s2 + Vector((0, 0, 0.07)), (s2.x, s2.y, 4.0)], 0.008); objs.append(mat(o, MAT['hierro_osc']))
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.028)
    b2 = mesh_obj("bombilla2", bm, col); b2.location = s2 - Vector((0, 0, 0.03)); mat(b2, MAT['bombilla']); b2["web_emissive"] = True
    return unir(objs, "SM_oculto"), b2, s2 - Vector((0, 0, 0.03))


def luces(bulb1, bulb2):
    sc = bpy.context.scene
    def luz(nombre, tipo, loc, color, energia, radio=0.05, **kw):
        ld = bpy.data.lights.new(nombre, tipo); ld.color = color; ld.energy = energia
        if hasattr(ld, "shadow_soft_size"): ld.shadow_soft_size = radio
        for k, v in kw.items(): setattr(ld, k, v)
        lo = bpy.data.objects.new(nombre, ld); sc.collection.objects.link(lo); lo.location = loc
        return lo
    luz("L_lampara", 'POINT', bulb1, (1.0, 0.62, 0.3), 80, 0.03)
    sp = luz("L_cono", 'SPOT', bulb1 + Vector((0, 0, 0.02)), (1.0, 0.66, 0.35), 90, 0.03, spot_size=math.radians(70), spot_blend=0.6)
    sp.rotation_euler = (0, 0, 0)  # apunta hacia -Z
    luz("L_lampara2", 'POINT', bulb2, (1.0, 0.58, 0.28), 60, 0.03)
    for y in (6.5, 9.5):
        a = luz("L_azul", 'AREA', (0.0, y, 3.8), (0.22, 0.38, 0.6), 70, size=2.0)
    luz("L_azul_frente", 'AREA', (-1.0, -1.0, 3.9), (0.3, 0.42, 0.6), 45, size=3.0)
    w = bpy.data.worlds.new("Mundo"); sc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.008, 0.016, 0.03, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0


def main():
    limpiar()
    materiales()
    col = coleccion("Taller"); thin = coleccion("Finos_sin_hornear")
    banco(col); caja_tipos(col); objetos_banco(col); prensa(col)
    _, bulb1o, _, bulb1 = lampara(col, thin)
    pasillo(col); tuberias(col, thin); sala(col)
    _, bulb2o, bulb2 = zona_oculta(col, thin)
    luces(bulb1, bulb2)
    cam = camara_original()
    # marcador de posición de Inciso (pies) y de la estación
    e = bpy.data.objects.new("MK_inciso_pies", None); bpy.context.scene.collection.objects.link(e); e.location = (0.386, 1.9, BENCH_TOP + 0.11)
    meta = dict(collider_boxes=COLLIDERS, inciso_feet=[0.386, 1.9, BENCH_TOP + 0.11], bench_top=BENCH_TOP,
                cam=dict(loc=list(CAM_LOC), lens=CAM_LENS, sensor=CAM_SENSOR), lamp1=list(bulb1), lamp2=list(bulb2),
                bench_dir=list(DIR), bench_nrm=list(NRM), bench_ang=ANG)
    (ESCENA / "lab_meta.json").write_text(json.dumps(meta, indent=1), encoding="utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(ESCENA / "inciso_lab.blend"))
    if "--render" in sys.argv:
        sc = bpy.context.scene
        sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48
        sc.cycles.use_denoising = True
        sc.render.resolution_percentage = 50
        sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
        sc.render.filepath = str(RENDER / "lab_proc_cam.png")
        bpy.ops.render.render(write_still=True)


main()
