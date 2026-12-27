"""Hoja de contacto de capturas (Blender en segundo plano, solo numpy + imágenes).
Uso: blender --background --python hoja_comparativa.py -- <carpeta> <salida.png> <prefijo1> [<prefijo2> ...]
Cada fila es un prefijo (variante); cada columna, una vista. Reducción a la mitad."""
import bpy, sys, os, glob
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]
carpeta, salida, prefijos = a[0], a[1], a[2:]
filas = []
for p in prefijos:
    fs = sorted(glob.glob(os.path.join(carpeta, p + "*.png")))
    fila = []
    for f in fs:
        im = bpy.data.images.load(f)
        w, h = im.size
        px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        fila.append(px[::2, ::2])
        bpy.data.images.remove(im)
    filas.append(np.concatenate(fila, axis=1))
ancho = max(f.shape[1] for f in filas)
filas = [np.pad(f, ((0, 0), (0, ancho - f.shape[1]), (0, 0)), constant_values=1) for f in filas]
hoja = np.concatenate(filas[::-1], axis=0)   # Blender guarda de abajo arriba
img = bpy.data.images.new("hoja", hoja.shape[1], hoja.shape[0])
img.pixels.foreach_set(hoja.ravel())
img.filepath_raw = salida; img.file_format = "PNG"; img.save()
print("HOJA_OK", salida)
