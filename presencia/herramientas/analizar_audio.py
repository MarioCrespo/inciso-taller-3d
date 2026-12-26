# Analiza las muestras de audio (duracion, canales, envolvente, espectro).
# Uso: blender --background --python-exit-code 1 --python herramientas/analizar_audio.py -- <ogg...>
import sys, aud, numpy as np
files = sys.argv[sys.argv.index("--")+1:]
for f in files:
    s = aud.Sound(f)
    rate, ch = s.specs
    d = s.data()  # (frames, channels)
    mono = d.mean(axis=1)
    dur = len(mono)/rate
    peak = np.abs(mono).max()
    rms = np.sqrt((mono**2).mean())
    # envolvente en ventanas de 50 ms
    w = int(rate*0.05)
    env = [np.sqrt((mono[i:i+w]**2).mean()) for i in range(0, len(mono)-w, w)]
    env = np.array(env)
    bars = "".join(" .:-=+*#%@"[min(9,int(e/ (env.max()+1e-9)*9.99))] for e in env)
    # transitorios: ventanas cuya energia sube >2.5x respecto a la anterior
    onsets = int(((env[1:] > 2.5*env[:-1]) & (env[1:] > 0.15*env.max())).sum())
    spec = np.abs(np.fft.rfft(mono*np.hanning(len(mono))))
    freqs = np.fft.rfftfreq(len(mono), 1/rate)
    centroid = (spec*freqs).sum()/spec.sum()
    bands = [(0,200),(200,1000),(1000,4000),(4000,10000),(10000,24000)]
    tot = (spec**2).sum()
    bstr = " ".join(f"{a}-{b}:{100*(spec[(freqs>=a)&(freqs<b)]**2).sum()/tot:.0f}%" for a,b in bands)
    corr = np.corrcoef(d[:,0], d[:,1])[0,1] if ch>1 else 1.0
    print(f"\n== {f}\n rate={rate} ch={ch} dur={dur:.2f}s peak={20*np.log10(peak+1e-9):.1f}dBFS rms={20*np.log10(rms+1e-9):.1f}dBFS centroid={centroid:.0f}Hz onsets={onsets} LRcorr={corr:.2f}\n bands {bstr}\n env|{bars}|")
