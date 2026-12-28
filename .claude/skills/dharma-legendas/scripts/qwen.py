import base64
import io
import json
import math
import re
import subprocess
import time
import wave

from base import SKILL
from servidor import RAIZ, SERVIDOR, servidor

MODELO = RAIZ / "modelos/qwen/Qwen3-ASR-1.7B-Q8_0.gguf"
PROJETOR = RAIZ / "modelos/qwen/mmproj-Qwen3-ASR-1.7B-BF16.gguf"
ALINHADOR = RAIZ / "modelos/qwen/alinhador"
PYTHON = RAIZ / ".venv-qwen/bin/python"


def faltando():
    return [str(x) for x in (SERVIDOR, MODELO, PROJETOR, ALINHADOR / "model.safetensors", PYTHON) if not x.exists()]


def gravar_wav(destino, sinal):
    with wave.open(destino, "wb") as o:
        o.setnchannels(1)
        o.setsampwidth(2)
        o.setframerate(16000)
        o.writeframes((sinal.clip(-1, 1) * 32767).astype("<i2").tobytes())


def dividir_audio(sinal, maximo=25):
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    r = []
    for p in get_speech_timestamps(sinal, VadOptions(min_silence_duration_ms=400, speech_pad_ms=200, max_speech_duration_s=maximo)):
        a, b = p["start"] / 16000, p["end"] / 16000
        if r and b - r[-1]["i"] <= maximo:
            r[-1]["f"] = b
        else:
            r.append({"i": a, "f": b})
    return r


def ler_resposta(resposta):
    e = resposta["choices"][0]
    texto = (e["message"].get("content") or "").strip()
    simbolos, dados = [], bytearray()
    for t in (e.get("logprobs") or {}).get("content", []):
        b = bytes(t.get("bytes") or t["token"].encode())
        dados += b
        simbolos += [math.exp(t["logprob"])] * len(b)
    pos = bytes(dados).rfind(texto.encode())
    conf = []
    for c in texto:
        n = len(c.encode())
        conf.append(min(simbolos[pos : pos + n]) if pos >= 0 else 0.0)
        pos += n if pos >= 0 else 0
    return texto, conf, e.get("finish_reason")


def transcrever(sinal, blocos, contexto, trabalho):
    with servidor(["-m", MODELO, "--mmproj", PROJETOR], trabalho / "qwen.log") as pedir:
        t0 = time.time()
        for n, x in enumerate(blocos, 1):
            f = io.BytesIO()
            gravar_wav(f, sinal[int(x["i"] * 16000) : int(x["f"] * 16000)])
            audio = {"type": "input_audio", "input_audio": {"data": base64.b64encode(f.getvalue()).decode(), "format": "wav"}}
            corpo = {"messages": [{"role": "system", "content": contexto}, {"role": "user", "content": [audio]}], "temperature": 0, "max_tokens": 600, "logprobs": True}
            x["texto"], x["conf"], fim = ler_resposta(pedir(corpo))
            letras = len(re.findall(r"\w", x["texto"]))
            if fim == "length" or letras > 12 * (x["f"] - x["i"]) or not letras:
                print(f"CONFERIR {x['i']:.0f}-{x['f']:.0f} s: texto vazio, repetido ou longo demais", flush=True)
            if n % 10 == 0:
                print(f"{n} de {len(blocos)} trechos em {time.time() - t0:.0f} s", flush=True)
    return blocos


def alinhar(sinal, blocos, trabalho):
    entrada, saida, audio = trabalho / "alinhar.json", trabalho / "alinhado.json", trabalho / "audio16.wav"
    gravar_wav(str(audio), sinal)
    entrada.write_text(json.dumps(blocos, ensure_ascii=False))
    r = subprocess.run([str(PYTHON), str(SKILL / "scripts/alinhar.py"), str(audio), str(ALINHADOR), str(entrada), str(saida)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"Falha no alinhador:\n{r.stderr[-2000:]}")
    d = json.loads(saida.read_text())
    for x in (entrada, saida, audio):
        x.unlink()
    return d
