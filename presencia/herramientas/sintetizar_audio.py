# -*- coding: utf-8 -*-
"""Sintesis procedural de efectos mono originales para Inciso (sin musica, sin voz).

Se ejecuta con el Python de Blender (trae numpy) o con cualquier Python 3 + numpy:
  blender --background --python-exit-code 1 --python herramientas/sintetizar_audio.py

Salida: proyecto/assets/audio/sintetizado/*.wav (16 bit, 48 kHz, mono).
Son creaciones propias de este script: dominio publico / CC0 por decision del proyecto.
"""
import math
import os
import wave

import numpy as np

SR = 48000
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(RAIZ, "proyecto", "assets", "audio", "sintetizado")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(2026)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def ruido(n):
    return rng.normal(0, 1, n)


def filtro_paso_bajo(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lp_rapido(x, fc):
    """Paso bajo por FFT (suave)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(X, len(x))


def bp_rapido(x, fc, q=2.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    X *= 1 / np.sqrt(1 + (q * (f / fc - fc / f)) ** 2)
    return np.fft.irfft(X, len(x))


def hp_rapido(x, fc):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    X *= 1 / np.sqrt(1 + (fc / f) ** 4)
    return np.fft.irfft(X, len(x))


def normalizar(x, pico_db=-3.0):
    x = x - np.mean(x)
    p = np.max(np.abs(x)) + 1e-9
    return x / p * 10 ** (pico_db / 20)


def fundido(x, ini=0.005, fin=0.02):
    n1 = int(ini * SR); n2 = int(fin * SR)
    x = x.copy()
    if n1:
        x[:n1] *= np.linspace(0, 1, n1)
    if n2:
        x[-n2:] *= np.linspace(1, 0, n2)
    return x


def guardar(nombre, x, pico_db=-3.0):
    x = normalizar(x, pico_db)
    d = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    ruta = os.path.join(OUT, nombre + ".wav")
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(d.tobytes())
    print("WAV", ruta, f"{len(x) / SR:.2f}s")


def gota(semilla, dur=0.35):
    """Gota cayendo en charco: 'plip' con barrido ascendente de resonancia + chapoteo."""
    r = np.random.default_rng(semilla)
    t = t_(dur)
    f0 = r.uniform(900, 1500)
    f = f0 * (1 + 1.8 * (1 - np.exp(-t * 60)))
    fase = 2 * np.pi * np.cumsum(f) / SR
    tono = np.sin(fase) * np.exp(-t * r.uniform(28, 40))
    chap = hp_rapido(ruido(len(t)), 2500) * np.exp(-t * 90) * 0.35
    ataque = np.minimum(1, t * 2000)
    return fundido((tono + chap) * ataque, 0.001, 0.05)


def roce(dur=2.2):
    """Roce bajo de algo segmentado arrastrandose detras de tuberias: ruido filtrado
    con modulacion irregular de amplitud y micro-chasquidos quitinosos."""
    t = t_(dur)
    base = bp_rapido(ruido(len(t)), 420, 1.2) * 0.8 + bp_rapido(ruido(len(t)), 1600, 2.5) * 0.25
    env = lp_rapido(np.abs(ruido(len(t))), 6) * 3
    env = np.clip(env, 0, None)
    forma = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.6
    clicks = np.zeros(len(t))
    for _ in range(int(dur * 14)):
        i = rng.integers(0, len(t) - 400)
        k = np.arange(300)
        clicks[i:i + 300] += np.sin(k * 2 * np.pi * rng.uniform(2500, 4500) / SR) * np.exp(-k / 40) * rng.uniform(0.2, 0.6)
    x = base * env * forma + clicks * forma
    return fundido(x, 0.05, 0.3)


def ambiente(dur=24.0):
    """Tono de sala en bucle: retumbe grave, siseo de tuberia lejano, crujidos muy espaciados.
    Se hace periodico mezclando el final con el principio."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    grave = lp_rapido(ruido(n), 90) * 1.0
    grave *= 0.8 + 0.2 * np.sin(2 * np.pi * t / dur * 3)
    hum = (np.sin(2 * np.pi * 49.7 * t) * 0.05 + np.sin(2 * np.pi * 99.4 * t) * 0.02)
    siseo = bp_rapido(ruido(n), 5200, 0.8) * 0.06 * (0.6 + 0.4 * np.sin(2 * np.pi * t / dur * 2 + 1))
    x = grave + hum + siseo
    for c in (5.3, 13.9, 19.6):
        i = int(c * SR)
        k = np.arange(int(0.25 * SR))
        cr = bp_rapido(ruido(len(k)), 700, 3) * np.exp(-k / (0.06 * SR)) * 0.25
        x[i:i + len(k)] += cr
    # bucle sin costura: crossfade de 1.5 s
    m = int(1.5 * SR)
    w = np.linspace(0, 1, m)
    x[:m] = x[:m] * w + x[-m:] * (1 - w)
    return x[:-m]


def paso(semilla):
    """Paso sobre losa humeda (suela): golpe sordo + pegajoso."""
    r = np.random.default_rng(semilla)
    dur = 0.32
    t = t_(dur)
    golpe = lp_rapido(ruido(len(t)), r.uniform(300, 500)) * np.exp(-t * 45)
    roce_ = bp_rapido(ruido(len(t)), r.uniform(1800, 2600), 1.5) * np.exp(-((t - 0.04) ** 2) / 0.0012) * 0.4
    hum = hp_rapido(ruido(len(t)), 4000) * np.exp(-((t - 0.09) ** 2) / 0.0006) * 0.15
    return fundido(golpe + roce_ + hum, 0.002, 0.05)


def crujido_tubo(dur=1.6):
    """Tuberia metalica que cruje (dilatacion): tono inarmonico con barrido y golpes."""
    t = t_(dur)
    x = np.zeros(len(t))
    for f, a in ((183, 1.0), (467, 0.5), (1121, 0.3), (2290, 0.15)):
        fm = f * (1 + 0.04 * np.sin(2 * np.pi * 3.1 * t))
        x += np.sin(2 * np.pi * np.cumsum(fm) / SR) * a
    env = np.exp(-t * 2.2) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 7 * t)) ** 3)
    x = x * env + bp_rapido(ruido(len(t)), 900, 2) * np.exp(-t * 6) * 0.3
    return fundido(x, 0.003, 0.2)


if __name__ == "__main__":
    for i in range(4):
        guardar(f"gota_{i}", gota(100 + i), -6)
    guardar("roce_cola", roce(), -4)
    guardar("roce_cola_corto", roce(1.1), -4)
    guardar("ambiente_sala", ambiente(), -12)
    for i in range(4):
        guardar(f"paso_{i}", paso(200 + i), -6)
    guardar("crujido_tubo", crujido_tubo(), -6)
    print("AUDIO_SINTETIZADO_OK")
