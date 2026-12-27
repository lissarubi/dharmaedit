import argparse
import json
import time

from audio import extrair, ler_audio
from comum import MODELOS, SKILL, carregar_cuda, info_video, pastas, relogio


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--modelo")
    p.add_argument("--idioma", default="pt")
    p.add_argument("--dispositivo", choices=["auto", "cuda", "cpu"], default="auto")
    p.add_argument("--refazer", action="store_true")
    a = p.parse_args()
    video, _, trabalho = pastas(a.video)
    destino = trabalho / "transcricao.json"
    if destino.exists() and not a.refazer:
        print(f"Transcrição já existe: {destino}")
        return
    info = info_video(video)
    carregar_cuda()
    import ctranslate2
    from faster_whisper import WhisperModel

    gpu = a.dispositivo == "cuda" or (a.dispositivo == "auto" and ctranslate2.get_cuda_device_count() > 0)
    modelo = a.modelo or ("large-v3" if gpu else "large-v3-turbo")
    print(f"Modelo {modelo} em {'GPU' if gpu else 'CPU'}; duração {relogio(info['duracao'])}", flush=True)
    w = WhisperModel(modelo, device="cuda" if gpu else "cpu", compute_type="float16" if gpu else "int8", download_root=str(MODELOS / "whisper"))
    inicio = time.time()
    partes, _ = w.transcribe(
        ler_audio(extrair(video, trabalho), 0, info["duracao"], 16000, 1)[:, 0],
        language=a.idioma,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 700, "speech_pad_ms": 300},
        condition_on_previous_text=False,
        hotwords=(SKILL / "references/glossario.txt").read_text().strip(),
        beam_size=5,
    )
    segmentos = []
    marco = 0
    for s in partes:
        palavras = [{"t": x.word.strip(), "i": round(x.start, 3), "f": round(x.end, 3), "p": round(x.probability, 3)} for x in s.words or [] if x.word.strip()]
        segmentos.append({"i": round(s.start, 2), "f": round(s.end, 2), "texto": s.text.strip(), "palavras": palavras})
        if s.end - marco >= 60:
            marco = s.end
            print(f"{relogio(s.end)} transcritos em {time.time() - inicio:.0f} s", flush=True)
    destino.write_text(json.dumps({"modelo": modelo, "duracao": info["duracao"], "segmentos": segmentos}, ensure_ascii=False))
    (trabalho / "transcricao.txt").write_text("".join(f"[{s['i']:.2f}-{s['f']:.2f}] {s['texto']}\n" for s in segmentos))
    print(f"Pronto em {time.time() - inicio:.0f} s: {trabalho / 'transcricao.txt'}")


if __name__ == "__main__":
    main()
