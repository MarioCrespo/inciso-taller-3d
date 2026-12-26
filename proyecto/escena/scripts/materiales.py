"""Materiales procedimentales envejecidos (Cycles). Paleta muestreada del canon:
madera ámbar-marrón, hierro oxidado, latón, papel amarillento, azul petróleo en sombra."""
import bpy


def _nuevo(nombre):
    m = bpy.data.materials.get(nombre)
    if m:
        return m, None
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return m, (nt, bsdf)


def _ramp(nt, fac, colores, pos=None):
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    pos = pos or [i / (len(colores) - 1) for i in range(len(colores))]
    el[0].position, el[0].color = pos[0], (*colores[0], 1)
    el[1].position, el[1].color = pos[-1], (*colores[-1], 1)
    for p, c in zip(pos[1:-1], colores[1:-1]):
        e = el.new(p); e.color = (*c, 1)
    nt.links.new(fac, r.inputs[0])
    return r


def _noise(nt, escala, detalle=8, rugos=0.6, vec=None):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = escala
    n.inputs["Detail"].default_value = detalle
    n.inputs["Roughness"].default_value = rugos
    if vec is not None:
        nt.links.new(vec, n.inputs["Vector"])
    return n


def _bump(nt, bsdf, h, fuerza=0.3, dist=0.002):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = fuerza
    b.inputs["Distance"].default_value = dist
    nt.links.new(h, b.inputs["Height"])
    nt.links.new(b.outputs[0], bsdf.inputs["Normal"])


def _coords(nt, escala=(1, 1, 1)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = escala
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs[0]


def madera(nombre="madera", oscura=0.0, escala_vetas=(1, 1, 18)):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    vec = _coords(nt, escala_vetas)
    w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = 'BANDS'; w.bands_direction = 'Z'
    w.inputs["Scale"].default_value = 2.5; w.inputs["Distortion"].default_value = 6
    w.inputs["Detail"].default_value = 6
    nt.links.new(vec, w.inputs["Vector"])
    n = _noise(nt, 40)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'FLOAT'; mix.inputs[0].default_value = 0.35
    nt.links.new(w.outputs["Fac"], mix.inputs[2]); nt.links.new(n.outputs["Fac"], mix.inputs[3])
    k = 1 - oscura
    r = _ramp(nt, mix.outputs[0], [(0.05 * k, 0.025 * k, 0.012 * k), (0.20 * k, 0.11 * k, 0.05 * k),
                                    (0.34 * k, 0.20 * k, 0.09 * k)], [0.15, 0.55, 0.9])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.72
    _bump(nt, b, mix.outputs[0], 0.35)
    return m


def hierro(nombre="hierro", oxido=0.5, base=(0.05, 0.045, 0.04)):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    vec = _coords(nt, (3, 3, 3))
    n = _noise(nt, 6, 12, 0.65, vec)
    r = _ramp(nt, n.outputs["Fac"], [base, (0.16, 0.07, 0.03), (0.30, 0.13, 0.05)],
              [0.45, 0.45 + 0.25 * (1 - oxido) + 0.05, 0.85])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    met = _ramp(nt, n.outputs["Fac"], [(0.85,) * 3, (0.15,) * 3], [0.45, 0.65])
    nt.links.new(met.outputs[0], b.inputs["Metallic"])
    b.inputs["Roughness"].default_value = 0.62
    _bump(nt, b, n.outputs["Fac"], 0.5)
    return m


def laton(nombre="laton"):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    n = _noise(nt, 30, 6, 0.6, _coords(nt))
    r = _ramp(nt, n.outputs["Fac"], [(0.18, 0.10, 0.03), (0.55, 0.36, 0.12)], [0.35, 0.7])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.4
    return m


def color(nombre, rgb, rough=0.6, metal=0.0, ruido=0.15, emis=None, escala=12):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    n = _noise(nt, escala, 8, 0.6, _coords(nt))
    lo = tuple(c * (1 - ruido) for c in rgb); hi = tuple(min(1, c * (1 + ruido)) for c in rgb)
    r = _ramp(nt, n.outputs["Fac"], [lo, hi], [0.3, 0.7])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emis:
        b.inputs["Emission Color"].default_value = (*emis[0], 1)
        b.inputs["Emission Strength"].default_value = emis[1]
    _bump(nt, b, n.outputs["Fac"], 0.2)
    return m


def papel_pintado(nombre="papel_pintado"):
    """Damasco gastado del muro de la prensa (verde grisáceo oscuro con motivo)."""
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    vec = _coords(nt, (1, 1, 1))
    v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 9
    v.feature = 'SMOOTH_F1'
    nt.links.new(vec, v.inputs["Vector"])
    n = _noise(nt, 3, 10, 0.7, vec)
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'FLOAT'; mix.inputs[0].default_value = 0.5
    nt.links.new(v.outputs["Distance"], mix.inputs[2]); nt.links.new(n.outputs["Fac"], mix.inputs[3])
    r = _ramp(nt, mix.outputs[0], [(0.035, 0.04, 0.035), (0.10, 0.10, 0.08), (0.16, 0.14, 0.10)], [0.2, 0.5, 0.8])
    nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    return m


def suelo(nombre="suelo"):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    vec = _coords(nt)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = 1.6; br.inputs["Row Height"].default_value = 0.18
    br.inputs["Mortar Size"].default_value = 0.004
    br.inputs["Color1"].default_value = (0.09, 0.055, 0.03, 1)
    br.inputs["Color2"].default_value = (0.05, 0.032, 0.02, 1)
    br.inputs["Mortar"].default_value = (0.01, 0.01, 0.01, 1)
    nt.links.new(vec, br.inputs["Vector"])
    n = _noise(nt, 25, 10, 0.7, vec)
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 0.6
    nt.links.new(br.outputs["Color"], mul.inputs[6]); nt.links.new(n.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    _bump(nt, b, br.outputs["Fac"], 0.4)
    return m


def emisivo(nombre, rgb, fuerza):
    m, x = _nuevo(nombre)
    if not x: return m
    nt, b = x
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Emission Color"].default_value = (*rgb, 1)
    b.inputs["Emission Strength"].default_value = fuerza
    return m


def asignar(ob, mat):
    if ob.data.materials:
        ob.data.materials[0] = mat
    else:
        ob.data.materials.append(mat)
    return ob
