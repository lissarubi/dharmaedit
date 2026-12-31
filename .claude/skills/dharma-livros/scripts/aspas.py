import json
import re
import sys

from livro import Livro, aplicar


def curvas(t):
    t = re.sub(r'(^|[\s(\[—–‘])((?:<\w+>)*)"(?=[^\s,.;:!?)])', r"\1\2“", t)
    t = t.replace('"', "”")
    t = re.sub(r"(^|[\s(\[—–“])((?:<\w+>)*)'(?=[^\s,.;:!?)])", r"\1\2‘", t)
    return t.replace("'", "’")


livro = Livro(sys.argv[1])
arq = livro.trabalho / "ajustes.json"
ajustes = json.loads(arq.read_text()) if arq.exists() else {}
ajustes.setdefault("pt", {})
n, conferir = 0, []
blocos = aplicar(livro)[0]
curvo = any("“" in b["orig"] for b in blocos.values())
for i, b in blocos.items():
    if curvo and re.search("[\"']", b["pt"]):
        novo = curvas(b["pt"])
        ajustes["pt"][str(i)] = novo
        n += 1
        if [novo.count(c) for c in "“”"] != [b["orig"].count(c) for c in "“”"] and '"' not in b["orig"]:
            conferir.append(i)
arq.write_text(json.dumps(ajustes, ensure_ascii=False, indent=1))
print(f"{n} blocos com aspas trocadas; quantidade diferente do inglês em {conferir}")
