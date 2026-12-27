import subprocess

import os

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import cv2
import numpy as np

from comum import MODELOS, rodar



def quadros(video, inicio, dur, w, h, fps):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{inicio:.3f}", "-i", str(video), "-t", f"{dur:.3f}", "-an", "-vf", f"fps={fps}:start_time=0,scale={w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], stdout=subprocess.PIPE)
    try:
        while True:
            b = p.stdout.read(w * h * 3)
            if len(b) < w * h * 3:
                break
            yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally:
        p.stdout.close()
        p.kill()
        p.wait()


def detectar(video, inicio, dur, info, taxa=6):
    W, H = info["largura"], info["altura"]
    w = min(1280, W) // 2 * 2
    h = round(H * w / W) // 2 * 2
    det = cv2.FaceDetectorYN.create(str(MODELOS / "face_detection_yunet_2023mar.onnx"), "", (w, h), 0.7, 0.3, 50)
    trilhas, anterior = [], None
    total = 0
    for n, q in enumerate(quadros(video, inicio, dur, w, h, taxa)):
        total += 1
        cinza = cv2.GaussianBlur(cv2.cvtColor(q, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.int16)
        _, faces = det.detect(q)
        for f in faces if faces is not None else []:
            x, y, fw, fh = f[:4]
            cx, cy = x + fw / 2, y + fh / 2
            mov = 0.0
            if anterior is not None:
                a, b, c, d = max(0, int(y)), int(y + fh), max(0, int(x)), int(x + fw)
                dif = np.abs(cinza[a:b, c:d] - anterior[a:b, c:d])
                mov = float((dif > 6).mean()) if dif.size else 0.0
            livres = [t for t in trilhas if t["amostras"][-1][0] != n]
            perto = min(livres, key=lambda t: np.hypot(t["amostras"][-1][1] - cx, t["amostras"][-1][2] - cy), default=None)
            if perto is None or np.hypot(perto["amostras"][-1][1] - cx, perto["amostras"][-1][2] - cy) > 1.2 * fh:
                perto = {"amostras": [], "mov": []}
                trilhas.append(perto)
            perto["amostras"].append((n, cx, cy, fw, fh))
            perto["mov"].append(mov)
        anterior = cinza
    if not trilhas or not total:
        raise SystemExit("Nenhum rosto encontrado neste trecho. Informe 'quadro' no plano ou escolha outro trecho.")
    k = W / w
    for t in trilhas:
        t["mov"] = float(np.mean(t["mov"]))
        t["cobertura"] = len(t["amostras"]) / total
        t["nota"] = t["cobertura"] * min(t["mov"], 0.3) * np.sqrt(np.median([s[4] for s in t["amostras"]]))
        t["amostras"] = [(s[0] / taxa, *(v * k for v in s[1:])) for s in t["amostras"]]
    trilhas.sort(key=lambda t: -t["nota"])
    return trilhas


def quadro_da_pessoa(video, inicio, dur, info, trilha):
    W, H = info["largura"], info["altura"]
    amostras = []
    for x in np.linspace(0.05, 0.95, 9):
        b = rodar(["ffmpeg", "-v", "error", "-ss", f"{inicio + dur * x:.3f}", "-i", video, "-frames:v", "1", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"])
        if len(b) == W * H * 3:
            amostras.append(np.frombuffer(b, np.uint8).reshape(H, W, 3))
    m = np.median(np.stack(amostras), 0).max(2).astype(np.float32)
    s = np.array(trilha["amostras"])
    cx, cy, fw, fh = np.median(s[:, 1:], 0)
    x0, x1 = int(max(0, cx - fw / 2)), int(min(W, cx + fw / 2))
    y0, y1 = int(max(0, cy - fh / 2)), int(min(H, cy + fh / 2))

    def vao(faixa):
        return faixa.std() < 2.5 and faixa.mean() < 48

    def buscar(pos, passo, limite, pega):
        seguidos = 0
        while 0 <= pos < limite:
            seguidos = seguidos + 1 if vao(pega(pos)) else 0
            if seguidos == 3:
                return pos - passo * 2
            pos += passo
        return -1 if passo < 0 else limite

    a = buscar(x0, -1, W, lambda c: m[y0:y1, c]) + 1
    b = buscar(x1 - 1, 1, W, lambda c: m[y0:y1, c])
    c = buscar(y0, -1, H, lambda l: m[l, max(a, x0) : min(b, x1)]) + 1
    d = buscar(y1 - 1, 1, H, lambda l: m[l, max(a, x0) : min(b, x1)])
    if b - a < 1.4 * fw or d - c < 1.3 * fh:
        return [0, 0, W, H], False
    return [a, c, b - a, d - c], True


def suavizar(v, fps, folga, sigma=0.55):
    v = np.asarray(v, float)
    r = v.copy()
    atual = float(np.median(v[: max(1, int(fps))]))
    for i, x in enumerate(v):
        if x > atual + folga:
            atual = x - folga
        elif x < atual - folga:
            atual = x + folga
        r[i] = atual
    k = int(3 * sigma * fps)
    g = np.exp(-0.5 * (np.arange(-k, k + 1) / (sigma * fps)) ** 2)
    return np.convolve(np.pad(r, k, mode="edge"), g / g.sum(), "valid")


def caminho(trilha, tempos, fps, quadro):
    s = np.array(trilha["amostras"])

    def mediana(v, k=2):
        p = np.pad(v, k, mode="edge")
        return np.array([np.median(p[i : i + 2 * k + 1]) for i in range(len(v))])

    fh = float(np.median(s[:, 4]))
    x = np.interp(tempos, s[:, 0], mediana(s[:, 1]))
    y = np.interp(tempos, s[:, 0], mediana(s[:, 2]))
    qx, qy, qw, qh = quadro
    margem = 3 if qw > 200 else 0
    qx, qy, qw, qh = qx + margem, qy + margem, qw - 2 * margem, qh - 2 * margem
    escala = min(420 / fh, 3.0)
    escala = max(escala, 1080 / qw, 1300 / qh)
    alto = int(min(1920, qh * escala)) // 2 * 2
    lw, lh = 1080 / escala, alto / escala
    cx = suavizar(x, fps, 0.05 * lw)
    cy = suavizar(y, fps, 0.05 * lh)
    ox = np.clip(cx - lw / 2, qx, max(qx, qx + qw - lw))
    oy = np.clip(cy - 0.34 * lh, qy, max(qy, qy + qh - lh))
    queixo = (y + fh / 2 - oy) * escala
    return {"escala": escala, "alto": alto, "ox": ox, "oy": oy, "queixo": float(np.percentile(queixo, 90)), "rosto": fh * escala}


def enquadrar(q, escala, alto, ox, oy):
    m = np.array([[escala, 0, -ox * escala + (escala - 1) / 2], [0, escala, -oy * escala + (escala - 1) / 2]], np.float64)
    r = cv2.warpAffine(q, m, (1080, alto), flags=cv2.INTER_LANCZOS4 if escala >= 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    if escala > 1.4:
        r = cv2.addWeighted(r, 1.35, cv2.GaussianBlur(r, (0, 0), 2.0), -0.35, 0)
    if alto >= 1920:
        return r
    falta = 1920 - alto
    mistura = 160
    n = falta + mistura
    tira = cv2.resize(r[alto - 90 :], (54, 1), interpolation=cv2.INTER_AREA)
    tira = cv2.GaussianBlur(tira, (0, 0), 9).astype(np.float32)
    luz = np.linspace(0.6, 0.18, n, dtype=np.float32)[:, None, None]
    fundo = cv2.resize(tira, (1080, 1), interpolation=cv2.INTER_CUBIC).clip(0, 255) * luz
    saida = np.empty((1920, 1080, 3), np.uint8)
    saida[:alto] = r
    peso = np.linspace(0, 1, mistura, dtype=np.float32)[:, None, None]
    faixa = r[alto - mistura :].astype(np.float32) * (1 - peso) + fundo[:mistura] * peso
    saida[alto - mistura : alto] = faixa.astype(np.uint8)
    saida[alto:] = fundo[mistura:].astype(np.uint8)
    return saida
