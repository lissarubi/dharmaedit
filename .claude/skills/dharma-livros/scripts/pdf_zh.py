import json
import re

from fontes import google
from livro import FONTES, SKILL, aplicar, linha_de_comando, nome_do_pdf
from montagem import paragrafos

PLANO = """#let plain(c) = if type(c) == str { c } else if c.has("text") { c.text } else if c.has("children") { c.children.map(plain).join("") } else if c.has("child") { plain(c.child) } else if c.has("body") { plain(c.body) } else if c == [ ] { " " } else { "" }
"""
INDICE = """
#metadata(none)<fim>
= Índice das frases do sutra
#context {
  let antes = ""
  set par(first-line-indent: 0pt, justify: false)
  set text(size: 9.2pt, hyphenate: false, number-type: "lining")
  for m in query(<frase>) {
    let p = m.value.split("|")
    if p.at(0) != antes { antes = p.at(0); block(above: 5mm, below: 2.5mm, sticky: true, text(size: 11pt, weight: "semibold", fill: tinta, antes)) }
    let n = counter(page).at(m.location()).first()
    block(above: 1.45mm, below: 0pt, breakable: false, link(m.location(), grid(columns: (1fr, 9mm), align: (left, right + bottom), p.slice(1).join("|"), str(n))))
  }
}
"""


def texto_typ(v):
    return json.dumps(v, ensure_ascii=False)


def arrumar(t):
    t = t.replace("尙", "尚").replace("敎", "教")
    t = re.sub(r'(^|[\s(\[—“])"', r"\1“", t)
    return t.replace('"', "”")


def escapar(t):
    return re.sub(r"([\\#$*_`<>@=\-+/~\[\]'])", r"\\\1", t)


def linha(t):
    r = ""
    for p in re.split(r"(\[[^\[\]]*\])", arrumar(t)):
        r += f"#nota[{escapar(p)}]" if p.startswith("[") else escapar(p)
    return r


def observacoes(t):
    r, fundo, a = [], 0, 0
    for i, c in enumerate(t):
        fundo += (c == "[") - (c == "]")
        if c == "○" and fundo == 0 and t[a:i].strip():
            r.append(t[a:i].strip())
            a = i
    return [*r, t[a:].strip()]


def resumo(t):
    t = arrumar(t)
    return t.rstrip(",;.") if len(t) <= 62 else t[:62].rsplit(" ", 1)[0].rstrip(",;.:") + "…"


def corpo(ps):
    saida, versos, capitulo, novo, frases = [], [], "", True, 0

    def soltar():
        if versos:
            saida.append("#versos(" + ", ".join(f"[{linha(v)}]" for v in versos) + ",)")
            versos.clear()

    for x in ps:
        t = x["pt"]
        if x["tipo"] == "verso":
            versos.append(t)
            continue
        soltar()
        if x["tipo"] in ("capitulo", "secao"):
            if x["tipo"] == "capitulo":
                if capitulo:
                    saida.append("#metadata(none)<fim>")
                capitulo = t
            saida.append(("= " if x["tipo"] == "capitulo" else "== ") + escapar(arrumar(t)))
            novo = True
        elif x["tipo"] == "sutra":
            frases += 1
            longa = ", longa: true" if len(t) > 230 else ""
            saida.append(f"#sutra([{linha(t)}], resumo: {texto_typ((capitulo or 'Sutra').replace('|', ' ') + '|' + resumo(t))}{longa})")
            novo = True
        else:
            partes = observacoes(t)
            nome = {"sentido": "Sentido", "explicacao": "Explicação"}.get(x["tipo"])
            saida.append(f"#rotulado[{nome}][{linha(partes[0])}]" if nome else f"#primeiro[{linha(partes[0])}]" if novo else linha(partes[0]))
            saida += [linha(p) for p in partes[1:]]
            novo = False
    soltar()
    return "\n\n".join(saida), frases


def main():
    import typst

    livro, _ = linha_de_comando("Monta o PDF do livro traduzido do mandarim no modelo da skill")
    livro.exigir("zh")
    blocos, erros, _ = aplicar(livro)
    if erros:
        raise SystemExit("\n".join(erros))
    ps = paragrafos(blocos)
    if any("(TRADUZIR)" in x["pt"] for x in ps):
        raise SystemExit("Há blocos sem tradução. Rode conferir.py.")
    familias = {}
    for f in ("EB Garamond", "Noto Serif TC"):
        familias[f] = google(f)
        if not familias[f]:
            print(f"Não foi possível baixar a fonte {f}")
    d = livro.dados
    curtos = d.get("titulos_curtos", {})
    dados = {"titulo": d["titulo_pt"] or d["titulo_original"], "subtitulo": d.get("subtitulo_pt", ""), "original": d["titulo_original"], "autor": d["autor"] or " ", "nota_rosto": d.get("nota_rosto", ""), "como_ler": d.get("como_ler", "")}
    tipos = {x["tipo"] for x in ps}
    if not dados["como_ler"] and "sutra" in tipos and "explicacao" in tipos:
        dados["como_ler"] = "cada frase do sutra aparece em destaque, seguida do seu Sentido (解) e da Explicação (釋). O texto menor entre colchetes corresponde às notas em letra pequena do original."
    texto, frases = corpo(ps)
    creditos = "(" + "".join(f"({texto_typ(a)}, {texto_typ(b)})," for a, b in d.get("creditos", [])) + ")"
    pre = "#let livro = (" + ", ".join(f"{k}: {texto_typ(v)}" for k, v in dados.items()) + f", creditos: {creditos})\n" + PLANO
    pre += "#let curto = (:" + ")\n" if not curtos else "#let curto = (" + ", ".join(f"{texto_typ(k)}: {texto_typ(v)}" for k, v in curtos.items()) + ")\n"
    fonte = livro.trabalho / "livro.typ"
    fonte.write_text(pre + (SKILL / "assets/modelo-zh.typ").read_text() + "\n" + texto + "\n" + (INDICE if frases > 12 else "\n#metadata(none)<fim>\n"))
    pdf = livro.saida / nome_do_pdf(livro)
    _, avisos = typst.compile_with_warnings(str(fonte), output=str(pdf), font_paths=[str(FONTES)])
    for w in avisos:
        print("Aviso do Typst:", str(w)[:300])
    print(f"{frases} frases do sutra; {pdf}")


if __name__ == "__main__":
    main()
