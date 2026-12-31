import re
import subprocess
import urllib.parse
import urllib.request

import pymupdf
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

from livro import FONTES

PARECIDAS = [
    ("schoolbook|schola", ["C059", "TeX Gyre Schola", "Libre Caslon Text"]),
    ("garamond|granjon|sabon", ["EB Garamond"]),
    ("minion|crimson|arno", ["Crimson Pro"]),
    ("fairfield|cochin|bookman", ["Libre Caslon Text"]),
    ("induni-p|palatino|book.?antiqua|palladio", ["P052", "TeX Gyre Pagella", "Gelasio"]),
    ("gentium", ["Gentium Book Plus", "Gentium Plus", "Charis SIL"]),
    ("papyrus", ["Fondamento", "Marcellus"]),
    ("baskerville", ["Libre Baskerville"]),
    ("caslon", ["Libre Caslon Text"]),
    ("bodoni|didot", ["Bodoni Moda"]),
    ("bembo|goudy|jenson|centaur", ["Cardo"]),
    ("georgia", ["Gelasio"]),
    ("cambria", ["Caladea"]),
    ("^cm(r|bx|ti|sl|csc|dunh|b|ss)|lmroman", ["CMU Serif", "Latin Modern Roman", "STIX Two Text"]),
    ("charter", ["Charis SIL"]),
    ("times|tinos|nimbusrom", ["Tinos"]),
    ("helvetica|arial|univers|nimbussan", ["Arimo"]),
    ("vag|rounded", ["Nunito"]),
    ("futura|avenir|century.?gothic", ["Jost"]),
    ("gill", ["Cabin"]),
    ("frutiger|myriad|segoe", ["Source Sans 3"]),
    ("calibri", ["Carlito"]),
    ("optima", ["Marcellus"]),
    ("trajan|castellar", ["Cinzel"]),
    ("verdana|tahoma", ["Noto Sans"]),
    ("courier|mono|consol", ["Cousine"]),
]
ACENTOS = "áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇabcdefghijklmnopqrstuvwxyz0123456789.,;:!?-"


def limpo(nome):
    n = re.sub(r"(PS)?(MT)?$", "", nome.split("+")[-1])
    n = re.sub(r"[-,_ ]*(Bold|Italic|Oblique|Regular|Roman|Medium|Semibold|Light|Book|Black|It|Obl|BdIt|Bd)+$", "", n, flags=re.I)
    return re.sub(r"(?<=[a-z])(?=[A-Z])", " ", n).strip()


def instaladas(familia):
    r = subprocess.run(["fc-list", f":family={familia}", "file", "style"], capture_output=True, text=True).stdout
    achadas = {}
    for x in r.splitlines():
        arq, _, est = x.partition(": :style=")
        if not re.search(r"\.ttf$", arq) or "VF" in arq or "[" in arq:
            continue
        chave = (bool(re.search("bold", est, re.I)), bool(re.search("ital|obli", est, re.I)))
        if re.search("^(regular|roman|book|bold|italic|oblique|bold italic|bold oblique)", est, re.I):
            achadas.setdefault(chave, arq)
    return achadas if (False, False) in achadas else {}


def google(familia):
    pasta = FONTES / familia.replace(" ", "")
    achadas = {}
    for eixo in ("ital,wght@0,400;0,700;1,400;1,700", "wght@400;700", ""):
        locais = {(b, i): pasta / f"{'b' if b else 'r'}{'i' if i else ''}.ttf" for b in (False, True) for i in (False, True)}
        prontas = {k: str(v) for k, v in locais.items() if v.exists()}
        if prontas:
            return prontas
        url = "https://fonts.googleapis.com/css2?family=" + urllib.parse.quote_plus(familia) + (":" + eixo if eixo else "")
        try:
            css = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=30).read().decode()
        except OSError:
            continue
        for f in re.findall(r"@font-face\s*{(.*?)}", css, re.S):
            u = re.search(r"url\((https://[^)]+\.ttf)\)", f)
            if u:
                pasta.mkdir(parents=True, exist_ok=True)
                chave = ("weight: 700" in f, "style: italic" in f)
                locais[chave].write_bytes(urllib.request.urlopen(u[1], timeout=60).read())
                achadas[chave] = str(locais[chave])
        if achadas:
            return achadas
    return {}


def cobre(caminho, letras):
    try:
        f = pymupdf.Font(fontfile=caminho)
        return all(f.has_glyph(ord(c)) for c in letras)
    except Exception:
        return False


def vazias(caminho):
    faixas = [range(0x21, 0x7F), range(0xA1, 0x180), range(0x1E00, 0x1F00), range(0x2010, 0x2027), range(0xFB01, 0xFB03)]
    r = []
    try:
        f = pymupdf.Font(fontfile=caminho)
        t = TTFont(caminho)
        ordem, desenhos = t.getGlyphOrder(), t.getGlyphSet()
        for c in (c for x in faixas for c in x if c not in (0xAD, 0x2011)):
            g = f.has_glyph(c)
            if g:
                caneta = BoundsPen(desenhos)
                desenhos[ordem[g]].draw(caneta)
                if caneta.bounds is None:
                    r.append(chr(c))
    except Exception:
        return ["?"]
    return r


def desenha(caminho):
    css = f"@font-face{{font-family:t;src:url({caminho.lstrip('/')})}} p{{font-family:t}}"
    prova = pymupdf.open()
    p = prova.new_page()
    try:
        p.insert_htmlbox(p.rect, f"<p>{ACENTOS}</p>", css=css, archive=pymupdf.Archive("/"))
    except Exception:
        return False
    return len(prova.get_page_fonts(0)) == 1 and "á" in p.get_text() and "ç" in p.get_text()


def embutidas(doc, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    r, vistas = {}, set()
    for p in range(len(doc)):
        for x in doc.get_page_fonts(p):
            if x[0] in vistas:
                continue
            vistas.add(x[0])
            nome, ext, _, dados = doc.extract_font(x[0])
            if dados and ext in ("ttf", "otf", "cff", "pfa"):
                arq = pasta / f"{x[0]}.{ext}"
                arq.write_bytes(dados)
                if cobre(str(arq), ACENTOS) and not vazias(str(arq)) and desenha(str(arq)):
                    r.setdefault(nome.split("+")[-1], str(arq))
    return r


def escolher(nome, e, troca, proprias):
    candidatas = [troca[nome]] if nome in troca else []
    if nome != "OCR":
        candidatas.append(limpo(nome))
        candidatas += next((c for r, c in PARECIDAS if re.search(r, nome, re.I)), [])
    candidatas += ["Cousine"] if e["mono"] else ["Tinos" if e["serifa"] else "Arimo"]
    for f in candidatas:
        achadas = dict(instaladas(f) or google(f))
        if achadas and all(cobre(a, ACENTOS) for a in achadas.values()):
            if nome not in proprias:
                return f, achadas
            for n, a in proprias.items():
                if limpo(n) == limpo(nome):
                    achadas[(bool(re.search("bold", n, re.I)), bool(re.search("ital|obli", n, re.I)))] = a
            achadas[(e["neg"], e["ita"])] = proprias[nome]
            return "embutida", achadas
    raise SystemExit(f"Nenhuma fonte serviu para {nome}. Informe uma em 'fontes', no livro.json.")
