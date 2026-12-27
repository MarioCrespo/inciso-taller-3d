"""Taller IDÉNTICO al boceto 04 (referencias/04-taller-sin-imprenta): relieve píxel a píxel con la tinta del boceto.

Mismo método que construir_habitacion_boceto.py, con la cámara y los volúmenes deducidos del propio dibujo:
  - cámara a 1,55 m mirando al frente; horizonte en y=330 (fila del boceto), focal 776 px (FOV vertical 50°);
  - sala: suelo, techo a 3,8 m, pared izquierda x=-1,98, derecha x=2,82, fondo a 7,76 m (esquinas y unión
    suelo-pared medidas en el boceto: x=345, x=825, y=485);
  - objetos (silueta ceñida al trazo dentro de un polígono): estantería y armario sobre la pared izquierda,
    mesa y taburete en planos verticales por sus patas, armario derecho, lámpara colgada a 5,5 m y las patas del
    bicho que asoman junto al armario (lo único que el boceto deja ver de él).
Desde la cámara del boceto la imagen es la del boceto por construcción; al moverse, los objetos se separan en
profundidad y detrás aparece la sala con el fondo reconstruido.

Salidas:
  proyecto/assets/bocetos/04.png, 04_profundidad.png, 04_ids.png, 04_fondo.png
  proyecto/assets/taller_boceto/volumenes.glb, guia.json
  herramientas/fuente_blender/taller_boceto.blend

Uso: blender --background --python-exit-code 1 --python herramientas/construir_taller_boceto.py
"""
import bpy, json, math, os, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import construir_habitacion_boceto as hb          # utilidades comunes (no construye nada al importarse)
from boceto3d import CamaraBoceto, MapaBoceto

RAIZ = os.path.dirname(AQUI)
SALIDA = os.path.join(RAIZ, "proyecto", "assets", "taller_boceto")
BOC = os.path.join(RAIZ, "proyecto", "assets", "bocetos")
W, H = 1086, 724
CX, CY, F = W / 2.0, 330.0, 776.0
ALTO_OJO = 1.55
C = np.array([0.0, ALTO_OJO, 0.0])
ADELANTE = np.array([0.0, 0.0, -1.0])
FOV = math.degrees(2 * math.atan((H / 2) / F))
SHIFT = (CY - H / 2) / H
cam = CamaraBoceto(C, C + ADELANTE, FOV, W, H, shift_y=SHIFT)

XL, XR, ZB, YT, ZF = -1.98, 2.82, 7.76, 3.8, -1.0     # ZF: pared a la espalda (z = +1)
PASO = 2
IDS = {"sala": 0, "taburete": 1, "mesa": 2, "bicho": 3, "armario_der": 4, "armario_fondo": 5, "estanteria": 6,
       "lampara": 7}
ORDEN_DELANTE = ["taburete", "mesa", "bicho", "armario_der", "armario_fondo", "estanteria", "lampara"]
POLIGONOS = {
    "estanteria": [(52, 88), (255, 88), (340, 175), (340, 305), (255, 305), (250, 380), (248, 478), (58, 478)],
    "armario_fondo": [(226, 330), (334, 330), (334, 472), (226, 472)],
    "lampara": [(395, 38), (450, 38), (478, 150), (478, 222), (366, 222), (366, 150)],
    "mesa": [(55, 478), (205, 445), (205, 422), (345, 418), (345, 372), (412, 372), (412, 440), (532, 450),
             (532, 478), (512, 612), (493, 612), (405, 560), (250, 705), (222, 705), (140, 695), (125, 605),
             (55, 505)],
    "taburete": [(352, 538), (498, 538), (505, 702), (346, 702)],
    "armario_der": [(904, 205), (1012, 205), (1012, 628), (904, 628)],
    "bicho": [(852, 560), (928, 560), (928, 612), (852, 612)],
}
# profundidad de cada objeto: ("pared", separación) | ("plano", pie1_px, pie2_px) | ("fija", z)
PROFUNDIDAD = {
    "estanteria": ("pared", 0.35), "armario_fondo": ("pared", 0.55), "lampara": ("fija", 5.5),
    "mesa": ("plano", (150, 692), (505, 606)), "taburete": ("plano", (360, 692), (497, 690)),
    "armario_der": ("plano", (915, 623), (1003, 612)), "bicho": ("plano", (860, 606), (925, 600)),
}


def rayos(xs, ys):
    """Direcciones (sin normalizar, componente z = -1) desde el ojo: profundidad = parámetro t."""
    return np.stack([(xs - CX) / F, -(ys - CY) / F, -np.ones_like(xs)], -1)


def prof_sala(D):
    t = np.full(D.shape[:-1], np.inf)
    dx, dy = D[..., 0], D[..., 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        for tt, ok in [(-ALTO_OJO / dy, dy < 0), ((YT - ALTO_OJO) / dy, dy > 0), (XL / dx, dx < 0),
                       (XR / dx, dx > 0), (np.full_like(dx, ZB), np.ones_like(dx, bool))]:
            t = np.where(ok & (tt > 0), np.minimum(t, tt), t)
    return t


def suelo(px):
    u, v = px
    t = ALTO_OJO * F / (v - CY)
    return C + rayos(np.array(u, float), np.array(v, float)) * t


def prof_objeto(nombre, D, Zs):
    modo = PROFUNDIDAD[nombre]
    if modo[0] == "pared":
        return np.maximum(Zs - modo[1], 0.5)
    if modo[0] == "fija":
        return np.full(D.shape[:-1], modo[1])
    a, b = suelo(modo[1]), suelo(modo[2])
    e = b - a; n = np.array([-e[2], 0.0, e[0]]); n /= np.linalg.norm(n)
    with np.errstate(divide="ignore"):
        t = np.dot(a - C, n) / (D @ n)
    return np.where(t > 0.3, t, Zs)


def rellenar_agujeros(m, area_max):
    """Rellena los huecos cerrados de la silueta menores que area_max (vidrio de las botellas, bombilla, interior
    de los libros): si no, al moverse se quedarían pintados en la pared como un fantasma del objeto."""
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return m
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = ~m[y0:y1, x0:x1]
    h, w = sub.shape
    lab = np.where(sub, np.arange(h * w).reshape(h, w), h * w).astype(np.int64)
    grande = h * w
    while True:
        prev = lab
        n = lab.copy()
        n[1:] = np.minimum(n[1:], lab[:-1]); n[:-1] = np.minimum(n[:-1], lab[1:])
        n[:, 1:] = np.minimum(n[:, 1:], lab[:, :-1]); n[:, :-1] = np.minimum(n[:, :-1], lab[:, 1:])
        lab = np.where(sub, n, grande)
        if np.array_equal(lab, prev):
            break
    borde = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    tam = np.bincount(lab[sub], minlength=grande + 1)
    hueco = sub & ~np.isin(lab, borde) & (tam[lab] < area_max)
    out = m.copy(); out[y0:y1, x0:x1] |= hueco
    return out


def mascaras(tinta):
    m = hb.dilatar(tinta > 0.25, 2)
    m = ~hb.dilatar(~m, 2)
    area = {"mesa": 1500, "taburete": 900}
    M = {k: rellenar_agujeros(hb.rellenar(p, W, H) & m, area.get(k, 2500)) for k, p in POLIGONOS.items()}
    # la pantalla de la lámpara entera (con la bombilla encendida dentro): se mece de una pieza
    M["lampara"] |= hb.rellenar([(368, 142), (476, 142), (481, 224), (364, 224)], W, H)
    # libros sobre la mesa, con sus páginas en blanco
    M["mesa"] |= hb.rellenar([(205, 442), (250, 428), (330, 426), (425, 452), (412, 490), (300, 492), (205, 472)], W, H)
    return M


def construir():
    GX = W // PASO + 1; GY = -(-H // PASO) + 1
    xs = np.minimum(np.arange(GX) * PASO, W).astype(np.float64)
    ys = np.minimum(np.arange(GY) * PASO, H).astype(np.float64)
    XX, YY = np.meshgrid(xs, ys)
    D = rayos(XX, YY)
    Zs = prof_sala(D)
    mapa = MapaBoceto(os.path.join(BOC, "04.png"), radio=0)
    M = mascaras(mapa.trazo)
    delante = np.zeros((H, W), np.int32)
    for n in reversed(ORDEN_DELANTE):
        delante[M[n]] = IDS[n]
    cxp = np.clip(((xs[:-1] + xs[1:]) / 2).astype(int), 0, W - 1)
    cyp = np.clip(((ys[:-1] + ys[1:]) / 2).astype(int), 0, H - 1)
    dueno = delante[cyp][:, cxp]
    mallas = []
    for nombre in ORDEN_DELANTE:
        i = IDS[nombre]
        celdas = dueno == i
        if not celdas.any():
            continue
        usa = np.zeros((GY, GX), bool)
        usa[:-1, :-1] |= celdas; usa[1:, :-1] |= celdas; usa[:-1, 1:] |= celdas; usa[1:, 1:] |= celdas
        Z = np.minimum(prof_objeto(nombre, D, Zs), Zs - 0.03)
        Pm = C[None, None, :] + D * Z[..., None]
        vid = -np.ones((GY, GX), np.int64); vid[usa] = np.arange(int(usa.sum()))
        fy, fx = np.nonzero(celdas)
        q = np.stack([vid[fy, fx], vid[fy + 1, fx], vid[fy + 1, fx + 1], vid[fy, fx + 1]], 1)
        mallas.append(("rel_%d_%s" % (i, nombre), Pm[usa], q))
        print("RELIEVE", nombre, "celdas", int(celdas.sum()), "z", round(float(Z[usa].min()), 2), round(float(Z[usa].max()), 2))
    py = np.minimum(np.arange(H) // PASO, GY - 2); pxx = np.minimum(np.arange(W) // PASO, GX - 2)
    return mallas, dueno[py][:, pxx], mapa


def sala_mallas():
    """Caja de la sala (paredes, suelo, techo) como quads; recibe el boceto proyectado o el fondo."""
    x0, x1, z0, z1, y1 = XL, XR, -ZB, -ZF, YT
    v = np.array([[x0, 0, z0], [x1, 0, z0], [x1, 0, z1], [x0, 0, z1], [x0, y1, z0], [x1, y1, z0], [x1, y1, z1],
                  [x0, y1, z1]], float)
    caras = np.array([[0, 1, 2, 3], [4, 7, 6, 5], [0, 4, 5, 1], [3, 2, 6, 7], [0, 3, 7, 4], [1, 5, 6, 2]])
    return [("obj_0_sala", v, caras)]


def principal():
    os.makedirs(SALIDA, exist_ok=True); os.makedirs(BOC, exist_ok=True)
    im = bpy.data.images.load(os.path.join(RAIZ, "referencias", "04-taller-sin-imprenta.webp"))
    w, h = im.size
    assert (w, h) == (W, H), (w, h)
    px4 = np.array(im.pixels[:], np.float32)
    out = bpy.data.images.new("boceto04", W, H, alpha=True); out.pixels[:] = px4
    out.filepath_raw = os.path.join(BOC, "04.png"); out.file_format = "PNG"; out.save()
    print("CAMARA", C, "fov", FOV, "shift", SHIFT)
    mallas, delante, mapa = construir()
    # profundidad de la sala a resolución completa (para saber qué ve el boceto de cada pared)
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    hb.guardar_profundidad(prof_sala(rayos(xs, ys)).astype(np.float32), os.path.join(BOC, "04_profundidad.png"))
    hb.guardar_rgb(np.stack([np.zeros((H, W), np.float32), delante / 255.0, np.zeros((H, W), np.float32)], -1)
                   .astype(np.float32), os.path.join(BOC, "04_ids.png"), no_color=True)
    px = px4.reshape(H, W, 4)[::-1, :, :3]
    hueco = hb.dilatar(delante > 0, 2)
    hb.guardar_rgb(hb.rellenar_fondo(px, hueco, mapa.trazo).astype(np.float32), os.path.join(BOC, "04_fondo.png"))
    # bombilla (centro del brillo del boceto) y anclaje de la cadena al techo, sobre el plano de la lámpara
    zl = PROFUNDIDAD["lampara"][1]
    bombilla = C + rayos(np.array(422.0), np.array(203.0)) * zl
    anclaje = C + rayos(np.array(422.0), np.array(40.0)) * zl
    bicho = suelo((890, 604))
    colisiones = []
    def caja(c, t):
        colisiones.append({"centro": [round(float(a), 3) for a in c], "tam": [round(float(a), 3) for a in t], "yaw": 0.0})
    m0, m1 = suelo((150, 692)), suelo((505, 606))
    caja(((m0[0] + m1[0]) / 2, 0.45, (m0[2] + m1[2]) / 2 - 0.3), (abs(m1[0] - m0[0]) + 0.3, 0.9, abs(m1[2] - m0[2]) + 0.8))
    t0 = suelo((428, 690)); caja((t0[0], 0.35, t0[2] - 0.2), (0.45, 0.7, 0.45))
    a0 = suelo((958, 618)); caja((a0[0], 1.0, a0[2] - 0.25), (0.7, 2.0, 0.6))
    guia = {"camara_boceto": cam.a_dict(C + ADELANTE),
            "boceto": {"ancho": W, "alto": H, "focal": F, "cx": CX, "cy": CY, "profundidad_max": 12.0},
            "colisiones": colisiones, "inicio": [0.0, 0.0, 0.0], "altura_ojos_boceto": ALTO_OJO,
            "sala": {"x0": XL, "x1": XR, "z0": -ZB, "z1": -ZF, "alto": YT},
            "lampara": {"bombilla": [round(float(a), 3) for a in bombilla], "anclaje": [round(float(a), 3) for a in anclaje],
                        "px": [422, 203]},
            "bicho": {"pos": [round(float(a), 3) for a in bicho]},
            "mujer": {"pos": [0.0, 0.0, -4.0]}, "silla": {"pos": [round(float(t0[0]), 3), 0.0, round(float(t0[2]), 3)]},
            "lineas": []}
    json.dump(guia, open(os.path.join(SALIDA, "guia.json"), "w", encoding="utf-8"), indent=1)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for nombre, v, caras in sala_mallas() + mallas:
        hb.malla_blender(nombre, v, caras)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "fuente_blender", "taller_boceto.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, "volumenes.glb"), export_format="GLB",
                              export_normals=False, export_materials="NONE")
    print("LISTO")


if __name__ == "__main__":
    principal()
