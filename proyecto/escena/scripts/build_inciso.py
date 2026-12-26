"""Fase (d): Profesor Inciso de cuerpo entero — malla, textura proyectada multivista, gafas, pelo, cuchilla y rig.
Uso:  blender -b -P build_inciso.py
Entrada: escena/texturas/personaje/{sil_frente,sil_perfil,hoja_multivista}.png (herramientas/siluetas_inciso.py)
Salida:  escena/inciso_character.blend, escena/texturas/personaje/inciso_color.jpg
Escala: 0,46 m hasta la coronilla (hipótesis de diseño). El personaje mira hacia -Y (convención Blender).
"""
import bpy, bmesh, math, sys, os, random, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from comun import *
import materiales as M

random.seed(3)
PT = TEX / "personaje"
S = 0.46 / 625.0              # metros por píxel de la hoja
FX0, SY0, ZB = 232.0, 665.0, 765.0   # centro del frente (x), centro del perfil (x), línea de suelo (y)
BX0 = None                     # centro de la vista de espalda (se calcula)


def img_np(ruta, gris=False):
    im = bpy.data.images.load(str(ruta), check_existing=True)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(h, w, 4)[::-1]
    return a[..., 0] if gris else a[..., :3]


def X(px): return (px - FX0) * S
def Yp(px): return (px - SY0) * S
def Z(py): return (ZB - py) * S


# ------------------------------------------------------------ casco visual
def runs(row):
    r = []; ins = False
    for i, v in enumerate(row):
        if v and not ins: a = i; ins = True
        if not v and ins: r.append((a, i)); ins = False
    if ins: r.append((a, len(row)))
    return r


def casco():
    partes = [(img_np(PT / f"sil_frente_{n}.png", True) > 0.5, img_np(PT / f"sil_perfil_{n}.png", True) > 0.5, pe)
              for n, pe in (("cabeza", 2.12), ("cuerpo", 2.05))]
    step = 2
    xs = np.arange(20, 456, step); ys = np.arange(456, 830, step); zs = np.arange(100, 770, step)
    vol = np.zeros((len(xs), len(ys), len(zs)), np.float32)
    XX, YY = np.meshgrid(xs, ys, indexing='ij')
    for (fr, pf, p) in partes:
      for k, py in enumerate(zs):
        rf = [(a + 20, b + 20) for a, b in runs(fr[py, 20:456])]
        rs = [(a + 456, b + 456) for a, b in runs(pf[py, 456:830])]
        if p == partes[0][2] and py > 300:
            # bajo los pómulos la silueta frontal incluye las solapas del abrigo: se estrecha hacia la barbilla
            hw = 82 * math.sqrt(max(0.0, 1 - ((py - 300) / 76) ** 2))
            rf = [(max(a, FX0 - hw), min(b, FX0 + hw)) for a, b in rf]
        rf = [r for r in rf if r[1] - r[0] > 3]; rs = [r for r in rs if r[1] - r[0] > 3]
        if not rf or not rs: continue
        sl = np.zeros(XX.shape, bool)
        for (x0, x1) in rf:
            cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
            for (y0, y1) in rs:
                cy, ry = (y0 + y1) / 2, (y1 - y0) / 2
                sl |= (np.abs((XX - cx) / rx) ** p + np.abs((YY - cy) / ry) ** p) <= 1.0
        vol[:, :, len(zs) - 1 - k] = np.maximum(vol[:, :, len(zs) - 1 - k], sl)   # z hacia arriba
    # suavizado de densidad
    for _ in range(2):
        v = vol.copy()
        for ax in range(3):
            v = (np.roll(v, 1, ax) + v + np.roll(v, -1, ax)) / 3
        vol = v
    import openvdb as vdb
    g = vdb.FloatGrid(); g.copyFromArray(vol); g.name = "density"
    g.transform = vdb.createLinearTransform(voxelSize=step * S)
    ruta = str(PT / "casco.vdb"); vdb.write(ruta, grids=[g])
    bpy.ops.object.volume_import(filepath=ruta)
    volo = bpy.context.active_object
    me = bpy.data.meshes.new("casco"); ob = bpy.data.objects.new("casco", me)
    bpy.context.scene.collection.objects.link(ob)
    m = ob.modifiers.new("v2m", 'VOLUME_TO_MESH'); m.object = volo; m.grid_name = "density"; m.threshold = 0.5
    m.adaptivity = 0.0
    seleccionar(ob); bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(volo)
    # índice → mundo
    ob.location = (X(xs[0]), Yp(ys[0]), Z(zs[-1]))
    seleccionar(ob); bpy.ops.object.transform_apply(location=True)
    return ob


def seleccionar(ob):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob


# ------------------------------------------------------------ piezas añadidas
def elipsoide(nombre, c, r, rot=(0, 0, 0), seg=24):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    ob.location = c; ob.rotation_euler = rot
    return ob


def piel_skin(nombre, verts, edges, radios):
    """Malla por skin modifier (brazos/manos). radios: (rx, ry) por vértice."""
    me = bpy.data.meshes.new(nombre); me.from_pydata(verts, edges, []); me.update()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    sk = ob.modifiers.new("skin", 'SKIN'); sk.use_smooth_shade = True
    for i, r in enumerate(radios):
        ob.data.skin_vertices[0].data[i].radius = r
    ob.data.skin_vertices[0].data[0].use_root = True
    sub = ob.modifiers.new("sub", 'SUBSURF'); sub.levels = 2
    seleccionar(ob)
    for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    return ob


ARM = {}   # puntos del brazo para el rig


def brazo(lado):
    """lado = -1 derecho (-X, izquierda de la imagen frontal), +1 izquierdo. Pose de la hoja multivista.
    Manos grandes de guante rojo: dorso hacia delante-fuera (45°), dedos gruesos algo curvados."""
    sx = lado
    hombro = Vector((sx * 0.079, -0.011, 0.283))
    codo = Vector((sx * 0.112, 0.014, 0.236))
    pun_top = Vector((sx * 0.124, 0.02, 0.222))
    puno = Vector((sx * 0.127, 0.022, 0.188))
    palma = Vector((sx * 0.129, 0.02, 0.158))
    verts = [hombro + Vector((-sx * 0.02, 0, 0.004)), hombro, codo, pun_top, puno]
    edges = [(0, 1), (1, 2), (2, 3), (3, 4)]
    rad = [(0.025, 0.025), (0.027, 0.027), (0.0235, 0.0235), (0.024, 0.024), (0.0155, 0.0155)]
    ob = piel_skin("brazo_%d" % lado, [tuple(v) for v in verts], edges, rad)
    # marco de la mano
    a_ = Vector((sx * 0.72, 0.69, 0)).normalized()        # índice → meñique (hacia fuera y atrás)
    c_ = Vector((-sx * 0.69, 0.72, 0)).normalized()       # lado de la palma (hacia dentro y atrás)
    if a_.cross(c_).z * sx > 0: pass
    rot = Matrix((a_, c_, Vector((0, 0, 1)))).transposed().to_4x4()
    pal = elipsoide("palma_%d" % lado, palma, (0.023, 0.0105, 0.024))
    pal.rotation_euler = rot.to_euler()
    obs = [ob, pal]
    dedos = {}
    nud_z = palma.z - 0.019
    for nombre, off, largo in [("indice", -0.0165, 0.036), ("medio", -0.0055, 0.040), ("anular", 0.0055, 0.037), ("menique", 0.0160, 0.030)]:
        base = Vector((palma.x, palma.y, nud_z)) + a_ * off - c_ * 0.001
        pts = [base]; d = Vector((0, 0, -1)); q = base.copy()
        for k in range(3):
            ang = math.radians(18 + 22 * k)
            d = (Vector((0, 0, -1)) * math.cos(ang) + c_ * math.sin(ang)).normalized()
            q = q + d * (largo / 3); pts.append(q.copy())
        rads = [(0.0068, 0.0068), (0.0064, 0.0064), (0.0059, 0.0059), (0.0052, 0.0052)]
        obs.append(piel_skin(f"dedo_{nombre}_{lado}", [tuple(v) for v in pts], [(0, 1), (1, 2), (2, 3)], rads))
        dedos[nombre] = pts
    # pulgar: del lado del índice, hacia delante-abajo
    b0 = palma + a_ * (-0.019) + c_ * 0.006 + Vector((0, 0, 0.006))
    d1 = (-a_ * 0.35 - c_ * 0.25 + Vector((0, 0, -0.9))).normalized()
    p1 = b0 + d1 * 0.016; p2 = p1 + (d1 + c_ * 0.5).normalized() * 0.015
    obs.append(piel_skin(f"pulgar_{lado}", [tuple(b0), tuple(p1), tuple(p2)], [(0, 1), (1, 2)], [(0.0075, 0.0075), (0.0068, 0.0068), (0.006, 0.006)]))
    dedos["pulgar"] = [b0, p1, p2]
    ARM[lado] = dict(hombro=hombro, codo=codo, puno=puno, palma=palma, dedos=dedos, a=a_, c=c_)
    # manopla (guantelete rojo acampanado)
    eje = (pun_top - puno).normalized()
    prof = [(0.0, -0.016), (0.0185, -0.016), (0.0205, 0.0), (0.027, 0.022), (0.033, 0.04), (0.0345, 0.046), (0.0, 0.046)]
    g = torno("manopla_%d" % lado, bpy.context.scene.collection, prof, puno, verts=28)
    g.rotation_euler = eje.to_track_quat('Z', 'Y').to_euler()
    obs.append(g)
    return obs


def piezas_cara():
    obs = []
    # nariz (bulbosa) y caballete
    obs.append(elipsoide("nariz", (0, -0.1425, 0.350), (0.0115, 0.013, 0.0175), (math.radians(-25), 0, 0)))
    obs.append(elipsoide("nariz_punta", (0, -0.150, 0.343), (0.0125, 0.010, 0.011)))
    obs.append(elipsoide("caballete", (0, -0.137, 0.368), (0.0075, 0.010, 0.016), (math.radians(-20), 0, 0)))
    # orejas
    for sx in (-1, 1):
        obs.append(elipsoide("oreja", (sx * 0.061, -0.03, 0.367), (0.0065, 0.016, 0.025), (0, sx * math.radians(12), sx * math.radians(-25))))
    return obs


# ------------------------------------------------------------ proyección multivista
_BVH = None


def visibles(P, dirv):
    """Visibilidad exacta por trazado de rayos (BVH) desde cada texel hacia el observador ortográfico."""
    from mathutils.bvhtree import BVHTree
    global _BVH
    if _BVH is None:
        dg = bpy.context.evaluated_depsgraph_get()
        _BVH = BVHTree.FromObject(bpy.data.objects["INC_cuerpo"], dg)
    d = Vector(tuple(float(x) for x in dirv)); rc = _BVH.ray_cast
    out = np.zeros(len(P), bool)
    off = 0.0012
    for i, p in enumerate(P):
        out[i] = rc(Vector((p[0] + d.x * off, p[1] + d.y * off, p[2] + d.z * off)), d)[0] is None
    return out

def proyectar_textura(ob, tam=2048):
    from bake_util import uv_auto, bake_emit_maps, guardar
    uv_auto(ob, ang=55, margen=0.002)
    pos, nor = bake_emit_maps(ob, tam)
    hoja = img_np(PT / "hoja_multivista.png")       # (887, 1774, 3), fila 0 arriba
    fg = img_np(PT / "primer_plano.png", True) > 0.5
    H, W, _ = hoja.shape
    cov = np.abs(pos).sum(-1) > 0
    P = pos[cov]; N = nor[cov]
    vistas = []
    # (nombre, u_px, v_px, profundidad hacia el observador, dirección hacia el observador)
    vistas.append(("frente", FX0 + P[:, 0] / S, ZB - P[:, 2] / S, -P[:, 1], np.array([0, -1, 0])))
    vistas.append(("perfil_izq", SY0 + P[:, 1] / S, ZB - P[:, 2] / S, P[:, 0], np.array([1, 0, 0])))
    vistas.append(("perfil_der", SY0 + P[:, 1] / S, ZB - P[:, 2] / S, -P[:, 0], np.array([-1, 0, 0])))
    vistas.append(("espalda", BX0 - P[:, 0] / S, ZB - P[:, 2] / S, P[:, 1], np.array([0, 1, 0])))
    acc = np.zeros((len(P), 3)); wsum = np.zeros(len(P))
    for nombre, u, v, d, dirv in vistas:
        vis = visibles(P, dirv)
        facing = (N * dirv).sum(-1)
        w = np.clip(facing, 0, 1) ** 2.5 * vis
        w *= fg[np.clip(v.astype(np.int32), 0, H - 1), np.clip(u.astype(np.int32), 0, W - 1)]   # nunca el fondo gris
        if nombre == "frente":   # hombros/repisas bajo la cabeza: preferir perfiles
            w *= 1 - np.clip((N[:, 2] - 0.4) / 0.4, 0, 1) * (P[:, 2] < 0.35)
        if nombre.startswith("perfil"): w *= 0.85
        x0 = np.clip(u.astype(np.int32), 0, W - 2); y0 = np.clip(v.astype(np.int32), 0, H - 2)
        fx = (u - x0)[:, None]; fy = (v - y0)[:, None]
        c = (hoja[y0, x0] * (1 - fx) * (1 - fy) + hoja[y0, x0 + 1] * fx * (1 - fy) + hoja[y0 + 1, x0] * (1 - fx) * fy + hoja[y0 + 1, x0 + 1] * fx * fy)
        acc += c * w[:, None]; wsum += w
    # sin vista válida (arriba de la cabeza, axilas): frente sin z-test
    falta = wsum < 1e-3
    mano = (np.abs(P[:, 0]) > 0.095) & (P[:, 2] < 0.232)
    ruido = (np.sin(P[:, 0] * 90 + 1) * np.sin(P[:, 1] * 70) * np.sin(P[:, 2] * 80 + 2))[:, None] * 0.04
    guante = np.array([0.40, 0.12, 0.09]) + ruido; abrigo = np.array([0.60, 0.50, 0.36]) + ruido
    acc[falta] = np.where(mano[falta][:, None], guante[falta], abrigo[falta]); wsum[falta] = 1
    # manos y manoplas: mezcla con rojo de guante si la proyección trae tonos no rojos
    m2 = mano & ~falta
    c2 = acc[m2] / wsum[m2][:, None]
    rojo = (c2[:, 0] > c2[:, 1] * 1.35)
    acc[m2] = np.where(rojo[:, None], c2, guante[m2] * 0.6 + c2 * 0.4) * wsum[m2][:, None]
    # caras que miran hacia abajo (bajo la barbilla, bajo las manoplas, bajos del abrigo): ninguna vista
    # las ve bien y la proyección llega estirada → tono de sombra coherente (el visitante mira desde abajo)
    abajo = np.clip((-N[:, 2] - 0.25) / 0.45, 0, 1)[:, None]
    cabeza = ((P[:, 2] > 0.27) & (np.abs(P[:, 0]) < 0.09))[:, None]
    piel_sombra = np.array([0.43, 0.33, 0.27]) + ruido
    base = acc / wsum[:, None]
    sombra = np.where(cabeza, piel_sombra, base * 0.55)
    col = np.zeros(pos.shape, np.float32); col[cov] = base * (1 - abajo) + sombra * abajo
    # dilatar a texels vacíos
    for _ in range(6):
        vac = ~cov
        a = np.zeros_like(col); n = np.zeros(cov.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            a += np.roll(np.roll(col, dy, 0), dx, 1) * np.roll(np.roll(cov, dy, 0), dx, 1)[..., None]
            n += np.roll(np.roll(cov, dy, 0), dx, 1)
        f = vac & (n > 0); col[f] = a[f] / n[f][:, None]; cov = cov | f
    # la hoja ya está en sRGB → guardar tal cual
    guardar(col, PT / "inciso_color.jpg", 'JPEG')
    return PT / "inciso_color.jpg"


# ------------------------------------------------------------ gafas, pelo, cuchilla
def gafas(col):
    objs = []
    lat = M.laton("laton_gafas")
    lente = bpy.data.materials.new("lente_emisiva"); lente.use_nodes = True
    nt = lente.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.9, 0.5, 0.15, 1)
    b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.18, 1); b.inputs["Emission Strength"].default_value = 1.2
    b.inputs["Roughness"].default_value = 0.15
    tilt = math.radians(14)
    cent = []
    for sx in (-1, 1):
        c = Vector((sx * 0.0245, -0.145, 0.371)); cent.append(c)
        # aro (toro)
        bm = bmesh.new()
        segs, rs, R, r = 40, 10, 0.0215, 0.0042
        rings = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            ring = []
            for j in range(rs):
                bb = 2 * math.pi * j / rs
                rr = R + r * math.cos(bb)
                ring.append(bm.verts.new((rr * math.cos(a), r * 1.6 * math.sin(bb), rr * math.sin(a))))
            rings.append(ring)
        for i in range(segs):
            A, B2 = rings[i], rings[(i + 1) % segs]
            for j in range(rs): bm.faces.new((A[j], B2[j], B2[(j + 1) % rs], A[(j + 1) % rs]))
        me = bpy.data.meshes.new("aro"); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("aro", me); col.objects.link(o); o.location = c; o.rotation_euler = (tilt, 0, sx * math.radians(-8))
        objs.append(M.asignar(o, lat))
        # cilindro del ocular (profundidad)
        o = cilindro("ocular", col, c + Vector((0, 0.006, 0)), 0.0205, 0.012, rot=(math.radians(90) + tilt, 0, sx * math.radians(-8)), verts=32, cap=False)
        objs.append(M.asignar(o, lat))
    lentes = []
    for sx, c in zip((-1, 1), cent):
        o = cilindro("lente", col, c + Vector((0, -0.001, 0)), 0.0185, 0.003, rot=(math.radians(90) + tilt, 0, sx * math.radians(-8)), verts=32)
        lentes.append(M.asignar(o, lente))
    o = bezier("puente", col, [cent[0] + Vector((0.017, 0, 0.004)), Vector((0, -0.149, 0.379)), cent[1] + Vector((-0.017, 0, 0.004))], 0.0022, 8)
    objs.append(M.asignar(o, lat))
    for sx, c in zip((-1, 1), cent):   # varillas hasta la oreja
        o = bezier("varilla", col, [c + Vector((sx * 0.021, 0.004, 0.0)), Vector((sx * 0.055, -0.1, 0.374)), Vector((sx * 0.062, -0.045, 0.372))], 0.0028, 10)
        o.data.bevel_depth = 0.0026; objs.append(M.asignar(o, lat))
        for k in range(3):
            o = cilindro("remache", col, c + Vector((sx * 0.012 * math.cos(k * 2.1), -0.004, 0.012 * math.sin(k * 2.1))), 0.0015, 0.004, rot=(math.radians(90), 0, 0), verts=8)
            objs.append(M.asignar(o, lat))
    return objs, lentes


def unir_simple(objs, nombre):
    objs2 = []
    for o in objs:
        objs2.append(aplicar_todo(o))
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs2: o.select_set(True)
    bpy.context.view_layer.objects.active = objs2[0]
    if len(objs2) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = nombre; ob.data.name = nombre
    return ob


def pelo(col):
    """Mechones blancos electrizados hacia atrás: corona alrededor de la calva (lados y nuca)."""
    m = bpy.data.materials.new("pelo_blanco"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.78, 0.76, 0.72, 1)
    b.inputs["Roughness"].default_value = 0.55
    cu = bpy.data.curves.new("pelo", 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.0006; cu.bevel_resolution = 1
    cu.resolution_u = 6
    hc = Vector((0, -0.05, 0.383))     # centro aproximado del cráneo
    for i in range(260):
        # raíces: corona en sienes, sobre las orejas y nuca (la calva y la cara quedan libres)
        a = random.uniform(-math.pi, math.pi)          # 0 = +X; pi/2 = detrás (+Y)
        if math.sin(a) < -0.25: continue
        zr = random.uniform(0.365, 0.41) + 0.012 * max(0, math.sin(a))
        root = hc + Vector((0.057 * math.cos(a), 0.072 * math.sin(a) + 0.012, zr - hc.z))
        lateral = Vector((math.cos(a), 0, 0))
        dirv = (lateral * random.uniform(0.5, 0.9) + Vector((0, random.uniform(0.6, 1.0), random.uniform(0.05, 0.4)))).normalized()
        L = random.uniform(0.04, 0.095)
        sp = cu.splines.new('POLY'); n = 9; sp.points.add(n - 1)
        q = root.copy(); d = dirv.copy(); fase = random.uniform(0, 6.3); amp = random.uniform(0.3, 0.8)
        for k in range(n):
            sp.points[k].co = (q.x, q.y, q.z, 1); sp.points[k].radius = 1.0 - 0.8 * k / (n - 1)
            ondul = Vector((math.sin(fase + k * 1.3), 0.3 * math.cos(fase + k), math.cos(fase + k * 1.1))) * amp
            d = (dirv + ondul * 0.6).normalized()
            q = q + d * (L / (n - 1))
    ob = bpy.data.objects.new("INC_pelo", cu); col.objects.link(ob)
    ob.data.materials.append(m)
    return aplicar_todo(ob)


def cuchilla(col):
    objs = []
    hoja = bpy.data.materials.new("acero"); hoja.use_nodes = True
    b = hoja.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.55, 0.55, 0.56, 1)
    b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.3
    mango = M.madera("mango", 0.5)
    bm = bmesh.new()
    pts = [(0, 0), (0.012, 0), (0.012, -0.045), (0.0, -0.062)]
    vs = [bm.verts.new((x - 0.006, -0.0007, z)) for x, z in pts] + [bm.verts.new((x - 0.006, 0.0007, z)) for x, z in pts]
    bm.faces.new(vs[:4][::-1]); bm.faces.new(vs[4:])
    for i in range(4):
        j = (i + 1) % 4; bm.faces.new((vs[i], vs[j], vs[4 + j], vs[4 + i]))
    me = bpy.data.meshes.new("hoja"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("hoja", me); col.objects.link(o); objs.append(M.asignar(o, hoja))
    o = cilindro("mango", col, (0, 0, 0.016), 0.0055, 0.032, verts=12); objs.append(M.asignar(o, mango))
    return unir_simple(objs, "INC_cuchilla")


# ------------------------------------------------------------ rig
def esqueleto():
    arm = bpy.data.armatures.new("RIG_inciso"); rig = bpy.data.objects.new("RIG_inciso", arm)
    bpy.context.scene.collection.objects.link(rig)
    seleccionar(rig); bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    def hueso(n, h, t, padre=None, conn=False, deform=True):
        b = eb.new(n); b.head = h; b.tail = t
        if padre: b.parent = eb[padre]; b.use_connect = conn
        b.use_deform = deform
        return b
    hueso("root", (0, 0, 0), (0, 0.05, 0), deform=False)
    hueso("hips", (0, 0.006, 0.085), (0, 0.006, 0.165), "root")
    hueso("spine", (0, 0.006, 0.165), (0, 0.004, 0.235), "hips", True)
    hueso("chest", (0, 0.004, 0.235), (0, -0.008, 0.298), "spine", True)
    hueso("neck", (0, -0.008, 0.298), (0, -0.032, 0.33), "chest", True)
    hueso("head", (0, -0.032, 0.33), (0, -0.06, 0.45), "neck", True)
    hueso("jaw", (0, -0.075, 0.352), (0, -0.122, 0.322), "head")
    for lado, s in ((-1, "R"), (1, "L")):
        A = ARM[lado]
        hueso(f"shoulder.{s}", (lado * 0.028, -0.004, 0.292), A["hombro"], "chest")
        hueso(f"upper_arm.{s}", A["hombro"], A["codo"], f"shoulder.{s}", True)
        hueso(f"forearm.{s}", A["codo"], A["puno"], f"upper_arm.{s}", True)
        hueso(f"hand.{s}", A["puno"], A["palma"] + (A["palma"] - A["puno"]) * 0.6, f"forearm.{s}", True)
        for dn, pts in A["dedos"].items():
            prev = f"hand.{s}"
            for k in range(len(pts) - 1):
                nm = f"{dn}{k + 1}.{s}"
                hueso(nm, pts[k], pts[k + 1], prev, k > 0); prev = nm
        hueso(f"thigh.{s}", (lado * 0.04, 0.008, 0.095), (lado * 0.045, 0.008, 0.05), "hips")
        hueso(f"shin.{s}", (lado * 0.045, 0.008, 0.05), (lado * 0.046, 0.01, 0.016), f"thigh.{s}", True)
        hueso(f"foot.{s}", (lado * 0.046, 0.01, 0.016), (lado * 0.046, -0.035, 0.008), f"shin.{s}", True)
    # orientación coherente del roll
    for b in eb: b.roll = 0.0
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig


def pesos_mandibula(ob, rig):
    """Asigna la mandíbula manualmente: parte inferior de la cara (por delante, bajo la boca)."""
    vg_j = ob.vertex_groups.get("jaw") or ob.vertex_groups.new(name="jaw")
    vg_h = ob.vertex_groups.get("head")
    for v in ob.data.vertices:
        x, y, z = v.co
        if y < -0.075 and 0.300 < z < 0.348 and abs(x) < 0.052:
            w = min(1.0, (0.348 - z) / 0.02) * min(1.0, (-0.075 - y) / 0.02)
            w *= max(0.0, 1 - max(0, abs(x) - 0.035) / 0.017)
            if w > 0.02:
                vg_j.add([v.index], w, 'REPLACE')
                if vg_h: vg_h.add([v.index], 1 - w, 'REPLACE')


TMP_BRAZOS = None


def limpiar_pesos(ob):
    """El abrigo no debe seguir a los brazos ni a las piernas: reasigna esos pesos a columna/caderas.
    Un vértice es 'brazo' si está a <4 mm de las piezas originales de brazo/mano (BVH)."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(TMP_BRAZOS, dg)
    brazo_vg = {vg.index for vg in ob.vertex_groups if any(k in vg.name for k in ("arm", "hand", "indice", "medio", "anular", "menique", "pulgar", "shoulder"))}
    pierna_vg = {vg.index for vg in ob.vertex_groups if any(k in vg.name for k in ("thigh", "shin", "foot"))}
    vg_sp = ob.vertex_groups["spine"]; vg_hp = ob.vertex_groups["hips"]; vg_ch = ob.vertex_groups["chest"]
    for v in ob.data.vertices:
        x, y, z = v.co
        hit = bvh.find_nearest(v.co)
        es_brazo = hit[0] is not None and hit[3] < 0.004
        cuerpo = not es_brazo
        abrigo = z > 0.085
        quitar = 0.0; destino = vg_sp if z > 0.17 else vg_hp
        if z > 0.22: destino = vg_ch
        for g in list(v.groups):
            if (cuerpo and g.group in brazo_vg) or (abrigo and g.group in pierna_vg and z > 0.1):
                quitar += g.weight
                ob.vertex_groups[g.group].remove([v.index])
        if quitar > 0:
            destino.add([v.index], quitar, 'ADD')


def main():
    global BX0
    t0 = time.time()
    limpiar()
    col = coleccion("Inciso")
    # centro de la vista de espalda: simetría del frente respecto a su recorte
    BX0 = 1074.0 + (240.5 - FX0)     # recorte espalda 871-1277 (centro 1074); frente 27-454 (centro 240.5)
    cuerpo = casco()
    extras = piezas_cara()
    piezas_brazo = []
    for lado in (-1, 1):
        pb_ = brazo(lado); extras += pb_; piezas_brazo += pb_
    for o in extras: aplicar_todo(o)
    # copia de los brazos para clasificar vértices tras la fusión
    copias = []
    for o in piezas_brazo:
        c = o.copy(); c.data = o.data.copy(); bpy.context.scene.collection.objects.link(c); copias.append(c)
    global TMP_BRAZOS
    TMP_BRAZOS = unir_simple(copias, "tmp_brazos")
    ob = unir_simple([cuerpo] + extras, "INC_cuerpo")
    # fusión y suavizado
    r = ob.modifiers.new("remesh", 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = 0.0014; r.use_smooth_shade = True
    sm = ob.modifiers.new("suave", 'SMOOTH'); sm.factor = 0.6; sm.iterations = 6
    dc = ob.modifiers.new("dec", 'DECIMATE'); dc.ratio = 0.07
    seleccionar(ob)
    for m in list(ob.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    # quitar cascarones internos (cavidades del remallado): conservar solo la mayor pieza conexa
    bm = bmesh.new(); bm.from_mesh(ob.data)
    vistos = set(); piezas = []
    for v0 in bm.verts:
        if v0.index in vistos: continue
        pila = [v0]; comp = []
        vistos.add(v0.index)
        while pila:
            v = pila.pop(); comp.append(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in vistos: vistos.add(w.index); pila.append(w)
        piezas.append(comp)
    piezas.sort(key=len, reverse=True)
    borrar = [v for comp in piezas[1:] for v in comp]
    print("[inciso] piezas:", len(piezas), "borrados", len(borrar), "vértices", flush=True)
    bmesh.ops.delete(bm, geom=borrar, context='VERTS'); bm.to_mesh(ob.data); bm.free()
    print("[inciso] caras:", len(ob.data.polygons), f"{time.time() - t0:.0f}s", flush=True)
    link(ob, col)
    # textura proyectada
    ruta = proyectar_textura(ob, 2048)
    mt = bpy.data.materials.new("inciso_piel_ropa"); mt.use_nodes = True
    nt = mt.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(ruta), check_existing=True)
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.8
    ob.data.materials.clear(); ob.data.materials.append(mt)
    bpy.ops.object.shade_smooth()
    # accesorios
    g_objs, lentes = gafas(col)
    gafas_o = unir_simple(g_objs, "INC_gafas"); link(gafas_o, col)
    lentes_o = unir_simple(lentes, "INC_lentes"); link(lentes_o, col)
    pelo_o = pelo(col); link(pelo_o, col)
    cuch = cuchilla(col); link(cuch, col)
    # rig
    rig = esqueleto(); link(rig, col)
    seleccionar(ob); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    pesos_mandibula(ob, rig)
    limpiar_pesos(ob)
    bpy.data.objects.remove(TMP_BRAZOS)
    # accesorios rígidos a huesos
    def a_hueso(o, hueso):
        mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = hueso
        o.matrix_world = mw
    for o in (gafas_o, lentes_o, pelo_o): a_hueso(o, "head")
    # cuchilla en la mano derecha (sujeta hacia abajo)
    A = ARM[-1]
    cuch.location = A["palma"] + Vector((0.004, -0.004, -0.004)); cuch.rotation_euler = (math.radians(-10), 0, math.radians(90))
    bpy.context.view_layer.update()
    a_hueso(cuch, "hand.R")
    bpy.ops.wm.save_as_mainfile(filepath=str(ESCENA / "inciso_character.blend"))
    print("[inciso] guardado", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
