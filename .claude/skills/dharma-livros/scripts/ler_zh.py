import difflib
import re
from collections import Counter

import cv2
import numpy as np
import pymupdf

from livro import gravar, ler, linha_de_comando, usar_ocr

PASSO = 66
ROTULOS = {"解": "sentido", "釋": "explicacao", "释": "explicacao"}
NUMERO = r"[0-9一二三四五六七八九十○〇百lI|]{1,6}"


def imagem(doc, n, dpi):
    p = doc[n - 1].get_pixmap(dpi=round(dpi), colorspace=pymupdf.csRGB, alpha=False)
    return cv2.cvtColor(np.frombuffer(p.samples, np.uint8).reshape(p.h, p.w, 3), cv2.COLOR_RGB2BGR)


def reconhecer(leitor, img):
    r = leitor(img, return_word_box=True)
    if not r.txts:
        return []
    saida = []
    for b, x, c, w in zip(r.boxes, r.txts, r.scores, r.word_results):
        letras = [[a, float(e), [[float(v) for v in p] for p in q]] for a, e, q in w if q is not None]
        saida.append({"caixa": [[float(v) for v in p] for p in b], "texto": x, "conf": float(c), "letras": letras})
    return saida


def medidas(x):
    q = np.array(x["caixa"])
    return q[:, 0].min(), q[:, 1].min(), q[:, 0].max(), q[:, 1].max()


def item(x):
    x0, y0, x1, y1 = (int(v) for v in medidas(x))
    letras = [k for k in x["letras"] if k[0].strip()]
    return {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "t": re.sub(r"\s", "", x["texto"]), "c": x["conf"], "l": letras}


def calibrar(doc, leitor):
    passos, verticais, horizontais = [], 0, 0
    for n in sorted({max(1, round(len(doc) * f)) for f in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9)}):
        for x in reconhecer(leitor, imagem(doc, n, 300)):
            x0, y0, x1, y1 = medidas(x)
            t = re.sub(r"\s", "", x["texto"])
            if len(t) < 12 or x["conf"] < 0.9:
                continue
            if y1 - y0 > x1 - x0:
                verticais += 1
                passos.append((y1 - y0) / len(t))
            else:
                horizontais += 1
    if verticais + horizontais == 0:
        raise SystemExit("O OCR não achou linhas de texto nas páginas de amostra.")
    vertical = verticais > horizontais
    return vertical, 300 * PASSO / float(np.median(passos)) if vertical else 300


def achar_bordas(paginas, largura):
    textos = []
    for its in paginas.values():
        textos.append({x["t"] for x in map(item, its) if x["x0"] > largura * 0.879 or x["x1"] < largura * 0.13})
    repetidos = []
    for t in {t for s in textos for t in s if len(t) > 3}:
        vezes = sum(any(difflib.SequenceMatcher(None, t, u).ratio() > 0.75 for u in s) for s in textos)
        if vezes >= max(4, len(paginas) * 0.04):
            repetidos.append(t)

    def eh_borda(x, w):
        if not (x["x0"] > w * 0.879 or x["x1"] < w * 0.13) or x["x1"] - x["x0"] > 90:
            return False
        return bool(re.fullmatch(NUMERO, x["t"])) and x["y1"] - x["y0"] < 260 or x["t"] in repetidos

    return eh_borda


def linha(coluna):
    s = ""
    for p in coluna["partes"]:
        s += p["t"] if p["tipo"] == "n" else ("〔" + p["t"] if p["tipo"] == "d" else p["t"] + "〕")
    return s


def paragrafos_verticais(montadas):
    corpo = [c for r in montadas.values() for c in r["colunas"] if not c["notas"] and len(linha(c)) > 20]
    larg = np.median([c["larg"] for c in corpo])
    fundo = np.median([c["y1"] for c in corpo])
    topo = np.median([c["y0"] for c in corpo])
    saida, atual, titulo = [], None, False

    def fechar():
        nonlocal atual
        if atual:
            saida.append((atual, titulo))
        atual = None

    for n, r in sorted(montadas.items()):
        if r["rosto"]:
            fechar()
        for c in r["colunas"]:
            t = linha(c)
            if not t:
                continue
            grande = c["larg"] >= larg * 1.2 and not c["notas"] and c["y0"] < topo + PASSO / 2 and min(p["c"] for p in c["partes"]) > 0.85
            recuo = re.match("[解釋释]", t) and c["y0"] > topo - PASSO / 2 and atual and atual[-1][1].endswith("。")
            if r["rosto"] or grande != titulo or recuo:
                fechar()
            titulo = bool(grande)
            atual = [*(atual or []), (n, t)]
            if c["y1"] < fundo - PASSO and not grande and t[-1] in "。〕":
                fechar()
    fechar()
    return saida


def paragrafos_horizontais(paginas):
    saida, atual = [], []
    for n, linhas in sorted(paginas.items()):
        cheias = [x for x in linhas if len(x["t"]) > 15]
        esq = np.median([x["x0"] for x in cheias]) if cheias else 0
        alt = np.median([x["y1"] - x["y0"] for x in cheias]) if cheias else 1
        dir_ = np.percentile([x["x1"] for x in cheias], 80) if cheias else 0
        for x in linhas:
            grande = x["y1"] - x["y0"] > alt * 1.25
            if atual and (grande or x["x0"] > esq + alt * 1.2):
                saida.append((atual, False))
                atual = []
            if grande:
                saida.append(([(n, x["t"])], True))
                continue
            atual.append((n, x["t"]))
            if x["x1"] < dir_ - alt * 1.5:
                saida.append((atual, False))
                atual = []
    if atual:
        saida.append((atual, False))
    return saida


def linhas_digitais(p):
    r, colunas = [], []
    for b in p.get_text("dict")["blocks"]:
        for n in b.get("lines", []):
            t = re.sub(r"\s", "", "".join(s["text"] for s in n["spans"]))
            if t:
                x0, y0, x1, y1 = n["bbox"]
                tam = max(s["size"] for s in n["spans"])
                if abs(n["dir"][1]) > 0.9 or n.get("wmode"):
                    colunas.append({"x0": x0, "x1": x1, "y0": y0, "y1": y1, "t": t, "tam": tam})
                    continue
                r.append({"x0": x0, "x1": x1, "y0": y0, "y1": y0 + tam, "t": t})
    if len(colunas) > len(r):
        return sorted(colunas, key=lambda c: (-round((c["x0"] + c["x1"]) / 2 / c["tam"]), c["y0"]))
    return r


def colunas_digitais(paginas, doc):
    tam = float(np.median([x["tam"] for ls in paginas.values() for x in ls if "tam" in x]))
    f = PASSO / tam
    saida = {}
    for n, ls in paginas.items():
        w = doc[n - 1].rect.width
        cs = [x for x in ls if "tam" in x and not ((x["x0"] > w * 0.879 or x["x1"] < w * 0.13) and x["tam"] < tam * 0.95)]
        partes = [{"larg": x["tam"] * f, "y0": x["y0"] * f, "y1": x["y1"] * f, "notas": 0, "partes": [{"tipo": "n", "t": x["t"], "c": 1.0}]} for x in cs]
        saida[n] = {"rosto": False, "colunas": partes}
    return saida


def linhas_de_ocr(its):
    r = [item(x) for x in its]
    return sorted(r, key=lambda x: (round((x["y0"] + x["y1"]) / 2 / max(8, (x["y1"] - x["y0"]) * 0.6)), x["x0"]))


def tirar_margens(paginas, alturas):
    def chave(t):
        return re.sub(r"[0-9一二三四五六七八九十〇]+", "#", t)

    borda = Counter()
    for n, ls in paginas.items():
        borda.update({chave(x["t"]) for x in ls if x["y1"] < alturas[n] * 0.12 or x["y0"] > alturas[n] * 0.88})
    fora = {t for t, v in borda.items() if v >= max(3, len(paginas) * 0.04) or re.fullmatch(r"[-—·.#]+", t)}
    return {n: [x for x in ls if chave(x["t"]) not in fora or alturas[n] * 0.12 <= x["y0"] <= alturas[n] * 0.88] for n, ls in paginas.items()}


def dividir(texto):
    r, b = [], ""
    for x in re.split(r"(?<=[。！？])(?![^〔]*〕)", texto):
        if b and len(b) + len(x) > 260:
            r.append(b)
            b = ""
        b += x
        while len(b) > 420:
            r.append(b[:400])
            b = b[400:]
    return r + [b] if b else r


def blocos(paragrafos):
    saida = []
    for partes, titulo in paragrafos:
        texto = "".join(t for _, t in partes).replace("〕〔", "")
        marcas, pos = [], 0
        for n, t in partes:
            marcas.append((pos, n))
            pos += len(t)
        tipo = "sutra" if titulo else "texto"
        if not titulo and texto[:1] in ROTULOS and not re.match("釋迦|释迦|解脫|解脱|解釋|解释", texto):
            tipo = ROTULOS[texto[0]]
            texto = texto[1:]
            marcas = [(max(0, p - 1), n) for p, n in marcas]
        pos = 0
        for k, t in enumerate(dividir(texto)):
            pagina = max((n for p, n in marcas if p <= pos), default=partes[0][0])
            saida.append({"id": len(saida), "p": pagina, "tipo": "cont" if k else tipo, "orig": t})
            pos += len(t)
    return saida


def main():
    livro, a = linha_de_comando(
        "Lê o livro em mandarim e separa em blocos",
        (["--paginas"], {"help": "Só estas páginas, como 10-20, para teste"}),
        (["--leitura"], {"choices": ["auto", "texto", "ocr"], "default": "auto", "help": "Copiar os caracteres do PDF ou reler com OCR"}),
        (["--rosto"], {"type": int, "default": None, "help": "Número de páginas iniciais que não são corpo de texto"}),
    )
    livro.exigir("zh")
    doc = pymupdf.open(livro.pdf)
    if a.paginas:
        i, _, f = a.paginas.partition("-")
        numeros = range(int(i), int(f or i) + 1)
    else:
        numeros = range(1, len(doc) + 1)
    if a.rosto is not None:
        livro.dados["rosto"] = a.rosto
    if not usar_ocr(livro, a.leitura):
        paginas = {n: linhas_digitais(doc[n - 1]) for n in numeros}
        livro.dados["vertical"] = sum("tam" in x for ls in paginas.values() for x in ls) * 2 > sum(map(len, paginas.values()))
        if livro.dados["vertical"]:
            paragrafos = paragrafos_verticais(colunas_digitais(paginas, doc))
        else:
            paragrafos = paragrafos_horizontais(tirar_margens(paginas, {n: doc[n - 1].rect.height for n in numeros}))
    else:
        from colunas import leitor, pagina

        if "dpi" not in livro.dados:
            livro.dados["vertical"], livro.dados["dpi"] = calibrar(doc, leitor)
            livro.salvar()
            print(f"Colunas verticais: {'sim' if livro.dados['vertical'] else 'não'}; leitura a {livro.dados['dpi']:.0f} dpi", flush=True)
        pasta = livro.trabalho / "ocr"
        pasta.mkdir(exist_ok=True)
        lidas = {}
        for k, n in enumerate(numeros, 1):
            f = pasta / f"{n:04d}.json"
            if not f.exists():
                gravar(f, reconhecer(leitor, imagem(doc, n, livro.dados["dpi"])))
            lidas[n] = ler(f)
            if k % 25 == 0:
                print(f"OCR: {k} de {len(numeros)}", flush=True)
        if livro.dados["vertical"]:
            largura = imagem(doc, numeros[0], livro.dados["dpi"]).shape[1]
            borda = achar_bordas(lidas, largura)
            rosto = livro.dados.setdefault("rosto", next((n - 1 for n in numeros if sum(len(x["texto"]) > 20 for x in lidas[n]) >= 8), 0))
            montadas = {}
            pasta = livro.trabalho / "colunas"
            pasta.mkdir(exist_ok=True)
            for k, n in enumerate(numeros, 1):
                f = pasta / f"{n:04d}.json"
                if not f.exists():
                    r = pagina(imagem(doc, n, livro.dados["dpi"]), lidas[n], n <= rosto, borda)
                    gravar(f, {"rosto": n <= rosto, "borda": r["borda"], "colunas": [{k2: conversivel(v) for k2, v in c.items()} for c in r["colunas"]]})
                montadas[n] = ler(f)
                if k % 25 == 0:
                    print(f"Colunas: {k} de {len(numeros)}", flush=True)
            paragrafos = paragrafos_verticais(montadas)
            confere = [(n, linha(c)) for n, r in montadas.items() for c in r["colunas"] if c["partes"] and min(p["c"] for p in c["partes"]) < 0.9]
        else:
            alturas = {n: imagem(doc, n, livro.dados["dpi"]).shape[0] for n in numeros}
            paragrafos = paragrafos_horizontais(tirar_margens({n: linhas_de_ocr(x) for n, x in lidas.items()}, alturas))
            confere = [(n, x["texto"]) for n, its in lidas.items() for x in its if x["conf"] < 0.9]
        (livro.saida / "ocr-duvidas.txt").write_text("".join(f"p. {n}: {t}\n" for n, t in confere) or "Sem dúvidas.\n")
        print(f"{len(confere)} linhas de baixa confiança em ocr-duvidas.txt")
    b = blocos(paragrafos)
    gravar(livro.trabalho / "blocos.json", b)
    livro.salvar()
    texto, ant = [], None
    for x in b:
        if x["p"] != ant:
            texto.append(f"[p. {x['p']}]")
            ant = x["p"]
        texto.append(x["orig"])
    (livro.saida / "original-zh.txt").write_text("\n\n".join(texto) + "\n")
    print(f"{len(b)} blocos, {sum(len(x['orig']) for x in b)} caracteres; texto em original-zh.txt")


def conversivel(v):
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, list):
        return [{k: conversivel(q) for k, q in x.items()} if isinstance(x, dict) else x for x in v]
    return v


if __name__ == "__main__":
    main()
