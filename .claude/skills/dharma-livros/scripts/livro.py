import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
RAIZ = SKILL.parents[2]
LEGENDAS = SKILL.parent / "dharma-legendas"
FONTES = RAIZ / "modelos/fontes"
TIPOS = {"capitulo", "secao", "sutra", "sentido", "explicacao", "texto", "verso", "cont", "omitir"}


class Livro:
    def __init__(self, pdf):
        self.pdf = Path(pdf).resolve()
        if not self.pdf.is_file():
            raise SystemExit(f"Livro não encontrado: {self.pdf}")
        self.saida = self.pdf.parent / f"{self.pdf.stem}-traducao"
        self.trabalho = self.saida / ".trabalho"
        for p in ("lotes", "revisao", "conferencia"):
            (self.trabalho / p).mkdir(parents=True, exist_ok=True)
        self.arquivo = self.trabalho / "livro.json"
        self.dados = ler(self.arquivo, {})

    def salvar(self):
        gravar(self.arquivo, self.dados)

    def exigir(self, idioma=None):
        if not self.dados:
            raise SystemExit("Rode inspecionar.py primeiro.")
        if idioma and self.dados["idioma"] != idioma:
            raise SystemExit(f"Este passo é para livros em {idioma}; livro.json diz {self.dados['idioma']}.")


def ler(arquivo, padrao=None):
    arquivo = Path(arquivo)
    if not arquivo.exists():
        if padrao is None:
            raise SystemExit(f"Arquivo não encontrado: {arquivo}")
        return padrao
    try:
        return json.loads(arquivo.read_text())
    except json.JSONDecodeError as e:
        raise SystemExit(f"JSON inválido em {arquivo}: {e}")


def gravar(arquivo, dados):
    arquivo = Path(arquivo)
    parcial = arquivo.with_suffix(".parcial")
    parcial.write_text(json.dumps(dados, ensure_ascii=False, indent=1))
    parcial.replace(arquivo)


def glossario(livro):
    nomes = {"zh": ["glossario-zh.txt"], "en": ["glossario-en.txt"]}[livro.dados["idioma"]]
    arquivos = [SKILL / "references" / n for n in nomes] + [livro.trabalho / "glossario.txt"]
    if livro.dados["idioma"] == "zh":
        arquivos.insert(0, LEGENDAS / "references/glossario-pt.txt")
    g = {}
    for a in arquivos:
        if a.exists():
            g.update(x.strip().split("=", 1) for x in a.read_text().splitlines() if "=" in x)
    return sorted(g.items(), key=lambda x: -len(x[0]))


def nome_do_pdf(livro):
    titulo = (livro.dados.get("titulo_pt") or livro.pdf.stem).split(":")[0]
    return re.sub(r"[^\w-]+", "-", titulo).strip("-") + ".pdf"


def aplicar(livro, numeros=None):
    blocos = {x["id"]: dict(x) for x in ler(livro.trabalho / "rascunho.json")}
    erros, duvidas = [], []
    pasta = livro.trabalho / "revisao"
    arquivos = sorted(pasta.glob("lote-*.json")) if numeros is None else [pasta / f"lote-{int(n):02d}.json" for n in numeros]
    for f in arquivos:
        lote = livro.trabalho / "lotes" / f.with_suffix(".txt").name
        if not lote.exists():
            erros.append(f"{f.name}: não há lote correspondente")
            continue
        ids = {int(m) for m in re.findall(r"^#(\d+)\|", lote.read_text(), re.M)}
        try:
            r = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError) as e:
            erros.append(f"{f.name}: {e}")
            continue
        for sec in ("pt", "tipo", "dividir", "orig", "troca"):
            for k, v in r.get(sec, {}).items():
                k = int(k)
                if k not in ids:
                    erros.append(f"{f.name}: {sec} {k}: id fora do lote")
                elif sec == "tipo":
                    if v in TIPOS:
                        blocos[k]["tipo"] = v
                    else:
                        erros.append(f"{f.name}: tipo {k}: {v}")
                elif sec == "pt":
                    blocos[k]["pt"] = v
                elif sec == "dividir":
                    if all(p.get("tipo") in TIPOS and "orig" in p and "pt" in p for p in v):
                        blocos[k]["partes"] = v
                    else:
                        erros.append(f"{f.name}: dividir {k}: formato")
                else:
                    campo = "pt" if sec == "troca" else "orig"
                    if sec == "troca" and str(k) in r.get("pt", {}):
                        erros.append(f"{f.name}: troca {k}: também está em pt")
                        continue
                    for a, z in v:
                        n = blocos[k][campo].count(a)
                        if n != 1:
                            erros.append(f"{f.name}: {sec} {k}: '{a[:50]}' aparece {n} vezes")
                        else:
                            blocos[k][campo] = blocos[k][campo].replace(a, z)
        duvidas += r.get("duvidas", [])
    creditos = livro.dados.get("creditos_en", {})
    for x in blocos.values():
        x["pt"] = creditos.get(x["orig"], x["pt"])
    ajustes = ler(livro.trabalho / "ajustes.json", {})
    for k, v in ajustes.get("tipo", {}).items():
        blocos[int(k)]["tipo"] = v
    for k, v in ajustes.get("pt", {}).items():
        blocos[int(k)].pop("partes", None)
        blocos[int(k)]["pt"] = v
    for k, (apos, texto, *pagina) in ajustes.get("notas", {}).items():
        x = blocos[int(k)]
        if x["pt"].count(apos) != 1:
            erros.append(f"ajustes.json: notas {k}: '{apos[:50]}' aparece {x['pt'].count(apos)} vezes")
            continue
        x["pt"] = x["pt"].replace(apos, apos + "†")
        x["nota"] = texto
        x["nota_p"] = pagina[0] if pagina else None
    for a, z in ajustes.get("global", []):
        n = 0
        for x in blocos.values():
            for q in [x, *(x.get("partes") or [])]:
                n += q["pt"].count(a)
                q["pt"] = q["pt"].replace(a, z)
        if not n:
            erros.append(f"ajustes.json: '{a[:50]}' não aparece no livro")
    fora = {int(x) for x in ajustes.get("resolvidas", [])}
    duvidas = [d for d in duvidas if int(d["id"]) not in fora] + ajustes.get("duvidas", [])
    return blocos, erros, duvidas


def tocados(livro):
    r = {}
    for f in (livro.trabalho / "revisao").glob("lote-*.json"):
        d = ler(f)
        for k in {**d.get("pt", {}), **d.get("dividir", {})}:
            r[int(k)] = f.stem
    return r


def usar_ocr(livro, escolha):
    if escolha == "texto" and livro.dados["camada"] == "nenhuma":
        raise SystemExit("O PDF não tem texto para copiar. Use --leitura ocr.")
    r = escolha == "ocr" or escolha == "auto" and livro.dados["camada"] in ("nenhuma", "ruim")
    livro.dados["leitura"] = "ocr" if r else "texto"
    print("Leitura por OCR" if r else "Leitura copiando os caracteres do PDF", flush=True)
    return r


def linha_de_comando(descricao, *extras):
    import argparse

    p = argparse.ArgumentParser(description=descricao)
    p.add_argument("livro")
    for nomes, opcoes in extras:
        p.add_argument(*nomes, **opcoes)
    a = p.parse_args()
    return Livro(a.livro), a


if str(LEGENDAS / "scripts") not in sys.path:
    sys.path.append(str(LEGENDAS / "scripts"))
