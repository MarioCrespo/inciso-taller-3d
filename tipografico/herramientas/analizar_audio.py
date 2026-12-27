"""Analiza una grabación WAV del juego: nivel RMS/pico por segundo y espectrograma (PNG) para revisar el sonido.
Uso: blender --background --python herramientas/analizar_audio.py -- <wav> <png>"""
import sys, wave
import numpy as np
import bpy
wav, png = sys.argv[sys.argv.index("--") + 1:][:2]
with wave.open(wav) as w:
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float64) / 32768
x = x.reshape(-1, ch).mean(axis=1)
print("AUDIO sr=%d canales=%d duracion=%.1f s" % (sr, ch, len(x) / sr))
pico = np.max(np.abs(x)); rms = np.sqrt(np.mean(x ** 2))
print("PICO %.1f dBFS  RMS %.1f dBFS" % (20 * np.log10(pico + 1e-9), 20 * np.log10(rms + 1e-9)))
seg = [20 * np.log10(np.sqrt(np.mean(x[i:i + sr] ** 2)) + 1e-9) for i in range(0, len(x) - sr, sr)]
print("RMS_POR_SEGUNDO", " ".join("%.0f" % s for s in seg))
# espectrograma
N = 2048; H = 1024
fr = np.array([np.abs(np.fft.rfft(x[i:i + N] * np.hanning(N))) for i in range(0, len(x) - N, H)]).T
db = 20 * np.log10(fr + 1e-7)
db = np.clip((db + 100) / 80, 0, 1)
# eje de frecuencia logarítmico 50 Hz..16 kHz -> 300 filas
f = np.fft.rfftfreq(N, 1 / sr)
filas = np.geomspace(50, 16000, 300)
img = np.array([np.interp(filas, f, col) for col in db.T]).T[::-1]
h, w_ = img.shape
im = bpy.data.images.new("esp", w_, h)
px = np.ones((h, w_, 4)); px[..., 0] = img; px[..., 1] = img * 0.85; px[..., 2] = img * 0.6
im.pixels.foreach_set(px[::-1].ravel().astype(np.float32))
im.filepath_raw = png; im.file_format = "PNG"; im.save()
print("ESPECTROGRAMA", png)
