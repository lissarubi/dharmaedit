import html
import re

from livro import aplicar, linha_de_comando
from montagem import paragrafos

ROTULO = {"sentido": ("Sentido", "解"), "explicacao": ("Explicação", "釋")}


def ancora(t, vistas):
    s = re.sub(r"[^\w\s-]", "", t.lower()).strip().replace(" ", "-")
    n = vistas.get(s, 0)
    vistas[s] = n + 1
    return f"{s}-{n}" if n else s


def limpar(t):
    t = re.sub(r"<(/?)b>", "**", t)
    t = re.sub(r"<(/?)i>", "*", t)
    t = re.sub(r"<sup>(.*?)</sup>", r"^\1^", t)
    return html.unescape(re.sub(r"</?(?:c\d+|u)>", "", t))


def texto(ps, dados, bilingue):
    corpo, indice, vistas, pagina, anterior = [], [], {}, 0, ""
    zh = dados["idioma"] == "zh"
    for x in ps:
        t, o = x["pt"], x["orig"]
        if zh:
            o = o.replace("〔", "（").replace("〕", "）")
        else:
            t, o = limpar(t), limpar(o)
        if x["p"] != pagina:
            corpo.append(f"<!-- PDF p. {x['p']} -->")
        pagina = x["ate"]
        tipo = x["tipo"]
        if tipo in ("capitulo", "titulo", "secao"):
            nivel = 3 if tipo == "secao" else 2
            simples = re.sub(r"[*^]", "", t)
            corpo.append("#" * nivel + " " + simples)
            indice.append("  " * (nivel - 2) + f"- [{simples}](#{ancora(simples, vistas)})")
            if bilingue:
                corpo.append(o)
        elif tipo == "sutra":
            corpo.append((f"> {o}\n>\n" if bilingue else "") + f"> **{t}**")
        elif tipo == "verso":
            linha = (f"> {o}  \n" if bilingue else "") + f"> *{t}*  "
            if anterior == "verso" and not corpo[-1].startswith("<!--"):
                corpo[-1] += "\n" + linha
            else:
                corpo.append(linha)
        else:
            nome, sinal = ROTULO.get(tipo, ("", ""))
            if bilingue:
                corpo.append((f"【{sinal}】" if sinal else "") + o)
            if zh:
                t = re.sub(r"\[([^\[\]]+)\](?!\()", r"*[\1]*", t)
            corpo.append((f"**{nome}.** " if nome else "") + t)
        if x.get("nota"):
            corpo.append(f"> † {x['nota'] if zh else limpar(x['nota'])}")
        anterior = tipo
    cabeca = f"# {dados['titulo_pt'] or dados['titulo_original']}\n\n*{dados['titulo_original']}*\n\n{dados['autor']}\n\n"
    cabeca += "> Tradução em revisão, feita com apoio de inteligência artificial. Citações e termos precisam de conferência humana.\n\n"
    return cabeca + "**Sumário**\n\n" + "\n".join(indice) + "\n\n---\n\n" + "\n\n".join(corpo) + "\n"


def main():
    livro, _ = linha_de_comando("Monta o livro em Markdown, em português e bilíngue")
    livro.exigir()
    blocos, erros, duvidas = aplicar(livro)
    if erros:
        raise SystemExit("\n".join(erros))
    ps = paragrafos(blocos)
    (livro.saida / "livro-pt.md").write_text(texto(ps, livro.dados, False))
    (livro.saida / "livro-bilingue.md").write_text(texto(ps, livro.dados, True))
    linhas = [f"- **PDF p. {blocos[int(d['id'])]['p']}** (trecho {d['id']}): {d['motivo']}" for d in duvidas if int(d["id"]) in blocos]
    (livro.saida / "revisao-duvidas.md").write_text("# Dúvidas para conferência humana\n\n" + ("\n".join(linhas) or "Nenhuma dúvida registrada.") + "\n")
    print(f"{len(ps)} parágrafos, {len(linhas)} dúvidas em {livro.saida}")


if __name__ == "__main__":
    main()
