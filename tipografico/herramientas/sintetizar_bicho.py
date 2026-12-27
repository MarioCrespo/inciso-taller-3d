"""Sonidos del bicho del taller y de la lámpara, SINTETIZADOS (sin grabaciones de terceros).

Uso:
  blender --background --python-exit-code 1 --python tipografico/herramientas/sintetizar_bicho.py

Salida: proyecto/assets/sonido/
  pata_1..6.wav     golpecitos quitinosos (una pata que se apoya): clic seco + resonancia breve de caparazón
  carrera.wav       ráfaga de patas (huida rápida), ~0,9 s
  arrastre.wav      roce de un cuerpo sobre la baldosa
  siseo.wav         siseo húmedo, corto, muy bajo
  golpe.wav         golpe sordo en la madera (algo cae sobre una viga, un estante)
  zumbido_lampara.wav  zumbido eléctrico de la bombilla (bucle 12 s)
"""
import os, sys
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import sintetizar_sonidos as S   # reutiliza guardar, filtros y ruido (genera también los de la habitación)

SR = S.SR
rng = np.random.default_rng(66)


def clic(dur=0.06, f=None, r=None):
    r = r or rng
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f or r.uniform(2200, 4200)
    imp = r.standard_normal(n) * np.exp(-t / 0.0012)
    reson = np.sin(2 * np.pi * f * t) * np.exp(-t / r.uniform(0.006, 0.014)) * 0.6
    reson += np.sin(2 * np.pi * f * 1.73 * t) * np.exp(-t / 0.005) * 0.3
    return S.filtro_banda(imp, 1500, 9000) * 0.7 + reson


def patas():
    for i in range(6):
        r = np.random.default_rng(100 + i)
        x = np.zeros(int(0.12 * SR))
        c = clic(r=r)
        x[:len(c)] += c
        if r.random() < 0.6:                       # doble apoyo
            d = int(r.uniform(0.018, 0.04) * SR)
            c2 = clic(r=r) * 0.6
            x[d:d + len(c2)] += c2[:len(x) - d]
        S.guardar("pata_%d.wav" % (i + 1), x, 0.5)


def carrera():
    dur = 0.95
    x = np.zeros(int(dur * SR))
    t = 0.0
    while t < dur - 0.07:
        c = clic(dur=0.05) * rng.uniform(0.4, 1.0)
        i = int(t * SR)
        x[i:i + len(c)] += c[:len(x) - i]
        t += rng.uniform(0.012, 0.035)
    env = np.minimum(1, np.arange(len(x)) / (0.08 * SR)) * np.minimum(1, (len(x) - np.arange(len(x))) / (0.25 * SR))
    S.guardar("carrera.wav", x * env, 0.5)


def arrastre():
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = S.filtro_banda(S.ruido_rosa(n), 180, 2200)
    granos = S.filtro_banda(rng.standard_normal(n) * (rng.random(n) < 0.004), 2000, 7000) * 6
    env = np.sin(np.pi * t / t[-1]) ** 1.5 * (0.7 + 0.3 * np.sin(2 * np.pi * 7 * t))
    S.guardar("arrastre.wav", (x + granos) * env, 0.4)


def siseo():
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, t / 0.15) * np.exp(-np.maximum(0, t - 0.3) / 0.25)
    x = S.filtro_banda(rng.standard_normal(n), 2500, 9000) * env
    x += 0.3 * S.filtro_banda(rng.standard_normal(n), 400, 1200) * env * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t))
    S.guardar("siseo.wav", x, 0.35)


def golpe():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in ((92, 1.0, 0.18), (171, 0.5, 0.1), (310, 0.3, 0.05)))
    x += S.filtro_banda(rng.standard_normal(n) * np.exp(-t / 0.01), 300, 3000) * 0.6
    S.guardar("golpe.wav", x, 0.5)


def zumbido():
    n = int(14 * SR)
    t = np.arange(n) / SR
    x = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) for f, a in ((100, 1.0), (200, 0.35), (300, 0.18), (500, 0.06)))
    x *= 0.8 + 0.2 * S.lento(n, [3.1, 5.3], 7)
    x += 0.05 * S.filtro_banda(rng.standard_normal(n), 3000, 8000) * (rng.random(n) < 0.3)
    S.guardar("zumbido_lampara.wav", S.enlazar(x, 1.0), 0.3)


patas(); carrera(); arrastre(); siseo(); golpe(); zumbido()
print("BICHO_OK")
