import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(1, str(SKILL.parent / "dharma-cortes/scripts"))


def pastas(video):
    video = Path(video).resolve()
    if not video.is_file():
        raise SystemExit(f"Vídeo não encontrado: {video}")
    saida = video.parent / f"{video.stem}-edicao"
    trabalho = saida / ".trabalho"
    for p in ("lotes", "revisao", "conferencia"):
        (trabalho / p).mkdir(parents=True, exist_ok=True)
    return video, saida, trabalho


def ler(arquivo, padrao=None):
    if not arquivo.exists():
        if padrao is None:
            raise SystemExit(f"Arquivo não encontrado: {arquivo}")
        return padrao
    try:
        return json.loads(arquivo.read_text())
    except json.JSONDecodeError as e:
        raise SystemExit(f"JSON inválido em {arquivo}: {e}")


def gravar(arquivo, dados):
    parcial = arquivo.with_suffix(".parcial")
    parcial.write_text(json.dumps(dados, ensure_ascii=False, indent=1))
    parcial.replace(arquivo)


def escrever_frases(trabalho, frases):
    correcoes = ler(trabalho / "correcoes.json", {})
    ocr = ler(trabalho / "ocr.json", {})
    linhas = []
    for x in frases:
        k = str(x["id"])
        t = f"{k}\t{x['i']:.2f}-{x['f']:.2f}\t{x['conf']:.2f}\t{correcoes.get(k, x['zh'])}"
        if k in ocr:
            t += f"\tOCR: {ocr[k]}"
        linhas.append(t)
    (trabalho / "frases.txt").write_text("\n".join(linhas) + "\n")


def srt(arquivo, eventos):
    def h(s):
        ms = round(s * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

    arquivo.write_text("\n".join(f"{n}\n{h(i)} --> {h(f)}\n{t}\n" for n, (i, f, t) in enumerate(eventos, 1)))


def texto(arquivo, eventos):
    def h(s):
        s = int(s)
        return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}"

    arquivo.write_text("".join(f"[{h(i)}] {t}\n" for i, _, t in eventos))


def salvar_transcricao(video, saida, trabalho, frases):
    correcoes = ler(trabalho / "correcoes.json", {})
    ev = [(x["i"], x["f"], correcoes.get(str(x["id"]), x["zh"])) for x in frases]
    srt(saida / f"{video.stem}.transcricao-zh.srt", ev)
    texto(saida / f"{video.stem}.transcricao-zh.txt", ev)
