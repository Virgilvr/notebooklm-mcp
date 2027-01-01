"""Motor visual: ciudad nocturna, fuegos artificiales, agua y textos."""
import numpy as np, cv2
from numba import njit
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import config as C

W, H, HZ = C.ANCHO, C.ALTO, C.HORIZONTE
CIELO_H = HZ


# ====================== FUEGOS ARTIFICIALES ======================
@njit(fastmath=True, cache=True)
def _puntos(img, xs, ys, rs, cols):
    """Suma puntos de luz suaves sobre la imagen (luz aditiva, HDR)."""
    h, w, _ = img.shape
    for i in range(xs.shape[0]):
        x, y, r = xs[i], ys[i], rs[i]
        R = int(r * 2.2) + 1
        x0, y0 = int(x), int(y)
        if x0 < -R or y0 < -R or x0 >= w + R or y0 >= h + R: continue
        k = 1.0 / (r * r)
        for yy in range(max(0, y0 - R), min(h, y0 + R + 2)):
            for xx in range(max(0, x0 - R), min(w, x0 + R + 2)):
                d = ((xx - x) ** 2 + (yy - y) ** 2) * k
                if d < 5:
                    g = np.exp(-d)
                    for c in range(3): img[yy, xx, c] += cols[i, c] * g

TIPOS = {  # chispas, velocidad, freno, gravedad, vida, largo de estela, grosor
    "esfera":     (230, 1.00, 1.9, 75, 1.9, .30, 1.7),
    "crisantemo": (330, 1.10, 1.7, 70, 2.3, .62, 1.5),
    "sauce":      (260, 1.00, 1.5, 95, 3.3, 1.15, 1.4),
    "anillo":     (110, 0.95, 1.8, 65, 1.9, .28, 2.0),
    "crepitante": (260, 1.00, 1.8, 75, 2.3, .45, 1.5),
}

class Fuego:
    def __init__(self, i, datos):
        self.t0, x, y, self.tam, color, self.tipo = datos
        self.cx, self.cy = x * W, y * H
        r = np.random.default_rng(C.SEMILLA * 100 + i); self.sem = i
        n, v, self.k, self.g, self.vida, self.estela, self.gr = TIPOS[self.tipo]
        n = int(n * (.6 + .4 * self.tam))
        d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
        mod = r.normal(1, .045, n)
        if self.tipo == "anillo":
            a = np.linspace(0, 2 * np.pi, n, endpoint=False); inc = r.uniform(.3, .6); gi = r.uniform(-.6, .6)
            px, py = np.cos(a), np.sin(a) * inc
            d = np.stack([px * np.cos(gi) - py * np.sin(gi), px * np.sin(gi) + py * np.cos(gi), a * 0], 1)
            m = n // 3                                   # nucleo interior
            d[:m] = (lambda q: q / np.linalg.norm(q, axis=1)[:, None])(r.normal(size=(m, 3))); mod[:m] *= .38
        if self.tipo in ("crisantemo", "crepitante"):
            mod[: n // 4] *= .5                          # segunda corona interior
        self.v = d[:, :2] * (mod * 620 * v * self.tam)[:, None]
        self.vidas = self.vida * r.uniform(.72, 1.08, n)
        self.brillo = r.uniform(.6, 1.25, n)
        self.fase = r.uniform(0, 100, n)
        self.col = np.array(C.COLORES[color], np.float32)
        cols = np.repeat(self.col[None], n, 0)
        if self.tipo in ("crisantemo", "crepitante") :   # corona interior en contraste
            cols[: n // 4] = C.COLORES["plateado"] if color != "plateado" else C.COLORES["dorado"]
        if self.tipo == "anillo": cols[: n // 3] = C.COLORES["dorado"]
        self.cols = cols; self.n = n
        self.xl = self.cx + r.uniform(-90, 90)           # desde donde sube el cohete
        self.ondula = r.uniform(0, 6)

    def pos(self, t):
        q = (1 - np.exp(-self.k * t)) / self.k
        return (self.cx + self.v[:, 0] * q,
                self.cy + self.v[:, 1] * q + self.g * (t / self.k - (1 - np.exp(-self.k * t)) / self.k ** 2) * 1.6)

    def destello(self, T):
        """Luz que arroja la explosion sobre el cielo y la ciudad."""
        t = T - self.t0
        if t < 0 or t > self.vida: return 0.
        return self.tam * (1.6 * np.exp(-t / .07) + .8 * np.exp(-t / .7))

    def dibujar(self, img, T):
        t = T - self.t0
        if -C.SUBIDA < t < 0: return self._cohete(img, t)
        if t < 0 or t > self.vida * 1.1: return
        rng = np.random.default_rng(int(T * 1000) + self.sem)
        M = max(18, int(self.estela * 95)); X, Y, R, K = [], [], [], []
        for j in range(M):
            s = t - self.estela * j / M * min(1, t / .25 + .15)
            if s < 0: break
            x, y = self.pos(s)
            u = np.clip(t / self.vidas, 0, 1)
            vivo = (1 - u ** 2.2) * (t < self.vidas)
            cola = (1 - j / M) ** 1.9
            a = vivo * cola * self.brillo * (1.5 if j == 0 else .27)
            if self.tipo == "sauce":                     # estela de chispa de oro que titila
                a = a * (.45 + .9 * rng.random(self.n)) * 1.15
            elif j == 0: a = a * (.75 + .5 * rng.random(self.n))
            # el final de vida parpadea antes de apagarse
            a = np.where((u > .7) & (rng.random(self.n) < .45), a * .25, a)
            blanco = np.exp(-s / .16)[..., None] if np.ndim(s) else np.exp(-s / .16)
            c = self.cols * (1 - blanco) + np.array([1.5, 1.35, 1.1]) * blanco
            c = c * (1 - .35 * np.clip(u[:, None] - .4, 0, 1) * np.array([0, 1, 1]))
            X.append(x); Y.append(y); R.append(np.full(self.n, self.gr * (1.25 if j == 0 else .8)))
            K.append(c * a[:, None])
        if self.tipo == "crepitante" and t > .5:         # microexplosiones (suenan en el audio)
            m = rng.random(self.n) < .13 * np.exp(-((t - 1.15) / .5) ** 2)
            x, y = self.pos(t); q = m.sum()
            X.append(x[m] + rng.normal(0, 9, q)); Y.append(y[m] + rng.normal(0, 9, q))
            R.append(rng.uniform(2, 4, q)); K.append(np.ones((q, 3)) * np.array([1.5, 1.4, 1.2]) * rng.uniform(1.5, 4, q)[:, None])
        if X: _puntos(img, np.concatenate(X), np.concatenate(Y), np.concatenate(R), np.concatenate(K).astype(np.float64))

    def _cohete(self, img, t):
        u = np.linspace(0, .20, 46); p = np.clip(1 + t / C.SUBIDA - u, 0, 1)
        e = 1 - (1 - p) ** 1.9
        rng = np.random.default_rng(int((t + 5) * 1000) + self.sem)
        x = self.xl + (self.cx - self.xl) * e + 4 * np.sin(self.ondula + p * 16) + rng.normal(0, 1.2 + 9 * u, 46)
        y = HZ - 40 + (self.cy - HZ + 40) * e + rng.normal(0, 2, 46)
        a = (1 - u / .2) ** 1.7 * (.5 + .8 * rng.random(46)) * 1.0
        a[0] = 2.2
        r = np.full(46, 1.5); r[0] = 2.6
        _puntos(img, x, y, r, a[:, None] * np.array([[1.0, .74, .42]]))


# ====================== CIUDAD ======================
def ciudad():
    """Devuelve (color lineal, mascara, luz de ventanas) de la linea de edificios."""
    r = np.random.default_rng(C.SEMILLA)
    alto = 620; base = np.zeros((alto, W, 3), np.float32); masc = np.zeros((alto, W), np.float32)
    luz = np.zeros_like(base)
    capas = [(430, 190, (.0105, .0125, .034), .42, (26, 60), 3), (380, 130, (.0055, .0068, .019), .85, (48, 96), 4),
             (215, 70, (.0022, .0028, .008), 1.5, (70, 150), 5)]
    for hmax, hmin, tono, fuerza, anchos, paso in capas:
        x = -20
        while x < W:
            w = int(r.integers(*anchos)); c = 1 - abs((x + w / 2) / W - .5) * .9
            h = int(hmin + (hmax - hmin) * r.random() ** 1.5 * c); y = alto - h
            x0, x1 = max(0, x), min(W, x + w)
            if x1 > x0:
                grad = np.linspace(.8, 2.6, h)[:, None, None]
                base[y:, x0:x1] = np.array(tono) * grad; masc[y:, x0:x1] = 1; luz[y:, x0:x1] = 0
                base[y:, x0:x0 + 2] *= 1.7                        # arista iluminada
                forma = r.integers(5)
                if forma == 0 and w > 40:                          # remate escalonado
                    a, b = x0 + w // 4, min(W, x1 - w // 4)
                    base[y - 26:y, a:b] = tono; masc[y - 26:y, a:b] = 1
                if forma in (0, 1) and h > hmax * .55:             # antena con baliza roja
                    m = min(W - 2, max(1, (x0 + x1) // 2)); q = int(r.integers(30, 70))
                    base[y - 26 - q:y, m:m + 2] = np.array(tono) * 1.6; masc[y - 26 - q:y, m:m + 2] = 1
                    BALIZAS.append((m, y - 26 - q, r.uniform(0, 2)))
                tipo = r.choice(3, p=[.62, .23, .15]); dens = r.uniform(.18, .55)
                col = [(1.0, .66, .30), (.75, .86, 1.0), (1.0, .82, .58)][tipo]
                py, px = paso * 2 + 1, paso + int(r.integers(2, 5))
                for wy in range(y + 8, alto - 6, py):
                    piso = r.random() < .08
                    for wx in range(x0 + 5, x1 - paso - 2, px):
                        if r.random() < (.9 if piso else dens):
                            luz[wy:wy + paso, wx:wx + paso - 1] = np.array(col) * fuerza * r.uniform(.15, .95) ** 1.6
            x += w + int(r.integers(-6, 10 if hmax > 300 else 16))
    # avenida costera: faroles sobre el agua
    for x in range(8, W, 27):
        cv2.circle(luz, (x + int(r.integers(-3, 3)), alto - 9), 2, (1.9, 1.15, .5), -1)
    masc[alto - 7:] = 1; base[alto - 7:] = .01
    return base, masc, luz

BALIZAS = []


# ====================== TEXTOS ======================
from PIL import features
LNUM = {"features": ["lnum"]} if features.check("raqm") else {}   # cifras de altura pareja

def fuente(tam, peso):
    f = ImageFont.truetype(str(C.FUENTE), tam); f.set_variation_by_axes([peso]); return f

PAD = 70      # margen para que la sombra no se corte

def capa_texto(lineas, f, interlinea, color=None, sombra=14):
    """Lineas centradas -> (rgb, alfa, sombra) en float. Sin color = degrade dorado."""
    P = PAD; alto = int(interlinea * len(lineas) + f.size * .7) + 2 * P; m = Image.new("L", (W, alto), 0); d = ImageDraw.Draw(m)
    for i, l in enumerate(lineas):
        d.text((W / 2, P + int(f.size * 1.05) + i * interlinea), l, font=f, fill=255, anchor="ms", **LNUM)
    a = np.asarray(m, np.float32) / 255
    if color is None:
        pts = np.array(C.DEGRADE_DORADO, np.float32) / 255; yy = np.arange(alto)
        u = np.clip(((yy - P - f.size * .25) % interlinea) / (f.size * .85), 0, 1)
        rgb = np.stack([np.interp(u, [0, .42, .78, 1], pts[:, c]) for c in range(3)], 1)[:, None].repeat(W, 1)
    else: rgb = np.ones((alto, W, 3), np.float32) * np.array(color) / 255
    s = cv2.GaussianBlur(a, (0, 0), sombra) * 1.5 + cv2.GaussianBlur(a, (0, 0), 4) * .9
    return rgb.astype(np.float32), a, np.clip(s, 0, .85).astype(np.float32)

def partir(texto, f, ancho):
    out, l = [], ""
    for p in texto.split():
        if f.getlength((l + " " + p).strip()) > ancho: out.append(l); l = p
        else: l = (l + " " + p).strip()
    return out + [l]

def suave(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def pegar(img, capa, y, alfa, brillo=None, escala=1.0):
    rgb, a, s = capa
    if alfa <= 0: return
    y -= PAD
    if escala != 1:
        M = cv2.getRotationMatrix2D((W / 2, a.shape[0] / 2), 0, escala)
        rgb, a, s = (cv2.warpAffine(q, M, (W, a.shape[0]), flags=cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE if q.ndim == 3 else cv2.BORDER_CONSTANT) for q in (rgb, a, s))
    yi = int(np.floor(y)); M = np.float32([[1, 0, 0], [0, 1, y - yi]])
    a = cv2.warpAffine(a, M, (W, a.shape[0])); s = cv2.warpAffine(s, M, (W, s.shape[0]))
    y0, y1 = max(0, yi), min(H, yi + a.shape[0]); k0 = y0 - yi; zona = img[y0:y1]; sl = slice(k0, k0 + y1 - y0)
    zona *= (1 - s[sl] * alfa)[..., None]
    c = rgb[sl] if brillo is None else rgb[sl] + brillo[sl][..., None]
    al = (a[sl] * alfa)[..., None]; zona *= 1 - al; zona += np.minimum(c, 1) * al


# ====================== ESCENA COMPLETA ======================
class Escena:
    def __init__(self):
        r = np.random.default_rng(C.SEMILLA + 1)
        self.fuegos = [Fuego(i, e) for i, e in enumerate(C.EXPLOSIONES)]
        # cielo: azul profundo con resplandor calido sobre la ciudad
        u = np.linspace(0, 1, HZ)[:, None]
        cielo = np.array([[.004, .006, .022]]) + u ** 2.2 * np.array([[.016, .022, .068]]) + u ** 9 * np.array([[.15, .075, .045]])
        self.cielo = np.repeat(cielo[:, None], W, 1).astype(np.float32)
        n = 340; xs, ys = r.uniform(0, W, n), r.uniform(0, HZ * .72, n)
        self.est = (xs, ys, r.uniform(.6, 1.1, n), r.uniform(.05, .5, n), r.uniform(0, 6, n))
        # ruido para humo y agua
        def nube(h, w, sig):
            q = sum(cv2.GaussianBlur(r.normal(size=(h, w)).astype(np.float32), (0, 0), s) * s * p for s, p in sig)
            return (q - q.min()) / (q.max() - q.min())
        self.humo = nube(HZ // 4 + 200, W // 4 + 300, [(28, 1), (12, .6), (5, .35)])
        self.cb, self.cm, self.cl = ciudad()
        h = self.cb.shape[0]; self.cy0 = HZ - h
        self.tit = r.uniform(.3, 2, self.cm.shape).astype(np.float32)
        self.gy, self.gx = np.mgrid[0:H - HZ, 0:W].astype(np.float32)
        ab = 1 / (self.gy / 75 + .22)                        # perspectiva de las olas
        self.ola = ab
        # polvo dorado en primer plano
        m = 70; self.polvo = (r.uniform(0, W, m), r.uniform(0, H, m), r.uniform(25, 90, m), r.uniform(1.2, 3.6, m), r.uniform(0, 6, m))
        # textos
        f1, f2, fp, fc = fuente(C.TAM_TITULO_1, 800), fuente(C.TAM_TITULO_2, 800), fuente(C.TAM_PARRAFO, 600), fuente(C.TAM_CIERRE, 800)
        self.t1 = capa_texto([C.TITULO_1], f1, 110, sombra=18); self.t2 = capa_texto([C.TITULO_2], f2, 260, sombra=24)
        il = int(C.TAM_PARRAFO * 1.42)
        self.l1 = [capa_texto([l], fp, il, C.COLOR_PARRAFO) for l in partir(C.PARRAFO_1, fp, W - 130)]
        self.l2 = [capa_texto([l], fp, il, C.COLOR_PARRAFO) for l in partir(C.PARRAFO_2, fp, W - 130)]
        self.cie = capa_texto([C.CIERRE], fc, 80); self.il = il
        # posiciones: titulo arriba, parrafos centrados, cierre abajo
        self.y_t = 150; self.y_p1 = self.y_t + 430
        self.y_p2 = self.y_p1 + il * len(self.l1) + 44; self.y_c = self.y_p2 + il * len(self.l2) + 46
        v = np.zeros((H, W), np.float32); v[self.y_p1 - 10:self.y_c + 100, 40:-40] = 1
        self.velo = cv2.GaussianBlur(cv2.resize(v, (W // 8, H // 8)), (0, 0), 11); self.velo = cv2.resize(self.velo, (W, H))
        yy, xx = np.mgrid[0:H, 0:W]; self.vin = (1 - .38 * (((xx / W - .5) * 1.25) ** 2 + ((yy / H - .5) * 1.1) ** 2) * 2).astype(np.float32)

    def cuadro(self, T):
        fg = np.zeros((HZ, W, 3), np.float64)
        for f in self.fuegos: f.dibujar(fg, T)
        fg = fg.astype(np.float32) * 1.75
        # resplandor (bloom) en varias escalas
        ch = cv2.resize(np.minimum(fg, 6), (W // 4, HZ // 4), interpolation=cv2.INTER_AREA)
        halo = cv2.GaussianBlur(ch, (0, 0), 2.2) * .7 + cv2.GaussianBlur(ch, (0, 0), 9) * .7 + cv2.GaussianBlur(ch, (0, 0), 34) * .7
        # destello que ilumina humo y cielo
        gx, gy = np.meshgrid(np.arange(W // 4) * 4., np.arange(HZ // 4) * 4.)
        d = int(T * 7); hum = self.humo[60:60 + HZ // 4, d:d + W // 4]
        luzc = np.zeros(3)
        for f in self.fuegos:
            q = f.destello(T)
            if q > .004:
                luzc += q * f.col; rr = ((gx - f.cx) ** 2 + (gy - f.cy - 20) ** 2)
                halo += ((np.exp(-rr / (330 * f.tam) ** 2) * (.07 + .5 * hum ** 2) * q * .26)[..., None] * (f.col * .95 + .04)).astype(np.float32)
                t = T - f.t0
                if t < .22: halo += ((np.exp(-rr / (46 * f.tam) ** 2)) * 4 * np.exp(-t / .045))[..., None].astype(np.float32) * np.array([1, .93, .8], np.float32)
        cielo = self.cielo * (1 + .3 * hum.mean()) + cv2.resize(halo, (W, HZ), interpolation=cv2.INTER_LINEAR)
        es = np.zeros((HZ, W, 3)); x, y, rr, a, p = self.est
        _puntos(es, x, y, rr, (a * (.6 + .4 * np.sin(T * 3 + p)))[:, None] * np.array([[.8, .88, 1.]]))
        cielo += es.astype(np.float32) * .6 + fg
        # ciudad delante de los fuegos, teñida por su luz
        z = cielo[self.cy0:]; m = self.cm[..., None]
        ven = self.cl * (1 + .10 * np.sin(T * self.tit * 2 + self.tit * 40))[..., None]
        for bx, by, fa in BALIZAS:
            if (T + fa) % 1.6 < .5: cv2.circle(ven, (bx, by), 3, (2.2, .12, .08), -1)
        luzc = np.minimum(luzc, 2.2).astype(np.float32); alt = np.linspace(1, .3, z.shape[0], dtype=np.float32)[:, None, None]
        z[:] = z * (1 - m) + m * (self.cb * (1 + luzc * 1.5 * alt) + luzc * .0022 * alt) + ven
        z += cv2.GaussianBlur(ven, (0, 0), 7) * .55
        # agua: reflejo ondulado
        hA = H - HZ; gy, gx2, ab = self.gy, self.gx, self.ola
        on = (np.sin(gy * ab * 2.1 + T * 2.6 + gx2 * .004) + .7 * np.sin(gy * ab * 4.3 - T * 3.4 + gx2 * -.009) + .5 * np.sin(gx2 * .035 + T * 2 + gy * .5))
        amp = 1.5 + gy * .035
        reflejo = cv2.GaussianBlur(cielo[HZ - int(hA * 3.1) - 40:][::-1].copy(), (0, 0), sigmaX=2.0, sigmaY=16)
        mx = gx2 + on * amp; my = gy * 3.0 * (.45 + .55 * gy / hA) + on * amp * 2.4 + 6
        agua = cv2.remap(reflejo, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        agua = cv2.GaussianBlur(agua, (0, 0), sigmaX=5, sigmaY=.9)
        agua = agua * (.85 + .28 * on)[..., None].clip(.2, 1.5) * np.array([.75, .85, 1.05], np.float32) + np.array([.003, .006, .016], np.float32)
        img = np.concatenate([cielo, agua.astype(np.float32)])
        # acercamiento de camara muy lento + polvo dorado flotando
        e = 1 + .045 * T / C.DURACION
        img = cv2.warpAffine(img, cv2.getRotationMatrix2D((W / 2, HZ), 0, e), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        pv = np.zeros((H, W, 3)); x, y, v, rr, p = self.polvo
        tw = np.clip(np.sin(T * 2.3 + p * 3), 0, 1) ** 3 * .55
        _puntos(pv, (x + 25 * np.sin(T * .8 + p)) % W, (y + v * T) % H, rr, tw[:, None] * np.array([[1., .72, .32]]))
        img += pv.astype(np.float32)
        img *= self.vin[..., None]
        # curva de pelicula + gamma
        img = 1 - np.exp(-1.35 * np.maximum(img, 0)); img = img ** (1 / 2.1)
        gris = img.mean(2, keepdims=True); img = np.clip(gris + (img - gris) * 1.28, 0, 1)   # color mas vivo
        self._textos(img, T)
        if T > C.DURACION - .45: img *= 1 - .9 * suave((T - C.DURACION + .45) / .45)
        return (np.clip(img, 0, 1) * 255 + np.random.default_rng(int(T * 999)).random((H, W, 1)) * .9).clip(0, 255).astype(np.uint8)

    def _textos(self, img, T):
        img *= (1 - self.velo * (.56 * suave((T - C.T_PARRAFO_1 + .3) / .9)))[..., None]
        s = suave((T - C.T_SUBE_TITULO) / .8)                         # de centro a arriba
        a = suave((T - C.T_TITULO) / .16); pop = 1 + .22 * np.exp(-max(0, T - C.T_TITULO) * 6)
        y = 560 * (1 - s) + self.y_t * s
        def brillo(c):                                                 # barrido de luz sobre el oro
            h = c[1].shape[0]; xx = np.arange(W)[None] + np.arange(h)[:, None] * .5
            return (.55 * np.exp(-((xx - (((T - .6) % 4.2) / 1.3 * (W + 400) - 200)) / 55) ** 2)).astype(np.float32)
        pegar(img, self.t1, y, a, brillo(self.t1), pop); pegar(img, self.t2, y + 95, a, brillo(self.t2), pop)
        for ls, y0, t0 in ((self.l1, self.y_p1, C.T_PARRAFO_1), (self.l2, self.y_p2, C.T_PARRAFO_2)):
            for i, l in enumerate(ls):
                q = suave((T - t0 - i * .16) / .5); pegar(img, l, y0 + i * self.il + 22 * (1 - q), q)
        q = suave((T - C.T_CIERRE) / .5)
        pegar(img, self.cie, self.y_c, q, brillo(self.cie), .9 + .1 * q)
