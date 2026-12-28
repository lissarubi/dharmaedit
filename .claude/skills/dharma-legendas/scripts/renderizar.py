import argparse
import subprocess
import time

from base import ler, pastas
from comum import MODELOS, info_video, rodar

CODIFICADORES = [
    ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "21", "-b:v", "0", "-maxrate", "8M", "-bufsize", "16M"],
    ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M"],
    ["-c:v", "libopenh264", "-b:v", "4M", "-maxrate", "8M"],
]
BASE_LEGENDA = 195


def codificador():
    for o in CODIFICADORES:
        r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=1920x1080:d=0.2", "-pix_fmt", "yuv420p", *o, "-f", "null", "-"], capture_output=True)
        if r.returncode == 0:
            return o
    raise SystemExit("Nenhum codificador H.264 funciona neste ffmpeg.")


def conferir(video, pasta, duracao):
    import cv2

    modelo = MODELOS / "face_detection_yunet_2023mar.onnx"
    d = cv2.FaceDetectorYN.create(str(modelo), "", (960, 540), 0.7) if modelo.exists() else None
    if d is None:
        print("Detector de rosto ausente: conferir a posição só pelas imagens.")
    c = cv2.VideoCapture(str(video))
    cobertos = 0
    for n in range(12):
        t = duracao * (n + 0.5) / 12
        c.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, q = c.read()
        if not ok:
            continue
        q = cv2.resize(q, (960, 540))
        cv2.imwrite(str(pasta / f"{n + 1:02d}-{int(t)}s.jpg"), q)
        if d is not None:
            _, rostos = d.detect(q)
            if rostos is not None and any((r[1] - 0.2 * r[3]) * 2 < BASE_LEGENDA for r in rostos):
                cobertos += 1
    c.release()
    print(f"Imagens em {pasta}; quadros com cabeça na faixa da legenda: {cobertos} de 12")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--previa", type=float, nargs=2, metavar=("INICIO", "DURACAO"))
    p.add_argument("--refazer", action="store_true")
    a = p.parse_args()
    video, saida, trabalho = pastas(a.video)
    legenda = trabalho / "legenda.ass"
    if not legenda.exists():
        raise SystemExit("Rode legendar.py antes.")
    if not a.previa and ler(trabalho / "relatorio.json")["erros"]:
        raise SystemExit("Há erros em relatorio.json. Corrija antes de renderizar.")
    info = info_video(video)
    if info["largura"] <= info["altura"]:
        raise SystemExit("O vídeo não é horizontal.")
    destino = saida / (f"{video.stem}.previa.mp4" if a.previa else f"{video.stem}.pt-BR.mp4")
    if destino.exists() and not (a.refazer or a.previa):
        raise SystemExit(f"Já existe: {destino}. Use --refazer.")
    corte = ["-ss", f"{a.previa[0]}", "-t", f"{a.previa[1]}"] if a.previa else []
    parcial = destino.with_suffix(".parcial.mp4")
    t0 = time.time()
    rodar(["ffmpeg", "-v", "error", "-y", *corte, "-copyts", "-i", video, "-map", "0:v:0", "-map", "0:a:0", "-vf", "ass=legenda.ass,format=yuv420p", *codificador(), *(["-c:a", "aac", "-b:a", "160k"] if a.previa else ["-c:a", "copy"]), *(["-output_ts_offset", f"-{a.previa[0]}"] if a.previa else []), "-movflags", "+faststart", parcial], cwd=trabalho)
    parcial.replace(destino)
    final = info_video(destino)["duracao"]
    print(f"Pronto em {time.time() - t0:.0f} s: {destino} ({final:.1f} s)")
    esperado = min(a.previa[1], info["duracao"] - a.previa[0]) if a.previa else info["duracao"]
    if abs(final - esperado) > 1:
        print(f"AVISO: duração esperada {esperado:.1f} s")
    pasta = trabalho / "conferencia"
    for x in pasta.glob("*.jpg"):
        x.unlink()
    conferir(destino, pasta, final)


if __name__ == "__main__":
    main()
