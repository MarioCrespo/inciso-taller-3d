"""Compone la placa de proyección: canon fuera de Inciso, placa vacía dentro (máscara por diferencia)."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
R = Path(__file__).resolve().parents[2] / "referencias"
OUT = Path(__file__).resolve().parents[1] / "escena" / "texturas"
canon = Image.open(R/"01_canon_web/00_taller_inciso_original.webp").convert("RGB")
plate = Image.open(R/"03_propuestas_modelado/03_taller_sin_inciso.png").convert("RGB").resize(canon.size, Image.LANCZOS)
a = np.asarray(canon).astype(np.float32); b = np.asarray(plate).astype(np.float32)
d = np.abs(a-b).sum(2)
m = (d > 60).astype(np.uint8)*255
roi = np.zeros_like(m); roi[360:705, 860:1330] = 1; m = m*roi  # solo la figura de Inciso
mi = Image.fromarray(m).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MaxFilter(41)).filter(ImageFilter.MinFilter(21)).filter(ImageFilter.GaussianBlur(6))
mask = np.asarray(mi).astype(np.float32)[...,None]/255
out = a*(1-mask) + b*mask
Image.fromarray(out.clip(0,255).astype(np.uint8)).save(OUT/"placa_proyeccion.png")
mi.save(OUT/"mascara_inciso.png")
canon.save(OUT/"canon.png")
print("diff medio fuera de máscara:", float(d[mask[...,0]<0.05].mean()), "px máscara:", int((mask>0.5).sum()))
