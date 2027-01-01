# Saludo de Año Nuevo 2027, versión Asunción

Video final: `saludo_ano_nuevo_2027_asuncion.mp4` (1080x1920, 30 FPS, 15 segundos, H.264 + AAC estéreo).

## Ejecutar

1. Instalar Python 3.10 o superior y FFmpeg (en Windows: `winget install ffmpeg`).
2. Opcional, solo para recrear la música: FluidSynth con el banco FluidR3_GM (en Ubuntu: `sudo apt install fluidsynth fluid-soundfont-gm`). Si no está, se usa `audio/musica.wav`.
3. En esta carpeta:

```
pip install -r requirements.txt
python preparar_palacio.py
python generar_audio.py
python crear_video.py
python verificar.py
```

## Modificar

Todo se cambia en `config.py`.

| Quiero cambiar | Variable | Después correr |
|---|---|---|
| Textos, tamaños, momento en que aparecen | `TITULO_1`, `PARRAFO`, `CIERRE`, `T_PARRAFO`... | `crear_video.py` |
| Colores | `COLORES`, `DEGRADE_DORADO` | `crear_video.py` |
| Explosiones (segundo, lugar, tamaño, tipo) | `EXPLOSIONES` | `generar_audio.py` y `crear_video.py` |
| Duración | `DURACION` | `generar_audio.py` y `crear_video.py` |
| Volumen de cada sonido | `VOLUMEN` | `generar_audio.py` y `crear_video.py --solo-audio` |

Para ver un cuadro antes de hacer todo el video: `python crear_video.py --foto 5`

Para usar una mezcla propia: reemplazar `audio/mezcla_final.wav` y correr `python crear_video.py --solo-audio`.

## Imagen y licencia

El Palacio de López es una foto real de la fachada que da a la bahía: "Contrafrente, Casa de Gobierno, Asunción, Paraguay", de rodoluca (Panoramio / Wikimedia Commons), licencia CC BY-SA 3.0. https://commons.wikimedia.org/wiki/File:Contrafrente,_Casa_de_Gobierno,_Asunci%C3%B3n,_Paraguay_-_panoramio.jpg

`preparar_palacio.py` recorta el cielo y cambia la iluminación de día a noche. El murallón, los faroles, la gente y el agua están dibujados por código. La licencia pide mantener el crédito (`CREDITO` en `config.py`) y compartir el video con la misma licencia (CC BY-SA 3.0).

## Audio y licencias

| Recurso | Origen |
|---|---|
| `explosiones`, `silbidos`, `multitud`, `aplausos` | Generados por código en `generar_audio.py` |
| `musica` (`.mid` y `.wav`) | Composición original, tocada con FluidR3_GM (licencia MIT) |
| `voces_base/` | Voces sintéticas Piper: davefx (datos CC0), ald (Unlicense), claude (Apache 2.0) |
| `fuentes/PlayfairDisplay.ttf` | Google Fonts, licencia OFL |
