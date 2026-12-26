"""Superpone un render con el canon (50 %) y crea comparación lado a lado.
Uso: python superponer.py render.png salida_prefijo [alpha]"""
import sys
from pathlib import Path
from PIL import Image
canon = Image.open(Path(__file__).resolve().parents[1] / "escena/texturas/canon.png").convert("RGB")
r = Image.open(sys.argv[1]).convert("RGB").resize(canon.size, Image.LANCZOS)
a = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
Image.blend(canon, r, a).resize((836, 470), Image.LANCZOS).save(sys.argv[2] + "_overlay.png")
side = Image.new("RGB", (1672, 470)); side.paste(canon.resize((836, 470)), (0, 0)); side.paste(r.resize((836, 470)), (836, 0))
side.save(sys.argv[2] + "_lado.png")
