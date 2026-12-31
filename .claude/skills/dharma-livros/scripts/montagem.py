import re


def paragrafos(blocos):
    r = []
    for k in sorted(blocos):
        x = blocos[k]
        for p in x.get("partes") or [x]:
            if p["tipo"] in ("omitir", "cabecalho", "indice"):
                continue
            pt = re.sub(r"\s*\n\s*", " ", p["pt"]).strip()
            orig = p["orig"].strip()
            if p["tipo"] == "cont" and r and r[-1]["tipo"] not in ("capitulo", "secao"):
                r[-1]["pt"] += " " + pt
                r[-1]["orig"] += orig
                r[-1]["ate"] = x["p"]
                continue
            r.append({"id": k, "p": x["p"], "ate": x["p"], "tipo": "texto" if p["tipo"] == "cont" else p["tipo"], "orig": orig, "pt": pt, "nota": x.get("nota")})
    return r


def problemas(blocos, idioma):
    r = []
    if idioma == "en":
        grupos = {}
        for i, x in sorted(blocos.items()):
            if x["tipo"] != "omitir" and len(x["orig"]) < 90:
                grupos.setdefault(x["orig"].strip().lower(), {}).setdefault(x["pt"].strip().lower(), i)
        r += [f"#{min(g.values())} '{o}': traduzido de formas diferentes: {list(g)}" for o, g in grupos.items() if len(g) > 1]
    for k, x in sorted(blocos.items()):
        for p in x.get("partes") or [x]:
            t = p["pt"]
            onde = f"#{k} p. {x['p']}"
            if "(TRADUZIR)" in t or not t.strip() and p["tipo"] != "omitir":
                r.append(f"{onde}: sem tradução")
                continue
            fundo = 0
            for c in t:
                fundo += (c == "[") - (c == "]")
                if fundo not in (0, 1):
                    break
            if fundo and idioma == "zh":
                r.append(f"{onde}: colchetes desencontrados")
            han = len(re.findall("[\u4e00-\u9fff]", t))
            if idioma == "zh" and han > 0.25 * len(t):
                r.append(f"{onde}: muito chinês no português")
            if idioma == "en":
                if sorted(re.findall(r"</?[a-z]+\d*>", t)) != sorted(re.findall(r"</?[a-z]+\d*>", p["orig"])):
                    r.append(f"{onde}: etiquetas diferentes do original")
                limpo = re.sub(r"<i>.*?</i>|<[^>]+>|[“\"].*?[”\"]", " ", t)
                ingles = len(re.findall(r"\b(the|of|and|with|which|this|from|are|was)\b", limpo))
                if ingles > max(2, len(limpo.split()) * 0.06):
                    r.append(f"{onde}: sobrou inglês")
                a, b = (sorted(re.findall(r"\d+", re.sub(r"<[^>]+>", " ", v))) for v in (p["orig"], t))
                if len(a) - len(b) > 1:
                    r.append(f"{onde}: números sumiram ({' '.join(a[:8])} / {' '.join(b[:8])})")
    return r
