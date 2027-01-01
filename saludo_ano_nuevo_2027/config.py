"""CONFIGURACION DEL VIDEO. Este es el unico archivo que hace falta tocar
para cambiar texto, colores, duracion, explosiones y volumenes."""
from pathlib import Path

BASE = Path(__file__).resolve().parent
SALIDA = BASE / "saludo_ano_nuevo_2027_asuncion.mp4"
DIR_AUDIO = BASE / "audio"
FUENTE = BASE / "fuentes" / "PlayfairDisplay.ttf"

# ---------- Formato ----------
ANCHO, ALTO, FPS = 1080, 1920, 30
DURACION = 15.0          # segundos. Si se cambia, volver a correr generar_audio.py
CRF = 19                 # calidad de video: menor = mejor y mas pesado
HORIZONTE = 1600         # linea del agua (pixeles desde arriba)
SEMILLA = 2027           # cambiarla produce otras chispas y otra gente

# ---------- Textos ----------
TITULO_1 = "¡FELIZ AÑO NUEVO"
TITULO_2 = "2027!"
PARRAFO = ("Que este nuevo año llegue con salud, paz, trabajo y bendiciones "
           "para todos.")
CIERRE = "¡Un abrazo grande y que nunca falten motivos para celebrar!"

# Segundo en que aparece cada texto (todos quedan hasta el final)
T_TITULO, T_SUBE_TITULO = 0.35, 2.0
T_PARRAFO, T_CIERRE = 2.8, 6.6
TAM_TITULO_1, TAM_TITULO_2, TAM_PARRAFO, TAM_CIERRE = 92, 205, 50, 54
COLOR_PARRAFO = (255, 250, 238)
DEGRADE_DORADO = [(255, 246, 205), (255, 214, 120), (226, 160, 52), (255, 226, 150)]

# Credito de la foto: lo exige su licencia (CC BY-SA 3.0). Aparece chico al final.
CREDITO = "Palacio de López, foto base: rodoluca / Wikimedia, CC BY-SA 3.0"
T_CREDITO = 11.0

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
    (0.35, .50, .27, 1.25, "dorado",   "crisantemo"),
    (1.00, .18, .17, 0.80, "rojo",     "esfera"),
    (1.40, .83, .20, 0.85, "azul",     "esfera"),
    (2.20, .55, .08, 0.95, "plateado", "crepitante"),
    (3.00, .15, .34, 0.85, "dorado",   "sauce"),
    (3.70, .86, .13, 0.90, "rojo",     "anillo"),
    (4.40, .33, .08, 0.90, "azul",     "crisantemo"),
    (5.20, .85, .40, 0.80, "plateado", "esfera"),
    (5.90, .18, .12, 1.00, "dorado",   "crepitante"),
    (6.60, .70, .08, 0.90, "azul",     "anillo"),
    (7.30, .13, .44, 0.80, "rojo",     "esfera"),
    (8.00, .85, .20, 1.00, "dorado",   "sauce"),
    (8.70, .36, .07, 0.90, "plateado", "crisantemo"),
    (9.40, .50, .24, 1.25, "dorado",   "crisantemo"),
    (9.90, .14, .30, 0.90, "azul",     "esfera"),
    (10.30, .87, .38, 0.90, "rojo",    "esfera"),
    # gran final
    (11.00, .26, .09, 1.00, "plateado", "crepitante"),
    (11.40, .75, .11, 1.05, "rojo",    "crisantemo"),
    (11.75, .12, .42, 0.85, "dorado",  "esfera"),
    (12.05, .88, .45, 0.85, "azul",    "esfera"),
    (12.40, .50, .14, 1.45, "dorado",  "sauce"),
    (12.75, .17, .13, 0.95, "rojo",    "anillo"),
    (13.05, .84, .16, 1.00, "plateado", "crepitante"),
    (13.45, .34, .22, 1.05, "azul",    "crisantemo"),
    (13.80, .66, .09, 1.10, "dorado",  "crisantemo"),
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
VOCES_EN = [0.9, 5.3, 11.2]  # segundos en que la multitud grita la frase
