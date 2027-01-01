# Saludo de Año Nuevo 2027

Video final: `saludo_ano_nuevo_2027.mp4` (1080x1920, 30 FPS, 16 segundos, H.264 + AAC estéreo).

## Ejecutar

1. Instalar Python 3.10 o superior y FFmpeg (en Windows: `winget install ffmpeg`).
2. Opcional, solo para recrear la música: FluidSynth con el banco FluidR3_GM (en Ubuntu: `sudo apt install fluidsynth fluid-soundfont-gm`). Si no está, se usa `audio/musica.wav`.
3. En esta carpeta:

```
pip install -r requirements.txt
python generar_audio.py
python crear_video.py
python verificar.py
```

## Modificar

Todo se cambia en `config.py`.

| Quiero cambiar | Variable | Después correr |
|---|---|---|
| Textos, tamaños, momento en que aparecen | `TITULO_1`, `PARRAFO_1`, `T_PARRAFO_1`... | `crear_video.py` |
| Colores | `COLORES`, `DEGRADE_DORADO` | `crear_video.py` |
| Explosiones (segundo, lugar, tamaño, tipo) | `EXPLOSIONES` | `generar_audio.py` y `crear_video.py` |
| Duración | `DURACION` | `generar_audio.py` y `crear_video.py` |
| Volumen de cada sonido | `VOLUMEN` | `generar_audio.py` y `crear_video.py --solo-audio` |

Para ver un cuadro antes de hacer todo el video: `python crear_video.py --foto 5`

Para usar una mezcla propia: reemplazar `audio/mezcla_final.wav` y correr `python crear_video.py --solo-audio`.

## Audio y licencias

| Recurso | Origen |
|---|---|
| `explosiones`, `silbidos`, `multitud`, `aplausos` | Generados por código en `generar_audio.py` |
| `musica` (`.mid` y `.wav`) | Composición original, tocada con FluidR3_GM (licencia MIT) |
| `voces_base/` | Voces sintéticas Piper: davefx (datos CC0), ald (Unlicense), claude (Apache 2.0) |
| `fuentes/PlayfairDisplay.ttf` | Google Fonts, licencia OFL |
