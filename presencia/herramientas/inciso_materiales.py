# -*- coding: utf-8 -*-
"""Recetas de materiales envejecidos de Inciso. Todas las texturas se hornean a imagen.

Base: texturas CC0 de Poly Haven (ver fuentes/texturas/polyhaven/MANIFIESTO.md)
procesadas con numpy: oscurecido, desaturado, grasa, humedad, oxido, manchas.
Materiales sin fuente fotografica (papel, paginas, quitina, capullo, laton...) se
generan proceduralmente aqui mismo.
"""
import math
import os

import numpy as np

import inciso_util as U

_CACHE = {}


def _desat(a, k):
    g = U.gris(a)[..., None]
    return a * (1 - k) + g * k


def _set(nombre, f):
    """Genera (o reutiliza si ya existen en disco) un juego de texturas."""
    rutas = [os.path.join(U.TEX_OUT, nombre + s) for s in ("_albedo.jpg", "_orm.jpg", "_normal.jpg")]
    if all(os.path.exists(r) for r in rutas) and not os.environ.get("INCISO_REHORNEAR"):
        import bpy
        imgs = {}
        for k, r in zip(("albedo", "orm", "normal"), rutas):
            im = bpy.data.images.load(r, check_existing=True)
            if k != "albedo":
                im.colorspace_settings.name = 'Non-Color'
            imgs[k] = im
        return imgs
    albedo, rough, metal, ao, normal = f()
    return U.guardar_set(nombre, albedo, rough, metal, ao, normal)


# ---------------------------------------------------------------------------

def _suelo():
    n = 2048
    d = U.cargar("large_grey_tiles/large_grey_tiles_diff_2k.jpg", 1024)
    r = U.gris(U.cargar("large_grey_tiles/large_grey_tiles_rough_2k.jpg", 1024))
    o = U.gris(U.cargar("large_grey_tiles/large_grey_tiles_ao_2k.jpg", 1024))
    nm = U.cargar("large_grey_tiles/large_grey_tiles_nor_gl_2k.jpg", 1024)
    # 2x2 baldosas fuente -> la textura cubre 3 m y la suciedad no se repite en 3 m
    d = U.remuestrear(d, n, n, 2, 2); r = U.remuestrear(r, n, n, 2, 2)
    o = U.remuestrear(o, n, n, 2, 2); nm = U.remuestrear(nm, n, n, 2, 2)
    g1 = U.ruido(n, 2.4, 11); g2 = U.ruido(n, 1.6, 12); charco = U.ruido(n, 2.8, 13)
    a = _desat(d, 0.55) * 0.30 * np.array([1.0, 0.86, 0.68])
    a *= (0.55 + 0.75 * g1)[..., None]
    a *= (0.85 + 0.3 * g2)[..., None]
    a *= (0.35 + 0.65 * o ** 1.5)[..., None]          # juntas negras de mugre
    wet = U.smoothstep(0.52, 0.66, charco)
    a = U.mezclar(a, a * 0.55, wet)
    rough = np.clip(r * 0.55 + 0.28, 0, 1)
    rough = rough * (1 - wet) + 0.08 * wet
    rough = np.clip(rough + (1 - o) * 0.25, 0, 1)
    return a, rough, None, o, nm


def _pared():
    n = 2048
    d = U.cargar("rough_plaster_brick/rough_plaster_brick_diff_2k.jpg", 1024)
    r = U.gris(U.cargar("rough_plaster_brick/rough_plaster_brick_rough_2k.jpg", 1024))
    o = U.gris(U.cargar("rough_plaster_brick/rough_plaster_brick_ao_2k.jpg", 1024))
    nm = U.cargar("rough_plaster_brick/rough_plaster_brick_nor_gl_2k.jpg", 1024)
    # u: 4 m (2 repeticiones), v: 3 m de altura (1.5 repeticiones, sin repetir en vertical)
    d = U.remuestrear(d, n, n, 1.5, 2); r = U.remuestrear(r, n, n, 1.5, 2)
    o = U.remuestrear(o, n, n, 1.5, 2); nm = U.remuestrear(nm, n, n, 1.5, 2)
    alto = (np.arange(n)[:, None] + 0.5) / n * 3.0          # metros desde el suelo
    alto = np.repeat(alto, n, 1)
    bord = U.ruido(n, 2.0, 21)
    humedad = 1 - U.smoothstep(0.15, 0.85, alto - 0.5 * (bord - 0.5))
    chorreo = U.ruido(n, 2.2, 22, aniso=(1.0, 0.08))          # vetas verticales
    chorreo = U.smoothstep(0.55, 0.85, chorreo) * U.smoothstep(0.4, 2.9, alto)
    moho = U.smoothstep(0.62, 0.8, U.ruido(n, 2.6, 23))
    a = _desat(d, 0.5) * 0.36 * np.array([0.95, 0.9, 0.8])
    a *= (0.7 + 0.5 * U.ruido(n, 1.8, 24))[..., None]
    a = U.mezclar(a, a * np.array([0.35, 0.33, 0.28]), humedad * 0.9)
    a = U.mezclar(a, a * 0.45, chorreo)
    a = U.mezclar(a, np.array([0.025, 0.03, 0.02]), moho * 0.7)
    a *= (0.6 + 0.4 * o)[..., None]
    rough = np.clip(r * 0.3 + 0.62, 0, 1)
    rough = rough * (1 - 0.55 * humedad) * (1 - 0.35 * chorreo)
    return a, rough, None, o, nm


def _madera(fuente, res, oscuro, semilla, grasa=0.6):
    sz = 2048 if res == "2k" else 1024
    d = U.cargar(f"{fuente}/{fuente}_diff_{res}.jpg", sz)
    r = U.gris(U.cargar(f"{fuente}/{fuente}_rough_{res}.jpg", sz))
    o = U.gris(U.cargar(f"{fuente}/{fuente}_ao_{res}.jpg", sz))
    nm = U.cargar(f"{fuente}/{fuente}_nor_gl_{res}.jpg", sz)
    n = d.shape[0]
    a = _desat(d, 0.35) * oscuro * np.array([1.0, 0.88, 0.75])
    g = U.ruido(n, 2.2, semilla)
    a *= (0.6 + 0.6 * g)[..., None]
    mancha = U.smoothstep(0.6, 0.75, U.ruido(n, 2.5, semilla + 1)) * grasa
    a = U.mezclar(a, a * 0.35, mancha)
    a *= (0.55 + 0.45 * o)[..., None]
    rough = np.clip(r * 0.35 + 0.55, 0, 1) * (1 - 0.55 * mancha)
    return a, rough, None, o, nm


def _hierro():
    d = U.cargar("rusty_metal_02/rusty_metal_02_diff_1k.jpg")
    r = U.gris(U.cargar("rusty_metal_02/rusty_metal_02_rough_1k.jpg"))
    o = U.gris(U.cargar("rusty_metal_02/rusty_metal_02_ao_1k.jpg"))
    nm = U.cargar("rusty_metal_02/rusty_metal_02_nor_gl_1k.jpg")
    c = U.cargar("rust_coarse_01/rust_coarse_01_diff_1k.jpg")
    n = d.shape[0]
    sat = d.max(-1) - d.min(-1)
    oxido = U.suavizar(U.smoothstep(0.1, 0.5, sat), 10) * 0.7
    oxido = np.clip(oxido + U.smoothstep(0.55, 0.85, U.ruido(n, 2.3, 31)) * 0.35, 0, 1)
    base = np.array([0.075, 0.06, 0.045]) * (0.6 + 0.7 * U.ruido(n, 1.5, 32))[..., None]
    rust = _desat(c, 0.35) * 0.28 * np.array([0.85, 0.66, 0.5])
    a = U.mezclar(base, rust, oxido)
    grasa = U.smoothstep(0.5, 0.8, U.ruido(n, 2.0, 33))
    a = U.mezclar(a, a * 0.6, grasa * 0.6)
    metal = np.clip(0.9 * (1 - oxido) - 0.1, 0, 1)
    rough = np.clip(0.38 + 0.5 * oxido + 0.15 * (r - 0.5), 0, 1) * (1 - 0.5 * grasa)
    return a, rough, metal, o, nm


def _oxido_tubo():
    d = U.cargar("rust_coarse_01/rust_coarse_01_diff_1k.jpg")
    r = U.gris(U.cargar("rust_coarse_01/rust_coarse_01_rough_1k.jpg"))
    o = U.gris(U.cargar("rust_coarse_01/rust_coarse_01_ao_1k.jpg"))
    nm = U.cargar("rust_coarse_01/rust_coarse_01_nor_gl_1k.jpg")
    n = d.shape[0]
    a = _desat(d, 0.25) * 0.42
    oscuro = U.ruido(n, 2.0, 41)
    a *= (0.45 + 0.8 * oscuro)[..., None]
    mojado = U.smoothstep(0.55, 0.85, U.ruido(n, 2.2, 42, aniso=(0.1, 1.0)))
    a = U.mezclar(a, a * 0.5, mojado)
    metal = np.clip(0.55 - 0.5 * U.gris(d) * 2, 0, 0.6)
    rough = np.clip(r * 0.6 + 0.3, 0, 1) * (1 - 0.6 * mojado)
    return a, rough, metal, o, nm


def _laton():
    n = 512
    g = U.ruido(n, 2.0, 51); g2 = U.ruido(n, 1.2, 52)
    lat = np.array([0.42, 0.3, 0.12]); patina = np.array([0.08, 0.07, 0.045])
    t = U.smoothstep(0.35, 0.7, g)
    a = U.mezclar(np.broadcast_to(lat, (n, n, 3)), np.broadcast_to(patina, (n, n, 3)), t)
    a *= (0.8 + 0.4 * g2)[..., None]
    rough = 0.3 + 0.45 * t
    metal = 0.95 - 0.5 * t
    h = g2 * 0.5 + g * 0.5
    return a, rough, metal, None, U.normal_desde_altura(h, 1.5)


def _rodillo():
    n = 512
    g = U.ruido(n, 2.0, 61); ray = U.ruido(n, 1.8, 62, aniso=(0.05, 1.0))
    a = np.broadcast_to(np.array([0.17, 0.03, 0.022]), (n, n, 3)).copy()
    a *= (0.55 + 0.7 * g)[..., None]
    sucio = U.smoothstep(0.5, 0.8, ray)
    a = U.mezclar(a, np.array([0.05, 0.03, 0.02]), sucio * 0.7)
    rough = 0.6 + 0.3 * sucio + 0.1 * g
    return a, rough, None, None, U.normal_desde_altura(g * 0.6 + ray * 0.4, 1.0)


def _papel(semilla=71, n=1024, base=(0.46, 0.40, 0.29)):
    g = U.ruido(n, 1.6, semilla); g2 = U.ruido(n, 2.4, semilla + 1)
    a = np.broadcast_to(np.array(base), (n, n, 3)).copy()
    a *= (0.75 + 0.35 * g)[..., None]
    manchas = U.smoothstep(0.62, 0.8, g2)
    a = U.mezclar(a, a * np.array([0.72, 0.64, 0.52]), manchas * 0.8)
    fox = U.smoothstep(0.86, 0.9, U.ruido(n, 0.6, semilla + 2))
    a = U.mezclar(a, np.array([0.3, 0.18, 0.08]), fox * 0.6)
    fibra = U.ruido(n, 0.9, semilla + 3)
    rough = 0.7 + 0.2 * fibra - 0.35 * manchas
    return a, rough, None, None, U.normal_desde_altura(fibra * 0.3 + g2 * 0.7, 0.8)


def _dibujar_pagina():
    """Doble pagina: texto manuscrito ilegible (trazos) + estudio anatomico y roseta."""
    H, W = 1024, 2048
    rng = np.random.default_rng(81)
    a, rough, _, _, nm = _papel(81, 2048, (0.62, 0.55, 0.40))
    a = a[:H, :W].copy(); rough = rough[:H, :W].copy(); nm = nm[:H, :W].copy()
    tinta = np.zeros((H, W), np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def seg(x0, y0, x1, y1, gro, val=1.0):
        xa, xb = int(max(0, min(x0, x1) - gro - 2)), int(min(W, max(x0, x1) + gro + 2))
        ya, yb = int(max(0, min(y0, y1) - gro - 2)), int(min(H, max(y0, y1) + gro + 2))
        if xb <= xa or yb <= ya:
            return
        X = xx[ya:yb, xa:xb]; Y = yy[ya:yb, xa:xb]
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy + 1e-6
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
        d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy))
        m = np.clip(gro - d + 0.5, 0, 1) * val
        tinta[ya:yb, xa:xb] = np.maximum(tinta[ya:yb, xa:xb], m)

    def curva(pts, gro, val=1.0):
        for p, q in zip(pts[:-1], pts[1:]):
            seg(p[0], p[1], q[0], q[1], gro, val)

    def elipse(cx, cy, rx, ry, ang, gro, val=1.0, n=40):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(n + 1):
            t = 2 * math.pi * i / n
            x, y = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
        curva(pts, gro, val)

    # Renglones de "escritura" (trazos ondulados sin letras reales)
    for pag in (0, 1):
        x0 = 110 + pag * 1024; x1 = 940 + pag * 1024
        for fila in range(26):
            y = 930 - fila * 33
            if pag == 0 and 330 < y < 860:
                xs, xe = x0, x0 + 250
            elif pag == 1 and 380 < y < 820:
                xs, xe = x0, x0 + 230
            else:
                xs, xe = x0, x1
            x = xs + rng.uniform(0, 30)
            while x < xe - 30:
                L = rng.uniform(25, 90)
                pts = []
                for k in range(int(L / 5)):
                    pts.append((x + k * 5, y + 5 * math.sin(k * 1.9 + rng.uniform(0, 6)) + rng.normal(0, 1.2)))
                curva(pts, 5.0, rng.uniform(0.55, 0.8))
                x += L + rng.uniform(12, 22)
    # Estudio anatomico: cuerpo segmentado curvado con patas (pagina izquierda)
    cx, cy = 650, 600
    for i in range(11):
        t = i / 10
        px = cx - 220 + 440 * t
        py = cy + 120 * math.sin(t * math.pi * 1.2) - 40
        r = 46 * (1 - abs(t - 0.4)) + 12
        elipse(px, py, r * 0.55, r, 0.3 * math.cos(t * 4), 13.0, 1.0)
        for s in (-1, 1):
            ang = math.pi / 2 * s + rng.normal(0, 0.2)
            lx, ly = px + math.cos(ang) * 0, py + s * r
            kx, ky = lx + rng.uniform(-25, 25), ly + s * rng.uniform(30, 45)
            curva([(lx, ly), (kx, ky), (kx + rng.uniform(-20, 20), ky + s * 25)], 9.0, 1.0)
    # Roseta radial (pagina derecha)
    cx, cy = 1024 + 560, 600
    for k in range(8):
        a0 = k * math.pi / 4
        elipse(cx + 120 * math.cos(a0), cy + 120 * math.sin(a0), 125, 44, a0, 12.0, 1.0)
    elipse(cx, cy, 34, 34, 0, 13.0)
    # Manchas de tinta blanca/humedad
    hum = U.smoothstep(0.6, 0.8, U.ruido(2048, 2.6, 82))[:H, :W]
    tinta = tinta * (1 - 0.5 * hum)
    color_tinta = np.array([0.045, 0.03, 0.02])
    a = U.mezclar(a, np.broadcast_to(color_tinta, a.shape), tinta * 0.95)
    a = U.mezclar(a, a * np.array([0.55, 0.45, 0.3]), hum * 0.8)
    # oscurecer bordes de pagina y lomo
    u = (xx % 1024) / 1024.0; v = yy / H
    borde = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    a *= (0.45 + 0.55 * U.smoothstep(0.0, 0.12, borde))[..., None]
    lomo = np.abs(xx - 1024) / 1024.0
    a *= (0.5 + 0.5 * U.smoothstep(0.0, 0.08, lomo))[..., None]
    rough = rough * (1 - 0.6 * hum)
    return a, rough, None, None, nm


def _cuero():
    r = U.gris(U.cargar("leather_red_02/leather_red_02_rough_1k.jpg"))
    o = U.gris(U.cargar("leather_red_02/leather_red_02_ao_1k.jpg"))
    nm = U.cargar("leather_red_02/leather_red_02_nor_gl_1k.jpg")
    n = r.shape[0]
    g = U.ruido(n, 2.0, 91)
    a = np.broadcast_to(np.array([0.15, 0.085, 0.045]), (n, n, 3)).copy()
    a *= (0.5 + 0.8 * g)[..., None] * (0.6 + 0.4 * o)[..., None]
    gast = U.smoothstep(0.6, 0.85, U.ruido(n, 2.4, 92))
    a = U.mezclar(a, np.array([0.3, 0.2, 0.12]), gast * 0.5)
    rough = np.clip(r * 0.4 + 0.45, 0, 1) - 0.2 * gast
    return a, rough, None, o, nm


def _quitina():
    n = 512
    g = U.ruido(n, 2.6, 101); fino = U.ruido(n, 1.0, 102)
    a = np.broadcast_to(np.array([0.10, 0.07, 0.045]), (n, n, 3)).copy()
    a *= (0.6 + 0.8 * g)[..., None]
    vetas = U.smoothstep(0.5, 0.75, U.ruido(n, 2.0, 103, aniso=(1.0, 0.12)))
    a = U.mezclar(a, np.array([0.28, 0.19, 0.1]), vetas * 0.6)
    rough = 0.2 + 0.2 * fino
    return a, rough, None, None, U.normal_desde_altura(g * 0.5 + fino * 0.5, 2.5)


def _capullo():
    n = 1024
    fib = U.ruido(n, 1.4, 111, aniso=(0.06, 1.0))
    fib2 = U.ruido(n, 1.4, 112, aniso=(1.0, 0.3))
    g = U.ruido(n, 2.2, 113)
    a = np.broadcast_to(np.array([0.26, 0.24, 0.17]), (n, n, 3)).copy()
    a *= (0.7 + 0.4 * fib)[..., None]
    a = U.mezclar(a, np.array([0.25, 0.2, 0.12]), U.smoothstep(0.55, 0.85, g) * 0.6)
    rough = 0.18 + 0.3 * (1 - fib)
    return a, rough, None, None, U.normal_desde_altura(fib * 0.7 + fib2 * 0.3, 3.0)


def _plomo():
    n = 512
    g = U.ruido(n, 2.0, 121); f = U.ruido(n, 0.8, 122)
    a = np.broadcast_to(np.array([0.17, 0.165, 0.155]), (n, n, 3)).copy()
    a *= (0.6 + 0.7 * g)[..., None]
    sucio = U.smoothstep(0.5, 0.75, g)
    a = U.mezclar(a, np.array([0.03, 0.028, 0.025]), sucio * 0.7)
    return a, 0.35 + 0.35 * sucio + 0.1 * f, 0.85 - 0.4 * sucio, None, U.normal_desde_altura(f, 1.0)


def _ceramica():
    n = 512
    g = U.ruido(n, 2.0, 131); f = U.ruido(n, 0.9, 132)
    a = np.broadcast_to(np.array([0.16, 0.11, 0.08]), (n, n, 3)).copy()
    a *= (0.6 + 0.7 * g)[..., None]
    return a, 0.55 + 0.3 * f, None, None, U.normal_desde_altura(f * 0.5 + g * 0.5, 1.5)


def crear_materiales():
    if _CACHE:
        return _CACHE
    L = U.material_liso
    P = U.material_pbr
    M = _CACHE
    M["suelo"] = P("suelo_losa_humeda", _set("suelo", _suelo), 1.2)
    M["pared"] = P("pared_yeso_humedo", _set("pared", _pared), 1.0)
    M["techo"] = P("techo_madera", _set("techo", lambda: _madera("wood_table_large", "2k", 0.22, 141, 0.3)), 1.0)
    M["madera_banco"] = P("madera_banco", _set("madera_banco", lambda: _madera("wood_table_large", "2k", 0.5, 151, 0.8)), 1.0)
    M["madera_mueble"] = P("madera_mueble", _set("madera_mueble", lambda: _madera("wood_cabinet_worn_long", "1k", 0.5, 161, 0.5)), 1.0)
    M["hierro"] = P("hierro_oxidado", _set("hierro", _hierro), 1.0)
    M["tubo"] = P("tuberia_oxido", _set("tubo", _oxido_tubo), 1.2)
    M["laton"] = P("laton_patinado", _set("laton", _laton), 0.6)
    M["rodillo"] = P("rodillo_rojo", _set("rodillo", _rodillo), 0.6)
    M["papel"] = P("papel_viejo", _set("papel", _papel), 0.5)
    M["pagina"] = P("paginas_libro", _set("pagina", _dibujar_pagina), 0.4)
    M["cuero"] = P("cuero_libro", _set("cuero", _cuero), 1.0)
    M["quitina"] = P("quitina", _set("quitina", _quitina), 1.0)
    M["capullo"] = P("capullo_fibra", _set("capullo", _capullo), 1.0)
    M["plomo"] = P("tipos_plomo", _set("plomo", _plomo), 0.8)
    M["ceramica"] = P("mortero_ceramica", _set("ceramica", _ceramica), 0.8)
    M["tinta"] = L("tinta_blanca_humeda", (0.3, 0.29, 0.24), rough=0.05)
    M["tinta_seca"] = L("tinta_blanca_seca", (0.3, 0.28, 0.22), rough=0.4)
    M["vidrio"] = L("vidrio_sucio", (0.10, 0.085, 0.06), rough=0.12, alpha=0.55)
    M["liquido"] = L("liquido_oscuro", (0.07, 0.02, 0.012), rough=0.08)
    M["liquido_ambar"] = L("liquido_ambar", (0.22, 0.09, 0.02), rough=0.08)
    M["corcho"] = L("corcho", (0.25, 0.17, 0.1), rough=0.9)
    M["cuerda"] = L("cuerda", (0.22, 0.18, 0.13), rough=0.95)
    M["bombilla"] = L("bombilla_apagada", (0.35, 0.3, 0.22), rough=0.2,
                      emision=((1.0, 0.6, 0.25), 0.015))
    M["membrana"] = L("membrana_capullo", (0.16, 0.14, 0.1), rough=0.1, alpha=0.3)
    M["negro"] = L("hueco_negro", (0.004, 0.004, 0.004), rough=0.9)
    M["carne"] = L("interior_humedo", (0.12, 0.07, 0.05), rough=0.15)
    return M
