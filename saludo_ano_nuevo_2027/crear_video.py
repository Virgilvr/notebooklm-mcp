"""Arma el MP4 final con MoviePy + FFmpeg.
  python crear_video.py            video completo
  python crear_video.py --solo-audio  cambia el sonido sin volver a dibujar
  python crear_video.py --foto 5   guarda solo el cuadro del segundo 5
"""
import argparse, os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import config as C

_e = None
def _cuadro(i):
    global _e
    import cv2
    if _e is None:
        cv2.setNumThreads(1)
        from escena import Escena
        _e = Escena()
    return _e.cuadro(i / C.FPS)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--foto", type=float, nargs="+")
    ap.add_argument("--solo-audio", action="store_true"); a = ap.parse_args()
    if a.foto:
        from PIL import Image
        for t in a.foto: Image.fromarray(_cuadro(round(t * C.FPS))).save(C.BASE / f"cuadro_{t:g}.png")
        return
    from moviepy import VideoClip, AudioFileClip
    wav = C.DIR_AUDIO / "mezcla_final.wav"
    if not wav.exists():
        import generar_audio; generar_audio.main()
    if a.solo_audio:
        import subprocess
        tmp = C.BASE / "_tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(C.SALIDA), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-c:a", "aac", "-b:a", "192k", "-t", str(C.DURACION), "-movflags", "+faststart", str(tmp)], check=True)
        os.replace(tmp, C.SALIDA); print("Listo:", C.SALIDA); return
    total = round(C.DURACION * C.FPS); cpus = os.cpu_count() or 2
    with ProcessPoolExecutor(cpus) as ex:
        # los cuadros se calculan en paralelo, con pocos en espera para no llenar la memoria
        cola = {}
        def cuadro(t):
            i = min(total - 1, int(round(t * C.FPS)))
            for j in range(i, min(total, i + cpus * 3)):
                if j not in cola: cola[j] = ex.submit(_cuadro, j)
            for j in [j for j in cola if j < i - 1]: del cola[j]
            return cola[i].result()
        clip = VideoClip(cuadro, duration=C.DURACION).with_audio(AudioFileClip(str(wav)).subclipped(0, C.DURACION))
        clip.write_videofile(
            str(C.SALIDA), fps=C.FPS, codec="libx264", audio_codec="aac", audio_bitrate="192k", audio_fps=48000,
            preset="medium", threads=cpus, temp_audiofile=str(C.BASE / "_tmp.m4a"),
            ffmpeg_params=["-crf", str(C.CRF), "-maxrate", "9M", "-bufsize", "14M", "-profile:v", "high", "-level", "4.1",
                           "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709",
                           "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"])
    print("Listo:", C.SALIDA)

if __name__ == "__main__":
    main()
