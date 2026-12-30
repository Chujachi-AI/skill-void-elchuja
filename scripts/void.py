#!/usr/bin/env python3
"""Efecto VOID entre clips, por @elchuja. Una luz recorre la escena de lejos a cerca (o de cerca a lejos) y todo lo demás se vuelve silueta.

  python void.py clip1.mp4 clip2.mp4 clip3.mp4 -o void.mp4 --color naranja,menta
  python void.py clip1.mp4 -o void.mp4                      un solo clip: el efecto pasa a la mitad
  python void.py "clip1.mp4@2.5+1.8" clip2.mp4 --prueba     del clip 1, desde el segundo 2.5, 1.8 s; en chico y rápido

La primera vez baja un modelo de profundidad (99 MB, Apache-2.0). Después trabaja sin conexión."""
import argparse, collections, hashlib, os, pathlib, re, shutil, subprocess, sys, tempfile, urllib.request, wave
import numpy as np

REPO = "https://github.com/Chujachi-AI/skill-void-elchuja"
SHA = "afb6a5c28f3b6bf1618c6e43f02073ef9dfdc70e937502d51603e57b0a1df10c"
RAMPAS = {
    "naranja": [(0,0,0),(18,4,0),(47,13,0),(86,30,0),(123,47,10),(164,69,28),(200,96,48),(229,125,72),(248,154,96),(246,182,125),(245,212,160),(246,230,180),(245,244,200)],
    "menta": [(0,0,0),(5,11,10),(15,29,26),(24,45,40),(33,62,55),(44,82,73),(56,103,93),(66,118,107),(76,134,121),(87,152,138),(97,168,152),(108,184,167),(122,202,184)],
    "cafe": [(0,0,0),(30,20,12),(54,37,25),(77,53,37),(101,69,47),(123,87,60),(147,103,70),(171,119,82),(194,136,94),(216,152,104),(240,168,116),(250,190,133),(251,221,152)],
    "rosa": [(0,0,0),(38,15,20),(67,27,37),(97,39,53),(127,53,70),(157,65,86),(185,76,102),(215,89,118),(232,98,128)],
    "crema": [(0,0,0),(33,22,0),(61,38,0),(91,53,0),(122,68,4),(146,83,11),(169,101,22),(189,119,35),(207,138,48),(221,159,66),(231,180,89),(233,202,126),(243,222,159),(245,239,193)],
}
FORMATOS = {"9:16": (1080, 1920), "4:5": (1080, 1350), "1:1": (1080, 1080), "4:3": (1440, 1080), "16:9": (1920, 1080)}
SAL, ENT, ENC = .60, .60, 2          # segundos de salida y de entrada, y cuadros encimados en el cambio


for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"): _s.reconfigure(encoding="utf-8", errors="replace")
def alto(m): raise SystemExit("ERROR: " + m)
try: import cv2, onnxruntime as ort
except ImportError as e: alto(f"falta {e.name}. Instala: pip install -r requirements.txt")
def busca_ffmpeg():
    f = shutil.which("ffmpeg")
    if f: return f
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: alto("falta ffmpeg. Instala: pip install imageio-ffmpeg")
FF = busca_ffmpeg()
suav = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


# ---------- modelo de profundidad
def modelo():
    d = pathlib.Path(os.environ.get("VOID_MODELO") or pathlib.Path.home() / ".cache" / "skill-void-elchuja"); f = d / "depth_anything_v2_small.onnx"
    bien = lambda p: p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == SHA
    if not bien(f):
        d.mkdir(parents=True, exist_ok=True); print("bajo el modelo de profundidad (99 MB, solo esta vez)…", flush=True); t = d / "modelo.tmp"
        try: urllib.request.urlretrieve(REPO.replace("github.com", "raw.githubusercontent.com") + "/modelo/depth_anything_v2_small.onnx", t)
        except Exception as e:
            c = pathlib.Path(tempfile.mkdtemp()); q = subprocess.run(["git", "clone", "-q", "--depth", "1", "--single-branch", "--branch", "modelo", REPO, str(c / "m")], capture_output=True)
            if q.returncode: alto(f"no se pudo bajar el modelo ({type(e).__name__}). Bájalo de {REPO}/tree/modelo y ponlo en {d}")
            shutil.move(str(c / "m" / f.name), t); shutil.rmtree(c, ignore_errors=True)
        if not bien(t): alto("el modelo bajó incompleto; vuelve a correrlo")
        t.replace(f)
    o = ort.SessionOptions(); o.intra_op_num_threads = max(1, (os.cpu_count() or 2) - 1); return ort.InferenceSession(str(f), o, providers=["CPUExecutionProvider"])
def distancia(ses, cuadros, lado, aviso):
    H, W = cuadros[0].shape[:2]; k = lado / max(H, W); h, w = (max(14, round(v * k / 14) * 14) for v in (H, W)); n = ses.get_inputs()[0].name; D = []
    for i, x in enumerate(cuadros):
        y = cv2.resize(x, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; y = ((y - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32); D.append(np.squeeze(ses.run(None, {n: y})[0]).astype(np.float32))
        print(f"\r  {aviso}: distancia {i + 1}/{len(cuadros)}", end="", flush=True)
    print(); D = np.array(D); lo, hi = np.percentile(D[:, ::4, ::4], [.5, 99.7]); D = np.clip((D - lo) / max(hi - lo, 1e-6), 0, 1); z, e = np.histogram(D, 512, (0, 1)); r = np.cumsum(z) / D.size     # reparte las distancias: sirve igual en un cuarto que en la playa
    return (.6 * D + .4 * np.interp(D, (e[1:] + e[:-1]) / 2, r)).astype(np.float32)


# ---------- el efecto
def rampa(c):
    if c in RAMPAS: return RAMPAS[c]
    if re.fullmatch(r"#?[0-9a-fA-F]{6}", c):
        b = np.array([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)], float); return [tuple(b * k) for k in (0, .10, .24, .42, .62, .82)] + [tuple(b), tuple(b + (255 - b) * .38), tuple(b + (255 - b) * .72)]
    alto(f"no conozco el color «{c}». Usa {', '.join(RAMPAS)} o uno tuyo como #7A5CFF")
def pinta(s, r):
    q = np.linspace(0, 1, 1024); x = np.linspace(0, 1, len(r)); L = np.stack([np.interp(q, x, [c[k] for c in r]) for k in range(3)], -1).astype(np.float32); return L[(np.clip(s, 0, 1) * 1023).astype(np.int32)]
def banda(d, c, cerca, lejos): x = d - c; return np.where(x > 0, 1 - np.clip((x - .04) / cerca, 0, 1), 1 - np.clip((-x - .05) / lejos, 0, 1))
def filo(d, W, H):
    """sube la distancia al tamaño del video y deja el borde de cada silueta sin valores intermedios"""
    d = cv2.resize(d, (W, H), interpolation=cv2.INTER_CUBIC); n = max(3, round(min(W, H) / 154) | 1); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)); a, b = cv2.erode(d, k), cv2.dilate(d, k)
    q = suav(b - a, .05, .12); return cv2.medianBlur((d * (1 - q) + np.where(d - a < b - d, a, b) * q).astype(np.float32), 5)
def cuadro(f, d, u, sale, r):
    """u va de 0 a 1. sale: la luz avanza de lejos a cerca. entra: lo de enfrente encendido y el video regresa detrás"""
    H, W = f.shape[:2]; f = f.astype(np.float32); d = filo(d, W, H)
    if sale: v = banda(d, float(np.interp(u, [0, .29, .43, .57, .71, .86, 1], [-.6, -.2, .1, .26, .42, .6, .82])), .36, .60); L = 1 - suav(u + .2 * d, .18, .58); a = suav(u, .12, .50)
    else: v = .93 * banda(d, float(np.interp(u, [0, .3, .7, 1], [.60, .66, .78, .85])), .50, .42); L = suav(u - .12 * d, .18, .88); a = 1 - suav(u, .28 + .2 * d, .74 + .2 * d)
    v = cv2.GaussianBlur(pinta(v, r), (0, 0), .7); L = np.asarray(L, np.float32)[..., None]; a = np.asarray(a, np.float32); a = a[..., None] if a.ndim else a
    return f * L * (1 - .8 * v.max(2, keepdims=True) / 250 * a) + v * a


# ---------- clips
class Clip:
    def __init__(s, t):
        m = re.fullmatch(r"(.+?)(?:@([\d.]+))?(?:\+([\d.]+))?", t); s.f, s.i, s.d = (t, 0., None) if os.path.exists(t) else (m[1], float(m[2] or 0), float(m[3]) if m[3] else None)
        if not os.path.exists(s.f): alto(f"no encuentro el clip {s.f}")
        i = subprocess.run([FF, "-hide_banner", "-i", s.f], capture_output=True).stderr.decode(errors="ignore"); v = next((x for x in i.splitlines() if "Video:" in x), None)
        if not v: alto(f"{s.f} no tiene video")
        q = re.search(r"Duration: (\d+):(\d+):([\d.]+)", i); s.total = int(q[1]) * 3600 + int(q[2]) * 60 + float(q[3]) if q else 1e9; s.audio = "Audio:" in i; s.hdr = "arib-std-b67" in v or "smpte2084" in v; g = re.search(r" (\d{2,5})x(\d{2,5})", v); s.w, s.h = int(g[1]), int(g[2])
        if re.search(r"rotation of -?(90|270)", i): s.w, s.h = s.h, s.w
        s.d = min(s.d or 1e9, s.total - s.i)
        if s.d <= 0: alto(f"{s.f} dura {s.total:.1f} s; no puede empezar en {s.i}")
    def cuadros(s, W, H, fps):
        hdr = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p," if s.hdr and TONO else ""
        p = subprocess.Popen([FF, "-nostdin", "-v", "error", "-ss", str(s.i), "-t", str(s.d), "-i", s.f, "-an", "-vf", f"{hdr}fps={fps},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        while len(b := p.stdout.read(W * H * 3)) == W * H * 3: yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
        p.wait()
    def sonido(s):
        if not s.audio: return np.zeros((0, 2), np.float32)
        return np.frombuffer(subprocess.run([FF, "-nostdin", "-v", "error", "-ss", str(s.i), "-t", str(s.d), "-i", s.f, "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("clips", nargs="+"); p.add_argument("-o", "--salida", default="void.mp4"); p.add_argument("--color", default="naranja,menta,rosa,cafe,crema", help="uno, o varios con coma (uno por transición)")
    p.add_argument("--formato", default="auto", help="auto, " + ", ".join(FORMATOS)); p.add_argument("--fps", type=float, default=24); p.add_argument("--musica", help="canción o audio que reemplaza el sonido de los clips"); p.add_argument("--prueba", action="store_true", help="chico y rápido, para ver si gusta"); z = p.parse_args()
    global TONO; TONO = b" zscale " in subprocess.run([FF, "-hide_banner", "-filters"], capture_output=True).stdout
    C = [Clip(c) for c in z.clips]
    if any(c.hdr for c in C) and not TONO: print("aviso: hay clips HDR y este ffmpeg no los convierte; pueden verse lavados")
    if z.formato == "auto": a = C[0].w / C[0].h; W, H = min(FORMATOS.values(), key=lambda f: abs(np.log(f[0] / f[1] / a)))
    elif z.formato in FORMATOS: W, H = FORMATOS[z.formato]
    else: alto("formato: " + ", ".join(FORMATOS))
    if z.prueba: W, H = W // 4 * 2, H // 4 * 2
    lado = 518 if z.prueba else 1036; NS, NE = round(SAL * z.fps), round(ENT * z.fps); R = [rampa(c.strip()) for c in z.color.split(",")]
    if len(C) == 1:                                    # un clip: se parte a la mitad y vuelve a sí mismo, sin perder el paso
        c = C[0]; n = int(c.d * z.fps); m = n // 2 / z.fps; b = Clip(c.f); b.i, b.d = c.i + m - ENC / z.fps, c.d - m + ENC / z.fps; c.d = m; C.append(b)
    for c in C:
        falta = (NS + NE + ENC + 2) / z.fps
        if c.d < falta: alto(f"{c.f} dura {c.d:.1f} s y necesita al menos {falta:.1f} s" + ("" if len(z.clips) > 1 else " por mitad"))
    ses = modelo(); sal = pathlib.Path(z.salida); sal.parent.mkdir(parents=True, exist_ok=True); mudo = sal.with_name(sal.stem + "_mudo.mp4"); hoja = []; ini = []; n = 0
    e = subprocess.Popen([FF, "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(z.fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", str(mudo)], stdin=subprocess.PIPE)
    def pon(x, foto=False):
        nonlocal n; x = np.clip(x + (np.random.default_rng(n).normal(0, 1.1, (H, W, 1)) if x.dtype != np.uint8 else 0) + (.5 if x.dtype != np.uint8 else 0), 0, 255).astype(np.uint8); e.stdin.write(x.tobytes()); n += 1      # grano leve: el degradado no sale a escalones
        if foto: hoja.append(cv2.resize(x, (round(300 * W / H) if W < H else 300, 300 if W < H else round(300 * H / W)), interpolation=cv2.INTER_AREA))
    cola = []                                          # últimos cuadros de la salida anterior, para encimarlos
    for i, c in enumerate(C):
        g = c.cuadros(W, H, z.fps); ini.append(n); print(f"clip {i + 1}/{len(C)}: {os.path.basename(c.f)}", flush=True)
        if i:
            F = [x for _, x in zip(range(NE), g)]; D = distancia(ses, F, lado, "entrada"); r = R[(i - 1) % len(R)]
            for j, x in enumerate(F):
                y = cuadro(x, D[j], j / (NE - 1), False, r)
                if j < ENC: q = (j + 1) / (ENC + 1); y = y * q + cola[j] * (1 - q)
                pon(y, j % 3 == 0)
        fin = collections.deque()
        for x in g:
            fin.append(x)
            if len(fin) > NS: pon(fin.popleft())
        F = list(fin)
        if i == len(C) - 1:
            for x in F: pon(x)
        else:
            if len(F) < NS: alto(f"{c.f} trae menos cuadros de los que dice; usa un tramo más largo")
            D = distancia(ses, F, lado, "salida"); Y = [cuadro(x, D[j], j / (NS - 1), True, R[i % len(R)]) for j, x in enumerate(F)]; cola = Y[-ENC:]
            for j, y in enumerate(Y[:-ENC]): pon(y, j % 3 == 0)
    e.stdin.close()
    if e.wait(): alto("ffmpeg no pudo guardar el video")
    A = np.zeros((round(n / z.fps * 48000), 2), np.float32); f = 1200; k = np.linspace(0, 1, f, dtype=np.float32)[:, None]      # sonido
    for a, s in ([(0, musica(z.musica))] if z.musica else [(ini[i], c.sonido()) for i, c in enumerate(C)]):
        a = round(a / z.fps * 48000); s = s[:len(A) - a].copy()
        if len(s) > 2 * f: s[:f] *= k; s[-f:] *= k[::-1]; A[a:a + len(s)] += s
    wav = sal.with_name(sal.stem + "_audio.wav")
    with wave.open(str(wav), "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.clip(A, -1, 1) * 32767).astype("<i2").tobytes())
    subprocess.run([FF, "-nostdin", "-v", "error", "-y", "-i", str(mudo), "-i", str(wav), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(sal)], check=True); mudo.unlink(); wav.unlink()
    while len(hoja) % 5: hoja.append(hoja[0] * 0)
    h = sal.with_name(sal.stem + "_hoja.jpg"); cv2.imencode(".jpg", np.vstack([np.hstack(hoja[i:i + 5]) for i in range(0, len(hoja), 5)])[..., ::-1])[1].tofile(str(h))
    print(f"listo: {sal} · {W}x{H} · {n / z.fps:.1f} s\nrevisa las transiciones en: {h}")
def musica(f):
    if not os.path.exists(f): alto(f"no encuentro la música {f}")
    return np.frombuffer(subprocess.run([FF, "-nostdin", "-v", "error", "-i", f, "-vn", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32).reshape(-1, 2)


if __name__ == "__main__": main()
