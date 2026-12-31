import re
import time

from livro import RAIZ, glossario, gravar, ler, linha_de_comando

MODELO = RAIZ / "modelos/traducao/Qwen3.5-9B-Q4_K_M.gguf"
MEMORIA = 7000
HAN = "[\u4e00-\u9fff]"
SISTEMA = {
    "zh": "你是佛教典籍翻译，把中文译成巴西葡萄牙语。只输出译文。术语表里的译法直接用在句子里，不要在后面用括号重复，也不要加拼音。术语表里没有的佛名、人名，按字义意译，不得自己编造梵文名。",
    "en": "You are a literary translator from English into Brazilian Portuguese. Output only the translation. Use the glossary renderings. Never add, explain, summarize or omit anything. Keep every tag such as <b>, <i>, <sup> and <c1> around the matching words. Copy mantras, dharanis and romanized Sanskrit, Pali or Chinese recitations exactly as they are, without translating them. Style: a pure land is a \"Terra\", never \"País\" or \"Reino\"; rebirth in the Pure Land is \"nascer\", never \"reencarnar\"; write bodisatva, nianfo and sutra in lowercase; repeat identical sentences with identical wording; in numbered lists of actions use the infinitive; keep Chinese characters that appear in the text; prefer simple, natural sentences that read well aloud.",
}
ROTULO = {"sentido": "解", "explicacao": "釋"}


def memoria_livre():
    for x in open("/proc/meminfo"):
        if x.startswith("MemAvailable"):
            return int(x.split()[1]) // 1024
    return 0


def pedido_zh(livro, blocos, k, glos, tentativa):
    from opencc import OpenCC

    simples = OpenCC("t2s").convert
    z = blocos[k]["orig"]
    resto, termos = simples(re.sub("[。、]", "", z)), []
    for a, c in glos:
        if a in resto:
            termos.append(f"{a} 翻译成 {c}")
            resto = resto.replace(a, "|")
    antes = "".join(x["orig"] for x in blocos[max(0, k - 2) : k])[-160:]
    depois = blocos[k + 1]["orig"][:40] if k + 1 < len(blocos) else ""
    d = livro.dados
    s = f"【背景信息】\n书名：《{d['titulo_original']}》，作者：{d['autor']}。{d['contexto']}文字可能由OCR识别，有个别错字，「。」有时只表示停顿。\n上文：{antes}\n下文：{depois}\n\n"
    if termos:
        s += "参考下面的翻译：\n" + "\n".join(termos) + "\n\n"
    s += "请结合背景信息将以下文字翻译为巴西葡萄牙语。译文要完整、准确、自然，适合书面阅读，不要省略，不要概括。"
    s += "〔〕内是书中的小字注释，这一部分的译文放在方括号[ ]内，其余文字不用方括号。" if "〔" in z else "不要使用方括号。"
    s += "书中讲解某个汉字或词语时，保留该汉字并说明它的意思。只输出译文，不要额外解释，不要加入上文或下文的内容。"
    return s + (" 务必逐句完整翻译。" if tentativa else "") + "\n\n【待翻译文本】\n" + z


def pedido_en(livro, blocos, k, glos, tentativa):
    z = blocos[k]["orig"]
    limpo = re.sub(r"<[^>]+>", "", z)
    termos = [f"{a} = {c}" for a, c in glos if re.search(rf"\b{re.escape(a)}\b", limpo, re.I)]
    corpo = [re.sub(r"<[^>]+>", "", x["orig"]) for x in blocos[max(0, k - 2) : k]]
    d = livro.dados
    s = f"Book: {d['titulo_original']}, by {d['autor']}. {d['contexto']}\nPrevious text (context only, do not translate): {' '.join(corpo)[-500:]}\n\n"
    if termos:
        s += "Glossary:\n" + "\n".join(termos) + "\n\n"
    s += "Translate the text below into natural written Brazilian Portuguese."
    if blocos[k].get("curto"):
        s += " It is a heading or label: keep it short."
    return s + (" Translate every sentence completely and keep all tags." if tentativa else "") + "\n\nText:\n" + z


def etiquetas(t):
    return sorted(re.findall(r"</?[a-z]+\d*>", t))


def defeito(idioma, z, v, fim):
    if fim == "length":
        return "cortado"
    if not v:
        return "vazio"
    n = len(re.sub(r"\W", "", re.sub(r"<[^>]+>", "", z)))
    m = len(re.sub(r"<[^>]+>", "", v))
    if idioma == "zh":
        if n > 15 and m < 1.3 * n:
            return "curto demais"
        if m > 9 * n + 60:
            return "longo demais"
        if "〔" not in z and "[" in v:
            return "colchetes"
        if "〔" in z and "[" not in v:
            return "nota sem colchetes"
        if len(re.findall(HAN, v)) > max(10, 0.5 * n):
            return "chinês demais"
    else:
        if n > 40 and m < 0.75 * n:
            return "curto demais"
        if m > 2.2 * n + 40:
            return "longo demais"
        if etiquetas(z) != etiquetas(v):
            return "etiquetas diferentes"
        if n > 40 and re.sub(r"\W", "", v) == re.sub(r"\W", "", z):
            return "sem tradução"
    w = v.split()
    if any(w[a : a + 8] == w[a + 8 : a + 16] == w[a + 16 : a + 24] for a in range(len(w) - 23)):
        return "repetido"
    return ""


def main():
    livro, a = linha_de_comando(
        "Traduz o rascunho com o Qwen3.5 9B, no computador",
        (["--ids"], {"nargs": "+", "type": int, "help": "Só estes blocos, para teste; mostra o resultado"}),
        (["--so-montar"], {"action": "store_true", "help": "Não abre o modelo; monta o rascunho com o que já existe"}),
    )
    livro.exigir()
    if not livro.dados["titulo_original"] or not livro.dados["contexto"]:
        raise SystemExit(f"Preencha titulo_original, autor e contexto em {livro.arquivo}")
    idioma = livro.dados["idioma"]
    blocos = ler(livro.trabalho / "blocos.json")
    arquivo = livro.trabalho / "traducoes.json"
    memoria = ler(arquivo, {})
    glos = glossario(livro)
    if idioma == "zh":
        glos = [x for x in glos if x[0] != "燃"]
    ids = a.ids or range(len(blocos))
    falta = [k for k in ids if memoria.get(blocos[k]["orig"], {}).get("erro", "x") == "x"]
    print(f"{len(ids)} blocos, {len(falta)} a traduzir", flush=True)
    if falta and not a.so_montar:
        from servidor import SERVIDOR, servidor

        ausentes = [str(x) for x in (SERVIDOR, MODELO) if not x.exists()]
        if ausentes:
            raise SystemExit("Tradutor não instalado. Rode instalar_modelos.py da skill dharma-legendas. Faltam: " + ", ".join(ausentes))
        if memoria_livre() < MEMORIA:
            raise SystemExit(f"Só há {memoria_livre()} MB livres; o tradutor precisa de {MEMORIA}. Peça ao usuário para fechar programas.")
        pedido = pedido_zh if idioma == "zh" else pedido_en
        t0 = time.time()
        with servidor(["-m", MODELO], livro.trabalho / "traducao.log") as pedir:
            for q, k in enumerate(falta, 1):
                z = blocos[k]["orig"]
                for tentativa in range(2):
                    corpo = {
                        "messages": [{"role": "system", "content": SISTEMA[idioma]}, {"role": "user", "content": pedido(livro, blocos, k, glos, tentativa)}],
                        "temperature": 0.3 * tentativa,
                        "max_tokens": 1400,
                        "chat_template_kwargs": {"enable_thinking": False},
                    }
                    c = pedir(corpo)["choices"][0]
                    v = (c["message"].get("content") or "").strip()
                    e = defeito(idioma, z, v, c["finish_reason"])
                    if not e:
                        break
                if e == "colchetes":
                    v = re.sub(r"\s*\[([^\]]*)\]", lambda m: "" if len(m[1]) < 40 else " " + m[1], v).strip()
                    e = defeito(idioma, z, v, "stop")
                memoria[z] = {"pt": v, "erro": e}
                gravar(arquivo, memoria)
                if q == 5 or q % 20 == 0:
                    gasto = time.time() - t0
                    print(f"{q} de {len(falta)}; {gasto / 60:.0f} min; faltam cerca de {gasto / q * (len(falta) - q) / 60:.0f} min", flush=True)
    if a.ids:
        for k in a.ids:
            m = memoria.get(blocos[k]["orig"], {})
            print(f"\n# {k} p. {blocos[k]['p']} {m.get('erro', '')}\n{blocos[k]['orig']}\n{m.get('pt')}")
        return
    rascunho, avisos = [], []
    for x in blocos:
        m = memoria.get(x["orig"]) or {"pt": "", "erro": "sem tradução"}
        rascunho.append({**x, "pt": m["pt"] or "(TRADUZIR)", "aviso": m["erro"]})
        if m["erro"]:
            avisos.append(f"#{x['id']} p. {x['p']}: {m['erro']}")
    gravar(livro.trabalho / "rascunho.json", rascunho)
    print(f"Rascunho com {len(rascunho)} blocos; {len(avisos)} avisos")
    print("\n".join(avisos[:30]))


if __name__ == "__main__":
    main()
