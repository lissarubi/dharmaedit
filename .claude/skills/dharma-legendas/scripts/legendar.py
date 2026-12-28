import argparse
import re

from base import escrever_frases, gravar, ler, pastas, salvar_transcricao, srt, texto
from legenda import FRACAS as BASICAS
from legenda import fonte, tempo

FRACAS = BASICAS | {"à", "às", "aos", "pelo", "pela", "pelos", "pelas", "num", "numa", "sem", "sob", "sobre", "como", "nem", "meu", "minha", "este", "esta", "esse", "essa", "isso", "já", "muito", "mais"}
LINHA = 42
CPS = 17
MINIMO = 0.84
MAXIMO = 7.0
SOBRA = 1.0
VAO = 0.08
ADIANTO = 0.3
ESTILO = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: P,{familia},72,&H0000E5FF,&H0000E5FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,8,60,60,48,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def linhas(texto):
    if len(texto) <= LINHA:
        return [texto]
    p = texto.split()
    melhor = None
    for k in range(1, len(p)):
        a, b = " ".join(p[:k]), " ".join(p[k:])
        if max(len(a), len(b)) > LINHA:
            continue
        custo = abs(len(a) - len(b))
        if p[k - 1].lower() in FRACAS:
            custo += 20
        if p[k - 1][-1] in ",.;:?!":
            custo -= 12
        if melhor is None or custo < melhor[0]:
            melhor = (custo, [a, b])
    return melhor[1] if melhor else None


def dividir(texto, duracao):
    if linhas(texto) and duracao <= MAXIMO:
        return [texto]
    p = texto.split()
    if len(p) < 2:
        return [texto]
    opcoes = []
    for k in range(1, len(p)):
        a, b = " ".join(p[:k]), " ".join(p[k:])
        custo = abs(len(a) - len(b))
        if p[k - 1][-1] in ".?!":
            custo -= 40
        elif p[k - 1][-1] in ",;:":
            custo -= 25
        if p[k - 1].lower() in FRACAS:
            custo += 30
        opcoes.append((custo, a, b))
    _, a, b = min(opcoes)
    parte = duracao * len(a) / (len(a) + len(b))
    return dividir(a, parte) + dividir(b, duracao - parte)


def revisoes(trabalho):
    pt, zh = {}, {}
    for arq in sorted((trabalho / "revisao").glob("lote-*.json")):
        d = ler(arq)
        if isinstance(d, dict):
            pt.update(d.get("pt", {}))
            zh.update(d.get("zh", {}))
    return pt, zh


def juntar(trabalho, frases, revisado):
    usados = set()
    indice = {x["id"]: x for x in frases}
    vistos, erros, itens = {}, [], []
    for arq in sorted((trabalho / "lotes").glob("lote-*.json")):
        for e in ler(arq):
            ids = e.get("ids") or []
            chave = str(ids[0]) if ids else ""
            traducao = " ".join(str(revisado.get(chave, e.get("pt", ""))).split())
            usados.add(chave)
            if not ids or any(k not in indice for k in ids) or ids != list(range(ids[0], ids[-1] + 1)):
                erros.append(f"{arq.name}: ids inválidos {ids}")
                continue
            for k in ids:
                if k in vistos:
                    erros.append(f"{arq.name}: frase {k} repetida, já está em {vistos[k]}")
                vistos[k] = arq.name
            if traducao:
                itens.append({"ids": ids, "i": indice[ids[0]]["i"], "f": indice[ids[-1]]["f"], "pt": traducao})
            elif not e.get("omitir") and chave not in revisado:
                erros.append(f"{arq.name}: frases {ids} sem tradução")
    erros += [f"Revisão da frase {k} não corresponde ao começo de uma entrada" for k in revisado if k not in usados]
    return sorted(itens, key=lambda x: x["i"]), vistos, erros


def cronometrar(itens):
    ev = []
    for x in itens:
        partes = dividir(x["pt"], x["f"] - x["i"])
        total, t = sum(map(len, partes)), x["i"]
        for q in partes:
            d = (x["f"] - x["i"]) * len(q) / total
            ev.append({"ids": x["ids"], "i": t, "fala": t + d, "pt": q})
            t += d
    for n, e in enumerate(ev):
        limite = ev[n + 1]["i"] - VAO if n + 1 < len(ev) else e["fala"] + SOBRA
        ideal = max(e["fala"] + 0.5, e["i"] + MINIMO, e["i"] + len(e["pt"]) / CPS)
        fim = min(ideal, max(e["fala"] + SOBRA, e["i"] + MINIMO), limite)
        if 0 < limite - fim < 0.5:
            fim = limite
        e["f"] = max(fim, e["i"] + 0.1)
        falta = max(len(e["pt"]) / CPS, MINIMO) - (e["f"] - e["i"])
        livre = e["i"] - (ev[n - 1]["f"] + VAO if n else 0)
        e["i"] -= max(0, min(falta, ADIANTO, livre))
    return ev


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--parcial", action="store_true")
    a = p.parse_args()
    video, saida, trabalho = pastas(a.video)
    frases = ler(trabalho / "frases.json")
    pt, zh = revisoes(trabalho)
    if zh:
        gravar(trabalho / "correcoes.json", {**ler(trabalho / "correcoes.json", {}), **zh})
    escrever_frases(trabalho, frases)
    itens, vistos, erros = juntar(trabalho, frases, pt)
    faltam = [x["id"] for x in frases if x["id"] not in vistos]
    if faltam and not a.parcial:
        erros.append(f"{len(faltam)} frases sem tradução, a partir de {faltam[0]}")
    if not itens:
        raise SystemExit("Nenhuma tradução em lotes/.")
    ev = cronometrar(itens)
    avisos = []
    for n, e in enumerate(ev):
        d = e["f"] - e["i"]
        e["cps"] = round(len(e["pt"]) / d, 1)
        if e["cps"] > CPS + 1:
            avisos.append({"ids": e["ids"], "aviso": f"rápida: {e['cps']} caracteres por segundo, cabem {int(d * CPS)}", "pt": e["pt"]})
        if d < MINIMO - 0.01:
            avisos.append({"ids": e["ids"], "aviso": f"curta: {d:.2f} s", "pt": e["pt"]})
        if d > MAXIMO + SOBRA:
            avisos.append({"ids": e["ids"], "aviso": f"longa: {d:.1f} s", "pt": e["pt"]})
        if linhas(e["pt"]) is None:
            avisos.append({"ids": e["ids"], "aviso": "não cabe em duas linhas", "pt": e["pt"]})
        if n and ev[n - 1]["f"] > e["i"]:
            erros.append(f"Sobreposição nas frases {e['ids']}")
    quebradas = [(e["i"], e["f"], linhas(e["pt"]) or [e["pt"]]) for e in ev]
    srt(saida / f"{video.stem}.traducao-pt.srt", [(i, f, "\n".join(l)) for i, f, l in quebradas])
    texto(saida / f"{video.stem}.traducao-pt.txt", [(x["i"], x["f"], x["pt"]) for x in itens])
    salvar_transcricao(video, saida, trabalho, frases)
    limpo = lambda t: re.sub(r"[{}\\]", "", t)
    (trabalho / "legenda.ass").write_text(ESTILO.replace("{familia}", fonte()[0]) + "".join(f"Dialogue: 0,{tempo(i)},{tempo(f)},P,,0,0,0,," + "\\N".join(map(limpo, l)) + "\n" for i, f, l in quebradas))
    gravar(trabalho / "relatorio.json", {"legendas": len(ev), "erros": erros, "avisos": avisos})
    print(f"{len(ev)} legendas, {len(erros)} erros, {len(avisos)} avisos: {trabalho / 'relatorio.json'}")
    for x in erros:
        print("ERRO", x)
    if erros:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
