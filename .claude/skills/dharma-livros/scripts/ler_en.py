import re
from collections import Counter

import pymupdf

from livro import gravar, ler, linha_de_comando, usar_ocr

SOBRESCRITO, ITALICO, SERIFA, MONO, NEGRITO = 1, 2, 4, 8, 16
FINAIS = ".!?:;\"”’')]"
COM_TH = set("the this these those that thus then there they them their though through than think therefore third three thought thank things thy thou".split())
NUMERO = r"\d{1,3}|[ivxl]+"
LIGA = r"(,|\b(the|of|and|a|an|to|in|for|on|with|by|from|or|that|is))$"
LIGA_FORTE = r"\b(the|of|and|a|an|to|in|for|on|with|by|from|or|that|is|are|as)$"
LISTA = r"([•▪◦–—-]|\d{1,3}[.)]|\(?[a-z]\))\s"
LETRA = r"[A-Za-zÀ-ÿ]"


def estilo(s):
    f = s["flags"]
    n = s["font"].split("+")[-1].lower()
    return {
        "fonte": s["font"].split("+")[-1],
        "tam": round(s["size"], 2),
        "cor": f"#{s['color']:06x}",
        "neg": bool(f & NEGRITO or re.search("bold|black|heavy|semib|demi", n)),
        "ita": bool(f & ITALICO or re.search("ital|obli", n)),
        "mono": bool(f & MONO),
        "serifa": bool(f & SERIFA),
        "sobre": bool(f & SOBRESCRITO),
    }


def letra_privada(c, resto, letras):
    if c in letras:
        opcoes = letras[c].split("|")
        if len(opcoes) == 1:
            return opcoes[0]
        return opcoes[1] if (opcoes[1] + resto).lower() in COM_TH else opcoes[0]
    o = ord(c)
    if 0xF730 <= o <= 0xF739 or 0xF761 <= o <= 0xF77A or 0xF7E0 <= o <= 0xF7FE:
        return chr(o - 0xF700)
    return "" if 0xE000 <= o <= 0xF8FF else c


def trocar_privadas(cs, letras):
    r = []
    for k, c in enumerate(cs):
        if not c[0]:
            continue
        if not "\ue000" <= c[0] <= "\uf8ff":
            r.append(c)
            continue
        if "|" in letras.get(c[0], "") and re.match(r" (e|is|us|ey|ere|ose|ese|at)\b", "".join(x[0] for x in cs[k + 1 : k + 6])):
            cs[k + 1] = ("", *cs[k + 1][1:])
        resto = re.match(r"[a-z]*", "".join(x[0] for x in cs[k + 1 : k + 12]))[0]
        r += [(v, *c[1:]) for v in letra_privada(c[0], resto, letras)]
    return r


def linhas_da_pagina(p, letras):
    prontas, giradas = [], 0
    marcas = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_MEDIABOX_CLIP
    for nb, b in enumerate(p.get_text("rawdict", flags=marcas)["blocks"]):
        for n in b.get("lines", []):
            if abs(n["dir"][1]) > 0.01 or n["dir"][0] < 0:
                giradas += 1
                continue
            letras_ = []
            for s in n["spans"]:
                e = estilo(s)
                letras_ += [(c["c"], c["bbox"], c["origin"][1], e) for c in s["chars"]]
            letras_ = trocar_privadas(letras_, letras)
            pedaco = []
            for c in letras_:
                salto = c[1][0] - pedaco[-1][1][2] if pedaco else 0
                if pedaco and salto > c[3]["tam"] * 2.2:
                    prontas.append((nb, pedaco))
                    pedaco = []
                pedaco.append(c)
            prontas.append((nb, pedaco))
    return arrumar(prontas), giradas


def linhas_do_ocr(leitor, p, arquivo):
    if not arquivo.exists():
        import cv2
        import numpy as np

        f = 300 / 72
        m = p.get_pixmap(dpi=300, colorspace=pymupdf.csRGB, alpha=False)
        r = leitor(cv2.cvtColor(np.frombuffer(m.samples, np.uint8).reshape(m.h, m.w, 3), cv2.COLOR_RGB2BGR))
        lidas = zip(r.boxes, r.txts, r.scores) if r.txts else []
        gravar(arquivo, [[min(q[0] for q in b) / f, min(q[1] for q in b) / f, max(q[0] for q in b) / f, max(q[1] for q in b) / f, t, float(c)] for b, t, c in ((b.tolist(), t, c) for b, t, c in lidas)])
    prontas = []
    itens = sorted(ler(arquivo), key=lambda x: (x[1] + x[3]) / 2)
    for n, (x0, y0, x1, y1, t, _) in enumerate(itens):
        h = y1 - y0
        desce = bool(re.search(r"[gjpqyQ,;()\[\]]", t))
        h = h if desce else h * 1.17
        e = {"fonte": "OCR", "tam": round(h * 0.82, 1), "cor": "#000000", "neg": False, "ita": False, "mono": False, "serifa": True, "sobre": False}
        passo = (x1 - x0) / max(1, len(t))
        prontas.append((n, [(c, (x0 + k * passo, y0, x0 + (k + 1) * passo, y1), y1 - h * (0.24 if desce else 0.07), e) for k, c in enumerate(t)]))
    return arrumar(prontas)


def agrupar_tamanhos(ls):
    ordem = sorted(ls, key=lambda x: x["e"]["tam"])
    grupos = []
    for x in ordem:
        if grupos and x["e"]["tam"] < grupos[-1][0]["e"]["tam"] * 1.3 and x["e"]["tam"] < grupos[-1][-1]["e"]["tam"] * 1.1:
            grupos[-1].append(x)
        else:
            grupos.append([x])
    for g in grupos:
        letras = sorted(x["e"]["tam"] for x in g for _ in x["t"])
        for x in g:
            x["e"] = {**x["e"], "tam": letras[len(letras) // 2]}


def igualar_tamanhos(paginas):
    pesos = Counter()
    brutos = {n: sorted(x["e"]["tam"] for x in ls for _ in x["t"]) for n, ls in paginas.items()}
    for ls in paginas.values():
        agrupar_tamanhos(ls)
    for ls in paginas.values():
        for x in ls:
            pesos[x["e"]["tam"]] += len(x["t"])
    if not pesos:
        return
    ordem = sorted(pesos)
    total, soma = sum(pesos.values()), 0
    for corpo in ordem:
        soma += pesos[corpo]
        if soma >= total / 2:
            break
    larguras = sorted((x["x1"] - x["x0"]) / len(x["t"]) for ls in paginas.values() for x in ls if abs(x["e"]["tam"] - corpo) < corpo * 0.1 and len(x["t"]) > 30)
    media = larguras[len(larguras) // 2] if larguras else corpo * 0.45
    for n, ls in paginas.items():
        meio = brutos[n][len(brutos[n]) // 2] if brutos[n] else corpo
        comum = corpo if abs(meio - corpo) < corpo * 0.1 else round(meio)
        iguais = Counter(x["e"]["tam"] for x in ls)
        for x in ls:
            tam = x["e"]["tam"]
            pela_largura = (x["x1"] - x["x0"]) / len(x["t"]) / media
            parecido = iguais[tam] < 4 and len(x["t"]) > 12 and abs(tam - corpo) < corpo * 0.35 and abs(pela_largura - 1) < 0.1 and not x["t"].isupper()
            novo = corpo if abs(tam - corpo) < corpo * 0.14 or parecido else round(tam)
            novo = comum if comum * 0.7 < novo < comum * 1.35 and len(ls) > 4 else novo
            x["e"] = {**x["e"], "tam": novo}
            x["cs"] = [(c[0], c[1], c[2], x["e"]) for c in x["cs"]]


def marcar_sublinhados(linhas, p):
    tracos = []
    for d in p.get_drawings():
        for i in d["items"]:
            r = pymupdf.Rect(i[1]) if i[0] == "re" else pymupdf.Rect(i[1], i[2]).normalize() if i[0] == "l" else None
            if r is not None and r.width > 6 and r.height < 1.6:
                tracos.append(r)
    for x in linhas:
        meus = [r for r in tracos if -0.5 < r.y0 - x["base"] < x["e"]["tam"] * 0.3 and r.x0 > x["x0"] - 3 and r.x1 < x["x1"] + 3]
        if meus:
            x["cs"] = [(c[0], c[1], c[2], {**c[3], "sub": any(r.x0 - 0.5 <= (c[1][0] + c[1][2]) / 2 <= r.x1 + 0.5 for r in meus)}) for c in x["cs"]]


def separar_numeros(prontas):
    r, soltos = [], []
    for nb, cs in prontas:
        t = "".join(c[0] for c in cs)
        m = re.search(r"\s*(\d{1,3}|[ivxl]+)\s*$", t)
        if m and re.search(LETRA, t[: m.start()]):
            k = m.start(1)
            fim = len(t[: m.start()].rstrip())
            if fim and cs[k][1][0] - cs[fim - 1][1][2] > cs[k][3]["tam"] * 0.9:
                r.append([nb, cs[:fim]])
                soltos.append((len(r) - 1, cs[k:], cs))
                continue
        r.append([nb, cs])
        if re.fullmatch(r"\s*(\d{1,3}|[ivxl]+)\s*", t) and cs:
            soltos.append((None, [c for c in cs if not c[0].isspace()], cs))
    direitas = [round(n[-1][1][2] / 3) for _, n, _ in soltos]
    for (k, n, inteira), d in reversed(list(zip(soltos, direitas))):
        if k is None:
            continue
        if sum(abs(v - d) <= 1 for v in direitas) >= 3:
            r.insert(k + 1, [r[k][0], n])
        else:
            r[k][1] = inteira
    return [tuple(x) for x in r]


def arrumar(prontas):
    saida = []
    prontas = separar_numeros(prontas)
    for nb, cs in prontas:
        while cs and cs[0][0].isspace():
            cs = cs[1:]
        while cs and cs[-1][0].isspace():
            cs = cs[:-1]
        if not cs:
            continue
        t = "".join(c[0] for c in cs)
        x = {"b": nb, "t": t, "cs": cs, "x0": cs[0][1][0], "x1": cs[-1][1][2]}
        m = re.match(r"(.*?\w[^\s.·…]*[?!)]?)([\s.·…]{5,})([\divxlc]+)?$", t)
        if m and re.search(r"[.·…]", m[2]):
            x["guia"] = [cs[len(m[1])][1][0], cs[len(m[1]) + len(m[2]) - 1][1][2]]
            x["numero"] = m[3] or ""
            x["cs"] = cs[: len(m[1])]
            x["t"] = m[1]
        pesos = Counter()
        for c in x["cs"]:
            pesos[(c[3]["tam"], c[3]["fonte"], c[3]["cor"])] += 1
        dominante = pesos.most_common(1)[0][0]
        x["e"] = next(c[3] for c in x["cs"] if (c[3]["tam"], c[3]["fonte"], c[3]["cor"]) == dominante)
        x["base"] = Counter(round(c[2], 1) for c in x["cs"] if not c[3]["sobre"]).most_common(1)[0][0] if any(not c[3]["sobre"] for c in x["cs"]) else x["cs"][0][2]
        x["y0"] = min(c[1][1] for c in x["cs"])
        x["y1"] = max(c[1][3] for c in x["cs"])
        saida.append(x)
    return saida


def mesmo_estilo(a, b):
    return abs(a["tam"] - b["tam"]) < 0.6 and a["cor"] == b["cor"] and a["neg"] == b["neg"]


def juntar_capitular(linhas):
    r = []
    for x in linhas:
        if len(x["t"]) <= 2 and re.fullmatch(r"[\"“‘]?[A-Z]", x["t"]):
            viz = [y for y in linhas if y is not x and y["e"]["tam"] < x["e"]["tam"] * 0.6 and y["x0"] >= x["x1"] - 3 and x["y0"] - 4 <= y["y0"] <= x["y1"] and y["x0"] - x["x1"] < x["e"]["tam"]]
            if viz:
                y = min(viz, key=lambda y: y["y0"])
                y["capitular"] = {"t": x["t"], "caixa": [x["x0"], x["y0"], x["x1"], x["y1"]], "e": x["e"], "base": x["base"]}
                for z in viz:
                    if z["base"] <= x["base"] + 2:
                        z["ao_lado"] = True
                continue
        r.append(x)
    return r


def marcar_bordas(paginas, doc):
    vistos, casos = Counter(), []
    for n, ls in paginas.items():
        alt = doc[n - 1].rect.height
        for x in ls:
            if x["y1"] < alt * 0.12 or x["y0"] > alt * 0.88:
                chave = re.sub(r"\W+", " ", re.sub(r"\d+", "#", x["t"])).strip().lower()
                vistos[chave] += 1
                casos.append((x, chave))
    for x, chave in casos:
        x["borda"] = vistos[chave] > 2


def medir_colunas(paginas):
    pesos = Counter()
    for ls in paginas.values():
        for x in ls:
            pesos[round(x["e"]["tam"] * 2) / 2] += len(x["t"])
    corpo = pesos.most_common(1)[0][0] if pesos else 12
    por_pagina, par = {}, {0: Counter(), 1: Counter()}
    for n, ls in paginas.items():
        longas = [x for x in ls if abs(x["e"]["tam"] - corpo) < 0.6 and x["x1"] - x["x0"] > corpo * 12]
        achadas = []
        for x in sorted(longas, key=lambda x: x["x0"]):
            for c in achadas:
                if x["x0"] < c["x1"] - corpo * 6:
                    c["x1"] = max(c["x1"], x["x1"])
                    c["xs"].append(x["x0"])
                    break
            else:
                achadas.append({"x1": x["x1"], "xs": [x["x0"]]})
        cs = []
        for c in achadas:
            if len(c["xs"]) >= 4:
                q = Counter(round(v) for v in c["xs"])
                esq = min(v for v, k in q.items() if k >= max(1, len(c["xs"]) * 0.15)) if any(k >= len(c["xs"]) * 0.15 for k in q.values()) else min(c["xs"])
                cs.append((float(esq), c["x1"]))
        por_pagina[n] = cs
        if cs:
            par[n % 2][tuple(tuple(round(v / 3) * 3 for v in c) for c in cs)] += 1
    comum = {k: (list(v.most_common(1)[0][0]) if v else []) for k, v in par.items()}
    for n, cs in por_pagina.items():
        if not cs:
            por_pagina[n] = comum[n % 2] or comum[1 - n % 2]
    return por_pagina


def por_coluna(linhas, colunas, larg):
    for x in linhas:
        meio = (x["x0"] + x["x1"]) / 2
        dentro = [c for c in colunas if c[0] - 12 <= meio <= c[1] + 12]
        x["col"] = list(min(dentro, key=lambda c: abs(meio - (c[0] + c[1]) / 2))) if dentro else [larg * 0.12, larg * 0.88]
        lado = [y["x1"] for y in linhas if abs(y["x0"] - x["x0"]) < x["e"]["tam"] * 0.4 and abs(y["e"]["tam"] - x["e"]["tam"]) < 0.6]
        maior = max(lado)
        x["dir"] = maior if sum(v > maior - x["e"]["tam"] * 0.6 for v in lado) >= 3 else max(maior, x["col"][1])
    return linhas


def quebra_intencional(u, x, centro):
    if re.search(r"\s\d{1,3}$", u["t"]) and re.search(r"\s\d{1,3}$", x["t"]) and x["t"][0].isupper() and len(u["t"]) < 90:
        return True
    palavra = x["cs"][: len(x["t"].split(" ")[0])]
    larg = palavra[-1][1][2] - palavra[0][1][0] + u["e"]["tam"] * 0.3
    if centro and abs(u["x0"] - x["x0"]) > u["e"]["tam"] * 0.3:
        if u["x1"] - u["x0"] + larg > (u["col"][1] - u["col"][0]) * 0.93 and u["t"][-1] not in FINAIS:
            return False
        return not (x["t"][0].islower() and len(x["t"]) > 3 and x["t"] not in ("and",) or re.search(LIGA, u["t"]))
    if re.search(LIGA, u["t"]) or x["t"][0].islower() and u["t"][-1] not in FINAIS:
        return False
    return u["x1"] + larg < u["dir"] - u["e"]["tam"] * 1.2


def paragrafos(linhas):
    grupos = []
    for k, x in enumerate(linhas):
        a = grupos[-1] if grupos else None
        u = a[-1] if a else None
        if u and "guia" not in u and "guia" not in x and -4 <= x["x0"] - u["x1"] < max(u["e"]["tam"], x["e"]["tam"]) * (1 if x["t"][0] in ".,;:)" else 0.6):
            maior = max(u["e"]["tam"], x["e"]["tam"])
            nota = re.fullmatch(r"[\d,*†‡]{1,5}", x["t"]) and x["e"]["tam"] < u["e"]["tam"] * 0.82
            mesma = abs(x["base"] - u["base"]) < maior * 0.12 and abs(u["e"]["tam"] - x["e"]["tam"]) < 0.6
            if mesma or nota and -maior * 0.2 < u["base"] - x["base"] < maior * 0.7:
                cs = [(c[0], c[1], c[2], {**c[3], "sobre": True}) for c in x["cs"]] if nota else x["cs"]
                vao = [(" ", u["cs"][-1][1], u["base"], u["cs"][-1][3])] if x["x0"] - u["x1"] > maior * 0.15 else []
                a[-1] = {**u, "t": u["t"] + " " * len(vao) + x["t"], "cs": u["cs"] + vao + cs, "x1": x["x1"], "y0": min(u["y0"], x["y0"]), "y1": max(u["y1"], x["y1"])}
                continue
        if u and len(a) == 1 and re.fullmatch(r"\d{1,3}", x["t"]) and u["t"][0].isupper() and len(u["t"]) > 3 and mesmo_estilo(u["e"], x["e"]) and abs(x["base"] - u["base"]) < 1 and 0 < x["x0"] - u["x1"] < u["e"]["tam"] * 1.6 and "guia" not in u and not x.get("borda") and not u.get("borda"):
            a[-1] = {**u, "t": u["t"] + " " + x["t"], "cs": u["cs"] + [(" ", u["cs"][-1][1], u["base"], u["cs"][-1][3])] + x["cs"], "x1": x["x1"]}
            continue
        if not u or "guia" in x or "guia" in u or x.get("borda") or u.get("borda") or re.fullmatch(NUMERO, x["t"]) or re.fullmatch(NUMERO, u["t"]):
            grupos.append([x])
            continue
        tam = u["e"]["tam"]
        passo = x["base"] - u["base"]
        esperado = a[1]["base"] - a[0]["base"] if len(a) > 1 else tam * 1.6
        if abs(passo) < tam * 0.3 and not (re.fullmatch(r"\d+|[ivxl]+", x["t"]) and x["x0"] - u["x1"] > tam * 0.9) and 0 <= x["x0"] - u["x1"] < tam * 2.2:
            junta = {**u, "t": u["t"] + " " + x["t"], "cs": u["cs"] + [(" ", u["cs"][-1][1], u["base"], u["cs"][-1][3])] + x["cs"], "x1": x["x1"], "y0": min(u["y0"], x["y0"]), "y1": max(u["y1"], x["y1"])}
            a[-1] = junta
            continue
        margem = min(y["x0"] for y in a if not y.get("ao_lado")) if any(not y.get("ao_lado") for y in a) else x["x0"]
        direita = max(y["x1"] for y in a)
        centro = abs((x["x0"] + x["x1"]) / 2 - (u["x0"] + u["x1"]) / 2) < tam * 0.5 and x["x0"] > margem - tam * 8
        segue = re.search(LIGA_FORTE, u["t"]) or x["t"][0].islower() and u["t"][-1] not in FINAIS
        if segue and abs(u["e"]["tam"] - x["e"]["tam"]) < 0.6 and 0 < passo <= max(esperado * 1.25, tam * 1.65) and margem - tam * 8 < x["x0"] < direita and x["x1"] > margem and not (centro and x["x0"] - margem > tam * 8):
            a.append(x)
            continue
        separa = (
            not mesmo_estilo(u["e"], x["e"])
            or passo <= 0
            or passo > max(esperado * 1.25, tam * 1.15)
            or x["x0"] > direita
            or x["x1"] < margem
        )
        alinhada = abs(x["x0"] - (a[1]["x0"] if len(a) > 1 and not a[1].get("ao_lado") else margem)) < tam * 0.4
        curta = quebra_intencional(u, x, centro)
        novo = len(a) == 1 and x["x0"] > u["x0"] + tam * 0.7 and not centro and not u.get("capitular") and k + 1 < len(linhas) and abs(linhas[k + 1]["x0"] - u["x0"]) < tam * 0.4
        recuo = len(a) > 1 and not x.get("ao_lado") and not u.get("ao_lado") and x["x0"] > margem + tam * 0.7 and not centro
        lista = re.match(r"([•▪◦–—-]|\d{1,3}[.)]|\(?[a-z]\))\s", x["t"]) and (u["t"][-1:] in FINAIS or re.match(LISTA, u["t"])) and x["x0"] <= u["x0"] + tam * 0.4
        if separa or recuo or curta or novo or lista or not (alinhada or centro or len(a) == 1 or x.get("ao_lado") or u.get("ao_lado")):
            grupos.append([x])
        else:
            a.append(x)
    return grupos


def marcar(linhas, base, cores):
    pedacos = []
    for k, x in enumerate(linhas):
        cs = [(c[0], c[3]) for c in x["cs"]]
        if x.get("capitular"):
            cs = [(c, base) for c in x["capitular"]["t"]] + cs
        if k and pedacos:
            hifen = pedacos[-1][0] in "-\u00ad\u2010" and len(pedacos) > 1 and pedacos[-2][0].isalpha() and cs[0][0].islower()
            if hifen:
                pedacos.pop()
            else:
                pedacos.append((" ", pedacos[-1][1]))
        pedacos += cs
    r, abertas = "", []

    def nomes(e):
        n = []
        if e["cor"] != base["cor"]:
            if e["cor"] not in cores:
                cores.append(e["cor"])
            n.append(f"c{cores.index(e['cor']) + 1}")
        if e["neg"] and not base["neg"]:
            n.append("b")
        if e["ita"] and not base["ita"]:
            n.append("i")
        if e.get("sub"):
            n.append("u")
        if e["sobre"]:
            n.append("sup")
        return n

    for c, e in pedacos:
        n = [v for v in abertas if v != "u" or e.get("sub")] if c.isspace() else nomes(e)
        if n != abertas:
            r += "".join(f"</{t}>" for t in reversed(abertas)) + "".join(f"<{t}>" for t in n)
            abertas = n
        r += {"&": "&amp;", "<": "&lt;", ">": "&gt;"}.get(c, c)
    r += "".join(f"</{t}>" for t in reversed(abertas))
    r = re.sub(r"\s+((?:</[a-z]+\d*>)+)", r"\1 ", r)
    return re.sub(r"\s+", " ", r).strip()


def alinhamento(g, larg):
    if len(g) == 1:
        x = g[0]
        meio = (x["x0"] + x["x1"]) / 2
        centrada = min(abs(meio - larg / 2), abs(meio - sum(x["col"]) / 2)) < larg * 0.012
        return "centro" if centrada and x["x0"] > x["col"][0] + min(x["e"]["tam"] * 1.8, larg * 0.05) else "esquerda"
    corpo = [x for x in g if not x.get("ao_lado")]
    tam = g[0]["e"]["tam"]
    dir_ = [x["x1"] for x in g[:-1]]
    esq = [x["x0"] for x in (corpo[1:] or corpo)]
    centros = [(x["x0"] + x["x1"]) / 2 for x in g]
    if len(g) == 2 and max(centros) - min(centros) < tam * 0.35 and abs(g[0]["x0"] - g[1]["x0"]) > tam * 0.6 and g[0]["x1"] < g[0]["col"][1] - tam * 0.6:
        return "centro"
    if max(esq) - min(esq) < tam * 0.4:
        return "justificado" if len(dir_) > 1 and max(dir_) - min(dir_) < tam * 0.5 or len(dir_) == 1 and g[0]["x1"] > g[-1]["x1"] and len(g[0]["t"]) > 40 else "esquerda"
    if max(centros) - min(centros) < tam * 0.6:
        return "centro"
    if max(x["x1"] for x in g) - min(x["x1"] for x in g) < tam * 0.4:
        return "direita"
    return "esquerda"


def parte(g, larg, pagina):
    base = Counter()
    for x in g:
        for c in x["cs"]:
            base[tuple(sorted(c[3].items()))] += 1
    e = dict(next((k for k, _ in base.most_common() if not dict(k)["sobre"]), base.most_common(1)[0][0]))
    corpo = [x for x in g[1:] if not x.get("ao_lado")]
    esquerda = min(x["x0"] for x in (corpo or g))
    col = g[0]["col"]
    if len(g) == 1 and 0.4 * e["tam"] < g[0]["x0"] - col[0] < 3.5 * e["tam"] and alinhamento(g, larg) != "centro" and "guia" not in g[0]:
        esquerda = col[0]
    passo = (g[-1]["base"] - g[0]["base"]) / (len(g) - 1) if len(g) > 1 else 0
    r = {
        "p": pagina,
        "caixa": [round(v, 2) for v in (min(esquerda, *(x["x0"] for x in g)), min(x["y0"] for x in g), max(x["x1"] for x in g), max(x["y1"] for x in g))],
        "linhas": [[round(v, 2) for v in (x["x0"], x["y0"], x["x1"], x["y1"], x["base"])] for x in g],
        "e": e,
        "passo": round(passo, 2),
        "alinha": alinhamento(g, larg),
        "recuo": round(g[0]["x0"] - esquerda, 2) if not g[0].get("ao_lado") and abs(g[0]["x0"] - esquerda) > e["tam"] * 0.4 else 0,
        "coluna": [round(v, 2) for v in col],
        "ao_lado": sum(bool(x.get("ao_lado")) for x in g),
        "largura_texto": [round(sum(x["x1"] - x["x0"] for x in g), 1), " ".join(x["t"] for x in g)],
    }
    if "guia" in g[0]:
        r["guia"] = g[0]["guia"]
    if g[0].get("capitular"):
        r["capitular"] = g[0]["capitular"]
    return r


def main():
    livro, a = linha_de_comando(
        "Extrai o texto do livro em inglês com posição e estilo",
        (["--leitura"], {"choices": ["auto", "texto", "ocr"], "default": "auto", "help": "Copiar os caracteres do PDF ou reler com OCR"}),
        (["--paginas"], {"help": "Só estas páginas, como 10-20, para teste"}),
    )
    livro.exigir("en")
    doc = pymupdf.open(livro.pdf)
    i, _, f = (a.paginas or f"1-{len(doc)}").partition("-")
    numeros = range(int(i), int(f or i) + 1)
    paginas, giradas = {}, 0
    if usar_ocr(livro, a.leitura):
        from rapidocr import LangRec, RapidOCR

        leitor = RapidOCR(params={"Rec.lang_type": LangRec.EN, "Global.log_level": "error"})
        pasta = livro.trabalho / "ocr"
        pasta.mkdir(exist_ok=True)
        for n in numeros:
            paginas[n] = linhas_do_ocr(leitor, doc[n - 1], pasta / f"{n:04d}.json")
            if n % 25 == 0:
                print(f"OCR: página {n}", flush=True)
        igualar_tamanhos(paginas)
        livro.dados["cobrir"] = list(numeros)
        baixas = [(n, x[4]) for n in numeros for x in ler(pasta / f"{n:04d}.json") if x[5] < 0.9]
        (livro.saida / "ocr-duvidas.txt").write_text("".join(f"p. {n}: {t}\n" for n, t in baixas) or "Sem dúvidas.\n")
    else:
        livro.dados["cobrir"] = livro.dados["sobre_imagem"]
        for n in numeros:
            paginas[n], g = linhas_da_pagina(doc[n - 1], livro.dados.get("letras", {}))
            giradas += g
            marcar_sublinhados(paginas[n], doc[n - 1])
            if n in livro.dados["cobrir"] and sum(len(x["t"]) for x in paginas[n]) < 200:
                print(f"Página {n}: o texto faz parte da imagem e fica como no original")
                paginas[n] = []
    cobrir = set(livro.dados["cobrir"])
    unidades, tamanhos, fixos = [], Counter(), {}
    marcar_bordas(paginas, doc)
    colunas = medir_colunas(paginas)
    for n, linhas in paginas.items():
        p = doc[n - 1]
        if n in cobrir:
            for x in linhas:
                x["cs"] = [(c[0], c[1], c[2], {**c[3], "neg": x["e"]["neg"], "cor": x["e"]["cor"]}) for c in x["cs"]]
        for grupo in paragrafos(por_coluna(juntar_capitular(linhas), colunas[n], p.rect.width)):
            texto = " ".join(x["t"] for x in grupo)
            if not re.search(LETRA + "{2}", texto) or re.fullmatch(r"(https?://|www\.)\S+|[ivxlcIVXLC]+", texto):
                fixos.setdefault(n, []).extend([x["x0"], x["y0"], x["x1"], x["y1"]] for x in grupo)
                continue
            pt = parte(grupo, p.rect.width, n)
            if pt["e"]["mono"] and len(grupo) > 1:
                continue
            tamanhos[round(pt["e"]["tam"] * 2) / 2] += len(texto)
            unidades.append({"g": grupo, "partes": [pt], "altura": p.rect.height})
    if not unidades:
        raise SystemExit("Nenhum texto encontrado no PDF.")
    corpo = tamanhos.most_common(1)[0][0]
    borda = Counter(re.sub(r"\d+", "#", u["partes"][0]["largura_texto"][1]) for u in unidades if len(u["g"]) == 1)
    for u in unidades:
        x = u["partes"][0]
        t = x["largura_texto"][1]
        margem = x["caixa"][3] < u["altura"] * 0.12 or x["caixa"][1] > u["altura"] * 0.88
        if margem and len(u["g"]) == 1 and borda[re.sub(r"\d+", "#", t)] > 1:
            u["tipo"] = "cabecalho"
        elif "guia" in x:
            u["tipo"] = "indice"
        elif x["e"]["tam"] > corpo * 1.15 and len(t) < 200:
            u["tipo"] = "titulo"
        elif abs(x["e"]["tam"] - corpo) < 0.6:
            u["tipo"] = "corpo"
        else:
            u["tipo"] = "outro"
    votos = Counter(u["partes"][0]["alinha"] for u in unidades if u["tipo"] == "corpo" and len(u["g"]) > 3)
    padrao = votos.most_common(1)[0][0] if votos else "esquerda"
    for u in unidades:
        x = u["partes"][0]
        if u["tipo"] == "corpo" and x["alinha"] == "esquerda" and len(u["g"]) < 3 and padrao == "justificado":
            x["alinha"] = padrao
    juntas = []
    ultimo = None
    for u in unidades:
        if u["tipo"] == "corpo":
            a = ultimo
            if a and u["partes"][0]["p"] - a["partes"][-1]["p"] in (0, 1) and a["fim"][-1:] not in FINAIS and mesmo_estilo(a["partes"][-1]["e"], u["partes"][0]["e"]) and (u["partes"][0]["p"] > a["partes"][-1]["p"] or u["partes"][0]["caixa"][0] > a["partes"][-1]["caixa"][2]) and not u["partes"][0]["recuo"] and not (u["partes"][0]["alinha"] == "centro" and a["partes"][-1]["alinha"] != "centro" and u["g"][0]["t"][0].isupper()) and (u["g"][0]["t"][0].islower() or re.search(LIGA_FORTE, a["fim"]) or a["g"][-1]["x1"] > a["g"][-1]["dir"] - a["g"][-1]["e"]["tam"] * 4):
                a["partes"] += u["partes"]
                a["g"] = a["g"] + u["g"]
                a["fim"] = u["g"][-1]["t"]
                continue
            u["fim"] = u["g"][-1]["t"]
            ultimo = u
        elif u["tipo"] == "titulo" and ultimo and u["partes"][0]["p"] > ultimo["partes"][-1]["p"] and len(u["g"][0]["t"]) > 3:
            ultimo = None
        if u["partes"][0]["alinha"] in ("centro", "direita"):
            u["partes"][0]["recuo"] = 0
        juntas.append(u)
    cores, blocos = [], []
    for u in juntas:
        orig = marcar(u["g"], u["partes"][0]["e"], cores)
        blocos.append({"id": len(blocos), "p": u["partes"][0]["p"], "tipo": u["tipo"], "curto": u["tipo"] in ("titulo", "cabecalho", "indice"), "orig": orig, "partes_pdf": u["partes"]})
    livro.dados.update(cores=cores, corpo=corpo)
    livro.salvar()
    gravar(livro.trabalho / "blocos.json", blocos)
    gravar(livro.trabalho / "fixos.json", fixos)
    print(f"{len(blocos)} blocos, {sum(len(x['orig']) for x in blocos)} caracteres; corpo {corpo} pt")
    print("Tipos: " + ", ".join(f"{k} {v}" for k, v in Counter(x["tipo"] for x in blocos).most_common()))
    if giradas:
        print(f"{giradas} linhas giradas ficam como no original; conferir depois")


if __name__ == "__main__":
    main()
