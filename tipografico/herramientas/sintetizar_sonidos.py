"""Sonidos oníricos y tenues de la habitación, SINTETIZADOS (sin grabaciones ni bancos de terceros).

Uso (Python de Blender, que incluye numpy):
  blender --background --python-exit-code 1 --python tipografico/herramientas/sintetizar_sonidos.py

Salida: proyecto/assets/sonido/*.wav  (mono, 44,1 kHz, 16 bits; los bucles enlazan sin corte)
  aire_sala.wav        fondo de aire de la habitación: ruido rosa muy filtrado con respiración lenta (bucle 24 s)
  viento_cortina.wav   ráfagas suaves de viento en la tela (bucle 20 s)
  cristal_1..3.wav     campanillas de vidrio lejanas: parciales inarmónicos con caída larga
  cristal_eco.wav      el mismo cristal invertido (sube y se corta): eco de sueño
  papel_1..2.wav       roce de páginas
  respiro.wav          una respiración muy leve (inspirar-espirar)
  tinta.wav            susurro granular agudo (letras que se desprenden)
"""
import os, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(os.path.dirname(AQUI), "proyecto", "assets", "sonido")
SR = 44100
rng = np.random.default_rng(1913)


def guardar(nombre, x, pico=0.5):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x)) + 1e-12
    x = x / m * pico
    os.makedirs(DEST, exist_ok=True)
    with wave.open(os.path.join(DEST, nombre), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    print("WAV", nombre, "%.1f s" % (len(x) / SR))


def ruido_rosa(n):
    # Voss-McCartney aproximado por filtrado espectral 1/f
    b = rng.standard_normal(n)
    f = np.fft.rfft(b)
    k = np.arange(len(f)); k[0] = 1
    f /= np.sqrt(k)
    return np.fft.irfft(f, n)


def filtro_banda(x, f0, f1):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    g = np.exp(-0.5 * ((np.log(np.maximum(fr, 1)) - np.log(np.sqrt(f0 * f1))) / (np.log(f1 / f0) / 2)) ** 2)
    return np.fft.irfft(f * g, len(x))


def paso_bajo(x, fc):
    f = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(f / (1 + (fr / fc) ** 4), len(x))


def enlazar(x, cruce_s=2.0):
    """Bucle sin corte: funde el final sobre el principio."""
    c = int(cruce_s * SR)
    a = x[:c].copy(); b = x[-c:].copy()
    t = np.linspace(0, 1, c)
    x = x[:-c].copy()
    x[:c] = a * np.sqrt(t) + b * np.sqrt(1 - t)
    return x


def lento(n, periodos, semilla):
    r = np.random.default_rng(semilla)
    t = np.arange(n) / SR
    v = np.zeros(n)
    for p in periodos:
        v += np.sin(2 * np.pi * t / p + r.uniform(0, 6.28))
    return v / len(periodos)


def aire_sala():
    n = int(26 * SR)
    x = paso_bajo(ruido_rosa(n), 420)
    x *= 0.65 + 0.35 * lento(n, [7.3, 11.9, 5.1], 1)
    # brillo aéreo muy tenue que respira
    brillo = filtro_banda(rng.standard_normal(n), 2500, 7000) * (0.04 * (0.5 + 0.5 * lento(n, [9.7, 13.1], 2)))
    guardar("aire_sala.wav", enlazar(x + brillo), 0.35)


def viento_cortina():
    n = int(22 * SR)
    t = np.arange(n) / SR
    rafaga = np.clip(0.35 + 0.65 * lento(n, [6.5, 9.1, 3.7], 3), 0, None) ** 1.6
    x = filtro_banda(ruido_rosa(n), 250, 1800) * rafaga
    # silbido suave de la tela: banda estrecha que se desplaza con la ráfaga
    sil = np.zeros(n)
    for f0 in (620, 930):
        fase = np.cumsum(2 * np.pi * (f0 * (1 + 0.08 * rafaga)) / SR)
        sil += np.sin(fase) * filtro_banda(rng.standard_normal(n), 40, 400)
    x += 0.025 * sil * rafaga
    guardar("viento_cortina.wav", enlazar(x), 0.45)


def cristal(nombre, base, semilla, dur=7.0, invertir=False):
    r = np.random.default_rng(semilla)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    # parciales inarmónicos de una copa / campanilla de vidrio
    for k, (mult, amp, caida) in enumerate([(1.0, 1.0, 2.6), (2.32, 0.55, 1.8), (4.25, 0.35, 1.2), (6.63, 0.18, 0.8), (9.38, 0.08, 0.5)]):
        f = base * mult * (1 + r.uniform(-0.004, 0.004))
        batido = 1 + 0.25 * np.sin(2 * np.pi * r.uniform(0.3, 1.2) * t)
        x += amp * np.sin(2 * np.pi * f * t + r.uniform(0, 6.28)) * np.exp(-t / caida) * batido
    ataque = 1 - np.exp(-t / 0.004)
    x *= ataque
    # cola difusa (reverberación sintética corta)
    cola = np.convolve(x, rng.standard_normal(int(0.9 * SR)) * np.exp(-np.arange(int(0.9 * SR)) / (0.3 * SR)), "full")[:n]
    x = x + 0.002 * cola
    x *= np.minimum(1, (n - np.arange(n)) / (0.5 * SR))
    if invertir:
        x = x[::-1]
        x *= np.minimum(1, np.arange(n) / (0.2 * SR))
    guardar(nombre, x, 0.4)


def papel(nombre, semilla, dur=1.6):
    r = np.random.default_rng(semilla)
    n = int(dur * SR)
    x = np.zeros(n)
    # granos de roce: ráfagas cortas de ruido agudo con envolvente irregular
    for _ in range(int(dur * 38)):
        c = int(r.uniform(0.05, dur - 0.1) * SR)
        L = int(r.uniform(0.004, 0.03) * SR)
        g = r.standard_normal(L) * np.hanning(L) * r.uniform(0.2, 1.0)
        x[c:c + L] += g[:max(0, min(L, n - c))]
    x = filtro_banda(x, 1500, 9000)
    env = np.sin(np.pi * np.arange(n) / n) ** 0.7
    guardar(nombre, x * env, 0.35)


def respiro():
    n = int(4.2 * SR)
    t = np.arange(n) / SR
    env = np.exp(-0.5 * ((t - 1.0) / 0.42) ** 2) + 0.8 * np.exp(-0.5 * ((t - 2.6) / 0.55) ** 2)
    x = filtro_banda(ruido_rosa(n), 380, 2600) * env
    guardar("respiro.wav", x, 0.25)


def tinta():
    n = int(2.4 * SR)
    x = np.zeros(n)
    for _ in range(140):
        c = int(rng.uniform(0, 2.2) * SR)
        L = int(rng.uniform(0.002, 0.012) * SR)
        f = rng.uniform(3000, 8000)
        tt = np.arange(L) / SR
        x[c:c + L] += np.sin(2 * np.pi * f * tt) * np.hanning(L) * rng.uniform(0.1, 1)
    env = np.sin(np.pi * np.arange(n) / n)
    guardar("tinta.wav", x * env, 0.25)


aire_sala()
viento_cortina()
cristal("cristal_1.wav", 1318.5, 11)
cristal("cristal_2.wav", 1567.98, 12)
cristal("cristal_3.wav", 1046.5, 13, dur=8.0)
cristal("cristal_eco.wav", 1174.66, 14, dur=5.0, invertir=True)
papel("papel_1.wav", 21)
papel("papel_2.wav", 22, dur=2.2)
respiro()
tinta()
print("SONIDOS_OK")
