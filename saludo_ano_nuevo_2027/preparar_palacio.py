"""Convierte la foto real del Palacio de Lopez (fachada a la bahia) en una toma
nocturna iluminada. Solo cambia la LUZ: no mueve, agrega ni borra arquitectura."""
import numpy as np, cv2
import config as C
ESC = 0.68                                    # foto -> video; la torre queda centrada
ANCHO_FOTO, ALTO_FOTO = int(1080 / ESC), 1128

def main():
    f = cv2.imread(str(C.BASE / "escenario/palacio_bahia_original.jpg"))
    f = cv2.fastNlMeansDenoisingColored(f, None, 7, 12, 5, 15)[:ALTO_FOTO]
    h, w = f.shape[:2]
    # --- 1. recorte del cielo (guiado a mano con los contornos reales) ---
    techo = np.array([(0, 531), (40, 531), (100, 536), (180, 538), (330, 536), (458, 536), (458, 455), (512, 455), (512, 434), (600, 434), (600, 452),
        (636, 452), (636, 290), (642, 285), (642, 205), (652, 185), (661, 140), (671, 185), (680, 205), (680, 275), (700, 268), (700, 225), (715, 190), (731, 225),
        (731, 270), (862, 270), (862, 200), (879, 137), (897, 200), (897, 280), (905, 283), (905, 235), (921, 183), (938, 235), (938, 300), (945, 325), (940, 440),
        (936, 515), (990, 518), (1000, 530), (1000, 410), (1045, 410), (1045, 390), (1118, 390), (1118, 420), (1137, 442), (1137, 538), (1267, 535), (1267, 178), (1475, 165),
        (1475, 105), (1600, 105), (1600, 155), (1795, 145), (1808, 180), (1803, 570), (1860, 572), (1862, 725), (1919, 760)])
    m = np.full((h, w), cv2.GC_PR_FGD, np.uint8)
    pol = np.vstack([techo, [(w, h), (0, h)]]).astype(np.int32)
    solido = np.zeros((h, w), np.uint8); cv2.fillPoly(solido, [pol], 255)
    k = lambda n: np.ones((n, n), np.uint8)
    m[cv2.erode(solido, k(11), borderValue=255) > 0] = cv2.GC_FGD
    m[cv2.dilate(solido, k(13)) == 0] = cv2.GC_BGD
    cv2.grabCut(f, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    a = np.where((m == 1) | (m == 3), 1., 0.).astype(np.float32)
    # bandera, mastil y antenas: se detectan por contraste con el cielo
    lab = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32); fondo = cv2.medianBlur(f, 61)
    dif = np.linalg.norm(lab - cv2.cvtColor(fondo, cv2.COLOR_BGR2LAB).astype(np.float32), axis=2)
    for x0, y0, x1, y1, um in [(781, 36, 838, 272, 16), (990, 140, 1003, 420, 9), (326, 420, 348, 540, 14), (1184, 428, 1202, 538, 14)]:
        a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1], np.clip((dif[y0:y1, x0:x1] - um) / 14, 0, 1))
    bl = f[42:120, 786:834].astype(np.float32); a[42:120, 786:834] = np.maximum(a[42:120, 786:834], cv2.GaussianBlur((bl.max(2) - bl.min(2) > 55).astype(np.float32), (0, 0), 1))
    cv2.fillPoly(a, [np.array([(787, 41), (814, 61), (833, 63), (822, 82), (827, 98), (812, 112), (788, 117)])], 1)
    a = cv2.GaussianBlur(a, (0, 0), .8)
    # --- 2. zona del Palacio (lo unico que reciben los focos) ---
    pal = np.zeros((h, w), np.float32)
    cv2.fillPoly(pal, [np.array([(0, 525), (636, 525), (636, 130), (948, 130), (948, 518), (1290, 530), (1420, 520), (1585, 535), (1604, 700), (1602, 950), (1755, 950), (1755, 1012), (0, 980)])], 1)
    rojo = np.zeros_like(pal)                                   # edificios de atras que asoman junto a la torre
    for q in ((456, 430, 636, 540), (948, 385, 1140, 536)): rojo[q[1]:q[3], q[0]:q[2]] = 1
    pal = cv2.GaussianBlur(pal * (1 - rojo), (0, 0), 1.2)
    # --- 3. luz nocturna ---
    rgb = (f[..., ::-1].astype(np.float32) / 255) ** 2.2
    lum = rgb @ np.array([.3, .59, .11], np.float32)
    blanco = np.clip(lum / .62, 0, 1.25) ** 1.7                # relieve real de la fachada
    y = np.arange(h, dtype=np.float32)[:, None].repeat(w, 1); x = np.arange(w, dtype=np.float32)[None].repeat(h, 0)
    piso = lambda b, t: np.where((y <= b) & (y > t), .34 + 1.25 * np.clip((y - t) / (b - t), 0, 1) ** 1.6, 0)
    luz = piso(1015, 860) * .75 + piso(860, 712) + piso(712, 530) * 1.05 + piso(530, 410) + piso(410, 0) * 1.05
    luz = cv2.GaussianBlur(luz.astype(np.float32), (0, 0), 5)
    col = 1 + .26 * np.cos((x - 97.5) / 85.5 * 2 * np.pi) * ((y > 535) & (y < 860))   # un foco por columna
    verde = np.clip((rgb[..., 1] - np.maximum(rgb[..., 0] * .93, rgb[..., 2])) * 30, 0, 1)
    fach = (blanco * luz * col)[..., None] * np.array([1.0, .87, .66]) * 1.3
    # galeria alta: los arcos se ven iluminados por dentro, como en la foto nocturna real
    gal = np.zeros_like(pal)
    for cx in np.linspace(225, 1257, 13):                       # los 13 arcos reales de la foto
        cv2.ellipse(gal, (int(cx), 632), (31, 32), 0, 180, 360, 1, -1); gal[632:694, int(cx) - 31:int(cx) + 32] = 1
    gal *= np.clip((.30 - lum) / .12, 0, 1); gal = cv2.GaussianBlur(gal, (0, 0), 1)
    fach += (gal * (.07 + lum * 2.6) * (1.5 - .9 * np.clip((y - 600) / 95, 0, 1)))[..., None] * np.array([1.0, .68, .33])
    amb = rgb * np.array([.030, .038, .075]) * 1.5               # todo lo demas, casi a oscuras
    cerca = np.clip((y - 880) / 130, 0, 1) * np.exp(-np.clip(y - 1010, 0, 999) / 70)
    amb += rgb * (cerca * .17)[..., None] * np.array([.75, .95, .6])
    vent = np.zeros_like(pal)                                    # ventanas ya existentes de los edificios vecinos
    r = np.random.default_rng(C.SEMILLA)
    for x0, y0, x1, y1, px, py in [(1275, 190, 1500, 525, 15, 17.4), (1540, 180, 1775, 525, 15, 17.4), (1003, 440, 1085, 530, 14, 18)]:
        for j in np.arange(y0, y1 - 8, py):
            for i in np.arange(x0, x1 - 8, px):
                if r.random() < .13: vent[int(j) + 3:int(j) + 12, int(i) + 2:int(i) + 12] = r.uniform(.15, .6)
    vent *= (1 - pal) * np.clip(lum * 3, .2, 1)
    p = (pal * (1 - .80 * verde))[..., None]
    noche = amb * (1 - p) + fach * p + vent[..., None] * np.array([1, .62, .28])
    b0 = (slice(38, 122), slice(788, 838)); noche[b0] = rgb[b0] * .75      # la bandera tambien esta iluminada
    # --- 4. a escala de video ---
    t = (1080, int(h * ESC)); red = lambda q: cv2.resize(q[:, :ANCHO_FOTO].astype(np.float32), t, interpolation=cv2.INTER_AREA)
    np.savez_compressed(C.BASE / "escenario/palacio_noche.npz", color=red(noche).astype(np.float16), alfa=red(a).astype(np.float16), dia=red(rgb).astype(np.float16), palacio=red(pal).astype(np.float16))
    print("Escenario listo", t)

if __name__ == "__main__":
    main()
