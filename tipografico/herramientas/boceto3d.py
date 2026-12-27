"""Del boceto a la escena 3D: cámara calibrada del boceto, proyección de píxeles a 3D y tinta tomada del dibujo.

- CamaraBoceto: modelo pinhole con la misma convención que Godot (Y arriba, la cámara mira a -Z local; FOV
  vertical; desplazamiento de lente vertical opcional). proyectar(p) -> (u, v, profundidad) en píxeles del boceto;
  rayo(u, v) -> origen y dirección; sobre_plano(u, v, punto, normal) -> punto 3D donde el rayo corta un plano.
- MapaBoceto: los trazos del boceto (oscuridad respecto al papel local), difuminados lo justo para tolerar el
  grano de las letras.
- entintar_desde_boceto(lineas, cam, mapa): para cada punto de cada línea de escritura visible desde la cámara
  del boceto (de frente y no tapado: búfer de profundidad de todos los puntos), la tinta pasa a ser la del dibujo
  en ese píxel; donde el boceto es papel, la palabra desaparece. Desde el punto de vista del boceto la escena
  reproduce su reparto de tinta; desde cualquier otro, sigue siendo 3D.
Requiere numpy y bpy (para leer el PNG); se ejecuta dentro de Blender.
"""
import math
import numpy as np


class CamaraBoceto:
    def __init__(self, pos, mirar, fov_v, ancho, alto, shift_y=0.0, roll=0.0):
        self.pos = np.array(pos, dtype=np.float64)
        f = np.array(mirar, dtype=np.float64) - self.pos
        f /= np.linalg.norm(f)
        arriba = np.array([0.0, 1.0, 0.0])
        x = np.cross(f, arriba); x /= np.linalg.norm(x)
        y = np.cross(x, f)
        if roll:
            c, s = math.cos(roll), math.sin(roll)
            x, y = x * c + y * s, -x * s + y * c
        self.R = np.stack([x, y, -f])            # filas: ejes de la cámara (x derecha, y arriba, z hacia atrás)
        self.W, self.H = ancho, alto
        self.focal = (alto / 2.0) / math.tan(math.radians(fov_v) / 2.0)
        self.cx = ancho / 2.0
        self.cy = alto / 2.0 + shift_y * alto      # Godot: frustum_offset.y = shift_y * alto del frustum

    def proyectar(self, P):
        """P: (n, 3) -> u, v (píxeles, v hacia abajo), profundidad (m, >0 delante)."""
        Q = (np.asarray(P, dtype=np.float64) - self.pos) @ self.R.T
        z = -Q[:, 2]
        zz = np.where(np.abs(z) < 1e-6, 1e-6, z)
        u = self.cx + self.focal * Q[:, 0] / zz
        v = self.cy - self.focal * Q[:, 1] / zz
        return u, v, z

    def rayo(self, u, v):
        d = np.array([(u - self.cx) / self.focal, -(v - self.cy) / self.focal, -1.0])
        d = self.R.T @ d
        return self.pos.copy(), d / np.linalg.norm(d)

    def sobre_plano(self, u, v, punto, normal):
        o, d = self.rayo(u, v)
        n = np.asarray(normal, dtype=np.float64); p0 = np.asarray(punto, dtype=np.float64)
        t = np.dot(p0 - o, n) / np.dot(d, n)
        return o + d * t

    def a_dict(self, mirar):
        return {"pos": [round(float(c), 4) for c in self.pos], "mirar": [round(float(c), 4) for c in mirar],
                "fov": round(math.degrees(2 * math.atan((self.H / 2.0) / self.focal)), 3),
                "shift_y": round((self.cy - self.H / 2.0) / self.H, 4)}


def _difuminar(m, r):
    k = np.exp(-0.5 * (np.arange(-2 * r, 2 * r + 1) / r) ** 2); k /= k.sum()
    m = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, m)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, m)


class MapaBoceto:
    def __init__(self, ruta_png, radio=1.5):
        import bpy
        im = bpy.data.images.load(ruta_png)
        w, h = im.size
        px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1, :, :3]
        lum = px @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
        fondo = np.maximum(_difuminar(lum, 9), lum)
        tr = np.clip((fondo - lum) / np.maximum(fondo * 0.45, 1e-3), 0, 1)
        self.trazo = _difuminar(tr, radio) if radio > 0 else tr
        self.lum = lum
        self.W, self.H = w, h

    def muestra(self, u, v):
        x = np.clip(np.round(u).astype(int), 0, self.W - 1)
        y = np.clip(np.round(v).astype(int), 0, self.H - 1)
        dentro = (u >= 0) & (u < self.W) & (v >= 0) & (v < self.H)
        return np.where(dentro, self.trazo[y, x], np.nan)


def entintar_desde_boceto(lineas, cam, mapa, ganancia=2.2, celda=2, tolerancia=0.06, sin_tinta_bajo=0.04,
                          grupos_excluidos=("trazo",), mezcla=1.0):
    """Modifica 't' de cada punto visible. Devuelve estadísticas."""
    todos, idx = [], []
    for li, l in enumerate(lineas):
        if l["g"] in grupos_excluidos:
            continue
        for pi, p in enumerate(l["p"]):
            todos.append(p); idx.append((li, pi))
    if not todos:
        return {}
    P = np.array(todos, dtype=np.float64)
    N = np.array([lineas[li]["n"][pi] for li, pi in idx], dtype=np.float64)
    u, v, z = cam.proyectar(P)
    delante = z > 0.05
    # búfer de profundidad por celdas
    cw, ch = int(math.ceil(cam.W / celda)), int(math.ceil(cam.H / celda))
    cu = np.clip((u / celda).astype(int), 0, cw - 1); cv = np.clip((v / celda).astype(int), 0, ch - 1)
    enmarco = delante & (u >= 0) & (u < cam.W) & (v >= 0) & (v < cam.H)
    prof = np.full((ch, cw), np.inf)
    np.minimum.at(prof, (cv[enmarco], cu[enmarco]), z[enmarco])
    # dilata el mínimo 1 celda (las superficies de palabras son discontinuas)
    p2 = prof.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            p2 = np.minimum(p2, np.roll(np.roll(prof, dy, 0), dx, 1))
    visible = enmarco & (z <= p2[cv, cu] + tolerancia + 0.02 * z)
    # orientación: hacia la cámara
    hacia = cam.pos[None, :] - P
    hacia /= np.linalg.norm(hacia, axis=1, keepdims=True)
    de_frente = np.abs((N * hacia).sum(axis=1)) > 0.08
    usar = visible & de_frente
    s = mapa.muestra(u, v)
    n_usados = 0; n_borrados = 0
    for k in np.nonzero(usar)[0]:
        li, pi = idx[k]
        val = s[k]
        if np.isnan(val):
            continue
        t_nuevo = float(np.clip(val * ganancia, 0.0, 1.0))
        if t_nuevo < sin_tinta_bajo:
            t_nuevo = 0.0; n_borrados += 1
        t0 = lineas[li]["t"][pi]
        lineas[li]["t"][pi] = round(t0 * (1 - mezcla) + t_nuevo * mezcla, 3)
        n_usados += 1
    return {"puntos": len(todos), "visibles": int(visible.sum()), "entintados": n_usados, "borrados": n_borrados}


def tinta_media_en(mapa, poligono_px):
    """Tinta media del boceto dentro de un rectángulo [x0, y0, x1, y1] (para calibrar ganancias)."""
    x0, y0, x1, y1 = [int(c) for c in poligono_px]
    return float(mapa.trazo[y0:y1, x0:x1].mean())
