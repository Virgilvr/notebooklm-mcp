"""Comprueba el MP4 terminado: pistas, formato, audio real y sincronia."""
import json, subprocess, sys
import numpy as np
import config as C

f = str(C.SALIDA); ok = True
def control(nombre, bien, dato):
    global ok; ok &= bool(bien); print(("OK   " if bien else "FALLA"), nombre, "->", dato)

d = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f]))
v = next((s for s in d["streams"] if s["codec_type"] == "video"), {}); a = next((s for s in d["streams"] if s["codec_type"] == "audio"), {})
control("Video H.264", v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p", (v.get("codec_name"), v.get("pix_fmt")))
control("Resolucion", (v.get("width"), v.get("height")) == (C.ANCHO, C.ALTO), f"{v.get('width')}x{v.get('height')}")
control("FPS", v.get("r_frame_rate") == f"{C.FPS}/1", v.get("r_frame_rate"))
control("Audio AAC estereo", a.get("codec_name") == "aac" and a.get("channels") == 2, (a.get("codec_name"), a.get("channels"), a.get("sample_rate")))
control("Duracion", abs(float(d["format"]["duration"]) - C.DURACION) < .15, d["format"]["duration"] + " s")
mb = int(d["format"]["size"]) / 1e6; control("Peso menor a 16 MB", mb < 16, f"{mb:.1f} MB")
r = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", f, "-f", "null", "-"], capture_output=True, text=True)
control("Se decodifica sin errores", r.returncode == 0 and not r.stderr, r.stderr[:200] or "limpio")

SR = 48000
au = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]), np.float32).reshape(-1, 2)
control("El audio no esta mudo ni saturado", .03 < np.sqrt((au ** 2).mean()) and np.abs(au).max() <= 1, f"pico {20*np.log10(np.abs(au).max()):.1f} dB")
control("Canales distintos (estereo real)", np.abs(au[:, 0] - au[:, 1]).mean() > .003, f"{np.abs(au[:,0]-au[:,1]).mean():.3f}")

# Sincronia: momento del destello en la imagen contra momento del golpe en el audio
w, h = C.ANCHO // 8, C.ALTO // 8
vid = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", f, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]), np.uint8).reshape(-1, h, w).astype(float)
from scipy.signal import butter, sosfilt
p = np.abs(sosfilt(butter(4, 1500, "high", fs=SR, output="sos"), au.mean(1))); m = SR // 200
e = p[:len(p) // m * m].reshape(-1, m).mean(1)
dif = []
for t, x, y, *_ in C.EXPLOSIONES:
    i = round(t * C.FPS); cx, cy = int(x * w), int(y * h)
    br = vid[max(0, i - 4):i + 6, max(0, cy - 5):cy + 6, max(0, cx - 5):cx + 6].mean((1, 2)); tv = (max(0, i - 4) + 1 + np.argmax(np.diff(br))) / C.FPS
    k = int(t * 200); s = e[max(0, k - 24):k + 25]; ta = (max(0, k - 24) + 1 + np.argmax(np.diff(s))) / 200
    dif.append((ta - tv) * 1000)
dif = np.abs(dif)
control("Sincronia explosion/imagen", np.median(dif) < 45 and (dif < 70).mean() > .85, f"desfase mediano {np.median(dif):.0f} ms, {(dif<70).sum()} de {len(dif)} bajo 70 ms")
print("\nRESULTADO:", "VIDEO LISTO PARA ENVIAR" if ok else "REVISAR"); sys.exit(not ok)
