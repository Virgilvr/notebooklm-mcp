"""CONFIGURACION DEL VIDEO. Este es el unico archivo que hace falta tocar
para cambiar texto, colores, duracion, explosiones y volumenes."""
from pathlib import Path

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "saludo_ano_nuevo_2027.mp4"
DIR_AUDIO = BASE / "audio"
FUENTE = BASE / "fuentes" / "PlayfairDisplay.ttf"

# ---------- Formato ----------
ANCHO, ALTO, FPS = 1080, 1920, 30
DURACION = 16.0          # segundos. Si se cambia, volver a correr generar_audio.py
CRF = 19                 # calidad de video: menor = mejor y mas pesado
HORIZONTE = 1560         # linea del agua (pixeles desde arriba)
SEMILLA = 2027           # cambiarla produce otra ciudad y otras chispas

# ---------- Textos ----------
TITULO_1 = "¡FELIZ AÑO NUEVO"
TITULO_2 = "2027!"
PARRAFO_1 = ("A mis amigos, hermanos de la vida, compañeros de tantas historias y "
             "momentos compartidos, les deseo de corazón un año lleno de salud, paz, "
             "trabajo y bendiciones para cada uno y sus familias.")
PARRAFO_2 = ("Que nunca nos falten los motivos para reunirnos, las ganas de reír, la "
             "lealtad de siempre y esa amistad que el tiempo no cambia ni la distancia "
             "debilita.")
CIERRE = "¡Un abrazo grande, hermanos!"

# Segundo en que aparece cada texto (todos quedan hasta el final)
T_TITULO, T_SUBE_TITULO = 0.35, 1.9
T_PARRAFO_1, T_PARRAFO_2, T_CIERRE = 2.4, 6.0, 9.8
TAM_TITULO_1, TAM_TITULO_2, TAM_PARRAFO, TAM_CIERRE = 92, 250, 47, 62
COLOR_PARRAFO = (255, 250, 238)
DEGRADE_DORADO = [(255, 246, 205), (255, 214, 120), (226, 160, 52), (255, 226, 150)]

# ---------- Colores de los fuegos (RGB, 0 a 1) ----------
COLORES = {
    "dorado":   (1.00, 0.62, 0.20),
    "rojo":     (1.00, 0.13, 0.10),
    "azul":     (0.16, 0.36, 1.00),
    "plateado": (0.80, 0.88, 1.00),
}

# ---------- Explosiones ----------
# (segundo, x, y, tamaño, color, tipo). x/y de 0 a 1 sobre la pantalla.
# Tipos: esfera, crisantemo, sauce, anillo, crepitante
# La imagen Y el sonido salen de esta misma lista: siempre quedan sincronizados.
EXPLOSIONES = [
    (0.35, .50, .30, 1.25, "dorado",   "crisantemo"),
    (1.00, .20, .20, 0.75, "rojo",     "esfera"),
    (1.35, .82, .24, 0.80, "azul",     "esfera"),
    (2.10, .55, .10, 0.95, "plateado", "crepitante"),
    (3.00, .16, .33, 0.80, "dorado",   "sauce"),
    (3.60, .85, .14, 0.85, "rojo",     "anillo"),
    (4.40, .35, .09, 0.90, "azul",     "crisantemo"),
    (5.20, .80, .42, 0.75, "plateado", "esfera"),
    (6.00, .20, .12, 1.00, "dorado",   "crepitante"),
    (6.80, .72, .08, 0.80, "azul",     "anillo"),
    (7.50, .14, .48, 0.75, "rojo",     "esfera"),
    (8.20, .84, .22, 1.00, "dorado",   "sauce"),
    (9.00, .38, .07, 0.85, "plateado", "crisantemo"),
    (9.80, .50, .26, 1.30, "dorado",   "crisantemo"),
    (10.40, .15, .22, 0.85, "azul",    "esfera"),
    (10.80, .86, .36, 0.85, "rojo",    "esfera"),
    # gran final
    (11.60, .28, .10, 1.00, "plateado", "crepitante"),
    (12.00, .74, .12, 1.05, "rojo",    "crisantemo"),
    (12.35, .12, .40, 0.80, "dorado",  "esfera"),
    (12.65, .88, .44, 0.80, "azul",    "esfera"),
    (13.00, .50, .16, 1.45, "dorado",  "sauce"),
    (13.40, .18, .14, 0.90, "rojo",    "anillo"),
    (13.75, .84, .18, 1.00, "plateado", "crepitante"),
    (14.20, .36, .24, 1.05, "azul",    "crisantemo"),
    (14.55, .66, .09, 1.10, "dorado",  "crisantemo"),
]
SUBIDA = 1.05            # segundos que tarda el cohete en subir (silbido)

# ---------- Mezcla (decibeles; subir o bajar a gusto) ----------
VOLUMEN = {
    "explosiones": -3.0,
    "silbidos":   -13.0,
    "multitud":    -9.0,   # gritos de alegria
    "aplausos":   -12.0,
    "voces":       -3.0,   # "¡Feliz Año Nuevo!"
    "musica":      -8.0,
}
VOCES_EN = [0.9, 5.4, 11.9]  # segundos en que la multitud grita la frase
