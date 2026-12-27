"""Monta los fotogramas PNG del modo --clip en un MP4 (H.264) con el secuenciador de Blender.
Uso: blender --background --python-exit-code 1 --python montar_clip.py -- <carpeta_fotogramas> <salida.mp4> [fps]"""
import bpy, sys, os, glob
a = sys.argv[sys.argv.index("--") + 1:]
carpeta, salida = a[0], a[1]
fps = int(a[2]) if len(a) > 2 else 15
fs = sorted(glob.glob(os.path.join(carpeta, "f_*.png")))
esc = bpy.context.scene
esc.sequence_editor_create()
seq = esc.sequence_editor
col = seq.strips if hasattr(seq, "strips") else seq.sequences
tira = col.new_image("clip", fs[0], 1, 1)
for f in fs[1:]:
    tira.elements.append(os.path.basename(f))
esc.frame_start, esc.frame_end = 1, len(fs)
esc.render.fps = fps
esc.render.resolution_x, esc.render.resolution_y, esc.render.resolution_percentage = 1280, 720, 100
if hasattr(esc.render.image_settings, "media_type"):
    esc.render.image_settings.media_type = "VIDEO"   # Blender 5.x
esc.render.image_settings.file_format = "FFMPEG"
esc.render.ffmpeg.format = "MPEG4"
esc.render.ffmpeg.codec = "H264"
esc.render.ffmpeg.constant_rate_factor = "HIGH"
esc.render.filepath = salida
bpy.ops.render.render(animation=True)
print("CLIP_MP4_OK", salida, len(fs), "fotogramas")
