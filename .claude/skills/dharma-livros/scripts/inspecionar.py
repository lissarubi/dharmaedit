import re
from collections import Counter

import pymupdf

from livro import linha_de_comando

COMUNS = {"the", "of", "and", "to", "in", "a", "is", "that", "it", "for"}


def imagem_por_cima(p):
    area = abs(p.rect.get_area())
    itens = p.get_bboxlog()
    textos = [k for k, (t, _) in enumerate(itens) if "text" in t]
    ocultos = sum(itens[k][0] == "ignore-text" for k in textos)
    fundo = [k for k, (t, b) in enumerate(itens) if "image" in t and abs(pymupdf.Rect(b).get_area()) > area * 0.7]
    return bool(textos) and (ocultos > len(textos) / 2 or bool(fundo) and fundo[-1] > textos[-1])


def qualidade(textos, idioma):
    t = " ".join(textos)
    letras = re.findall(r"\S", t)
    estranhas = sum(c == "\ufffd" or "\ue000" <= c <= "\uf8ff" for c in letras)
    if not letras or estranhas > len(letras) * 0.03:
        return "ruim"
    if idioma == "zh":
        return "boa" if len(re.findall(r"[\u4e00-\u9fff]", t)) > len(letras) * 0.5 else "ruim"
    palavras = re.findall(r"[a-z]+", t.lower())
    return "boa" if sum(p in COMUNS for p in palavras) > len(palavras) * 0.12 else "ruim"


def main():
    livro, a = linha_de_comando("Identifica o livro e cria a pasta de trabalho", (["--idioma"], {"choices": ["zh", "en"]}))
    doc = pymupdf.open(livro.pdf)
    if doc.needs_pass:
        raise SystemExit("O PDF tem senha. Peça ao usuário uma versão sem senha.")
    textos = [p.get_text() for p in doc]
    letras = sum(len(re.findall(r"\w", t)) for t in textos)
    com_texto = sum(len(re.findall(r"\w", t)) > 40 for t in textos)
    han = sum(len(re.findall(r"[\u4e00-\u9fff]", t)) for t in textos)
    escaneado = com_texto < len(doc) * 0.3
    idioma = a.idioma or (None if escaneado else "zh" if han > letras * 0.2 else "en")
    fontes = Counter()
    girados = 0
    for p in doc:
        for b in p.get_text("dict")["blocks"]:
            for n in b.get("lines", []):
                girados += abs(n["dir"][1]) > 0.01
                for s in n["spans"]:
                    fontes[(s["font"], round(s["size"], 1))] += len(s["text"])
    m = doc.metadata or {}
    print(f"Páginas: {len(doc)}; tamanho: {doc[0].rect.width / 72 * 25.4:.0f} x {doc[0].rect.height / 72 * 25.4:.0f} mm")
    print(f"Título nos metadados: {m.get('title') or '-'}; autor: {m.get('author') or '-'}")
    print(f"Páginas com texto: {com_texto}; escaneado: {'sim' if escaneado else 'não'}; idioma: {idioma or 'indefinido, use --idioma'}")
    print(f"Linhas giradas: {girados}; marcadores: {len(doc.get_toc())}")
    print("Fontes mais usadas: " + ("; ".join(f"{f} {t}" for (f, t), _ in fontes.most_common(6)) or "-"))
    if not idioma:
        raise SystemExit("Olhe uma página e rode de novo com --idioma zh ou --idioma en.")
    sobre = [n for n, p in enumerate(doc, 1) if imagem_por_cima(p)]
    camada = "nenhuma" if escaneado else qualidade(textos, idioma)
    explica = {"nenhuma": "não há texto no PDF: OCR", "ruim": "texto do PDF corrompido: OCR", "boa": "copiar os caracteres do PDF"}
    print(f"Leitura sugerida: {explica[camada]}")
    privadas = Counter(c for t in textos for c in t if "\ue000" <= c <= "\uf6ff")
    if camada == "boa" and sum(privadas.values()) > 20:
        inteiro = " ".join(textos)
        print("Letras com código privado: preencher 'letras' no livro.json pelo contexto (a letra é o §), ou ler com --leitura ocr")
        for c, n in privadas.most_common(45):
            casos = [inteiro[max(0, m.start() - 8) : m.start()] + "§" + inteiro[m.end() : m.end() + 8] for m in re.finditer(c, inteiro)]
            print(f"  \\u{ord(c):04x} {n}: " + " / ".join(re.sub(r"\s+", " ", x) for x in casos[:: max(1, n // 3)][:3]))
    if sobre:
        print(f"Páginas escaneadas com texto invisível por baixo: {len(sobre)}. O texto delas veio de um OCR anterior e pode ter erros.")
    d = livro.dados
    d.setdefault("titulo_pt", "")
    d.setdefault("subtitulo_pt", "")
    d.setdefault("titulo_original", m.get("title") or "")
    d.setdefault("autor", m.get("author") or "")
    d.setdefault("contexto", "")
    d.update(idioma=idioma, camada=camada, sobre_imagem=sobre, paginas=len(doc))
    livro.salvar()
    print(f"\nPasta: {livro.saida}\nPreencha título, autor e contexto em {livro.arquivo}")


if __name__ == "__main__":
    main()
