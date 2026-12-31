import re
from collections import Counter, defaultdict

import pymupdf
import pyphen

from fontes import embutidas, escolher
from livro import aplicar, ler, linha_de_comando, nome_do_pdf

HIFEN = pyphen.Pyphen(lang="pt_BR", left=3, right=3)
MINIMO = 0.86


def partir(html, posicao):
    abertas, visiveis, corte = [], 0, None
    for m in re.finditer(r"<(/?)([a-z]+\d*)>|&\w+;|.", html, re.S):
        if m[2]:
            if m[1]:
                if abertas:
                    abertas.pop()
            else:
                abertas.append(m[2])
            continue
        if m[0] == " " and visiveis >= posicao:
            corte = m.start()
            break
        visiveis += 1
    if corte is None:
        return html, ""
    a = html[:corte] + "".join(f"</{t}>" for t in reversed(abertas))
    return a, "".join(f"<{t}>" for t in abertas) + html[corte + 1 :]


def visivel(html):
    return re.sub(r"&\w+;", "x", re.sub(r"<[^>]+>", "", html))


def silabas(html):
    return re.sub(r"(?<![<&/\w-])[^\W\d_]{7,}(?![\w;>-])", lambda m: HIFEN.inserted(m[0], "\u00ad") if not m[0][0].isupper() else m[0], html)


class Tipografia:
    def __init__(self, doc, livro, blocos):
        self.proprias = embutidas(doc, livro.trabalho / "fontes")
        self.troca = livro.dados.get("fontes", {})
        self.familias, self.fator, self.css, self.usadas = {}, {}, [], {}
        self.cores = livro.dados.get("cores", [])
        medida = defaultdict(lambda: [0.0, 0.0])
        for x in blocos:
            for p in x["partes_pdf"]:
                e = p["e"]
                n = e["fonte"]
                chave = self.registrar(n, e)
                larg, texto = p["largura_texto"]
                if len(texto) > 20 and "<" not in x["orig"]:
                    f = pymupdf.Font(fontfile=self.arquivo(chave, e))
                    m = medida[n]
                    m[0] += larg
                    m[1] += f.text_length(re.sub(r"\s+", " ", texto), e["tam"])
        for n, (a, b) in medida.items():
            self.fator[n] = min(1.08, max(0.92, a / b)) if b else 1.0
        self.css += [f"c{k} {{color:{c}}}" for k, c in enumerate(self.cores, 1)]
        self.estilo = "\n".join(self.css) + "\nbody,p{margin:0;padding:0} sup{font-size:0.68em}"
        self.arquivos = pymupdf.Archive("/")

    def registrar(self, nome, e):
        chave = (nome, e["neg"], e["ita"]) if nome in self.proprias else nome
        if chave not in self.familias:
            escolhida, arqs = escolher(nome, e, self.troca, self.proprias)
            f = f"f{len(self.familias)}"
            self.familias[chave] = (f, arqs)
            self.usadas[nome] = escolhida
            for (b, i), a in arqs.items():
                self.css.append(f"@font-face{{font-family:{f};src:url({a.lstrip('/')});font-weight:{'bold' if b else 'normal'};font-style:{'italic' if i else 'normal'}}}")
        return chave

    def arquivo(self, chave, e):
        arqs = self.familias[chave][1]
        return arqs.get((e["neg"], e["ita"])) or arqs[(False, False)]

    def paragrafo(self, html, p, escala, recuo=0, espaco=0, cor=None):
        e = p["e"]
        familia = self.familias[self.registrar(e["fonte"], e)][0]
        tam = e["tam"] * self.fator.get(e["fonte"], 1) * escala
        entre = (p["passo"] or e["tam"] * 1.2) * escala
        alinha = {"justificado": "justify", "centro": "center", "direita": "right"}.get(p["alinha"], "left")
        html = re.sub(r"<(/?)c(\d+)>", lambda m: "</span>" if m[1] else f'<span style="color:{self.cores[int(m[2]) - 1]}">', html)
        html = re.sub(r"<(/?)u>", lambda m: "</span>" if m[1] else '<span style="text-decoration:underline">', html)
        if alinha == "justify":
            html = silabas(html)
        s = f"font-family:{familia};font-size:{tam:.3f}px;line-height:{entre / tam:.4f};color:{cor or e['cor']};text-align:{alinha};text-indent:{recuo * escala:.2f}px;margin-top:{espaco:.2f}px"
        s += f";margin-left:{-recuo * escala:.2f}px" if recuo < 0 else ""
        s += ";font-weight:bold" if e["neg"] else ""
        s += ";font-style:italic" if e["ita"] else ""
        return f'<p lang="pt" style="{s}">{html}</p>'

    def cabe(self, html, caixa):
        r = pymupdf.Rect(0, 0, caixa.width, caixa.height)
        mais, _ = pymupdf.Story(html=html, user_css=self.estilo, archive=self.arquivos).place(r)
        return not mais

    def escala(self, html, caixa):
        if self.cabe(html(1), caixa):
            return 1.0
        a, z = 0.4, 1.0
        for _ in range(7):
            m = (a + z) / 2
            if self.cabe(html(m), caixa):
                a = m
            else:
                z = m
        return a


def repartir(html, partes):
    pesos = [len(p["largura_texto"][1]) for p in partes]
    r, resto = [], html
    for k in range(len(partes) - 1):
        a, resto = partir(resto, len(visivel(resto)) * pesos[k] / sum(pesos[k:]))
        r.append(a)
    return [*r, resto]


def caixa_de_linhas(p, i=0, f=None):
    ls = p["linhas"][i:f]
    tam = p["e"]["tam"]
    passo = p["passo"] or tam * 1.2
    return pymupdf.Rect(min(x[0] for x in ls), ls[0][4] - passo / 2 - tam * 0.34, max(x[2] for x in ls), ls[-1][4] + passo / 2 - tam * 0.34 + tam * 0.08)


def alargar(p, x0, pagina):
    x1 = pagina - x0
    p.setdefault("apagar", p["linhas"])
    p.update(alinha="centro", recuo=0, caixa=[x0, p["caixa"][1], x1, p["caixa"][3]], linhas=[[x0, y[1], x1, *y[3:]] for y in p["linhas"]])


def centralizar(blocos, doc):
    por_pagina, de_titulo = defaultdict(list), set()
    for x in blocos:
        p = x["partes_pdf"][0]
        if x["tipo"] in ("titulo", "cabecalho"):
            de_titulo.add(id(p))
        if len(x["partes_pdf"]) == 1 and x["tipo"] != "indice":
            por_pagina[p["p"]].append(p)
    for n, ps in por_pagina.items():
        pagina = doc[n - 1].rect.width
        ps = [p for p in ps if abs(sum(p["coluna"]) - pagina) < pagina * 0.2]
        for p in ps:
            x0, soma = p["caixa"][0] + p["recuo"], p["caixa"][0] + p["recuo"] + p["caixa"][2]
            if id(p) in de_titulo and "apagar" not in p and "guia" not in p and len(p["linhas"]) == 1 and x0 - p["coluna"][0] >= 10 and abs(soma - pagina) <= pagina * 0.07:
                alargar(p, min(x0, max(p["coluna"][0], soma - p["coluna"][1])), soma)
        for p in ps:
            y = p["linhas"]
            if "apagar" not in p and p["alinha"] == "esquerda" and 1 < len(y) < 5 and max(a[0] for a in y) - min(a[0] for a in y) > 20 and all(abs(a[0] + a[2] - pagina) <= 8 for a in y):
                alargar(p, p["caixa"][0], p["caixa"][0] + p["caixa"][2])
            elif id(p) in de_titulo and "apagar" not in p and p["alinha"] == "esquerda" and len(y) == 1 and p["recuo"] > 0:
                p.update(caixa=[p["caixa"][0] + p["recuo"], *p["caixa"][1:]], recuo=0)
        livres = [p for p in ps if "apagar" not in p and "guia" not in p and p["alinha"] != "direita" and len(p["linhas"]) < 4 and abs(p["caixa"][0] + max(0, p["recuo"]) + p["caixa"][2] - pagina) < 18]
        meio = [p for p in ps if p["alinha"] == "centro"]
        if livres and len(meio) >= 5 and len(meio) >= len(ps) * 0.5:
            x0 = min(p["caixa"][0] for p in livres)
            for p in livres:
                alargar(p, x0, pagina)
            continue
        for p in livres:
            x0, c0, c1 = p["caixa"][0] + p["recuo"], *p["coluna"]
            if len(p["linhas"]) == 1 and p["recuo"] >= 0 and x0 - c0 >= 5 and abs(x0 + p["caixa"][2] - pagina) <= 4:
                alargar(p, min(x0, max(c0, pagina - c1)), pagina)


def montar_regioes(blocos, doc, livro):
    fixos = ler(livro.trabalho / "fixos.json", {})
    por_pagina = defaultdict(list)
    centralizar(blocos, doc)
    for x in blocos:
        for k, (p, html) in enumerate(zip(x["partes_pdf"], repartir(x["pt"], x["partes_pdf"]))):
            por_pagina[p["p"]].append({"p": p, "html": html, "tipo": x["tipo"], "id": x["id"], "k": k, "n": len(x["partes_pdf"])})
    fundos = Counter()
    for its in por_pagina.values():
        cs = [i["p"]["caixa"][3] for i in its if i["tipo"] == "corpo"]
        if cs:
            fundos[round(max(cs))] += 1
    fundo = max((v for v, n in fundos.items() if n >= max(1, max(fundos.values()) * 0.3)), default=0)
    regioes = defaultdict(list)
    for n, its in por_pagina.items():
        pagina = doc[n - 1].rect
        for i in its:
            caixa = caixa_de_linhas(i["p"])
            ant = regioes[n][-1] if regioes[n] else None
            u = ant["its"][-1]["p"] if ant else None
            p = i["p"]
            pode = ant and i["tipo"] == ant["tipo"] == "corpo" and not p.get("capitular") and "guia" not in p
            if pode and abs(p["caixa"][0] - u["caixa"][0]) < p["e"]["tam"] * 0.5 and -p["e"]["tam"] * 0.6 < caixa.y0 - ant["caixa"].y1 < p["e"]["tam"] * 1.6 and abs(u["e"]["tam"] - p["e"]["tam"]) < 0.6 and u["alinha"] == p["alinha"]:
                i["espaco"] = max(0, caixa.y0 - ant["caixa"].y1 + u["e"]["tam"] * 0.08)
                ant["caixa"] |= caixa
                ant["its"].append(i)
                continue
            i["espaco"] = 0
            regioes[n].append({"tipo": i["tipo"], "caixa": caixa, "its": [i]})
        tracos = [d["rect"] for d in doc[n - 1].get_drawings() if d["rect"].width > 40 and d["rect"].height < 2]
        for r in regioes[n]:
            c = r["caixa"]
            baixo = [q["caixa"].y0 for q in regioes[n] if q is not r and q["caixa"].y0 > max(c.y0, c.y1 - r["its"][-1]["p"]["e"]["tam"] * 0.8) and q["caixa"].x0 < c.x1 and q["caixa"].x1 > c.x0]
            limite = min(baixo) - 1 if baixo else max(c.y1, min(fundo + 2, pagina.y1 - 10))
            obstaculos = [g.y0 for g in map(pymupdf.Rect, (z["bbox"] for z in doc[n - 1].get_image_info())) if g.y0 > c.y1 - 2 and g.x0 < c.x1 and g.x1 > c.x0]
            obstaculos += [t.y0 - 2 for t in tracos if t.y0 > c.y1 - 2 and t.x0 < c.x1 and t.x1 > c.x0]
            r["limite"] = min([limite, *obstaculos])
            p = r["its"][0]["p"]
            if "guia" in p:
                continue
            fora = [q["caixa"] for q in regioes[n] if q is not r] + [pymupdf.Rect(f) for f in fixos.get(str(n), [])]
            lado = [q for q in fora if q.y0 < c.y1 - 3 and q.y1 > c.y0 + 3]
            r["limite"] = min([r["limite"], *(q.y0 for q in map(pymupdf.Rect, fixos.get(str(n), [])) if q.y0 > c.y1 - 2 and q.x0 < c.x1 and q.x1 > c.x0)])
            e0, d0 = p["coluna"]
            esq = max([min(e0, c.x0), *(q.x1 + 4 for q in lado if q.x1 <= c.x0 + 1)])
            dire = min([max(d0, c.x1), *(q.x0 - 4 for q in lado if q.x0 >= c.x1 - 1)])
            linhas = max(len(i["p"]["linhas"]) for i in r["its"])
            if p["alinha"] == "centro":
                meio = (c.x0 + c.x1) / 2
                d = max(c.width / 2, min(meio - esq, dire - meio))
                c.x0, c.x1 = meio - d, meio + d
            elif p["alinha"] == "direita" or linhas == 1 and c.x0 > (e0 + d0) / 2:
                p["alinha"] = "direita"
                c.x0 = min(c.x0, esq)
            elif linhas < 3 or dire - c.x1 < p["e"]["tam"] * 4:
                c.x1 = max(c.x1, dire)
    return regioes


def reservar_notas(doc, tip, regioes, notas):
    r = {}
    for n, rs in regioes.items():
        its = [i for z in rs for i in z["its"] if i["id"] in notas and (notas[i["id"]][1] == n if notas[i["id"]][1] else "†" in i["html"])]
        if not its:
            continue
        p = its[0]["p"]
        tam = p["e"]["tam"] * 0.8
        q = {**p, "e": {**p["e"], "tam": tam, "neg": False, "ita": False}, "passo": tam * 1.2, "alinha": "esquerda"}
        corpo = "".join(tip.paragrafo("† " + notas[i["id"]][0], q, 1) for i in its)
        x0, x1 = p["coluna"]
        base = max(z["caixa"].y1 for z in rs if z["tipo"] == "corpo")
        abaixo = [w[1] for w in doc[n - 1].get_text("words") if w[1] > base]
        fim = min([*abaixo, doc[n - 1].rect.y1 - 24]) - 4
        alto = tam * 1.2
        while not tip.cabe(corpo, pymupdf.Rect(x0, 0, x1, alto)):
            alto += 2
        r[n] = (pymupdf.Rect(x0, fim - alto, x1, fim), corpo)
        for z in rs:
            if z["caixa"].y0 < fim - alto:
                z["limite"] = min(z["limite"], fim - alto - 8)
    return r


def fundo_e_tinta(pix, caixa):
    x0, y0, x1, y1 = (int(v * pix.width / pix.pagina.width) for v in caixa)
    cont = Counter()
    for y in range(max(0, y0), min(pix.height, y1), 2):
        for x in range(max(0, x0), min(pix.width, x1), 2):
            cont[pix.pixel(x, y)] += 1
    cores = sorted(cont, key=sum)
    total = sum(cont.values()) or 1
    claro = cont.most_common(1)[0][0] if cont else (255, 255, 255)
    soma, escuro = 0, cores[0] if cores else (0, 0, 0)
    for c in cores:
        soma += cont[c]
        if soma > total * 0.012:
            escuro = c
            break
    if max(escuro) < 90 and max(escuro) - min(escuro) < 30:
        escuro = (0, 0, 0)
    return tuple(v / 255 for v in claro[:3]), "#%02x%02x%02x" % tuple(escuro[:3])


def main():
    livro, a = linha_de_comando("Gera o PDF em português sobre as páginas do original", (["--paginas"], {"help": "Só estas páginas, como 10-20, para uma prévia"}))
    livro.exigir("en")
    blocos, erros, _ = aplicar(livro)
    if erros:
        raise SystemExit("\n".join(erros))
    doc = pymupdf.open(livro.pdf)
    i, _, f = (a.paginas or f"1-{len(doc)}").partition("-")
    quais = set(range(int(i), int(f or i) + 1))
    traduzidas = quais - set(livro.dados.get("paginas_originais", []))
    blocos = [x for x in blocos.values() if any(p["p"] in traduzidas for p in x["partes_pdf"])]
    faltam = [x["id"] for x in blocos if x["pt"] == "(TRADUZIR)"]
    if faltam and not a.paginas:
        raise SystemExit(f"{len(faltam)} blocos sem tradução: {faltam[:20]}")
    tip = Tipografia(doc, livro, blocos)
    regioes = montar_regioes(blocos, doc, livro)
    rodapes = reservar_notas(doc, tip, regioes, {x["id"]: (x["nota"], x["nota_p"]) for x in blocos if x.get("nota")})

    def html_de(r):
        return lambda esc: "".join(tip.paragrafo(i["html"], i["p"], esc, i["p"]["recuo"] if not i["k"] else 0, i["espaco"], r.get("cor")) for i in r["its"])

    escalas = []
    for n, rs in regioes.items():
        for r in rs:
            if r["tipo"] == "corpo" and n in quais:
                caixa = pymupdf.Rect(r["caixa"])
                caixa.y1 = r["limite"]
                escalas.append((tip.escala(html_de(r), caixa), sum(len(i["html"]) for i in r["its"])))
    comum = 1.0
    if escalas:
        soma, total = 0, sum(p for _, p in escalas)
        for e, peso in sorted(escalas):
            soma += peso
            if soma > total * 0.12:
                comum = max(MINIMO, e)
                break
    cobrir = set(livro.dados.get("cobrir", []))
    apertadas, sobras = [], {}
    for n in sorted(regioes):
        if n not in quais:
            continue
        pagina = doc[n - 1]
        ligacoes = pagina.get_links()
        pix = None
        if n in cobrir:
            pix = pagina.get_pixmap(dpi=100, alpha=False)
            pix.pagina = pagina.rect
        for r in regioes[n]:
            for i in r["its"]:
                p = i["p"]
                tam = p["e"]["tam"]
                if n in cobrir:
                    fundo, r["cor"] = fundo_e_tinta(pix, p["caixa"])
                areas = [pymupdf.Rect(x[0] - 0.5, x[4] - tam * 0.75, p["guia"][1] - 2 if "guia" in p else x[2] + 0.5, x[4] + tam * 0.32) for x in p.get("apagar", p["linhas"])]
                if p.get("capitular"):
                    c = p["capitular"]
                    areas.append(pymupdf.Rect(c["caixa"][0], c["base"] - c["e"]["tam"] * 0.72, c["caixa"][2], c["base"] + 1))
                if n in cobrir:
                    for x in p["linhas"]:
                        pagina.draw_rect(pymupdf.Rect(x[0] - 2, x[1] - 1.5, x[2] + 2, x[3] + 1.5), color=None, fill=fundo)
                for q in areas:
                    pagina.add_redact_annot(q, fill=False, cross_out=False)
        pagina.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED)
        for r in regioes[n]:
            caixa = pymupdf.Rect(r["caixa"])
            caixa.y1 = r["limite"]
            alvo = comum if r["tipo"] == "corpo" else 1.0
            for i in r["its"]:
                if (i["id"], i["k"]) in sobras:
                    i["html"] = sobras[(i["id"], i["k"])]
            ultimo = r["its"][-1]
            if ultimo["k"] + 1 < ultimo["n"]:
                seguinte = next((q for m in (n, n + 1) for z in regioes.get(m, []) for q in z["its"] if q["id"] == ultimo["id"] and q["k"] == ultimo["k"] + 1), None)
                if seguinte and seguinte["p"]["p"] in quais:
                    todo = ultimo["html"] + " " + seguinte["html"]
                    tamanho = len(visivel(todo))
                    lo, hi = 0, tamanho
                    while hi - lo > 3:
                        m = (lo + hi) // 2
                        ultimo["html"] = partir(todo, m)[0]
                        if tip.cabe(html_de(r)(alvo), caixa):
                            lo = m
                        else:
                            hi = m
                    if lo > 10 and lo < tamanho - 10:
                        ultimo["html"], resto = partir(todo, max(0, lo - 12))
                        while resto:
                            palavra, depois = partir(resto, 1)
                            antes = ultimo["html"]
                            ultimo["html"] = antes + " " + palavra
                            if not tip.cabe(html_de(r)(alvo), caixa):
                                ultimo["html"] = antes
                                break
                            resto = depois
                        sobras[(ultimo["id"], ultimo["k"] + 1)] = resto
                    else:
                        ultimo["html"], sobras[(ultimo["id"], ultimo["k"] + 1)] = repartir(todo, [ultimo["p"], seguinte["p"]])
            p = r["its"][0]["p"]
            if p.get("capitular") and visivel(r["its"][0]["html"])[:1].isalpha() and not r["its"][0]["html"].startswith("<"):
                texto = r["its"][0]["html"]
                c = p["capitular"]
                pc = {"e": c["e"], "passo": c["e"]["tam"], "alinha": "esquerda"}
                tip.registrar(c["e"]["fonte"], c["e"])
                f = pymupdf.Font(fontfile=tip.arquivo(tip.registrar(c["e"]["fonte"], c["e"]), c["e"]))
                larg = f.text_length(texto[0], c["e"]["tam"])
                cor = c["e"]["cor"].lstrip("#")
                w = pymupdf.TextWriter(pagina.rect, color=tuple(int(cor[k : k + 2], 16) / 255 for k in (0, 2, 4)))
                w.append((c["caixa"][0], c["base"]), texto[0], font=f, fontsize=c["e"]["tam"])
                w.write_text(pagina)
                k = max(1, p["ao_lado"])
                lado = caixa_de_linhas(p, 0, k)
                lado.x0 = max(lado.x0, c["caixa"][0] + larg + 3)
                lado.x1 = caixa.x1
                corpo, lo, hi = texto[1:], 0, len(visivel(texto))
                while hi - lo > 2:
                    m = (lo + hi) // 2
                    if tip.cabe(tip.paragrafo(partir(corpo, m)[0], p, alvo), lado):
                        lo = m
                    else:
                        hi = m
                primeiro, resto = partir(corpo, max(0, lo - 10))
                pagina.insert_htmlbox(lado, tip.paragrafo(primeiro, p, alvo), css=tip.estilo, archive=tip.arquivos)
                r["its"][0]["html"] = resto
                caixa.y0 = lado.y1
                if not resto:
                    continue
                r["its"][0]["k"] = 1
                del pc
            h = html_de(r)
            esc = alvo if tip.cabe(h(alvo), caixa) else min(alvo, tip.escala(h, caixa))
            if esc < 0.8:
                apertadas.append((n, r["its"][0]["id"], round(esc, 2)))
            if p["alinha"] == "esquerda" and len(p["linhas"]) == 1 and r["tipo"] == "indice":
                caixa.x1 = p["guia"][1] - 4
            pagina.insert_htmlbox(caixa, h(esc), css=tip.estilo, archive=tip.arquivos)
            if "guia" in p:
                f = pymupdf.Font(fontfile=tip.arquivo(tip.registrar(p["e"]["fonte"], p["e"]), p["e"]))
                t = p["e"]["tam"] * esc
                x = p["linhas"][0][0] + f.text_length(visivel(r["its"][0]["html"]), t * tip.fator.get(p["e"]["fonte"], 1)) + t * 0.5
                ponto = f.text_length(" .", t)
                quantos = int((p["guia"][1] - x) / ponto)
                if quantos > 0:
                    w = pymupdf.TextWriter(pagina.rect)
                    w.append((p["guia"][1] - quantos * ponto, p["linhas"][0][4]), " ." * quantos, font=f, fontsize=t)
                    w.write_text(pagina)
        if n in rodapes:
            caixa, corpo = rodapes[n]
            pagina.draw_line((caixa.x0, caixa.y0 - 3), (caixa.x0 + 70, caixa.y0 - 3), width=0.5)
            pagina.insert_htmlbox(caixa, corpo, css=tip.estilo, archive=tip.arquivos)
        restam = {str(x["from"]) for x in pagina.get_links()}
        for x in ligacoes:
            if str(x["from"]) not in restam and x["kind"] in (pymupdf.LINK_URI, pymupdf.LINK_GOTO):
                pagina.insert_link({k: v for k, v in x.items() if k not in ("xref", "id")})
        if n % 25 == 0:
            print(f"Página {n}", flush=True)
    titulos = {re.sub(r"\W", "", visivel(x["orig"])).lower(): visivel(x["pt"]) for x in blocos}
    marcadores, sem = [], []
    for nivel, t, p, *_ in doc.get_toc():
        novo = titulos.get(re.sub(r"\W", "", t).lower()) or livro.dados.get("marcadores", {}).get(t)
        marcadores.append([nivel, novo or t, p])
        if not novo:
            sem.append(t)
    if marcadores:
        doc.set_toc(marcadores)
    m = dict(doc.metadata or {})
    m["title"] = livro.dados["titulo_pt"] or m.get("title")
    doc.set_metadata(m)
    doc.set_language("pt-BR")
    saida = livro.saida / (f"previa-{a.paginas}.pdf" if a.paginas else nome_do_pdf(livro))
    if a.paginas:
        doc.select(sorted(n - 1 for n in quais))
    doc.subset_fonts()
    doc.save(saida, garbage=4, deflate=True)
    print(f"Texto do corpo em {comum:.0%} do tamanho original")
    print("Fontes: " + "; ".join(f"{k} -> {v}" for k, v in tip.usadas.items()))
    if apertadas:
        print(f"{len(apertadas)} trechos abaixo de 80%, encurtar a tradução (página, bloco, escala): {apertadas[:25]}")
    if sem and not a.paginas:
        print(f"Marcadores sem tradução, preencher 'marcadores' no livro.json: {sem[:20]}")
    print(saida)


if __name__ == "__main__":
    main()
