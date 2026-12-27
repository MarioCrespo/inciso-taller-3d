"""Atlas de palabras de la habitación y del taller con la misma plumilla procedural que la silla.

Uso:
  blender --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas_habitacion.py

Reutiliza el alfabeto y el rasterizado de generar_atlas.py (no lo modifica ni regenera atlas_pluma).
Salida: proyecto/assets/atlas/atlas_habitacion.png + .json (mismo formato de celda que atlas_pluma).
"""
import bpy, json, os, random, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import generar_atlas as ga

TIPO = os.path.dirname(AQUI)
LEX = os.path.join(TIPO, "proyecto", "assets", "habitacion", "lexicon_habitacion.json")
NOMBRE = "atlas_habitacion"
VARIANTES = 2


def principal():
    lex = json.load(open(LEX, encoding="utf-8"))
    palabras = []
    for lista in list(lex["grupos"].values()) + [lex["nexos"]]:
        for w in lista:
            if w not in palabras:
                palabras.append(w)
    frag = lex["fragmentos"]
    n_celdas = (len(palabras) + len(frag)) * VARIANTES
    filas = int(np.ceil(n_celdas / ga.COLS))
    CW, CH = ga.CELDA_W, ga.CELDA_H
    atlas = np.zeros((filas * CH, ga.COLS * CW, 3), dtype=np.float32)
    indice = {}
    celda = 0
    for grupo, lista in (("palabra", palabras), ("fragmento", frag)):
        for w in lista:
            for v in range(VARIANTES):
                rng = random.Random(f"{w}|{v}|inciso-habitacion")
                R, G, frac, asp = ga.rasterizar(ga.escribir(w, rng))
                fy, fx = divmod(celda, ga.COLS)
                atlas[fy * CH:(fy + 1) * CH, fx * CW:(fx + 1) * CW, 0] = R
                atlas[fy * CH:(fy + 1) * CH, fx * CW:(fx + 1) * CW, 1] = G
                indice.setdefault(w, []).append({"indice": celda, "fraccion": round(frac, 4), "aspecto": round(asp, 4), "tipo": grupo})
                celda += 1
    dest = ga.DEST
    img = bpy.data.images.new(NOMBRE, ga.COLS * CW, filas * CH, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((filas * CH, ga.COLS * CW, 4), dtype=np.float32)
    px[..., :3] = atlas
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw = os.path.join(dest, NOMBRE + ".png")
    img.file_format = "PNG"
    img.save()
    json.dump({"tecnica": "pluma procedural (campo de distancia)", "celda": [CW, CH], "columnas": ga.COLS, "filas": filas,
               "px_por_xheight": ga.PX_UNIDAD, "y_rango": [ga.Y_MIN, ga.Y_MAX], "dispersion_px": ga.DISPERSION,
               "celdas_usadas": celda, "palabras": indice},
              open(os.path.join(dest, NOMBRE + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # muestra legible (comprobación del atlas, no es una captura del juego)
    mf = min(filas, 12)
    papel = np.array([0.953, 0.91, 0.84]); tinta = np.array([0.30, 0.20, 0.13])
    cov = atlas[:mf * CH, :, 1:2]
    mp = np.ones((mf * CH, ga.COLS * CW, 4), dtype=np.float32)
    mp[..., :3] = papel * (1 - cov) + tinta * cov
    mi = bpy.data.images.new("muestra", ga.COLS * CW, mf * CH, alpha=False)
    mi.pixels.foreach_set(mp[::-1].ravel())
    mi.filepath_raw = os.path.join(TIPO, "evidencias", "comparativas", NOMBRE + "_muestra.png")
    mi.file_format = "PNG"
    mi.save()
    print("ATLAS_OK celdas=%d palabras=%d filas=%d" % (celda, len(palabras), filas))


principal()
