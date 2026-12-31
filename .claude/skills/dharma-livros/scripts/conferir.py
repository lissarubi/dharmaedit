from livro import aplicar, linha_de_comando
from montagem import problemas


def main():
    livro, a = linha_de_comando("Confere a revisão e o texto antes de montar", (["--lote"], {"type": int, "help": "Só valida o JSON deste lote"}))
    livro.exigir()
    blocos, erros, duvidas = aplicar(livro, [a.lote] if a.lote else None)
    if erros:
        raise SystemExit("Erros na revisão:\n" + "\n".join(erros))
    if a.lote:
        print(f"Lote {a.lote} aplica sem erros; {len(duvidas)} dúvidas")
        return
    achados = problemas(blocos, livro.dados["idioma"])
    print(f"{len(blocos)} blocos; {len(achados)} problemas; {len(duvidas)} dúvidas para conferência humana")
    print("\n".join(achados[:60]))
    if len(achados) > 60:
        print(f"... mais {len(achados) - 60}")


if __name__ == "__main__":
    main()
