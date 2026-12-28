import argparse
import subprocess

import numpy as np
from base import escrever_frases, gravar, ler, pastas


def quadro(video, t, topo, altura):
    f = f"scale=1920:1080,crop=1920:{altura}:0:{topo}"
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(video), "-frames:v", "1", "-vf", f, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    if len(r.stdout) != 1920 * altura * 3:
        return None
    return np.frombuffer(r.stdout, np.uint8).reshape(altura, 1920, 3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--confianca", type=float, default=0.5)
    p.add_argument("--ids", type=int, nargs="*")
    p.add_argument("--topo", type=int, default=860)
    p.add_argument("--altura", type=int, default=150)
    a = p.parse_args()
    from rapidocr import RapidOCR

    video, _, trabalho = pastas(a.video)
    frases = ler(trabalho / "frases.json")
    ocr = ler(trabalho / "ocr.json", {})
    alvo = [x for x in frases if (x["id"] in a.ids if a.ids else x["conf"] < a.confianca) and str(x["id"]) not in ocr]
    print(f"{len(alvo)} de {len(frases)} frases para conferir", flush=True)
    leitor = RapidOCR()
    for n, x in enumerate(alvo, 1):
        d = x["f"] - x["i"]
        pontos = [0.5] if d < 1.5 else [0.25, 0.8] if d < 4 else [0.15, 0.5, 0.85]
        textos = []
        for k in pontos:
            q = quadro(video, x["i"] + 0.2 + k * d, a.topo, a.altura)
            r = leitor(q) if q is not None else None
            if r is None or not r.txts:
                continue
            itens = sorted(zip(r.boxes, r.txts, r.scores), key=lambda y: y[0][:, 0].min())
            t = "".join(y[1] for y in itens if y[2] > 0.7 and np.ptp(y[0][:, 1]) > 45)
            if t and t not in textos:
                textos.append(t)
        ocr[str(x["id"])] = " / ".join(textos) or "(sem legenda legível)"
        if n % 25 == 0:
            gravar(trabalho / "ocr.json", ocr)
            print(f"{n} conferidas", flush=True)
    gravar(trabalho / "ocr.json", ocr)
    escrever_frases(trabalho, frases)
    print(f"Pronto: {trabalho / 'frases.txt'}")


if __name__ == "__main__":
    main()
