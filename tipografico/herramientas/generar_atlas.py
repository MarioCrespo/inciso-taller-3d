"""Atlas de palabras con caligrafía de plumilla PROCEDURAL (creada para Inciso; sin fuentes de terceros).

Uso:
  blender --background --python-exit-code 1 --python tipografico/herramientas/generar_atlas.py

Cada letra minúscula es un trazo cursivo definido a mano (x-height = 1, línea base = 0) con punto de
entrada y de salida, de modo que las letras se enlazan. Cada palabra se escribe tres veces con variaciones
deterministas: inclinación, temblor de los puntos, ondulación de la línea base, tamaño por letra y presión
de la pluma (subidas finas, bajadas algo más gruesas, extremos afilados).

Salida (proyecto/assets/atlas/):
  atlas_pluma.png   R = campo de distancia con signo (0,5 = borde del trazo, ±1 = ±DISPERSION px)
                    G = cobertura antialias (para mipmaps lejanos)
  atlas_pluma.json  índice: palabra -> celdas [indice, fraccion_ancho, aspecto]
"""
import bpy, json, math, os, random, unicodedata
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
TIPO = os.path.dirname(AQUI)
DEST = os.path.join(TIPO, "proyecto", "assets", "atlas")
LEXICO = os.path.join(TIPO, "lexicon_silla.json")

CELDA_W, CELDA_H = 512, 128
COLS, FILAS = 8, 32
PX_UNIDAD = 38.0            # píxeles por x-height
Y_MIN, Y_MAX = -0.95, 1.95  # rango vertical en unidades de x-height
MARGEN = 12
DISPERSION = 10.0           # px que abarca el campo de distancia a cada lado del borde
VARIANTES = 3

# ------------------------------------------------------------------ alfabeto cursivo
# (trazo principal: lista de puntos; el primero es la entrada y el último la salida), extras, avance
L = {}
L["a"] = ([(0, .05), (.4, .6), (.78, .92), (.5, 1.0), (.2, .8), (.1, .4), (.25, .05), (.55, .1), (.75, .5), (.8, .95),
           (.78, .45), (.82, .08), (.95, 0), (1.12, .15)], [], 1.12)
L["b"] = ([(0, .05), (.3, .7), (.5, 1.4), (.5, 1.75), (.35, 1.75), (.28, 1.3), (.3, .5), (.32, .05), (.55, .05), (.7, .4),
           (.62, .85), (.45, .8), (.6, .85), (.88, .85)], [], .9)
L["c"] = ([(0, .05), (.3, .62), (.5, .92), (.68, .95), (.66, .85), (.52, .96), (.28, .85), (.15, .5), (.25, .12), (.5, 0), (.86, .18)], [], .86)
L["d"] = ([(0, .05), (.4, .6), (.78, .92), (.5, 1.0), (.2, .8), (.1, .4), (.25, .05), (.55, .1), (.75, .5), (.8, .95),
           (.86, 1.75), (.8, 1.2), (.8, .1), (.95, 0), (1.12, .15)], [], 1.12)
L["e"] = ([(0, .05), (.35, .3), (.62, .6), (.6, .88), (.42, .95), (.25, .75), (.2, .4), (.3, .08), (.55, 0), (.8, .15)], [], .8)
L["f"] = ([(0, .05), (.3, .7), (.5, 1.5), (.45, 1.78), (.3, 1.6), (.3, .5), (.28, -.7), (.38, -.6), (.42, -.2), (.35, .1),
           (.55, .2), (.76, .15)], [], .76)
L["g"] = ([(0, .05), (.4, .6), (.78, .92), (.5, 1.0), (.2, .8), (.1, .4), (.25, .05), (.55, .1), (.75, .5), (.8, .95),
           (.78, .2), (.7, -.6), (.45, -.78), (.3, -.6), (.5, -.25), (.85, 0), (1.05, .15)], [], 1.05)
L["h"] = ([(0, .05), (.3, .7), (.5, 1.4), (.48, 1.75), (.33, 1.7), (.28, 1.2), (.25, 0), (.32, .5), (.5, .9), (.66, .82),
           (.7, .4), (.72, .08), (.85, 0), (1.0, .15)], [], 1.0)
L["i"] = ([(0, .05), (.25, .5), (.38, .95), (.32, .4), (.35, .08), (.5, 0), (.68, .15)], [[(.38, 1.33), (.44, 1.41)]], .68)
L["l"] = ([(0, .05), (.35, .6), (.6, 1.3), (.62, 1.7), (.48, 1.8), (.35, 1.6), (.32, 1.0), (.33, .3), (.42, .03), (.6, 0),
           (.8, .15)], [], .8)
L["m"] = ([(0, .05), (.15, .5), (.25, .95), (.22, .4), (.2, 0), (.27, .5), (.42, .92), (.56, .85), (.58, .45), (.56, 0),
           (.62, .5), (.78, .92), (.92, .85), (.95, .45), (.95, .1), (1.06, 0), (1.2, .15)], [], 1.2)
L["n"] = ([(0, .05), (.18, .5), (.28, .95), (.25, .4), (.22, 0), (.3, .5), (.5, .92), (.68, .85), (.72, .5), (.72, .1),
           (.85, 0), (1.0, .15)], [], 1.0)
L["o"] = ([(0, .05), (.35, .6), (.6, .95), (.35, 1.0), (.12, .75), (.1, .35), (.3, .05), (.55, .1), (.68, .45), (.62, .9),
           (.55, .97), (.7, .92), (.9, .85)], [], .9)
L["p"] = ([(0, .05), (.25, .55), (.38, .95), (.32, .2), (.28, -.75), (.3, .2), (.45, .75), (.65, .92), (.8, .7), (.75, .25),
           (.5, .05), (.35, .15), (.6, .08), (.85, .12), (1.0, .2)], [], 1.0)
L["q"] = ([(0, .05), (.4, .6), (.78, .92), (.5, 1.0), (.2, .8), (.1, .4), (.25, .05), (.55, .1), (.75, .5), (.8, .95),
           (.78, .2), (.76, -.72), (.66, -.6), (.74, -.2), (.9, 0), (1.05, .15)], [], 1.05)
L["r"] = ([(0, .05), (.25, .6), (.35, .95), (.45, .85), (.6, .85), (.58, .5), (.6, .1), (.72, 0), (.88, .15)], [], .88)
L["s"] = ([(0, .05), (.3, .55), (.5, 1.0), (.6, .55), (.62, .2), (.45, 0), (.25, .05), (.35, .05), (.6, .05), (.8, .15)], [], .8)
L["t"] = ([(0, .05), (.3, .6), (.45, 1.45), (.38, .8), (.37, .2), (.48, 0), (.65, .05), (.8, .18)], [[(.16, .95), (.7, 1.0)]], .8)
L["u"] = ([(0, .05), (.2, .5), (.25, .95), (.22, .4), (.3, .05), (.5, .05), (.68, .45), (.75, .95), (.72, .4), (.75, .08),
           (.88, 0), (1.02, .15)], [], 1.02)
L["v"] = ([(0, .05), (.2, .55), (.28, .95), (.35, .5), (.48, .05), (.6, .5), (.72, .95), (.68, .85), (.8, .88), (.95, .85)], [], .95)
L["y"] = ([(0, .05), (.2, .55), (.25, .95), (.25, .4), (.35, .05), (.55, .1), (.7, .5), (.75, .95), (.72, .2), (.62, -.6),
           (.42, -.78), (.3, -.6), (.5, -.25), (.85, 0), (1.0, .15)], [], 1.0)
L["z"] = ([(0, .05), (.25, .6), (.4, .95), (.62, .95), (.5, .6), (.3, .1), (.45, .25), (.6, .1), (.62, -.4), (.5, -.6),
           (.45, -.3), (.7, .05), (.85, .15)], [], .85)
L["S"] = ([(0, .05), (.4, .7), (.9, 1.5), (1.0, 1.65), (.8, 1.7), (.6, 1.5), (.65, 1.1), (.85, .7), (.85, .3), (.6, 0),
           (.3, .05), (.2, .25), (.45, .15), (.8, .05), (1.0, .15)], [], 1.0)
# letras añadidas para «silla» en otros idiomas (no alteran las celdas ya generadas: cada palabra tiene su semilla)
L["k"] = ([(0, .05), (.3, .7), (.5, 1.4), (.48, 1.75), (.33, 1.7), (.28, 1.2), (.25, 0), (.3, .45), (.55, .88), (.72, .78),
           (.52, .52), (.36, .46), (.56, .4), (.72, .05), (.9, .15)], [], .9)
L["j"] = ([(0, .05), (.25, .5), (.38, .95), (.33, .3), (.28, -.6), (.12, -.78), (.05, -.6), (.3, -.25), (.6, 0), (.75, .15)],
          [[(.38, 1.33), (.44, 1.41)]], .75)
L["w"] = ([(0, .05), (.2, .55), (.25, .95), (.25, .4), (.33, .05), (.5, .1), (.58, .6), (.6, .4), (.68, .05), (.85, .1),
           (.95, .5), (.98, .95), (.95, .85), (1.1, .88), (1.2, .85)], [], 1.2)
L["x"] = ([(0, .05), (.25, .6), (.35, .95), (.5, .5), (.65, .05), (.8, .15)], [[(.66, .95), (.34, .05)]], .8)
ACENTOS = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n"}
# diacríticos combinantes (NFD) dibujados como trazos sueltos sobre la letra
MARCAS = {
    "\u0301": [[(-.06, 1.22), (.16, 1.5)]],                                  # agudo
    "\u0300": [[(.16, 1.22), (-.06, 1.5)]],                                  # grave
    "\u0302": [[(-.2, 1.2), (.02, 1.42), (.22, 1.2)]],                       # circunflejo
    "\u030c": [[(-.2, 1.42), (.02, 1.2), (.22, 1.42)]],                      # caron
    "\u0304": [[(-.22, 1.3), (.24, 1.32)]],                                  # macron
    "\u0307": [[(0, 1.3), (.06, 1.38)]],                                     # punto
    "\u0308": [[(-.14, 1.3), (-.09, 1.37)], [(.12, 1.3), (.17, 1.37)]],       # diéresis
    "\u0303": [[(-.26, 1.22), (-.12, 1.34), (.02, 1.24), (.16, 1.33)]],      # tilde
    "\u030a": [[(0, 1.22), (.12, 1.3), (0, 1.42), (-.12, 1.3), (0, 1.22)]],   # anillo
    "\u0306": [[(-.18, 1.4), (0, 1.22), (.2, 1.4)]],                         # breve
}
ESPECIALES = {"ł": ("l", [[(.12, .62), (.62, .98)]]), "ø": ("o", [[(.0, -.05), (.75, 1.05)]])}


def extras_acento(ch, base_pts, adv):
    xs = [p[0] for p in base_pts[1:-1]]
    cx = (min(xs) + max(xs)) / 2
    if ch == "ñ":
        return [[(cx - .26, 1.22), (cx - .12, 1.34), (cx + .02, 1.24), (cx + .16, 1.33)]]
    return [[(cx - .06, 1.22), (cx + .16, 1.5)]]


def letra(ch):
    if ch in L:
        return L[ch]
    if ch in ACENTOS:
        pts, ext, adv = L[ACENTOS[ch]]
        ext = [e for e in ext if not (ACENTOS[ch] == "i")]  # la í no lleva punto
        return pts, ext + extras_acento(ch, pts, adv), adv
    if ch in ESPECIALES:
        b, ext2 = ESPECIALES[ch]
        pts, ext, adv = L[b]
        return pts, ext + ext2, adv
    if ch.lower() in L:
        return L[ch.lower()]
    nfd = unicodedata.normalize("NFD", ch)
    if len(nfd) > 1 and nfd[0] in L:
        pts, ext, adv = L[nfd[0]]
        if nfd[0] in "ij":
            ext = []                      # sin punto bajo el diacrítico
        xs = [p[0] for p in pts[1:-1]]
        cx = (min(xs) + max(xs)) / 2
        alto = 0.0
        extra = []
        for m in nfd[1:]:
            if m == "\u0327":             # cedilla
                extra.append([(cx, 0.0), (cx + .12, -.18), (cx - .05, -.32)])
                continue
            for tr in MARCAS.get(m, []):
                extra.append([(cx + x, y + alto) for x, y in tr])
            alto += 0.3                   # marcas apiladas (vietnamita: ế)
        return pts, ext + extra, adv
    raise KeyError(ch)


# ------------------------------------------------------------------ geometría de trazos
def catmull(pts, paso=0.018):
    P = np.array(pts, dtype=float)
    if len(P) < 2:
        return P
    ext = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        d = np.linalg.norm(p2 - p1)
        n = max(2, int(d / paso))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        t2, t3 = t * t, t * t * t
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-1:])
    return np.vstack(out)


def escribir(texto, rng):
    """Devuelve lista de (puntos Nx2, anchos N) en unidades de x-height, ya inclinados."""
    inclin = rng.uniform(0.16, 0.36)
    amp, frec, fase = rng.uniform(0.02, 0.07), rng.uniform(0.25, 0.6), rng.uniform(0, 6.3)
    temblor = rng.uniform(0.012, 0.028)
    wmin, wmax = rng.uniform(0.045, 0.06), rng.uniform(0.10, 0.135)
    x = 0.0
    trazos, actual, sueltos = [], None, []
    for ch in texto:
        if ch == " ":
            if actual:
                trazos.append(actual); actual = None
            x += 0.55
            continue
        pts, ext, adv = letra(ch)
        s = 1.0 + rng.gauss(0, 0.045)
        def tf(p, j=True):
            return (x + p[0] * s + (rng.gauss(0, temblor) if j else 0),
                    p[1] * s + (rng.gauss(0, temblor) if j else 0))
        P = [tf(p) for p in pts]
        if actual is None:
            actual = P
        else:
            actual = actual + P[1:]   # el primer punto (entrada) lo sustituye la salida anterior
        for e in ext:
            sueltos.append([tf(p) for p in e])
        x += adv * s * rng.uniform(0.94, 1.04)
    if actual:
        trazos.append(actual)
    res = []
    for k, t in enumerate(trazos + sueltos):
        c = catmull(t)
        c[:, 1] += amp * np.sin(c[:, 0] * frec * 2 * math.pi / 3 + fase)
        c[:, 0] += c[:, 1] * inclin
        seg = np.diff(c, axis=0)
        ln = np.linalg.norm(seg, axis=1) + 1e-9
        baja = np.clip(-seg[:, 1] / ln, 0, 1) ** 0.8
        w = np.concatenate([[baja[0]], baja])
        w = np.convolve(w, np.ones(9) / 9, mode="same")
        w = wmin + (wmax - wmin) * w
        n = len(w)
        if n > 6:
            ramp = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / max(3, n * 0.07))
            w *= 0.45 + 0.55 * ramp
        if k >= len(trazos):     # puntos, cruces y tildes: algo más finos
            w *= 0.85
        res.append((c, w))
    return res


def rasterizar(trazos):
    """Campo de distancia con signo (px) de los trazos en una celda; devuelve (R, G, fraccion, aspecto)."""
    allp = np.vstack([c for c, _ in trazos])
    xmin = allp[:, 0].min()
    ancho_u = allp[:, 0].max() - xmin
    ancho_px = ancho_u * PX_UNIDAD + 2 * MARGEN
    esc = PX_UNIDAD
    if ancho_px > CELDA_W:
        esc = (CELDA_W - 2 * MARGEN) / ancho_u
        ancho_px = CELDA_W
    d = np.full((CELDA_H, CELDA_W), 1e3, dtype=np.float32)
    yy, xx = np.mgrid[0:CELDA_H, 0:CELDA_W].astype(np.float32)
    for c, w in trazos:
        px = (c[:, 0] - xmin) * esc + MARGEN
        py = (Y_MAX - c[:, 1]) / (Y_MAX - Y_MIN) * (CELDA_H - 2 * MARGEN) * (esc / PX_UNIDAD) + MARGEN \
            + (1 - esc / PX_UNIDAD) * (CELDA_H - 2 * MARGEN) * (Y_MAX - 0.5) / (Y_MAX - Y_MIN)
        wp = w * esc
        for i in range(len(px) - 1):
            ax, ay, bx, by = px[i], py[i], px[i + 1], py[i + 1]
            r = max(wp[i], wp[i + 1]) / 2 + DISPERSION + 1
            x0, x1 = int(max(0, min(ax, bx) - r)), int(min(CELDA_W, max(ax, bx) + r + 1))
            y0, y1 = int(max(0, min(ay, by) - r)), int(min(CELDA_H, max(ay, by) + r + 1))
            if x0 >= x1 or y0 >= y1:
                continue
            X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]
            vx, vy = bx - ax, by - ay
            ll = vx * vx + vy * vy + 1e-9
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / ll, 0, 1)
            dist = np.hypot(X - (ax + t * vx), Y - (ay + t * vy)) - (wp[i] + (wp[i + 1] - wp[i]) * t) / 2
            np.minimum(d[y0:y1, x0:x1], dist, out=d[y0:y1, x0:x1])
    R = np.clip(0.5 - d / (2 * DISPERSION), 0, 1)
    G = np.clip(0.5 - d, 0, 1)
    return R, G, ancho_px / CELDA_W, ancho_px / CELDA_H


# ------------------------------------------------------------------ vocabulario
def principal():
    lex = json.load(open(LEXICO, encoding="utf-8"))
    palabras = []
    def anadir(w):
        for p in w.split():
            if p not in palabras:
                palabras.append(p)
    for w in lex["hiperónimos"] + lex["hipónimos"] + lex["afines"] + lex["familia"] + lex["acciones"]:
        anadir(w)
    for lista in lex["partes"].values():
        for w in lista:
            anadir(w)
    for t in lex["traducciones"]:
        for w in t["formas"]:
            anadir(w)
    for w in ["y", "la", "el", "una", "que", "en"]:          # nexos para que las líneas fluyan como escritura
        anadir(w)
    FRAGMENTOS = ["e", "l", "c", "o", "s", "a", "ll", "ee", "ce"]

    atlas = np.zeros((FILAS * CELDA_H, COLS * CELDA_W, 3), dtype=np.float32)
    indice = {}
    celda = 0
    for grupo, lista in (("palabra", palabras), ("fragmento", FRAGMENTOS)):
        for w in lista:
            for v in range(VARIANTES):
                rng = random.Random(f"{w}|{v}|inciso")
                R, G, frac, asp = rasterizar(escribir(w, rng))
                fy, fx = divmod(celda, COLS)
                atlas[fy * CELDA_H:(fy + 1) * CELDA_H, fx * CELDA_W:(fx + 1) * CELDA_W, 0] = R
                atlas[fy * CELDA_H:(fy + 1) * CELDA_H, fx * CELDA_W:(fx + 1) * CELDA_W, 1] = G
                indice.setdefault(w, []).append({"indice": celda, "fraccion": round(frac, 4), "aspecto": round(asp, 4), "tipo": grupo})
                celda += 1
    assert celda <= COLS * FILAS, celda

    os.makedirs(DEST, exist_ok=True)
    img = bpy.data.images.new("atlas_pluma", COLS * CELDA_W, FILAS * CELDA_H, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    px = np.ones((FILAS * CELDA_H, COLS * CELDA_W, 4), dtype=np.float32)
    px[..., :3] = atlas
    img.pixels.foreach_set(px[::-1].ravel())
    img.filepath_raw = os.path.join(DEST, "atlas_pluma.png")
    img.file_format = "PNG"
    img.save()
    json.dump({"tecnica": "pluma procedural (campo de distancia)", "celda": [CELDA_W, CELDA_H], "columnas": COLS, "filas": FILAS,
               "px_por_xheight": PX_UNIDAD, "y_rango": [Y_MIN, Y_MAX], "dispersion_px": DISPERSION, "celdas_usadas": celda,
               "palabras": indice}, open(os.path.join(DEST, "atlas_pluma.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # muestra legible: tinta sepia sobre marfil (comprobación visual del atlas, no es una captura del juego)
    muestra_filas = 6
    papel = np.array([0.953, 0.91, 0.84]); tinta = np.array([0.30, 0.20, 0.13])
    cov = atlas[:muestra_filas * CELDA_H, :, 1:2]
    m = papel * (1 - cov) + tinta * cov
    mi = bpy.data.images.new("muestra", COLS * CELDA_W, muestra_filas * CELDA_H, alpha=False)
    mp = np.ones((muestra_filas * CELDA_H, COLS * CELDA_W, 4), dtype=np.float32)
    mp[..., :3] = m
    mi.pixels.foreach_set(mp[::-1].ravel())
    mi.filepath_raw = os.path.join(TIPO, "evidencias", "comparativas", "atlas_pluma_muestra.png")
    mi.file_format = "PNG"
    mi.save()
    print("ATLAS_OK celdas=%d palabras=%d" % (celda, len(palabras)))


if __name__ == "__main__":
    principal()
