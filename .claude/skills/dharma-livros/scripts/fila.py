import argparse
import re
import subprocess
import sys
from pathlib import Path

from livro import Livro, ler

AQUI = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description="Traduz vários livros em sequência, do menor para o maior")
    ap.add_argument("pasta", type=Path, help="Pasta com os livros já lidos (inspecionar e ler_zh ou ler_en feitos)")
    ap.add_argument("--so", nargs="+", default=[], help="Só os livros cujo nome contém um destes textos")
    ap.add_argument("--estado", action="store_true", help="Mostra quanto falta e sai")
    a = ap.parse_args()
    livros = []
    for pdf in sorted(a.pasta.rglob("*.pdf")):
        if any(p.endswith("-traducao") for p in pdf.parts) or a.so and not any(s in pdf.name for s in a.so):
            continue
        if not (pdf.parent / f"{pdf.stem}-traducao/.trabalho/blocos.json").exists():
            print(f"Sem leitura ainda: {pdf.name}")
            continue
        livro = Livro(pdf)
        prontas = ler(livro.trabalho / "traducoes.json", {})
        origs = [x["orig"] for x in ler(livro.trabalho / "blocos.json")]
        total = sum(map(len, origs))
        feito = sum(len(o) for o in origs if o in prontas)
        livros.append((total, feito, livro))
    livros.sort(key=lambda x: x[0])
    if a.estado:
        for total, feito, livro in livros:
            print(f"{feito / max(1, total):6.1%} de {total:7} caracteres  {livro.pdf.name}")
        soma, prontos = sum(x[0] for x in livros), sum(x[1] for x in livros)
        print(f"Total: {prontos / max(1, soma):.1%} de {soma} caracteres")
        return
    falhas = []
    for _, _, livro in livros:
        print(f"\n== {livro.pdf.name}", flush=True)
        passos = ["traduzir.py"] + (["pdf_en.py"] if livro.dados["idioma"] == "en" else [])
        for passo in passos:
            r = subprocess.run([sys.executable, str(AQUI / passo), str(livro.pdf)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) if passo == "pdf_en.py" else subprocess.run([sys.executable, "-u", str(AQUI / passo), str(livro.pdf)])
            if passo == "pdf_en.py":
                print(re.sub(r"(?m)^Página \d+\n", "", r.stdout), flush=True)
            if r.returncode:
                falhas.append(f"{livro.pdf.name}: {passo}")
                break
    print("\nFila terminada." + (" Falharam: " + "; ".join(falhas) if falhas else ""))


if __name__ == "__main__":
    main()
