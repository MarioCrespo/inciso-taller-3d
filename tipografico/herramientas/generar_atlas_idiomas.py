"""Convierte las máscaras horneadas por Godot (herramientas/idiomas_mascaras, ver proyecto/pruebas/hornear_idiomas.gd)
en un atlas de campo de distancia con el MISMO formato que atlas_pluma (R = distancia con signo, G = cobertura),
para que las palabras en otras escrituras usen el mismo shader de tinta y las mismas animaciones.

Uso: blender --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas_idiomas.py
Salida: proyecto/assets/atlas/atlas_idiomas.png + .json
"""
import bpy, json, os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TIPO = os.path.dirname(AQUI)
MASC = os.path.join(AQUI, "idiomas_mascaras")
DEST = os.path.join(TIPO, "proyecto", "assets", "atlas")
CW, CH, COLS = 512, 128, 8
SPREAD = 10.0


def cargar(ruta):
    im = bpy.data.images.load(ruta)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, 0]
    bpy.data.images.remove(im)
    return px


def sdf(cov):
    R = int(SPREAD) + 2
    dentro = cov > 0.5
    pad_in = np.pad(dentro, R, constant_values=False)
    pad_out = np.pad(~dentro, R, constant_values=True)
    d_out = np.full(cov.shape, 1e3, np.float32)
    d_in = np.full(cov.shape, 1e3, np.float32)
    h, w = cov.shape
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            r = (dx * dx + dy * dy) ** 0.5
            if r > R:
                continue
            si = pad_in[R + dy:R + dy + h, R + dx:R + dx + w]
            so = pad_out[R + dy:R + dy + h, R + dx:R + dx + w]
            np.minimum(d_out, np.where(si, r, 1e3), out=d_out)
            np.minimum(d_in, np.where(so, r, 1e3), out=d_in)
    # distancia con signo con corrección subpíxel por la cobertura antialias
    d = np.where(dentro, -(d_in - 0.5), d_out - 0.5) + (0.5 - cov) * 0.9
    return np.clip(0.5 - d / (2 * SPREAD), 0, 1)


def principal():
    indice = json.load(open(os.path.join(MASC, "indice.json"), encoding="utf-8"))
    n = len(indice)
    filas = int(np.ceil(n / COLS))
    atlas = np.zeros((filas * CH, COLS * CW, 3), np.float32)
    palabras = {}
    for i, e in enumerate(indice):
        cov = cargar(os.path.join(MASC, e["archivo"]))
        R = sdf(cov)
        fy, fx = divmod(i, COLS)
        atlas[fy * CH:(fy + 1) * CH, fx * CW:(fx + 1) * CW, 0] = R
        atlas[fy * CH:(fy + 1) * CH, fx * CW:(fx + 1) * CW, 1] = cov
        ancho = min(CW, float(e["ancho_px"]))
        palabras.setdefault(e["palabra"], []).append({"indice": i, "fraccion": round(ancho / CW, 4), "aspecto": round(ancho / CH, 4),
                                                       "tipo": "palabra", "lengua": e["lengua"], "grupo": e["grupo"]})
    img = bpy.data.images.new("atlas_idiomas", COLS * CW, filas * CH, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((filas * CH, COLS * CW, 4), np.float32)
    px[..., :3] = atlas
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw = os.path.join(DEST, "atlas_idiomas.png")
    img.file_format = "PNG"
    img.save()
    json.dump({"tecnica": "máscaras de Godot (Noto, OFL 1.1) -> campo de distancia", "celda": [CW, CH], "columnas": COLS, "filas": filas,
               "dispersion_px": SPREAD, "celdas_usadas": n, "palabras": palabras},
              open(os.path.join(DEST, "atlas_idiomas.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # muestra legible
    papel = np.array([0.953, 0.91, 0.84]); tinta = np.array([0.30, 0.20, 0.13])
    cov = atlas[..., 1:2]
    mp = np.ones((filas * CH, COLS * CW, 4), np.float32)
    mp[..., :3] = papel * (1 - cov) + tinta * cov
    mi = bpy.data.images.new("muestra", COLS * CW, filas * CH, alpha=False)
    mi.pixels.foreach_set(mp[::-1].ravel())
    mi.filepath_raw = os.path.join(TIPO, "evidencias", "comparativas", "atlas_idiomas_muestra.png")
    mi.file_format = "PNG"
    mi.save()
    print("ATLAS_IDIOMAS_OK palabras=%d filas=%d" % (n, filas))


principal()
