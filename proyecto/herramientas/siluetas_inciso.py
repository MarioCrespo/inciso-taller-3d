"""Siluetas del cuerpo de Inciso a partir de la hoja multivista (frente y perfil).
Elimina pelo (apertura morfológica), brazos (se modelan con rig propio), orejas y nariz (piezas aparte).
Salida: escena/texturas/personaje/sil_frente.png, sil_perfil.png, vistas recortadas para proyección."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw
R = Path(__file__).resolve().parents[2] / "referencias/03_propuestas_modelado"
O = Path(__file__).resolve().parents[1] / "escena/texturas/personaje"
im = Image.open(R / "01_inciso_hoja_multivista.png").convert("RGB")
a = np.asarray(im).astype(np.float32)
rowbg = np.median(np.concatenate([a[:, :15], a[:, -15:]], 1), 1)
d = np.abs(a - rowbg[:, None, :]).sum(2); sat = a.max(2) - a.min(2)
mask = ((d > 45) | (sat > 28)); mask[768:] = False      # sin sombra del suelo
M = Image.fromarray((mask * 255).astype(np.uint8))
M.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(13)).save(O / "primer_plano.png")   # para la proyección
M = M.filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))   # apertura: quita pelos
M = M.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))   # cierre: rellena huecos
m = np.asarray(M) > 127

def recorte(x0, x1):
    s = m.copy(); s[:, :x0] = False; s[:, x1:] = False; return s

fr = recorte(20, 456); pf = recorte(456, 830)
# FRENTE: quitar brazos (fuera de los bordes del abrigo entre y=380 y y=640)
yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
def lin(y, pts):
    return np.interp(y, [p[1] for p in pts], [p[0] for p in pts])
izq = lin(yy, [(150, 330), (128, 380), (112, 450), (96, 600), (86, 660)])
der = lin(yy, [(314, 330), (334, 380), (348, 450), (362, 600), (370, 660)])
brazo = (yy > 330) & (yy < 662) & ((xx < izq) | (xx > der))
hombro = np.zeros_like(brazo)
fr &= ~(brazo | hombro)
# FRENTE: cráneo sin orejas ni mechones (filas 120-300 limitadas a 152..312)
cab = (yy < 300) & ((xx < 153) | (xx > 311)); fr &= ~cab
# PERFIL: quitar nariz (filas 248-318, x<487) y pelo detrás del cráneo
nariz = (yy > 246) & (yy < 320) & (xx < 487); pf &= ~nariz
pelo = (yy < 300) & (xx > 712); pf &= ~pelo
pelo2 = (yy < 175) & (xx > 676); pf &= ~pelo2
# PERFIL: el brazo visible (izquierdo) cuelga dentro del cuerpo; quitar guante que sobresale
guante = (yy > 440) & (yy < 620) & (xx > 640) & (xx < 770) & ~(np.asarray(M) > 127)
Image.fromarray((fr * 255).astype(np.uint8)).save(O / "sil_frente.png")
Image.fromarray((pf * 255).astype(np.uint8)).save(O / "sil_perfil.png")
# separación cabeza / cuerpo (evita la «repisa» bajo la barbilla)
fc = fr & (yy >= 110) & (yy < 372) & (xx >= 153) & (xx <= 311)
pc = pf & (yy >= 110) & (yy < 372) & ((xx < 600) | (yy < 300))
fb = fr & (yy >= 300)
pb = pf & (((yy >= 300) & (xx >= 600)) | (yy >= 372))
for n, a_ in (("frente_cabeza", fc), ("perfil_cabeza", pc), ("frente_cuerpo", fb), ("perfil_cuerpo", pb)):
    Image.fromarray((a_ * 255).astype(np.uint8)).save(O / f"sil_{n}.png")
# vistas en color para la proyección (frente, perfil izq., espalda)
im.save(O / "hoja_multivista.png")
vis = Image.new("RGB", (1774, 887)); vis.paste(Image.fromarray(((fr | pf) * 255).astype(np.uint8)).convert("RGB"))
Image.blend(im, vis, 0.45).save(O / "control_siluetas.png")
print("ok", fr.sum(), pf.sum())
