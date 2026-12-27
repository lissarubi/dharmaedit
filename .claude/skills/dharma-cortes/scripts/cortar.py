import argparse
import json
import subprocess
import wave

import cv2
import numpy as np

import audio
import legenda
import rosto
from comum import codificador, info_video, pastas, relogio, rodar, slug


def texto_entrega(c, palavras, inicio, fim, avisos):
    tags = " ".join("#" + t.lstrip("#") for t in c.get("tags", []))
    revisar = [*c.get("revisar", []), *avisos]
    return "\n".join([
        "TÍTULO SUGERIDO", c["titulo"], "",
        "DESCRIÇÃO", c.get("descricao", ""), "",
        "TAGS", tags, "",
        "TRANSCRIÇÃO", " ".join(w["t"] for w in palavras), "",
        "ORIGEM", f"{relogio(inicio)} a {relogio(fim)} no vídeo original", "",
        "NOTA E MOTIVO", f"{c.get('nota', '-')}/100. {c.get('motivo', '')}", "",
        "REVISAR ANTES DE PUBLICAR", *([f"- {r}" for r in revisar] or ["- Conferir o corte inteiro."]), "",
    ])


def cortar(video, saida, trabalho, info, transcricao, c, cod, refazer):
    nome = f"{int(c['id']):02d}-{slug(c['titulo'])}"
    final = saida / f"{nome}.mp4"
    if final.exists() and not refazer:
        return {"id": c["id"], "arquivo": final.name, "situacao": "já existia"}
    todas = [w for s in transcricao["segmentos"] for w in s["palavras"]]
    ids = [i for i, w in enumerate(todas) if c["inicio"] <= (w["i"] + w["f"]) / 2 <= c["fim"]]
    if not ids:
        raise SystemExit(f"Corte {c['id']}: nenhuma palavra no intervalo.")
    dentro = todas[ids[0] : ids[-1] + 1]
    antes = todas[ids[0] - 1]["f"] if ids[0] else 0.0
    depois = todas[ids[-1] + 1]["i"] if ids[-1] + 1 < len(todas) else info["duracao"]
    inicio = max(0.0, min(dentro[0]["i"], max(antes, dentro[0]["i"] - 0.15)))
    fim = min(info["duracao"], max(dentro[-1]["f"], min(depois - 0.05, dentro[-1]["f"] + 0.7)))
    fps = info["fps"]
    dur = fim - inicio
    palavras = [{**w, "i": max(0, w["i"] - inicio), "f": w["f"] - inicio} for w in dentro]
    arquivo_som = audio.extrair(video, trabalho)
    som = audio.ler_audio(arquivo_som, inicio, fim)
    mono = audio.ler_audio(arquivo_som, inicio, fim, 16000, 1)[:, 0]
    preservar = [(a - inicio, b - inicio) for a, b in c.get("preservar", [])]
    manter, pausas, ativo = audio.planejar(mono, palavras, dur, preservar)
    palavras = audio.ajustar_palavras(palavras, ativo)
    faixas = [(round(a * fps), round(b * fps)) for a, b in manter]
    faixas = [(a, b) for a, b in faixas if b > a]

    avisos = []
    trilhas = rosto.detectar(video, inicio, dur, info)
    trilha = trilhas[0]
    if "rosto" in c:
        px, py = c["rosto"]
        trilha = min(trilhas, key=lambda t: np.hypot(np.median([s[1] for s in t["amostras"]]) - px, np.median([s[2] for s in t["amostras"]]) - py))
    if len(trilhas) > 1 and trilhas[1]["nota"] > 0.5 * trilhas[0]["nota"] and "rosto" not in c:
        avisos.append("Mais de um rosto em movimento: conferir se a pessoa certa foi enquadrada.")
    if trilha["cobertura"] < 0.85:
        avisos.append(f"Rosto detectado em só {trilha['cobertura']:.0%} do trecho: conferir o enquadramento.")
    if "quadro" in c:
        quadro, achou = c["quadro"], True
    else:
        quadro, achou = rosto.quadro_da_pessoa(video, inicio, dur, info, trilha)
    if not achou:
        avisos.append("Limite do quadro da pessoa não identificado: conferir se aparecem vizinhos ou nomes.")

    origem = np.concatenate([np.arange(a, b) for a, b in faixas])
    cam = rosto.caminho(trilha, origem / float(fps), float(fps), quadro)
    if cam["escala"] > 3:
        avisos.append(f"Imagem ampliada {cam['escala']:.1f}x: nitidez baixa.")

    inicio_saida, mapa = 0, []
    for a, b in faixas:
        mapa.append((a / float(fps), b / float(fps), inicio_saida / float(fps)))
        inicio_saida += b - a
    total = inicio_saida / float(fps)

    def saida_t(t):
        for a, b, o in mapa:
            if t < a:
                return o
            if t <= b:
                return o + t - a
        return total

    legendas = legenda.corrigir([{**w, "i": saida_t(w["i"]), "f": saida_t(w["f"])} for w in palavras], c.get("correcoes", {}))
    topo = int(min(max(cam["queixo"] + 45, 760), 1060))
    legenda.gerar(legendas, topo, total, trabalho / f"{nome}.ass")
    if cam["queixo"] > 1040:
        avisos.append("Rosto muito próximo: a legenda pode encostar no queixo.")

    wav = trabalho / f"{nome}.wav"
    x = audio.montar(som, faixas, float(fps), pausas)
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(audio.TAXA)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())

    parcial = trabalho / f"{nome}.parcial.mp4"
    p = subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "1080x1920", "-r", str(fps), "-i", "-", "-i", wav.name,
        "-vf", f"ass={nome}.ass,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000",
        *cod, "-g", str(round(fps * 2)), "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", parcial.name,
    ], stdin=subprocess.PIPE, cwd=trabalho)
    destino = {int(q): n for n, q in enumerate(origem)}
    feitos, ultimo = 0, None
    try:
        for n, q in enumerate(rosto.quadros(video, inicio, dur + 0.2, info["largura"], info["altura"], fps)):
            k = destino.get(n)
            if k is None:
                if n > origem[-1]:
                    break
                continue
            ultimo = rosto.enquadrar(q, cam["escala"], cam["alto"], cam["ox"][k], cam["oy"][k])
            p.stdin.write(ultimo.tobytes())
            feitos += 1
        while ultimo is not None and feitos < len(origem):
            p.stdin.write(ultimo.tobytes())
            feitos += 1
        p.stdin.close()
    except BrokenPipeError:
        pass
    if p.wait() or not feitos:
        raise SystemExit(f"Corte {c['id']}: falha ao renderizar.")
    parcial.replace(final)

    removido = 1 - total / dur
    if removido > 0.25:
        avisos.append(f"{removido:.0%} do trecho era pausa e foi removido: conferir o ritmo.")
    if total > 175:
        avisos.append(f"Duração de {total:.0f} s, acima do teto de 175 s.")
    elif total < 20:
        avisos.append(f"Duração de apenas {total:.0f} s.")
    (saida / f"{nome}.txt").write_text(texto_entrega(c, legendas, inicio, fim, avisos))

    amostras = []
    for t in (0.5, total / 2, max(0, total - 1)):
        b = rodar(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1", "-vf", "scale=540:960", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"])
        amostras.append(np.frombuffer(b, np.uint8).reshape(960, 540, 3))
    pasta = trabalho / "conferencia"
    pasta.mkdir(exist_ok=True)
    cv2.imwrite(str(pasta / f"{nome}.jpg"), np.hstack(amostras))
    return {
        "id": c["id"], "arquivo": final.name, "situacao": "pronto", "duracao": round(total, 1), "original": round(dur, 1), "emendas": len(faixas) - 1,
        "quadro": [int(v) for v in quadro], "ampliacao": round(cam["escala"], 2), "altura_imagem": cam["alto"], "altura_rosto": round(cam["rosto"]),
        "queixo": round(cam["queixo"]), "topo_legenda": topo, "cobertura_rosto": round(trilha["cobertura"], 2), "avisos": avisos,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--plano")
    p.add_argument("--somente", type=int, nargs="+")
    p.add_argument("--refazer", action="store_true")
    a = p.parse_args()
    video, saida, trabalho = pastas(a.video)
    plano = json.loads(open(a.plano or trabalho / "cortes.json").read())
    transcricao = json.loads((trabalho / "transcricao.json").read_text())
    info = info_video(video)
    cod = codificador()
    print(f"Codificador: {cod[1]}", flush=True)
    relatorio = []
    for c in plano["cortes"]:
        if a.somente and c["id"] not in a.somente:
            continue
        r = cortar(video, saida, trabalho, info, transcricao, c, cod, a.refazer)
        relatorio.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
    (trabalho / "relatorio.json").write_text(json.dumps(relatorio, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
