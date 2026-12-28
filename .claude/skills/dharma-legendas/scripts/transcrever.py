import argparse
import re
import time

import qwen
from base import SKILL, escrever_frases, gravar, ler, pastas, salvar_transcricao
from audio import extrair, ler_audio
from comum import MODELOS, carregar_cuda, info_video, relogio

FIM = "。？！?!；;"
VIRGULA = "，,、"


def frases(palavras):
    r, g = [], []

    def fechar():
        t = "".join(w["t"] for w in g).strip()
        if re.search(r"\w", t):
            r.append({"id": len(r) + 1, "i": g[0]["i"], "f": g[-1]["f"], "zh": t, "conf": round(min(w["p"] for w in g), 2)})
        g.clear()

    for w in palavras:
        if g:
            pausa = w["i"] - g[-1]["f"]
            ultimo = g[-1]["t"][-1:]
            dur = g[-1]["f"] - g[0]["i"]
            if pausa >= 0.35 or ultimo in FIM or (ultimo in VIRGULA and dur >= 1) or w["f"] - g[0]["i"] > 6 or w["s"] != g[-1]["s"]:
                fechar()
        g.append(w)
    if g:
        fechar()
    return unir_soltas(r)


def unir_soltas(r):
    s = []
    for x in r:
        a = s[-1] if s else None
        solta = a and len(re.findall(r"\w", a["zh"])) <= 1 and a["zh"][-1] not in FIM + VIRGULA
        if solta and x["i"] - a["f"] <= 1.5 and x["f"] - a["i"] <= 7:
            s[-1] = {**x, "i": a["i"], "zh": a["zh"] + x["zh"], "conf": min(a["conf"], x["conf"])}
        else:
            s.append(x)
    return [{**x, "id": n} for n, x in enumerate(s, 1)]


def com_qwen(sinal, contexto, trabalho):
    blocos = qwen.transcrever(sinal, qwen.dividir_audio(sinal), contexto, trabalho)
    print("Marcando os tempos com o alinhador do Qwen", flush=True)
    palavras = []
    for n, b in enumerate(qwen.alinhar(sinal, blocos, trabalho)):
        t = b["i"]
        for c, p, tempo in zip(b["texto"], b["conf"], b["tempos"]):
            if c.isalnum():
                i, f = tempo or (t, t)
                t = f
                palavras.append({"t": c, "i": round(i, 2), "f": round(f, 2), "p": p, "s": n})
            elif palavras and palavras[-1]["s"] == n:
                palavras[-1]["t"] += c
    return palavras


def com_whisper(sinal, contexto, dispositivo):
    carregar_cuda()
    import ctranslate2
    from faster_whisper import WhisperModel

    gpu = dispositivo == "cuda" or (dispositivo == "auto" and ctranslate2.get_cuda_device_count() > 0)
    w = WhisperModel("large-v3-turbo", device="cuda" if gpu else "cpu", compute_type="float16" if gpu else "int8", download_root=str(MODELOS / "whisper"))
    partes, _ = w.transcribe(
        sinal,
        language="zh",
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 400, "speech_pad_ms": 200},
        condition_on_previous_text=False,
        hotwords=contexto,
        beam_size=5,
    )
    palavras, marco = [], 0
    for n, s in enumerate(partes):
        palavras += [{"t": x.word.strip(), "i": round(x.start, 2), "f": round(x.end, 2), "p": x.probability, "s": n} for x in s.words or [] if x.word.strip()]
        if s.end - marco >= 60:
            marco = s.end
            print(f"{relogio(s.end)} transcritos", flush=True)
    return palavras


def refazer_tempos(sinal, trabalho):
    r = ler(trabalho / "frases.json")
    correcoes = ler(trabalho / "correcoes.json", {})
    blocos = qwen.dividir_audio(sinal)
    for b in blocos:
        b["texto"], b["donos"] = "", []
    for x in r:
        meio = (x["i"] + x["f"]) / 2
        b = min(blocos, key=lambda y: max(y["i"] - meio, meio - y["f"], 0))
        t = correcoes.get(str(x["id"]), x["zh"])
        b["texto"] += t
        b["donos"] += [x["id"]] * len(t)
    novos = {}
    for b in qwen.alinhar(sinal, blocos, trabalho):
        for dono, tempo in zip(b["donos"], b["tempos"]):
            if tempo:
                novos.setdefault(dono, []).append(tempo)
    mudancas = []
    for x in r:
        if x["id"] in novos:
            i, f = round(novos[x["id"]][0][0], 2), round(novos[x["id"]][-1][1], 2)
            mudancas.append(abs(i - x["i"]))
            x["i"], x["f"] = i, max(f, i + 0.05)
    for a, b in zip(r, r[1:]):
        b["i"] = max(b["i"], a["i"] + 0.05)
        a["f"] = min(a["f"], b["i"])
        b["f"] = max(b["f"], b["i"] + 0.05)
    mudancas.sort()
    print(f"{len(mudancas)} de {len(r)} frases com tempo refeito; mudança mediana {mudancas[len(mudancas) // 2]:.2f} s, maior {mudancas[-1]:.2f} s")
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--motor", choices=["auto", "qwen", "whisper"], default="auto")
    p.add_argument("--dispositivo", choices=["auto", "cuda", "cpu"], default="auto")
    p.add_argument("--refazer", action="store_true")
    p.add_argument("--so-tempos", action="store_true")
    a = p.parse_args()
    video, saida, trabalho = pastas(a.video)
    destino = trabalho / "frases.json"
    if destino.exists() and not (a.refazer or a.so_tempos):
        print(f"Transcrição já existe: {destino}")
        return
    falta = qwen.faltando()
    if falta and (a.motor == "qwen" or a.so_tempos):
        raise SystemExit("Qwen não instalado. Rode instalar_modelos.py. Faltam: " + ", ".join(falta))
    motor = a.motor if a.motor != "auto" else "whisper" if falta else "qwen"
    if a.motor == "auto" and falta:
        print("AVISO: Qwen não instalado, usando o Whisper. Rode instalar_modelos.py para melhor resultado.", flush=True)
    info = info_video(video)
    t0 = time.time()
    sinal = ler_audio(extrair(video, trabalho), 0, info["duracao"], 16000, 1)[:, 0]
    if a.so_tempos:
        gravar(trabalho / "frases.antes-dos-tempos.json", ler(destino))
        r = refazer_tempos(sinal, trabalho)
    else:
        contexto = (SKILL / "references/glossario-zh.txt").read_text().strip()
        print(f"Motor {motor}; duração {relogio(info['duracao'])}", flush=True)
        r = frases(com_qwen(sinal, contexto, trabalho) if motor == "qwen" else com_whisper(sinal, contexto, a.dispositivo))
        if not r:
            raise SystemExit("Nenhuma fala encontrada.")
        derivados = [trabalho / "correcoes.json", trabalho / "ocr.json", trabalho / "traducoes.json", *(trabalho / "lotes").glob("*.json"), *(trabalho / "revisao").glob("*")]
        if any(x.exists() for x in derivados):
            antiga = trabalho / f"anterior-{int(time.time())}"
            for x in derivados:
                if x.exists():
                    (antiga / x.parent.name).mkdir(parents=True, exist_ok=True)
                    x.rename(antiga / x.parent.name / x.name)
            print(f"Correções e traduções antigas movidas para {antiga}")
    gravar(destino, r)
    escrever_frases(trabalho, r)
    salvar_transcricao(video, saida, trabalho, r)
    print(f"{len(r)} frases em {time.time() - t0:.0f} s: {trabalho / 'frases.txt'}")


if __name__ == "__main__":
    main()
