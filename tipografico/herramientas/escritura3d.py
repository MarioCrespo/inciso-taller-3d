"""Biblioteca de geometría de ESCRITURA para Blender: convierte formas (tubos, cajas, superficies,
sólidos de revolución, mechones) en LÍNEAS DE ESCRITURA (polilíneas con normal por punto) que Godot
recorre colocando palabras manuscritas.

Todo se expresa en coordenadas Godot (x, y arriba, z hacia el espectador), metros. Las vistas de
Blender convierten con (x, -z, y).

Formato de cada línea en la guía JSON:
  {"g": grupo semántico (lexicon), "rg": grupo de render (material/animación), "a": alto de palabra (m),
   "h": probabilidad de hueco, "p": [[x,y,z]...], "n": [[nx,ny,nz]...], "t": [tinta 0..1 por punto],
   "v": [volatilidad 0..1 por punto]}
"""
import json, math, os, random
from mathutils import Vector, Matrix

PASO = 0.02
LINEAS = []
SOMBRAS = []          # cajas que solo proyectan sombra (marcos de ventana nítidos)
rng = random.Random(1913)


def reiniciar(semilla=1913):
    LINEAS.clear(); SOMBRAS.clear()
    rng.seed(semilla)


def V(p):
    return Vector((float(p[0]), float(p[1]), float(p[2])))


# ------------------------------------------------------------------ curvas
def catmull(ctrl, paso=PASO / 2):
    P = [V(p) for p in ctrl]
    if len(P) == 2:
        n = max(2, int((P[1] - P[0]).length / (paso / 4)) + 1)
        denso = [P[0].lerp(P[1], t / (n - 1)) for t in range(n)]
    else:
        ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
        denso = []
        for i in range(1, len(ext) - 2):
            p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
            m = max(4, int((p2 - p1).length / (paso / 4)))
            for k in range(m):
                t = k / m
                t2, t3 = t * t, t * t * t
                denso.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
        denso.append(P[-1])
    return remuestrear(denso, paso)


def remuestrear(pts, paso=PASO, *extras):
    """Remuestrea la polilínea (y listas paralelas de Vector/float) a longitud de arco constante."""
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + (b - a).length)
    total = L[-1]
    if total < 1e-6:
        return ([pts[0]],) + tuple([e[0]] for e in extras) if extras else [pts[0]]
    n = max(2, int(round(total / paso)) + 1)
    out = [[] for _ in range(1 + len(extras))]
    j = 0
    for k in range(n):
        s = total * k / (n - 1)
        while j < len(L) - 2 and L[j + 1] < s:
            j += 1
        f = (s - L[j]) / max(L[j + 1] - L[j], 1e-9)
        for i, lst in enumerate((pts,) + extras):
            a, b = lst[j], lst[j + 1]
            out[i].append(a + (b - a) * f if not isinstance(a, Vector) else a.lerp(b, f))
    return tuple(out) if extras else out[0]


def marcos(P):
    n = len(P)
    T = [(P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized() for i in range(n)]
    ref = Vector((0, 1, 0)) if abs(T[0].dot(Vector((0, 1, 0)))) < 0.9 else Vector((1, 0, 0))
    N = [(ref - T[0] * ref.dot(T[0])).normalized()]
    for i in range(1, n):
        nn = N[-1] - T[i] * N[-1].dot(T[i])
        N.append(nn.normalized())
    B = [t.cross(nn) for t, nn in zip(T, N)]
    return T, N, B


# ------------------------------------------------------------------ salida
def linea(pts, normales, g, rg, alto, tinta=0.9, vol=0.05, hueco=0.12, tintas=None, vols=None, minimo=0.06):
    if len(pts) < 2:
        return
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    if L < max(minimo, alto * 1.2):
        return
    tt = tintas if tintas is not None else [tinta] * len(pts)
    vv = vols if vols is not None else [vol] * len(pts)
    LINEAS.append({"g": g, "rg": rg, "a": round(alto, 4), "h": round(hueco, 3),
                   "p": [[round(c, 4) for c in p] for p in pts],
                   "n": [[round(c, 3) for c in n.normalized()] for n in normales],
                   "t": [round(max(0.0, min(1.0, x)), 3) for x in tt],
                   "v": [round(max(0.0, min(1.0, x)), 3) for x in vv]})


def escribir_guia(ruta, extra=None):
    d = {"version": 2, "unidades": "metros", "sistema": "godot (x, y arriba, z hacia el frente)",
         "paso": PASO, "lineas": LINEAS, "sombras": SOMBRAS}
    if extra:
        d.update(extra)
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    n_pts = sum(len(l["p"]) for l in LINEAS)
    largo = sum(len(l["p"]) - 1 for l in LINEAS) * PASO
    print("GUIA %s lineas=%d puntos=%d longitud~%.0f m" % (os.path.basename(ruta), len(LINEAS), n_pts, largo))


# ------------------------------------------------------------------ primitivas
def tubo(ctrl, r0, r1=None, g="silla", rg="sala", alto=0.04, k=None, libres=(False, False), tinta=0.9,
         capas=True, giro=4.0, vol=0.05, hueco=0.12, deshacer=0.15, M=None):
    """Pieza tubular escrita con k líneas helicoidales (como las patas de la silla)."""
    r1 = r0 if r1 is None else r1
    ctrl = [M @ V(p) for p in ctrl] if M is not None else ctrl
    C = catmull(ctrl)
    if len(C) < 2:
        return
    T, N, B = marcos(C)
    S = [0.0]
    for a, b in zip(C, C[1:]):
        S.append(S[-1] + (b - a).length)
    Ltot = S[-1]
    rm = (r0 + r1) / 2
    if k is None:
        k = max(2, min(16, int(round(2 * math.pi * rm / (alto * 0.42)))))
    lista_capas = [(0.0, hueco, 0.0, 1.0)]
    if capas and rm > 0.008:
        lista_capas.append((0.55, hueco + 0.25, 0.16, 0.8))
    for desp, hu, vextra, tmul in lista_capas:
        for j in range(k):
            th0 = 2 * math.pi * (j + rng.uniform(-0.3, 0.3)) / k + (math.pi / k if desp else 0)
            gr = rng.uniform(-giro, giro)
            pts, nor, ti, vo = [], [], [], []
            for i, c in enumerate(C):
                s = S[i]
                r = r0 + (r1 - r0) * s / max(Ltot, 1e-6)
                th = th0 + gr * s
                rad = N[i] * math.cos(th) + B[i] * math.sin(th)
                e = 0.0
                if libres[0]:
                    e = max(e, 1 - min(1, s / max(deshacer, 1e-3)))
                if libres[1]:
                    e = max(e, 1 - min(1, (Ltot - s) / max(deshacer, 1e-3)))
                pts.append(c + rad * r * (1 + desp))
                nor.append(rad)
                ti.append(tinta * tmul * (1 - 0.5 * e))
                vo.append(vol + vextra + e * 0.55)
            linea(pts, nor, g, rg, alto, hueco=hu, tintas=ti, vols=vo)


def superficie(P, u0, u1, v0, v1, esp, g, rg, alto, familia="u", tinta=0.85, vol=0.05, hueco=0.12,
               fn_tinta=None, fn_vol=None, sesgo=0.0, du=None):
    """Líneas de escritura sobre la superficie paramétrica P(u, v) -> Vector.
    familia 'u': líneas a lo largo de u (v constante), separadas ~esp metros en v."""
    def d_dv(u, v):
        return (P(u, v + 1e-3) - P(u, v - 1e-3)) / 2e-3
    def d_du(u, v):
        return (P(u + 1e-3, v) - P(u - 1e-3, v)) / 2e-3
    a0, a1, b0, b1 = (u0, u1, v0, v1) if familia == "u" else (v0, v1, u0, u1)
    PP = (lambda a, b: P(a, b)) if familia == "u" else (lambda a, b: P(b, a))
    # separación: se mide la longitud media en la dirección transversal
    largo_b = sum((PP((a0 + a1) / 2, b0 + (b1 - b0) * (i + 1) / 20) - PP((a0 + a1) / 2, b0 + (b1 - b0) * i / 20)).length for i in range(20))
    nl = max(1, int(largo_b / esp))
    largo_a = sum((PP(a0 + (a1 - a0) * (i + 1) / 40, (b0 + b1) / 2) - PP(a0 + (a1 - a0) * i / 40, (b0 + b1) / 2)).length for i in range(40))
    na = max(3, int(largo_a / (PASO / 2)))
    for li in range(nl):
        b = b0 + (b1 - b0) * (li + 0.5 + rng.uniform(-0.2, 0.2)) / nl
        pts, nor, ti, vo = [], [], [], []
        for i in range(na + 1):
            a = a0 + (a1 - a0) * i / na
            bb = b + sesgo * (a - a0)
            u, v = (a, bb) if familia == "u" else (bb, a)
            p = P(u, v)
            n = d_du(u, v).cross(d_dv(u, v))
            if n.length < 1e-9:
                n = Vector((0, 1, 0))
            pts.append(p); nor.append(n.normalized())
            ti.append(tinta * (fn_tinta(u, v) if fn_tinta else 1.0))
            vo.append(vol + (fn_vol(u, v) if fn_vol else 0.0))
        pts, nor, ti, vo = remuestrear(pts, PASO, nor, ti, vo)
        linea(pts, nor, g, rg, alto, hueco=hueco, tintas=ti, vols=vo)


def caja(c, tam, g, rg, alto=0.035, yaw=0.0, caras=("x+", "x-", "y+", "y-", "z+", "z-"), esp=None,
         aristas=True, tinta=0.85, r_arista=0.006, M=None, hueco=0.14, sombra=False):
    """Caja escrita: líneas paralelas al lado largo de cada cara y aristas trazadas con más tinta."""
    esp = esp or alto * 0.75
    R = Matrix.Rotation(yaw, 4, "Y")
    T = Matrix.Translation(V(c)) @ R
    if M is not None:
        T = M @ T
    h = Vector(tam) / 2
    def W(x, y, z):
        return T @ Vector((x, y, z))
    rot3 = T.to_3x3().normalized()
    ejes = {"x": 0, "y": 1, "z": 2}
    for cara in caras:
        e, s = ejes[cara[0]], (1 if cara[1] == "+" else -1)
        otros = [i for i in range(3) if i != e]
        a_i, b_i = (otros if tam[otros[0]] >= tam[otros[1]] else otros[::-1])
        nloc = Vector((0, 0, 0)); nloc[e] = s
        n = (rot3 @ nloc).normalized()
        def P(u, v, e=e, s=s, a_i=a_i, b_i=b_i):
            q = [0.0, 0.0, 0.0]
            q[e] = s * (h[e] + 0.002); q[a_i] = u; q[b_i] = v
            return W(*q)
        superficie(P, -h[a_i] + 0.01, h[a_i] - 0.01, -h[b_i] + 0.01, h[b_i] - 0.01, esp, g, rg, alto, tinta=tinta, hueco=hueco)
    if aristas:
        for e in range(3):
            o = [i for i in range(3) if i != e]
            for sa in (-1, 1):
                for sb in (-1, 1):
                    a = [0.0, 0.0, 0.0]; b = [0.0, 0.0, 0.0]
                    a[e] = -h[e]; b[e] = h[e]
                    a[o[0]] = b[o[0]] = sa * h[o[0]]
                    a[o[1]] = b[o[1]] = sb * h[o[1]]
                    tubo([W(*a), W(*b)], r_arista, g=g, rg=rg, alto=alto * 0.85, k=2, tinta=min(1, tinta + 0.1),
                         capas=False, giro=1.0, hueco=0.08)
    if sombra:
        SOMBRAS.append({"centro": list(T @ Vector((0, 0, 0))), "tam": list(tam), "basis": [list(T.to_3x3().col[i]) for i in range(3)]})


def revolucion(perfil, M, g, rg, alto, esp_anillos, meridianos=0, pliegues=None, tinta=0.85, vol=0.05,
               hueco=0.12, fn_tinta=None, fn_vol=None, theta=(0.0, 2 * math.pi), y_rango=None):
    """Sólido de revolución (sección elíptica) dado por perfil [(y, rx, rz)] en coordenadas locales de M.
    pliegues(theta, y) -> factor radial. Anillos horizontales + meridianos opcionales."""
    ys = [p[0] for p in perfil]
    def interp(y):
        y = max(ys[0], min(ys[-1], y))
        for i in range(len(perfil) - 1):
            if perfil[i + 1][0] >= y:
                f = (y - perfil[i][0]) / max(perfil[i + 1][0] - perfil[i][0], 1e-9)
                f = f * f * (3 - 2 * f)
                return (perfil[i][1] + (perfil[i + 1][1] - perfil[i][1]) * f, perfil[i][2] + (perfil[i + 1][2] - perfil[i][2]) * f)
        return perfil[-1][1], perfil[-1][2]
    def P(th, y):
        rx, rz = interp(y)
        k = pliegues(th, y) if pliegues else 1.0
        return M @ Vector((math.sin(th) * rx * k, y, math.cos(th) * rz * k))
    y0, y1 = y_rango or (ys[0], ys[-1])
    superficie(P, theta[0], theta[1], y0, y1, esp_anillos, g, rg, alto, familia="u", tinta=tinta, vol=vol, hueco=hueco,
               fn_tinta=fn_tinta, fn_vol=fn_vol)
    if meridianos:
        largo = 2 * math.pi * sum(interp((y0 + y1) / 2)) / 2
        superficie(P, theta[0], theta[1], y0, y1, largo / meridianos, g, rg, alto, familia="v", tinta=tinta * 0.9,
                   vol=vol, hueco=hueco, fn_tinta=fn_tinta, fn_vol=fn_vol)
    return P


def elipsoide(M, rx, ry, rz, g, rg, alto, esp, tinta=0.85, fn_tinta=None, fn_vol=None, hueco=0.12, meridianos=0):
    perfil = []
    for i in range(25):
        a = -math.pi / 2 + math.pi * i / 24
        perfil.append((ry * math.sin(a), max(1e-3, rx * math.cos(a)), max(1e-3, rz * math.cos(a))))
    return revolucion(perfil, M, g, rg, alto, esp, meridianos=meridianos, tinta=tinta, fn_tinta=fn_tinta, fn_vol=fn_vol,
                      hueco=hueco, y_rango=(-ry * 0.96, ry * 0.96))


# ------------------------------------------------------------------ vistas en Blender
def a_blender(p):
    return Vector((p[0], -p[2], p[1]))


def objetos_blender(nombre_coleccion, grosor=0.0025):
    import bpy
    col = bpy.data.collections.new(nombre_coleccion)
    bpy.context.scene.collection.children.link(col)
    por_rg = {}
    for l in LINEAS:
        por_rg.setdefault(l["rg"], []).append(l)
    for rg, ls in por_rg.items():
        cu = bpy.data.curves.new("lineas_" + rg, "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = grosor
        cu.bevel_resolution = 0
        for l in ls:
            sp = cu.splines.new("POLY")
            sp.points.add(len(l["p"]) - 1)
            for i, p in enumerate(l["p"]):
                q = a_blender(p)
                sp.points[i].co = (q.x, q.y, q.z, 1.0)
        ob = bpy.data.objects.new("escritura_" + rg, cu)
        col.objects.link(ob)
    return col
