import json
import sys
import wave

import numpy as np
import torch
from qwen_asr import Qwen3ForcedAligner


def main():
    audio, modelo, entrada, saida = sys.argv[1:5]
    with wave.open(audio) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    gpu = torch.cuda.is_available()
    m = Qwen3ForcedAligner.from_pretrained(modelo, dtype=torch.bfloat16 if gpu else torch.float32, device_map="cuda:0" if gpu else "cpu")
    blocos = json.load(open(entrada))
    for b in blocos:
        texto = b["texto"]
        b["tempos"] = [None] * len(texto)
        if not any(c.isalnum() for c in texto):
            continue
        k = 0
        for y in m.align(audio=(x[int(b["i"] * 16000) : int(b["f"] * 16000)], 16000), text=texto, language="Chinese")[0]:
            passo = (y.end_time - y.start_time) / max(len(y.text), 1)
            for n, c in enumerate(y.text):
                achado = texto.find(c, k)
                if achado < 0 or achado - k > 8:
                    continue
                b["tempos"][achado] = [b["i"] + y.start_time + n * passo, b["i"] + y.start_time + (n + 1) * passo]
                k = achado + 1
    json.dump(blocos, open(saida, "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()
