# -*- coding: utf-8 -*-
"""Utilidades comunes para los scripts de Blender de Inciso (Blender 4.5 LTS / 5.x).

- Procesado de texturas con numpy (envejecido, grasa, humedad) y horneado a PNG/JPG
  para que glTF las exporte (los nodos procedurales de Blender no viajan en glTF).
- Materiales PBR compatibles con el exportador glTF (Base Color, ORM, Normal, Occlusion).
- Primitivas bmesh con bisel controlado, UV por proyeccion de caja en metros y
  bordes afilados por angulo.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX_SRC = os.path.join(RAIZ, "fuentes", "texturas", "polyhaven")
TEX_OUT = os.path.join(RAIZ, "modelos", "texturas")
os.makedirs(TEX_OUT, exist_ok=True)

# ---------------------------------------------------------------------------
# Escena
# ---------------------------------------------------------------------------

def escena_vacia():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    sc.render.fps = 30
    return sc


def coleccion(nombre):
    c = bpy.data.collections.get(nombre)
    if c is None:
        c = bpy.data.collections.new(nombre)
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------------------
# Texturas (numpy)
# ---------------------------------------------------------------------------

def _img_to_np(img):
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)[:, :, :3].copy()


def cargar(nombre_rel, size=None):
    """Carga una textura fuente (ruta relativa a TEX_SRC) como array HxWx3 (0..1, sRGB)."""
    p = os.path.join(TEX_SRC, nombre_rel)
    img = bpy.data.images.load(p, check_existing=False)
    if size and tuple(img.size) != (size, size):
        img.scale(size, size)
    a = _img_to_np(img)
    bpy.data.images.remove(img)
    return a


def gris(a):
    return a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11


def ruido(n, beta=2.0, seed=0, aniso=(1.0, 1.0)):
    """Ruido fractal periodico (tileable) por filtrado FFT. Devuelve n x n en 0..1."""
    rng = np.random.default_rng(seed)
    w = rng.normal(size=(n, n))
    fy = np.fft.fftfreq(n)[:, None] * aniso[1]
    fx = np.fft.fftfreq(n)[None, :] * aniso[0]
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    F = np.fft.fft2(w) / (f ** (beta / 2.0 + 0.5))
    F[0, 0] = 0
    r = np.real(np.fft.ifft2(F))
    r -= r.min()
    r /= (r.max() + 1e-9)
    return r.astype(np.float32)


def suavizar(m, k=2):
    """Desenfoque periodico barato (caja repetida)."""
    for _ in range(k):
        m = (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5.0
    return m


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def mezclar(a, b, t):
    if t.ndim == 2 and a.ndim == 3:
        t = t[..., None]
    return a * (1 - t) + b * t


def remuestrear(a, out_h, out_w, rep_y=1.0, rep_x=1.0):
    """Remuestreo bilineal periodico: la textura se repite rep_x/rep_y veces."""
    h, w = a.shape[:2]
    ys = (np.arange(out_h) + 0.5) / out_h * h * rep_y - 0.5
    xs = (np.arange(out_w) + 0.5) / out_w * w * rep_x - 0.5
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    y0m = y0 % h; y1m = (y0 + 1) % h; x0m = x0 % w; x1m = (x0 + 1) % w
    if a.ndim == 3:
        fy = fy[..., None]; fx = fx[..., None]
    r = (a[y0m][:, x0m] * (1 - fx) + a[y0m][:, x1m] * fx) * (1 - fy) + \
        (a[y1m][:, x0m] * (1 - fx) + a[y1m][:, x1m] * fx) * fy
    return r.astype(np.float32)


def normal_desde_altura(h, fuerza=4.0):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * fuerza * h.shape[1] / 256.0
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * fuerza * h.shape[0] / 256.0
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def combinar_normales(n1, n2, peso2=1.0):
    a = n1 * 2 - 1; b = n2 * 2 - 1
    b[..., :2] *= peso2
    r = np.stack([a[..., 0] + b[..., 0], a[..., 1] + b[..., 1], a[..., 2] * b[..., 2]], -1)
    r /= np.linalg.norm(r, axis=-1, keepdims=True)
    return r * 0.5 + 0.5


def guardar(a, nombre, datos=False, jpg=True):
    """Guarda HxW(x3) como imagen en modelos/texturas y la devuelve cargada en Blender."""
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, -1)
    a = np.clip(a, 0, 1).astype(np.float32)
    h, w = a.shape[:2]
    rgba = np.concatenate([a, np.ones((h, w, 1), np.float32)], -1)
    ext = ".jpg" if jpg else ".png"
    ruta = os.path.join(TEX_OUT, nombre + ext)
    img = bpy.data.images.new(nombre + "_tmp", w, h, alpha=False)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = ruta
    img.file_format = 'JPEG' if jpg else 'PNG'
    bpy.context.scene.render.image_settings.quality = 92
    img.save()
    bpy.data.images.remove(img)
    out = bpy.data.images.load(ruta, check_existing=True)
    out.name = nombre
    if datos:
        out.colorspace_settings.name = 'Non-Color'
    return out


def guardar_set(nombre, albedo, rough, metal=None, ao=None, normal=None):
    """Hornea un juego PBR: albedo (sRGB), ORM (R=AO,G=rough,B=metal) y normal."""
    h, w = rough.shape
    if metal is None:
        metal = np.zeros((h, w), np.float32)
    if ao is None:
        ao = np.ones((h, w), np.float32)
    orm = np.stack([ao, rough, metal], -1)
    imgs = {
        "albedo": guardar(albedo, nombre + "_albedo"),
        "orm": guardar(orm, nombre + "_orm", datos=True),
    }
    if normal is not None:
        imgs["normal"] = guardar(normal, nombre + "_normal", datos=True, jpg=True)
    return imgs


# ---------------------------------------------------------------------------
# Materiales
# ---------------------------------------------------------------------------

def _grupo_gltf():
    ng = bpy.data.node_groups.get("glTF Material Output")
    if ng is None:
        ng = bpy.data.node_groups.new("glTF Material Output", 'ShaderNodeTree')
        ng.interface.new_socket("Occlusion", in_out='INPUT', socket_type='NodeSocketFloat')
        ng.interface.new_socket("Thickness", in_out='INPUT', socket_type='NodeSocketFloat')
    return ng


def material_pbr(nombre, imgs, normal_fuerza=1.0, alpha=None, emision=None, tinte=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled'); bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    tA = nt.nodes.new('ShaderNodeTexImage'); tA.image = imgs["albedo"]; tA.location = (-400, 300)
    if tinte is not None:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        nt.links.new(tA.outputs[0], mix.inputs['A'])
        mix.inputs['B'].default_value = (*tinte, 1)
        nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    else:
        nt.links.new(tA.outputs[0], bsdf.inputs['Base Color'])
    tO = nt.nodes.new('ShaderNodeTexImage'); tO.image = imgs["orm"]; tO.location = (-400, 0)
    sep = nt.nodes.new('ShaderNodeSeparateColor'); sep.location = (-100, 0)
    nt.links.new(tO.outputs[0], sep.inputs[0])
    nt.links.new(sep.outputs[1], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs[2], bsdf.inputs['Metallic'])
    g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = _grupo_gltf(); g.location = (300, -400)
    nt.links.new(sep.outputs[0], g.inputs['Occlusion'])
    if "normal" in imgs:
        tN = nt.nodes.new('ShaderNodeTexImage'); tN.image = imgs["normal"]; tN.location = (-400, -300)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-100, -300)
        nm.inputs['Strength'].default_value = normal_fuerza
        nt.links.new(tN.outputs[0], nm.inputs['Color'])
        nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
    if alpha is not None:
        bsdf.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    if emision is not None:
        bsdf.inputs['Emission Color'].default_value = (*emision[0], 1)
        bsdf.inputs['Emission Strength'].default_value = emision[1]
    return m


def material_liso(nombre, color, rough=0.5, metal=0.0, alpha=None, emision=None):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs['Base Color'].default_value = (*color, 1)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if alpha is not None:
        bsdf.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    if emision is not None:
        bsdf.inputs['Emission Color'].default_value = (*emision[0], 1)
        bsdf.inputs['Emission Strength'].default_value = emision[1]
    m.diffuse_color = (*color, 1)
    return m


# ---------------------------------------------------------------------------
# Geometria
# ---------------------------------------------------------------------------

class Malla:
    """Acumula geometria bmesh en coordenadas de mundo y la vuelca a un objeto."""

    def __init__(self):
        self.bm = bmesh.new()

    def _nuevo(self):
        return bmesh.new()

    def agregar(self, bm_otro, mat_idx=0):
        me = bpy.data.meshes.new("tmp")
        bm_otro.to_mesh(me)
        for p in me.polygons:
            p.material_index = mat_idx
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm_otro.free()

    def objeto(self, nombre, materiales, coleccion_obj=None, uv_escala=None, uv_rot=False,
               uv_semilla=None, afilado=35.0, suave=True):
        bm = self.bm
        bm.normal_update()
        if uv_escala is not None:
            uv_caja(bm, uv_escala, uv_rot, uv_semilla)
        me = bpy.data.meshes.new(nombre)
        bm.to_mesh(me)
        bm.free()
        for m in materiales:
            me.materials.append(m)
        aplicar_sombreado(me, afilado, suave)
        ob = bpy.data.objects.new(nombre, me)
        (coleccion_obj or bpy.context.scene.collection).objects.link(ob)
        return ob


def aplicar_sombreado(me, angulo=35.0, suave=True):
    n = len(me.polygons)
    me.polygons.foreach_set("use_smooth", [suave] * n)
    if suave:
        bm = bmesh.new(); bm.from_mesh(me)
        lim = math.radians(angulo)
        for e in bm.edges:
            if len(e.link_faces) == 2:
                e.smooth = e.calc_face_angle(0.0) < lim
            else:
                e.smooth = False
        bm.to_mesh(me); bm.free()
    me.update()


def uv_caja(bm, escala, rot=False, semilla=None):
    """UV por proyeccion triplanar de caja en metros. escala=(metros_u, metros_v) o float."""
    if not isinstance(escala, (tuple, list)):
        escala = (escala, escala)
    su, sv = escala
    rnd = random.Random(semilla)
    ox, oy = (rnd.random(), rnd.random()) if semilla is not None else (0.0, 0.0)
    # Blender 5.x: verify() crea una capa "Float2"; usar siempre "UVMap" para que las uniones
    # de objetos conserven las UV en la misma capa exportada (TEXCOORD_0).
    uv = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 2:
                u, v = c.x, c.y
            elif ax == 0:
                u, v = c.y, c.z
            else:
                u, v = c.x, c.z
            if rot:
                u, v = v, u
            l[uv].uv = (u / su + ox, v / sv + oy)


def caja(centro, dim, bisel=0.006, seg=2, rot_z=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dim), verts=bm.verts)
    if bisel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bisel, segments=seg,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    if rot_z:
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(rot_z, 3, 'Z'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return bm


def cilindro(p0, p1, r0, r1=None, seg=16, tapas=True, bisel=0.0):
    """Cilindro/cono entre dos puntos."""
    r1 = r0 if r1 is None else r1
    p0 = Vector(p0); p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tapas, cap_tris=False, segments=seg,
                          radius1=r0, radius2=r1, depth=L)
    if bisel > 0 and tapas:
        borde = [e for e in bm.edges if not e.is_manifold or len(e.link_faces) == 2 and
                 e.calc_face_angle(0) > 1.0]
        bmesh.ops.bevel(bm, geom=borde, offset=bisel, segments=2, profile=0.5,
                        affect='EDGES', clamp_overlap=True)
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=q.to_matrix(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(p0 + p1) / 2, verts=bm.verts)
    return bm


def toro(centro, R, r, eje='Z', seg_mayor=32, seg_menor=10, arco=2 * math.pi):
    bm = bmesh.new()
    vs = []
    cerrado = abs(arco - 2 * math.pi) < 1e-4
    nmay = seg_mayor if cerrado else seg_mayor + 1
    for i in range(nmay):
        a = arco * i / seg_mayor
        fila = []
        for j in range(seg_menor):
            b = 2 * math.pi * j / seg_menor
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            fila.append(bm.verts.new((x, y, z)))
        vs.append(fila)
    for i in range(seg_mayor if cerrado else seg_mayor):
        i2 = (i + 1) % nmay
        for j in range(seg_menor):
            j2 = (j + 1) % seg_menor
            bm.faces.new((vs[i][j], vs[i2][j], vs[i2][j2], vs[i][j2]))
    rot = {'Z': Matrix.Identity(3), 'X': Matrix.Rotation(math.pi / 2, 3, 'Y'),
           'Y': Matrix.Rotation(math.pi / 2, 3, 'X')}[eje]
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return bm


def tubo_por_puntos(puntos, radio, seg=12, radios=None, cerrar_extremos=True):
    """Tubo a lo largo de una polilinea (marcos paralelos), con radio variable opcional."""
    pts = [Vector(p) for p in puntos]
    bm = bmesh.new()
    anillos = []
    up = Vector((0, 0, 1))
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i + 1] - pts[i]).normalized() + (pts[i] - pts[i - 1]).normalized()).normalized()
        if prev_n is None:
            ref = up if abs(t.dot(up)) < 0.9 else Vector((1, 0, 0))
            n = t.cross(ref).normalized()
        else:
            n = (prev_n - t * prev_n.dot(t)).normalized()
        prev_n = n
        b = t.cross(n).normalized()
        r = radios[i] if radios else radio
        anillo = []
        for j in range(seg):
            a = 2 * math.pi * j / seg
            anillo.append(bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * r))
        anillos.append(anillo)
    for i in range(len(anillos) - 1):
        for j in range(seg):
            j2 = (j + 1) % seg
            bm.faces.new((anillos[i][j], anillos[i + 1][j], anillos[i + 1][j2], anillos[i][j2]))
    if cerrar_extremos:
        try:
            bm.faces.new(list(reversed(anillos[0])))
            bm.faces.new(anillos[-1])
        except ValueError:
            pass
    return bm


def esfera(centro, radio, escala=(1, 1, 1), sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=radio)
    bmesh.ops.scale(bm, vec=Vector(escala), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(centro), verts=bm.verts)
    return bm


def transformar(bm, mat):
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
    return bm


def perturbar(bm, amp, semilla=0, escala=6.0):
    """Desplaza vertices con ruido suave (deformacion organica / desgaste)."""
    from mathutils import noise
    for v in bm.verts:
        d = noise.noise_vector(v.co * escala + Vector((semilla * 13.1, semilla * 7.7, 0)))
        v.co += d * amp
    return bm


def texto_malla(caracter, tam, extrude, fuente=None):
    cu = bpy.data.curves.new("txt", 'FONT')
    cu.body = caracter
    cu.size = tam
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    if fuente:
        cu.font = fuente
    ob = bpy.data.objects.new("txt", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    bm = bmesh.new(); bm.from_mesh(me)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(cu)
    return bm


def collider(nombre, centro, dim, col=None):
    """Caja de colision: el sufijo -colonly hace que Godot cree un StaticBody3D sin malla visible."""
    bm = caja(centro, dim, bisel=0)
    me = bpy.data.meshes.new(nombre + "-colonly")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre + "-colonly", me)
    (col or bpy.context.scene.collection).objects.link(ob)
    return ob


def exportar_glb(ruta, seleccion=None, animaciones=True):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if seleccion is not None:
        bpy.ops.object.select_all(action='DESELECT')
        for o in seleccion:
            o.select_set(True)
    kw = dict(filepath=ruta, export_format='GLB', use_selection=seleccion is not None,
              export_apply=True, export_yup=True, export_texcoord=True, export_normals=True,
              export_materials='EXPORT', export_image_format='AUTO',
              export_animations=animaciones, export_cameras=False, export_lights=False)
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop("export_texcoord"); kw.pop("export_normals")
        bpy.ops.export_scene.gltf(**kw)
    print("EXPORTADO", ruta, os.path.getsize(ruta) // 1024, "KB")


def guardar_blend(ruta):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=ruta, compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    print("GUARDADO", ruta)
