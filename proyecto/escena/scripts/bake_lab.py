"""Horneado híbrido del taller: proyección del canon + iluminación procedimental para lo oculto.
Uso:  blender -b inciso_lab.blend -P bake_lab.py -- [--solo SM_banco,SM_prensa] [--muestras 48] [--escala 1.0]
Para cada grupo SM_*: UV automáticas → bake de posición, normal, sombra desde la cámara y luz
procedimental (Cycles CPU) → composición en NumPy → textura final JPG → GLB (assets/lab.glb).
"""
import bpy, math, sys, os, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from comun import *

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(nombre, defecto):
    return argv[argv.index(nombre) + 1] if nombre in argv else defecto
SOLO = arg("--solo", "")
MUESTRAS = int(arg("--muestras", "48"))
ESCALA = float(arg("--escala", "1.0"))
SOLO_EXPORT = "--solo-export" in argv

TAM = {"SM_banco": 2048, "SM_objetos_banco": 2048, "SM_caja_tipos": 1024, "SM_prensa": 2048,
       "SM_lampara": 512, "SM_pasillo": 2048, "SM_tuberias": 1024, "SM_suelo": 2048,
       "SM_muros": 2048, "SM_oculto": 2048}
BAKE_DIR = TEX / "bake"; BAKE_DIR.mkdir(parents=True, exist_ok=True)
WEB = ROOT / "web" / "assets"; WEB.mkdir(parents=True, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.render.bake.margin = 6
sc.render.bake.use_clear = True
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 1
sc.cycles.use_denoising = False

placa = np.asarray(__import__('PIL.Image', fromlist=['Image']).open(TEX / "placa_proyeccion.png").convert("RGB"), dtype=np.float32) / 255.0 \
    if False else None


def cargar_placa():
    img = bpy.data.images.load(str(TEX / "placa_proyeccion.png"))
    img.colorspace_settings.name = 'sRGB'
    w, h = img.size
    px = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[::-1, :, :3]      # fila 0 = arriba; valores sRGB 0..1
    return px


def imagen(nombre, tam, flotante=True):
    if nombre in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[nombre])
    im = bpy.data.images.new(nombre, tam, tam, alpha=False, float_buffer=flotante)
    im.colorspace_settings.name = 'Non-Color' if flotante else 'sRGB'
    return im


def leer(im):
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[..., :3]


def mat_bake(nombre, tipo):
    m = bpy.data.materials.get(nombre)
    if m: return m
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if tipo in ("pos", "nor"):
        g = nt.nodes.new("ShaderNodeNewGeometry")
        e = nt.nodes.new("ShaderNodeEmission")
        nt.links.new(g.outputs["Position" if tipo == "pos" else "Normal"], e.inputs[0])
        nt.links.new(e.outputs[0], out.inputs[0])
    else:
        d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (1, 1, 1, 1)
        nt.links.new(d.outputs[0], out.inputs[0])
    nt.nodes.new("ShaderNodeTexImage").name = "BAKE"
    return m


def poner_nodo(mats, im):
    for m in mats:
        if m is None: continue
        nt = m.node_tree
        n = nt.nodes.get("BAKE") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "BAKE"; n.image = im
        for x in nt.nodes: x.select = False
        n.select = True; nt.nodes.active = n


def seleccionar(ob):
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob


def uv_auto(ob):
    seleccionar(ob)
    me = ob.data
    if "bake" in me.uv_layers:
        me.uv_layers.active = me.uv_layers["bake"]; return
    for uv in list(me.uv_layers): me.uv_layers.remove(uv)
    me.uv_layers.new(name="bake")
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015, area_weight=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(ob, tipo, im, mat_tmp=None, muestras=1, filtro=None):
    originales = list(ob.data.materials)
    if mat_tmp is not None:
        for i in range(len(ob.data.materials)): ob.data.materials[i] = mat_tmp
        poner_nodo([mat_tmp], im)
    else:
        poner_nodo(originales, im)
    sc.cycles.samples = muestras
    seleccionar(ob)
    kw = dict(type=tipo, margin=6, use_clear=True)
    if filtro: kw["pass_filter"] = filtro
    bpy.ops.object.bake(**kw)
    if mat_tmp is not None:
        for i, m in enumerate(originales): ob.data.materials[i] = m


def subir(a, tam):
    f = tam // a.shape[0]
    return np.repeat(np.repeat(a, f, 0), f, 1) if f > 1 else a


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def tono(lin):
    """Curva de tono suave (escena lineal → sRGB visualmente cercana al canon)."""
    x = lin / (1 + lin * 0.6)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-8), 1 / 2.4) - 0.055)


def proyectar(pos, nor, placa):
    cam = np.array(CAM_LOC, np.float32)
    rel = pos - cam                      # cámara mira +Y; x derecha; z arriba
    depth = rel[..., 1]
    f = CAM_LENS / CAM_SENSOR
    with np.errstate(divide='ignore', invalid='ignore'):
        u = 0.5 + rel[..., 0] / depth * f
        v = 0.5 - rel[..., 2] / depth * f * RES[0] / RES[1]
    u = np.nan_to_num(u, nan=-1, posinf=-1, neginf=-1); v = np.nan_to_num(v, nan=-1, posinf=-1, neginf=-1)
    H, W, _ = placa.shape
    xs = np.clip(u * W - 0.5, 0, W - 1.001); ys = np.clip(v * H - 0.5, 0, H - 1.001)
    x0 = np.floor(xs).astype(np.int32); y0 = np.floor(ys).astype(np.int32)
    fx = (xs - x0)[..., None]; fy = (ys - y0)[..., None]
    c = (placa[y0, x0] * (1 - fx) * (1 - fy) + placa[y0, x0 + 1] * fx * (1 - fy) +
         placa[y0 + 1, x0] * (1 - fx) * fy + placa[y0 + 1, x0 + 1] * fx * fy)
    margen = 0.004
    marco = smooth(u, 0, margen) * smooth(1 - u, 0, margen) * smooth(v, 0, margen) * smooth(1 - v, 0, margen)
    marco = np.where(depth > 0.05, marco, 0)
    dcam = -rel / np.maximum(np.linalg.norm(rel, axis=-1, keepdims=True), 1e-6)
    facing = (nor * dcam).sum(-1)
    dist2 = (rel ** 2).sum(-1)
    return c, marco, facing, dist2


def blur(a, r=2):
    out = a.copy()
    for ax in (0, 1):
        acc = np.zeros_like(out)
        for k in range(-r, r + 1):
            acc += np.roll(out, k, axis=ax)
        out = acc / (2 * r + 1)
    return out


def hornear_grupo(ob, placa, luz_cam, luces):
    t0 = time.time()
    tam = int(TAM.get(ob.name, 1024) * ESCALA)
    uv_auto(ob)
    # posición y normal
    ipos = imagen(ob.name + "_pos", tam); bake(ob, 'EMIT', ipos, mat_bake("BK_pos", "pos"))
    inor = imagen(ob.name + "_nor", tam); bake(ob, 'EMIT', inor, mat_bake("BK_nor", "nor"))
    pos, nor = leer(ipos)[::-1], leer(inor)[::-1]
    cobertura = (np.abs(pos).sum(-1) > 0)
    half = max(256, tam // 2)
    # sombra desde la cámara (media resolución)
    for l in luces: l.hide_render = True
    luz_cam.hide_render = False
    bg = sc.world.node_tree.nodes["Background"].inputs[1]
    wstr = bg.default_value; bg.default_value = 0
    isom = imagen(ob.name + "_sombra", tam); bake(ob, 'DIFFUSE', isom, mat_bake("BK_vis", "vis"), 2, {'DIRECT'})
    bg.default_value = wstr
    for l in luces: l.hide_render = False
    luz_cam.hide_render = True
    irr = subir(leer(isom)[::-1].mean(-1), tam)
    # albedo (resolución completa) × iluminación difusa (media resolución)
    ialb = imagen(ob.name + "_alb", tam); bake(ob, 'DIFFUSE', ialb, None, 2, {'COLOR'})
    ilit = imagen(ob.name + "_luz", half); bake(ob, 'DIFFUSE', ilit, mat_bake("BK_vis", "vis"), MUESTRAS, {'DIRECT', 'INDIRECT'})
    luz = blur(subir(leer(ilit)[::-1], tam), 2)
    proc = tono(np.maximum(leer(ialb)[::-1] * luz, 0))
    # proyección
    col, marco, facing, d2 = proyectar(pos, nor, placa)
    with np.errstate(divide='ignore', invalid='ignore'):
        ratio = irr * d2 / np.maximum(facing, 1e-3)
    ok = cobertura & (facing > 0.25) & (marco > 0.99)
    k = np.percentile(ratio[ok], 90) if ok.sum() > 100 else 1.0
    vis = np.clip(ratio / max(k, 1e-6), 0, 1)
    w = marco * smooth(vis, 0.4, 0.75) * smooth(facing, 0.015, 0.12)
    w = np.where(cobertura, w, 0)
    w = blur(w, 2) * (w > 0.02)
    # armonizar color de lo procedimental con lo proyectado (zona solapada)
    sel = w > 0.5
    if sel.sum() > 500:
        g = np.median(col[sel], 0) / np.maximum(np.median(proc[sel], 0), 1e-3)
        lum = float(np.clip(g.mean(), 0.4, 1.4))
        gain = lum * np.clip(g / max(g.mean(), 1e-3), 0.8, 1.25)   # brillo libre, tinte limitado
    else:
        gain = np.array([0.85, 0.9, 1.0])
    gris = proc.mean(-1, keepdims=True)
    proc = gris + (proc - gris) * 0.65          # desatura lo inventado
    proc_g = np.clip(proc * gain, 0, 1)
    final = col * w[..., None] + proc_g * (1 - w[..., None])
    # rellena el margen (texels sin cobertura) con dilatación simple
    for _ in range(4):
        vac = ~cobertura
        if not vac.any(): break
        acc = np.zeros_like(final); cnt = np.zeros(final.shape[:2])
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(final, dy, 0), dx, 1); m = np.roll(np.roll(cobertura, dy, 0), dx, 1)
            acc += sh * m[..., None]; cnt += m
        fill = vac & (cnt > 0)
        final[fill] = acc[fill] / cnt[fill][:, None]; cobertura = cobertura | fill
    guardar(final, BAKE_DIR / f"{ob.name}.jpg", 'JPEG')
    guardar(np.repeat(w[..., None], 3, -1), BAKE_DIR / f"{ob.name}_peso.png", 'PNG')
    print(f"[bake] {ob.name} {tam}px gain={np.round(gain, 2)} proy={float((w > 0.5).mean()):.2f} {time.time() - t0:.0f}s", flush=True)


def guardar(arr, ruta, fmt):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("tmp_guardar", w, h, alpha=False)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :3] = np.clip(arr, 0, 1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = str(ruta); im.file_format = fmt
    sc.render.image_settings.quality = 90
    im.save()
    bpy.data.images.remove(im)


def material_final(ob):
    """Material de exportación: textura horneada (en la web se usa sin iluminar)."""
    m = bpy.data.materials.new("BK_" + ob.name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(BAKE_DIR / f"{ob.name}.jpg"), check_existing=True)
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 1.0
    ob.data.materials.clear(); ob.data.materials.append(m)


def main():
    grupos = [o for o in sc.objects if o.name.startswith("SM_") and o.type == 'MESH']
    if SOLO:
        grupos = [o for o in grupos if o.name in SOLO.split(",")]
    luces = [o for o in sc.objects if o.type == 'LIGHT']
    ld = bpy.data.lights.new("L_camara", 'POINT'); ld.energy = 1000; ld.shadow_soft_size = 0.0
    luz_cam = bpy.data.objects.new("L_camara", ld); sc.collection.objects.link(luz_cam)
    luz_cam.location = CAM_LOC; luz_cam.hide_render = True
    if not SOLO_EXPORT:
        placa = cargar_placa()
        for ob in grupos:
            hornear_grupo(ob, placa, luz_cam, luces)
    bpy.data.objects.remove(luz_cam)
    exportar()


def exportar():
    # copia para exportar: materiales horneados, sin luces
    for ob in [o for o in sc.objects if o.name.startswith("SM_") and o.type == 'MESH']:
        if (BAKE_DIR / f"{ob.name}.jpg").exists():
            uv_auto(ob); material_final(ob)
    for o in sc.objects:
        o.select_set(o.type == 'MESH' and (o.name.startswith("SM_") or o.name.startswith("TH_") or o.name.startswith("bombilla")))
    bpy.ops.export_scene.gltf(filepath=str(WEB / "lab.glb"), export_format='GLB', use_selection=True,
                              export_apply=True, export_yup=True, export_texcoords=True, export_normals=True,
                              export_materials='EXPORT', export_image_format='JPEG', export_extras=True,
                              export_animations=False, export_lights=False, export_cameras=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(ESCENA / "inciso_lab_horneado.blend"))
    print("[bake] exportado", WEB / "lab.glb", flush=True)


main()
