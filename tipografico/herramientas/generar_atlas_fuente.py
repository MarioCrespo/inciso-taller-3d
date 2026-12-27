"""Atlas COMPARATIVO con la fuente Dancing Script (OFL 1.1, Pablo Impallari; ver terceros/).

Uso:
  blender --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas_fuente.py

Mismo formato que generar_atlas.py (atlas_pluma): celdas 512x128, R = campo de distancia con signo
(0,5 = borde, ±1 = ±DISPERSION px), G = cobertura. Los contornos se obtienen de la propia fuente
(objeto de texto de Blender -> malla) y el campo se calcula con numpy: distancia a las aristas de borde
y signo por rasterización de los triángulos. Tres variantes por palabra (inclinación y tamaño ligeros),
deterministas.
"""
import bpy, json, math, os, random
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TIPO = os.path.dirname(AQUI)
DEST = os.path.join(TIPO, "proyecto", "assets", "atlas")
FUENTE = os.path.join(TIPO, "proyecto", "assets", "fuentes", "DancingScript-Regular.ttf")
PLUMA = os.path.join(DEST, "atlas_pluma.json")

CELDA_W, CELDA_H = 512, 128
COLS, FILAS = 8, 32
PX_UNIDAD = 38.0
Y_MIN, Y_MAX = -0.95, 1.95
MARGEN = 12
DISPERSION = 10.0
VARIANTES = 3

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
fuente = bpy.data.fonts.load(FUENTE)


def contorno(palabra, inclinacion):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = palabra
    cu.font = fuente
    cu.size = 1.0
    cu.shear = inclinacion
    cu.resolution_u = 6
    ob = bpy.data.objects.new("t", cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    me.calc_loop_triangles()
    V = np.array([(v.co.x, v.co.y) for v in me.vertices], dtype=np.float64)
    T = np.array([tuple(t.vertices) for t in me.loop_triangles], dtype=np.int64)
    # aristas de borde: las que pertenecen a un solo triángulo
    cuenta = {}
    for a, b, c in T:
        for e in ((a, b), (b, c), (c, a)):
            k = (min(e), max(e))
            cuenta[k] = cuenta.get(k, 0) + 1
    E = np.array([k for k, n in cuenta.items() if n == 1], dtype=np.int64)
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return V, T, E


# altura x de la fuente
Vx, _, _ = contorno("x", 0.0)
XH = Vx[:, 1].max() - Vx[:, 1].min()
print("altura x de Dancing Script (em):", round(XH, 4))


def rasterizar(V, T, E, escala_extra):
    V = V / XH * escala_extra          # unidades de altura x, línea base = 0
    xmin = V[:, 0].min()
    ancho_u = V[:, 0].max() - xmin
    ancho_px = ancho_u * PX_UNIDAD + 2 * MARGEN
    esc = PX_UNIDAD
    if ancho_px > CELDA_W:
        esc = (CELDA_W - 2 * MARGEN) / ancho_u
        ancho_px = CELDA_W
    px = (V[:, 0] - xmin) * esc + MARGEN
    py = (Y_MAX - V[:, 1]) / (Y_MAX - Y_MIN) * (CELDA_H - 2 * MARGEN) * (esc / PX_UNIDAD) + MARGEN \
        + (1 - esc / PX_UNIDAD) * (CELDA_H - 2 * MARGEN) * (Y_MAX - 0.5) / (Y_MAX - Y_MIN)
    yy, xx = np.mgrid[0:CELDA_H, 0:CELDA_W].astype(np.float64)
    xx += 0.5; yy += 0.5
    dentro = np.zeros((CELDA_H, CELDA_W), dtype=bool)
    for a, b, c in T:
        x0, x1 = int(max(0, min(px[a], px[b], px[c]))), int(min(CELDA_W, max(px[a], px[b], px[c]) + 2))
        y0, y1 = int(max(0, min(py[a], py[b], py[c]))), int(min(CELDA_H, max(py[a], py[b], py[c]) + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
        d1 = (X - px[b]) * (py[a] - py[b]) - (px[a] - px[b]) * (Y - py[b])
        d2 = (X - px[c]) * (py[b] - py[c]) - (px[b] - px[c]) * (Y - py[c])
        d3 = (X - px[a]) * (py[c] - py[a]) - (px[c] - px[a]) * (Y - py[a])
        neg = (d1 < 0) | (d2 < 0) | (d3 < 0)
        pos = (d1 > 0) | (d2 > 0) | (d3 > 0)
        dentro[y0:y1, x0:x1] |= ~(neg & pos)
    d = np.full((CELDA_H, CELDA_W), 1e3)
    r = DISPERSION + 2
    for a, b in E:
        ax, ay, bx, by = px[a], py[a], px[b], py[b]
        x0, x1 = int(max(0, min(ax, bx) - r)), int(min(CELDA_W, max(ax, bx) + r + 1))
        y0, y1 = int(max(0, min(ay, by) - r)), int(min(CELDA_H, max(ay, by) + r + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
        vx, vy = bx - ax, by - ay
        ll = vx * vx + vy * vy + 1e-12
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / ll, 0, 1)
        np.minimum(d[y0:y1, x0:x1], np.hypot(X - (ax + t * vx), Y - (ay + t * vy)), out=d[y0:y1, x0:x1])
    s = np.where(dentro, -d, d)        # negativo dentro del trazo
    R = np.clip(0.5 - s / (2 * DISPERSION), 0, 1)
    G = np.clip(0.5 - s, 0, 1)
    return R.astype(np.float32), G.astype(np.float32), ancho_px / CELDA_W, ancho_px / CELDA_H


pluma = json.load(open(PLUMA, encoding="utf-8"))
grupos = {}
for w, celdas in pluma["palabras"].items():
    grupos.setdefault(celdas[0]["tipo"], []).append(w)

atlas = np.zeros((FILAS * CELDA_H, COLS * CELDA_W, 3), dtype=np.float32)
indice = {}
celda = 0
for grupo in ("palabra", "fragmento"):
    for w in grupos.get(grupo, []):
        for v in range(VARIANTES):
            rng = random.Random(f"{w}|{v}|fuente")
            V, T, E = contorno(w, rng.uniform(-0.05, 0.12))
            R, G, frac, asp = rasterizar(V, T, E, rng.uniform(0.94, 1.04))
            fy, fx = divmod(celda, COLS)
            atlas[fy * CELDA_H:(fy + 1) * CELDA_H, fx * CELDA_W:(fx + 1) * CELDA_W, 0] = R
            atlas[fy * CELDA_H:(fy + 1) * CELDA_H, fx * CELDA_W:(fx + 1) * CELDA_W, 1] = G
            indice.setdefault(w, []).append({"indice": celda, "fraccion": round(frac, 4), "aspecto": round(asp, 4), "tipo": grupo})
            celda += 1
assert celda <= COLS * FILAS, celda

img = bpy.data.images.new("atlas_fuente", COLS * CELDA_W, FILAS * CELDA_H, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
pxs = np.ones((FILAS * CELDA_H, COLS * CELDA_W, 4), dtype=np.float32)
pxs[..., :3] = atlas
img.pixels.foreach_set(pxs[::-1].ravel())
img.filepath_raw = os.path.join(DEST, "atlas_fuente.png")
img.file_format = "PNG"
img.save()
json.dump({"tecnica": "Dancing Script (OFL 1.1) -> campo de distancia", "celda": [CELDA_W, CELDA_H], "columnas": COLS,
           "filas": FILAS, "px_por_xheight": PX_UNIDAD, "y_rango": [Y_MIN, Y_MAX], "dispersion_px": DISPERSION,
           "celdas_usadas": celda, "palabras": indice},
          open(os.path.join(DEST, "atlas_fuente.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

muestra_filas = 6
papel = np.array([0.953, 0.91, 0.84]); tinta = np.array([0.30, 0.20, 0.13])
cov = atlas[:muestra_filas * CELDA_H, :, 1:2]
mi = bpy.data.images.new("muestra_fuente", COLS * CELDA_W, muestra_filas * CELDA_H, alpha=False)
mp = np.ones((muestra_filas * CELDA_H, COLS * CELDA_W, 4), dtype=np.float32)
mp[..., :3] = papel * (1 - cov) + tinta * cov
mi.pixels.foreach_set(mp[::-1].ravel())
mi.filepath_raw = os.path.join(TIPO, "evidencias", "comparativas", "atlas_fuente_muestra.png")
mi.file_format = "PNG"
mi.save()
print("ATLAS_FUENTE_OK celdas=%d palabras=%d" % (celda, len(indice)))
