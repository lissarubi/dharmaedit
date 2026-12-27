import numpy as np

from comum import rodar

TAXA = 48000


def extrair(video, trabalho):
    destino = trabalho / "audio.wav"
    if not destino.exists() or destino.stat().st_mtime < video.stat().st_mtime:
        parcial = trabalho / "audio.parcial.wav"
        rodar(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", 2, "-ar", TAXA, "-c:a", "pcm_s16le", "-rf64", "auto", parcial])
        parcial.replace(destino)
    return destino


def ler_audio(arquivo, inicio, fim, taxa=TAXA, canais=2):
    b = rodar(["ffmpeg", "-v", "error", "-ss", f"{inicio:.4f}", "-i", arquivo, "-t", f"{fim - inicio:.4f}", "-ac", canais, "-ar", taxa, "-f", "f32le", "-"])
    x = np.frombuffer(b, np.float32).reshape(-1, canais).copy()
    n = round((fim - inicio) * taxa)
    return x[:n] if len(x) >= n else np.pad(x, ((0, n - len(x)), (0, 0)))


def mapa_voz(mono16):
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    n = len(mono16) // 160
    q = mono16[: n * 160].reshape(n, 160)
    db = 20 * np.log10(np.sqrt((q ** 2).mean(1)) + 1e-6)
    db = np.convolve(np.pad(db, 1, mode="edge"), np.ones(3) / 3, "valid")
    fala = np.percentile(db, 90)
    ruido = max(np.percentile(db, 8), fala - 40)
    limiar = ruido + 0.35 * max(fala - ruido, 6)
    vad = np.zeros(n, bool)
    for s in get_speech_timestamps(mono16, VadOptions(threshold=0.5, min_speech_duration_ms=80, min_silence_duration_ms=120, speech_pad_ms=40)):
        vad[s["start"] // 160 : s["end"] // 160 + 1] = True
    return db, vad, limiar


def trechos(mascara):
    m = np.diff(np.concatenate([[0], mascara.astype(np.int8), [0]]))
    return list(zip(np.flatnonzero(m == 1), np.flatnonzero(m == -1)))


def alvo_pausa(d, anterior):
    if d < 0.45:
        return d
    p = anterior.rstrip("\"'”»)")
    if p.endswith("?") or "amituofo" in p.lower():
        return min(d, 1.0)
    if d <= 1:
        return 0.35
    return 0.6 if p.endswith((".", "!", "…")) else 0.4


def planejar(mono16, palavras, duracao, preservar):
    db, vad, limiar = mapa_voz(mono16)
    voz = np.zeros(len(db), bool)
    for w in palavras:
        voz[max(0, int(w["i"] * 100)) : int(w["f"] * 100) + 1] = True
    ativo = (vad | voz) & (db >= limiar)
    for a, b in trechos(ativo):
        if b - a < 5:
            ativo[a:b] = False
    for a, b in preservar:
        ativo[max(0, int(a * 100)) : int(b * 100) + 1] = True
    manter, cursor = [], 0.0
    pausas = []
    for a, b in trechos(~ativo):
        i, f = a / 100, min(b / 100, duracao)
        if a == 0 or b >= len(ativo):
            continue
        pausas.append((i, f))
        antes = [w for w in palavras if (w["i"] + min(w["f"], w["i"] + 0.4)) / 2 <= i]
        alvo = alvo_pausa(f - i, antes[-1]["t"] if antes else "")
        if f - i - alvo < 0.08:
            continue
        fica_antes = alvo * 0.6
        manter.append((cursor, i + fica_antes))
        cursor = f - (alvo - fica_antes)
    manter.append((cursor, duracao))
    return manter, pausas, ativo


def ajustar_palavras(palavras, ativo):
    r = []
    for w in palavras:
        a, b = max(0, int(w["i"] * 100)), min(len(ativo), int(w["f"] * 100) + 1)
        k = np.flatnonzero(ativo[a:b])
        x = dict(w)
        if len(k):
            blocos = trechos(ativo[a:b])
            maior = max(blocos, key=lambda t: t[1] - t[0])
            primeiro = blocos[0] if blocos[0][1] - blocos[0][0] >= 6 and maior[0] - blocos[0][1] < 25 else maior
            x["i"] = max(w["i"], (a + primeiro[0]) / 100 - 0.03)
            x["f"] = min(w["f"], (a + k[-1] + 1) / 100 + 0.05)
        r.append(x)
    return r


def montar(audio, quadros, fps, pausas):
    ganho = np.ones(len(audio), np.float32)
    for i, f in pausas:
        if f - i > 0.12:
            ganho[int((i + 0.05) * TAXA) : int((f - 0.03) * TAXA)] = 0.4
    n = int(0.015 * TAXA)
    ac = np.cumsum(np.concatenate([[0.0], np.pad(ganho, (n, n), mode="edge").astype(np.float64)]))
    ganho = ((ac[2 * n :] - ac[: -2 * n]) / (2 * n))[: len(audio)]
    x = audio * ganho[:, None].astype(np.float32)
    k = int(0.012 * TAXA)
    rampa = np.linspace(0, 1, k, dtype=np.float32)[:, None]
    partes = []
    for a, b in quadros:
        p = x[round(a / fps * TAXA) : round(b / fps * TAXA)].copy()
        if len(p) > 2 * k:
            p[:k] *= rampa
            p[-k:] *= rampa[::-1]
        partes.append(p)
    return np.concatenate(partes)
