"""Utilidades de horneado compartidas (UV automáticas, mapas de posición/normal, guardado)."""
import bpy, math
import numpy as np


def _sel(ob):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob


def uv_auto(ob, ang=60, margen=0.0015):
    _sel(ob)
    me = ob.data
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name="bake")
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=margen, area_weight=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')


def _img(nombre, tam):
    if nombre in bpy.data.images: bpy.data.images.remove(bpy.data.images[nombre])
    im = bpy.data.images.new(nombre, tam, tam, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    return im


def _mat(tipo):
    m = bpy.data.materials.new("BKU_" + tipo); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry")
    e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(g.outputs[tipo], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); nt.nodes.active = t
    return m, t


def bake_emit_maps(ob, tam):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1
    res = []
    orig = list(ob.data.materials)
    for tipo in ("Position", "Normal"):
        m, t = _mat(tipo); im = _img("bk_" + tipo, tam); t.image = im
        ob.data.materials.clear(); ob.data.materials.append(m)
        _sel(ob); bpy.ops.object.bake(type='EMIT', margin=4, use_clear=True)
        a = np.empty(tam * tam * 4, np.float32); im.pixels.foreach_get(a)
        res.append(a.reshape(tam, tam, 4)[::-1, :, :3].copy())
    ob.data.materials.clear()
    for m in orig: ob.data.materials.append(m)
    return res


def guardar(arr, ruta, fmt='JPEG', calidad=90):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("tmp_guardar", w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = str(ruta); im.file_format = fmt
    bpy.context.scene.render.image_settings.quality = calidad
    im.save(); bpy.data.images.remove(im)
