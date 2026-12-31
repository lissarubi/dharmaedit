import re

from livro import aplicar, linha_de_comando, tocados

PESO = 34000


def escrever(pasta, prefixo, grupos, blocos, idioma):
    for n, g in enumerate(grupos, 1):
        partes = []
        for x in g:
            aviso = f"|AVISO: {x['aviso']}" if x.get("aviso") else ""
            partes.append(f"#{x['id']}|p{x['p']}|{x['tipo']}{aviso}\n{x['orig']}\n{x['pt']}\n")
        (pasta / f"{prefixo}{n:02d}.txt").write_text("\n".join(partes))
        print(f"{prefixo}{n:02d}.txt: blocos {g[0]['id']} a {g[-1]['id']}, p. {g[0]['p']} a {g[-1]['p']}")


def main():
    livro, a = linha_de_comando(
        "Divide o rascunho em lotes para o revisor",
        (["--estimar"], {"action": "store_true", "help": "Só mostra o gasto previsto de tokens"}),
        (["--segunda"], {"action": "store_true", "help": "Segunda passada, só nos blocos que o revisor não reescreveu"}),
    )
    livro.exigir()
    idioma = livro.dados["idioma"]
    blocos, erros, _ = aplicar(livro)
    if erros:
        raise SystemExit("\n".join(erros))
    itens = [x for x in blocos.values() if x["tipo"] not in ("omitir", "cabecalho") and "partes" not in x]
    if a.segunda:
        feitos = tocados(livro)
        itens = [x for x in itens if x["id"] not in feitos and len(re.sub(r"\W", "", x["orig"])) > (40 if idioma == "zh" else 200)]
    peso = lambda x: len(x["orig"]) * 1.1 + len(x["pt"]) / 3.3 if idioma == "zh" else (len(x["orig"]) + len(x["pt"])) / 3.6
    total = sum(map(peso, itens))
    fator = 1.9 if idioma == "zh" else 2.5
    quantos = max(1, round(total / PESO))
    print(f"{len(itens)} blocos, {quantos} lotes; revisão com Sonnet: cerca de {total * fator / 1000 + quantos * (12 if idioma == 'zh' else 35):.0f} mil tokens")
    if a.estimar:
        return
    pasta = livro.trabalho / "lotes"
    prefixo = "lote-9" if a.segunda else "lote-"
    if any((livro.trabalho / "revisao").glob(f"{prefixo}*.json")):
        raise SystemExit("Já existe revisão com estes números. Apague ou guarde a pasta revisao antes de dividir de novo.")
    for f in pasta.glob(f"{prefixo}*.txt"):
        f.unlink()
    alvo, soma, grupos = total / quantos, 0, [[]]
    for x in itens:
        comeco = x["tipo"] in ("sutra", "capitulo", "titulo", "secao") or idioma == "en" and x["orig"][:1].isupper()
        if soma >= alvo * 0.97 and len(grupos) < quantos and comeco:
            grupos.append([])
            soma = 0
        grupos[-1].append(x)
        soma += peso(x)
    escrever(pasta, prefixo, grupos, blocos, idioma)


if __name__ == "__main__":
    main()
