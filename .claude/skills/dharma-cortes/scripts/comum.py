import ctypes
import json
import os
import re
import subprocess
import unicodedata
from fractions import Fraction
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
RAIZ = Path(os.environ.get("DHARMA_CORTES_DIR", Path(__file__).resolve().parents[4]))
MODELOS = RAIZ / "modelos"


def rodar(args, **kw):
    r = subprocess.run([str(a) for a in args], capture_output=True, **kw)
    if r.returncode:
        raise SystemExit(f"Falha em {args[0]}:\n{r.stderr.decode(errors='replace')[-2000:]}")
    return r.stdout


def info_video(video):
    d = json.loads(rodar(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        raise SystemExit("O arquivo não tem vídeo.")
    if not any(s["codec_type"] == "audio" for s in d["streams"]):
        raise SystemExit("O arquivo não tem áudio.")
    fps = Fraction(v.get("avg_frame_rate") or "0/1") if v.get("avg_frame_rate") != "0/0" else Fraction(0)
    if not 23 <= fps <= 60:
        fps = Fraction(30)
    fps = min((Fraction(24000, 1001), Fraction(24), Fraction(25), Fraction(30000, 1001), Fraction(30), Fraction(50), Fraction(60)), key=lambda x: abs(x - fps))
    return {"largura": v["width"], "altura": v["height"], "fps": fps, "duracao": float(d["format"]["duration"])}


def pastas(video):
    video = Path(video).resolve()
    if not video.is_file():
        raise SystemExit(f"Vídeo não encontrado: {video}")
    saida = video.parent / f"{video.stem}_cortes"
    trabalho = saida / ".trabalho"
    trabalho.mkdir(parents=True, exist_ok=True)
    return video, saida, trabalho


def carregar_cuda():
    base = Path(__import__("sys").prefix)
    for lib in sorted(base.glob("lib/python*/site-packages/nvidia/*/lib/*.so*")):
        try:
            ctypes.CDLL(str(lib), mode=ctypes.RTLD_GLOBAL)
        except OSError:
            pass


def codificador():
    opcoes = [
        ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "16M", "-bufsize", "24M"],
        ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "16M", "-bufsize", "24M"],
        ["-c:v", "libopenh264", "-b:v", "10M", "-maxrate", "14M"],
    ]
    for o in opcoes:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=1080x1920:d=0.2", "-pix_fmt", "yuv420p", *o, "-f", "null", "-"], capture_output=True)
        if r.returncode == 0:
            return o
    raise SystemExit("Nenhum codificador H.264 funciona neste ffmpeg.")


def normalizar(texto):
    t = unicodedata.normalize("NFKD", texto.lower())
    return re.sub(r"[^a-z0-9]+", "", "".join(c for c in t if not unicodedata.combining(c)))


def slug(texto):
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:60].strip("-")


def relogio(s):
    s = int(s)
    return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"
