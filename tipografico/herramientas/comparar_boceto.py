"""Compara una captura real del juego con su boceto de referencia y mide cuánto coinciden.

Uso (Python de Blender, que incluye numpy):
  blender --background --python herramientas/comparar_boceto.py -- <boceto.png> <captura.png> <salida_prefijo> [zonas_json]

Genera:
  <prefijo>_superpuesta.png  trazos del boceto en rojo, de la captura en azul, coincidencia en negro
  <prefijo>_lado.png         boceto | captura, al mismo tamaño
  <prefijo>.json             coincidencia global y por zonas

Métricas:
  - trazos: oscuridad respecto al papel LOCAL (independiente de la luz), difuminada unos píxeles para tolerar el
    grano de las letras; IoU y correlación. 100 % = superposición perfecta.
  - tono: correlación de la luz y sombra a gran escala (pared iluminada, mancha de sol, rincones).
zonas_json: {"mujer": [x0, y0, x1, y1], ...} en píxeles del boceto original.
"""
import bpy, sys, json
import numpy as np


def cargar(ruta):
    im = bpy.data.images.load(ruta)
    w, h = im.size
    return np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]


def redimensionar(px, W, H):
    h, w = px.shape[:2]
    ys = (np.arange(H) + 0.5) * h / H - 0.5
    xs = (np.arange(W) + 0.5) * w / W - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1); y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1); x1 = np.clip(x0 + 1, 0, w - 1)
    fy = np.clip(ys - y0, 0, 1)[:, None, None]; fx = np.clip(xs - x0, 0, 1)[None, :, None]
    a = px[y0][:, x0]; b = px[y0][:, x1]; c = px[y1][:, x0]; d = px[y1][:, x1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def difuminar(m, r):
    k = np.exp(-0.5 * (np.arange(-2 * r, 2 * r + 1) / r) ** 2).astype(np.float32); k /= k.sum()
    m = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, m)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, m)


def luminancia(px):
    return px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def trazos(px):
    lum = luminancia(px)
    fondo = np.maximum(difuminar(lum, 9), lum)
    return np.clip((fondo - lum) / np.maximum(fondo * 0.45, 1e-3), 0, 1)


def tono(px):
    lum = difuminar(luminancia(px), 12)
    return (lum - lum.mean()) / max(float(lum.std()), 1e-4)


def guardar(px, ruta):
    h, w = px.shape[:2]
    rgba = np.concatenate([px, np.ones((h, w, 1), np.float32)], axis=2)[::-1]
    im = bpy.data.images.new("o", w, h, alpha=True)
    im.pixels[:] = rgba.ravel()
    im.filepath_raw = ruta; im.file_format = "PNG"; im.save()


def medir(a, b):
    inter = np.minimum(a, b).sum(); union = np.maximum(a, b).sum()
    iou = float(inter / union) if union > 0 else 0.0
    am, bm = a - a.mean(), b - b.mean()
    den = np.sqrt((am * am).sum() * (bm * bm).sum())
    cor = float((am * bm).sum() / den) if den > 0 else 0.0
    return {"iou": round(iou, 4), "correlacion": round(cor, 4),
            "trazo_boceto": round(float(a.mean()), 4), "trazo_captura": round(float(b.mean()), 4)}


def principal():
    args = sys.argv[sys.argv.index("--") + 1:]
    boceto, captura, pref = args[0], args[1], args[2]
    zonas = json.loads(open(args[3], encoding="utf-8").read()) if len(args) > 3 else {}
    B0 = cargar(boceto); C = cargar(captura)
    H, W = C.shape[:2]
    hb, wb = B0.shape[:2]
    B = redimensionar(B0, W, H)
    tb, tc = trazos(B), trazos(C)
    db, dc = difuminar(tb, 3), difuminar(tc, 3)
    tB, tC = tono(B), tono(C)
    res = {"boceto": boceto, "captura": captura, "global": medir(db, dc),
           "tono_correlacion": round(float((tB * tC).mean()), 4), "zonas": {}}
    sx, sy = W / wb, H / hb
    for nombre, (x0, y0, x1, y1) in zonas.items():
        X0, X1, Y0, Y1 = int(x0 * sx), int(x1 * sx), int(y0 * sy), int(y1 * sy)
        z = medir(db[Y0:Y1, X0:X1], dc[Y0:Y1, X0:X1])
        a, b = tB[Y0:Y1, X0:X1], tC[Y0:Y1, X0:X1]
        a = (a - a.mean()) / max(float(a.std()), 1e-4); b = (b - b.mean()) / max(float(b.std()), 1e-4)
        z["tono_correlacion"] = round(float((a * b).mean()), 4)
        res["zonas"][nombre] = z
    sup = np.ones((H, W, 3), np.float32)
    sup[..., 1] -= np.clip(tb + tc, 0, 1) * 0.9
    sup[..., 0] -= tc * 0.9
    sup[..., 2] -= tb * 0.9
    guardar(np.clip(sup, 0, 1), pref + "_superpuesta.png")
    guardar(np.concatenate([B, C], axis=1), pref + "_lado.png")
    open(pref + ".json", "w", encoding="utf-8").write(json.dumps(res, indent=1, ensure_ascii=False))
    print("COMPARACION", json.dumps(res, ensure_ascii=False))


principal()
