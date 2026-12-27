import re
import subprocess

from PIL import ImageFont

from comum import normalizar

TAMANHO = 80
LARGURA = 640
FRACAS = {"o", "a", "os", "as", "um", "uma", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas", "e", "que", "com", "por", "para", "ao", "se", "seu", "sua", "ou", "mas", "não", "é"}
JUNTAS = {("terra", "pura"), ("buda", "amitabha"), ("namo", "amituofo"), ("mestre", "renshan")}


def fonte():
    r = subprocess.run(["fc-match", "-f", "%{family[0]}|%{file}", "Montserrat:bold"], capture_output=True, text=True).stdout
    familia, arquivo = r.split("|")
    return familia, ImageFont.truetype(arquivo, round(TAMANHO / 1.219))


def corrigir(palavras, correcoes):
    for errado, certo in sorted(correcoes.items(), key=lambda x: -len(x[0])):
        alvo = [normalizar(x) for x in errado.split()]
        novo = certo.split()
        i, r = 0, []
        while i < len(palavras):
            grupo = palavras[i : i + len(alvo)]
            if [normalizar(w["t"]) for w in grupo] == alvo:
                a, b = grupo[0]["i"], grupo[-1]["f"]
                fim = re.search(r"[.,!?…;:]*$", grupo[-1]["t"])[0]
                passo = (b - a) / len(novo)
                for k, t in enumerate(novo):
                    r.append({**grupo[0], "t": t + (fim if k == len(novo) - 1 else ""), "i": a + k * passo, "f": a + (k + 1) * passo})
                i += len(alvo)
            else:
                r.append(palavras[i])
                i += 1
        palavras = r
    return palavras


def linhas(textos, f):
    if f.getlength(" ".join(textos)) <= LARGURA:
        return [len(textos)]
    melhor = None
    for k in range(1, len(textos)):
        a, b = f.getlength(" ".join(textos[:k])), f.getlength(" ".join(textos[k:]))
        if max(a, b) > LARGURA:
            continue
        custo = abs(a - b) + (120 if normalizar(textos[k - 1]) in {normalizar(x) for x in FRACAS} else 0)
        if (normalizar(textos[k - 1]), normalizar(textos[k])) in JUNTAS:
            custo += 400
        if melhor is None or custo < melhor[0]:
            melhor = (custo, k)
    return [melhor[1], len(textos)] if melhor else None


def blocos(palavras, f):
    r, i = [], 0
    fracas = {normalizar(x) for x in FRACAS}
    while i < len(palavras):
        opcoes = []
        for n in range(1, 7):
            g = palavras[i : i + n]
            if len(g) < n or (n > 1 and linhas([w["t"] for w in g], f) is None):
                break
            if n > 1 and g[-1]["i"] - g[-2]["f"] > 0.7:
                break
            u = g[-1]["t"]
            resto = len(palavras) - i - n
            custo = abs(n - 5) * 2
            if normalizar(u) in fracas and resto:
                custo += 5
            if u.endswith((".", "?", "!", "…")):
                custo -= 7
            elif u.endswith((",", ";", ":")):
                custo -= 3
            if resto and (normalizar(u), normalizar(palavras[i + n]["t"])) in JUNTAS:
                custo += 12
            if resto == 1:
                custo += 4
            opcoes.append((custo, n))
            if u.endswith((".", "?", "!", "…")):
                break
        n = min(opcoes)[1]
        r.append(palavras[i : i + n])
        i += n
    return r


def tempo(s):
    c = max(0, round(s * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def gerar(palavras, topo, duracao, destino):
    familia, f = fonte()
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: P,{familia},{TAMANHO},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,8,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    bs = blocos(palavras, f)
    for n, b in enumerate(bs):
        limite = bs[n + 1][0]["i"] if n + 1 < len(bs) else duracao
        fim = min(limite, max(b[-1]["f"] + 0.35, b[0]["i"] + 0.83))
        if limite - fim < 0.25:
            fim = limite
        textos = [re.sub(r"[{}\\]", "", w["t"]) for w in b]
        quebras = linhas(textos, f) or [len(textos)]
        for k, w in enumerate(b):
            a = w["i"]
            z = b[k + 1]["i"] if k + 1 < len(b) else fim
            if tempo(z) <= tempo(a):
                continue
            t = ""
            for j, x in enumerate(textos):
                t += ("" if j == 0 else "\\N" if j in quebras else " ") + (f"{{\\c&H00D4FF&}}{x}{{\\c&HFFFFFF&}}" if j == k else x)
            ev.append(f"Dialogue: 0,{tempo(a)},{tempo(z)},P,,0,0,0,,{{\\pos(540,{topo})}}{t}")
    destino.write_text(cab + "\n".join(ev) + "\n")
    return len(bs)
