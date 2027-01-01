"""Genera todas las pistas de audio (sinteticas) y la mezcla final.
Las explosiones y silbidos se ubican segun config.EXPLOSIONES."""
import shutil, subprocess, wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
import config as C

SR = 48000
N = int(C.DURACION * SR)
rng = np.random.default_rng(C.SEMILLA)


# ---------- utilidades ----------
def filtro(x, tipo, f, orden=2):
    return sosfilt(butter(orden, f, tipo, fs=SR, output="sos"), x, axis=0)

def leer(ruta):
    with wave.open(str(ruta)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        x = x.reshape(-1, w.getnchannels())
        if w.getframerate() != SR:
            g = np.gcd(SR, w.getframerate())
            x = resample_poly(x, SR // g, w.getframerate() // g, axis=0)
    return x

def guardar(nombre, x):
    x = np.clip(x, -1, 1)
    with wave.open(str(C.DIR_AUDIO / nombre), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())

def paneo(x, p):                      # p: -1 izquierda, 1 derecha
    a = (p + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)

def sumar(pista, x, t):
    i = int(t * SR)
    if i < 0: x, i = x[-i:], 0
    n = min(len(x), len(pista) - i)
    if n > 0: pista[i:i + n] += x[:n]

def reverb(x, seg, mezcla, corte=4500):   # eco de espacio abierto
    n = int(seg * SR)
    ir = rng.normal(size=(n, 2)) * np.exp(-6 * np.arange(n) / n)[:, None]
    ir = filtro(ir, "low", corte); ir /= np.sqrt((ir ** 2).sum(0))
    return x + mezcla * fftconvolve(x, ir, axes=0)[:len(x)]

def normal(x, pico=0.9): return x * pico / (np.abs(x).max() + 1e-9)


# ---------- fuegos artificiales ----------
def explosion(tam):
    """Chasquido seco + cuerpo grave que se apaga + rebote lejano."""
    n = int((1.6 + .8 * tam) * SR); t = np.arange(n) / SR
    r = rng.normal(size=n)
    crack = filtro(r, "high", 1400) * np.exp(-t / .014) * 1.0
    medio = filtro(rng.normal(size=n), "band", [140, 1100]) * np.exp(-t / (.11 + .05 * tam)) * 2.1
    grave = filtro(rng.normal(size=n), "low", 150, 2) * np.exp(-t / (.30 * tam + .1)) * 5.0
    f = 48 + 75 * np.exp(-t / .05)
    golpe = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .22) * .9
    cola = filtro(rng.normal(size=n), "band", [90, 600]) * np.exp(-t / .6) * (1 - np.exp(-t / .1)) * .45
    x = np.tanh((crack + medio + grave + golpe + cola) * 1.25)
    eco = np.zeros(n); d = int(rng.uniform(.16, .30) * SR)
    eco[d:] = filtro(x, "low", 900)[:-d] * .28
    return (x + eco) * (.45 + .45 * tam)

def chisporroteo(seg=1.5):
    """Crepitar: cientos de microexplosiones, como las chispas en pantalla."""
    x = np.zeros(int((seg + .3) * SR))
    for s in rng.beta(1.6, 2.2, 330) * seg:
        m = int(rng.uniform(.002, .007) * SR); i = int(s * SR)
        x[i:i + m] += rng.normal(size=m) * np.exp(-np.arange(m) / (m / 4)) * rng.uniform(.15, 1)
    return filtro(x, "high", 1200) * .55

def silbido(seg):
    n = int(seg * SR); t = np.arange(n) / SR; u = t / seg
    f0, f1 = rng.uniform(700, 950), rng.uniform(2100, 2900)
    f = f0 + (f1 - f0) * u ** .75 + 35 * np.sin(2 * np.pi * rng.uniform(13, 19) * t)
    fase = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(fase) + .25 * np.sin(2 * fase) + filtro(rng.normal(size=n), "band", [1500, 6000]) * .35
    env = np.minimum(u / .25, 1) * np.where(u > .86, (1 - u) / .14, 1) * (.45 + .55 * u)
    return x * env * .5

def fuegos():
    boom, silb = np.zeros((N + 3 * SR, 2)), np.zeros((N, 2))
    for i, (t, x, y, tam, color, tipo) in enumerate(C.EXPLOSIONES):
        p = (x - .5) * 1.5
        sumar(boom, paneo(explosion(tam), p), t)
        if tipo == "crepitante": sumar(boom, paneo(chisporroteo(), p), t + .55)
        if i % 2 == 0 or t < 4:
            sumar(silb, paneo(silbido(C.SUBIDA), p), t - C.SUBIDA)
    return reverb(boom, 1.9, .30, 2500)[:N], reverb(silb, 1.2, .25)


# ---------- multitud ----------
def palma():
    n = int(.06 * SR); t = np.arange(n) / SR
    fc = rng.uniform(900, 2300)
    x = filtro(rng.normal(size=n), "band", [fc * .7, fc * 1.5]) * np.exp(-t / rng.uniform(.006, .014))
    return x * rng.uniform(.3, 1)

def envolvente(puntos):
    t, v = zip(*puntos)
    return np.interp(np.arange(N) / SR, t, v)[:, None]

def aplausos():
    out = np.zeros((N, 2)); banco = [palma() for _ in range(90)]
    for _ in range(130):                     # 130 personas, cada una a su ritmo
        per, p, g = rng.uniform(.17, .29), rng.uniform(-.95, .95), rng.uniform(.2, 1) ** 1.5
        t = rng.uniform(0, .3)
        while t < C.DURACION:
            sumar(out, paneo(banco[rng.integers(90)] * g, p), t)
            t += per * rng.normal(1, .07)
    D = C.DURACION
    return reverb(out, .9, .4) * envolvente([(0, .35), (.6, 1), (3, .8), (5, .5), (8.5, .55),
                                             (9.6, 1), (11.3, .8), (12.6, 1), (D, 1)])

FORM = {"e": (560, 1850, 2600), "a": (820, 1300, 2650), "u": (380, 850, 2400), "o": (540, 950, 2500)}

def grito(seg, f0, vocal):
    """Una persona gritando '¡ueee!': cuerda vocal sintetica + resonancias."""
    n = int(seg * SR); u = np.arange(n) / n; t = np.arange(n) / SR
    forma = np.interp(u, [0, .18, .6, 1], [.72, 1.12, 1.0, .72])
    jit = np.cumsum(rng.normal(size=n)) ; jit = filtro(jit - jit.mean(), "high", 2)
    f = f0 * forma * (1 + .012 * np.sin(2 * np.pi * rng.uniform(4.5, 7) * t) + .012 * jit / (jit.std() + 1e-9))
    fase = np.cumsum(f) / SR
    fuente = filtro(2 * (fase % 1) - 1, "low", 6000) + rng.normal(size=n) * .22
    x = sum(g * filtro(fuente, "band", [q * .88, q * 1.13], 1)
            for q, g in zip(FORM[vocal], (1, .85, .45)))
    env = np.minimum(u / .12, 1) * np.minimum((1 - u) / .35, 1)
    return np.tanh(x * 2.2) * env

def multitud():
    out = np.zeros((N + SR, 2))
    focos = [.5, 2.2, 5.9, 9.5, 11.4, 12.4, 13.4]      # la gente reacciona a los estallidos
    for _ in range(190):
        t = rng.choice(focos) + rng.exponential(.55) if rng.random() < .75 else rng.uniform(0, C.DURACION - 1)
        mujer = rng.random() < .5
        f0 = rng.uniform(380, 640) if mujer else rng.uniform(190, 360)
        g = grito(rng.uniform(.7, 1.9), f0, rng.choice(list("eeaauo")))
        sumar(out, paneo(g * rng.uniform(.1, 1) ** 1.8, rng.uniform(-1, 1)), t)
    for t in (2.5, 7.2, 10.1, 12.8, 13.8):             # silbidos de gente entre el publico
        n = int(.55 * SR); u = np.arange(n) / n
        f = np.interp(u, [0, .3, .5, 1], [1500, 2700, 1900, 2900])
        sumar(out, paneo(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * u) ** .5 * .35, rng.uniform(-.8, .8)), t)
    murmullo = filtro(rng.normal(size=out.shape), "band", [350, 1500]) * .10
    return reverb(out + murmullo, 1.1, .55)[:N]

def voces():
    """Muchas personas gritando '¡Feliz Año Nuevo!' casi a la vez."""
    base = [leer(r)[:, 0] for r in sorted((C.DIR_AUDIO / "voces_base").glob("*.wav"))]
    base = [filtro(b, "high", 170) for b in base]
    base = [b / (np.sqrt((b ** 2).mean()) + 1e-9) * .12 for b in base]
    out = np.zeros((N + 2 * SR, 2))
    for t0 in C.VOCES_EN:
        for k in range(26):
            b = base[k % len(base)]
            vel = rng.uniform(.90, 1.16)               # cambia tono y ritmo de cada persona
            b = np.interp(np.arange(0, len(b) - 1, vel), np.arange(len(b)), b)
            frente = k < 5
            g, d = (rng.uniform(.8, 1), rng.uniform(0, .06)) if frente else (rng.uniform(.2, .5), rng.uniform(0, .22))
            sumar(out, paneo(np.tanh(b * 3) * g, rng.uniform(-.5, .5) if frente else rng.uniform(-1, 1)), t0 + d)
    return reverb(out, .9, .35)[:N]


# ---------- musica original ----------
def musica():
    """Tema festivo propio en Re mayor. Necesita fluidsynth; si no esta
    instalado se reutiliza audio/musica.wav tal como esta."""
    sf = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
    if not shutil.which("fluidsynth"):
        x = leer(C.DIR_AUDIO / "musica.wav")
        return np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]
    import mido, tempfile, os
    TPB = 480; compases = max(4, round(C.DURACION / 2)); bpm = compases * 4 * 60 / C.DURACION
    ev = []
    def nota(canal, n, inicio, largo, vel):
        v = int(np.clip(vel + rng.normal(0, 4), 1, 127))
        ev.append((int(inicio * TPB), 1, mido.Message("note_on", channel=canal, note=n, velocity=v)))
        ev.append((int((inicio + largo) * TPB), 0, mido.Message("note_off", channel=canal, note=n)))
    for c, prog, vol, pan in [(0, 48, 92, 64), (1, 61, 92, 50), (2, 9, 80, 84), (3, 32, 100, 64),
                              (4, 47, 110, 64), (5, 56, 92, 78), (6, 46, 84, 40), (9, 48, 96, 64)]:
        ev += [(0, -1, mido.Message("program_change", channel=c, program=prog)),
               (0, -1, mido.Message("control_change", channel=c, control=7, value=vol)),
               (0, -1, mido.Message("control_change", channel=c, control=10, value=pan))]
    ac = {"D": (50, 62, 66, 69), "A": (45, 61, 64, 69), "Bm": (47, 62, 66, 71), "G": (43, 62, 67, 71)}
    prog = ["D", "A", "Bm", "G", "D", "A", "G", "D"]
    mel = [[(0, 1.5, 74), (1.5, .5, 76), (2, 1, 78), (3, 1, 81)], [(0, 1.5, 81), (1.5, .5, 79), (2, 2, 76)],
           [(0, 1.5, 78), (1.5, .5, 79), (2, 1, 78), (3, 1, 74)], [(0, 1, 79), (1, 1, 78), (2, 2, 76)],
           [(0, 1.5, 78), (1.5, .5, 79), (2, 1, 81), (3, 1, 86)], [(0, 1.5, 85), (1.5, .5, 83), (2, 2, 81)],
           [(0, 1, 83), (1, 1, 81), (2, 1, 79), (3, 1, 76)], [(0, 4, 74)]]
    for b in range(compases):
        k = b * 4; fin = b == compases - 1
        a = ac["D" if fin else prog[b % 8]]; m = mel[7 if fin else b % 7]; fuerza = 8 if b >= compases / 2 else 0
        for n in a[1:]:
            nota(0, n, k, 3.95, 82 + fuerza); nota(0, n + 12, k, 3.95, 70 + fuerza)
            for s in ([0] if fin else [0, 1.5, 3]): nota(1, n, k + s, 4 if fin else .8, 84 + fuerza)
        for s in ([0] if fin else [0, 1, 1.5, 2, 3, 3.5]): nota(3, a[0], k + s, 4 if fin else .45, 96)
        for s, l, n in m:
            nota(5, n, k + s, l * .95, 92 + fuerza); nota(2, n + 12, k + s, l, 78)
            if b >= compases / 2: nota(1, n - 12, k + s, l * .95, 88)
        for i in range(4 if fin else 16):
            nota(6, (a[1:] + (a[1] + 12,))[i % 4] + 12, k + i / 4, .5, 74)
        nota(4, a[0] if a[0] >= 45 else a[0] + 12, k, 1, 112)
        for i in range(4):
            if not fin: nota(9, 36, k + i, .2, 96); nota(9, 54, k + i + .5, .2, 70)
            if not fin and i % 2: nota(9, 38, k + i, .2, 92); nota(9, 39, k + i, .2, 74)
        if b % 4 == 0 or fin: nota(9, 49, k, 2, 104)
        if b % 4 == 3 or b == compases - 2:
            for i in range(8): nota(9, 38, k + 2 + i / 4, .1, 52 + i * 7)
    ev.sort(key=lambda e: (e[0], e[1]))
    mid = mido.MidiFile(ticks_per_beat=TPB); tr = mido.MidiTrack(); mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm))); ant = 0
    for tt, _, msg in ev: tr.append(msg.copy(time=tt - ant)); ant = tt
    mid.save(C.DIR_AUDIO / "musica.mid")
    tmp = os.path.join(tempfile.mkdtemp(), "m.wav")
    subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.6", "-r", str(SR), "-F", tmp, sf, str(C.DIR_AUDIO / "musica.mid")],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    x = leer(tmp); return np.pad(x, ((0, max(0, N - len(x))), (0, 0)))[:N]


# ---------- mezcla ----------
def rms_activo(x):
    b = np.sqrt((x[:len(x) // 4800 * 4800].reshape(-1, 4800, 2) ** 2).mean((1, 2)))
    return np.sqrt((b[b > b.max() * .15] ** 2).mean())

def main():
    boom, silb = fuegos()
    pistas = {"explosiones": boom, "silbidos": silb, "multitud": multitud(),
              "aplausos": aplausos(), "voces": voces(), "musica": musica()}
    for k, x in pistas.items(): guardar(k + ".wav", normal(x))
    # todas las pistas parten del mismo nivel medio y luego se aplica VOLUMEN
    p = {k: x / rms_activo(x) * .2 * 10 ** (C.VOLUMEN[k] / 20) for k, x in pistas.items()}
    # la musica y el publico bajan un poco mientras suena la frase coreada
    duck = np.ones(N)
    for t in C.VOCES_EN: duck[int(t * SR):int((t + 1.5) * SR)] = .6
    duck = fftconvolve(duck, np.ones(4800) / 4800, "same")[:, None]
    for k in ("musica", "multitud", "aplausos", "explosiones"): p[k] = p[k] * (duck if k != "explosiones" else .5 + .5 * duck)
    mez = filtro(sum(p.values()), "high", 32)
    # limitador suave con anticipacion
    from scipy.ndimage import minimum_filter1d, uniform_filter1d
    mez *= .85; pico = np.abs(mez).max(1)
    g = np.minimum(1, .76 / (pico + 1e-9)); w = int(.008 * SR)
    g = uniform_filter1d(minimum_filter1d(g, 2 * w), w)
    mez *= g[:, None]
    f = int(.05 * SR); mez[:f // 5] *= np.linspace(0, 1, f // 5)[:, None]
    q = int(.9 * SR); mez[-q:] *= (np.cos(np.linspace(0, np.pi, q)) * .5 + .5)[:, None]
    guardar("mezcla_final.wav", mez)
    for k, x in p.items(): print(f"{k:12s} {20*np.log10(rms_activo(x)):6.1f} dB")
    print("Mezcla lista:", C.DIR_AUDIO / "mezcla_final.wav")

if __name__ == "__main__":
    main()
