import argparse
import re
import time

from base import SKILL, escrever_frases, gravar, ler, pastas
from servidor import RAIZ, SERVIDOR, servidor

MODELO = RAIZ / "modelos/traducao/Qwen3.5-9B-Q4_K_M.gguf"
CPS = 17
FIM = "。？！?!；;"
FOLGA = 1.1


def agrupar(frases, correcoes):
    r = []
    for x in frases:
        z = correcoes.get(str(x["id"]), x["zh"])
        a = r[-1] if r else None
        junta = a and x["i"] - a["f"] < 0.8 and x["f"] - a["i"] <= 6 and a["zh"][-1:] not in FIM and len(a["zh"]) + len(z) <= 32
        if junta:
            a["ids"].append(x["id"])
            a["zh"] += z
            a["f"] = x["f"]
        else:
            r.append({"ids": [x["id"]], "i": x["i"], "f": x["f"], "zh": z})
    return r


def chave(e):
    return f"{e['ids'][0]}|{e['zh']}"


def harmonizar(entradas, textos, glossario):
    nomes = {p.strip(".,;:?!\"'") for _, b in glossario for p in b.split() if p[:1].isupper()}
    for v in textos:
        nomes |= {p.strip(".,;:?!\"'") for a, p in zip(v.split(), v.split()[1:]) if p[:1].isupper() and a[-1] not in ".?!:\"" and len(p) > 1}
    r = []
    for n, (e, v) in enumerate(zip(entradas, textos)):
        fim = e["zh"][-1:]
        if v.endswith(".") and not v.endswith("..") and fim not in FIM + "”":
            v = v[:-1] + ("," if fim in "，," else "")
        elif v.endswith(",") and fim in "。":
            v = v[:-1] + "."
        anterior = entradas[n - 1]["zh"][-1:] if n else "。"
        palavra = v.split()[0].strip(".,;:?!\"'") if v else ""
        if anterior not in FIM + "”：:" and v[:1].isupper() and palavra not in nomes:
            v = v[0].lower() + v[1:]
        r.append(v)
    return r


def ler_glossario():
    linhas = (SKILL / "references/glossario-pt.txt").read_text().splitlines()
    return sorted((x.strip().split("=", 1) for x in linhas if "=" in x), key=lambda x: -len(x[0]))


def caber(entradas, k):
    e = entradas[k]
    proxima = entradas[k + 1]["i"] if k + 1 < len(entradas) else e["f"] + 1
    return int(max(min(e["f"] + 1, proxima - 0.08) - e["i"], 0.84) * CPS)


def pedido(entradas, k, glossario):
    z = entradas[k]["zh"]
    termos = []
    for a, b in glossario:
        if a in z and not any(a in c for c, _ in termos):
            termos.append((a, b))
    antes = "".join(x["zh"] for x in entradas[max(0, k - 4) : k])
    depois = "".join(x["zh"] for x in entradas[k + 1 : k + 2])
    s = f"【背景信息】\n这是佛教净土宗法师讲经的字幕。\n上文：{antes}\n下文：{depois}\n\n"
    if termos:
        s += "参考下面的翻译：\n" + "\n".join(f"{a} 翻译成 {b}" for a, b in termos) + "\n\n"
    return s + "请结合背景信息将以下字幕翻译为巴西葡萄牙语，译文简短口语化。只输出这一句的译文，不要额外解释，不要加入上文或下文的内容；句子不完整时，译文也保持不完整。\n\n【待翻译文本】\n" + z


def pedido_curto(zh, pt, limite):
    return f"下面是一句佛教讲经字幕和它的巴西葡萄牙语译文。译文太长，观众来不及看。请把译文改写得更短，最多{limite}个字符（含空格）。必须保留原意、否定词、数字和佛教术语，不要添加内容，语句要自然。只输出改写后的葡萄牙语译文。\n\n原文：{zh}\n译文：{pt}"


def perguntar(pedir, texto):
    corpo = {"messages": [{"role": "user", "content": texto}], "temperature": 0, "max_tokens": 200, "chat_template_kwargs": {"enable_thinking": False}}
    r = pedir(corpo)["choices"][0]
    v = " ".join((r["message"].get("content") or "").split())
    return "" if r.get("finish_reason") == "length" or re.search(r"[\u4e00-\u9fff]", v) else v


def traduzir(entradas, memoria, arquivo, trabalho):
    glossario = ler_glossario()
    curtas = trabalho / "encurtadas.json"
    registro = ler(curtas, {})
    with servidor(["-m", MODELO], trabalho / "traducao.log") as pedir:
        t0 = time.time()
        for n, e in enumerate(entradas, 1):
            c = chave(e)
            if c not in memoria:
                v = perguntar(pedir, pedido(entradas, n - 1, glossario))
                limite = caber(entradas, n - 1)
                if len(v) > limite * FOLGA:
                    curta = perguntar(pedir, pedido_curto(e["zh"], v, limite))
                    termos = [b.lower() for a, b in glossario if a in e["zh"] and b.lower() in v.lower()]
                    if curta and len(curta) < len(v) and all(b in curta.lower() for b in termos):
                        registro[c] = [limite, v, curta]
                        v = curta
                if v:
                    memoria[c] = v
            if n % 20 == 0:
                gravar(arquivo, memoria)
                gravar(curtas, registro)
            if n % 50 == 0:
                print(f"{n} de {len(entradas)} em {time.time() - t0:.0f} s", flush=True)
    gravar(arquivo, memoria)
    gravar(curtas, registro)
    print(f"{len(registro)} traduções encurtadas pelo modelo")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--entradas-por-lote", type=int, default=150)
    p.add_argument("--refazer", action="store_true")
    a = p.parse_args()
    _, _, trabalho = pastas(a.video)
    if list((trabalho / "lotes").glob("lote-*.json")) and not a.refazer:
        raise SystemExit("Já há tradução em lotes/. Use --refazer para substituir.")
    if any((trabalho / "revisao").glob("lote-*.json")):
        raise SystemExit("Há revisões feitas sobre a tradução atual em revisao/. Mova-as antes de traduzir de novo.")
    frases = ler(trabalho / "frases.json")
    escrever_frases(trabalho, frases)
    ocr = ler(trabalho / "ocr.json", {})
    entradas = agrupar(frases, ler(trabalho / "correcoes.json", {}))
    falta = [str(x) for x in (SERVIDOR, MODELO) if not x.exists()]
    if falta:
        raise SystemExit("Tradutor não instalado. Rode instalar_modelos.py. Faltam: " + ", ".join(falta))
    arquivo = trabalho / "traducoes.json"
    memoria = ler(arquivo, {})
    novos = sum(chave(e) not in memoria for e in entradas)
    print(f"{len(entradas)} entradas, {novos} a traduzir", flush=True)
    if novos:
        traduzir(entradas, memoria, arquivo, trabalho)
    for x in [*(trabalho / "lotes").glob("lote-*.json"), *trabalho.glob("rascunho-*.txt")]:
        x.unlink()
    textos = harmonizar(entradas, [memoria.get(chave(e), "") for e in entradas], ler_glossario())
    lotes, k = [], 0
    while k < len(entradas):
        fim = min(k + a.entradas_por_lote, len(entradas))
        if len(entradas) - fim < 30:
            fim = len(entradas)
        elif fim < len(entradas):
            fim = max(range(fim - 15, fim + 1), key=lambda n: entradas[n]["i"] - entradas[n - 1]["f"])
        lotes.append((k, fim))
        k = fim
    for n, (x, y) in enumerate(lotes, 1):
        gravar(trabalho / "lotes" / f"lote-{n:02d}.json", [{"ids": e["ids"], "pt": v} for e, v in zip(entradas[x:y], textos[x:y])])
        linhas = []
        for m in range(x, y):
            e = entradas[m]
            cabe = caber(entradas, m)
            pt = textos[m] or "(TRADUZIR)"
            nota = "".join(f" [OCR {i}: {ocr[str(i)]}]" for i in e["ids"] if str(i) in ocr)
            linhas.append(f"{e['ids'][0]}|{cabe}{'!' if len(pt) > cabe * FOLGA else ''}|{e['zh']}{nota}|{pt}")
        (trabalho / f"rascunho-{n:02d}.txt").write_text("\n".join(linhas) + "\n")
    faltam = sum(chave(e) not in memoria for e in entradas)
    print(f"{len(lotes)} lotes; {faltam} entradas sem rascunho, marcadas (TRADUZIR)")


if __name__ == "__main__":
    main()
